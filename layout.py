from nicegui import ui
from store import read_settings_file, write_settings_file
from theme import accent_heading
from widget_projects import render_projects_widget
from widget_inventory import render_inventory_widget


def get_layout():
    layout = read_settings_file().get("layout", "dashboard")
    return layout if layout in ("dashboard", "classic") else "dashboard"


def set_layout(name):
    data = read_settings_file()
    data["layout"] = name
    write_settings_file(data)
    ui.navigate.reload()


def widget_card(css_class, before, accent, after=""):
    card = ui.element("div").classes(f"gy-widget {css_class}")
    with card:
        accent_heading(before, accent, after, size="text-xl")
    return card


def placeholder_body(note):
    with (
        ui.column()
        .classes("w-full items-center justify-center gap-3")
        .style("flex: 1; min-height: 120px;")
    ):
        ui.label(note).classes("text-sm text-gray-400 text-center")
        ui.button(
            "Open Classic view",
            icon="grid_view",
            on_click=lambda: set_layout("classic"),
        ).props("flat no-caps").classes("text-purple-300")


def build_dashboard(refreshers):
    hovered = {"id": None, "listeners": []}

    with ui.element("div").classes("gy-dashboard"):
        with widget_card("gy-widget-projects", "Your", "Projects"):
            render_projects_widget(refreshers, hovered)

        with widget_card("gy-widget-hackatime", "Coding", "Time"):
            placeholder_body(
                "Hackatime stats and graphs will be added in a future update."
            )

        with widget_card("gy-widget-inventory", "Workshop", "Inventory"):
            render_inventory_widget(refreshers)
