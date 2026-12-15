# Ganymede: Lab Assistant

An interactive lab assistant made for makers. Part of Project: Ganymede, coded in Python.
Track your makerspace inventory, plan projects, connect Hackatime, and consult an AI assistant that can view your workshop. Everything runs locally, unless you use an external AI API.

## Features
- **Inventory:** Log items with categories, bins/locations, tags, and custom units
- **Projects:** Link and track projects using parts from your inventory, and connect them to Hackatime for the full suite
- **AI Assistant:** Use a local Ollama model or any OpenAI-compatible API key. Optional for users who don't want it

## Download
Simply install the latest installer for your system (currently only .exe available, tested on Windows 11) from the [Releases](https://github.com/KingHyperion/Ganymede-Lab-Assistant/releases) tab and run it. A console window will open, and the dashboard should open as a tab in your browser. Closing the console window quits the dashboard.

Your data will be saved in a 'Ganymede' folder in your home directory, staying fully local.

Windows may flag the app as unrecognized on the first run, which is normal since this porgram is unsigned. To bypass this, choose "More info" and "Run anyway".

## Optional setup
- **AI:** Install [Ollama](https://ollama.com) and pull a model, or enter an OpenAI-compatible base URL and key in the AI tab. The dashboard works fully without it if you don't want it.
- **Hackatime:** Paste your API key in the Projects tab to see coding time for your entered projects.

## Run from source
```
pip install -r requirements.txt
python app.py
```

## Build
Install PyInstaller, and run 'build.py'. The completed build should appear in the 'dist/' folder.

## Credits
- Themes were adapted from the [Hackatime](https://github.com/hackclb/hackatime) dashboard (MIT license) and the Hack Club brand palette.
- Font: [Figtree](https://github.com/erikennedy/figtree) (SIL Open Font License).