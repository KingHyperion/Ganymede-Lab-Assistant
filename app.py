import sys
from multiprocessing import freeze_support

from nicegui import native, ui
from tab_inventory import render_inventory_tab
from tab_projects import render_projects_tab
from tab_ai import render_ai_tab
from github_button import add_github_button
from settings_panel import add_settings_panel
from theme import install_theme, accent_heading

freeze_support()


def build_page():
    install_theme()

    with ui.header().classes(
        "bg-gray-900 text-white items-center justify-between px-16"
    ):
        accent_heading("Ganymede:", "Lab Assistant", size="text-xl")
        model_badge = ui.label("").classes("text-sm text-purple-300")

    refreshers = []
    add_github_button()
    open_settings = add_settings_panel(refreshers)

    with ui.tabs().classes("w-full bg-gray-800 text-white") as tabs:
        inv_tab = ui.tab("Inventory", icon="inventory")
        proj_tab = ui.tab("Project Hub", icon="build")
        ai_tab = ui.tab("AI Assistant", icon="smart_toy")

    with ui.tab_panels(tabs, value=inv_tab).classes(
        "w-full p-6 bg-gray-900 text-white min-h-[80vh]"
    ):
        with ui.tab_panel(inv_tab):
            render_inventory_tab(refreshers)

        with ui.tab_panel(proj_tab):
            render_projects_tab(refreshers)

        with ui.tab_panel(ai_tab):
            render_ai_tab(model_badge, refreshers, open_settings)


if __name__ in {"__main__", "__mp_main__"}:
    if getattr(sys, "frozen", False):
        ui.run(
            build_page,
            title="Ganymede: Lab Assistant",
            port=native.find_open_port(),
            reload=False,
        )
    else:
        ui.run(build_page, title="Ganymede: Lab Assistant", port=8080, reload=True)
