from nicegui import ui
from ai import (
    ollama_installed,
    load_settings,
    save_settings,
    is_configured,
    list_ollama_models,
    stream_chat,
)


def render_ai_tab():
    settings = load_settings()
    messages = []

    ui.label("AI Assistant").classes("text-2xl font-bold mb-4")

    setup_label = ui.label(
        'AI is not set up yet. Open "Model settings" below to choose a model. The rest of the dashboard works without it.'
    ).classes("text-yellow-300 mb-2")
    setup_label.set_visibility(not is_configured(settings))

    with ui.expansion(
        "Model settings", icon="settings", value=not is_configured(settings)
    ).classes("w-full bg-gray-800 text-white mb-4"):
        with ui.column().classes("w-full p-4 gap-2"):
            provider_toggle = ui.toggle(
                {"ollama": "Ollama (local)", "api": "OpenAI-compatible service"},
                value=settings["provider"],
            )

            ollama_section = ui.column().classes("w-full gap-2")
            with ollama_section:
                with ui.row().classes("w-full items-center gap-2"):
                    model_select = (
                        ui.select(
                            label="Installed Ollama models", options=[], value=None
                        )
                        .props("dark")
                        .classes("flex-grow")
                    )
                    ui.button(
                        "Refresh", icon="refresh", on_click=lambda: refresh_models()
                    ).props("flat").classes("text-purple-300")
                status_label = ui.label("").classes("text-xs text-gray-400")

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
                "Save settings", icon="save", on_click=lambda: save_ai_settings()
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
        saved = settings["ollama_model"]
        model_select.set_options(names, value=saved if saved in names else None)

    async def on_provider_change():
        show_provider_sections()
        if provider_toggle.value == "ollama":
            await refresh_models()

    provider_toggle.on_value_change(on_provider_change)

    def save_ai_settings():
        settings["provider"] = provider_toggle.value
        if model_select.value:
            settings["ollama_model"] = model_select.value
        settings["api_base_url"] = (base_url_input.value or "").strip()
        settings["api_key"] = (api_key_input.value or "").strip()
        settings["api_model"] = (api_model_input.value or "").strip()
        save_settings(settings)
        setup_label.set_visibility(not is_configured(settings))
        ui.notify("AI settings saved", color="positive")
