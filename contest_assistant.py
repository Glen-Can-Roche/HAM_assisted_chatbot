import json
import os
from datetime import datetime


CONTEST_PATH = "contest_sessions.json"


def _read_sessions(path=CONTEST_PATH):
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


def _write_sessions(sessions, path=CONTEST_PATH):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(sessions, file, indent=2)


def list_contest_sessions(path=CONTEST_PATH):
    return _read_sessions(path)


def create_contest_session(contest_name, my_callsign, exchange="59", path=CONTEST_PATH):
    sessions = _read_sessions(path)
    session = {
        "id": str(len(sessions) + 1),
        "contest_name": (contest_name or "").strip() or "Unnamed Contest",
        "my_callsign": (my_callsign or "").strip().upper() or "NOCALL",
        "exchange": (exchange or "").strip() or "59",
        "serial": 1,
        "utc_started": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "contacts": [],
    }
    sessions.append(session)
    _write_sessions(sessions, path)
    return session


def _get_session_mutable(session_id, sessions):
    for session in sessions:
        if session.get("id") == str(session_id):
            return session
    return None


def is_duplicate_callsign(session_id, callsign, path=CONTEST_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        return False

    wanted = (callsign or "").strip().upper()
    for contact in session.get("contacts", []):
        if contact.get("callsign") == wanted:
            return True
    return False


def log_contest_contact(session_id, callsign, band, mode, rst_recv="59", path=CONTEST_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        raise ValueError("Contest session not found.")

    callsign = (callsign or "").strip().upper()
    if not callsign:
        raise ValueError("Callsign is required.")

    serial = int(session.get("serial", 1))
    exchange_sent = f"{session.get('exchange', '59')} {serial:03d}"

    contact = {
        "utc_time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "callsign": callsign,
        "band": (band or "").strip() or "unknown",
        "mode": (mode or "").strip() or "unknown",
        "rst_recv": (rst_recv or "").strip() or "59",
        "exchange_sent": exchange_sent,
    }

    session.setdefault("contacts", []).append(contact)
    session["serial"] = serial + 1
    _write_sessions(sessions, path)
    return contact


def estimate_qso_rate_per_hour(session_id, path=CONTEST_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        return 0.0

    contacts = session.get("contacts", [])
    if len(contacts) < 2:
        return float(len(contacts))

    first = datetime.strptime(contacts[0]["utc_time"], "%Y-%m-%dT%H:%M:%SZ")
    last = datetime.strptime(contacts[-1]["utc_time"], "%Y-%m-%dT%H:%M:%SZ")
    elapsed_hours = max((last - first).total_seconds() / 3600.0, 1 / 60)
    return round(len(contacts) / elapsed_hours, 2)
