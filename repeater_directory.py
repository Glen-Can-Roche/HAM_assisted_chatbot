import json
import os


REPEATER_DIRECTORY_PATH = "repeaters.json"


def _read_repeaters(path=REPEATER_DIRECTORY_PATH):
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


def _write_repeaters(entries, path=REPEATER_DIRECTORY_PATH):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(entries, file, indent=2)


def list_repeaters(path=REPEATER_DIRECTORY_PATH):
    return _read_repeaters(path)


def add_repeater(name, frequency, offset, tone, location, notes="", path=REPEATER_DIRECTORY_PATH):
    entry = {
        "name": (name or "").strip() or "Unnamed Repeater",
        "frequency": (frequency or "").strip(),
        "offset": (offset or "").strip(),
        "tone": (tone or "").strip(),
        "location": (location or "").strip(),
        "notes": (notes or "").strip(),
    }

    entries = _read_repeaters(path)
    entries.append(entry)
    _write_repeaters(entries, path)
    return entry


def filter_repeaters(query="", location="", path=REPEATER_DIRECTORY_PATH):
    entries = _read_repeaters(path)
    query = (query or "").strip().lower()
    location = (location or "").strip().lower()

    result = []
    for entry in entries:
        name = str(entry.get("name", "")).lower()
        frequency = str(entry.get("frequency", "")).lower()
        tone = str(entry.get("tone", "")).lower()
        where = str(entry.get("location", "")).lower()

        if query and query not in f"{name} {frequency} {tone}":
            continue
        if location and location not in where:
            continue
        result.append(entry)

    return result


def build_memory_card(entry):
    return (
        f"{entry.get('name', 'Repeater')} | RX {entry.get('frequency', '')} | "
        f"Offset {entry.get('offset', '')} | Tone {entry.get('tone', '')} | "
        f"Location {entry.get('location', '')}"
    )
