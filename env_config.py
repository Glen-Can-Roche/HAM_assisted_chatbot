import os
from collections import OrderedDict


ENV_PATH = ".env"


def _parse_env_line(line):
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None, None

    key, value = stripped.split("=", 1)
    key = key.strip()
    value = value.strip()

    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1]

    return key, value


def _read_env_map(path=ENV_PATH):
    values = OrderedDict()

    if not os.path.exists(path):
        return values

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            key, value = _parse_env_line(line)
            if key:
                values[key] = value

    return values


def _write_env_map(values, path=ENV_PATH):
    with open(path, "w", encoding="utf-8") as file:
        for key, value in values.items():
            safe_value = value.replace("\n", " ").strip()
            if " " in safe_value:
                safe_value = f'"{safe_value}"'
            file.write(f"{key}={safe_value}\n")


def load_env_file(path=ENV_PATH):
    values = _read_env_map(path)
    for key, value in values.items():
        os.environ[key] = value
    return values


def save_gemini_settings(api_key, model, path=ENV_PATH):
    values = _read_env_map(path)

    api_key = (api_key or "").strip()
    model = (model or "").strip() or "gemini-2.5-flash"

    if api_key:
        values["GEMINI_API_KEY"] = api_key
    elif "GEMINI_API_KEY" in values:
        del values["GEMINI_API_KEY"]

    values["GEMINI_MODEL"] = model
    _write_env_map(values, path)

    os.environ["GEMINI_MODEL"] = model
    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key
    else:
        os.environ.pop("GEMINI_API_KEY", None)
