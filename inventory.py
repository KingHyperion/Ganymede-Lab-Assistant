import json
import os
from store import data_dir

data_file = os.path.join(data_dir(), "data.json")

available_tags = [
    "rp2040",
    "rp2350",
    "wireless",
    "soldered",
    "pla",
    "bambu",
    "jumper-wires",
    "cleaning",
]

project_statuses = ["Planning", "In Progress", "Completed"]
project_categories = ["Hardware", "Software"]
default_units = [
    {"name": "count", "measure": "units", "individual": False},
    {"name": "spools", "measure": "g", "individual": True},
    {"name": "bottles", "measure": "mL", "individual": True},
]

units = []
inventory = []
projects = []


def load_data(path=data_file):
    if not os.path.exists(path):
        units.clear()
        units.extend(dict(u) for u in default_units)
        return


def save_data(path=data_file):
    data = {"units": units, "inventory": inventory, "projects": projects}
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, path)


load_data()
