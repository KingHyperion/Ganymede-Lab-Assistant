from nicegui import ui
from hackatime import HackatimeError, load_key, save_key, test_connection
from helpers import refresh_all


def build_hackatime_section(refreshers):
    ui.label("Hackatime").classes("text-lg font-bold")
    ui.label(
        "Paste your API key from your Hackatime settings page. It is stored only on this computer."
    ).classes("text-sm text-gray-400")

    key_input = (
        ui.input(
            label="Hackatime API key",
            value=load_key(),
            password=True,
            password_toggle_button=True,
        )
        .props("dark")
        .classes("w-full")
    )
    ui.button("Save and test", icon="save", on_click=lambda: save_key_click()).classes(
        "bg-purple-600 text-white mt-2"
    )

    async def save_key_click():
        key = (key_input.value or "").strip()
        save_key(key)
        if not key:
            ui.notify("Hackatime disconnected.", color="positive")
            refresh_all(refreshers)
            return
        try:
            who = await test_connection(key)
        except HackatimeError as error:
            ui.notify(f"Saved, but: {error}", color="negative")
        except Exception:
            ui.notify("Saved, but something unexpected went wrong.", color="negative")
        else:
            ui.notify(f"Connected to Hackatime as {who}", color="positive")
        refresh_all(refreshers)
