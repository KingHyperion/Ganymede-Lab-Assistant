from nicegui import ui
from ai import (
    ollama_installed,
    load_settings,
    save_settings,
    keep_alive_choices,
    list_ollama_models,
    unload_ollama_model,
    ai_state,
)
from helpers import refresh_all


def build_ai_section(refreshers):
    settings = load_settings()

    ui.label("AI").classes("text-lg font-bold")
    ui.label(
        "Choose which model powers the AI Assistant. This is optional: the rest of the dashboard works without it."
    ).classes("text-sm text-gray-400")

    provider_toggle = ui.toggle(
        {"ollama": "Ollama (local)", "api": "OpenAI-compatible service"},
        value=settings["provider"],
    )

    ollama_section = ui.column().classes("w-full gap-2")
    with ollama_section:
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            model_select = (
                ui.select(label="Installed Ollama models", options=[], value=None)
                .props("dark")
                .classes("flex-grow")
            )
            ui.button(
                "Refresh", icon="refresh", on_click=lambda: refresh_models()
            ).props("flat").classes("text-purple-300")
        status_label = ui.label("").classes("text-xs text-gray-400")

        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            keep_alive_select = (
                ui.select(
                    label="Free the model from VRAM",
                    options=keep_alive_choices,
                    value=settings["ollama_keep_alive"],
                )
                .props("dark")
                .classes("flex-grow")
            )
            ui.button(
                "Unload now", icon="eject", on_click=lambda: unload_model_now()
            ).props("flat").classes("text-purple-300")

    api_section = ui.column().classes("w-full gap-2")
    with api_section:
        base_url_input = (
            ui.input(
                label="Base URL (e.g. https://api.openai.com/v1)",
                value=settings["api_base_url"],
            )
            .props("dark")
            .classes("w-full")
        )
        api_key_input = (
            ui.input(
                label="API key (optional for local servers)",
                value=settings["api_key"],
                password=True,
                password_toggle_button=True,
            )
            .props("dark")
            .classes("w-full")
        )
        api_model_input = (
            ui.input(label="Model name", value=settings["api_model"])
            .props("dark")
            .classes("w-full")
        )

    ui.button(
        "Save AI settings", icon="save", on_click=lambda: save_ai_settings()
    ).classes("bg-purple-600 text-white mt-2")

    def show_provider_sections():
        is_ollama = provider_toggle.value == "ollama"
        ollama_section.set_visibility(is_ollama)
        api_section.set_visibility(not is_ollama)

    async def refresh_models():
        if not ollama_installed:
            model_select.set_options([], value=None)
            status_label.text = "The 'ollama' Python package isn't installed. Install it, then press Refresh."
            return
        status_label.text = "Checking Ollama..."
        try:
            names = await list_ollama_models()
        except Exception:
            model_select.set_options([], value=None)
            status_label.text = "Can't reach Ollama. Make sure it's installed and running, then press Refresh."
            return
        if names:
            status_label.text = f"{len(names)} installed model(s) found."
        else:
            status_label.text = "Ollama is running, but no models are installed yet."
        saved = load_settings()["ollama_model"]
        model_select.set_options(names, value=saved if saved in names else None)

    async def on_provider_change():
        show_provider_sections()
        if provider_toggle.value == "ollama":
            await refresh_models()

    provider_toggle.on_value_change(on_provider_change)

    def save_ai_settings():
        current = load_settings()
        current["provider"] = provider_toggle.value
        if model_select.value:
            current["ollama_model"] = model_select.value
        current["ollama_keep_alive"] = keep_alive_select.value
        current["api_base_url"] = (base_url_input.value or "").strip()
        current["api_key"] = (api_key_input.value or "").strip()
        current["api_model"] = (api_model_input.value or "").strip()
        save_settings(current)
        refresh_all(refreshers)
        ui.notify("AI settings saved", color="positive")

    async def unload_model_now():
        if ai_state["busy"]:
            ui.notify("Wait for the reply to finish first.", color="warning")
            return
        model = model_select.value or load_settings()["ollama_model"]
        if not model:
            ui.notify("No model selected.", color="warning")
            return
        try:
            await unload_ollama_model(model)
            ui.notify(f"{model} unloaded from memory.", color="positive")
        except Exception:
            ui.notify("Couldn't reach Ollama to unload the model.", color="negative")

    show_provider_sections()
    if settings["provider"] == "ollama":
        ui.timer(0.1, refresh_models, once=True)
