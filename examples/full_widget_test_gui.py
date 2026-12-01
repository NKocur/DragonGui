"""Interactive layout test. Run with py -3.12 examples/full_widget_test_gui.py."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "python"
sys.path.insert(0, str(SOURCE))
sys.path.insert(1, str(ROOT / "examples"))

# Load these after selecting the checkout so the Python API and renderer come from the same build.
import dragongui as dg  # noqa: E402
from dragongui import _dragongui as native  # noqa: E402
from older import all_features_professional_demo as showcase  # noqa: E402


def build_telemetry_page() -> None:
    # Keep the data deterministic so the same samples can be compared after a resize.
    samples = []
    for i in range(120):
        t = i * math.tau / 120
        x, y = 6 * math.sin(t), 4 * math.cos(2 * t)
        samples.append((x, y, math.hypot(x, y), 50 + 45 * math.cos(3 * t)))
    index = 0

    def update(*, advance: bool = False) -> None:
        nonlocal index
        eligible = [
            i
            for i, (_, _, distance, intensity) in enumerate(samples)
            if distance_filter.selected_min <= distance <= distance_filter.selected_max
            and intensity_filter.selected_min <= intensity <= intensity_filter.selected_max
        ]
        if not eligible:
            sample_status.set_value("No samples in the selected ranges")
            return
        if advance or index not in eligible:
            index = next((i for i in eligible if i > index), eligible[0])
        x, y, distance, intensity = samples[index]
        sphere.set_pitch_roll_yaw(5 * x, 10 * y, index * 3)
        trace.set_position(x, y)
        sample_status.set_value(
            f"Sample {index + 1} of {len(samples)}   ·   {distance:.1f} m   ·   "
            f"{intensity:.0f}% intensity   ·   {len(eligible)} in range"
        )

    def reset() -> None:
        nonlocal index
        index = 0
        distance_filter.set_range(0, 10)
        intensity_filter.set_range(0, 100)
        update()
        trace.clear_trail()

    with dg.ScrollArea(axis="y", gap=10, class_="page-scroll", id="motion-scroll"):
        with dg.FlowLayout(gap=8, row_gap=6):
            dg.Button("Next sample", id="next-sample", on_click=lambda: update(advance=True))
            dg.Button("Reset filters and trail", id="reset-motion", on_click=reset)
        sample_status = dg.Label("", id="sample-status")
        with dg.GridLayout(columns=2, min_column_width=245, gap=10, id="motion-grid"):
            with dg.Panel("Orientation", id="sphere-card"):
                sphere = dg.AttitudeSphere(
                    show_readout=True, id="orientation", style={"width": "100%", "height": 180}
                )
            with dg.Panel("Position (m)", id="trace-card"):
                trace = dg.TranslationTrace(
                    range_m=8, id="position", style={"width": "100%", "height": 180}
                )

            def histogram(
                title: str, widget_id: str, field: int, maximum: int
            ) -> dg.RangeHistogram:
                edges = [maximum * i / 20 for i in range(21)]
                counts = [0] * 20
                for sample in samples:
                    counts[min(19, int(20 * sample[field] / maximum))] += 1
                with dg.Panel(title, id=f"{widget_id}-card"):
                    return dg.RangeHistogram(
                        edges,
                        counts,
                        range_min=0,
                        range_max=maximum,
                        width=None,
                        height=104,
                        style={"width": "100%"},
                        id=widget_id,
                        on_change=lambda _: update(),
                    )

            distance_filter = histogram("Distance filter (m)", "distance-filter", 2, 10)
            intensity_filter = histogram("Intensity filter (%)", "intensity-filter", 3, 100)
        update()


def build_app(page: str = "motion") -> tuple[dg.App, dg.Window]:
    for module in (dg, native):
        if Path(module.__file__).resolve().parent != SOURCE / "dragongui":
            raise RuntimeError(f"Expected the checkout build, loaded {module.__file__}")
    app, window = showcase.build_app(ROOT / "artifacts" / "generated" / "full-widget-test")
    window.title = "DragonGUI Widget Test"
    sidebar, tabs, pages = showcase.state.sidebar, showcase.state.tabs, showcase.state.pages
    assert sidebar is not None and tabs is not None and pages is not None
    dg.NavItem("Motion", page="motion", parent=sidebar)
    dg.Tab("Motion", value="motion", parent=tabs)
    with dg.Page("motion", title="Motion", parent=pages):
        build_telemetry_page()
    tabs.set_value(page)
    pages.set_value(page)
    return app, window


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--page", default="motion", choices=["motion", *(r[0] for r in showcase.ROUTES)]
    )
    parser.add_argument("--size", nargs=2, type=int, metavar=("WIDTH", "HEIGHT"))
    args = parser.parse_args()
    if args.size and min(args.size) <= 0:
        parser.error("width and height must be positive")
    app, window = build_app(args.page)
    if args.size:
        window.width, window.height = args.size
    try:
        app.run(window)
    finally:
        showcase.state.stream_stop.set()
