import json
import os

settings_file = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "settings.json"
)


def read_settings_file():
    if not os.path.exists(settings_file):
        return {}
    try:
        with open(settings_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def write_settings_file(data):
    temp_path = settings_file + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, settings_file)
