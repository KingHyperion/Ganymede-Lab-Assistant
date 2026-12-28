from nicegui import ui
from config import app_name, app_version, repo_url
from store import data_dir
from settings_ai import build_ai_section
from settings_appearance import build_appearance_section
from settings_hackatime import build_hackatime_section
from settings_network import build_network_section, is_host_computer

panel_width = "440px"


def section_tab(name):
    return ui.tab(name).style("padding: 0 10px;")


def placeholder_section(title, note):
    ui.label(title).classes("text-lg font-bold")
    ui.label(note).classes("text-sm text-gray-400")


def add_settings_panel(refreshers):
    state = {"open": False, "full": False}

    gear = (
        ui.button(icon="settings", on_click=lambda: open_panel())
        .props("round flat size=lg")
        .classes("text-white")
        .style("position: fixed; left: 16px; bottom: 16px; z-index: 2500;")
    )

    panel = (
        ui.column()
        .classes("gap-0 no-wrap")
        .style(
            "position: fixed; top: 0; left: 0; bottom: 0; max-width: 100vw; "
            "z-index: 3000; background: var(--gy-surface, #17171d); color: var(--gy-text, #f5f5f5); overflow: hidden;"
        )
    )

    with panel:
        with (
            ui.row()
            .classes("w-full items-center justify-between no-wrap p-4")
            .style("border-bottom: 1px solid var(--gy-border, #333238);")
        ):
            ui.label("Settings").classes("text-xl font-bold")
            with ui.row().classes("items-center gap-1 no-wrap"):
                expand_button = ui.button(
                    icon="open_in_full", on_click=lambda: toggle_full()
                ).props("flat round dense")
                ui.button(icon="close", on_click=lambda: close_panel()).props(
                    "flat round dense"
                )

        with (
            ui.column()
            .classes("w-full no-wrap")
            .style("flex: 1; overflow-y: auto; padding: 16px;")
        ):
            with (
                ui.tabs()
                .props("dense no-caps align=left outside-arrows mobile-arrows")
                .classes("w-full")
            ) as section_tabs:
                appearance_tab = section_tab("Appearance")
                ai_tab = section_tab("AI")
                hackatime_tab = section_tab("Hackatime")
                network_tab = section_tab("Network")
                data_tab = section_tab("Data")
                about_tab = section_tab("About")

            with ui.tab_panels(section_tabs, value=appearance_tab).classes(
                "w-full bg-transparent text-white"
            ):
                with ui.tab_panel(appearance_tab):
                    build_appearance_section()

                with ui.tab_panel(ai_tab):
                    if is_host_computer():
                        build_ai_section(refreshers)
                    else:
                        placeholder_section(
                            "AI", "Only the host computer can change this."
                        )

                with ui.tab_panel(hackatime_tab):
                    if is_host_computer():
                        build_hackatime_section(refreshers)
                    else:
                        placeholder_section(
                            "Hackatime", "Only the host computer can change this."
                        )

                with ui.tab_panel(network_tab):
                    if is_host_computer():
                        build_network_section()
                    else:
                        placeholder_section(
                            "Network", "Only the host computer can change this."
                        )

                with ui.tab_panel(data_tab):
                    ui.label("Data").classes("text-lg font-bold")
                    ui.label(
                        "Your inventory, projects, settings, and saved chats are stored in:"
                    ).classes("text-sm text-gray-400")
                    ui.label(data_dir()).classes("text-sm font-mono break-all")

                with ui.tab_panel(about_tab):
                    ui.label(app_name).classes("text-lg font-bold")
                    ui.label(f"Version {app_version}").classes("text-sm text-gray-400")
                    ui.link("Project on GitHub", repo_url, new_tab=True).classes(
                        "text-purple-300"
                    )

    def apply_state():
        if state["open"]:
            panel.style(
                "transform: translateX(0); visibility: visible; "
                "box-shadow: 4px 0 24px rgba(0, 0, 0, 0.45); "
                "transition: transform 0.25s ease, width 0.25s ease, visibility 0s linear 0s;"
            )
        else:
            panel.style(
                "transform: translateX(-100%); visibility: hidden; box-shadow: none; "
                "transition: transform 0.25s ease, width 0.25s ease, visibility 0s linear 0.25s;"
            )
        panel.style("width: 100vw;" if state["full"] else f"width: {panel_width};")
        gear.set_visibility(not state["open"])
        if state["full"]:
            expand_button.props("icon=close_fullscreen")
        else:
            expand_button.props("icon=open_in_full")

    def open_panel():
        state["open"] = True
        apply_state()

    def close_panel():
        state["open"] = False
        state["full"] = False
        apply_state()

    def toggle_full():
        state["full"] = not state["full"]
        apply_state()

    def handle_key(e):
        if not e.action.keydown or not e.key.escape:
            return
        if state["full"]:
            state["full"] = False
        elif state["open"]:
            state["open"] = False
        apply_state()

    section_tab_map = {
        "Appearance": appearance_tab,
        "AI": ai_tab,
        "Hackatime": hackatime_tab,
        "Network": network_tab,
        "Data": data_tab,
        "About": about_tab,
    }

    def open_section(name):
        tab = section_tab_map.get(name)
        if tab is not None:
            section_tabs.set_value(tab)
        open_panel()

    ui.keyboard(on_key=handle_key)
    apply_state()
    return open_section
