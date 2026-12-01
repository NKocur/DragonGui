"""A clean, macOS System Settings-inspired light UI built with DragonGUI.

Run with: py -3.12 examples/mac_settings_demo.py

Everything visual lives in the stylesheet below and reads theme tokens
(``accent``, ``surface``, ``text`` ...), so the accent swatches on the
Appearance page recolor the whole app live through ``app.set_theme``.
"""

from __future__ import annotations

import sys
from pathlib import Path

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

import dragongui as dg


FONT = '"SF Pro Text", "Segoe UI Variable Text", "Segoe UI", "Helvetica Neue", sans-serif'

ACCENTS = {
    "Blue": "#007aff",
    "Purple": "#af52de",
    "Pink": "#ff2d55",
    "Orange": "#ff9500",
    "Green": "#34c759",
    "Graphite": "#8e8e93",
}


def mac_theme(accent: str = ACCENTS["Blue"]) -> dg.Theme:
    return dg.Theme.light(
        background="#f5f5f7",
        surface="#ffffff",
        surface_alt="#ffffff",
        text="#1d1d1f",
        muted_text="#6e6e73",
        border="#e5e5ea",
        accent=accent,
        focus=accent,
        success="#34c759",
        warning="#ff9500",
        danger="#ff3b30",
        disabled="#c7c7cc",
        radius=7.0,
        spacing=6.0,
        font_size=13.0,
        font_family=FONT,
        control_height=26.0,
    )


STYLESHEET = """
Window {
    background: background;
    color: text;
}

AppShell.mac-shell {
    background: background;
}

/* ---- Sidebar: soft gray source list ------------------------------------ */
Sidebar.mac-sidebar {
    background: #ebebf0;
    border-right: 1px solid #dcdce1;
    padding: 14px 10px;
    gap: 2px;
}

Panel.profile {
    background: transparent;
    border: 0;
    box-shadow: none;
    padding: 6px 6px 12px 6px;
    gap: 10px;
    flex-direction: row;
    align-items: center;
    flex-grow: 0;
    flex-shrink: 0;
}

Badge.avatar {
    width: 38px;
    height: 38px;
    border-radius: 999px;
    background: linear-gradient(135deg, #8e8e93, #636366);
    color: #ffffff;
    font-size: 14px;
    font-weight: 650;
    flex-shrink: 0;
}

Label.profile-name {
    font-size: 13px;
    font-weight: 650;
}

Label.profile-sub {
    color: muted_text;
    font-size: 11px;
}

TextInput.sidebar-search {
    background: #dfdfe4;
    border: 0;
    border-radius: 7px;
    margin-bottom: 10px;
    flex-grow: 0;
}

Label.sidebar-group {
    color: muted_text;
    font-size: 11px;
    font-weight: 600;
    padding: 10px 8px 3px 8px;
}

NavItem,
NavItem::item {
    background: transparent;
    border: 0;
    border-radius: 6px;
    color: text;
    box-shadow: none;
}

NavItem::accent {
    background: transparent;
    width: 0;
}

NavItem::item {
    padding: 8px;
}

NavItem:hover {
    background: rgba(0, 0, 0, 0.05);
}

NavItem:selected,
NavItem:selected::item {
    background: accent;
    color: #ffffff;
    foreground: #ffffff;
}

NavItem:selected::badge {
    background: #ffffff;
    color: accent;
}

/* ---- Content -------------------------------------------------------------- */
ScrollArea.page {
    padding: 22px 28px 28px 28px;
    gap: 10px;
}

Label.page-title {
    font-size: 22px;
    font-weight: 700;
    margin-bottom: 6px;
}

Label.group-title {
    color: muted_text;
    font-size: 12px;
    font-weight: 600;
    padding: 10px 4px 0 4px;
}

Label.footnote {
    color: muted_text;
    font-size: 11px;
    padding: 0 4px;
}

/* Grouped inset card, the signature System Settings surface. */
Panel.card {
    background: surface;
    border: 1px solid #e5e5ea;
    border-radius: 10px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04), 0 4px 14px rgba(0, 0, 0, 0.03);
    padding: 2px 14px;
    gap: 0;
}

HLayout.row {
    min-height: 44px;
    align-items: center;
    gap: 12px;
}

HLayout.row.divided {
    border-top: 1px solid #ececf0;
}

Label.row-title {
    flex-grow: 1;
}

Label.row-value {
    color: muted_text;
}

/* Icon tiles: IconButtons drawn as colored, non-interactive squircles. */
IconButton.row-icon {
    width: 26px;
    height: 26px;
    padding: 5px;
    border: 0;
    border-radius: 7px;
    color: #ffffff;
    foreground: #ffffff;
    box-shadow: none;
    flex-shrink: 0;
}

IconButton.row-icon::icon {
    color: #ffffff;
}

IconButton.i-blue,
IconButton.i-blue:hover,
IconButton.i-blue:active {
    background: #007aff;
    border-color: #007aff;
}

IconButton.i-green,
IconButton.i-green:hover,
IconButton.i-green:active {
    background: #34c759;
    border-color: #34c759;
}

IconButton.i-orange,
IconButton.i-orange:hover,
IconButton.i-orange:active {
    background: #ff9500;
    border-color: #ff9500;
}

IconButton.i-red,
IconButton.i-red:hover,
IconButton.i-red:active {
    background: #ff3b30;
    border-color: #ff3b30;
}

IconButton.i-gray,
IconButton.i-gray:hover,
IconButton.i-gray:active {
    background: #8e8e93;
    border-color: #8e8e93;
}

/* ---- Controls ------------------------------------------------------------- */
Button {
    background: surface;
    border: 1px solid #d2d2d7;
    border-radius: 7px;
    box-shadow: 0 1px 1px rgba(0, 0, 0, 0.05);
    padding: 4px 14px;
}

Button:hover {
    background: #f5f5f7;
}

Button.primary {
    background: accent;
    border-color: accent;
    color: #ffffff;
    font-weight: 600;
}

Button.primary:hover {
    background: accent_dark;
}

Button.swatch {
    width: 26px;
    height: 26px;
    padding: 0;
    border-radius: 999px;
    border: 2px solid #ffffff;
    box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.12);
}

Button.sw-blue     { background: #007aff; }
Button.sw-purple   { background: #af52de; }
Button.sw-pink     { background: #ff2d55; }
Button.sw-orange   { background: #ff9500; }
Button.sw-green    { background: #34c759; }
Button.sw-graphite { background: #8e8e93; }

ToggleSwitch::track {
    background: #e9e9eb;
    border-radius: 999px;
}

ToggleSwitch:checked::track {
    background: accent;
}

ToggleSwitch::thumb {
    background: #ffffff;
    border-radius: 999px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.25);
}

Dropdown {
    background: surface;
    border: 1px solid #d2d2d7;
    border-radius: 7px;
    box-shadow: 0 1px 1px rgba(0, 0, 0, 0.05);
    min-width: 150px;
}

Dropdown::menu {
    background: #fbfbfd;
    border: 1px solid #d2d2d7;
    border-radius: 9px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

Dropdown::item-hover {
    background: accent;
    color: #ffffff;
}

Slider {
    width: 220px;
}

Slider::track {
    background: #e5e5ea;
}

Slider::fill {
    background: accent;
}

Slider::thumb {
    background: #ffffff;
    border: 1px solid #d2d2d7;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
}

ProgressBar.storage {
    height: 10px;
    border: 0;
    border-radius: 999px;
    background: #ececf0;
    accent: accent;
}

Badge {
    font-size: 11px;
    font-weight: 600;
}
"""


def row(title: str, *, icon: tuple[str, str] | None = None, divider: bool = True) -> dg.HLayout:
    """Start one settings row; controls added inside the `with` go on the right."""
    layout = dg.HLayout(class_="row divided" if divider else "row")
    with layout:
        if icon is not None:
            glyph, tone = icon
            dg.IconButton(glyph, class_=f"row-icon i-{tone}", tooltip=title)
        dg.Label(title, class_="row-title", wrap=False)
    return layout


def build_app() -> tuple[dg.App, dg.Window]:
    app = dg.App(title="Settings", theme=mac_theme())
    app.stylesheet(STYLESHEET)

    def set_accent(name: str) -> None:
        app.set_theme(mac_theme(ACCENTS[name]))
        accent_label.set_value(name)

    with dg.Window("Settings", width=980, height=680) as window:
        with dg.AppShell(class_="mac-shell"):
            # ------------------------------------------------------- sidebar
            with dg.Sidebar(width=232, class_="mac-sidebar", collapsible=False):
                with dg.Panel(class_="profile"):
                    dg.Badge("AL", class_="avatar")
                    with dg.VLayout(style={"gap": 1}):
                        dg.Label("Ada Lovelace", class_="profile-name", wrap=False)
                        dg.Label("Apple Account", class_="profile-sub", wrap=False)
                dg.TextInput("", placeholder="Search", class_="sidebar-search")

                dg.NavItem("Wi-Fi", page="wifi", icon="upload")
                dg.NavItem("Bluetooth", page="bluetooth", icon="refresh")
                dg.Label("System", class_="sidebar-group", wrap=False)
                dg.NavItem("General", page="general", icon="settings")
                dg.NavItem("Appearance", page="appearance", icon="eye")
                dg.NavItem("Displays", page="displays", icon="grid")
                dg.NavItem("Notifications", page="notifications", icon="info", badge="2")
                dg.NavItem("Privacy & Security", page="privacy", icon="lock")
                dg.NavItem("Storage", page="storage", icon="folder")

            # ------------------------------------------------------- content
            with dg.Body():
                with dg.Pages(value="general"):
                    with dg.Page("general", title="General"):
                        with dg.ScrollArea(axis="y", class_="page"):
                            dg.Label("General", class_="page-title")
                            with dg.Panel(class_="card"):
                                with row("About", icon=("info", "gray"), divider=False):
                                    dg.Label("MacBook Pro", class_="row-value", wrap=False)
                                with row("Software Update", icon=("refresh", "gray")):
                                    dg.Badge("1", level="danger")
                                with row("Storage", icon=("folder", "gray")):
                                    dg.Label("412 GB available", class_="row-value", wrap=False)
                            with dg.Panel(class_="card"):
                                with row("AirDrop", icon=("upload", "blue"), divider=False):
                                    dg.Dropdown(["Contacts Only", "Everyone for 10 Minutes", "Receiving Off"],
                                                value="Contacts Only")
                                with row("Login Items", icon=("list", "gray")):
                                    dg.Label("4 items", class_="row-value", wrap=False)
                                with row("Language & Region", icon=("home", "blue")):
                                    dg.Label("English (US)", class_="row-value", wrap=False)
                                with row("Date & Time", icon=("settings", "blue")):
                                    dg.ToggleSwitch("", checked=True)
                            dg.Label("Sharing", class_="group-title")
                            with dg.Panel(class_="card"):
                                with row("Screen Sharing", divider=False):
                                    dg.ToggleSwitch("", checked=False)
                                with row("File Sharing"):
                                    dg.ToggleSwitch("", checked=True)
                                with row("Remote Login"):
                                    dg.ToggleSwitch("", checked=False)
                            dg.Label(
                                "Sharing settings apply to all users of this Mac.",
                                class_="footnote",
                            )

                    with dg.Page("appearance", title="Appearance"):
                        with dg.ScrollArea(axis="y", class_="page"):
                            dg.Label("Appearance", class_="page-title")
                            with dg.Panel(class_="card"):
                                with row("Appearance", divider=False):
                                    dg.RadioGroup(["Light", "Dark", "Auto"], value="Light",
                                                  orientation="horizontal", gap=14)
                                with row("Accent color"):
                                    for name in ACCENTS:
                                        dg.Button("", class_=f"swatch sw-{name.lower()}", tooltip=name, id=f"swatch-{name.lower()}",
                                                  on_click=lambda name=name: set_accent(name))
                                    accent_label = dg.Label("Blue", class_="row-value", wrap=False,
                                                            style={"width": 70})
                                with row("Highlight color"):
                                    dg.Dropdown(["Accent Color", "Blue", "Purple", "Graphite"],
                                                value="Accent Color")
                                with row("Sidebar icon size"):
                                    dg.Dropdown(["Small", "Medium", "Large"], value="Medium")
                            with dg.Panel(class_="card"):
                                with row("Allow wallpaper tinting in windows", divider=False):
                                    dg.ToggleSwitch("", checked=True)
                                with row("Show scroll bars"):
                                    dg.Dropdown(["Automatically", "When scrolling", "Always"],
                                                value="Automatically")
                            dg.Label("Try an accent swatch: the whole app recolors live.",
                                     class_="footnote")

                    with dg.Page("displays", title="Displays"):
                        with dg.ScrollArea(axis="y", class_="page"):
                            dg.Label("Displays", class_="page-title")
                            with dg.Panel(class_="card"):
                                with row("Brightness", icon=("eye", "blue"), divider=False):
                                    dg.Slider(0.72)
                                with row("Automatically adjust brightness", icon=("refresh", "blue")):
                                    dg.ToggleSwitch("", checked=True)
                                with row("True Tone", icon=("fit", "orange")):
                                    dg.ToggleSwitch("", checked=True)
                            with dg.Panel(class_="card"):
                                with row("Refresh rate", divider=False):
                                    dg.Dropdown(["ProMotion", "60 Hertz", "50 Hertz"], value="ProMotion")
                                with row("Night Shift"):
                                    dg.Dropdown(["Off", "Sunset to Sunrise", "Custom"], value="Sunset to Sunrise")

                    with dg.Page("notifications", title="Notifications"):
                        with dg.ScrollArea(axis="y", class_="page"):
                            dg.Label("Notifications", class_="page-title")
                            with dg.Panel(class_="card"):
                                with row("Show previews", divider=False):
                                    dg.Dropdown(["Always", "When Unlocked", "Never"], value="When Unlocked")
                                with row("Allow notifications when the display is sleeping"):
                                    dg.ToggleSwitch("", checked=False)
                            dg.Label("Application Notifications", class_="group-title")
                            with dg.Panel(class_="card"):
                                apps = [("Calendar", "red", "grid"), ("Mail", "blue", "file"),
                                        ("Messages", "green", "edit"), ("Music", "red", "play"),
                                        ("Reminders", "orange", "check")]
                                for index, (name, tone, glyph) in enumerate(apps):
                                    with row(name, icon=(glyph, tone), divider=index > 0):
                                        dg.ToggleSwitch("", checked=index != 3)

                    with dg.Page("privacy", title="Privacy & Security"):
                        with dg.ScrollArea(axis="y", class_="page"):
                            dg.Label("Privacy & Security", class_="page-title")
                            with dg.Panel(class_="card"):
                                for index, (name, tone, glyph) in enumerate(
                                    [("Location Services", "blue", "search"), ("Contacts", "gray", "list"),
                                     ("Camera", "gray", "eye"), ("Microphone", "orange", "pause")]
                                ):
                                    with row(name, icon=(glyph, tone), divider=index > 0):
                                        dg.Label("›", class_="row-value", wrap=False)
                            dg.Label("Security", class_="group-title")
                            with dg.Panel(class_="card"):
                                with row("FileVault", icon=("lock", "gray"), divider=False):
                                    dg.Badge("On", level="success")
                                with row("Lockdown Mode", icon=("warning", "red")):
                                    dg.Button("Turn On…")

                    with dg.Page("storage", title="Storage"):
                        with dg.ScrollArea(axis="y", class_="page"):
                            dg.Label("Storage", class_="page-title")
                            with dg.Panel(class_="card", style={"padding": "14px 14px", "gap": 10}):
                                with dg.HLayout(style={"align_items": "center"}):
                                    dg.Label("Macintosh HD", class_="row-title", wrap=False,
                                             style={"font_weight": 650})
                                    dg.Label("588 GB of 1 TB used", class_="row-value", wrap=False)
                                dg.ProgressBar(0.588, class_="storage")
                                with dg.HLayout(style={"gap": 16}):
                                    for name in ("Applications", "Documents", "macOS", "System Data"):
                                        dg.Label(f"● {name}", class_="row-value", wrap=False)
                            with dg.Panel(class_="card"):
                                for index, (name, size) in enumerate(
                                    [("Applications", "142.6 GB"), ("Documents", "211.3 GB"),
                                     ("iCloud Drive", "38.9 GB"), ("Photos", "96.4 GB")]
                                ):
                                    with row(name, divider=index > 0):
                                        dg.Label(size, class_="row-value", wrap=False)
                            with dg.HLayout(style={"gap": 8, "justify_content": "flex-end"}):
                                dg.Button("Manage…")
                                dg.Button("Done", class_="primary")

                    for value, title in (("wifi", "Wi-Fi"), ("bluetooth", "Bluetooth")):
                        with dg.Page(value, title=title):
                            with dg.ScrollArea(axis="y", class_="page"):
                                dg.Label(title, class_="page-title")
                                with dg.Panel(class_="card"):
                                    with row(title, icon=("download", "blue"), divider=False):
                                        dg.ToggleSwitch("", checked=True)
                                    with row("Ask to join networks" if value == "wifi" else "Visible as"):
                                        dg.Label("Notify" if value == "wifi" else "“Ada’s MacBook Pro”",
                                                 class_="row-value", wrap=False)

    return app, window


def main() -> int:
    app, window = build_app()
    app.run(window)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
