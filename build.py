import os
import subprocess
import sys
from pathlib import Path

os.chdir(os.path.dirname(os.path.abspath(__file__)))

try:
    import PyInstaller
except ImportError:
    print(
        "PyInstaller isn't installed yet. Install it first (pip install pyinstaller)."
    )
    sys.exit(1)

try:
    import ollama
except ImportError:
    print("Warning: the 'ollama' package isn't installed here, so the built program")
    print("won't be able to use Ollama. Install it and build again for a full build.")

import nicegui

cmd = [
    sys.executable,
    "-m",
    "PyInstaller",
    "app.py",
    "--name",
    "Ganymede",
    "--onefile",
    "--noconfirm",
    "--clean",
    "--add-data",
    f"{Path(nicegui.__file__).parent}{os.pathsep}nicegui",
    "--add-data",
    f"fonts{os.pathsep}fonts",
    "--collect-submodules",
    "pygments",
]

print("Building... this takes a few minutes.")
result = subprocess.call(cmd)
if result == 0:
    print("Done! Your program is in the 'dist' folder.")
else:
    print("The build failed. Read the messages above for the reason.")
