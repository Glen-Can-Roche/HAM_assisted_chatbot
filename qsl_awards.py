import json
import os


QSL_PATH = "qsl_records.json"


def _read_records(path=QSL_PATH):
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


def _write_records(records, path=QSL_PATH):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)


def list_qsl_records(path=QSL_PATH):
    return _read_records(path)


def add_qsl_record(callsign, country, us_state, band, mode, qsl_sent=False, qsl_received=False, path=QSL_PATH):
    record = {
        "callsign": (callsign or "").strip().upper(),
        "country": (country or "").strip() or "Unknown",
        "us_state": (us_state or "").strip().upper(),
        "band": (band or "").strip() or "unknown",
        "mode": (mode or "").strip() or "unknown",
        "qsl_sent": bool(qsl_sent),
        "qsl_received": bool(qsl_received),
    }

    if not record["callsign"]:
        raise ValueError("Callsign is required.")

    records = _read_records(path)
    records.append(record)
    _write_records(records, path)
    return record


def mark_qsl_status(callsign, sent=None, received=None, path=QSL_PATH):
    records = _read_records(path)
    wanted = (callsign or "").strip().upper()

    updated = 0
    for record in records:
        if record.get("callsign") == wanted:
            if sent is not None:
                record["qsl_sent"] = bool(sent)
            if received is not None:
                record["qsl_received"] = bool(received)
            updated += 1

    _write_records(records, path)
    return updated


def award_progress(path=QSL_PATH):
    records = _read_records(path)
    confirmed = [r for r in records if r.get("qsl_received")]

    countries = {str(r.get("country", "")).strip().lower() for r in confirmed if r.get("country")}
    states = {str(r.get("us_state", "")).strip().upper() for r in confirmed if r.get("us_state")}

    return {
        "total_records": len(records),
        "confirmed_qsls": len(confirmed),
        "dxcc_entities_confirmed": len(countries),
        "was_states_confirmed": len(states),
        "dxcc_progress_percent": round((len(countries) / 100.0) * 100.0, 1),
        "was_progress_percent": round((len(states) / 50.0) * 100.0, 1),
    }
