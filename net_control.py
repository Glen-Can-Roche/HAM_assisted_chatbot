import json
import os
from datetime import datetime


NET_CONTROL_PATH = "net_sessions.json"


def _read_sessions(path=NET_CONTROL_PATH):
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


def _write_sessions(sessions, path=NET_CONTROL_PATH):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(sessions, file, indent=2)


def list_net_sessions(path=NET_CONTROL_PATH):
    return _read_sessions(path)


def create_net_session(net_name, frequency, mode, notes="", path=NET_CONTROL_PATH):
    sessions = _read_sessions(path)
    session_id = str(len(sessions) + 1)

    session = {
        "id": session_id,
        "net_name": (net_name or "").strip() or "Unnamed Net",
        "frequency": (frequency or "").strip() or "unknown",
        "mode": (mode or "").strip() or "voice",
        "notes": (notes or "").strip(),
        "utc_started": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "active": True,
        "checkins": [],
    }

    sessions.append(session)
    _write_sessions(sessions, path)
    return session


def _get_session_mutable(session_id, sessions):
    for session in sessions:
        if session.get("id") == str(session_id):
            return session
    return None


def add_net_checkin(session_id, callsign, notes="", path=NET_CONTROL_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        raise ValueError("Session not found.")

    checkin = {
        "callsign": (callsign or "").strip().upper(),
        "utc_time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "waiting",
        "notes": (notes or "").strip(),
    }

    if not checkin["callsign"]:
        raise ValueError("Callsign is required.")

    session.setdefault("checkins", []).append(checkin)
    _write_sessions(sessions, path)
    return checkin


def update_checkin_status(session_id, callsign, status, path=NET_CONTROL_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        raise ValueError("Session not found.")

    wanted = (callsign or "").strip().upper()
    for checkin in session.get("checkins", []):
        if checkin.get("callsign") == wanted:
            checkin["status"] = (status or "").strip().lower() or "waiting"
            _write_sessions(sessions, path)
            return checkin

    raise ValueError("Check-in callsign not found in session.")


def close_net_session(session_id, path=NET_CONTROL_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        raise ValueError("Session not found.")

    session["active"] = False
    session["utc_closed"] = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_sessions(sessions, path)
    return session


def export_net_session_text(session_id, export_path, path=NET_CONTROL_PATH):
    sessions = _read_sessions(path)
    session = _get_session_mutable(session_id, sessions)
    if not session:
        raise ValueError("Session not found.")

    lines = [
        f"Net: {session.get('net_name', 'Unnamed Net')}",
        f"Session ID: {session.get('id', '')}",
        f"Frequency: {session.get('frequency', '')}",
        f"Mode: {session.get('mode', '')}",
        f"Started UTC: {session.get('utc_started', '')}",
        f"Closed UTC: {session.get('utc_closed', '')}",
        "",
        "Check-ins:",
    ]

    for checkin in session.get("checkins", []):
        lines.append(
            f"- {checkin.get('utc_time', '')} | {checkin.get('callsign', '')} | "
            f"{checkin.get('status', 'waiting')} | {checkin.get('notes', '')}"
        )

    with open(export_path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines).strip() + "\n")

    return export_path
