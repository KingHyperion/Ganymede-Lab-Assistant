from nicegui import ui
from inventory import projects, project_statuses
from project_dialogs import build_project_dialogs
from helpers import get_item_by_id, get_project_categories
from hackatime import (
    HackatimeError,
    load_key,
    get_project_stats,
    peek_cached_stats,
    format_duration,
    format_ago,
)

status_colors = {
    "Planning": "var(--gy-info)",
    "In Progress": "var(--gy-warning)",
    "Completed": "var(--gy-success)",
}
sort_choices = ["Name", "Status", "Most time", "Recently active"]
all_categories = "All categories"


def linked_names():
    return sorted(
        {p["hackatime_project"] for p in projects if p.get("hackatime_project")}
    )


def count_out_of_stock(project):
    count = 0
    for supply_id in project.get("supplies", []):
        item = get_item_by_id(supply_id)
        if item is not None and sum(item.get("stock", [])) <= 0:
            count += 1
    return count


def render_projects_widget(refreshers, hovered):
    open_add_dialog, open_edit_dialog = build_project_dialogs(refreshers)
    state = {
        "query": "",
        "status": "",
        "category": all_categories,
        "sort": sort_choices[0],
        "stats": {},
        "message": "",
    }

    with ui.row().classes("w-full items-center no-wrap gap-2"):
        search_input = (
            ui.input(placeholder="Search projects...")
            .props("dark dense outlined clearable debounce=150")
            .classes("flex-grow")
        )
        with search_input.add_slot("prepend"):
            ui.icon("search")
        refresh_button = ui.button(icon="refresh").props("round dense flat")
        refresh_button.tooltip("Refresh Hackatime")
        ui.button(icon="add", on_click=lambda: open_add_dialog()).props(
            "round dense unelevated"
        ).classes("bg-purple-600 text-white")

    with ui.row().classes("w-full items-center gap-2"):
        chips_row = ui.row().classes("gap-1 flex-grow")
        category_select = (
            ui.select(options=[all_categories], value=all_categories)
            .props("dark dense outlined")
            .classes("w-40")
        )
        sort_select = (
            ui.select(options=sort_choices, value=sort_choices[0])
            .props("dark dense outlined")
            .classes("w-40")
        )

    list_box = (
        ui.column()
        .classes("w-full gap-0")
        .style("flex: 1; min-height: 80px; overflow-y: auto;")
    )
    with ui.row().classes("w-full items-center justify-between"):
        count_label = ui.label("").classes("text-xs text-gray-400")
        hover_label = ui.label("").classes("text-xs text-gray-400")
    timer_holder = ui.element("div")

    def get_entry(project):
        entry = state["stats"].get(project.get("hackatime_project"))
        if entry and entry["found"]:
            return entry
        return None

    def matches(project):
        if state["status"] and project.get("status") != state["status"]:
            return False
        if state["category"] != all_categories:
            if project.get("category") != state["category"]:
                return False
        if not state["query"]:
            return True
        parts = [project.get("name"), project.get("category"), project.get("status")]
        parts += [project.get("hackatime_project")] + list(project.get("tags", []))
        for supply_id in project.get("supplies", []):
            item = get_item_by_id(supply_id)
            if item:
                parts.append(item["name"])
        return any(state["query"] in str(part).lower() for part in parts if part)

    def sort_projects(shown):
        def by_name(project):
            return project["name"].lower()

        def by_status(project):
            status = project.get("status")
            if status in project_statuses:
                return project_statuses.index(status)
            return len(project_statuses)

        def by_time(project):
            entry = get_entry(project)
            return entry["total_seconds"] if entry else 0

        def by_activity(project):
            entry = get_entry(project)
            return str(entry["last_active"] or "") if entry else ""

        shown.sort(key=by_name)
        if state["sort"] == "Status":
            shown.sort(key=by_status)
        elif state["sort"] == "Most time":
            shown.sort(key=by_time, reverse=True)
        elif state["sort"] == "Recently active":
            shown.sort(key=by_activity, reverse=True)
        return shown

    def set_hovered(project):
        hovered["id"] = project["id"]
        hover_label.text = f"Focused: {project['name']}"
        for listener in hovered["listeners"]:
            listener(project["id"])

    def clear_hovered():
        hovered["id"] = None
        hover_label.text = ""
        for listener in hovered["listeners"]:
            listener(None)

    def toggle_pin(project_id):
        pinned = hovered.get("pinned")
        hovered["pinned"] = None if pinned == project_id else project_id
        for listener in hovered["listeners"]:
            listener(project_id)
        refresh_rows()

    def time_text(project):
        if not project.get("hackatime_project"):
            return "Not linked", ""
        if not load_key():
            return "No key", ""
        entry = get_entry(project)
        if entry:
            return (
                format_duration(entry["total_seconds"]),
                f"{format_duration(entry['today_seconds'])} today, "
                f"{format_ago(entry['last_active'])}",
            )
        if state["message"]:
            return "Error", ""
        if project["hackatime_project"] in state["stats"]:
            return "No activity", ""
        return "Loading...", ""

    def refresh_rows():
        shown = sort_projects([p for p in projects if matches(p)])
        list_box.clear()
        with list_box:
            if not projects:
                ui.label("No projects yet. Press + to add your first one.").classes(
                    "text-sm text-gray-400 p-3"
                )
            elif not shown:
                ui.label("Nothing matches your filters.").classes(
                    "text-sm text-gray-400 p-3"
                )
            for project in shown:
                supplies = len(project.get("supplies", []))
                parts = [
                    project.get("status"),
                    project.get("category"),
                    f"{supplies} {'supply' if supplies == 1 else 'supplies'}",
                ]
                missing = count_out_of_stock(project)
                if missing:
                    parts.append(f"{missing} out of stock")
                total, detail = time_text(project)
                color = status_colors.get(project.get("status"), "var(--gy-muted)")
                row = ui.element("div").classes("gy-row")
                row.on(
                    "click",
                    lambda project_id=project["id"]: open_edit_dialog(project_id),
                )
                row.on("mouseenter", lambda project=project: set_hovered(project))
                row.on("mouseleave", lambda: clear_hovered())
                with row:
                    ui.element("div").style(
                        f"width: 10px; height: 10px; border-radius: 50%; "
                        f"flex-shrink: 0; background: {color};"
                    )
                    with ui.column().classes("gap-0 gy-row-main").style("flex: 1;"):
                        ui.label(project["name"]).classes("gy-row-title")
                        ui.label(" | ".join(p for p in parts if p)).classes(
                            "gy-row-meta"
                        )
                    with ui.column().classes("gap-0 items-end"):
                        ui.label(total).classes("gy-row-value").style(
                            "white-space: nowrap;"
                        )
                        if detail:
                            ui.label(detail).classes("gy-row-meta")
                    pinned = hovered.get("pinned") == project["id"]
                    pin = ui.button(icon="push_pin").props("flat round dense")
                    pin.classes("text-purple-300" if pinned else "text-gray-500")
                    pin.tooltip("Unpin" if pinned else "Pin to Coding Time")
                    pin.on(
                        "click.stop",
                        lambda project_id=project["id"]: toggle_pin(project_id),
                    )

        if len(shown) == len(projects):
            count_label.text = f"{len(projects)} projects"
        else:
            count_label.text = f"{len(shown)} of {len(projects)} projects"

    def set_status(name):
        state["status"] = name
        refresh_chips()
        refresh_rows()

    def refresh_chips():
        chips_row.clear()
        with chips_row:
            for name in [""] + project_statuses:
                chip = ui.label(name or "All").classes("gy-chip")
                if name == state["status"]:
                    chip.classes("gy-chip-active")
                chip.on("click", lambda name=name: set_status(name))

    def set_filter(key, value):
        state[key] = value
        refresh_rows()

    search_input.on_value_change(
        lambda e: set_filter("query", (e.value or "").strip().lower())
    )
    category_select.on_value_change(lambda e: set_filter("category", e.value))
    sort_select.on_value_change(lambda e: set_filter("sort", e.value))

    async def load_stats(force=False):
        key = load_key()
        names = linked_names()
        if not key or not names:
            return False
        try:
            state["stats"] = await get_project_stats(key, names, force=force)
            state["message"] = ""
        except HackatimeError as error:
            state["message"] = f"Hackatime: {error}"
        except Exception:
            state["message"] = "Hackatime: something unexpected went wrong."
        refresh_rows()
        if state["message"]:
            ui.notify(state["message"], color="negative")
        return not state["message"]

    async def refresh_click():
        if not load_key() or not linked_names():
            ui.notify("Add your API key and link a project first.", color="warning")
            return
        if await load_stats(force=True):
            ui.notify("Hackatime refreshed", color="positive")

    refresh_button.on_click(refresh_click)

    def refresh_widget():
        categories = [all_categories] + get_project_categories()
        if state["category"] not in categories:
            state["category"] = all_categories
        category_select.set_options(categories, value=state["category"])
        key = load_key()
        cached = peek_cached_stats(key, linked_names()) if key else None
        state["stats"] = cached or {}
        state["message"] = ""
        refresh_chips()
        refresh_rows()
        with timer_holder:
            ui.timer(0.1, load_stats, once=True)

    refreshers.append(refresh_widget)
    refresh_widget()
