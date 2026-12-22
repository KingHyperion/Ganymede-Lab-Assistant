from nicegui import ui
from store import read_settings_file, write_settings_file
from theme import (
    themes,
    default_theme,
    accent_choices,
    theme_variables,
    apply_theme_live,
)
from layout import get_layout, set_layout


def build_appearance_section():
    saved = read_settings_file()
    state = {
        "theme": saved.get("theme", default_theme),
        "accent": saved.get("accent", ""),
    }
    if state["theme"] not in themes:
        state["theme"] = default_theme

    theme_cards = {}
    accent_swatches = {}

    ui.label("Appearance").classes("text-lg font-bold")

    ui.label("Layout").classes("text-sm text-gray-400 mt-2")
    ui.toggle(
        {"dashboard": "Dashboard", "classic": "Classic tabs"},
        value=get_layout(),
        on_change=lambda e: set_layout(e.value),
    )
    ui.label(
        "The dashboard is being built step by step. Classic tabs has every feature in the meantime."
    ).classes("text-xs text-gray-500")

    ui.label("Theme").classes("text-sm text-gray-400 mt-2")
    with ui.row().classes("w-full gap-2"):
        for value, theme in themes.items():
            card = (
                ui.card()
                .classes("p-3 gap-2")
                .style(
                    f"width: calc(50% - 4px); cursor: pointer; background: {theme['darker']} !important; "
                    f"color: {theme['content']}; border-radius: 12px;"
                )
            )
            card.on("click", lambda value=value: pick_theme(value))
            with card:
                with ui.row().classes("gap-1 no-wrap"):
                    for key in ("dark", "darkless", "primary", "content"):
                        ui.element("div").style(
                            f"width: 16px; height: 16px; border-radius: 50%; background: {theme[key]}; "
                            "border: 1px solid rgba(255, 255, 255, 0.2);"
                        )
                ui.label(theme["label"]).classes("text-sm font-bold").style(
                    f"color: {theme['content']} !important;"
                )
            theme_cards[value] = card

    ui.label("Accent color").classes("text-sm text-gray-400 mt-4")
    with ui.row().classes("w-full items-center gap-2"):
        default_swatch = (
            ui.button("Theme default", on_click=lambda: pick_accent(""))
            .props("flat no-caps dense")
            .classes("text-white")
        )
        accent_swatches[""] = default_swatch
        for name, color in accent_choices.items():
            swatch = ui.element("div").style(
                f"width: 28px; height: 28px; border-radius: 50%; background: {color}; cursor: pointer;"
            )
            swatch.tooltip(name)
            swatch.on("click", lambda color=color: pick_accent(color))
            accent_swatches[color] = swatch

    def show_selection():
        for value, card in theme_cards.items():
            if value == state["theme"]:
                card.style("outline: 2px solid var(--gy-primary); outline-offset: 1px;")
            else:
                card.style("outline: 2px solid transparent; outline-offset: 1px;")
        for color, swatch in accent_swatches.items():
            if color == state["accent"]:
                swatch.style("outline: 2px solid var(--gy-text); outline-offset: 2px;")
            else:
                swatch.style("outline: 2px solid transparent; outline-offset: 2px;")

    def apply_choice():
        apply_theme_live(theme_variables(state["theme"], state["accent"]))
        data = read_settings_file()
        data["theme"] = state["theme"]
        data["accent"] = state["accent"]
        write_settings_file(data)
        show_selection()

    def pick_theme(value):
        state["theme"] = value
        apply_choice()

    def pick_accent(color):
        state["accent"] = color
        apply_choice()

    show_selection()
