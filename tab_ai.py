from nicegui import ui
from ai import (
    ollama_installed,
    load_settings,
    save_settings,
    is_configured,
    describe_model,
    keep_alive_choices,
    list_ollama_models,
    stream_chat,
    list_chats,
    load_chat,
    save_chat,
    delete_chat,
    unload_ollama_model,
)
from helpers import build_workshop_summary


def render_ai_tab(model_badge):
    settings = load_settings()
    messages = []
    chat_state = {"id": None, "title": "", "dirty": False, "busy": False}
    pending = {"action": None}

    model_badge.text = describe_model(settings)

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
                with ui.row().classes("w-full items-center gap-2"):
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
                        "Unload now",
                        icon="eject",
                        on_click=lambda: unload_model_now(),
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
                "Save settings", icon="save", on_click=lambda: save_ai_settings()
            ).classes("bg-purple-600 text-white mt-2")

    with ui.row().classes("w-full no-wrap gap-4"):
        with ui.column().classes("w-64 shrink-0 gap-2"):
            ui.button("New chat", icon="add", on_click=lambda: new_chat()).classes(
                "w-full bg-purple-600 text-white"
            )
            ui.label("Saved chats").classes("text-xs text-gray-400 mt-2")
            chat_list_container = ui.column().classes("w-full gap-1")

        with ui.column().classes("flex-grow gap-2"):
            with ui.row().classes("w-full items-center justify-between"):
                chat_title_label = ui.label("New chat (not saved)").classes(
                    "text-sm text-purple-300"
                )
                with ui.row().classes("gap-2"):
                    save_button = (
                        ui.button(
                            "Save chat",
                            icon="save",
                            on_click=lambda: save_chat_click(),
                        )
                        .props("flat")
                        .classes("text-purple-300")
                    )
                    delete_button = (
                        ui.button(
                            "Delete chat",
                            icon="delete",
                            on_click=lambda: delete_click(),
                        )
                        .props("flat")
                        .classes("text-red-300")
                    )
                    delete_button.set_visibility(False)

            with ui.scroll_area().classes(
                "w-full h-[50vh] bg-gray-800 rounded p-2"
            ) as chat_scroll:
                chat_container = ui.column().classes("w-full gap-2")

            with ui.row().classes("w-full items-center gap-2"):
                message_input = (
                    ui.input(placeholder="Ask the assistant...")
                    .props('dark input-class="text-white"')
                    .classes("flex-grow")
                )
                send_button = ui.button(
                    "Send", icon="send", on_click=lambda: send_message()
                ).classes("bg-purple-600 text-white")
            message_input.on("keydown.enter", lambda: send_message())

            context_checkbox = ui.checkbox(
                "Let the assistant see my inventory and projects",
                value=settings["use_workshop_context"],
                on_change=lambda: save_context_choice(),
            )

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

    async def unload_model_now():
        if chat_state["busy"]:
            ui.notify("Wait for the reply to finish first.", color="warning")
            return
        model = model_select.value or settings["ollama_model"]
        if not model:
            ui.notify("No model selected.", color="warning")
            return
        try:
            await unload_ollama_model(model)
            ui.notify(f"{model} unloaded from memory.", color="positive")
        except Exception:
            ui.notify("Couldn't reach Ollama to unload the model.", color="negative")

    async def on_provider_change():
        show_provider_sections()
        if provider_toggle.value == "ollama":
            await refresh_models()

    provider_toggle.on_value_change(on_provider_change)

    def save_ai_settings():
        settings["provider"] = provider_toggle.value
        settings["ollama_keep_alive"] = keep_alive_select.value
        if model_select.value:
            settings["ollama_model"] = model_select.value
        settings["api_base_url"] = (base_url_input.value or "").strip()
        settings["api_key"] = (api_key_input.value or "").strip()
        settings["api_model"] = (api_model_input.value or "").strip()
        save_settings(settings)
        model_badge.text = describe_model(settings)
        setup_label.set_visibility(not is_configured(settings))
        ui.notify("AI settings saved", color="positive")

    def save_context_choice():
        settings["use_workshop_context"] = context_checkbox.value
        save_settings(settings)

    def refresh_chat_list():
        chat_list_container.clear()
        with chat_list_container:
            chats = list_chats()
            if not chats:
                ui.label("No saved chats yet.").classes("text-xs text-gray-500")
            for chat in chats:
                if chat["id"] == chat_state["id"]:
                    color_class = "bg-purple-700 text-white"
                else:
                    color_class = "text-gray-300"
                ui.button(
                    chat["title"][:40],
                    on_click=lambda chat_id=chat["id"]: request_open_chat(chat_id),
                ).props("flat no-caps align=left").classes(f"w-full {color_class}")

    def update_toolbar():
        if chat_state["id"] is None:
            chat_title_label.text = "New chat (not saved)"
        elif chat_state["dirty"]:
            chat_title_label.text = f"{chat_state['title']} (unsaved changes)"
        else:
            chat_title_label.text = chat_state["title"]
        delete_button.set_visibility(chat_state["id"] is not None)
        save_button.set_enabled(bool(messages))

    def render_messages():
        chat_container.clear()
        with chat_container:
            for message in messages:
                if message["role"] == "user":
                    ui.chat_message(message["content"], name="You", sent=True)
                else:
                    with ui.chat_message(name="Assistant"):
                        ui.markdown(message["content"])
        chat_scroll.scroll_to(percent=1.0)

    def guard_busy():
        if chat_state["busy"]:
            ui.notify("Wait for the reply to finish first.", color="warning")
            return True
        return False

    def run_unless_unsaved(action):
        if chat_state["dirty"] and messages:
            pending["action"] = action
            discard_dialog.open()
        else:
            action()

    def confirm_discard():
        discard_dialog.close()
        action = pending["action"]
        pending["action"] = None
        if action:
            action()

    def reset_chat():
        chat_state["id"] = None
        chat_state["title"] = ""
        chat_state["dirty"] = False
        messages.clear()
        chat_container.clear()
        refresh_chat_list()
        update_toolbar()

    def new_chat():
        if guard_busy():
            return
        run_unless_unsaved(reset_chat)

    def open_chat(chat_id):
        chat = load_chat(chat_id)
        if chat is None:
            ui.notify("Couldn't open that chat.", color="negative")
            refresh_chat_list()
            return
        chat_state["id"] = chat["id"]
        chat_state["title"] = chat["title"]
        chat_state["dirty"] = False
        messages.clear()
        messages.extend(chat["messages"])
        render_messages()
        refresh_chat_list()
        update_toolbar()

    def request_open_chat(chat_id):
        if guard_busy():
            return
        if chat_id == chat_state["id"]:
            return
        run_unless_unsaved(lambda: open_chat(chat_id))

    def default_chat_name():
        for message in messages:
            if message["role"] == "user":
                text = message["content"].strip()
                first_line = text.splitlines()[0] if text else ""
                return first_line[:40] or "Untitled chat"
        return "Untitled chat"

    def do_save(title):
        chat_id = save_chat(chat_state["id"], title, messages)
        chat_state["id"] = chat_id
        chat_state["title"] = title
        chat_state["dirty"] = False
        refresh_chat_list()
        update_toolbar()
        ui.notify("Chat saved", color="positive")

    def save_chat_click():
        if not messages:
            return
        if guard_busy():
            return
        if chat_state["id"] is None:
            name_input.value = default_chat_name()
            name_dialog.open()
        else:
            do_save(chat_state["title"])

    def confirm_name():
        title = (name_input.value or "").strip() or default_chat_name()
        name_dialog.close()
        do_save(title)

    def delete_click():
        if chat_state["id"] is None:
            return
        if guard_busy():
            return
        delete_label.text = (
            f"Delete the chat '{chat_state['title']}'? This can't be undone."
        )
        delete_dialog.open()

    def confirm_delete_chat():
        delete_chat(chat_state["id"])
        delete_dialog.close()
        ui.notify("Chat deleted", color="positive")
        reset_chat()

    def build_request_messages():
        if context_checkbox.value:
            return [{"role": "system", "content": build_workshop_summary()}] + messages
        return list(messages)

    async def send_message():
        text = (message_input.value or "").strip()
        if not text:
            return
        if chat_state["busy"]:
            return
        if not is_configured(settings):
            ui.notify(
                "Set up a model first (open Model settings above).", color="warning"
            )
            return

        message_input.value = ""
        chat_state["busy"] = True
        send_button.disable()
        messages.append({"role": "user", "content": text})
        update_toolbar()

        with chat_container:
            ui.chat_message(text, name="You", sent=True)
            with ui.chat_message(name="Assistant"):
                assistant_text = ui.markdown("...")

        reply = ""
        try:
            async for piece in stream_chat(settings, build_request_messages()):
                reply += piece
                assistant_text.set_content(reply)
                chat_scroll.scroll_to(percent=1.0)
            messages.append({"role": "assistant", "content": reply})
            chat_state["dirty"] = True
        except Exception as error:
            assistant_text.set_content(f"Could not get a reply: {error}")
            messages.pop()
        finally:
            chat_state["busy"] = False
            send_button.enable()
            update_toolbar()

    with (
        ui.dialog() as name_dialog,
        ui.card().classes("bg-gray-800 text-white p-6 w-[400px]"),
    ):
        ui.label("Name this chat").classes("text-xl font-bold text-purple-300 mb-4")
        name_input = ui.input(label="Chat name").props("dark").classes("w-full")
        name_input.on("keydown.enter", lambda: confirm_name())
        with ui.row().classes("w-full justify-end gap-2 mt-4"):
            ui.button("Cancel", on_click=name_dialog.close).props("flat").classes(
                "text-gray-400"
            )
            ui.button("Save", on_click=confirm_name).classes("bg-purple-600 text-white")

    with (
        ui.dialog() as delete_dialog,
        ui.card().classes("bg-gray-800 text-white p-6 w-[400px]"),
    ):
        delete_label = ui.label("").classes("mb-4")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=delete_dialog.close).props("flat").classes(
                "text-gray-400"
            )
            ui.button("Delete", on_click=confirm_delete_chat).classes(
                "bg-red-600 text-white"
            )

    with (
        ui.dialog() as discard_dialog,
        ui.card().classes("bg-gray-800 text-white p-6 w-[400px]"),
    ):
        ui.label("This chat has unsaved messages. Discard them?").classes("mb-4")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Keep chatting", on_click=discard_dialog.close).props(
                "flat"
            ).classes("text-gray-400")
            ui.button("Discard", on_click=confirm_discard).classes(
                "bg-red-600 text-white"
            )

    show_provider_sections()
    refresh_chat_list()
    update_toolbar()
    if settings["provider"] == "ollama":
        ui.timer(0.1, refresh_models, once=True)
