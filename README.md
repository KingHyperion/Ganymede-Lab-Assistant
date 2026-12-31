# Ganymede: Lab Assistant

An interactive lab assistant made for makers. Part of Project: Ganymede, coded in Python.
Track your makerspace inventory, plan projects, see your Hackatime coding time, and consult an AI assistant that can view your workshop. Your data stays on your computer, unless you use an external AI API.

<img width="948" height="474" alt="Screenshot 2026-12-31 192745" src="https://github.com/user-attachments/assets/4a1c28a9-21e6-4d7c-b635-ef69028e00ae" />

## Features
- **Dashboard:** Projects, Coding Time and Inventory on one screen, with a Classic tabs view in Settings > Appearance
- **Inventory:** Log items with categories, bins/locations, tags and custom units. Search, filter by category and click to edit
- **Projects:** Link parts from your inventory, search, filter and sort, and see out-of-stock supplies
- **Coding Time:** Hackatime totals, streak, daily goal and charts for projects, daily activity and languages
- **AI Assistant (optional):** Use a local Ollama model or any OpenAI-compatible API. Currently found in the Classic tabs view
- **Themes:** Dark themes and accent colors
- **LAN access (optional):** View your dashboard from other devices, with a configurable port

## Download
Download the latest `.exe` from [Releases](https://github.com/KingHyperion/Ganymede-Lab-Assistant/releases) and run it (tested on Windows 11). A console window opens and the dashboard opens in your browser. Closing the console window quits the app.

Windows may flag the app as unrecognized on first run, because it is unsigned. Choose "More info", then "Run anyway".

## Your data
Everything is saved in a `Ganymede` folder in your home directory. Back up this folder before updating.

## Optional setup
Open Settings (the gear button):
- **AI:** Install [Ollama](https://ollama.com) and pull a model, or enter an OpenAI-compatible base URL and key.
- **Hackatime:** Paste your API key, then link each project to a Hackatime project.
- **Network:** Turn on access from other devices or change the port (default 8080), then restart the app.

**Warning:** LAN access has no password. Anyone on your network can view and edit your dashboard, so only turn it on for networks you trust.

## Run from source
```
pip install -r requirements.txt
python app.py
```

## Build
Install PyInstaller (`pip install pyinstaller`) and run `build.py`. The program appears in the `dist/` folder.

## Credits
- Themes were adapted from the [Hackatime](https://github.com/hackclub/hackatime) dashboard (MIT license) and the Hack Club brand palette.
- Font: [Figtree](https://github.com/erikdkennedy/figtree) (SIL Open Font License).
