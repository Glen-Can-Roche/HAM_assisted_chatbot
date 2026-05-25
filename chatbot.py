from datetime import datetime

from knowledge import BANDS, KEYWORDS, Q_CODES, load_regional_rules
from nlp import detect_intent, extract_keywords
from gemini_client import generate_with_gemini, has_gemini_api_key
from local_rag import generate_local_answer, save_qa_to_library

CQ_TEMPLATE = "CQ CQ CQ, this is VU2XXX calling CQ and standing by."

SESSION_CONTEXT = {
    "last_topic": None,
    "last_band_goal": None,
}

API_USAGE = {
    "local_llm": 0,
    "gemini": 0,
}

SAVE_GEMINI_QA = True

REGION_ALIASES = {
    "india": "in",
    "in": "in",
    "us": "us",
    "usa": "us",
    "united states": "us",
    "eu": "eu",
    "europe": "eu",
    "uk": "uk",
    "united kingdom": "uk",
}

BAND_RECOMMENDATIONS = {
    "dx": {
        "day": [
            ("20m", "Most reliable daytime HF DX band in many conditions."),
            ("40m", "Still useful for longer paths, especially around gray line."),
        ],
        "night": [
            ("40m", "Strong nighttime DX potential with good skip."),
            ("80m", "Useful for evening and nighttime regional-to-medium distance contacts."),
        ],
    },
    "local": {
        "day": [
            ("2m", "Strong option for local FM/repeater activity."),
            ("70cm", "Great for local repeater and short-range operations."),
        ],
        "night": [
            ("2m", "Still effective for local repeater nets at night."),
            ("70cm", "Reliable short-range local communications after dark."),
        ],
    },
    "general": {
        "day": [
            ("20m", "Balanced daytime band for broad coverage."),
            ("2m", "Good local option while HF conditions vary."),
        ],
        "night": [
            ("40m", "Solid general-purpose nighttime HF choice."),
            ("2m", "Useful local fallback for nets and repeater activity."),
        ],
    },
}


def reset_session_context():
    SESSION_CONTEXT["last_topic"] = None
    SESSION_CONTEXT["last_band_goal"] = None


def reset_api_usage():
    API_USAGE["local_llm"] = 0
    API_USAGE["gemini"] = 0


def get_api_usage():
    return dict(API_USAGE)


def set_save_gemini_qa(enabled):
    global SAVE_GEMINI_QA
    SAVE_GEMINI_QA = bool(enabled)


def handle_qcode(query):
    for code, meaning in Q_CODES.items():
        if code.lower() in query.lower():
            return f"{code}: {meaning}"
    return None


def handle_band(query):
    for band, desc in BANDS.items():
        if band in query.lower():
            return f"{band} band -> {desc}"
    return None


def handle_keywords(query):
    words = extract_keywords(query)
    for word in words:
        if word in KEYWORDS:
            return KEYWORDS[word]
    return None


def handle_etiquette():
    return (
        "Ham Radio Etiquette:\n"
        "- Listen before transmitting\n"
        "- Identify with your callsign\n"
        "- Avoid interrupting others\n"
        "- Keep transmissions clear and short\n"
    )


def _extract_region_code(query):
    lower = query.lower()
    for label, code in REGION_ALIASES.items():
        if label in lower:
            return code
    return "default"


def _extract_band_goal(query, fallback=None):
    lower = query.lower()
    if any(token in lower for token in ["dx", "distance", "long range", "worldwide"]):
        return "dx"
    if any(token in lower for token in ["local", "repeater", "nearby", "short range"]):
        return "local"
    return fallback or "general"


def _extract_time_window(query):
    lower = query.lower()
    if any(token in lower for token in ["night", "evening", "after dark"]):
        return "night"
    if any(token in lower for token in ["day", "daytime", "morning", "afternoon"]):
        return "day"

    hour = datetime.utcnow().hour
    return "night" if hour >= 18 or hour < 6 else "day"


def handle_band_recommendation(query):
    goal = _extract_band_goal(query, fallback=SESSION_CONTEXT.get("last_band_goal"))
    window = _extract_time_window(query)
    picks = BAND_RECOMMENDATIONS[goal][window]

    lines = [f"Band recommendation ({goal}, {window}, UTC-based):"]
    for band, why in picks:
        band_info = BANDS.get(band, "General amateur use")
        lines.append(f"- {band}: {band_info}. {why}")

    SESSION_CONTEXT["last_topic"] = "BAND_RECOMMEND"
    SESSION_CONTEXT["last_band_goal"] = goal
    return "\n".join(lines)


def handle_callsign_help(query):
    lower = query.lower()

    if "signal" in lower or "report" in lower:
        return (
            "Signal report template:\n"
            "<CALLSIGN>, you are 59 here in <LOCATION>. QSL?"
        )

    if any(token in lower for token in ["sign off", "sign-off", "73", "goodbye", "close"]):
        return (
            "Sign-off template:\n"
            "Thanks for the contact <CALLSIGN>. 73 and good DX. This is <YOUR_CALLSIGN> clear."
        )

    return (
        "Callsign helper templates:\n"
        "- First reply: <CALLSIGN> this is <YOUR_CALLSIGN>, thanks for the call, you are 59 in <LOCATION>.\n"
        "- Signal report: <CALLSIGN>, you are 59 here in <LOCATION>. QSL?\n"
        "- Sign off: Thanks for the contact <CALLSIGN>. 73 and good DX. This is <YOUR_CALLSIGN> clear."
    )


def handle_regional_rules(query):
    region = _extract_region_code(query)
    rules = load_regional_rules(region)
    if not rules:
        return "Regional rules pack is not available."

    header = f"Regional operating reminders ({region.upper()}):"
    body = "\n".join(f"- {rule}" for rule in rules)
    return f"{header}\n{body}"


def handle_query(query):
    # Offline-first: always try local RAG/LLM before Gemini.
    local_answer = generate_local_answer(query)
    if local_answer and local_answer.get("text"):
        SESSION_CONTEXT["last_topic"] = "LOCAL_LLM"
        API_USAGE["local_llm"] += 1
        return f"LLM: {local_answer['text']}"

    intent = detect_intent(query)

    if intent == "FOLLOWUP" and SESSION_CONTEXT.get("last_topic") == "BAND_RECOMMEND":
        return handle_band_recommendation(query)

    if intent == "CQ":
        return CQ_TEMPLATE

    if intent == "CALLSIGN":
        SESSION_CONTEXT["last_topic"] = "CALLSIGN"
        return handle_callsign_help(query)

    if intent == "BAND_RECOMMEND":
        return handle_band_recommendation(query)

    if intent == "QCODE":
        result = handle_qcode(query)
        if result:
            return result
        return "Known Q-codes: " + ", ".join(sorted(Q_CODES.keys()))

    if intent == "BAND":
        result = handle_band(query)
        if result:
            return result
        return "Known bands: " + ", ".join(sorted(BANDS.keys()))

    if intent == "ETIQUETTE":
        SESSION_CONTEXT["last_topic"] = "ETIQUETTE"
        return handle_etiquette()

    if intent == "REGIONAL_RULES":
        SESSION_CONTEXT["last_topic"] = "REGIONAL_RULES"
        return handle_regional_rules(query)

    result = handle_keywords(query)
    if result:
        SESSION_CONTEXT["last_topic"] = "KEYWORD"
        return result

    # Use Gemini only when local confidence is low or unavailable.
    if has_gemini_api_key():
        gemini_response = generate_with_gemini(query)
        if gemini_response:
            SESSION_CONTEXT["last_topic"] = "GEMINI"
            API_USAGE["gemini"] += 1
            if SAVE_GEMINI_QA:
                save_qa_to_library(query, gemini_response)
            return f"Gemini: {gemini_response}"

    return "I do not have that info locally, and Gemini is not configured."