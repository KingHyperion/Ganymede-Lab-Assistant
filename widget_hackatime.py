from nicegui import ui
from inventory import projects
from store import read_settings_file, write_settings_file
from theme import default_theme, theme_variables
from hackatime import HackatimeError, load_key, format_duration
from hackatime_stats import ranges, get_dashboard, get_project, peek_project

views = ["Projects", "Daily", "Languages"]
default_goal = 60
duration_js = (
    "(s) => { const h = Math.floor(s / 3600); const m = Math.floor((s % 3600) / 60);"
    " const x = s % 60; return (h ? h + 'h ' : '') + (h || m ? m + 'm ' : '') + x + 's'; }"
)


def load_goal():
    goal = read_settings_file().get("hackatime_goal_minutes", default_goal)
    if isinstance(goal, int) and 0 < goal <= 1440:
        return goal
    return default_goal


def save_goal(minutes):
    data = read_settings_file()
    data["hackatime_goal_minutes"] = minutes
    write_settings_file(data)


def current_colors():
    settings = read_settings_file()
    return theme_variables(
        settings.get("theme", default_theme), settings.get("accent", "")
    )


def base_options(colors):
    return {
        "backgroundColor": "transparent",
        "textStyle": {"color": colors["--gy-text"]},
        "tooltip": {
            "trigger": "item",
            "backgroundColor": colors["--gy-surface-2"],
            "borderColor": colors["--gy-border"],
            "textStyle": {"color": colors["--gy-text"]},
            ":valueFormatter": duration_js,
        },
    }


def time_axis(colors):
    return {
        "type": "value",
        "axisLabel": {
            "color": colors["--gy-muted"],
            ":formatter": "(s) => +(s / 3600).toFixed(1) + 'h'",
        },
        "splitLine": {"lineStyle": {"color": colors["--gy-border"]}},
    }


def name_axis(colors, names):
    return {
        "type": "category",
        "data": names,
        "axisLabel": {"color": colors["--gy-muted"]},
        "axisLine": {"lineStyle": {"color": colors["--gy-border"]}},
    }


def projects_options(colors, items, focused):
    items = items[:8]
    names = [item["name"] for item in items]
    bars = []
    for item in items:
        faded = focused in names and item["name"] != focused
        bars.append(
            {
                "value": item["total_seconds"],
                "itemStyle": {"opacity": 0.25 if faded else 1},
            }
        )
    options = base_options(colors)
    y_axis = name_axis(colors, names)
    y_axis["inverse"] = True
    y_axis["axisLabel"].update({"width": 110, "overflow": "truncate"})
    options.update(
        {
            "grid": {
                "left": 8,
                "right": 24,
                "top": 8,
                "bottom": 8,
                "containLabel": True,
            },
            "xAxis": time_axis(colors),
            "yAxis": y_axis,
            "series": [
                {
                    "type": "bar",
                    "data": bars,
                    "itemStyle": {
                        "color": colors["--gy-primary"],
                        "borderRadius": [0, 6, 6, 0],
                    },
                }
            ],
        }
    )
    return options


def daily_options(colors, daily, days, goal_seconds):
    shown = list(daily.items())[-days:]
    bars = []
    for day, seconds in shown:
        color = "--gy-success" if seconds >= goal_seconds else "--gy-primary"
        bars.append({"value": seconds, "itemStyle": {"color": colors[color]}})
    options = base_options(colors)
    options.update(
        {
            "grid": {
                "left": 8,
                "right": 16,
                "top": 16,
                "bottom": 8,
                "containLabel": True,
            },
            "xAxis": name_axis(colors, [day.strftime("%d %b") for day, s in shown]),
            "yAxis": time_axis(colors),
            "series": [
                {
                    "type": "bar",
                    "data": bars,
                    "itemStyle": {"borderRadius": [4, 4, 0, 0]},
                    "markLine": {
                        "symbol": "none",
                        "silent": True,
                        "label": {"show": False},
                        "lineStyle": {"color": colors["--gy-warning"]},
                        "data": [{"yAxis": goal_seconds}],
                    },
                }
            ],
        }
    )
    return options


def languages_options(colors, items):
    slices = [
        {"name": item["name"], "value": item["total_seconds"]} for item in items[:7]
    ]
    rest = sum(item["total_seconds"] for item in items[7:])
    if rest:
        slices.append({"name": "Everything else", "value": rest})
    options = base_options(colors)
    options.update(
        {
            "legend": {
                "orient": "vertical",
                "right": 0,
                "top": "middle",
                "textStyle": {"color": colors["--gy-muted"]},
            },
            "series": [
                {
                    "type": "pie",
                    "radius": ["50%", "80%"],
                    "center": ["35%", "50%"],
                    "label": {"show": False},
                    "data": slices,
                }
            ],
        }
    )
    return options


def describe_change(total, previous, range_name):
    if previous is None:
        return ""
    label = "yesterday" if range_name == "Today" else f"previous {range_name}"
    if not previous:
        return f"no time in {label}" if range_name != "Today" else "no time yesterday"
    change = round((total - previous) / previous * 100)
    if change == 0:
        return f"same as {label}"
    return f"{'up' if change > 0 else 'down'} {abs(change)}% vs {label}"


def stat_card(title):
    with (
        ui.column()
        .classes("gap-0 p-2")
        .style(
            "flex: 1; min-width: 90px; border-radius: 12px;"
            "background: var(--gy-surface-2);"
        )
    ):
        heading = ui.label(title).classes("text-xs text-gray-400")
        value = ui.label("-").classes("text-lg font-bold ellipsis w-full")
    return heading, value


def render_hackatime_widget(refreshers, hovered):
    state = {
        "range": "7 days",
        "view": views[0],
        "data": None,
        "message": "",
        "look": None,
        "focus": None,
        "project": None,
        "note": "",
        "request": 0,
    }
    hovered.setdefault("pinned", None)

    with ui.row().classes("w-full items-center gap-2"):
        range_toggle = ui.toggle(list(ranges), value=state["range"]).props(
            "dense unelevated no-caps"
        )
        ui.space()
        goal_button = ui.button(icon="flag").props("round dense flat")
        goal_button.tooltip("Set daily goal")
        refresh_button = ui.button(icon="refresh").props("round dense flat")
        refresh_button.tooltip("Refresh")

    with ui.row().classes("w-full items-center justify-between no-wrap"):
        focus_label = ui.label("").classes("text-sm font-bold ellipsis")
        unpin_button = ui.button("Unpin", icon="push_pin").props("flat dense no-caps")

    with ui.row().classes("w-full gap-2"):
        total_heading, total_label = stat_card("Total")
        today_heading, today_label = stat_card("Today")
        streak_heading, streak_label = stat_card("Streak")
        top_heading, top_label = stat_card("Top project")
    detail_label = (
        ui.label("").classes("text-xs text-gray-400").style("min-height: 16px;")
    )

    with ui.column().classes("w-full gap-1"):
        goal_label = ui.label("").classes("text-xs text-gray-400")
        goal_bar = ui.linear_progress(value=0, show_value=False).props("rounded")

    view_toggle = ui.toggle(views, value=state["view"]).props("dense flat no-caps")
    chart_box = ui.column().classes("w-full").style("min-height: 230px;")
    timer_holder = ui.element("div")

    with ui.dialog() as goal_dialog, ui.card().classes("bg-gray-800 w-72"):
        ui.label("Daily goal").classes("text-lg font-bold")
        goal_input = (
            ui.number(label="Minutes per day", min=1, max=1440, format="%d")
            .props("dark")
            .classes("w-full")
        )
        ui.button("Save", on_click=lambda: save_goal_click()).classes(
            "bg-purple-600 text-white"
        )

    def focused_project():
        if hovered["pinned"] not in [p["id"] for p in projects]:
            hovered["pinned"] = None
        wanted = hovered["pinned"] or hovered["id"]
        for project in projects:
            if project["id"] == wanted:
                return project
        return None

    def focused_name():
        project = focused_project()
        return project.get("hackatime_project") if project else None

    def draw_chart():
        chart_box.clear()
        data = state["data"]
        with chart_box:
            if state["focus"] and state["view"] != "Projects":
                data = state["project"]
                if data is None:
                    ui.label(state["note"]).classes("text-sm text-gray-400 p-3")
                    return
            if data is None:
                ui.label(state["message"] or "Loading...").classes(
                    "text-sm text-gray-400 p-3"
                )
                return
            colors = current_colors()
            if state["view"] == "Daily":
                days = 7 if ranges[state["range"]] in (1, 7) else 30
                goal = load_goal() * 60
                options = daily_options(colors, data["daily"], days, goal)
            else:
                key = state["view"].lower()
                if not data[key]:
                    ui.label("No coding time in this range.").classes(
                        "text-sm text-gray-400 p-3"
                    )
                    return
                if state["view"] == "Projects":
                    options = projects_options(colors, data[key], focused_name())
                else:
                    options = languages_options(colors, data[key])
            ui.echart(options).classes("w-full").style("height: 230px;")

    def show_cards(data):
        headings = ["Total", "Today", "Streak", "Top project"]
        if state["focus"]:
            headings[3] = "Top language"
        for label, text in zip(
            (total_heading, today_heading, streak_heading, top_heading), headings
        ):
            label.text = text
        if data is None:
            for label in (total_label, today_label, streak_label, top_label):
                label.text = "-"
            return
        total_label.text = format_duration(data["total"])
        today_label.text = format_duration(list(data["daily"].values())[-1])
        days = data["streak"]
        streak_label.text = f"{days} {'day' if days == 1 else 'days'}"
        top = data["languages"] if state["focus"] else data["projects"]
        top_label.text = top[0]["name"] if top else "None"

    def show():
        overall = state["data"]
        goal = load_goal() * 60
        project = focused_project()
        unpin_button.set_visibility(hovered["pinned"] is not None)
        focus_label.text = (
            project["name"] if state["focus"] and project else "All projects"
        )
        data = state["project"] if state["focus"] else overall
        show_cards(data)

        detail_label.text = ""
        if state["focus"] and data is None:
            detail_label.text = state["note"]
        elif state["focus"]:
            parts = []
            if overall and overall["total"]:
                share = min(round(data["total"] / overall["total"] * 100), 100)
                parts.append(f"{share}% of your coding")
            change = describe_change(data["total"], data["previous"], state["range"])
            if change:
                parts.append(change)
            detail_label.text = " | ".join(parts)

        if overall is None:
            goal_label.text = f"Daily goal: {format_duration(goal)}"
            goal_bar.value = 0
        else:
            today = list(overall["daily"].values())[-1]
            done = today >= goal
            goal_label.text = (
                f"Daily goal: {format_duration(today)} of "
                f"{format_duration(goal)}" + (" - reached!" if done else "")
            )
            goal_bar.value = min(today / goal, 1)
        draw_chart()

    async def load_project(request, force=False):
        if request != state["request"]:
            return
        name = focused_name()
        wanted = state["range"]
        try:
            data = await get_project(load_key(), name, wanted, force=force)
            note = ""
        except HackatimeError as error:
            data = None
            note = f"Hackatime: {error}"
        except Exception:
            data = None
            note = "Hackatime: something unexpected went wrong."
        if request != state["request"]:
            return
        state["project"] = data
        state["note"] = note
        show()

    def update_focus():
        project = focused_project()
        state["request"] += 1
        request = state["request"]
        state["focus"] = project["id"] if project else None
        state["project"] = None
        state["note"] = ""
        if project:
            name = project.get("hackatime_project")
            key = load_key()
            if not name:
                state["note"] = "Not linked to a Hackatime project."
            elif not key:
                state["note"] = "Add your API key in Settings > Hackatime."
            else:
                state["project"] = peek_project(key, name, state["range"])
                if state["project"] is None:
                    state["note"] = "Loading..."
                    with timer_holder:
                        ui.timer(0.4, lambda: load_project(request), once=True)
        show()

    def unpin():
        hovered["pinned"] = None
        for listener in hovered["listeners"]:
            listener(hovered["id"])
        for refresh in refreshers:
            if refresh is not start_load:
                refresh()

    async def load(force=False):
        key = load_key()
        wanted = state["range"]
        if not key:
            state["data"] = None
            state["message"] = "Add your API key in Settings > Hackatime."
            show()
            return False
        try:
            data = await get_dashboard(key, wanted, force=force)
            message = ""
        except HackatimeError as error:
            data = None
            message = f"Hackatime: {error}"
        except Exception:
            data = None
            message = "Hackatime: something unexpected went wrong."
        if wanted != state["range"]:
            return False
        state["data"] = data
        state["message"] = message
        show()
        return data is not None

    def start_load():
        state["data"] = None
        state["message"] = ""
        update_focus()
        with timer_holder:
            ui.timer(0.1, load, once=True)

    def set_range(value):
        state["range"] = value
        start_load()

    def set_view(value):
        state["view"] = value
        draw_chart()

    def open_goal():
        goal_input.value = load_goal()
        goal_dialog.open()

    def save_goal_click():
        value = goal_input.value
        if value is None or value != int(value) or not 1 <= value <= 1440:
            ui.notify("Enter whole minutes from 1 to 1440.", color="negative")
            return
        save_goal(int(value))
        goal_dialog.close()
        show()

    async def refresh_click():
        loaded = await load(force=True)
        if state["focus"] and focused_name() and load_key():
            state["request"] += 1
            await load_project(state["request"], force=True)
        if loaded:
            ui.notify("Hackatime refreshed", color="positive")

    def on_hover(project_id):
        project = focused_project()
        if (project["id"] if project else None) != state["focus"]:
            update_focus()

    def check_theme():
        colors = current_colors()
        if state["look"] != colors:
            state["look"] = colors
            draw_chart()

    range_toggle.on_value_change(lambda e: set_range(e.value))
    view_toggle.on_value_change(lambda e: set_view(e.value))
    goal_button.on_click(open_goal)
    refresh_button.on_click(refresh_click)
    unpin_button.on_click(unpin)
    hovered["listeners"].append(on_hover)

    state["look"] = current_colors()
    ui.timer(2.0, check_theme)
    refreshers.append(start_load)
    start_load()
