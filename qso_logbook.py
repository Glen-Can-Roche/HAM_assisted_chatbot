import json
import os
from datetime import datetime


LOGBOOK_PATH = "qso_logbook.json"


def _read_entries(path=LOGBOOK_PATH):
    if not os.path.exists(path):
        return []

    try:
        with open(path, "r", encoding="utf-8") as file:
            payload = json.load(file)
    except Exception:
        return []

    if not isinstance(payload, list):
        return []

    return payload


def _write_entries(entries, path=LOGBOOK_PATH):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(entries, file, indent=2)


def list_qso_entries(path=LOGBOOK_PATH):
    return _read_entries(path)


def add_qso_entry(callsign, band, mode, signal_report, notes, path=LOGBOOK_PATH):
    entry = {
        "utc_time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "callsign": (callsign or "").strip().upper() or "UNKNOWN",
        "band": (band or "").strip() or "unknown",
        "mode": (mode or "").strip() or "unknown",
        "signal_report": (signal_report or "").strip() or "n/a",
        "notes": (notes or "").strip(),
    }

    entries = _read_entries(path)
    entries.append(entry)
    _write_entries(entries, path)
    return entry


def add_exchange_entry(user_message, bot_reply, path=LOGBOOK_PATH):
    notes = f"You: {(user_message or '').strip()}\nBot: {(bot_reply or '').strip()}"
    return add_qso_entry("UNKNOWN", "unknown", "chat", "n/a", notes, path=path)


def export_logbook(export_path, path=LOGBOOK_PATH):
    entries = _read_entries(path)
    with open(export_path, "w", encoding="utf-8") as file:
        json.dump(entries, file, indent=2)
    return len(entries)


def import_logbook(import_path, path=LOGBOOK_PATH, merge=True):
    with open(import_path, "r", encoding="utf-8") as file:
        payload = json.load(file)

    if not isinstance(payload, list):
        raise ValueError("Imported logbook must be a JSON array.")

    existing = _read_entries(path) if merge else []
    combined = existing + payload
    _write_entries(combined, path=path)
    return len(payload)


def filter_qso_entries(entries, callsign="", band="", date_prefix=""):
    callsign = (callsign or "").strip().upper()
    band = (band or "").strip().lower()
    date_prefix = (date_prefix or "").strip()

    filtered = []
    for entry in entries:
        entry_callsign = str(entry.get("callsign", "")).upper()
        entry_band = str(entry.get("band", "")).lower()
        entry_time = str(entry.get("utc_time", ""))

        if callsign and callsign not in entry_callsign:
            continue
        if band and band not in entry_band:
            continue
        if date_prefix and not entry_time.startswith(date_prefix):
            continue

        filtered.append(entry)

    return filtered
