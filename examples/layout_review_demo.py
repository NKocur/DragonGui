"""Layout review: py -3.12 examples/layout_review_demo.py.

Resize the window and expand the details.
Uses the source checkout, not a separately installed DragonGUI package.
Pass --guided to compare explicit sizing overrides with the defaults.
Pass --stress-toolbar to reproduce the original long-caption toolbar audit.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

import dragongui as dg


def build_app(*, guided=False, stress_toolbar=False):
    app = dg.App(theme=dg.Theme.dark())
    app.stylesheet("""
        Window { padding: 12px; gap: 10px; }
        ScrollArea { padding: 4px 12px 16px 4px; gap: 12px; }
        Panel::body { padding: 12px; gap: 8px; }
        .heading { font-size: 24px; font-weight: 700; }
        .value { font-size: 28px; }
        .metrics { min-height: 110px; }
    """)
    if not stress_toolbar:
        app.stylesheet("""
            #toolbar { flex-grow: 0; flex-shrink: 0; padding: 4px 0px 8px; }
            #toolbar Button { height: 34px; padding: 6px 14px; border-radius: 6px; }
            #start { background: accent; color: background; font-weight: 700; }
            #start:hover { background: accent; border-color: text; }
        """)
    if guided:
        app.stylesheet("""
            #toolbar { flex-shrink: 0; }
            #cards { align-content: start; align-items: start; }
            #event-scroll { flex-grow: 0; flex-shrink: 0; }
        """)
    with dg.Window("DragonGUI Layout Review", width=1100, height=780) as window:
        dg.Label("Instrument workspace", class_="heading", id="heading")
        with dg.FlowLayout(gap=8, id="toolbar"):
            dg.Button(
                "Start acquisition" if stress_toolbar else "Start",
                id="start", tooltip="Start acquisition",
                on_click=lambda: status.set_value("Acquiring"),
            )
            dg.Button("Stop", tooltip="Stop acquisition", on_click=lambda: status.set_value("Stopped"))
            dg.Button(
                "Export all selected calibration measurements to CSV" if stress_toolbar else "Export CSV",
                id="long-button", tooltip="Export all selected calibration measurements to CSV",
            )
        with dg.ScrollArea(axis="y", id="main-scroll"):
            with dg.GridLayout(columns=3, min_column_width=220, gap=12, id="metrics"):
                for index, (title, value) in enumerate((
                    ("Samples", "12,480"), ("Rate", "240 Hz"), ("Status", "Ready")
                )):
                    with dg.Panel(title, class_="metrics", id=f"metric-{index}"):
                        label = dg.Label(value, class_="value", id=f"metric-value-{index}")
                        if title == "Status":
                            status = label
            with dg.GridLayout(columns=2, min_column_width=300, gap=12, id="cards"):
                with dg.Panel("Acquisition settings", id="settings"):
                    dg.Label("Session name")
                    dg.TextInput("Thermal calibration run", id="session-name")
                    dg.Label("Input channel")
                    dg.Dropdown(["Temperature", "Pressure", "Reference channel with a long name"])
                    dg.Checkbox("Record measurements automatically", checked=True)
                    dg.Slider(0.5, min=0, max=1)
                with dg.Panel("Wrapping and intrinsic sizing", id="wrapping"):
                    dg.Label(
                        "This deliberately long description should wrap inside the card, "
                        "grow its height, and leave the following controls fully visible.",
                        id="wrapped-label",
                    )
                    with dg.FlowLayout(gap=8, id="tags"):
                        for label in ("Temperature", "Pressure", "Reference", "Calibration pending"):
                            dg.Tag(label)
                    with dg.Collapsible("Additional details", id="details"):
                        dg.Label("Expanded content must push following content down.")
                        dg.TextInput("Notes")
                with dg.Panel("Bounded event log", id="log-panel"):
                    with dg.ScrollArea(height=160, gap=6, id="event-scroll"):
                        for index in range(20):
                            dg.Label(f"Event {index + 1:02d}: calibration sample received")
                with dg.Panel("Long identifiers", id="identifiers"):
                    dg.Label("run_2026_11_12_temperature_reference_channel_calibration.csv",
                             id="long-token")
                    dg.Label("A following control must remain reachable.")
                    dg.Button("Acknowledge", on_click=lambda: status.set_value("Reviewed"))
            dg.Label("End of content — scroll here at narrow sizes.", id="end-marker")
        with dg.StatusBar():
            dg.Label("Layout review | resize to test reflow", id="footer")
    return app, window


if __name__ == "__main__":
    app, window = build_app(
        guided="--guided" in sys.argv,
        stress_toolbar="--stress-toolbar" in sys.argv,
    )
    print(app.run(window))
