import sys
from multiprocessing import freeze_support

from nicegui import native, ui
from tab_inventory import render_inventory_tab
from tab_projects import render_projects_tab
from tab_ai import render_ai_tab
from github_button import add_github_button
from settings_panel import add_settings_panel
from settings_network import get_network, get_host, port_is_free
from theme import install_theme, accent_heading
from layout import get_layout, build_dashboard
from ai import load_settings, describe_model

freeze_support()


def build_classic_layout(refreshers, model_badge, open_settings):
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


def build_page():
    install_theme()

    with ui.header().classes(
        "bg-gray-900 text-white items-center justify-between pl-6 pr-16"
    ):
        accent_heading("Ganymede:", "Lab Assistant", size="text-xl")
        model_badge = ui.label("").classes("text-sm text-purple-300")

    refreshers = []

    def refresh_badge():
        model_badge.text = describe_model(load_settings())

    refreshers.append(refresh_badge)
    refresh_badge()

    add_github_button()
    open_settings = add_settings_panel(refreshers)

    if get_layout() == "classic":
        build_classic_layout(refreshers, model_badge, open_settings)
    else:
        build_dashboard(refreshers)


if __name__ in {"__main__", "__mp_main__"}:
    lan_access, port = get_network()
    host = get_host(lan_access)
    if getattr(sys, "frozen", False):
        if not port_is_free(host, port):
            port = native.find_open_port()
        ui.run(
            build_page,
            title="Ganymede: Lab Assistant",
            host=host,
            port=port,
            reload=False,
        )
    else:
        ui.run(
            build_page,
            title="Ganymede: Lab Assistant",
            host=host,
            port=port,
            reload=True,
        )
