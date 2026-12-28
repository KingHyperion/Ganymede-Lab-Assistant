from nicegui import ui
from inventory import project_statuses, project_categories
from helpers import (
    get_all_tags,
    get_supply_options,
    get_project_categories,
    get_project_by_id,
    add_new_project,
    update_project,
    delete_project,
    refresh_all,
)
from hackatime import load_key, fetch_project_names


def build_project_dialogs(refreshers):
    editing = {"id": None}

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
        project_tags = project.get("tags", []) if project else []
        tags_input.set_options(
            sorted(set(get_all_tags()) | set(project_tags)), value=[]
        )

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

    return open_add_dialog, open_edit_dialog
