from nicegui import ui
from inventory import projects, project_statuses, project_categories
from helpers import (
    get_item_name,
    get_all_tags,
    get_supply_options,
    get_project_categories,
    get_project_by_id,
    add_new_project,
    update_project,
    delete_project,
    refresh_all,
)
from hackatime import (
    HackatimeError,
    load_key,
    save_key,
    test_connection,
    fetch_project_names,
    get_project_stats,
    peek_cached_stats,
    describe_project_stats,
)


def render_projects_tab(refreshers):
    ui.label("Project Hub & Hackatime Stats").classes("text-2xl font-bold mb-4")

    editing = {"id": None}
    hackatime_labels = {}

    with ui.expansion("Hackatime settings", icon="schedule").classes(
        "w-full bg-gray-800 text-white mb-4"
    ):
        with ui.column().classes("w-full p-4 gap-2"):
            ui.label(
                "Paste your API key from your Hackatime settings page. It is stored only on this computer."
            ).classes("text-xs text-gray-400")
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
            ui.button(
                "Save and test", icon="save", on_click=lambda: save_key_click()
            ).classes("bg-purple-600 text-white")

    with ui.row().classes("items-center gap-2 mb-4"):
        ui.button(
            "Add Project", icon="add", on_click=lambda: open_add_dialog()
        ).classes("bg-purple-600 text-white")
        ui.button(
            "Refresh Hackatime",
            icon="refresh",
            on_click=lambda: refresh_hackatime_click(),
        ).props("flat").classes("text-purple-300")

    cards_container = ui.row().classes("gap-4")

    def linked_names():
        return sorted(
            {p["hackatime_project"] for p in projects if p.get("hackatime_project")}
        )

    def set_label(project_id, text):
        label = hackatime_labels.get(project_id)
        if label is None:
            return
        try:
            label.text = text
        except Exception:
            pass

    def initial_hackatime_text(p):
        key = load_key()
        name = p.get("hackatime_project")
        if not key:
            return "Hackatime: not connected yet"
        if not name:
            return "Hackatime: not linked (edit this project to link one)"
        cached = peek_cached_stats(key, linked_names())
        if cached is not None:
            return describe_project_stats(name, cached)
        return "Hackatime: loading..."

    def refresh_cards():
        hackatime_labels.clear()
        cards_container.clear()
        with cards_container:
            for p in projects:
                with ui.card().classes("bg-gray-800 p-5 w-96 text-white"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label(p["name"]).classes("text-xl font-bold text-purple-400")
                        ui.button(
                            icon="edit",
                            on_click=lambda project_id=p["id"]: open_edit_dialog(
                                project_id
                            ),
                        ).props("flat dense").classes("text-purple-300")
                    ui.separator().classes("my-2")
                    ui.label(f"Category: {p.get('category', '')}").classes(
                        "text-sm text-gray-300"
                    )
                    ui.label(f"Status: {p.get('status', '')}").classes(
                        "text-sm text-gray-300"
                    )

                    if p.get("tags"):
                        ui.label(f"Tags: {', '.join(p['tags'])}").classes(
                            "text-sm text-gray-300"
                        )

                    ui.label("Required Supplies:").classes(
                        "text-sm font-bold text-purple-300 mt-3"
                    )
                    with ui.column().classes("pl-2 gap-1"):
                        for supply_id in p.get("supplies", []):
                            ui.label(f"- {get_item_name(supply_id)}").classes(
                                "text-xs text-gray-300"
                            )

                    with ui.row().classes(
                        "mt-4 bg-gray-900 p-2 rounded items-start gap-2 w-full no-wrap"
                    ):
                        ui.icon("code", color="purple")
                        hackatime_labels[p["id"]] = ui.label(
                            initial_hackatime_text(p)
                        ).classes(
                            "text-xs text-purple-300 font-mono whitespace-pre-line"
                        )
        ui.timer(0.1, update_hackatime, once=True)

    refreshers.append(refresh_cards)

    with (
        ui.dialog() as add_dialog,
        ui.card().classes("bg-gray-800 text-white p-6 w-[450px]"),
    ):
        dialog_title = ui.label("Add New Project").classes(
            "text-xl font-bold text-purple-300 mb-4"
        )

        name_input = ui.input(label="Project Name").props("dark").classes("w-full mb-2")

        with ui.row().classes("w-full gap-2 mb-2"):
            category_input = (
                ui.select(
                    label="Category (type a new one and press Enter)",
                    options=get_project_categories(),
                    new_value_mode="add-unique",
                    with_input=True,
                    value=project_categories[0],
                )
                .props("dark")
                .classes("flex-grow")
            )
            status_input = (
                ui.select(
                    label="Status", options=project_statuses, value=project_statuses[0]
                )
                .props("dark")
                .classes("w-40")
            )

        supplies_input = (
            ui.select(
                label="Supplies (from inventory)",
                options=get_supply_options(),
                multiple=True,
                with_input=True,
                value=[],
            )
            .props("dark use-chips")
            .classes("w-full mb-2")
        )

        tags_input = (
            ui.select(
                label="Tags (type a new one and press Enter)",
                options=get_all_tags(),
                multiple=True,
                new_value_mode="add-unique",
                with_input=True,
                value=[],
            )
            .props("dark use-chips")
            .classes("w-full mb-2")
        )

        hackatime_input = (
            ui.select(
                label="Hackatime project (optional, type to add one)",
                options=[],
                new_value_mode="add-unique",
                with_input=True,
                clearable=True,
                value=None,
            )
            .props("dark")
            .classes("w-full mb-4")
        )

        def save_project():
            if not name_input.value:
                ui.notify("Project name is required!", color="negative")
                return
            if editing["id"] is None:
                add_new_project(
                    name=name_input.value,
                    category=category_input.value,
                    status=status_input.value,
                    supplies=supplies_input.value,
                    tags=tags_input.value,
                    hackatime_project=hackatime_input.value or "",
                )
                ui.notify(f"Added {name_input.value}!", color="positive")
            else:
                update_project(
                    editing["id"],
                    name=name_input.value,
                    category=category_input.value,
                    status=status_input.value,
                    supplies=supplies_input.value,
                    tags=tags_input.value,
                    hackatime_project=hackatime_input.value or "",
                )
                ui.notify(f"Updated {name_input.value}!", color="positive")
            add_dialog.close()
            refresh_all(refreshers)

        with ui.row().classes("w-full items-center justify-between mt-4"):
            delete_button = ui.button(
                "Delete", icon="delete", on_click=lambda: open_delete_confirm()
            ).classes("bg-red-600 text-white")
            delete_button.set_visibility(False)
            with ui.row().classes("gap-2"):
                ui.button("Cancel", on_click=add_dialog.close).props("flat").classes(
                    "text-gray-400"
                )
                save_button = ui.button("Save Project", on_click=save_project).classes(
                    "bg-purple-600 text-white"
                )

    def fill_form(project):
        supply_options = get_supply_options()
        category_input.set_options(get_project_categories(), value=None)
        supplies_input.set_options(supply_options, value=[])
        tags_input.set_options(get_all_tags(), value=[])

        linked = (project.get("hackatime_project") or "") if project else ""
        hackatime_input.set_options([linked] if linked else [], value=None)
        hackatime_input.value = linked or None

        if project is None:
            name_input.value = ""
            category_input.value = project_categories[0]
            status_input.value = project_statuses[0]
        else:
            name_input.value = project["name"]
            category_input.value = project.get("category") or project_categories[0]
            if project.get("status") in project_statuses:
                status_input.value = project["status"]
            else:
                status_input.value = project_statuses[0]
            supplies_input.value = [
                s for s in project.get("supplies", []) if s in supply_options
            ]
            tags_input.value = list(project.get("tags", []))

    async def load_hackatime_options():
        key = load_key()
        if not key:
            return
        try:
            names = await fetch_project_names(key)
        except Exception:
            return
        current = hackatime_input.value
        options = set(names)
        if current:
            options.add(current)
        hackatime_input.set_options(sorted(options), value=current)

    def open_add_dialog():
        editing["id"] = None
        dialog_title.text = "Add New Project"
        save_button.text = "Save Project"
        delete_button.set_visibility(False)
        fill_form(None)
        add_dialog.open()
        ui.timer(0.1, load_hackatime_options, once=True)

    def open_edit_dialog(project_id):
        project = get_project_by_id(project_id)
        if project is None:
            return
        editing["id"] = project_id
        dialog_title.text = "Edit Project"
        save_button.text = "Save Changes"
        delete_button.set_visibility(True)
        fill_form(project)
        add_dialog.open()
        ui.timer(0.1, load_hackatime_options, once=True)

    def open_delete_confirm():
        project = get_project_by_id(editing["id"])
        if project is None:
            return
        confirm_label.text = f"Delete the project '{project['name']}'? Your inventory items are not affected."
        confirm_dialog.open()

    def confirm_delete():
        project = get_project_by_id(editing["id"])
        project_name = project["name"] if project else "Project"
        delete_project(editing["id"])
        ui.notify(f"Deleted {project_name}", color="positive")
        confirm_dialog.close()
        add_dialog.close()
        refresh_all(refreshers)

    with (
        ui.dialog() as confirm_dialog,
        ui.card().classes("bg-gray-800 text-white p-6 w-[400px]"),
    ):
        confirm_label = ui.label("").classes("mb-4")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=confirm_dialog.close).props("flat").classes(
                "text-gray-400"
            )
            ui.button("Delete", on_click=confirm_delete).classes(
                "bg-red-600 text-white"
            )

    # Hackatime
    async def update_hackatime(force=False):
        key = load_key()
        names = linked_names()
        if not key or not names:
            return False

        def show_message(message):
            for p in projects:
                if p.get("hackatime_project"):
                    set_label(p["id"], message)

        try:
            stats = await get_project_stats(key, names, force=force)
        except HackatimeError as error:
            show_message(f"Hackatime: {error}")
            return False
        except Exception:
            show_message("Hackatime: something unexpected went wrong.")
            return False

        for p in projects:
            name = p.get("hackatime_project")
            if name:
                set_label(p["id"], describe_project_stats(name, stats))
        return True

    async def refresh_hackatime_click():
        if not load_key():
            ui.notify(
                "Add your Hackatime API key first (Hackatime settings above).",
                color="warning",
            )
            return
        if not linked_names():
            ui.notify("No project is linked to Hackatime yet.", color="warning")
            return
        for p in projects:
            if p.get("hackatime_project"):
                set_label(p["id"], "Hackatime: loading...")
        if await update_hackatime(force=True):
            ui.notify("Hackatime refreshed", color="positive")
        else:
            ui.notify(
                "Couldn't refresh Hackatime (see the project cards).", color="negative"
            )

    async def save_key_click():
        key = (key_input.value or "").strip()
        save_key(key)
        if not key:
            ui.notify("Hackatime disconnected.", color="positive")
            refresh_cards()
            return
        try:
            who = await test_connection(key)
        except HackatimeError as error:
            ui.notify(f"Saved, but: {error}", color="negative")
        except Exception:
            ui.notify("Saved, but something unexpected went wrong.", color="negative")
        else:
            ui.notify(f"Connected to Hackatime as {who}", color="positive")
        refresh_cards()

    refresh_cards()
