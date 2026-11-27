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


def render_projects_tab(refreshers):
    ui.label("Project Hub & Hackatime Stats").classes("text-2xl font-bold mb-4")

    editing = {"id": None}

    ui.button("Add Project", icon="add", on_click=lambda: open_add_dialog()).classes(
        "bg-purple-600 text-white mb-4"
    )

    cards_container = ui.row().classes("gap-4")

    def refresh_cards():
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
                        "mt-4 bg-gray-900 p-2 rounded items-center gap-2"
                    ):
                        ui.icon("code", color="purple")
                        ui.label("Hackatime: not connected yet").classes(
                            "text-xs text-purple-300 font-mono"
                        )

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

    def open_add_dialog():
        editing["id"] = None
        dialog_title.text = "Add New Project"
        save_button.text = "Save Project"
        delete_button.set_visibility(False)
        fill_form(None)
        add_dialog.open()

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

    refresh_cards()
