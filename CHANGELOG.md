# Changelog

All notable changes to DragonGUI are documented here. The project follows
[Semantic Versioning](https://semver.org/) from version 1.0.0 onward.

## [1.1.2] - 2026-12-02

### Added

- Set `DRAGONGUI_PROFILE=pi` to enable Raspberry Pi GPU limits and select GL/GLES by default. The profile requests up to four color attachments, bounded by the adapter's limit. Leave the profile unset for the desktop defaults.
- On Linux, the Pi profile supports X11 and Wayland selection through `DRAGONGUI_WINDOW_BACKEND`. Set `DRAGONGUI_WGPU_BACKEND=vulkan` to use Vulkan with the Pi limits.

Two- and four-attachment regression tests passed on Windows. Rendering on a physical Raspberry Pi still needs verification.

## [1.1.1] - 2026-12-01

### Added

- Added a macOS-style settings demo with live accent color switching.

### Changed

- Python 3.9 or newer is now supported (previously 3.12). Wheels target the
  CPython 3.9 stable ABI, so one wheel per platform covers Python 3.9 through 3.13.
- Redrew the built-in icon set as consistent line icons with a lighter,
  size-aware stroke and rounded caps.

### Fixed

- Vertical and diagonal strokes in icons, custom `IconResource` icons, and
  `PaintWidget` lines are no longer clipped to a thin horizontal band.
- Lines drawn through the fast line path render at their requested width
  instead of about 1 px wider, and widths below 1 px are no longer forced to ~2 px.

## [1.1.0] - 2026-12-01

### Added

- `AttitudeSphere` displays pitch, roll, and yaw with an optional numeric readout.
- `TranslationTrace` plots live XY positions with distance rings and a bounded trail.
- Added interactive examples for testing telemetry widgets and responsive layouts.

### Fixed

- Preserve wrapped rows and content-height panels inside scrolling layouts.
- Reserve space for tab headers and content when tabs appear inside a scroll area.
- Improve text and badge contrast and keep image colors consistent with the rendering surface.

## [1.0.6] - 2026-08-27

### Changed

- Published Nash Kocur as the package author and added PyPI links to the
  repository, documentation, and issue tracker.
- Confirmed `pywinpty` remains a Windows-gated `[terminal]` extra; the base
  installation has no platform-specific runtime dependencies.

## [1.0.5] - 2026-08-25

### Added

- `RangeHistogram` and `AccelerationBars` widgets for compact telemetry views.
- Display-only box overlays for heatmaps.

### Fixed

- Made all 3D scatter points write depth so camera rotation no longer lets
  upload order determine which point appears in front.
- Clamped scatter scissor rectangles after surface resizes.
- Handled empty 2D scatter payloads with explicit colors.
- Aggregated repeated diagnostics while retaining the total failure count.

## [1.0.4] - 2026-08-06

Release maintenance update.

## [1.0.0] - 2026-08-05

First stable production release.

### Highlights

- GPU-native desktop application runtime backed by Rust, wgpu, winit, Taffy,
  and glyphon.
- Stable Python API for application shells, layouts, controls, charts, tables,
  dialogs, themes, components, live updates, and retained resources.
- GPU scatter, line, histogram, bar, heatmap, pie, and custom paint widgets.
- CSS styling, responsive layout, transitions, animations, widget parts, and
  runtime theme replacement.
- Windows x86-64, Linux x86-64, macOS Intel, and macOS Apple Silicon wheels
  supporting Python 3.12 and 3.13 through the CPython stable ABI.
- PyO3 0.29 and refreshed transitive dependencies with zero known RustSec
  vulnerabilities at release preparation time.
- Complete MIT project licensing and generated third-party dependency notices.

### Compatibility

- `NodeGraph` remains experimental and is not covered by the stable 1.x API
  compatibility guarantee.
- Python 3.12 or newer is required; the 1.0.0 validation matrix covers Python
  3.12 and 3.13.

[1.0.0]: https://github.com/NKocur/DragonGui/releases/tag/v1.0.0
[1.0.4]: https://github.com/NKocur/DragonGui/releases/tag/v1.0.4
[1.0.5]: https://github.com/NKocur/DragonGui/releases/tag/v1.0.5
[1.0.6]: https://github.com/NKocur/DragonGui/releases/tag/v1.0.6
[1.1.0]: https://github.com/NKocur/DragonGui/releases/tag/v1.1.0
[1.1.1]: https://github.com/NKocur/DragonGui/releases/tag/v1.1.1
[1.1.2]: https://github.com/NKocur/DragonGui/releases/tag/v1.1.2
