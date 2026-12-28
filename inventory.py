import json
import os
from store import data_dir

data_file = os.path.join(data_dir(), "data.json")

project_statuses = ["Planning", "In Progress", "Completed"]
project_categories = ["Hardware", "Software"]


units = []
inventory = []
projects = []


def load_data(path=data_file):
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    units.clear()
    units.extend(data.get("units", []))
    inventory.clear()
    inventory.extend(data.get("inventory", []))
    projects.clear()
    projects.extend(data.get("projects", []))


def save_data(path=data_file):
    data = {"units": units, "inventory": inventory, "projects": projects}
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, path)


load_data()
