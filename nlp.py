import re


def preprocess(text):
    return text.lower().strip()


def extract_keywords(text):
    return set(re.findall(r"\b\w+\b", preprocess(text)))


def detect_intent(text):
    text = preprocess(text)

    if any(phrase in text for phrase in ["what about", "how about", "and at night", "and during the day"]):
        return "FOLLOWUP"

    if "cq" in text:
        return "CQ"

    if any(token in text for token in ["callsign", "signal report", "sign off", "sign-off", "reply template", "first contact"]):
        return "CALLSIGN"

    if "recommend" in text and any(token in text for token in ["band", "dx", "local"]):
        return "BAND_RECOMMEND"

    if any(token in text for token in ["band recommendation", "best band", "which band for dx", "which band for local"]):
        return "BAND_RECOMMEND"

    if "q code" in text or "q-code" in text or "qcodes" in text:
        return "QCODE"

    if any(q in text for q in ["qth", "qrm", "qrn", "qsl", "qrz", "qrp", "qro", "qsb"]):
        return "QCODE"

    if "band" in text or "frequency" in text:
        return "BAND"

    if any(token in text for token in ["legal", "license", "band plan", "regulation", "region", "country rules"]):
        return "REGIONAL_RULES"

    if "rule" in text or "etiquette" in text:
        return "ETIQUETTE"

    return "UNKNOWN"
