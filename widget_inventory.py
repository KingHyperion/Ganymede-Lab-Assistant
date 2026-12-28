from nicegui import ui
from inventory import inventory, projects
from item_dialogs import build_item_dialogs
from helpers import format_quantity, get_item_categories


def render_inventory_widget(refreshers):
    open_add_dialog, open_edit_dialog = build_item_dialogs(refreshers)
    state = {"query": "", "category": ""}

    with ui.row().classes("w-full items-center no-wrap gap-2"):
        search_input = (
            ui.input(placeholder="Search items...")
            .props("dark dense outlined clearable debounce=150")
            .classes("flex-grow")
        )
        with search_input.add_slot("prepend"):
            ui.icon("search")
        ui.button(icon="add", on_click=lambda: open_add_dialog()).props(
            "round dense unelevated"
        ).classes("bg-purple-600 text-white")

    chips_row = ui.row().classes("w-full gap-1")
    list_box = (
        ui.column()
        .classes("w-full gap-0")
        .style("flex: 1; min-height: 0; overflow-y: auto;")
    )
    count_label = ui.label("").classes("text-xs text-gray-400")

    def matches(item, query):
        if not query:
            return True
        used_in = [p["name"] for p in projects if item["id"] in p.get("supplies", [])]
        parts = [item.get("name"), item.get("category"), item.get("bin")]
        parts += list(item.get("tags", [])) + used_in
        return any(query in str(part).lower() for part in parts if part)

    def set_category(name):
        state["category"] = name
        refresh_list()

    def set_query(value):
        state["query"] = (value or "").strip().lower()
        refresh_rows()

    search_input.on_value_change(lambda e: set_query(e.value))

    def refresh_chips():
        categories = get_item_categories()
        if state["category"] and state["category"] not in categories:
            state["category"] = ""
        chips_row.clear()
        with chips_row:
            for name in [""] + categories:
                chip = ui.label(name or "All").classes("gy-chip")
                if name == state["category"]:
                    chip.classes("gy-chip-active")
                chip.on("click", lambda name=name: set_category(name))

    def refresh_rows():
        shown = [
            item
            for item in inventory
            if (not state["category"] or item.get("category") == state["category"])
            and matches(item, state["query"])
        ]

        list_box.clear()
        with list_box:
            if not inventory:
                ui.label("No items yet. Press + to add your first one.").classes(
                    "text-sm text-gray-400 p-3"
                )
            elif not shown:
                ui.label("Nothing matches your search.").classes(
                    "text-sm text-gray-400 p-3"
                )
            for item in shown:
                meta = " | ".join(
                    part for part in (item.get("category"), item.get("bin")) if part
                )
                row = ui.element("div").classes("gy-row")
                row.on("click", lambda item_id=item["id"]: open_edit_dialog(item_id))
                with row:
                    with ui.column().classes("gap-0 gy-row-main"):
                        ui.label(item["name"]).classes("gy-row-title")
                        if meta:
                            ui.label(meta).classes("gy-row-meta")
                    ui.label(format_quantity(item)).classes("gy-row-value")

        if len(shown) == len(inventory):
            count_label.text = f"{len(inventory)} items"
        else:
            count_label.text = f"{len(shown)} of {len(inventory)} items"

    def refresh_list():
        refresh_chips()
        refresh_rows()

    refreshers.append(refresh_list)
    refresh_list()
