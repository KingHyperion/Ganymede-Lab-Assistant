from nicegui import ui
from inventory import projects
from store import read_settings_file, write_settings_file
from theme import default_theme, theme_variables
from hackatime import HackatimeError, load_key, format_duration
from hackatime_stats import ranges, get_dashboard

views = ["Projects", "Daily", "Languages"]
default_goal = 60
duration_js = (
    "(s) => { const h = Math.floor(s / 3600); const m = Math.floor((s % 3600) / 60);"
    " return h ? h + 'h ' + m + 'm' : m + 'm'; }"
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


def stat_card(title):
    with (
        ui.column()
        .classes("gap-0 p-2")
        .style(
            "flex: 1; min-width: 90px; border-radius: 12px;"
            "background: var(--gy-surface-2);"
        )
    ):
        ui.label(title).classes("text-xs text-gray-400")
        value = ui.label("-").classes("text-lg font-bold ellipsis w-full")
    return value


def render_hackatime_widget(refreshers, hovered):
    state = {
        "range": "7 days",
        "view": views[0],
        "data": None,
        "message": "",
        "look": None,
    }

    with ui.row().classes("w-full items-center gap-2"):
        range_toggle = ui.toggle(list(ranges), value=state["range"]).props(
            "dense unelevated no-caps"
        )
        ui.space()
        goal_button = ui.button(icon="flag").props("round dense flat")
        goal_button.tooltip("Set daily goal")
        refresh_button = ui.button(icon="refresh").props("round dense flat")
        refresh_button.tooltip("Refresh")

    with ui.row().classes("w-full gap-2"):
        total_label = stat_card("Total")
        today_label = stat_card("Today")
        streak_label = stat_card("Streak")
        top_label = stat_card("Top project")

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

    def focused_name():
        for project in projects:
            if project["id"] == hovered["id"]:
                return project.get("hackatime_project")
        return None

    def draw_chart():
        chart_box.clear()
        data = state["data"]
        with chart_box:
            if data is None:
                ui.label(state["message"] or "Loading...").classes(
                    "text-sm text-gray-400 p-3"
                )
                return
            colors = current_colors()
            if state["view"] == "Daily":
                days = 7 if ranges[state["range"]] in (1, 7) else 30
                options = daily_options(colors, data["daily"], days, load_goal() * 60)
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

    def show():
        data = state["data"]
        goal = load_goal()
        if data is None:
            for label in (total_label, today_label, streak_label, top_label):
                label.text = "-"
            goal_label.text = f"Daily goal: {format_duration(goal * 60)}"
            goal_bar.value = 0
        else:
            today = list(data["daily"].values())[-1]
            total_label.text = format_duration(data["total"])
            today_label.text = format_duration(today)
            days = data["streak"]
            streak_label.text = f"{days} {'day' if days == 1 else 'days'}"
            top = data["projects"]
            top_label.text = top[0]["name"] if top else "None"
            done = today >= goal * 60
            goal_label.text = (
                f"Daily goal: {format_duration(today)} of "
                f"{format_duration(goal * 60)}" + (" - reached!" if done else "")
            )
            goal_bar.value = min(today / (goal * 60), 1)
        draw_chart()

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
        show()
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
        if await load(force=True):
            ui.notify("Hackatime refreshed", color="positive")

    def on_hover(project_id):
        if state["view"] == "Projects" and state["data"] is not None:
            draw_chart()

    def check_theme():
        colors = current_colors()
        if state["look"] != colors:
            state["look"] = colors
            draw_chart()

    range_toggle.on_value_change(lambda e: set_range(e.value))
    view_toggle.on_value_change(lambda e: set_view(e.value))
    goal_button.on_click(open_goal)
    refresh_button.on_click(refresh_click)
    hovered["listeners"].append(on_hover)

    state["look"] = current_colors()
    ui.timer(2.0, check_theme)
    refreshers.append(start_load)
    start_load()
