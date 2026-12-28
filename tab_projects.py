from nicegui import ui
from inventory import projects
from theme import accent_heading
from project_dialogs import build_project_dialogs
from helpers import get_item_name
from hackatime import (
    HackatimeError,
    load_key,
    get_project_stats,
    peek_cached_stats,
    describe_project_stats,
)


def render_projects_tab(refreshers):
    accent_heading("Project Hub &", "Hackatime", "Stats").classes("mb-4")

    open_add_dialog, open_edit_dialog = build_project_dialogs(refreshers)
    hackatime_boxes = {}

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

    def render_lines(box, lines):
        box.clear()
        with box:
            for line in lines:
                with ui.row().classes("gap-0 items-baseline"):
                    for text, accent in line:
                        label = ui.label(text).classes(
                            "text-xs whitespace-pre-wrap text-gray-300"
                        )
                        if accent:
                            label.classes("gy-accent font-bold")

    def set_label(project_id, content):
        box = hackatime_boxes.get(project_id)
        if box is None:
            return
        if isinstance(content, str):
            content = [[(line, False)] for line in content.split("\n")]
        try:
            render_lines(box, content)
        except Exception:
            pass

    def initial_hackatime_text(p):
        key = load_key()
        name = p.get("hackatime_project")
        if not key:
            return "Hackatime: not connected yet (add your key in Settings)"
        if not name:
            return "Hackatime: not linked (edit this project to link one)"
        cached = peek_cached_stats(key, linked_names())
        if cached is not None:
            return describe_project_stats(name, cached)
        return "Hackatime: loading..."

    def refresh_cards():
        hackatime_boxes.clear()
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
                        ui.icon("code").classes("gy-accent")
                        hackatime_boxes[p["id"]] = ui.column().classes("gap-0")
                        set_label(p["id"], initial_hackatime_text(p))
        ui.timer(0.1, update_hackatime, once=True)

    refreshers.append(refresh_cards)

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
                "Add your Hackatime API key first (gear icon, then Hackatime).",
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

    refresh_cards()
