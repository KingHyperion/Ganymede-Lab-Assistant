# Themes ported from the Hackatime dashboard (hackclub/hackatime, config/themes.yml, MIT license).
# Only the dark themes have been added for now, the light ones come with light mode.
import json
import os
import re

from nicegui import app, ui
from store import read_settings_file, resource_path

font_family_name = "Ganymede Sans"
font_file = "figtree-latin-wght-normal.woff2"
font_fallbacks = (
    '"Phantom Sans", system-ui, -apple-system, "Segoe UI", Roboto, '
    '"Helvetica Neue", Arial, sans-serif'
)

default_theme = "midnight"

accent_choices = {
    "Red": "#ec3750",
    "Orange": "#ff8c37",
    "Yellow": "#f1c40f",
    "Green": "#33d6a6",
    "Cyan": "#5bc0de",
    "Blue": "#338eda",
    "Purple": "#a633d6",
}

themes = {
    "standard": {
        "label": "Classic",
        "description": "The classic Hackatime look.",
        "darker": "#1f1617",
        "dark": "#2a1f21",
        "darkless": "#4a2d31",
        "primary": "#c8394f",
        "content": "#f3ecee",
        "info": "#5bc0de",
        "success": "#33d6a6",
        "warning": "#f1c40f",
        "border": "#5a3f44",
        "on_primary": "#ffffff",
    },
    "midnight": {
        "label": "Midnight",
        "description": "Neutral charcoal with Hack Club red.",
        "darker": "#121217",
        "dark": "#17171d",
        "darkless": "#252429",
        "primary": "#ec3750",
        "content": "#f5f5f5",
        "info": "#5bc0de",
        "success": "#33d6a6",
        "warning": "#f1c40f",
        "border": "#333238",
        "on_primary": "#ffffff",
    },
    "neon": {
        "label": "Neon",
        "description": "Dark with a neon green primary.",
        "darker": "#050505",
        "dark": "#101312",
        "darkless": "#242a28",
        "primary": "#d7ff6a",
        "content": "#e8eee9",
        "info": "#6fd7ff",
        "success": "#7dfc6a",
        "warning": "#ffd166",
        "border": "#2b3532",
        "on_primary": "#13160d",
    },
    "catppuccin_mocha": {
        "label": "Catppuccin Mocha",
        "description": "Warm purple-tinted dark.",
        "darker": "#11111b",
        "dark": "#181825",
        "darkless": "#313244",
        "primary": "#cba6f7",
        "content": "#cdd6f4",
        "info": "#89b4fa",
        "success": "#a6e3a1",
        "warning": "#f9e2af",
        "border": "#585b70",
        "on_primary": "#1e1e2e",
    },
    "gruvbox_dark": {
        "label": "Gruvbox Dark",
        "description": "Retro warm dark tones.",
        "darker": "#1d2021",
        "dark": "#282828",
        "darkless": "#3c3836",
        "primary": "#d8a657",
        "content": "#ebdbb2",
        "info": "#83a598",
        "success": "#b8bb26",
        "warning": "#fabd2f",
        "border": "#665c54",
        "on_primary": "#1d2021",
    },
    "github_dark": {
        "label": "GitHub Dark",
        "description": "GitHub's classic dark palette.",
        "darker": "#1b1f23",
        "dark": "#1f2428",
        "darkless": "#2f363d",
        "primary": "#0366d6",
        "content": "#e1e4e8",
        "info": "#79b8ff",
        "success": "#34d058",
        "warning": "#ffab70",
        "border": "#444d56",
        "on_primary": "#ffffff",
    },
    "nord": {
        "label": "Nord",
        "description": "Arctic blue-gray contrast.",
        "darker": "#2e3440",
        "dark": "#3b4252",
        "darkless": "#434c5e",
        "primary": "#88c0d0",
        "content": "#e5e9f0",
        "info": "#81a1c1",
        "success": "#a3be8c",
        "warning": "#ebcb8b",
        "border": "#5e6878",
        "on_primary": "#2e3440",
    },
    "rose": {
        "label": "Rose Pine",
        "description": "Rose Pine inspired dark.",
        "darker": "#191724",
        "dark": "#1f1d2e",
        "darkless": "#26233a",
        "primary": "#eb6f92",
        "content": "#e0def4",
        "info": "#9ccfd8",
        "success": "#31748f",
        "warning": "#f6c177",
        "border": "#3d3b52",
        "on_primary": "#191724",
    },
    "amoled": {
        "label": "AMOLED",
        "description": "Pure black for the darkest dark mode.",
        "darker": "#000000",
        "dark": "#000000",
        "darkless": "#121212",
        "primary": "#00e5ff",
        "content": "#ffffff",
        "info": "#448aff",
        "success": "#00e676",
        "warning": "#ffea00",
        "border": "#1e1e1e",
        "on_primary": "#000000",
    },
}


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def mix_colors(color_a, color_b, amount):
    a = hex_to_rgb(color_a)
    b = hex_to_rgb(color_b)
    mixed = [round(a[i] * amount + b[i] * (1 - amount)) for i in range(3)]
    return "#{:02x}{:02x}{:02x}".format(*mixed)


def readable_text(background):
    r, g, b = hex_to_rgb(background)
    brightness = (r * 299 + g * 587 + b * 114) / 1000
    return "#111111" if brightness > 150 else "#ffffff"


hex_color = re.compile(r"^#[0-9a-fA-F]{6}$")


def theme_color(theme_value, key):
    theme = themes.get(theme_value) or themes[default_theme]
    value = theme.get(key, "")
    if hex_color.match(str(value)):
        return value
    fallback = themes[default_theme][key]
    print(
        f"[theme] '{theme_value}' has an invalid '{key}' color ({value!r}); using {fallback}."
    )
    return fallback


def theme_variables(theme_value, accent=""):
    if not hex_color.match(str(accent)):
        accent = ""

    def get(key):
        return theme_color(theme_value, key)

    primary = accent or get("primary")
    on_primary = readable_text(primary) if accent else get("on_primary")
    return {
        "--gy-bg": get("darker"),
        "--gy-surface": get("dark"),
        "--gy-surface-2": get("darkless"),
        "--gy-text": get("content"),
        "--gy-muted": mix_colors(get("content"), get("dark"), 0.62),
        "--gy-border": get("border"),
        "--gy-primary": primary,
        "--gy-on-primary": on_primary,
        "--gy-info": get("info"),
        "--gy-success": get("success"),
        "--gy-warning": get("warning"),
        "--gy-danger": "#ec3750",
        "--q-primary": primary,
        "--q-dark": get("dark"),
        "--q-dark-page": get("darker"),
        "--q-positive": get("success"),
        "--q-negative": "#ec3750",
        "--q-info": get("info"),
        "--q-warning": get("warning"),
    }


def build_css():
    return f"""
@font-face {{
  font-family: '{font_family_name}';
  src: url('/fonts/{font_file}') format('woff2');
  font-weight: 200 1000;
  font-style: normal;
  font-display: swap;
}}
body {{
  font-family: '{font_family_name}', {font_fallbacks};
  background: var(--gy-bg);
  color: var(--gy-text);
}}
.q-card {{ border: 1px solid var(--gy-border); box-shadow: none; }}

.gy-dashboard {{
  display: grid;
  width: 100%;
  gap: 20px;
  grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr) minmax(0, 1fr);
  height: calc(100vh - 150px);
  min-height: 560px;
}}
.gy-widget {{
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
  padding: 22px 26px;
  overflow: auto;
  background: var(--gy-surface);
  border: 1px solid var(--gy-border);
  border-radius: 24px;
}}
.gy-widget-projects {{ grid-column: 1; grid-row: 1; }}
.gy-widget-hackatime {{ grid-column: 1; grid-row: 2; }}
.gy-widget-inventory {{ grid-column: 2; grid-row: 1 / span 2; }}
@media (max-width: 900px) {{
  .gy-dashboard {{ grid-template-columns: minmax(0, 1fr); grid-template-rows: none; height: auto; }}
  .gy-widget {{ min-height: 260px; }}
  .gy-widget-projects, .gy-widget-hackatime, .gy-widget-inventory {{ grid-column: 1; grid-row: auto; }}
}}
.gy-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 12px;
  cursor: pointer;
}}
.gy-row:hover {{ background: var(--gy-surface-2); }}
.gy-row-main {{ flex: 1; min-width: 0; }}
.gy-row-title {{
  font-weight: 700;
  font-size: 15px;
  line-height: 1.25;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}}
.gy-row-meta {{ font-size: 12px; color: var(--gy-muted); }}
.gy-row-value {{
  font-weight: 700;
  font-size: 14px;
  color: var(--gy-primary);
  text-align: right;
  max-width: 45%;
}}
.gy-chip {{
  border: 1px solid var(--gy-border);
  border-radius: 999px;
  padding: 2px 12px;
  font-size: 12px;
  color: var(--gy-muted);
  cursor: pointer;
}}
.gy-chip:hover {{ border-color: var(--gy-primary); }}
.gy-chip-active {{
  background: var(--gy-primary);
  border-color: var(--gy-primary);
  color: var(--gy-on-primary);
}}

@layer overrides {{
/* TEMPORARY: points the old hard-coded colors at the theme. Delete when the old tabs are replaced. */
.bg-gray-900 {{ background-color: var(--gy-bg) !important; }}
.bg-gray-800 {{ background-color: var(--gy-surface) !important; border: 1px solid var(--gy-border); }}
.text-white {{ color: var(--gy-text) !important; }}
.text-gray-300, .text-gray-400, .text-gray-500 {{ color: var(--gy-muted) !important; }}
.text-purple-300, .text-purple-400 {{ color: var(--gy-primary) !important; }}
.bg-purple-600, .bg-purple-700, .q-btn.bg-purple-600, .q-btn.bg-purple-700 {{
  background-color: var(--gy-primary) !important;
  color: var(--gy-on-primary) !important;
}}
.bg-red-600, .q-btn.bg-red-600 {{ background-color: var(--gy-danger) !important; color: #ffffff !important; }}
.text-red-300 {{ color: var(--gy-danger) !important; }}
.text-yellow-300 {{ color: var(--gy-warning) !important; }}

/* Accent: highlights a keyword or a value in the theme's primary color. */
.gy-accent {{ color: var(--gy-primary) !important; }}
}}
"""


def variables_to_css(variables):
    return "; ".join(f"{name}: {value}" for name, value in variables.items())


def install_theme():
    settings = read_settings_file()
    variables = theme_variables(
        settings.get("theme", default_theme), settings.get("accent", "")
    )
    page_variables = {k: v for k, v in variables.items() if not k.startswith("--q-")}
    ui.dark_mode(True)
    ui.colors(
        primary=variables["--q-primary"],
        dark=variables["--q-dark"],
        dark_page=variables["--q-dark-page"],
        positive=variables["--q-positive"],
        negative=variables["--q-negative"],
        info=variables["--q-info"],
        warning=variables["--q-warning"],
    )
    ui.add_css(":root { " + variables_to_css(page_variables) + " }\n" + build_css())


def apply_theme_live(variables):
    ui.run_javascript(
        f"const values = {json.dumps(variables)}; "
        "for (const name in values) { "
        "const target = name.startsWith('--q-') ? document.body.style : document.documentElement.style; "
        "target.setProperty(name, values[name]); }"
    )


def accent_heading(before, accent, after="", size="text-2xl"):
    with ui.row().classes("items-baseline no-wrap gap-x-2") as row:
        if before:
            ui.label(before).classes(f"{size} font-bold")
        ui.label(accent).classes(f"{size} font-bold gy-accent")
        if after:
            ui.label(after).classes(f"{size} font-bold")
    return row


fonts_folder = resource_path("fonts")
if os.path.isdir(fonts_folder):
    app.add_static_files("/fonts", fonts_folder)
