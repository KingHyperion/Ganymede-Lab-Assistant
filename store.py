import json
import os
import sys


def data_dir():
    if getattr(sys, "frozen", False):
        folder = os.path.join(os.path.expanduser("~"), "Ganymede")
        os.makedirs(folder, exist_ok=True)
        return folder
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEAIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)


settings_file = os.path.join(data_dir(), "settings.json")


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
