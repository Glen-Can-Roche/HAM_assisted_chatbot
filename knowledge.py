import json
import os


Q_CODES = {
    "QTH": "Your location",
    "QRM": "Interference from other stations",
    "QRN": "Static or natural interference",
    "QSL": "Acknowledgement of received message",
    "QRZ": "Who is calling me?",
    "QRP": "Low power transmission",
    "QRO": "Increase power",
    "QSB": "Signal fading",
}

BANDS = {
    "160m": "1.8-2.0 MHz (HF, long distance at night)",
    "80m": "3.5-4.0 MHz (HF, regional communication)",
    "40m": "7.0-7.3 MHz (HF, day and night DX)",
    "20m": "14.0-14.35 MHz (HF, global communication)",
    "2m": "144-148 MHz (VHF, local communication)",
    "70cm": "430-440 MHz (UHF, short range)",
}

KEYWORDS = {
    "fading": "Signal fading is called QSB.",
    "interference": "Interference is referred to as QRM.",
    "location": "Use QTH to indicate your location.",
    "acknowledge": "Use QSL to confirm message receipt.",
}


REGIONAL_RULES_FILE = "regional_rules.json"


def _flatten_region_rules(region_payload):
    flat = []

    for rule in region_payload.get("rules", []):
        if isinstance(rule, str):
            flat.append(rule)

    categories = region_payload.get("categories", {})
    if isinstance(categories, dict):
        for category, items in categories.items():
            if not isinstance(items, list):
                continue
            for item in items:
                if isinstance(item, str):
                    flat.append(f"[{category}] {item}")

    deduped = []
    for rule in flat:
        if rule not in deduped:
            deduped.append(rule)

    return deduped


def load_regional_rules(region_code="default", path=REGIONAL_RULES_FILE):
    if not os.path.exists(path):
        return []

    try:
        with open(path, "r", encoding="utf-8") as file:
            payload = json.load(file)
    except Exception:
        return []

    common_rules = payload.get("common", [])
    regional_map = payload.get("regions", {})
    region = regional_map.get(region_code.lower(), regional_map.get("default", {}))
    regional_rules = _flatten_region_rules(region)

    merged = []
    for rule in common_rules + regional_rules:
        if rule not in merged:
            merged.append(rule)

    return merged