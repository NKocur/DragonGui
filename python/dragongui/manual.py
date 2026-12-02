from __future__ import annotations

import inspect
import re
from dataclasses import dataclass, field
from typing import Any, Iterable


_HELP_SCHEMA_VERSION = 1
_LIBRARY_VERSION_FALLBACK = "1.1.2"


def _library_version() -> str:
    # This module is imported from the source tree during development, where an
    # older installed distribution may also exist. The release checker keeps
    # this package-owned value synchronized with project metadata.
    return _LIBRARY_VERSION_FALLBACK


def _norm(name: str) -> str:
    return name.strip().replace("-", "_").lower()


@dataclass
class HelpSection:
    """A small structured manual section exposed through attribute access."""

    name: str
    title: str
    summary: str
    body: str = ""
    children: dict[str, "HelpSection"] = field(default_factory=dict)
    aliases: dict[str, "HelpSection"] = field(default_factory=dict)
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.children = {_norm(name): section for name, section in self.children.items()}
        self.aliases = {_norm(name): section for name, section in self.aliases.items()}

    def __call__(self, topic: str | None = None) -> str:
        """Return this section, or a nested section when a topic path is supplied."""
        if topic is not None:
            return self.section(topic)()
        return self.render()

    def __getattr__(self, name: str) -> "HelpSection":
        key = _norm(name)
        if key in self.children:
            return self.children[key]
        if key in self.aliases:
            return self.aliases[key]
        raise AttributeError(f"DragonGUI help has no section {name!r}")

    def __dir__(self) -> list[str]:
        return sorted(set(super().__dir__()) | set(self.children) | set(self.aliases))

    def __repr__(self) -> str:
        return self.render()

    def __str__(self) -> str:
        return self.render()

    def render(self) -> str:
        lines = [f"# {self.title}", "", self.summary.strip()]
        body = self.body.strip()
        if body:
            lines.extend(["", body])
        if self.children:
            lines.extend(["", "## Sections"])
            for name, child in self.children.items():
                lines.append(f"- `{name}`: {child.summary}")
        return "\n".join(lines).rstrip() + "\n"

    def section(self, path: str) -> "HelpSection":
        node: HelpSection = self
        for part in path.replace("/", ".").split("."):
            if not part:
                continue
            key = _norm(part)
            if key in node.children:
                node = node.children[key]
            elif key in node.aliases:
                node = node.aliases[key]
            else:
                raise KeyError(f"DragonGUI help section not found: {path!r}")
        return node

    def topics(self) -> list[str]:
        return list(self._walk_paths())

    def search(self, query: str) -> list[dict[str, str]]:
        """Return matching help sections as dictionaries with path/title/summary."""
        words = [word for word in _norm(query).split() if word]
        if not words:
            return []
        scored: list[tuple[int, str, dict[str, str]]] = []
        for path, section in self._walk():
            if not path:
                continue
            path_text = _norm(path)
            title_text = _norm(section.title)
            summary_text = _norm(section.summary)
            body_text = _norm(section.body)
            metadata_text = _norm(" ".join(str(value) for value in section.metadata.values()))
            haystack = " ".join([path_text, title_text, summary_text, body_text, metadata_text])
            if all(word in haystack for word in words):
                score = 0
                for word in words:
                    score += 8 if word in title_text else 0
                    score += 6 if word in path_text else 0
                    score += 4 if word in summary_text else 0
                    score += 3 if word in metadata_text else 0
                    score += 1 if word in body_text else 0
                scored.append(
                    (
                        score,
                        path,
                        {
                            "path": path,
                            "title": section.title,
                            "summary": section.summary,
                        },
                    )
                )
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [match for _score, _path, match in scored]

    def find_symbol(self, name: str) -> dict[str, str] | None:
        """Return the best exact public-symbol match, if the manual has one."""
        wanted = _norm(name)
        for path, section in self._walk():
            symbol = section.metadata.get("symbol")
            if symbol is not None and _norm(str(symbol)) == wanted:
                return {"path": path, "title": section.title, "summary": section.summary}
        matches = self.search(name)
        return matches[0] if matches else None

    def to_dict(self, *, include_body: bool = True, _path: str = "") -> dict[str, object]:
        path = f"{_path}.{self.name}" if _path and self.name else self.name or _path
        out: dict[str, object] = {
            "name": self.name,
            "path": path,
            "title": self.title,
            "summary": self.summary,
            "children": {
                name: child.to_dict(include_body=include_body, _path=path)
                for name, child in self.children.items()
            },
        }
        if not path:
            out["schema_version"] = _HELP_SCHEMA_VERSION
            out["library_version"] = _library_version()
        if include_body:
            out["body"] = self.body
        if self.metadata:
            out["metadata"] = dict(self.metadata)
        if self.aliases:
            out["aliases"] = {name: section.name for name, section in self.aliases.items()}
        return out

    def _walk(self, prefix: str = "") -> Iterable[tuple[str, "HelpSection"]]:
        path = f"{prefix}.{self.name}" if prefix and self.name else self.name
        yield path, self
        for child in self.children.values():
            yield from child._walk(path)

    def _walk_paths(self, prefix: str = "") -> Iterable[str]:
        for path, _section in self._walk(prefix):
            if path:
                yield path


def _section(
    name: str,
    title: str,
    summary: str,
    body: str = "",
    children: list[HelpSection] | None = None,
    metadata: dict[str, object] | None = None,
) -> HelpSection:
    return HelpSection(
        name=name,
        title=title,
        summary=summary,
        body=body,
        children={child.name: child for child in children or []},
        metadata=metadata or {},
    )


_LAYOUT_WIDGETS = (
    "Window",
    "AppShell",
    "Body",
    "WorkbenchLayout",
    "WorkbenchMain",
    "FlexLayout",
    "HLayout",
    "VLayout",
    "ScrollArea",
    "GridLayout",
    "FlowLayout",
    "Splitter",
    "Pane",
    "Panel",
    "Collapsible",
    "Modal",
    "Separator",
    "Spacer",
    "Sidebar",
    "StatusBar",
)

_NAVIGATION_WIDGETS = (
    "MenuBar",
    "Menu",
    "MenuItem",
    "ContextMenu",
    "Tooltip",
    "Tabs",
    "Tab",
    "Pages",
    "Page",
    "NavItem",
    "Toolbar",
    "ToolbarSeparator",
    "Breadcrumbs",
    "SearchBox",
    "Command",
    "CommandPalette",
    "TreeNode",
    "TreeView",
)

_CONTROL_WIDGETS = (
    "Label",
    "Badge",
    "Tag",
    "LED",
    "Button",
    "SmallButton",
    "IconButton",
    "ImageButton",
    "ArrowButton",
    "Selectable",
    "SelectableList",
    "RadioButton",
    "RadioGroup",
    "TextInput",
    "TextArea",
    "CodeEditor",
    "LogView",
    "DateInput",
    "TimeInput",
    "DateTimeInput",
    "Slider",
    "RangeSlider",
    "ProgressBar",
    "LimitsBar",
    "AttitudeSphere",
    "TranslationTrace",
    "AccelerationBars",
    "LoadingSpinner",
    "NumberInput",
    "DragNumber",
    "DragVector",
    "Property",
    "PropertyGrid",
    "Dropdown",
    "Checkbox",
    "ToggleSwitch",
    "ColorPicker",
)

_DATA_WIDGETS = (
    "Image",
    "HtmlReport",
    "Terminal",
    "NodeGraph",
    "DataFrameTable",
    "Histogram",
    "RangeHistogram",
    "BarChart",
    "Heatmap",
    "LinePlot",
    "PieChart",
    "Scatter3D",
    "ScatterPlot2D",
)

_EXTENSION_WIDGETS = ("DragSource", "DropTarget", "DropZone", "ExtensionWidget", "PaintWidget")

_WIDGET_SYMBOLS = (
    *_LAYOUT_WIDGETS,
    *_NAVIGATION_WIDGETS,
    *_CONTROL_WIDGETS,
    *_DATA_WIDGETS,
    *_EXTENSION_WIDGETS,
)

_DATACLASS_SYMBOLS = (
    "AgentEnvelopeParseEvent",
    "AgentMessage",
    "AgentRouterQueueItem",
    "AgentSessionLogEntry",
    "AgentSessionRecord",
    "BarChartBar",
    "BarChartData",
    "BreadcrumbItem",
    "BreadcrumbSelection",
    "DragDropPayload",
    "HeatmapCell",
    "HistogramBins",
    "LinePlotPayload",
    "MeasureConstraints",
    "NodeGraphActionTarget",
    "NodeGraphBindingTarget",
    "NodeGraphEdge",
    "NodeGraphFlowRun",
    "NodeGraphNode",
    "NodeGraphNodeBinding",
    "NodeGraphPort",
    "NodeGraphRuntimeBinding",
    "NodeGraphRuntimeEdgeBinding",
    "NodeGraphRuntimeEvent",
    "NodeGraphRuntimeHandle",
    "NodeGraphRuntimeViewBinding",
    "NodeGraphRuntimeObject",
    "NodeGraphRuntimeObjectRef",
    "NodeGraphSection",
    "NodeGraphSectionBinding",
    "NodeGraphTemplate",
    "PaintContext",
    "PaintKeyEvent",
    "PaintPointerEvent",
    "PropertyChange",
    "ScatterFrameStream",
    "ScatterHit",
    "ScatterLiveFrame",
    "ScatterPayload",
    "ScatterPick",
    "ScatterStreamMetrics",
    "TableSelection",
    "TableSort",
    "TerminalEvent",
    "Size",
)

_MODEL_SYMBOLS = (
    "AgentEnvelopeParser",
    "AgentRouterQueue",
    "AgentSession",
    "PointStore",
    "PointStoreOwnership",
    "NodeGraphObjectRegistry",
    "NodeGraphRuntimeSession",
)

_DIALOG_SYMBOLS = (
    "FileDialog",
    "open_file_dialog",
    "open_files_dialog",
    "pick_folder_dialog",
    "save_file_dialog",
    "alert",
    "confirm",
)

_COMPONENT_SYMBOLS = (
    "component",
    "ComponentCtx",
    "ComponentInstance",
    "StateSlot",
    "VNode",
    "Patch",
    "ResourceRef",
)

_RUNTIME_SYMBOLS = (
    "App",
    "LoadingScreen",
    "Theme",
    "ToastHandle",
    "BackendUnavailableError",
    "ScatterCapacityError",
    "backend_info",
    "native_backend_available",
    "toast",
    "run_with_loading",
    "ThreadMonitor",
    "register_thread_role",
    "thread_role",
    "link_cameras",
    "unlink_cameras",
    "multi_agent_node_templates",
    "help",
    "HelpSection",
)

_ICON_SYMBOLS = (
    "BUILTIN_ICONS",
    "ICON_ALIASES",
    "IconResolution",
    "IconResource",
    "IconStroke",
    "normalize_icon_name",
    "resolve_icon",
)

_PUBLIC_EXPORT_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("runtime", _RUNTIME_SYMBOLS),
    ("icons", _ICON_SYMBOLS),
    ("models", _MODEL_SYMBOLS),
    ("components", _COMPONENT_SYMBOLS),
    ("dialogs", _DIALOG_SYMBOLS),
    ("widgets.layout", _LAYOUT_WIDGETS),
    ("widgets.navigation", _NAVIGATION_WIDGETS),
    ("widgets.controls", _CONTROL_WIDGETS),
    ("widgets.data", _DATA_WIDGETS),
    ("widgets.extensions", _EXTENSION_WIDGETS),
    ("dataclasses", _DATACLASS_SYMBOLS),
)

_NODE_GRAPH_SYMBOLS = frozenset(
    symbol
    for _group_name, symbols in _PUBLIC_EXPORT_GROUPS
    for symbol in symbols
    if symbol.startswith("NodeGraph") or symbol == "multi_agent_node_templates"
)
_NODE_GRAPH_READINESS_WARNING = (
    "WARNING — NOT READY FOR USAGE: NodeGraph and its runtime/binding APIs are "
    "experimental, incomplete, and not supported for application or production use. "
    "They remain public for internal development and testing, may change incompatibly, "
    "and should not be selected by generated code unless the user explicitly requests "
    "NodeGraph experimentation."
)

_SECTION_NAME_OVERRIDES = {
    "DataFrameTable": "dataframe_table",
    "DateTimeInput": "date_time_input",
    "DropZone": "drop_zone",
    "FlexLayout": "flex_layout",
    "HLayout": "h_layout",
    "HtmlReport": "html_report",
    "ImageButton": "image_button",
    "LED": "led",
    "LinePlot": "line_plot",
    "LimitsBar": "limits_bar",
    "AttitudeSphere": "attitude_sphere",
    "TranslationTrace": "translation_trace",
    "AccelerationBars": "acceleration_bars",
    "RangeHistogram": "range_histogram",
    "LoadingSpinner": "loading_spinner",
    "MenuBar": "menu_bar",
    "MenuItem": "menu_item",
    "NavItem": "nav_item",
    "NumberInput": "number_input",
    "RadioButton": "radio_button",
    "RadioGroup": "radio_group",
    "RangeSlider": "range_slider",
    "Scatter3D": "scatter3d",
    "ScatterPlot2D": "scatter_plot_2d",
    "ScrollArea": "scroll_area",
    "SmallButton": "small_button",
    "TextArea": "text_area",
    "TextInput": "text_input",
    "TimeInput": "time_input",
    "ToggleSwitch": "toggle_switch",
    "ToolbarSeparator": "toolbar_separator",
    "VLayout": "v_layout",
}

_WIDGET_KIND_OVERRIDES = {
    **_SECTION_NAME_OVERRIDES,
    "Breadcrumbs": "breadcrumbs",
    "ColorPicker": "color_picker",
    "CommandPalette": "command_palette",
    "ContextMenu": "context_menu",
    "DragNumber": "drag_number",
    "DragSource": "drag_source",
    "DragVector": "drag_vector",
    "DropTarget": "drop_target",
    "ExtensionWidget": "extension",
    "PaintWidget": "extension",
    "FlowLayout": "flow_layout",
    "GridLayout": "grid_layout",
    "IconButton": "icon_button",
    "PropertyGrid": "property_grid",
    "SelectableList": "selectable_list",
    "TreeNode": "tree_node",
    "TreeView": "tree_view",
}

_SIGNATURE_OVERRIDES = {
    "help": "help(topic: str | None = None) -> str",
    "link_cameras": "link_cameras(*scatters: Scatter3D) -> None",
    "unlink_cameras": "unlink_cameras(*scatters: Scatter3D) -> None",
    "BUILTIN_ICONS": "BUILTIN_ICONS: frozenset[str]",
    "ICON_ALIASES": "ICON_ALIASES: Mapping[str, str]",
    "PointStoreOwnership": "PointStoreOwnership = Literal['borrowed', 'copied', 'moved']",
}

_SYMBOL_NOTES = {
    "ScatterCapacityError": "Raised when an exact scatter GPU representation exceeds the selected device's buffer limit. The message includes requested points, required bytes, the device limit, layout stride, and suggested remedies.",
    "App": "Owns the native runtime bridge, stylesheets, loading screen, toasts, and thread-safe scheduling.",
    "Window": "Top-level application shell passed to `app.run(window)`; supports native or retained client decorations.",
    "AppShell": "Bounded top-level layout for sidebar plus flexible body apps.",
    "Body": "Flexible main app region that owns scrolling and avoids accidental horizontal overflow.",
    "WorkbenchLayout": "Full-height vertical shell for prompt-first workbench applications.",
    "WorkbenchMain": "Flexible scroll-owning main region for conversation/detail workbench panes.",
    "FlexLayout": "CSS-overridable flex container with explicit direction, wrapping, gap, and alignment defaults.",
    "Panel": "Framed container for related controls or content; use it as a major dashboard building block.",
    "HLayout": "Horizontal flex container for rows, split regions, toolbars, and compact control groups.",
    "VLayout": "Vertical flex container for stacked forms, panels, and page content.",
    "GridLayout": "Responsive grid container; use masonry mode when cards have different natural heights.",
    "FlowLayout": "Wrapping row container for chips, badges, action buttons, and compact controls.",
    "ScrollArea": "Explicit scroll owner for content that can exceed the available viewport.",
    "Splitter": "Resizable split layout with one or more `Pane` children.",
    "Modal": "Overlay dialog container; use `show()` and `close()` at runtime.",
    "Tooltip": "Rich hover overlay with viewport-bounded placement and auto-height content sizing.",
    "Tabs": "Route-style tab container whose optional `::header` strip owns its styled layout height.",
    "Label": "Wrapping text leaf with intrinsic sizing and live `set_value(...)` updates.",
    "DropZone": "Styled `DropTarget` convenience widget with a centered, intrinsically sized label.",
    "Button": "Standard command button with `on_click`.",
    "IconResolution": "Describes canonical built-in icon resolution, alias use, and fallback behavior.",
    "IconResource": "Bounded monochrome stroke geometry used for an application icon override.",
    "IconStroke": "One open or closed polyline within an `IconResource`.",
    "normalize_icon_name": "Normalizes a semantic icon identifier without resolving aliases.",
    "resolve_icon": "Resolves a semantic icon name to the native built-in geometry that will be painted.",
    "BUILTIN_ICONS": "Immutable catalog of canonical native vector icon identities.",
    "ICON_ALIASES": "Read-only mapping from accepted compatibility aliases to canonical icon identities.",
    "Badge": "Compact status label; use `level` and CSS parts for semantic styling.",
    "NumberInput": "Numeric field with stepper controls; use for bounded scalar form values.",
    "DragNumber": "Numeric field optimized for drag-to-adjust workflows.",
    "Dropdown": "Single-selection menu control.",
    "DataFrameTable": "Tabular data viewer with sort, selection, and live frame replacement support.",
    "LinePlot": "2D time-series and streaming line plot.",
    "LimitsBar": "Read-only telemetry display with ordered alarm zones and a live position marker.",
    "AttitudeSphere": "Orientation sphere with pitch, roll, yaw, and an optional numeric readout.",
    "TranslationTrace": "Two-dimensional position trail with distance rings in meters.",
    "AccelerationBars": "Compact signed X/Y/Z acceleration display centered around zero.",
    "RangeHistogram": "Compact histogram with draggable minimum and maximum selection handles.",
    "Scatter3D": "3D point cloud widget with packed data paths, camera controls, and live updates.",
    "ScatterPlot2D": "2D point cloud widget for dense scalar/color plots.",
    "PointStore": "Reusable exact columns, revisions, shared XY/XYZ payloads, exact row queries, and conservative query_box_chunks()/query_frustum_chunks() bounds rejection.",
    "PointStoreOwnership": "Ownership policy for PointStore columns: borrowed, copied, or moved.",
    "Heatmap": "Matrix visualization with scalar color and optional cell labels.",
    "BarChart": "Categorical bar chart with vertical and horizontal modes.",
    "PieChart": (
        "Categorical composition chart with direct slices, frame aggregation, "
        "donut mode, legends, and labels."
    ),
    "CommandPalette": "Searchable command overlay backed by `Command` entries.",
    "TreeNode": "Hierarchical row used inside `TreeView`, with expansion and selection state.",
    "TreeView": "Selectable hierarchical tree for project browsers, scene graphs, and nested navigation.",
    "ExtensionWidget": "Renderer extension leaf for third-party or custom native widget hooks.",
    "PaintWidget": "Pure-Python custom widget base that records a native display list through `PaintContext`.",
    "PaintContext": "Records display-list commands such as rects, lines, polylines, circles, text, and images for a `PaintWidget`.",
    "MeasureConstraints": "Constraint object passed to `PaintWidget.measure(...)`.",
    "NodeGraph": "Canvas-backed node editor for routing graphs, agent workflows, and visual pipelines.",
    "NodeGraphActionTarget": "Transient UI action target that lets node graph sections invoke registered application callbacks.",
    "NodeGraphBindingTarget": "Unified transient GUI binding target that can expose widgets, actions, or both to node graph inspectors.",
    "NodeGraphNode": "Node model for `NodeGraph`, including position, ports, status, and color.",
    "NodeGraphPort": "Input or output socket model used by `NodeGraphNode`.",
    "NodeGraphEdge": "Directed connection between `NodeGraph` ports.",
    "NodeGraphSection": "Region model for grouping nodes by geometry inside a `NodeGraph`.",
    "NodeGraphTemplate": "Palette template model used by `NodeGraph` for canvas-created nodes.",
    "NodeGraphFlowRun": "Serializable result from non-destructive primitive text/message graph execution.",
    "NodeGraphNodeBinding": "Static runtime binding record for one graph node.",
    "NodeGraphSectionBinding": "Static runtime binding record for one graph section and its member nodes.",
    "NodeGraphRuntimeBinding": "Static graph-to-runtime binding plan with registry validation.",
    "NodeGraphRuntimeEdgeBinding": "Static runtime binding record for one directed graph edge.",
    "NodeGraphObjectRegistry": "Static registry of runtime objects declared or referenced by graph configuration.",
    "NodeGraphRuntimeObject": "Serializable static runtime object declaration derived from graph config.",
    "NodeGraphRuntimeObjectRef": "Serializable reference from a graph node to a declared runtime object.",
    "NodeGraphRuntimeEvent": "Schema-versioned runtime event payload for live node graph sessions.",
    "NodeGraphRuntimeHandle": "Transient live runtime object state with an attached non-serializable handle.",
    "NodeGraphRuntimeSession": "Live graph runtime session that owns handles, statuses, validation, and runtime events separately from graph layout data.",
    "NodeGraphRuntimeViewBinding": "Runtime view binding from graph node to runtime object and observable detail view.",
    "multi_agent_node_templates": "Factory for typed runtime-oriented `NodeGraphTemplate` values for multi-agent workflows.",
    "AgentMessage": "Parsed schema-versioned text envelope with routing fields, optional metadata, and body text.",
    "AgentEnvelopeParser": "Incremental parser for terminal transcript message envelopes with partial buffering and deduplication.",
    "AgentEnvelopeParseEvent": "Parser event payload for parsed, partial, malformed, and duplicate envelope outcomes.",
    "AgentRouterQueue": "Model-level target queue for parsed agent messages with delivery status tracking.",
    "AgentRouterQueueItem": "Queue record pairing one parsed agent message with queued, held, delivered, or failed state.",
    "AgentSession": "Python-side model that binds a graph node to a terminal-backed agent session record and append-only logs.",
    "AgentSessionRecord": "Serializable ownership, command metadata, status, capabilities, and safety policy for an agent session.",
    "AgentSessionLogEntry": "Schema-versioned append-only event or transcript entry for an agent session.",
    "TerminalEvent": "Schema-versioned terminal bridge lifecycle or output event payload.",
    "Size": "Logical width/height object returned from `PaintWidget.measure(...)`.",
    "PaintKeyEvent": "Event object delivered to focused extension widget key callbacks.",
    "PaintPointerEvent": "Event object delivered to extension widget pointer and wheel callbacks.",
    "component": "Decorator for reusable stateful Python UI functions.",
    "ToastHandle": "Runtime handle returned from `toast(...)` for updating or dismissing notifications.",
}

_WIDGET_CHOICE_SOURCES: dict[str, dict[str, str]] = {
    "ArrowButton": {"direction": "_DIRECTIONS"},
    "FlexLayout": {
        "direction": "_DIRECTIONS",
        "align_items": "_ALIGNMENTS",
    },
    "RadioGroup": {"orientation": "_ORIENTATIONS"},
    "Scatter3D": {"legend_position": "_LEGEND_POSITIONS"},
    "ScrollArea": {"axis": "_AXES"},
    "SelectableList": {"selection_mode": "_MODES"},
    "Sidebar": {
        "state": "_STATES",
        "compact_mode": "_COMPACT_MODES",
        "mobile_mode": "_MOBILE_MODES",
    },
    "ToggleSwitch": {"label_position": "_LABEL_POSITIONS"},
    "Toolbar": {"orientation": "_ORIENTATIONS"},
    "Window": {"decorations": "_DECORATION_MODES"},
}

_COLORMAP_VALUES = (
    "blues", "cividis", "coolwarm", "gray", "greens", "grey", "hot",
    "inferno", "magma", "plasma", "reds", "turbo", "viridis",
)

_PUBLIC_PARAMETER_CHOICE_VALUES: dict[str, dict[str, tuple[str, ...]]] = {
    "AgentRouterQueueItem": {"status": ("delivered", "failed", "held", "queued")},
    "Badge": {"level": ("danger", "error", "info", "neutral", "success", "warning")},
    "LogView": {"variant": ("activity", "conversation", "debug", "default")},
    "NodeGraph": {"runtime_policy": ("auto", "ephemeral", "manual", "persistent")},
    "toast": {
        "level": ("error", "info", "success", "warning"),
        "position": ("bottom-left", "bottom-right", "top-left", "top-right"),
    },
    "ScatterFrameStream": {"handoff": ("callback", "direct")},
    "ScatterLiveFrame": {"mode": ("actor", "primary")},
    "FlowLayout": {
        "align": ("center", "end", "start"),
        "cross_align": ("center", "end", "start", "stretch"),
    },
    "Separator": {"orientation": ("auto", "horizontal", "vertical")},
    "Splitter": {
        "orientation": ("column", "h", "horizontal", "row", "v", "vertical", "x", "y")
    },
    "Image": {"fit": ("contain", "cover", "stretch")},
    "Heatmap": {"colormap": _COLORMAP_VALUES},
    "Scatter3D": {
        "colormap": _COLORMAP_VALUES,
        "rendering": ("adaptive", "decimated", "density", "exact"),
        "scalar_bar_colormap": _COLORMAP_VALUES,
    },
    "ScatterPlot2D": {
        "colormap": _COLORMAP_VALUES,
        "rendering": ("adaptive", "decimated", "density", "exact"),
        "scalar_bar_colormap": _COLORMAP_VALUES,
    },
    "PieChart": {
        "aggregate": ("count", "max", "mean", "min", "sum"),
        "label_mode": ("auto", "inside", "legend", "none", "outside"),
        "value_mode": ("both", "none", "percent", "value"),
        "legend_position": ("bottom", "left", "none", "right", "top"),
    },
    "Histogram": {
        "mode": ("count", "density", "percent", "probability"),
        "interaction": ("box_zoom", "inspect", "pan", "zoom"),
    },
    "BarChart": {
        "aggregate": ("count", "max", "mean", "min", "sum"),
        "orientation": ("horizontal", "vertical"),
    },
    "LinePlot": {
        "interaction": ("box_zoom", "inspect", "pan", "zoom"),
        "legend_position": ("bottom-left", "bottom-right", "top-left", "top-right"),
        "line_style": ("dash", "dash-dot", "dashed", "dashdot", "dot", "dotted", "solid"),
        "line_styles": ("dash", "dash-dot", "dashed", "dashdot", "dot", "dotted", "solid"),
    },
}

_METHOD_CHOICE_VALUES: dict[str, dict[str, tuple[str, ...]]] = {
    "AgentRouterQueueItem": {
        "set_status.status": ("delivered", "failed", "held", "queued")
    },
    "NodeGraph": {
        "resolved_runtime_policy.policy": ("auto", "ephemeral", "manual", "persistent")
    },
    "PaintContext": {
        "text.align": ("center", "left", "right"),
        "image.fit": ("contain", "cover", "stretch"),
    },
    "Heatmap": {"set_colormap.colormap": _COLORMAP_VALUES},
    "Scatter3D": {
        "add_stream.mode": ("append", "ring"),
        "add_label.anchor": ("bottom", "center", "left", "right", "top"),
        "update_label.anchor": ("bottom", "center", "left", "right", "top"),
        "show_legend.position": ("bottom-left", "bottom-right", "top-left", "top-right"),
        "set_point_style.style": ("circle", "gaussian", "square"),
        "set_rendering.rendering": ("adaptive", "decimated", "density", "exact"),
        "flatten_view.plane": ("xy", "xy-", "xz", "xz-", "yz", "yz-"),
        "set_colormap.colormap": _COLORMAP_VALUES,
        "show_scalar_bar.colormap": _COLORMAP_VALUES,
        "scalar_bar.colormap": _COLORMAP_VALUES,
    },
    "PieChart": {
        "set_label_mode.mode": ("auto", "inside", "legend", "none", "outside"),
        "set_legend_position.position": ("bottom", "left", "none", "right", "top"),
        "set_value_mode.mode": ("both", "none", "percent", "value"),
    },
    "Histogram": {"set_interaction.interaction": ("box_zoom", "inspect", "pan", "zoom")},
    "LinePlot": {"set_interaction.interaction": ("box_zoom", "inspect", "pan", "zoom")},
}

_LIVE_METHOD_FAMILIES: dict[str, tuple[str, ...]] = {
    "Label": ("set_value", "set_style", "set_class"),
    "TextInput": ("set_value",),
    "Checkbox": ("set_checked",),
    "Dropdown": ("set_value",),
    "DataFrameTable": ("set_frame",),
    "LinePlot": ("set_data", "append_points", "clear", "fit"),
    "LimitsBar": ("set_value", "set_limits"),
    "AttitudeSphere": ("set_orientation", "set_pitch_roll_yaw", "set_chrome"),
    "TranslationTrace": ("set_position", "set_range", "clear_trail"),
    "AccelerationBars": ("set_values", "set_range", "set_show_values"),
    "RangeHistogram": ("set_range", "set_bins"),
    "Scatter3D": (
        "set_points",
        "set_prepared_points",
        "enqueue_prepared_points",
        "create_live_frame",
        "fit",
        "set_camera",
    ),
    "Modal": ("show", "close"),
    "CommandPalette": ("show", "close"),
    "ToastHandle": ("update", "dismiss"),
}

_REFERENCE_DETAILS = {
    "LimitsBar": """
`LimitsBar` maps one finite telemetry value across five ordered alarm zones.
When thresholds are omitted they default to 10%, 25%, 75%, and 90% of the
configured domain. Values outside `min`/`max` remain available through
`value`; only the painted marker is pegged to the nearest endpoint.

State boundaries are exact:

- `red-low`: `value <= red_low`
- `yellow-low`: `red_low < value <= yellow_low`
- `green`: `yellow_low < value < yellow_high`
- `yellow-high`: `yellow_high <= value < red_high`
- `red-high`: `value >= red_high`

`set_limits(...)` validates the complete resulting ordering. Any omitted argument retains its current value.
For streaming dashboards, group many
`set_value(...)` calls inside `app.update_batch()` so visual changes are sent
as one property packet and can use targeted retained-paint updates.

Style the surface and zones independently:

```css
LimitsBar.telemetry { height: 18px; }
LimitsBar.telemetry::track {
    background: #18202b;
    border: 1px solid #526173;
    border-radius: 6px;
}
LimitsBar.telemetry::red-low,
LimitsBar.telemetry::red-high { background: #e0525e; }
LimitsBar.telemetry::yellow-low,
LimitsBar.telemetry::yellow-high { background: #e7b84b; }
LimitsBar.telemetry::green { background: #42bd83; }
LimitsBar.telemetry::indicator {
    width: 5px;
    height: 14px;
    background: white;
    border: 1px solid #10151d;
    border-radius: 2px;
}
```

The linked probe contains eight complete CSS treatments plus live limit and
out-of-range demonstrations.
""",
    "Window": """
`Window(..., decorations="native")` uses the platform titlebar.
`decorations="client"` builds retained DragonGUI titlebar nodes so the chrome
can be themed with CSS:

- `WindowTitlebar` is the draggable titlebar surface.
- `WindowTitle` shrinks to preserve the controls and uses ellipsis for a long
  title.
- `WindowMinimize`, `WindowMaximize`, and `WindowClose` are vector
  `IconButton` controls with accessible names and wrapped tooltips.

Client-decorated windows can be moved by dragging an unoccupied part of the
titlebar. Interactive titlebar descendants keep their normal click behavior.
Keep the titlebar in normal window flow; do not add a second application
titlebar above it.
""",
    "Tooltip": """
There are two tooltip forms:

- Pass `tooltip="Short help text"` to a widget for a framework-managed static
  tooltip. Static tooltips wrap and size their surface from the shaped text,
  padding, border, and available viewport.
- Use `Tooltip(target=widget, width=280, height=None)` for rich arbitrary
  content. A missing height is content-sized; pass a positive height only when
  the rich surface must be explicitly bounded.

Tooltip clipping behavior: tooltips are promoted to window overlay space. They
may extend beyond the target's panel or scroll clip, but remain constrained to
the window viewport.
Do not compensate for a parent panel with oversized fixed heights or negative
margins.
""",
    "Tabs": """
`Tabs` may own `Tab` page content or act as a standalone route strip. An
unstyled container paints only the individual tab buttons. If CSS gives
`Tabs::header` a height, background, border, or divider, the `Tabs` layout box
owns that header height and subsequent siblings start below it.

Use `Tab::tab`, `Tab::accent`, and `Tab::badge` for individual buttons. Use
`Tabs::header` only for shared strip chrome. In scrollable workspaces, keep the
tab strip outside the scroll owner when it should remain pinned.
""",
    "Label": """
`Label(text, wrap=True)` wraps by default and contributes its shaped text size
to normal layout. Use `wrap=False` for one-line status or chrome labels and
pair constrained text with `text-overflow: ellipsis` plus hidden overflow when
truncation is intentional.

Intrinsic labels reserve their normal text insets and a small rasterization allowance,
so examples should not add one-off width or padding hacks merely to
keep the final character visible. Use `set_value(...)` for live text changes.
""",
    "DropZone": """
`DropZone(label, accept=..., on_drop=...)` is a styled `DropTarget` convenience
widget. It creates a child label and centers it on both axes with the same
`align-items`/`justify-content` layout path available to other flex
containers.

```python
dg.DropZone(
    "Drop a sheet name here",
    accept="forge-sheet",
    style={"height": 96},
    on_drop=handle_drop,
)
```

The label retains intrinsic text width and rasterization room. Set the zone's
height or padding for visual density; do not position the label manually.
Use `DropTarget` instead when the target must contain arbitrary child widgets.
""",
    "Terminal": """
Use `Terminal` to embed an interactive command-line program in a DragonGUI app.
It renders xterm.js inside `HtmlReport` and connects it to a localhost WebSocket
bridge. On Windows, install `pywinpty` for true ConPTY behavior; without it the
widget falls back to ordinary subprocess pipes, which are useful for simple
commands but not reliable for full-screen CLIs.

Typical use:
```python
dg.Terminal("powershell.exe", height=520)
dg.Terminal("codex", height=640)
dg.Terminal("claude", height=640)
```

Runtime rules:
- The widget starts a localhost bridge when it is constructed.
- Call `terminal.stop()` when manually tearing down long-lived instances.
- Interactive tools such as Codex and Claude Code need `pywinpty` on Windows.
- The embedded view needs WebView2 script support. DragonGUI loads its packaged
  xterm.js, fit-addon, and stylesheet assets locally; normal terminal startup
  does not depend on a CDN.
""",
    "ExtensionWidget": """
Use `ExtensionWidget` when a third-party/native leaf needs a stable serialized
extension type and JSON-compatible props. It is lower level than
`@dg.component`: choose components first when the widget can be built from
existing DragonGUI controls.

Event hooks:
- `on_click()` receives normal click activation.
- `on_pointer_down(PaintPointerEvent)`, `on_pointer_move(PaintPointerEvent)`,
  `on_pointer_up(PaintPointerEvent)`, and `on_wheel(PaintPointerEvent)` receive
  local pointer coordinates and deltas.
- `on_key_down(PaintKeyEvent)` fires when the extension widget is focused.

Layout rules:
- Use `intrinsic_width` and `intrinsic_height` for the natural size.
- CSS `width`/`height` can still override or stretch the leaf.
- `disabled=True` suppresses hit testing and callbacks.

Related probes:
- `examples/css_feature_probes/custom_composite_widget_probe.py`
- `examples/css_feature_probes/paint_widget_events_probe.py`
""",
    "PaintWidget": """
Use `PaintWidget` when a custom widget needs native drawing but does not need a
new Rust widget type. Subclass it, override `measure(constraints)` and
`paint(ctx)`, and let DragonGUI serialize the display list.

Core pattern:
```python
class Sparkline(dg.PaintWidget):
    def __init__(self, values, **kwargs):
        self.values = list(values)
        super().__init__(extension_type="sparkline", **kwargs)

    def measure(self, constraints):
        return constraints.clamp(dg.Size(180, 64))

    def paint(self, ctx):
        ctx.rounded_rect(0, 0, ctx.width, ctx.height, radius=8, fill="surface")
        ctx.polyline([[0, 40], [60, 12], [180, 28]], stroke="accent", width=2)
```

Supported display-list commands:
- `ctx.rect(...)` and `ctx.rounded_rect(...)`
- `ctx.line(...)` and `ctx.polyline(...)`
- `ctx.circle(...)`
- `ctx.text(...)`
- `ctx.image(...)` using filesystem-backed paths like `Image`

Runtime rules:
- Call `repaint()` after changing fields used by `paint(ctx)`.
- Mounted shape/text display lists use a paint-only native update and preserve
  widget identity, styles, layout, callbacks, and retained state.
- Display lists containing `ctx.image(...)` use the structural compatibility
  path so native image resources can be discovered and synchronized.
- Keep `paint(ctx)` deterministic and fast; it runs when props are generated.
- Use theme tokens such as `surface`, `text`, `muted`, and `accent` for colors
  when the widget should follow the app style.
- Use pointer/key callbacks only for lightweight input handling; schedule slow
  work through the app runtime.

Related probes:
- `examples/css_feature_probes/paint_widget_sparkline_probe.py`
- `examples/css_feature_probes/paint_widget_events_probe.py`
""",
    "PaintContext": """
`PaintContext` is the drawing recorder passed to `PaintWidget.paint(ctx)`.
It records logical coordinates inside the widget's measured size; the native
renderer scales the display list to the widget's actual layout rect.

Color values may be:
- theme tokens such as `accent`, `surface`, `text`, `muted`, `danger`
- CSS-like strings such as `#7dd3fc`
- RGB/RGBA tuples in either 0-1 float or 0-255 integer form

Use `stroke_width` for rectangle outlines. `line(...)` and `polyline(...)`
use `width` for stroke thickness.
""",
    "PaintPointerEvent": """
Fields:
- `widget_id`: target extension widget id.
- `event`: `pointer_down`, `pointer_move`, `pointer_up`, or `wheel`.
- `x`, `y`: window-space physical coordinates.
- `local_x`, `local_y`: coordinates relative to the extension widget rect.
- `dx`, `dy`: pointer movement delta or wheel delta depending on event type.
- `button`: mouse button name for pointer down/up, when available.

Use local coordinates for custom hit regions and window coordinates only when
coordinating with overlays or other widgets.
""",
    "PaintKeyEvent": """
Fields:
- `widget_id`: focused extension widget id.
- `event`: currently `key_down`.
- `key`: normalized logical key name such as `Enter`, `Escape`, or a character.
- `text`: text payload when the key generates text.
- `shift`, `ctrl`, `alt`, `super`: modifier state.
- `repeat`: whether the key event is an auto-repeat.

Click or tab-focus an extension widget before expecting key events.
""",
    "MeasureConstraints": """
Passed to `PaintWidget.measure(...)`. Use `constraints.clamp(dg.Size(...))` so
custom widgets respect explicit CSS/window constraints and do not overflow
their parent panel.
""",
    "Size": """
Return `Size(width, height)` from `PaintWidget.measure(...)`. Width and height
must be positive finite logical pixel values.
""",
    "component": """
`@component` turns a function of `(ctx, *args, **kwargs)` into a reusable
component definition. Calling it outside another component render returns a
`ComponentInstance`. Calling it during a render immediately returns the child
widget and requires an explicit, non-empty `key`.

Every component function must return one DragonGUI `Widget`. When a component
instance is passed as the root of `App.run(...)`, that widget must be a
`Window`.
""",
    "ComponentCtx": """
Call `ctx.state(key, default)` once per unique, non-empty key during each
render. The default initializes a missing slot; later renders retain the
current value rather than reapplying the default.

`ctx.app` is `None` until the component tree is attached to a running app.
Nested component identity is the component definition plus its explicit
`key`.
""",
    "StateSlot": """
Read state through `slot.value` and update it with `slot.set(value)`. A shallowly
equal value is a no-op. Set state from event callbacks or scheduled work, not
while the component function is rendering.

For a mounted component, a changed value rerenders and patches its retained
widget tree. A failed render or patch rolls the state value back and reraises
the error. Before mounting, a setter updates stored state but has no live tree
to patch.
""",
    "ComponentInstance": """
A top-level component call produces a `ComponentInstance`; its optional `key`
must be a non-empty string. `App.run(instance)` requires the component to
render a `Window`. Nested components are rendered directly and must always be
called with an explicit stable key.
""",
}

_PARAMETER_NOTES = {
    "FileDialog": (
        "Without `on_select`, methods block synchronously and return the selected path/list, or `None` on cancel.",
        "With `on_select`, methods return `None` immediately and run the native dialog on a background thread.",
        "Pass `app` with an asynchronous callback to schedule it through `app.call_soon_threadsafe`; without `app`, the callback runs on the dialog worker and must not mutate live widgets.",
        "`filters` is a sequence of `(label, extensions)` pairs with non-empty labels and extension lists.",
    ),
    "open_file_dialog": (
        "Returns one path or `None` synchronously when `on_select` is omitted.",
        "With `on_select`, returns `None` immediately; pass `app` before mutating live widgets in the callback.",
    ),
    "open_files_dialog": (
        "Returns a list of paths or `None` synchronously when `on_select` is omitted.",
        "With `on_select`, returns `None` immediately; pass `app` before mutating live widgets in the callback.",
    ),
    "pick_folder_dialog": (
        "Returns one folder path or `None` synchronously when `on_select` is omitted.",
        "With `on_select`, returns `None` immediately; pass `app` before mutating live widgets in the callback.",
    ),
    "save_file_dialog": (
        "Returns one save path or `None` synchronously when `on_select` is omitted.",
        "With `on_select`, returns `None` immediately; pass `app` before mutating live widgets in the callback.",
    ),
    "alert": (
        "Returns a `Modal` immediately; it does not block for a result.",
        "`on_close()` is the completion notification and receives no arguments.",
    ),
    "confirm": (
        "Returns a `Modal` immediately; it does not return a boolean result.",
        "Use zero-argument `on_confirm()` and `on_cancel()` callbacks for the decision.",
    ),
    "Terminal": (
        "`command` is the executable or argv sequence to wrap.",
        "Install `pywinpty` on Windows for Codex/Claude-style interactive PTY behavior.",
        "The widget uses a localhost WebSocket bridge and xterm.js inside HtmlReport.",
    ),
    "App": (
        "`theme` sets the starting colors/radii/fonts.",
        "`loading_screen` accepts `LoadingScreen` for native startup progress.",
        "Use `stylesheet(...)` after construction for CSS.",
    ),
    "Window": (
        "`title` is required.",
        "`width` and `height` are startup size hints; layout should still be responsive.",
        "`decorations` is `native` or `client`; client chrome is CSS-styleable and its titlebar is draggable.",
    ),
    "AppShell": (
        "Use directly inside `Window` for app-style layouts.",
        "It defaults to a bounded full-window horizontal layout with hidden outer overflow.",
        "Pair it with `Body` for the flexible scroll-owning main pane.",
    ),
    "Body": (
        "`scroll` accepts the same axis values as `ScrollArea`: `y`, `x`, `both`, or `none`.",
        "It defaults to `min_width=0`, `min_height=0`, and flexible fill behavior.",
        "Use it as the main content pane inside `AppShell` instead of a raw `HLayout` or `Panel`.",
    ),
    "WorkbenchLayout": (
        "Use directly inside `Window` for prompt/control/conversation/debug workbench apps.",
        "It defaults to full-window vertical fill with hidden outer overflow.",
        "Pair it with `Toolbar`, `WorkbenchMain`, `Tabs`, and `StatusBar` for focused app layouts.",
    ),
    "WorkbenchMain": (
        "`scroll` accepts the same axis values as `ScrollArea`: `y`, `x`, `both`, or `none`.",
        "It flexes to consume remaining height and owns scrolling for the main workbench surface.",
        "Use it for conversation/output content so settings and status stay visible.",
    ),
    "Panel": (
        "`title` creates the panel header.",
        "`width` constrains the panel; set height through `style` and prefer `flex_grow` for responsive fill.",
        "For bounded overflowing content, use `style={\"overflow_y\": \"auto\"}` or a nested `ScrollArea`.",
        "When a `Panel` is the first visible body inside an active `Tab`, its top corners are squared so the tab and panel connect cleanly.",
    ),
    "Tabs": (
        "`value` selects the active child tab; omit it to select the first tab.",
        "`Tabs::header` is opt-in chrome: unstyled tabs render without a full-width colored header band.",
        "A styled `Tabs::header` height is owned by the Tabs layout box, so following content starts below the strip.",
    ),
    "Tab": (
        "`label` is the visible tab text.",
        "`value` is the route value used by the parent `Tabs`.",
        "Use `Tab::tab`, `accent`, and `badge` for per-tab chrome; `:selected` targets the active tab.",
    ),
    "HLayout": (
        "Use for rows and horizontal control groups.",
        "`gap`, `padding`, `align_items`, and `flex_grow` are the important layout controls.",
    ),
    "VLayout": (
        "Use for stacked panels/forms.",
        "`gap`, `padding`, `align_items`, and `flex_grow` are the important layout controls.",
    ),
    "GridLayout": (
        "`columns` fixes the column count.",
        "`min_column_width` enables responsive auto-fill style layouts.",
        "`masonry=True` packs variable-height cards without row-aligned gaps.",
    ),
    "FlowLayout": (
        "Use for chips, badges, tool rows, and wrapped action groups.",
        "`gap`, `row_gap`, and `align_items` control wrapping density.",
    ),
    "ScrollArea": (
        "Use as the explicit owner for scrollable content.",
        "`height` or flex constraints usually need to bound the scroll area.",
    ),
    "Tooltip": (
        "`target` accepts a widget or widget id.",
        "`width` must be positive; `height=None` sizes rich tooltip content automatically.",
        "Tooltip geometry escapes ancestor panel clips but remains bounded by the window viewport.",
    ),
    "Label": (
        "`wrap=True` is the default; use `wrap=False` for deliberate single-line text.",
        "Labels contribute shaped intrinsic text size and support live `set_value(...)` updates.",
    ),
    "DropZone": (
        "`label` is centered on both axes by the widget's default flex alignment.",
        "`accept` filters drag kinds and `on_drop(DragDropPayload)` receives accepted drops.",
        "Set the surface height or padding for density; do not manually offset the child label.",
    ),
    "Splitter": (
        "`orientation` controls horizontal vs vertical panes.",
        "Use `Pane(size=..., min_size=..., flex=...)` for each resizable region.",
    ),
    "Pane": (
        "`size` is the current pane size along the splitter axis.",
        "`min_size`, `max_size`, and `flex` constrain resizing.",
    ),
    "Button": (
        "`text` is required.",
        "`on_click` should be short and non-blocking.",
        "`badge` adds compact status text to the button.",
    ),
    "IconButton": (
        "`icon` should be one of the built-in symbol names.",
        "Use CSS color/foreground to keep the glyph visible across themes.",
    ),
    "Dropdown": (
        "`items` must be non-empty.",
        "`value` should match one of the items.",
        "`on_change(value)` receives the selected item string.",
    ),
    "NumberInput": (
        "`value` is normalized to a float.",
        "`min`, `max`, and `step` constrain keyboard and stepper changes.",
        "`on_change(value)` receives the new float.",
    ),
    "DragNumber": (
        "`speed` controls drag sensitivity.",
        "`min`, `max`, and `step` constrain the adjusted value.",
    ),
    "RangeSlider": (
        "`value` is a `(low, high)` pair.",
        "`min`, `max`, and `step` define the track and keyboard increments.",
    ),
    "LimitsBar": (
        "`value`, `min`, `max`, and every threshold must be finite; values may lie outside the display domain.",
        "Omitted thresholds default to 10%, 25%, 75%, and 90% of the domain.",
        "Thresholds must satisfy `min <= red_low <= yellow_low <= yellow_high <= red_high <= max`.",
        "`disabled=True` exposes the `:disabled` visual state; the widget is always read-only.",
    ),
    "TextInput": (
        "`value` is the editable text.",
        "`placeholder` is shown when empty.",
        "`on_change(value)` receives committed text updates.",
    ),
    "TextArea": (
        "`rows` controls the preferred visible height.",
        "`wrap=False` enables horizontal scrolling for long lines.",
    ),
    "PropertyGrid": (
        "`values` is the backing mapping.",
        "`schema` describes labels/editors/sections.",
        "`on_change(PropertyChange)` receives edited keys and values.",
    ),
    "NodeGraph": (
        "NOT READY FOR USAGE: this API is experimental and incomplete; do not use it in application or production code.",
        "`nodes` accepts `NodeGraphNode` instances or mappings. "
        "Use `NodeGraphEdge` to connect output ports to input ports. "
        "`on_node_select(node_id)` and `on_node_move(node_id, x, y)` are compatibility callbacks.",
        "`on_graph_event(payload)` receives schema-versioned mapping payloads for all canvas events. "
        "Event names, payload fields, runtime policies, bindings, templates, and persistence behavior are not stable.",
    ),
    "DataFrameTable": (
        "`frame` can be a pandas/polars-like object or DragonGUI table payload.",
        "`page_size` bounds visible row work.",
        "`on_select(TableSelection)` and `on_sort(TableSort)` receive structured payloads.",
    ),
    "LinePlot": (
        "`series`/`data` define startup values.",
        "Use `append_points(...)` for streaming updates.",
        "Use `auto_fit`, `window_size`, and interaction settings for live plots.",
    ),
    "Scatter3D": (
        "`frame`, `x`, `y`, and `z` define point columns.",
        "Use prepared payloads for high-frequency or high-count updates.",
        "`rendering='decimated'` keeps deterministic spatial source representatives; "
        "`density` uses a CPU density grid for compact 2D data. 3D derived modes fall "
        "back observably to exact rendering; `adaptive` selects density for dense 2D sources. "
        "PointStore-backed full-view decimation and settled viewport products are "
        "reused from a bounded CPU-product cache.",
        "`on_pick(ScatterPick)` receives selected point information.",
    ),
    "ScatterPlot2D": (
        "`frame`, `x`, and `y` define point columns.",
        "Use for flat dense plots; use `Scatter3D` only when orbit/depth is needed.",
        "`rendering` accepts `exact`, `decimated`, `density`, or `adaptive`; decimated "
        "keeps spatial source representatives, density uses count-weighted grid centroids, "
        "and adaptive selects density for sufficiently dense sources.",
    ),
    "Heatmap": (
        "`matrix` must be rectangular 2D numeric data.",
        "`x_labels` and `y_labels` should match column/row counts.",
        "`on_hover(HeatmapCell | None)` receives cell hover updates.",
    ),
    "BarChart": (
        "`data` or `BarChartData` defines categories and series.",
        "`orientation='horizontal'` needs enough left label margin.",
        "`on_hover(BarChartBar | None)` receives bar hover updates.",
    ),
    "PieChart": (
        "Use `labels`/`values` for direct slices or `data` plus `category` for frame aggregation.",
        "`aggregate` supports `count`, `sum`, `mean`, `min`, and `max`.",
        "`top_n`, `donut`, `legend_position`, `label_mode`, and `value_mode` "
        "control summarization and presentation.",
        "`center_value`, `center_label`, and `show_toolbar=True` support dashboard-style donuts.",
    ),
    "CommandPalette": (
        "`commands` is a list of `Command` entries.",
        "`open` controls overlay visibility.",
        "`on_run(command)` can centralize command execution.",
    ),
    "TreeNode": (
        "`label` and `node_id` must be non-empty.",
        "`expanded`, `selected`, and `leaf` describe the row state.",
        "`on_select(selected)` and `on_expand(expanded)` receive boolean row changes.",
    ),
    "TreeView": (
        "`items` accepts mappings, `(label, id)` tuples, or strings.",
        "`selected` must match an existing node id when provided.",
        "`on_select(node_id)` receives the selected node id.",
    ),
    "ExtensionWidget": (
        "`extension_type` is required and should be stable.",
        "`props` must be JSON-compatible.",
        "`intrinsic_width` and `intrinsic_height` tell layout the natural leaf size.",
    ),
    "PaintWidget": (
        "`extension_type` identifies the custom widget family.",
        "`on_pointer_*`, `on_wheel`, and `on_key_down` are optional lightweight input hooks.",
        "Override `measure(...)` and `paint(ctx)` in subclasses.",
    ),
}

_EXAMPLE_METADATA: dict[str, dict[str, tuple[str, ...]]] = {
    "Terminal": {"examples": ("examples/older/all_features_v3_demo.py",)},
    "Panel": {
        "probes": (
            "examples/css_feature_probes/layout_panel_bounds_probe.py",
            "examples/css_feature_probes/layout_flex_stress_probe.py",
        )
    },
    "GridLayout": {
        "probes": (
            "examples/css_feature_probes/responsive_layout_probe.py",
            "examples/css_feature_probes/layout_grid_masonry_probe.py",
        )
    },
    "FlowLayout": {"probes": ("examples/css_feature_probes/layout_flex_stress_probe.py",)},
    "ScrollArea": {
        "probes": (
            "examples/css_feature_probes/overflow_scrollbar_probe.py",
            "examples/css_feature_probes/layout_scrollable_composites_probe.py",
        )
    },
    "Splitter": {
        "probes": (
            "examples/css_feature_probes/splitter_probe.py",
            "examples/css_feature_probes/layout_overlay_collision_probe.py",
        )
    },
    "Tabs": {"probes": ("examples/css_feature_probes/navigation_widgets_probe.py",)},
    "Tab": {"probes": ("examples/css_feature_probes/navigation_widgets_probe.py",)},
    "Modal": {
        "probes": (
            "examples/css_feature_probes/overlay_stack_probe.py",
            "examples/css_feature_probes/layout_overlay_collision_probe.py",
        )
    },
    "MenuBar": {
        "probes": (
            "examples/css_feature_probes/navigation_widgets_probe.py",
            "examples/css_feature_probes/menu_overlays_probe.py",
        )
    },
    "Toolbar": {"probes": ("examples/css_feature_probes/toolbar_probe.py",)},
    "CommandPalette": {
        "probes": ("examples/css_feature_probes/command_palette_probe.py",)
    },
    "TreeNode": {
        "probes": (
            "examples/css_feature_probes/tree_view_probe.py",
            "examples/css_feature_probes/layout_scrollable_composites_probe.py",
        )
    },
    "TreeView": {
        "probes": (
            "examples/css_feature_probes/tree_view_probe.py",
            "examples/css_feature_probes/layout_scrollable_composites_probe.py",
        )
    },
    "PropertyGrid": {"probes": ("examples/css_feature_probes/property_grid_probe.py",)},
    "CodeEditor": {
        "probes": (
            "examples/css_feature_probes/code_editor_probe.py",
            "examples/css_feature_probes/layout_scrollable_composites_probe.py",
        )
    },
    "LogView": {"probes": ("examples/css_feature_probes/log_view_probe.py",)},
    "LoadingSpinner": {"probes": ("examples/css_feature_probes/loading_spinner_probe.py",)},
    "ProgressBar": {"examples": ("examples/nexus_studio_stress_demo.py",)},
    "LimitsBar": {"probes": ("examples/css_feature_probes/limits_bar_probe.py",)},
    "DataFrameTable": {
        "probes": (
            "examples/css_feature_probes/data_table_upgrades_probe.py",
            "examples/css_feature_probes/layout_scrollable_composites_probe.py",
        )
    },
    "LinePlot": {
        "probes": (
            "examples/css_feature_probes/line_plot_stream_benchmark_probe.py",
            "examples/css_feature_probes/layout_plot_embedding_probe.py",
        )
    },
    "Scatter3D": {
        "probes": (
            "examples/css_feature_probes/scatter3d_probe.py",
            "examples/css_feature_probes/scatter3d_dense_probe.py",
        )
    },
    "ScatterPlot2D": {"probes": ("examples/css_feature_probes/scatter_plot_2d_probe.py",)},
    "Heatmap": {
        "probes": (
            "examples/css_feature_probes/heatmap_probe.py",
            "examples/css_feature_probes/layout_plot_embedding_probe.py",
        )
    },
    "BarChart": {"probes": ("examples/css_feature_probes/bar_chart_probe.py",)},
    "PieChart": {"probes": ("examples/css_feature_probes/pie_chart_probe.py",)},
    "DragSource": {"probes": ("examples/css_feature_probes/drag_drop_probe.py",)},
    "DropTarget": {"probes": ("examples/css_feature_probes/drag_drop_probe.py",)},
    "DropZone": {"probes": ("examples/css_feature_probes/drag_drop_probe.py",)},
    "ExtensionWidget": {
        "probes": (
            "examples/css_feature_probes/custom_composite_widget_probe.py",
            "examples/css_feature_probes/paint_widget_events_probe.py",
        )
    },
    "PaintWidget": {
        "probes": (
            "examples/css_feature_probes/paint_widget_sparkline_probe.py",
            "examples/css_feature_probes/paint_widget_events_probe.py",
        )
    },
}


def _symbol_to_section_name(name: str) -> str:
    if name in _SECTION_NAME_OVERRIDES:
        return _SECTION_NAME_OVERRIDES[name]
    if "_" in name and name.lower() == name:
        return name
    out = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", "_", name)
    out = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", out)
    return out.lower()


def _widget_kind_for_symbol(name: str) -> str:
    return _WIDGET_KIND_OVERRIDES.get(name, _symbol_to_section_name(name))


def _object_for_symbol(name: str) -> Any | None:
    if name == "HelpSection":
        return HelpSection
    if name in _SIGNATURE_OVERRIDES:
        return None

    from . import _backend as backend_module
    from . import agent_messages as agent_messages_module
    from . import agent_session as agent_session_module
    from . import app as app_module
    from . import components as components_module
    from . import diagnostics as diagnostics_module
    from . import dialogs as dialogs_module
    from . import icons as icons_module
    from . import notifications as notifications_module
    from . import point_store as point_store_module
    from . import node_graph as node_graph_module
    from . import runtime as runtime_module
    from . import theme as theme_module
    from . import terminal as terminal_module
    from . import thread_monitor as thread_monitor_module
    from . import vdom as vdom_module
    from . import widgets as widgets_module

    modules = (
        widgets_module,
        agent_messages_module,
        agent_session_module,
        app_module,
        components_module,
        dialogs_module,
        icons_module,
        diagnostics_module,
        notifications_module,
        point_store_module,
        node_graph_module,
        runtime_module,
        theme_module,
        terminal_module,
        thread_monitor_module,
        vdom_module,
        backend_module,
    )
    for module in modules:
        if hasattr(module, name):
            return getattr(module, name)
    return None


def _annotation_text(annotation: object) -> str:
    if annotation is inspect.Signature.empty:
        return ""
    if isinstance(annotation, str):
        text = annotation
    else:
        text = getattr(annotation, "__name__", None) or str(annotation)
    return text.replace("typing.", "")


def _default_text(name: str, default: object) -> str | None:
    if default is inspect.Signature.empty:
        return None
    if type(default) is object:
        return "_AUTO_PARENT" if name == "parent" else "_UNSET"
    if default is None or isinstance(default, (bool, int, float, str)):
        return repr(default)
    if default is Ellipsis:
        return "..."
    if isinstance(default, (tuple, list, dict, set)):
        return repr(default)
    text = repr(default)
    if re.match(r"<.+ at 0x[0-9a-fA-F]+>", text):
        return type(default).__name__
    return text


def _format_parameter(parameter: inspect.Parameter) -> str:
    name = parameter.name
    if parameter.kind is inspect.Parameter.VAR_POSITIONAL:
        name = f"*{name}"
    elif parameter.kind is inspect.Parameter.VAR_KEYWORD:
        name = f"**{name}"

    annotation = _annotation_text(parameter.annotation)
    if annotation:
        name = f"{name}: {annotation}"

    default = _default_text(parameter.name, parameter.default)
    if default is not None:
        name = f"{name} = {default}"
    return name


def _format_signature(name: str, signature: inspect.Signature) -> str:
    parts: list[str] = []
    inserted_keyword_marker = False
    positional_only_count = 0
    parameters = list(signature.parameters.values())
    for index, parameter in enumerate(parameters):
        if parameter.kind is inspect.Parameter.POSITIONAL_ONLY:
            positional_only_count += 1
        if (
            parameter.kind is inspect.Parameter.KEYWORD_ONLY
            and not inserted_keyword_marker
            and not any(
                previous.kind is inspect.Parameter.VAR_POSITIONAL
                for previous in parameters[:index]
            )
        ):
            parts.append("*")
            inserted_keyword_marker = True
        parts.append(_format_parameter(parameter))
        if positional_only_count and index + 1 == positional_only_count:
            parts.append("/")

    return_annotation = _annotation_text(signature.return_annotation)
    suffix = f" -> {return_annotation}" if return_annotation else ""
    return f"{name}({', '.join(parts)}){suffix}"


def _signature_for_symbol(name: str) -> str:
    if name in _SIGNATURE_OVERRIDES:
        return _SIGNATURE_OVERRIDES[name]
    obj = _object_for_symbol(name)
    if obj is None:
        return name
    try:
        return _format_signature(name, inspect.signature(obj))
    except (TypeError, ValueError):
        return name


def _public_members_for_symbol(name: str) -> tuple[list[tuple[str, str]], list[str]]:
    obj = _object_for_symbol(name)
    if obj is None or not inspect.isclass(obj):
        return [], []

    methods: list[tuple[str, str]] = []
    properties: list[str] = []
    for member_name, raw_member in obj.__dict__.items():
        if member_name.startswith("_"):
            continue
        if isinstance(raw_member, property):
            properties.append(member_name)
            continue

        target: object | None = None
        drop_first_parameter = True
        if isinstance(raw_member, staticmethod):
            target = raw_member.__func__
            drop_first_parameter = False
        elif isinstance(raw_member, classmethod):
            target = raw_member.__func__
        elif inspect.isfunction(raw_member):
            target = raw_member

        if target is None:
            continue
        try:
            signature = inspect.signature(target)
        except (TypeError, ValueError):
            methods.append((member_name, member_name))
            continue
        if drop_first_parameter:
            parameters = list(signature.parameters.values())
            if parameters and parameters[0].name in {"self", "cls"}:
                signature = signature.replace(parameters=parameters[1:])
        methods.append((member_name, _format_signature(member_name, signature)))

    return sorted(methods), sorted(properties)


def _css_parts_for_symbol(name: str) -> tuple[str, tuple[str, ...]]:
    from ._widget_capabilities import capability_by_public_type

    kind = _widget_kind_for_symbol(name)
    capability = capability_by_public_type().get(name)
    if capability is None:
        return kind, ()
    parts = {
        part
        for renderer_parts in capability["parts"].values()
        for part in renderer_parts
    }
    return kind, tuple(sorted(parts))


def _summary_for_symbol(name: str, category: str) -> str:
    if name in _SYMBOL_NOTES:
        summary = _SYMBOL_NOTES[name]
    elif category == "widget":
        summary = f"Public widget reference for `{name}`."
    elif category == "dataclass":
        summary = f"Public payload/data structure reference for `{name}`."
    elif category == "dialog":
        summary = f"Dialog API reference for `{name}`."
    elif category == "component":
        summary = f"Component model reference for `{name}`."
    else:
        summary = f"Runtime API reference for `{name}`."
    if name in _NODE_GRAPH_SYMBOLS:
        return f"NOT READY FOR USAGE — experimental NodeGraph API. {summary}"
    return summary


def _reference_leaf(
    symbol: str,
    category: str,
    *,
    related: tuple[str, ...] = (),
) -> HelpSection:
    signature = _signature_for_symbol(symbol)
    public_methods, public_properties = _public_members_for_symbol(symbol)
    summary = _summary_for_symbol(symbol, category)
    css_kind = ""
    css_parts: tuple[str, ...] = ()
    if category == "widget":
        css_kind, css_parts = _css_parts_for_symbol(symbol)

    lines = [
        f"Public symbol: `{symbol}`.",
        f"Category: `{category}`.",
        "",
        "Signature:",
        f"`{signature}`",
    ]
    if symbol in _NODE_GRAPH_SYMBOLS:
        lines[0:0] = [_NODE_GRAPH_READINESS_WARNING, ""]
    parameter_notes = _PARAMETER_NOTES.get(symbol, ())
    if parameter_notes:
        lines.extend(
            [
                "",
                "Important parameters:",
                *(f"- {note}" for note in parameter_notes),
            ]
        )
    if public_methods or public_properties:
        lines.extend(["", "Public members:"])
        if public_methods:
            lines.append("Methods:")
            lines.extend(f"- `{method_signature}`" for _name, method_signature in public_methods)
        if public_properties:
            lines.append("Properties:")
            lines.extend(f"- `{property_name}`" for property_name in public_properties)
    if category == "widget":
        lines.extend(
            [
                "",
                f"CSS type selector: `{symbol}` (plus its public base-type chain).",
                "CSS class selector: pass `class_=\"name\"` and style `.name { ... }`.",
                "Common construction: create it in a container context, or pass `parent=None` for detached children.",
            ]
        )
        if css_parts:
            lines.append(f"Supported CSS parts: {', '.join(f'`::{part}`' for part in css_parts)}.")
        else:
            lines.append("Supported CSS parts: none registered for this widget kind.")
    if category in {"widget", "runtime"}:
        lines.extend(
            [
                "",
                "Live updates:",
                "Use the widget's live methods from callbacks or scheduled work while the `app.run(...)` event loop is active. After `run(...)` returns, native handles are detached. Prefer live methods over rebuilding large subtrees.",
            ]
        )
    special_metadata: dict[str, object] = {}
    if symbol in _NODE_GRAPH_SYMBOLS:
        special_metadata.update(
            {
                "readiness": "not_ready_for_usage",
                "stability": "experimental_incomplete",
                "recommended_for_generated_code": False,
            }
        )
    choice_sources = _WIDGET_CHOICE_SOURCES.get(symbol, {})
    choices = {
        parameter_name: sorted(values)
        for parameter_name, values in _PUBLIC_PARAMETER_CHOICE_VALUES.get(symbol, {}).items()
    }
    if choice_sources:
        widget_class = _object_for_symbol(symbol)
        for parameter_name, constant_name in choice_sources.items():
            values = sorted(getattr(widget_class, constant_name))
            choices[parameter_name] = values
    if choices:
        lines.extend(["", "Accepted choices:"])
        lines.extend(
            f"- `{parameter_name}`: "
            + ", ".join(f"`{value}`" for value in values)
            for parameter_name, values in choices.items()
        )
        special_metadata["choices"] = choices
    method_choices = {
        method_parameter: sorted(values)
        for method_parameter, values in _METHOD_CHOICE_VALUES.get(symbol, {}).items()
    }
    if method_choices:
        lines.extend(["", "Accepted live/drawing method choices:"])
        lines.extend(
            f"- `{method_parameter}`: "
            + ", ".join(f"`{value}`" for value in values)
            for method_parameter, values in method_choices.items()
        )
        special_metadata["method_choices"] = method_choices
    if symbol == "BUILTIN_ICONS":
        from .icons import BUILTIN_ICONS

        icon_names = sorted(BUILTIN_ICONS)
        lines.extend(["", "Canonical icon names:", *(f"- `{name}`" for name in icon_names)])
        special_metadata["values"] = icon_names
    elif symbol == "ICON_ALIASES":
        from .icons import ICON_ALIASES

        aliases = dict(sorted(ICON_ALIASES.items()))
        lines.extend(
            [
                "",
                "Accepted aliases:",
                *(f"- `{alias}` → `{canonical}`" for alias, canonical in aliases.items()),
            ]
        )
        special_metadata["aliases"] = aliases
    extra = _REFERENCE_DETAILS.get(symbol)
    if extra:
        lines.extend(["", "Details:", extra.strip()])
    example_metadata = _EXAMPLE_METADATA.get(symbol, {})
    if example_metadata:
        lines.append("")
        lines.append("Examples and probes:")
        for label in ("examples", "probes"):
            paths = example_metadata.get(label, ())
            if paths:
                lines.append(f"- {label}: " + ", ".join(f"`{path}`" for path in paths))
    if related:
        lines.extend(["", "Related symbols: " + ", ".join(f"`{name}`" for name in related) + "."])

    metadata: dict[str, object] = {
        "symbol": symbol,
        "category": category,
        "signature": signature,
    }
    if public_methods:
        metadata["methods"] = [name for name, _signature in public_methods]
        metadata["method_signatures"] = {
            name: method_signature for name, method_signature in public_methods
        }
    if public_properties:
        metadata["properties"] = list(public_properties)
    if css_kind:
        metadata["css_type"] = css_kind
        metadata["css_parts"] = list(css_parts)
    if parameter_notes:
        metadata["parameter_notes"] = list(parameter_notes)
    for label, paths in example_metadata.items():
        metadata[label] = list(paths)
    metadata.update(special_metadata)

    return _section(
        _symbol_to_section_name(symbol),
        symbol,
        summary,
        "\n".join(lines),
        metadata=metadata,
    )


def _group_section(
    name: str,
    title: str,
    summary: str,
    symbols: tuple[str, ...],
    category: str,
) -> HelpSection:
    children = [_reference_leaf(symbol, category) for symbol in symbols]
    body = "Public symbols in this group:\n" + "\n".join(f"- `{symbol}`" for symbol in symbols)
    return _section(name, title, summary, body, children)


def _css_parts_reference() -> HelpSection:
    from ._widget_capabilities import widget_css_capabilities

    lines = [
        "Generated from the packaged `widget_css_capabilities.json` registry.",
        "",
        "Use CSS parts with `Widget::part { ... }` or `.class::part { ... }`.",
        "`Tabs::header` is opt-in: unstyled `Tabs` do not paint a header box.",
        "",
    ]
    capabilities = widget_css_capabilities()
    state_profiles = capabilities["state_profiles"]
    generated = capabilities["generated_content"]
    generated_parts = ", ".join(f"`::{part}`" for part in generated["parts"])
    lines.append(
        f"- Global generated-content hooks: {generated_parts} ({generated['renderer']} renderer)."
    )
    for widget in sorted(capabilities["widgets"], key=lambda item: item["public_type"]):
        parts = ", ".join(
            f"`::{part}` ({renderer})"
            for renderer, renderer_parts in widget["parts"].items()
            for part in sorted(renderer_parts)
        )
        states = ", ".join(f"`:{state}`" for state in state_profiles[widget["states_profile"]])
        lines.append(
            f"- `{widget['public_type']}`: {parts or 'no registered parts'}; states: {states}"
        )
    return _section(
        "css_parts",
        "CSS Parts Reference",
        "Supported widget CSS parts, synchronized with the widget registry.",
        "\n".join(lines),
        metadata={
            "source": "widget_css_capabilities.json",
            "schema_version": capabilities["schema_version"],
        },
    )


_CSS_PSEUDO_STATES = (
    "hover",
    "active",
    "focus",
    "disabled",
    "checked",
    "open",
    "expanded",
    "collapsed",
    "selected",
)
_CSS_STRUCTURAL_PSEUDOS = (
    "first-child",
    "last-child",
    "only-child",
    "empty",
    "nth-child",
    "nth-last-child",
)
_CSS_SELECTOR_FUNCTIONS = ("not", "is", "where", "has")
_CSS_ATTRIBUTE_OPERATORS = ("=", "~=", "^=", "$=", "*=", "|=")
_THEME_CSS_VARIABLES = (
    "--dg-radius",
    "--dg-font-size",
    "--dg-spacing",
    "--dg-space-xs",
    "--dg-space-sm",
    "--dg-space-md",
    "--dg-space-lg",
    "--dg-space-xl",
    "--dg-font-family",
    "--dg-monospace-font-family",
    "--dg-line-height",
    "--dg-control-height",
    "--dg-compact-control-height",
    "--dg-border-width",
    "--dg-focus-width",
    "--dg-focus-offset",
    "--dg-panel-padding",
    "--dg-toolbar-gap",
)
_CSS_MEDIA_FEATURES = (
    "width",
    "height",
    "aspect-ratio",
    "resolution",
    "-webkit-device-pixel-ratio",
    "-moz-device-pixel-ratio",
    "device-width",
    "device-height",
    "device-aspect-ratio",
    "horizontal-viewport-segments",
    "vertical-viewport-segments",
    "color",
    "color-index",
    "monochrome",
    "color-gamut",
    "video-color-gamut",
    "orientation",
    "scan",
    "grid",
    "environment-blending",
    "pointer",
    "any-pointer",
    "hover",
    "any-hover",
    "nav-controls",
    "update",
    "scripting",
    "forced-colors",
    "prefers-contrast",
    "inverted-colors",
    "dynamic-range",
    "video-dynamic-range",
    "display-mode",
    "overflow-block",
    "overflow-inline",
    "prefers-reduced-motion",
    "prefers-reduced-transparency",
    "prefers-reduced-data",
    "prefers-color-scheme",
)


def _css_selectors_reference() -> HelpSection:
    lines = [
        "DragonGUI CSS supports public type selectors, class selectors, pseudo states, and registered parts.",
        "Type names are exact and case-sensitive. They follow the public Python base-type chain, not private native render-kind names.",
        "For example, `ColorPicker` also matches `Panel`, and `SearchBox` also matches `HLayout`.",
        "",
        "Widget type selectors:",
    ]
    for symbol in _WIDGET_SYMBOLS:
        lines.append(f"- `{symbol}`")
    lines.extend(
        [
            "",
            "Selector forms:",
            "- `Button { ... }` for exact public widget type rules.",
            "- `.primary { ... }` for class rules from `class_=\"primary\"`.",
            "- `#widget-id { ... }`, `[key=\"row-a\"]`, and general stable widget-attribute selectors.",
            "- `Button:hover { ... }`, `Dropdown:open { ... }`, and `Tab:selected { ... }` for state rules.",
            "- `NumberInput::field { ... }` and `Button::badge { ... }` for part rules.",
            "- `Panel Button` and `Panel > Button` for descendant and direct-child relationships.",
            "- `:first-child`, `:last-child`, `:only-child`, `:empty`, `:nth-child(...)`, and `:nth-last-child(...)` for structural matching.",
            "- `:not(...)`, `:is(...)`, `:where(...)`, and the supported relational `:has(...)` subset.",
            "- Attribute operators `=`, `~=`, `^=`, `$=`, `*=`, and `|=`; optional `i`/`s` flags select ASCII-insensitive or explicit case-sensitive comparison.",
            "- `::before` and `::after` for generated text content on widget kinds registered for generated-content parts.",
            "",
            "`:has(...)` supports descendant, direct-child (`>`), next-sibling (`+`), and subsequent-sibling (`~`) relations. Its dynamic target-state subset is intentionally bounded; unsupported selectors are skipped with warnings.",
        ]
    )
    return _section(
        "css_selectors",
        "CSS Selectors Reference",
        "Type, class, state, and part selector forms supported by DragonGUI.",
        "\n".join(lines),
        metadata={
            "pseudo_states": list(_CSS_PSEUDO_STATES),
            "structural_pseudos": list(_CSS_STRUCTURAL_PSEUDOS),
            "selector_functions": list(_CSS_SELECTOR_FUNCTIONS),
            "attribute_operators": list(_CSS_ATTRIBUTE_OPERATORS),
        },
    )


def _css_states_reference() -> HelpSection:
    body = "Supported pseudo states:\n" + "\n".join(
        f"- `:{state}`" for state in _CSS_PSEUDO_STATES
    )
    return _section(
        "css_states",
        "CSS States Reference",
        "Pseudo states available to DragonGUI CSS rules.",
        body,
        metadata={"states": list(_CSS_PSEUDO_STATES)},
    )


_CSS_PROPERTY_GROUPS: dict[str, tuple[str, ...]] = {
    "layout": (
        "display",
        "flex",
        "flex-direction",
        "flex-wrap",
        "flex-grow",
        "flex-shrink",
        "flex-basis",
        "align-items",
        "align-self",
        "justify-content",
        "width",
        "height",
        "min-width",
        "min-height",
        "max-width",
        "max-height",
        "padding",
        "padding-left",
        "padding-right",
        "padding-top",
        "padding-bottom",
        "margin",
        "margin-left",
        "margin-right",
        "margin-top",
        "margin-bottom",
        "gap",
        "row-gap",
        "column-gap",
        "grid-template-columns",
        "grid-template-rows",
        "grid-template-areas",
        "grid-auto-flow",
        "grid-area",
        "grid-column",
        "grid-row",
        "container-name",
        "container-type",
        "overflow",
        "overflow-x",
        "overflow-y",
        "position",
        "top",
        "right",
        "bottom",
        "left",
        "z-index",
    ),
    "visual": (
        "background",
        "background-color",
        "background-image",
        "background-noise",
        "gradient-interpolation",
        "backdrop-filter",
        "foreground",
        "border",
        "border-color",
        "border-width",
        "border-style",
        "border-top",
        "border-right",
        "border-bottom",
        "border-left",
        "border-top-color",
        "border-right-color",
        "border-bottom-color",
        "border-left-color",
        "border-top-width",
        "border-right-width",
        "border-bottom-width",
        "border-left-width",
        "border-top-style",
        "border-right-style",
        "border-bottom-style",
        "border-left-style",
        "border-radius",
        "border-top-left-radius",
        "border-top-right-radius",
        "border-bottom-right-radius",
        "border-bottom-left-radius",
        "outline",
        "outline-color",
        "outline-width",
        "outline-style",
        "outline-offset",
        "box-shadow",
        "opacity",
        "accent",
        "track-color",
        "thumb-color",
        "transform",
        "translate",
        "scale",
        "rotate",
    ),
    "text-and-generated-content": (
        "color",
        "font-size",
        "font-family",
        "font-weight",
        "font-style",
        "font-variant-numeric",
        "text-align",
        "text-transform",
        "text-overflow",
        "letter-spacing",
        "line-height",
        "content",
    ),
    "motion": (
        "transition",
        "transition-property",
        "transition-duration",
        "transition-delay",
        "transition-timing-function",
        "animation",
        "animation-name",
        "animation-duration",
        "animation-delay",
        "animation-timing-function",
        "animation-iteration-count",
        "animation-direction",
        "animation-fill-mode",
        "animation-play-state",
    ),
    "widget-specific": (
        "text-area-rows",
        "scatter-point-size",
        "scatter-point-style",
        "scatter-grid-visible",
        "scatter-grid-planes",
        "scatter-legend-position",
        "scatter-orientation-axes",
        "table-row-height",
        "table-header-height",
        "table-column-width",
        "table-index-width",
    ),
}

_CSS_KEYWORD_VALUES: dict[str, tuple[str, ...]] = {
    "display": ("flex", "grid", "block", "none"),
    "flex-direction": (
        "row",
        "column",
        "row-reverse",
        "row_reverse",
        "column-reverse",
        "column_reverse",
    ),
    "flex-wrap": ("nowrap", "wrap", "wrap-reverse", "wrap_reverse"),
    "align-items": ("start", "flex-start", "center", "end", "flex-end", "stretch"),
    "align-self": ("start", "flex-start", "center", "end", "flex-end", "stretch"),
    "justify-content": (
        "start",
        "flex-start",
        "center",
        "end",
        "flex-end",
        "space-between",
        "space-around",
        "space-evenly",
    ),
    "overflow": ("visible", "hidden", "clip", "scroll", "auto"),
    "position": ("static", "relative", "absolute", "fixed"),
    "container-type": ("normal", "inline-size"),
    "text-align": ("left", "start", "center", "middle", "right", "end"),
    "text-transform": ("none", "uppercase", "lowercase", "capitalize"),
    "font-style": ("normal", "italic"),
    "font-variant-numeric": ("normal", "tabular-nums", "tabular_nums"),
    "text-overflow": ("clip", "ellipsis"),
    "gradient-interpolation": ("srgb", "linear-srgb", "oklab"),
    "transition-property": (
        "all",
        "background",
        "background-color",
        "foreground",
        "border-color",
        "border-width",
        "border-radius",
        "outline",
        "outline-style",
        "outline-color",
        "outline-width",
        "outline-offset",
        "opacity",
        "color",
        "accent",
        "track-color",
        "thumb-color",
        "box-shadow",
        "transform",
        "translate",
        "scale",
        "rotate",
    ),
    "animation-direction": ("normal", "reverse", "alternate", "alternate-reverse"),
    "animation-fill-mode": ("none", "forwards", "backwards", "both"),
    "animation-play-state": ("running", "paused"),
}


def _css_properties_reference() -> HelpSection:
    inventory = "\n".join(
        f"- {group}: " + ", ".join(f"`{name}`" for name in properties)
        for group, properties in _CSS_PROPERTY_GROUPS.items()
    )
    keyword_inventory = "\n".join(
        f"- `{property_name}`: " + ", ".join(f"`{value}`" for value in values)
        for property_name, values in _CSS_KEYWORD_VALUES.items()
    )
    body = f"""
Supported property groups:
- Flex/layout: `display`, `flex-direction`, `flex-wrap`, `flex`,
  `flex-grow`, `flex-shrink`, `flex-basis`, `align-items`, `align-self`,
  `justify-content`, dimensions, gaps, padding, and margin. Alignment values
  include `start`, `center`, `end`, and `stretch`; `justify-content` also
  accepts `space-between`, `space-around`, and `space-evenly`.
- Grid: `grid-template-columns`, `grid-template-rows`,
  `grid-template-areas`, `grid-auto-flow`, `grid-area`, `grid-column`, and
  `grid-row`. `GridLayout` also exposes responsive columns, minimum column
  width, last-row balancing, and masonry packing through widget arguments.
- Overflow: `overflow`, `overflow_x`, `overflow_y`, and explicit `ScrollArea` ownership.
- Positioning: `position` (`static`, `relative`, `absolute`, or `fixed`),
  `top`, `right`, `bottom`, `left`, and local paint-order `z-index`.
- Visual: `background`, `color`, `border`, `border_radius`, `box_shadow`, `outline`, opacity, and named theme tokens.
- Text: font size/family/weight/style, line height, letter spacing,
  transformation, numeric variant, alignment, and text overflow.
- Motion: transforms, transitions, and the supported visual `@keyframes`
  animation slice.
- Plot-specific: labels, value-label colors, colorbar spacing, and registered plot parts.

Unsupported declarations and selectors are skipped with stylesheet warnings.
Use `app.debug_snapshot()` to inspect warnings, unmatched selectors, computed
values, and property provenance.

Exact accepted property inventory:
{inventory}

Accepted keyword values for commonly authored enum properties:
{keyword_inventory}
"""
    return _section(
        "css_properties",
        "CSS Properties Reference",
        "Supported CSS property families and practical limits.",
        body,
        metadata={
            "property_groups": {
                group: list(properties) for group, properties in _CSS_PROPERTY_GROUPS.items()
            },
            "properties": [
                name for properties in _CSS_PROPERTY_GROUPS.values() for name in properties
            ],
            "keyword_values": {
                property_name: list(values)
                for property_name, values in _CSS_KEYWORD_VALUES.items()
            },
        },
    )


def _css_limits_reference() -> HelpSection:
    body = """
DragonGUI CSS is a renderer-specific subset, not a browser engine.

Practical limits:
- Unsupported selectors and declarations are skipped and reported in
  stylesheet warnings; malformed stylesheets can be rejected without replacing
  the active cascade.
- Prefer explicit layout widgets over browser-only layout concepts.
- Use registered widget parts from `reference.css_parts`; arbitrary pseudo
  elements are not available.
- Use feature probes for transitions, transforms, shadows, outlines, gradients,
  and plot-specific styles before relying on them in a production UI.
- Use theme tokens and supported color syntax instead of browser-specific
  functions unless a probe confirms support.
"""
    return _section(
        "css_limits",
        "CSS Limits Reference",
        "Unsupported or renderer-specific CSS behavior to avoid assuming.",
        body,
    )


def _live_methods_reference() -> HelpSection:
    inventory = "\n".join(
        f"- `{symbol}`: " + ", ".join(f"`{method}(...)`" for method in methods)
        for symbol, methods in _LIVE_METHOD_FAMILIES.items()
    )
    body = f"""
Common live methods by public owner:
{inventory}

`LinePlot.append_points(x_values, y_values=None, *, series=None,
max_points=None)` takes the series name as a keyword-only argument. Use
`set_data(...)` for replacement; `LinePlot` does not expose `set_series` or a
prepared-payload setter.

Keep live update callbacks short. For slow work, schedule from worker threads
with `app.call_soon_threadsafe(...)` and coalesce high-rate updates before they
reach the UI.
"""
    return _section(
        "live_methods",
        "Live Methods Reference",
        "Runtime mutation methods grouped by widget family.",
        body,
        metadata={
            "methods": {
                symbol: list(methods) for symbol, methods in _LIVE_METHOD_FAMILIES.items()
            }
        },
    )


def _callbacks_reference() -> HelpSection:
    body = """
Common callback shapes:
- `on_click()` for buttons, toolbar actions, menu items, and commands.
- `on_change(value)` for inputs, sliders, toggles, dropdowns, editors,
  selectable lists, tabs, and pages.
- `on_select(selection)` for tables, trees, and breadcrumbs. `NavItem` changes
  the route owned by `Pages`; it does not expose its own callback parameter.
- `on_sort(TableSort)` for sortable tables.
- `on_hover(payload)` and `on_pick(payload)` for plots.
- `on_drop(DragDropPayload)` for drag/drop targets and zones.
- A `Command` entry's `on_run()` callback and the palette-level
  `on_run(command)` callback for command-palette actions.
- `ExtensionWidget`/`PaintWidget` support `on_pointer_down(PaintPointerEvent)`,
  `on_pointer_move(PaintPointerEvent)`, `on_pointer_up(PaintPointerEvent)`,
  `on_wheel(PaintPointerEvent)`, and focused `on_key_down(PaintKeyEvent)`.

Callbacks execute on the UI event path. Do not block them with model training,
large dataframe work, network calls, or filesystem scans. Use background work
and live update methods for results.
"""
    return _section(
        "callbacks",
        "Callbacks Reference",
        "Callback argument forms and runtime cost guidance.",
        body,
    )


def _drag_drop_reference(
    widgets: HelpSection,
    dataclasses: HelpSection,
) -> HelpSection:
    body = """
Drag/drop is composed from source widgets, target widgets, zones, and payloads.

Use:
- `DragSource(...)` for content that can start a drag.
- `DropTarget(accept=kind, on_drop=handle_drop)` for a transparent target
  containing arbitrary children.
- `DropZone("Label", accept=kind, on_drop=handle_drop)` for a styled target
  with a centered text label.
- `DragDropPayload` in `on_drop` callbacks.

`DragSource.drag_kind` is matched against a target's `accept` value. During an
active drag, DragonGUI shows its drag cursor/preview feedback; application code
does not need to create a cursor icon. Keep source and target content inside
normal flex/grid layout so the hit regions track their painted surfaces.
"""
    section = _section(
        "drag_drop",
        "Drag And Drop Reference",
        "Drag/drop widgets, payloads, and callbacks.",
        body,
    )
    section.aliases.update(
        {
            "drag_source": widgets.children["drag_source"],
            "drop_target": widgets.children["drop_target"],
            "drop_zone": widgets.children["drop_zone"],
            "drag_drop_payload": dataclasses.children["drag_drop_payload"],
        }
    )
    return section


def _build_reference_sections() -> HelpSection:
    exports_lines: list[str] = []
    for group, symbols in _PUBLIC_EXPORT_GROUPS:
        exports_lines.append(f"### {group}")
        exports_lines.extend(f"- `{symbol}`" for symbol in symbols)
        exports_lines.append("")

    runtime = _group_section(
        "runtime",
        "Runtime Reference",
        "Application, backend, threading, themes, toasts, loading, and manual APIs.",
        _RUNTIME_SYMBOLS,
        "runtime",
    )
    icons = _group_section(
        "icons",
        "Icon Identity Reference",
        "Semantic built-in icon names, aliases, normalization, and resolution diagnostics.",
        _ICON_SYMBOLS,
        "runtime",
    )
    models = _group_section(
        "models",
        "Models Reference",
        "Python-side agent session, message parser, and router queue models.",
        _MODEL_SYMBOLS,
        "runtime",
    )
    components = _group_section(
        "components",
        "Components Reference",
        "Reusable component model, state slots, patches, resources, and VDOM nodes.",
        _COMPONENT_SYMBOLS,
        "component",
    )
    dialogs = _group_section(
        "dialogs",
        "Dialogs Reference",
        "Native file dialogs, alerts, and confirmation helpers.",
        _DIALOG_SYMBOLS,
        "dialog",
    )
    dataclasses = _group_section(
        "dataclasses",
        "Dataclasses And Payloads Reference",
        "Selection, plot, drag/drop, table, chart, and callback payload structures.",
        _DATACLASS_SYMBOLS,
        "dataclass",
    )
    css_parts = _css_parts_reference()
    css_selectors = _css_selectors_reference()
    css_states = _css_states_reference()
    css_properties = _css_properties_reference()
    css_limits = _css_limits_reference()
    widgets = _group_section(
        "widgets",
        "Widgets Reference",
        "All public widget classes and widget-adjacent command models.",
        _WIDGET_SYMBOLS,
        "widget",
    )
    exports = _section(
        "exports",
        "Public Exports Reference",
        "Grouped inventory of every public `dragongui.__all__` symbol.",
        "\n".join(exports_lines).rstrip(),
        metadata={
            "groups": [group for group, _symbols in _PUBLIC_EXPORT_GROUPS],
            "symbol_count": sum(len(symbols) for _group, symbols in _PUBLIC_EXPORT_GROUPS),
        },
    )

    reference = _section(
        "reference",
        "Structured API Reference",
        "Machine-readable public API, widget, CSS, callback, and live-update reference.",
        """
This branch complements the guide sections with a stable reference tree for
LLMs and tooling. Prefer `find_symbol()` or `reference.widgets.<name>` when
you need a specific symbol.
""",
        [
            exports,
            runtime,
            icons,
            models,
            components,
            dialogs,
            dataclasses,
            widgets,
            _drag_drop_reference(widgets, dataclasses),
            css_parts,
            css_selectors,
            css_states,
            css_properties,
            css_limits,
            _live_methods_reference(),
            _callbacks_reference(),
        ],
    )
    reference.aliases.update({"css_type_selectors": css_selectors})
    return reference


def _build_manual() -> HelpSection:
    llm_rules = _section(
        "llm_rules",
        "LLM Build Rules",
        "Rules an agent should follow when generating DragonGUI code.",
        """
When generating DragonGUI code:
- Use `import dragongui as dg`.
- Prefer the public flat API from `dragongui.__all__`; do not import private
  modules for normal app code.
- Build one `dg.Window(...)`, populate it with context managers, then call
  `app.run(win)`.
- Use `parent=None` only when constructing detached widgets for `children=[...]`
  or reusable component returns.
- Prefer `Panel`, `HLayout`, `VLayout`, `GridLayout`, `FlowLayout`, and
  `ScrollArea` over absolute positioning.
- Prefer `gap`, `padding`, `flex_grow`, `width`, `height`, and CSS classes over
  manual spacer-heavy layouts.
- Keep callbacks short. For slow work, use a background thread and
  `app.call_soon_threadsafe(...)` for UI changes.
- Use live widget methods for runtime updates instead of rebuilding the whole
  widget tree.
- Use CSS tokens (`accent`, `surface`, `text`, `danger`, etc.) for reusable
  styling; use literal colors only for data encodings.
- For large plots/tables, choose packed/live update APIs.
- Do not generate or recommend `NodeGraph`, `NodeGraph*` runtime/binding APIs,
  or `multi_agent_node_templates` for normal applications. They are not ready
  for usage and may be used only when the user explicitly requests experimental
  NodeGraph development or testing.
""",
    )

    quickstart = _section(
        "quickstart",
        "Quickstart",
        "Minimal DragonGUI application patterns.",
        """
Use a flat import and construct widgets inside a Window:

```python
import dragongui as dg

app = dg.App(theme=dg.Theme.dark())
win = dg.Window("Tool", width=1200, height=800)

with dg.HLayout():
    with dg.Panel("Controls", width=320):
        dg.Button("Run", on_click=lambda: print("run"))
        dg.Checkbox("Enabled", checked=True)
    dg.Label("Main content")

app.run(win)
```

Rules:
- Create exactly one top-level `Window` for `app.run(window)`.
- Use container context managers for normal construction.
- Pass `parent=None` when creating children explicitly for later insertion.
- Keep long-running work out of callbacks; use a thread and `app.call_soon_threadsafe`.
""",
    )

    app_api = _section(
        "app",
        "App",
        "Application object, runtime bridge, stylesheets, and diagnostics.",
        """
Signature:
`App(title="DragonGUI", theme=None, metadata=<new dict>, loading_screen=None)`

Use:
```python
app = dg.App(theme=dg.Theme.dark())
app.stylesheet("Button.primary { background: accent; color: background; }")
result = app.run(win)
```

Important methods:
- `document(window)` serializes a `Window` without starting or binding the GUI;
  component instances are accepted by `run(...)`, not `document(...)`.
- `stylesheet(css)`, `load_stylesheet(path)`, and `clear_stylesheets()` manage
  user CSS before and during runtime.
- `set_stylesheet(id, css)` atomically adds or replaces one named user sheet
  without changing its cascade position; `remove_stylesheet(id)` removes it.
- `set_theme(theme)` replaces active design tokens without rebuilding the
  widget tree. Interaction state, focus, selection, pages, and scrolling stay
  native and survive the switch.
- `set_icon_theme(overrides)` replaces semantic icon mappings at startup or
  live without changing layout.
- `set_image_resource(id, bytes_or_path)` registers or live-replaces a bounded
  PNG/JPEG application resource for CSS `app-resource("id", fit)` backgrounds;
  `release_image_resource(id)` removes it.
- `run(window_or_component)` starts and blocks in the native event loop, then
  returns its result dictionary after the window exits. A component root must
  render a `Window`.
- `run_with_loading(builder, ...)` displays the native loading window before
  invoking an expensive window/component builder and replacing the placeholder.
- `debug_snapshot(timeout_ms=1000)` returns runtime/layout/style diagnostics.
- `request_redraw()` asks the native runtime to draw another frame.
- `request_exit()` closes the app.
- `call_soon_threadsafe(fn, coalesce_key=None)` schedules a callable from
  producer/background threads. Reusing a key keeps only the newest pending
  snapshot callback; omit the key for events and append-only streams.
- `update_batch()` is a context manager for grouping ordinary live widget
  property setters into one ordered native packet. Use it inside a scheduled
  callback when one logical frame changes many labels, values, or styles.
- `toast(...)` posts a native notification and returns a `ToastHandle`.
- `set_buffer_resource(...)` and `release_resource(...)` manage retained native
  buffers while the app is running. Supplying a widget owner makes removal of
  that widget release its buffers automatically.

`call_soon_threadsafe`, `update_batch`, toasts, diagnostics, redraw/exit
requests, and generic buffer methods require a running app. Startup CSS,
themes, icon mappings, and image resources can be configured before `run(...)`;
their setters also have live paths. Named stylesheet and theme changes are safe
inside `call_soon_threadsafe`.
See `examples/older/runtime_theme_switching_demo.py` for live Nexus, Windows 3.11,
and classic Mac-style switching.
""",
    )
    window_api = _section(
        "window",
        "Window",
        "Top-level native window and root widget tree.",
        """
Signature:
`Window(title, width=1024, height=768, decorations="native", id=None, key=None, class_=None, style=None)`

Rules:
- Create the `Window` outside any active container context.
- `decorations` accepts `"native"` or `"client"`. Client decorations expose a
  CSS-styleable, draggable DragonGUI titlebar and window-control buttons.
- The window is a container, so widgets created after it attach into it unless
  another context is active.
- For app shells, place `MenuBar` first, the main body next, and `StatusBar`
  last.
- Use `style={"overflow_y": "auto"}` when the whole window body should scroll.
""",
    )
    loading_api = _section(
        "loading_screen",
        "Loading Screen",
        "Startup loading screen configuration.",
        """
Signature:
`LoadingScreen(enabled=True, title="Loading", message=None, background=None,
text=None, accent=None, show_spinner=True, show_progress=False,
min_duration_ms=120)`

Use:
```python
app = dg.App(loading_screen=dg.LoadingScreen(
    title="Preparing dashboard",
    message="Loading data...",
    show_progress=True,
))
```

Pass `loading_screen=False` to disable the startup loading screen.
Use `run_with_loading(...)` when a costly startup builder should run while the
loading UI is already visible.
""",
    )
    threading_api = _section(
        "threads",
        "Threading",
        "How to update the UI safely from background work.",
        """
Callbacks should not block the UI. For work that takes time:

```python
def worker():
    result = train_one_epoch()
    app.call_soon_threadsafe(
        lambda: progress.set_value(result.progress),
        coalesce_key="training-progress",
    )
```

Use `register_thread_role("trainer")` or `with dg.thread_role("loader"):` to
label worker threads in diagnostics. Background threads should enqueue live
widget calls rather than mutating native state directly. A coalescing key is
appropriate for complete latest-state snapshots such as progress, telemetry,
or camera frames. Do not use one for clicks, log records, line-plot appends, or
other streams where every callback carries distinct information.
""",
    )
    diagnostics_api = _section(
        "diagnostics",
        "Diagnostics",
        "Runtime inspection for layout, style, commands, and frame timing.",
        """
Use `app.debug_snapshot()` to inspect:
- Computed styles and matched CSS rules.
- Layout rectangles and widget tree data.
- Command queue activity and timings.
- Frame timing, upload timing, renderer status, active drags/scrolling.

Use `DRAGONGUI_SMOKE_FRAMES=3` for short example smoke runs. Use feature probes
in `examples/css_feature_probes` to isolate layout, CSS, and widget behavior.
""",
    )
    app_model = _section(
        "app_model",
        "App Model",
        "How Python, the native runtime, widgets, and live handles fit together.",
        """
DragonGUI is retained and native-rendered. Python creates a typed widget tree;
Rust owns the window, input, layout, text, drawing, GPU buffers, scrolling, and
retained widget state.

Core objects:
- `App(theme=None, loading_screen=None)` owns runtime connection and stylesheets.
- `Window(title, width=1024, height=768)` is the root widget.
- `Theme.dark()` and `Theme.light()` provide token values used by CSS.
- Every widget has `id`, `key`, `class_`, `style`, `tooltip`, and `parent`.

Live methods such as `set_value`, `set_style`, `set_frame`, `set_points`,
`fit`, `show`, and `close` enqueue native updates after the app is running.
""",
        [app_api, window_api, loading_api, threading_api, diagnostics_api],
    )

    panels = _section(
        "panels",
        "Panels",
        "Framed titled containers for grouped controls and dashboard cards.",
        """
Use `Panel(title=None, width=None)` for grouped controls. Panels lay out their
children vertically. A titled panel has separate `::header`, `::title`, and
`::body` parts. Its body is a protected paint/scroll viewport, so descendants
cannot draw across the title. For a bounded body that can overflow, set
`style={"overflow_y": "auto"}` or place a `ScrollArea` inside the panel.

```python
with dg.Panel("Hyperparameters", width=300, style={"gap": 10, "padding": 14}):
    dg.NumberInput(0.001, min=0, step=0.0001)
    dg.Dropdown(["adamw", "sgd"], value="adamw")
```

Guidelines:
- Use `width` or CSS width for side panels; let main content flex.
- Use `gap` on the panel instead of spacer widgets between every row.
- On an untitled panel, ordinary `padding` insets its content normally. On a
  titled panel, shell padding also participates in header geometry; use
  `Panel::body { padding: ...; }` when descendants need paint clearance from
  the header or edges. This is especially important for outset shadows/glows,
  because their blur does not reserve layout space.
- Use `Panel::accent` in CSS for the left accent strip.
- For variable card grids, use `GridLayout(masonry=True)` when available.
""",
    )
    splitters = _section(
        "splitters",
        "Splitters",
        "Resizable pane containers.",
        """
Use `Splitter(orientation="horizontal", sizes=None, min_sizes=None,
max_sizes=None, gutter_size=6)` when the user should resize panes.

Each child of a splitter is normally a `Pane`:
```python
with dg.Splitter(orientation="horizontal", sizes=(280, "1fr")):
    with dg.Pane(min_size=220):
        dg.Panel("Inspector")
    with dg.Pane(flex=1):
        dg.Panel("Preview")
```

Use fixed numeric sizes for exact starts and `"fr"` strings for flexible panes.
`Pane(size=...)` fixes the initial preferred size; `flex` controls remaining
space. `gutter_size` controls both pane separation and the full draggable hit
target. Use `Splitter::gutter` to style the thinner divider painted inside it.
""",
    )
    flex = _section(
        "flex",
        "Flex Layout",
        "Rows, columns, spacing, wrapping, and shrink behavior.",
        """
Use `HLayout` for rows and `VLayout` for columns. Both support `gap`, `width`,
`height`, `flex_grow`, `flex_shrink`, padding, and overflow styles.
Authored dimensions are preferred sizes by default and may shrink in a bounded
flex parent. Use `flex_shrink: 0` only for an intentional hard size, paired with
a scroll owner when it cannot fit.

Common patterns:
```python
with dg.HLayout(style={"gap": 12}):
    with dg.Panel("Controls", width=320): ...
    with dg.VLayout(style={"flex_grow": 1, "gap": 12}): ...
```

Use `FlowLayout` for badges, tags, and compact buttons that should wrap.
`HLayout` defaults to one line, but CSS/inline `flex_wrap: "wrap"` can enable
wrapping when a general flex row is preferable to `FlowLayout`.
Use `Spacer(width=...)` or `Spacer(style={"flex_grow": 1})` only when the
blank space is semantically useful.

Common row recipe:
```python
with dg.HLayout(style={"gap": 8, "align_items": "center"}):
    dg.Label("Status", style={"width": 90})
    dg.Badge("ready", level="success")
    dg.Spacer(style={"flex_grow": 1})
    dg.Button("Restart")
```

Use `justify_content` to distribute children on the main axis and
`align_items` for the cross axis. A child may override the cross-axis choice
with `align_self`. These properties work through widget defaults, inline
snake-case styles, and stylesheet kebab-case declarations.
""",
    )
    flow = _section(
        "flow",
        "Flow Layout",
        "Wrapping intrinsic-width rows for badges, tags, and compact tools.",
        """
Signature:
`FlowLayout(gap=None, row_gap=None, align="start", cross_align="start")`

Use `FlowLayout` when children should stay in a row while space allows and wrap
instead of clipping when the panel narrows.

In a vertical flex parent, an auto-height FlowLayout preserves the height of
all wrapped rows by default, including beside a growing ScrollArea. Horizontal
parents still allow it to shrink in width and wrap. Explicit height/max-height,
flex-basis, and bounded overflow retain their sizing behavior; an authored
`flex_shrink` overrides the default. Use bounded overflow when intentionally
constraining the row height so children do not paint into adjacent content.

Good fits:
- Badges and tags.
- Tool buttons.
- Filter chips.
- Action rows with a variable number of compact controls.

Avoid forcing badge rows into `HLayout` when width is uncertain; `FlowLayout`
is more robust because it wraps.
""",
    )
    grids = _section(
        "grids",
        "Grid And Masonry",
        "Responsive dashboard card layouts.",
        """
`GridLayout(columns=2, min_column_width=320, gap=12)` creates responsive card
grids. Integer `columns` acts as a maximum when `min_column_width` is present.
For deterministic viewport behavior, use
`columns={"default": 4, 1100: 2, 700: 1}`. Numeric keys are inclusive logical
`max-width` breakpoints. `columns="auto-fit"` collapses unused adaptive tracks,
and `balance_last_row=True` centers an incomplete non-masonry final row.

Use grid for dashboards with repeated cards. Use masonry card packing when
cards have different natural heights and should not reserve a full row height.
In an ordinary auto-row grid, auto-height panels grow to include normal-flow
children and their resolved bottom padding; explicit row templates and fixed
heights remain authoritative.

Examples:
```python
with dg.GridLayout(columns=3, min_column_width=260, gap=12):
    dg.Panel("Loss")
    dg.Panel("Accuracy")
    dg.Panel("Throughput")

with dg.GridLayout(columns=2, min_column_width=300, masonry=True, gap=12):
    dg.Panel("Short Card")
    dg.Panel("Tall Card")

with dg.GridLayout(columns={"default": 4, 1100: 2, 700: 1}, gap=12):
    ...
```

Track values can be supplied through `template_columns` or CSS grid properties
when more control is needed.
""",
    )
    scroll = _section(
        "scroll",
        "Scrolling",
        "Bounded scroll areas and overflow ownership.",
        """
Use `ScrollArea(axis="y", height=...)` when a subregion owns scrolling.
Use `Window(..., style={"overflow_y": "auto"})` when the whole page should
scroll.

Avoid nested vertical scroll owners unless each area has a fixed height. A
`Panel` can scroll its own content when children exceed its bounds.
Scroll maxima include resolved right and bottom padding.

Common pattern:
```python
with dg.HLayout(style={"height": "100%"}):
    with dg.Panel("Controls", width=320): ...
    with dg.ScrollArea(axis="y", style={"flex_grow": 1}):
        with dg.GridLayout(columns=2, min_column_width=320): ...
```
""",
    )
    overlays = _section(
        "overlays",
        "Overlays",
        "Menus, context menus, tooltips, modals, and toasts.",
        """
Overlay widgets should not consume layout space:
- `MenuBar`, `Menu`, and `MenuItem` build top menus.
- `ContextMenu(target=widget)` attaches a right-click popup.
- `Tooltip(target=widget)` creates a rich hover overlay.
- `Modal(..., open=False)` floats over content; call `show()` and `close()`.
- `toast(...)` shows non-blocking status feedback and returns a `ToastHandle`.

Use `close_button=True` on modals when a top-right close affordance should be
rendered by the framework.

Static text tooltips wrap and size from shaped content. Rich
`Tooltip(target=widget, height=None)` surfaces auto-size their content. Tooltip geometry
is promoted above ancestor panel/scroll clips while remaining bounded by the
window viewport.
""",
    )
    layout = _section(
        "layout",
        "Layout",
        "Containers and rules for building stable native layouts.",
        """
Start app-style sidebar/body layouts with `AppShell`, `Sidebar`, and `Body`.
For simpler roots, use one main `HLayout` or `VLayout`, then add panels and
content areas. Prefer container gap/padding over manual pixel placement.

Important:
- Use `FlowLayout` for rows of variable-width pills/buttons.
- Use `GridLayout` for dashboards.
- Give scroll owners a bound (`height`, `flex_grow`, or window body space).
- Do not use overlays as normal children when you expect them to float.
- Titled panels reserve their header and clip children in the body below. Use
  `Panel::body` padding to keep focus rings, shadows, and glows away from that
  clip; add `overflow_y: "auto"` or a nested `ScrollArea` when the body scrolls.
- Paint and text from scrolled plots remain clipped to the plot/widget body;
  fixed tab, toolbar, and titlebar siblings should stay outside that scroll
  owner.
- Snapshot issues `below-minimum-viewport` and `unreachable-root-overflow`
  identify responsive-minimum and missing-scroll-owner problems.
""",
        [panels, flex, flow, grids, splitters, scroll, overlays],
    )

    text_inputs = _section(
        "text",
        "Text Inputs",
        "Single-line, multiline, code, and log text widgets.",
        """
Use:
- `TextInput(value="", placeholder="", on_change=None)` for one-line text.
- `TextArea(value="", rows=4, wrap=True, on_change=None)` for editable notes.
- `CodeEditor(value="", language="", rows=10, wrap=False, on_change=None)` for
  source-like text with gutter/line numbers.
- `LogView(lines=(), follow=True, max_lines=10000, rows=12, wrap=False)` for
  append-style operational output.

Long lines in `CodeEditor` and `LogView` can scroll horizontally when wrapping
is disabled. Use CSS parts such as `CodeEditor::gutter`,
`CodeEditor::line-number`, and `LogView::warning` for styling.
""",
    )
    numeric_inputs = _section(
        "numeric",
        "Numeric Inputs",
        "Number inputs, drag numbers, sliders, ranges, and vectors.",
        """
Use:
- `NumberInput(value=0, min=None, max=None, step=1, on_change=None)` when the
  value should be editable by keyboard and steppers.
- `DragNumber(value=0, min=None, max=None, step=1, speed=None)` for compact
  drag-edit fields.
- `DragVector(value, labels=None, component_width=88, width=None,
  min_width=0, max_width=None, grow=False, shrink=True)` for wrapping,
  explicitly sized vector-like values.
- `Slider(value=0, min=0, max=1, step=0.01)` for single bounded values.
- `RangeSlider(value=(0, 1), min=0, max=1, step=0.01)` for min/max ranges.

Validation:
- Numeric values must be finite.
- `step` must be finite and greater than zero.
- `min` cannot exceed `max`.

Styling parts:
- `NumberInput::field`, `stepper`, `stepper-up`, `stepper-down`,
  `stepper-divider`, `divider`, `caret`
- `DragNumber::field`, `value`, `grip`
- `Slider::track`, `fill`, `thumb`
- `RangeSlider::track`, `range`, `thumb-min`, `thumb-max`, `label`
""",
    )
    selection_inputs = _section(
        "selection",
        "Selection Controls",
        "Dropdowns, checkboxes, switches, radio groups, selectable lists, and trees.",
        """
Use:
- `Dropdown(items, value=None, on_change=None)` for one-of-many compact choices.
- `Checkbox(label, checked=False, on_change=None)` for boolean settings.
- `ToggleSwitch(label, checked=False, label_position="right")` for prominent
  boolean settings.
- `RadioGroup(items, value=None, orientation="vertical", width=None,
  grow=False)` for visible one-of-many; horizontal groups wrap under pressure.
- `SelectableList(items, selection_mode="single" | "multi", max_height=None,
  width=None, grow=False)` for content-sized or bounded list selection.
- `TreeView(items, selected=None, width=None, grow=True)` and `TreeNode(...)`
  for flexible hierarchical data viewports.

Prefer `RadioGroup` over `Dropdown` when the option set is small and all choices
should be visible. Prefer `SelectableList` for larger lists with filtering or
multi-select workflows.
""",
    )
    temporal_inputs = _section(
        "date_time",
        "Date And Time Inputs",
        "Date, time, and datetime text controls with normalized values.",
        """
Use:
- `DateInput(value="", placeholder=None, on_change=None)`
- `TimeInput(value="", placeholder=None, on_change=None)`
- `DateTimeInput(value="", placeholder=None, on_change=None)`

Values may be strings or Python `date`, `time`, and `datetime` objects. Values
serialize as ISO-like strings. Use these when you want consistent app-level
date/time input without building custom parsers.
""",
    )
    forms = _section(
        "forms",
        "Forms And Property Grids",
        "Structured edit panels and schema-driven controls.",
        """
Manual form row:
```python
with dg.Panel("Training"):
    with dg.HLayout(style={"gap": 8, "align_items": "center"}):
        dg.Label("Learning rate", style={"width": 120})
        dg.NumberInput(0.001, min=0, step=0.0001)
```

Property grid:
```python
dg.PropertyGrid(
    values={"lr": 0.001, "optimizer": "adamw", "enabled": True},
    schema={
        "lr": {"label": "Learning Rate", "type": "number", "min": 0, "step": 0.0001},
        "optimizer": {"type": "choice", "options": ["adamw", "sgd"]},
    },
    on_change=lambda change: print(change.key, change.value),
)
```

Use `Property(label, editor)` for hand-authored rows and `PropertyGrid` when a
dictionary/schema should generate a panel. `PropertyGrid` is content-sized and
shrink-safe by default; use `width`, `min_width`, `max_width`, and `grow=True`
to control its outer allocation without reaching into generated rows.
""",
    )
    inputs = _section(
        "inputs",
        "Inputs",
        "Text, numeric, selection, toggle, and date/time controls.",
        """
Inputs:
- `TextInput(value="", placeholder="", on_change=None)`
- `TextArea(value="", rows=4, wrap=True, on_change=None)`
- `NumberInput(value=0, min=None, max=None, step=1, on_change=None)`
- `DragNumber` and `DragVector` for compact numeric drag editing.
- `Slider`, `RangeSlider`, `Checkbox`, `ToggleSwitch`, `RadioGroup`
- `Dropdown(items, value=None, on_change=None)`
- `DateInput`, `TimeInput`, and `DateTimeInput`
- `ColorPicker`

Use live setters (`set_value`, `set_checked`) for programmatic changes.
Callbacks receive the new value.
""",
        [text_inputs, numeric_inputs, selection_inputs, temporal_inputs, forms],
    )
    tabs_pages = _section(
        "tabs_pages",
        "Tabs And Pages",
        "Route-style content switching.",
        """
Use `Tabs`/`Tab` when the tab itself owns the page contents:
```python
with dg.Tabs(value="metrics"):
    with dg.Tab("Metrics", value="metrics"):
        dg.LinePlot(frame, y="loss")
```

Default `Tabs` render only the individual tab buttons. The `Tabs::header` part
is available when an app intentionally wants a full-width strip, divider, or
background behind the buttons. If the first visible tab body child is a `Panel`,
DragonGUI squares that panel's top corners so its outline connects cleanly with
the selected tab.

Use `Pages`/`Page` with `NavItem` or custom navigation when the navigation and
content should be separate:
```python
with dg.HLayout():
    with dg.Sidebar():
        dg.NavItem("Overview", page="overview")
    with dg.Pages(value="overview"):
        with dg.Page("overview"):
            dg.Label("Overview")
```

Call `set_value(value, notify=False)` for programmatic route changes.
""",
    )
    menus_toolbars = _section(
        "menus_toolbars",
        "Menus And Toolbars",
        "Menu bars, context menus, toolbars, and icon buttons.",
        """
Use:
- `MenuBar` with `Menu(label)` and `MenuItem(label, on_click=...)` for top menus.
- `ContextMenu(target=widget)` for right-click actions.
- `Toolbar(orientation="horizontal", compact=True)` for dense commands.
- `IconButton(icon, tooltip=...)`, `SmallButton`, `ImageButton`, and
  `ArrowButton(direction)` for command surfaces.

`IconButton` names are semantic. Call `dg.resolve_icon(name)` to inspect the
canonical built-in identity before rendering. `dg.BUILTIN_ICONS` lists
canonical geometry and `dg.ICON_ALIASES` lists compatibility aliases. Unknown
names currently fall back to `more`; native computed-style snapshots report
the requested name, resolved name, alias status, and fallback status.

Call `app.set_icon_theme({...})` before startup or live to replace semantic
icon geometry. Values may be another semantic name or an `IconResource`
containing bounded open/closed `IconStroke` polylines. Resources are
monochrome: CSS continues to control the `IconButton::icon` tint and
interaction states. Live `IconButton.set_icon()` changes resolve against the
same retained registry without relayout.

Toolbars should use icons for obvious repeated actions and tooltips for
meaning. Use `ToolbarSeparator` to group commands. Horizontal toolbars wrap and
grow by default when the available width is narrow. Set
`style={"flex_wrap": "nowrap"}` and choose an explicit overflow policy only
when a single scrolling or clipped command row is intentional.
""",
    )
    breadcrumbs_help = _section(
        "breadcrumbs",
        "Breadcrumbs",
        "Path navigation and compact current-location display.",
        """
Use `Breadcrumbs(items, current=None, separator=">", max_items=None,
click_current=False, on_select=None, width=None, min_width=0, max_width=None,
grow=False, shrink=True)` for project/file/object paths. The callback receives
a `BreadcrumbSelection` with the selected item metadata.
""",
    )
    command_palette_help = _section(
        "command_palette",
        "Command Palette",
        "Searchable command modal.",
        """
Use `Command(id, title, on_run=None, subtitle=None, keywords=(), disabled=False)`
and `CommandPalette(commands, open=False, close_on_run=True, on_run=None)`.

Pattern:
```python
commands = [
    dg.Command("run", "Run Training", on_run=start_training, keywords=["train"]),
    dg.Command("stop", "Stop Run", on_run=stop_training),
]
palette = dg.CommandPalette(commands, close_on_run=True)
```

Call `palette.show()` and `palette.close()` at runtime.
""",
    )
    navigation = _section(
        "navigation",
        "Navigation",
        "Tabs, pages, nav items, breadcrumbs, menu bars, and toolbars.",
        """
Use `Tabs`/`Tab` for tabbed content and `Pages`/`Page` for route-like page
containers. `NavItem(label, page=...)` targets a page route. `Breadcrumbs`
represents a path and emits selected path changes.

`Toolbar` and `IconButton`/tool buttons are for dense command rows. Keep labels
short and use badges only when the count or state matters.
""",
        [tabs_pages, menus_toolbars, breadcrumbs_help, command_palette_help],
    )
    tables = _section(
        "tables",
        "Tables",
        "DataFrame-style tabular display with selection, sorting, and scrolling.",
        """
Use `DataFrameTable(frame, page_size=100, on_select=None)` for dataframe-like
objects. It extracts metadata and may upload packed column buffers.

Callbacks:
```python
def selected(sel: dg.TableSelection):
    print(sel.row_index, sel.column, sel.value)
```

CSS parts include `header`, `row`, `row-selected`, and `grid-line`.

Use `sortable=True` and `resizable_columns=True` unless there is a reason to
lock the table down. Runtime `set_frame(frame)` updates the data without
replacing surrounding layout.
""",
    )
    line_plot = _section(
        "line_plot",
        "LinePlot",
        "Streaming-friendly 2D line plots.",
        """
Signature highlights:
`LinePlot(frame=None, x=None, y=..., labels=None, colors=None,
show_toolbar=False, show_legend=False, interaction="inspect",
line_width=2.0, line_style="solid", window_size=None, max_points=None)`

Use:
```python
plot = dg.LinePlot(frame, x="step", y=["loss", "accuracy"],
                   show_grid=True, show_toolbar=True, show_legend=True)
```

Live methods:
- `set_data(frame, x=None, y=None, ...)`
- `append_points(x_values, y_values=None, *, series=None, max_points=None)` for streaming.
- `clear(series=None)`
- `fit()`
- `set_line_width`, `set_grid_visible`, `set_axes_visible`,
  `set_ticks_visible`, `set_legend_visible`, `set_window_size`.

Performance rule: append or set packed/prepared data instead of rebuilding the
plot widget for every frame.
""",
    )
    scatter_plot = _section(
        "scatter",
        "Scatter3D And ScatterPlot2D",
        "GPU point-cloud plots with picking, streaming, labels, overlays, and camera controls.",
        """
Use `Scatter3D(frame, x="x", y="y", z="z", color=None, scalars=None,
point_size=4.0)` for true 3D data. Use
`ScatterPlot2D(frame, x="x", y="y")` for fixed 2D scatter.

Color inputs:
- `color="column"` or `scalars="column"` for scalar colormap values.
- `colors=array_or_column` for per-point RGB/RGBA.
- Categorical string/low-cardinality integer columns build legend entries.

Live/performance methods:
- `prepare_points(...)`
- `set_prepared_points(...)`
- `enqueue_prepared_points(...)`
- `create_live_frame(mode="primary")`
- `set_points(..., fit=True)`
- `set_lod(enabled=True, threshold=200000, factor=8)`
- `set_rendering("exact" | "decimated" | "density" | "adaptive")`; decimated
  keeps deterministic source points nearest spatial-cell centers plus extrema;
  density builds a CPU grid for compact 2D sources. PointStore revisions cache
  the density product across
  plots and policy toggles. A 128x128 exact-row candidate index is deferred
  until the first settled viewport refinement, then shared by those plots.
  After a 150 ms debounce, index construction and visible-window aggregation
  run on a background worker. Only the latest camera/source request is uploaded;
  stale results are discarded and newer requests coalesce behind active work.
  PointStore-backed full-view decimation is shared across plots, and revisited
  PointStore-backed viewports reuse derived products keyed by source revision,
  exact view bounds, policy, adaptive state, and grid. Density colormap changes
  reuse cached centroid/count-intensity geometry and recolor only the bounded
  upload copy. Settled density selects one cell per two physical viewport pixels
  on each axis, clamped to 32..256, and keys the effective dimensions. Full-view
  density and decimation stay fixed at 256x256. Device tier is omitted while
  CPU product output remains device-invariant. This
  cache uses least-recently-used eviction and is bounded to 32 entries and 64
  MiB; debug telemetry exposes per-scatter hits and global hit/miss/recency/
  eviction counts. The separate full-density cache is
  bounded to 16 entries and 64 MiB, including lazy indexes.
  CPU products are shared. Byte-identical decimation products also share one
  immutable GPU buffer across plots. Density keeps per-widget GPU uploads because
  presentation colormaps are baked into those bounded copies. The GPU cache uses
  weak ownership, so active widgets preserve buffers and unused products release.
  Adaptive enters density at 300,000 visible rows and uses exact visible points
  at or below 200,000, retaining the current mode between those thresholds.
  Returning to full bounds reuses cached density; explicit density does not
  switch to exact. Unsupported payloads report an observable exact fallback.
- `set_auto_point_size(True)`
- `set_interactive_render_scale(0.75)`
- `set_auto_quality(True, target_fps=10)`

Interaction helpers:
- `fit(bounds=None)`, `reset_camera()`, `view_xy()`, `view_xz()`, `view_yz()`,
  `view_isometric()`, `set_camera(state)`, `get_camera()`.
- `enable_point_picking`, `enable_rectangle_picking`, `enable_lasso_picking`,
  and `disable_picking`.
- `select_rectangle((x0, y0, x1, y1))` programmatically selects authoritative
  source rows in normalized viewport coordinates and delivers results through
  `selected`, `selected_indices`, `selected_index_values`, and `on_select`.
""",
    )
    charts = _section(
        "charts",
        "Histogram, BarChart, Heatmap, And PieChart",
        "Native chart widgets for common summaries.",
        """
Use:
- `Histogram(data, value=None, bins=30, mode="count")` for distributions.
- `BarChart(data=None, category=None, value=None, labels=None, values=None,
  aggregate="sum", orientation="vertical")` for categorical comparisons.
- `Heatmap(matrix, x_labels=None, y_labels=None, colormap="viridis",
  boxes=None)` for matrices and dense grids. `boxes` and `set_boxes(...)`
  add display-only outlines in heatmap cell coordinates.
- `PieChart(data=None, labels=None, values=None, category=None, value=None,
  aggregate="count", donut=False)` for composition views.

Chart callbacks:
- `BarChart(..., on_hover=fn)` receives `BarChartBar`.
- `Heatmap(..., on_hover=fn)` receives `HeatmapCell`.

Use CSS parts such as `Heatmap::cell`, `Heatmap::hover`,
`Heatmap::scalar-bar`, `BarChart::label`, and `BarChart::value-label` for
readability and theme integration.
""",
    )
    plots = _section(
        "plots",
        "Plots And Charts",
        "GPU plots, charts, and data visualizations.",
        """
Available plot widgets:
- `LinePlot(frame, y="loss", x=None, colors=None)` with `set_data`,
  `append_points`, `clear`, `fit`, and toolbar/grid/axes controls.
- `Scatter3D(frame, x="x", y="y", z="z", color=None, colormap="viridis")` with GPU point
  clouds, labels, overlays, meshes, streams, picking, and camera controls.
- `ScatterPlot2D(frame, x="x", y="y")` uses the scatter backend in fixed 2D mode.
- `Histogram`, `BarChart`, `Heatmap`, and `PieChart`.

Performance rule: for large or streaming data, prefer packed/live methods such
as `prepare_points`, `set_prepared_points`, `create_live_frame`, or
`append_points` instead of rebuilding the widget tree.
""",
        [line_plot, scatter_plot, charts],
    )
    feedback = _section(
        "feedback",
        "Feedback Widgets",
        "Status indicators and non-blocking user feedback.",
        """
Use `Badge`, `Tag`, `LED`, `ProgressBar`, `LimitsBar`, `LoadingSpinner`, `LogView`,
`Tooltip`, `Modal`, and `toast` for feedback.

Use semantic levels (`neutral`, `info`, `success`, `warning`, `danger`,
`error`) where available so themes can control color.

Use `LoadingSpinner(spinning=True)` for indeterminate work, `ProgressBar` for
known progress, and `LimitsBar` for a telemetry value against low/high alarm
thresholds. Use `toast` for transient feedback and `LogView` for persistent
operational records.
""",
    )
    media = _section(
        "media",
        "Media And Rich Text",
        "Images, HTML reports, code editors, and logs.",
        """
Use `Image(path, fit="contain")` for local images and `HtmlReport.from_html`
for report content. Use `CodeEditor` for source-like text and `LogView` for
append-only operational logs.

`Image.fit` accepts `contain`, `cover`, or `stretch`. `HtmlReport` can be
created from a local path or raw HTML; prefer local resources for reliable
native app behavior.
""",
    )
    from . import node_graph as node_graph_module

    node_graph_mutation_events = sorted(node_graph_module._GRAPH_MUTATION_EVENTS)
    node_graph_help = _section(
        "node_graph",
        "NodeGraph — Not Ready For Usage",
        "Experimental and incomplete NodeGraph APIs that must not be used in applications yet.",
        f"""
{_NODE_GRAPH_READINESS_WARNING}

Current development-only surface:
- `NodeGraph` serializes an HTML/canvas editor and version-1 graph data.
- `on_graph_event(payload)` receives the current schema-versioned event mapping.
- `on_node_select(node_id)` and `on_node_move(node_id, x, y)` are compatibility
  callbacks accepted through `**callbacks`; they are not a general callback API.
- Current mutation event names are:
  {", ".join(f"`{event}`" for event in node_graph_mutation_events)}.

Known readiness limitations:
- Event names, payload fields, graph schema, templates, runtime policies,
  bindings, persistence, execution behavior, and compatibility callbacks may
  change without migration support.
- Runtime/session APIs include partially integrated experimental paths and do
  not constitute a supported workflow engine.
- Do not ship user data or durable workflows in the current graph format.
- Do not generate new NodeGraph application code unless the user explicitly
  requests work on this experimental subsystem.

The public symbols remain available so DragonGUI contributors can test and
develop the subsystem. Their presence in `dragongui.__all__` is not a readiness
or compatibility guarantee.
""",
        metadata={
            "readiness": "not_ready_for_usage",
            "stability": "experimental_incomplete",
            "recommended_for_generated_code": False,
            "event_schema_version": node_graph_module._GRAPH_SCHEMA_VERSION,
            "mutation_events": node_graph_mutation_events,
        },
    )
    widgets = _section(
        "widgets",
        "Widgets",
        "Catalog of common controls and data widgets.",
        "Most widgets accept `id`, `key`, `class_`, `style`, `tooltip`, and `parent`.",
        [inputs, navigation, tables, plots, feedback, media, node_graph_help],
    )

    selectors = _section(
        "selectors",
        "CSS Selectors",
        "Supported selector patterns for styling widgets and parts.",
        """
Stylesheets are added with `app.stylesheet(css)` or `app.load_stylesheet(path)`.

Supported selector patterns include:
- Type selectors: `Button`, `Panel`, `NumberInput`
- Class selectors: `.primary`, `Button.primary`
- States: `:hover`, `:focus`, `:active`, `:disabled`, `:checked`, `:selected`
- Parts: `NumberInput::stepper-up`, `Dropdown::item-selected`
- Child/descendant patterns where supported by the CSS engine.

Additional supported forms include `#id`, attribute selectors for stable widget
metadata, `:open`, `:expanded`, `:collapsed`, structural child selectors, and
selector functions such as `:not(...)`, `:is(...)`, `:where(...)`, and the
supported subset of `:has(...)`.
""",
    )
    parts = _section(
        "parts",
        "CSS Parts",
        "Named sub-elements exposed by composite widgets.",
        """
Common parts:
- Scroll containers often support `::scrollbar-track` and `::scrollbar-thumb`.
- `Panel::accent`
- `Collapsible::header`, `indicator`, `body`
- `Modal::scrim`
- `Menu::menu`, `item`, `item-hover`, `item-disabled`
- `ContextMenu::menu`, `item`, `item-hover`, `item-disabled`
- `Button::badge`, `SmallButton::badge`
- `IconButton::icon`, `ImageButton::image`, `ArrowButton::icon`
- `NumberInput::field`, `stepper`, `stepper-up`, `stepper-down`,
  `stepper-divider`, `divider`, `caret`
- `CodeEditor::field`, `gutter`, `line-number`, `caret`
- `LogView::line`, `debug`, `info`, `warning`, `error`
- `DragNumber::field`, `value`, `grip`
- `Dropdown::field`, `chevron`, `menu`, `item`, `item-selected`, `item-hover`
- `Checkbox::row`, `box`, `indicator`, `label`
- `ToggleSwitch::row`, `track`, `thumb`, `label`
- `TreeNode::row`, `indicator`, `label`, `guide`
- `LED::dot`, `glow`, `highlight`
- `Slider::track`, `fill`, `thumb`
- `RangeSlider::track`, `range`, `thumb-min`, `thumb-max`, `label`
- `ProgressBar::track`, `fill`, `label`
- `LimitsBar::track`, `red-low`, `yellow-low`, `green`, `yellow-high`,
  `red-high`, `indicator`
- `LoadingSpinner::track`, `arc`, `label`
- `Heatmap::cell`, `grid`, `hover`, `scalar-bar`, `label`
- `BarChart::label`, `value-label`
- `PieChart::label`
- `Tabs::header` when you explicitly want a full-width tab strip background or
  divider; unstyled `Tabs` do not paint a header box.
- `Tab::tab`, `accent`, `badge`
- `NavItem::item`, `accent`, `badge`
- `DataFrameTable::header`, `row`, `row-selected`, `grid-line`,
  `scrollbar-track`, `scrollbar-thumb`

Inline style part names accept dashed or snake-case names.
""",
    )
    properties = _section(
        "properties",
        "CSS Properties",
        "Common supported layout, visual, and text style properties.",
        """
Common layout properties:
`display`, `width`, `height`, `min-width`, `min-height`, `max-width`,
`max-height`, `padding`, `margin`, `gap`, `row-gap`, `column-gap`,
`flex`, `flex-direction`, `flex-grow`, `flex-shrink`, `flex-basis`,
`flex-wrap`, `align-items`, `align-self`, `justify-content`, `overflow`,
`overflow-x`, `overflow-y`, `position`, inset properties, `z-index`,
container-query properties, and grid track/placement properties.

Flex alignment:
- `align-items`: `start`/`flex-start`, `center`, `end`/`flex-end`, or `stretch`.
- `align-self`: `start`/`flex-start`, `center`, `end`/`flex-end`, or `stretch`.
- `justify-content`: `start`, `center`, `end`, `space-between`,
  `space-around`, or `space-evenly`; `flex-start` and `flex-end` are accepted
  aliases.

Grid CSS includes `grid-template-columns`, `grid-template-rows`,
`grid-template-areas`, `grid-auto-flow`, `grid-area`, `grid-column`, and
`grid-row`. Track lists support logical pixels, percentages, `fr`, `auto`,
`minmax()`, `fit-content()`, finite `repeat()`, and first-slice
`repeat(auto-fit|auto-fill, ...)`.

Common visual properties:
`background`, `background-color`, gradients/background paint,
`border`, `border-color`, `border-width`, `border-style`, side-specific
`border-top/right/bottom/left` shorthands and longhands, `border-radius`,
per-corner radius, `outline`, `outline-color`, `outline-width`,
`outline-style`, `outline-offset`, `opacity`, `box-shadow`.

Border and outline styles accept `solid`, `dotted`, `dashed`, `double`, `none`,
and `hidden`. Side-specific border widths participate in layout; outlines are
paint-only and do not change layout.

Outset `box-shadow` is also paint-only: its offset, spread, and blur do not
reserve layout space. Give glowing or elevated neighbours enough `gap`,
`row-gap`, and container padding for the desired halo. As with browser CSS,
overlapping sibling shadows follow sibling paint order; use spacing to keep a
large glow from washing over an adjacent control face.

Linear and radial gradient stops accept percentages, logical pixels, and mixed
`calc()` length-percentage positions. Repeating gradients preserve fixed
logical-pixel stripe periods across widget sizes and display DPI.

`dg-pattern(kind, foreground, background, tile-size)` adds bounded procedural
backgrounds. Kinds are `checker`, `pinstripe`, `dot`/`stipple`, and
`diagonal-hatch`; tile size must be `2px..128px`. Patterns work in `background`
or `background-image` and retain rounded clipping, opacity, transforms,
layering, and DPI-aware logical sizing.

Packaged PNG/JPEG surfaces use
`app.set_image_resource("linen", bytes_or_path)` and
`background-image: app-resource("linen", contain|cover|stretch|repeat)`.
Encoded resources are limited to 16 MiB; decoded images are limited to
4096x4096 and 16 million pixels. IDs are semantic names, not paths. Live
replacement and `app.release_image_resource("linen")` are supported.
`background-image: url(...)` remains unsupported and CSS cannot access files,
HTTP, file URIs, or data URIs.

Common text properties:
`color`, `font-size`, `font-family`, `font-weight`, `text-align`,
`line-height`, and wrapping-related fields where widgets support them.

`font-family` accepts ordered CSS fallback stacks such as
`"Chicago", "Geneva", Arial, system-ui, sans-serif`. DragonGUI selects the
first installed named family, `@font-face` alias, or generic family in
declaration order. Missing requested names are recorded in runtime font
diagnostics without per-frame console warnings. Inline styles accept either a
comma-separated string or a list of family names.

Use snake-case keys in Python inline styles or CSS property names in
stylesheets. Examples: `{"border_radius": 8}` and `border-radius: 8px;`.
""",
    )
    media_queries = _section(
        "queries",
        "Media, Container, Supports, And Fonts",
        "Advanced stylesheet features available in the native CSS subset.",
        f"""
DragonGUI supports a native subset of:
- `@media` rules for viewport size, orientation, resolution/scale, display
  capabilities, color scheme, contrast, reduced-motion/transparency/data, and
  the other capabilities listed by the CSS parser.
- Named or unnamed container queries for width/inline-size conditions.
- `@supports` declarations and selector capability checks.
- `@font-face` for supported local font formats.
- Visual `@keyframes` animations and generated `::before`/`::after` text
  content.

Exact supported media features:
{", ".join(f"`{feature}`" for feature in _CSS_MEDIA_FEATURES)}

Media types are `all` and `screen`. Container queries support `width` and
`inline-size` conditions for named or nearest eligible ancestors.
`@supports` accepts declaration tests, `selector(...)`, `not`, `and`, and
`or`. Capability functions include `font-format(...)`,
`at-rule(media|supports|container|keyframes|font-face)`, and
`font-tech(features-opentype)`. Local fonts support installed family names and
local `.ttf`, `.otf`, `.ttc`, and `.woff` files plus supported base64 font
data; remote URLs and WOFF2 loading are not supported.

Use these sparingly for reusable app themes. Keep widget-local sizing in inline
style when the value is semantically tied to the widget instance.
""",
        metadata={
            "media_types": ["all", "screen"],
            "media_features": list(_CSS_MEDIA_FEATURES),
            "container_features": ["width", "inline-size"],
            "supports_operators": ["not", "and", "or", "selector"],
            "supports_functions": ["font-format", "at-rule", "font-tech"],
            "supports_at_rules": [
                "media",
                "supports",
                "container",
                "keyframes",
                "font-face",
            ],
            "supports_font_tech": ["features-opentype"],
            "local_font_extensions": [".ttf", ".otf", ".ttc", ".woff"],
        },
    )
    themes = _section(
        "themes",
        "Themes",
        "Theme tokens and style conventions.",
        """
Themes provide colors and spacing tokens. CSS can reference tokens such as
`background`, `surface`, `surface_alt`, `text`, `muted_text`, `border`,
`accent`, `success`, `warning`, `danger`, `focus`, and `disabled`.

`Theme.spacing` derives `space_xs`, `space_sm`, `space_md`, `space_lg`, and
`space_xl` for Python layout arguments. CSS exposes the same scale as
`--dg-space-xs` through `--dg-space-xl`.

The complete framework CSS variable set is `--dg-radius`, `--dg-font-size`,
`--dg-spacing`, `--dg-space-xs`, `--dg-space-sm`, `--dg-space-md`,
`--dg-space-lg`, `--dg-space-xl`, `--dg-font-family`,
`--dg-monospace-font-family`, `--dg-line-height`, `--dg-control-height`,
`--dg-compact-control-height`, `--dg-border-width`, `--dg-focus-width`,
`--dg-focus-offset`, `--dg-panel-padding`, and `--dg-toolbar-gap`.

High-value system defaults are also theme tokens: `font_family`,
`monospace_font_family`, `base_line_height`, `control_height`,
`compact_control_height`, `default_border_width`, `focus_width`,
`focus_offset`, `panel_padding`, and `toolbar_gap`. CSS exposes these as
`--dg-font-family`, `--dg-monospace-font-family`, `--dg-line-height`,
`--dg-control-height`, `--dg-compact-control-height`, `--dg-border-width`,
`--dg-focus-width`, `--dg-focus-offset`, `--dg-panel-padding`, and
`--dg-toolbar-gap`.

Theme values supply framework defaults. Theme-origin and application CSS remain
higher in the cascade, and inline style remains highest, so detailed widget
appearance stays CSS-owned. Override a property in application CSS for a local
or app-wide exception; replace the Theme token when the system default itself
should change.

Prefer token-based styles for reusable widgets. Use direct colors only for
domain-specific visual encodings.

Theme fields accept CSS color strings, RGB/RGBA sequences, and token-like values
where the style parser supports them.
""",
        metadata={"css_variables": list(_THEME_CSS_VARIABLES)},
    )
    styling = _section(
        "styling",
        "Styling",
        "CSS subset, inline styles, widget parts, and theme tokens.",
        """
Use inline `style={...}` for one-off layout or widget-local tweaks. Use
stylesheets for app-wide visual systems.

```python
app.stylesheet(\"\"\"
Panel { padding: 14px; gap: 10px; border-radius: 8px; }
Button.primary { background: accent; color: background; }
NumberInput::stepper { background: surface_alt; color: text; }
\"\"\")
```
""",
        [selectors, parts, properties, media_queries, themes],
    )

    callbacks = _section(
        "callbacks",
        "Callbacks",
        "Event callbacks and value-change behavior.",
        """
Common callback names:
- `Button(..., on_click=fn)`
- `TextInput`, `TextArea`, `NumberInput`, `Slider`, `Dropdown` use `on_change`
- `Checkbox` and `ToggleSwitch` use `on_change(bool)`
- `DataFrameTable(..., on_select=fn)`
- `Scatter3D(..., on_pick=fn)`

Callbacks run on the GUI/runtime thread bridge. Keep them short. For expensive
work, start a worker thread and schedule UI updates through `app.call_soon_threadsafe`.

Callback compatibility:
- Table selection can receive a `TableSelection`, or compatible positional
  row/column/value forms.
- Scatter picking can receive a `ScatterPick`, or compatible index/x/y/z forms.
- Command palette callbacks receive the selected `Command` when using `on_run`.
""",
    )
    live_value_updates = _section(
        "values",
        "Value Updates",
        "Common live setters for ordinary widgets.",
        """
Use:
- `Label.set_value(text)`
- `TextInput.set_value(text)`, `TextArea.set_value(text)`
- `NumberInput.set_value(value)`, `Slider.set_value(value)`,
  `RangeSlider.set_value((min_value, max_value))`
- `Checkbox.set_checked(bool)`, `ToggleSwitch.set_checked(bool)`
- `Dropdown.set_value(value)`
- `Badge.set_value(value)`, `Badge.set_level(level)`
- `LED.set_state(state)`, `LED.set_on(bool)`, `LED.set_color(color)`
- `ProgressBar.set_value(value)`
- `LimitsBar.set_value(value)`, `LimitsBar.set_limits(...)`
- `Modal.show()`, `Modal.close()`
""",
    )
    live_data_updates = _section(
        "data",
        "Data Updates",
        "Live update paths for tables and plots.",
        """
Use:
- `DataFrameTable.set_frame(frame)`
- `LinePlot.set_data(...)`, `LinePlot.append_points(...)`, `LinePlot.clear(...)`
- `Scatter3D.set_points(...)`, `Scatter3D.set_prepared_points(...)`,
  `Scatter3D.enqueue_prepared_points(...)`, `Scatter3D.create_live_frame(...)`
- Chart-specific setters such as `Heatmap.set_data(...)`,
  `PieChart.set_data(...)`, `PieChart.set_frame_data(...)`,
  `BarChart.fit()`, and `Histogram.fit()`

Keep large data on the dedicated widget methods so the native backend can use
packed resource paths and avoid full document rebuilds.
""",
    )
    live_threads = _section(
        "threads",
        "Thread-Safe Updates",
        "Updating live widgets from worker threads.",
        """
Pattern:
```python
def worker():
    while running:
        xs, ys = read_batch()
        app.call_soon_threadsafe(lambda: plot.append_points(xs, ys, series="loss"))
```

Guidelines:
- Do not call slow training/data code directly in GUI callbacks.
- Schedule replaceable snapshots with a stable key, for example
  `app.call_soon_threadsafe(apply_frame, coalesce_key="telemetry")`.
- Leave append/event callbacks unkeyed so every value remains FIFO and lossless.
- Use live frame streams for high-volume scatter replacement.
- Prefer latest-frame semantics when old frames are not useful.

| Producer kind | Scheduling form | Semantics |
|---|---|---|
| Latest-state snapshot | `call_soon_threadsafe(fn, coalesce_key="stable-name")` | Only the newest pending callback for that key runs. Intermediate snapshots may be skipped. |
| Lossless event or append | `call_soon_threadsafe(fn)` | Every callback remains FIFO. Nothing is replaced. |

DragonGUI emits a rate-limited `RuntimeWarning` if the pending unkeyed backlog
reaches 256 callbacks, then only at doubling thresholds. Treat it as a signal
to add a stable `coalesce_key` when the work is replaceable, or to reduce the
producer rate/batch lossless events when every item must be retained. Runtime
debug snapshots expose `unkeyed_tasks_pending`,
`unkeyed_task_queue_high_water`, and `task_queue_growth_warnings` under
`runtime.python`. Healthy keyed latest-state traffic does not emit this warning.

Validated overload probe:
`examples/live_update_producer_safety_probe.py`. It requires a final keyed
snapshot, retention of every separately marked lossless event, Python task
queue high-water of two or less, zero warning emissions, and zero queue residue.

Reference workloads `examples/theme_forge_stress_demo.py` and
`examples/cathode_ops_stress_demo.py` show the combined pattern: plot/log
appends stay unkeyed and lossless, while gauge/label/LED snapshots use stable
keys. `examples/live_update_batch_demo.py` shows batching inside one keyed
latest-state callback.
""",
    )
    live_batching = _section(
        "batching",
        "Batched Property Updates",
        "Grouping one logical frame of ordinary live setters into one native packet.",
        """
Use `app.update_batch()` when one callback changes many ordinary widget
properties:

```python
def apply_snapshot(snapshot):
    with app.update_batch():
        status.set_value(snapshot.status)
        progress.set_value(snapshot.progress)
        limits.set_value(snapshot.telemetry_value)
        badge.set_value(snapshot.mode)
        badge.set_level(snapshot.level)

app.call_soon_threadsafe(
    lambda: apply_snapshot(latest_snapshot),
    coalesce_key="telemetry-frame",
)
```

The Python widget objects update immediately. At the outer context exit,
DragonGUI submits the collected property changes as one ordered native packet.
This reduces Python/native boundary and queue overhead; it does not make the
updates transactional and it does not provide rollback.

Semantics:
- Batches are local to the current thread and running `App` handle.
- Nested `update_batch()` contexts merge into their outer context.
- If the same widget property is written more than once, the last value wins
  and occupies the position of that last write.
- A non-property live command, such as a plot data update, stylesheet change,
  child replacement, or explicit redraw request, first flushes collected
  properties so call order remains observable.
- Leaving the context because of an exception still flushes collected updates,
  then re-raises the exception. There is no atomic rollback.
- Calling `app.update_batch()` before `app.run(...)` has bound the runtime, or
  after it has returned, raises `RuntimeError`.

Batch complete latest-state frames, especially dashboards with many labels,
badges, progress values, `LimitsBar` indicators, or styles. Batched visual-only
setters can use targeted retained-paint updates instead of rebuilding unrelated
widget primitives. Keep lossless append/event streams separate,
and continue using dedicated packed methods such as `LinePlot.set_data(...)`,
`Scatter3D.set_prepared_points(...)`, and `DataFrameTable.set_frame(...)` for
large data resources.
""",
    )
    live_updates = _section(
        "live_updates",
        "Live Updates",
        "Updating widgets after the app is running.",
        """
Live widgets bind native handles during `app.run`. Methods enqueue native
commands without rebuilding the whole document.

Examples:
```python
progress.set_value(0.42)
table.set_frame(df)
plot.append_points(xs, ys, series="loss")
scatter.set_points(df, x="x", y="y", z="z", fit=True)
modal.show()
toast_handle.update("Done", level="success")
```
""",
        [live_value_updates, live_data_updates, live_threads, live_batching],
    )
    components = _section(
        "components",
        "Components",
        "Reactive Python component model for reusable UI.",
        """
Use `@dg.component` for stateful reusable views. State is keyed, not positional.

```python
@dg.component
def Tool(ctx, frame):
    selected = ctx.state("selected", "loss")
    with dg.Panel(parent=None) as panel:
        dg.Dropdown(["loss", "accuracy"], value=selected.value, on_change=selected.set)
        dg.LinePlot(frame, y=selected.value)
    return panel
```

Lifecycle rules:
- Calling a component outside another component render returns a
  `ComponentInstance`. A component passed to `App.run(...)` must render a
  `Window`; other component instances may render any single DragonGUI widget.
- Calling one component inside another renders the child immediately and
  requires an explicit, non-empty `key`. Its state identity is the component
  definition plus that key, so use stable keys and do not reuse one key for
  different logical children.
- `ctx.state(key, default)` requires a unique, non-empty key per render. The
  default is used only to initialize a missing slot.
- Read `slot.value` while rendering. Call `slot.set(...)` from an event callback
  or scheduled task; setting state during render raises an error.
- A changed mounted value rerenders and patches the retained widget tree. An
  equal value is a no-op, and a failed update rolls the value back.
- Child component state is retained while that keyed child remains active and
  discarded when it is omitted from a later parent render.
""",
    )

    validation_data = _section(
        "data_shapes",
        "Data Shape Validation",
        "Common table, plot, and frame validation failures.",
        """
Rules:
- `DataFrameTable.page_size` must be greater than zero and sample rows cannot
  be negative.
- `LinePlot` x/y arrays must have matching lengths; multi-series labels,
  colors, and line styles must match the number of y series.
- `Scatter3D` needs x/y/z columns or N x 3 point arrays. Streaming updates must
  use the same column shape expected by the stream.
- `ScatterPlot2D` needs x/y columns and valid 2D or compatible fit bounds.
- `Heatmap` needs a rectangular non-empty 2D numeric matrix; label lengths must
  match matrix rows/columns.
- `BarChart` values must match labels and grouped values must be shaped
  `(series, labels)`.
- `Histogram` bin edges must be finite, strictly increasing, and contain at
  least two values.

When generated code fails here, inspect the input shape before changing layout
or styling.
""",
    )
    validation_ranges = _section(
        "ranges",
        "Numeric Range Validation",
        "Common scalar/range validation failures.",
        """
Rules:
- `NumberInput`, `DragNumber`, `DragVector`, and `RangeSlider` values and bounds
  must be finite. Plot limits and color ranges that accept explicit bounds also
  reject non-finite values.
- Numeric controls reject a `max` below `min`. Slider, range-slider, and
  progress values outside the range are clamped.
- `step`, drag `speed`, sizes, and dimensions must be positive when required;
  spinner animation speed is allowed to be zero.
- `RangeSlider` values must contain exactly two values.
- `DragVector` supports one to four finite components and labels must match
  component count.
- `ProgressBar` values are clamped to its min/max range; low values should not
  rely on negative padding or overflowing rounded fills.
- `LimitsBar` values must be finite but are intentionally not clamped; the
  marker pegs at the nearest end. Its finite thresholds must remain ordered as
  `min <= red_low <= yellow_low <= yellow_high <= red_high <= max`.
""",
    )
    validation_choices = _section(
        "choices",
        "Choice And Id Validation",
        "Common option-list, route, id, and empty-choice validation errors.",
        """
Rules:
- `Dropdown`, `RadioGroup`, and `SelectableList` items cannot be empty.
- Selected values must match one of the item values.
- Item values and command ids must be unique where the widget models identity.
- `Tabs` and `Pages` values must be valid and duplicate routes are rejected.
- `Sidebar` nav items need non-empty page targets.
- `Menu`, `MenuItem`, `Command`, `TreeNode`, and breadcrumbs require non-empty
  labels/ids where applicable.
""",
    )
    validation_css = _section(
        "css",
        "CSS And Style Validation",
        "Common style, part, and color validation failures.",
        """
Rules:
- Inline `style` must be a mapping.
- `class_` and `key` must be non-empty strings.
- Stylesheets must be non-empty strings.
- Unknown CSS parts raise clear errors, for example styling `NumberInput::thumb`
  when that widget has no `thumb` part.
- `Theme` color fields are CSS-style strings parsed by the native CSS color
  parser. `LoadingScreen` colors accept strings or three/four-channel numeric
  sequences, which are normalized to RGBA tuples.
- Use `dg.help.reference.css_parts()` and `dg.help.reference.css_properties()`
  before inventing selectors or browser CSS.
""",
    )
    validation_custom = _section(
        "custom_widgets",
        "Custom Widget Validation",
        "Common ExtensionWidget, PaintWidget, and PaintContext validation failures.",
        """
Rules:
- `ExtensionWidget.extension_type` must be non-empty.
- `ExtensionWidget.props` must be JSON-compatible.
- `PaintWidget.measure(...)` must return a positive finite `Size`.
- `MeasureConstraints` min values cannot exceed max values.
- `PaintContext.polyline(...)` requires coordinate pairs.
- `PaintContext.text(..., align=...)` accepts only supported alignment values.
- `PaintContext.image(..., fit=...)` accepts `contain`, `cover`, or `stretch`.
- Rectangle outlines use `stroke_width`, not `width`; line/polyline strokes use
  `width`.
""",
    )
    validation_runtime = _section(
        "runtime",
        "Runtime Validation",
        "Common app, window, callback, and thread-safety validation failures.",
        """
Rules:
- Create widgets while a window/container context is active, pass an explicit
  container `parent`, or use `parent=None` for an intentionally detached tree.
- After a widget is removed from the retained tree, its Python object may still
  change but its live methods no longer update the native UI.
- Call UI mutation APIs from the GUI thread, or use `app.call_soon_threadsafe`
  from worker threads.
- Toast updates require a running app and a valid toast handle.
- File-dialog helpers call the native backend but do not require a running
  `App`. Without a callback they block and return the selection. With a
  callback they return immediately; pass `app` to marshal that callback onto
  the GUI queue before it mutates live widgets.
- Drag payloads must be JSON-serializable. Explicit drag kinds and every
  `accept` entry must be non-empty strings; omitting `accept` accepts any kind.
""",
    )
    validation = _section(
        "validation",
        "Validation And Errors",
        "Common constructor, data, style, and custom-widget errors.",
        """
Use this branch when generated code raises `ValueError` or `TypeError` before
the window opens. Most DragonGUI validation errors are intentional guardrails:
they prevent state drift and catch layout/data mistakes early.
""",
        [
            validation_data,
            validation_ranges,
            validation_choices,
            validation_css,
            validation_custom,
            validation_runtime,
        ],
    )
    validation.aliases.update(
        {
            "numeric_ranges": validation_ranges,
            "choices_ids": validation_choices,
            "ids": validation_choices,
            "styles": validation_css,
            "extensions": validation_custom,
            "paint": validation_custom,
            "threads": validation_runtime,
        }
    )

    perf_callbacks = _section(
        "callbacks",
        "Callback Performance",
        "Keep event callbacks short and schedule slow work safely.",
        """
Rules:
- GUI callbacks should update state, enqueue work, or call live setters.
- Do not train models, scan files, download data, or pack huge arrays directly
  in callbacks.
- Use worker threads for slow work and `app.call_soon_threadsafe(...)` to
  update widgets.
- Coalesce high-rate producers before scheduling UI updates.
- Prefer latest-frame semantics when stale frames are not useful.
""",
    )
    perf_tables = _section(
        "tables",
        "Table Performance",
        "Use bounded table resources for large frames.",
        """
Rules:
- Use `DataFrameTable.set_frame(frame)` for live replacement.
- Keep `page_size` bounded.
- Avoid wrapping a table in extra scrolling containers unless intentional.
- Prefer column-buffer paths for numeric data instead of formatting millions of
  Python cells.

Relevant probes: `data_table_upgrades_probe.py`,
`layout_scrollable_composites_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/data_table_upgrades_probe.py",
                "examples/css_feature_probes/layout_scrollable_composites_probe.py",
            ]
        },
    )
    perf_plots = _section(
        "plots",
        "Plot Performance",
        "Fast update paths for line, scatter, heatmap, and chart widgets.",
        """
Rules:
- `LinePlot`: use `append_points(..., series="name")` for streaming or
  `set_data(...)` for replacement; batch samples before calling into the UI.
- `Scatter3D`/`ScatterPlot2D`: use packed/prepared payloads for dense data.
- `Scatter3D`: use `create_live_frame(...)`, `enqueue_prepared_points(...)`,
  LOD, and auto quality for repeated high-count replacement.
- `Heatmap`/charts: update data through widget methods rather than rebuilding
  surrounding layout.
- Re-run benchmark probes after visual changes that touch labels, toolbars,
  smoothing, or point density.

Relevant probes: `line_plot_stream_benchmark_probe.py`,
`scatter3d_frame_benchmark_probe.py`, `layout_plot_embedding_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/line_plot_stream_benchmark_probe.py",
                "examples/css_feature_probes/scatter3d_frame_benchmark_probe.py",
                "examples/css_feature_probes/layout_plot_embedding_probe.py",
            ]
        },
    )
    perf_line_plots = _section(
        "line_plots",
        "Line Plot Performance",
        "Fast paths for streaming and repeatedly updated line plots.",
        """
Rules:
- Create the `LinePlot` once and update it with
  `append_points(x_values, y_values, series="name")` or `set_data(...)`.
- Batch samples before crossing the Python/native boundary.
- Keep x/y series lengths aligned and avoid per-point widget updates.
- Use fixed visible windows or decimation for long-running streams.
- Disable expensive visual options first when benchmarking, then re-enable
  smoothing/labels only after measuring.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/line_plot_stream_benchmark_probe.py",
                "examples/older/all_features_v3_demo.py",
            ]
        },
    )
    perf_scatter = _section(
        "scatter",
        "Scatter Performance",
        "Fast paths for dense 2D and 3D scatter plots.",
        """
Rules:
- Prefer prepared payloads for dense point clouds.
- For `Scatter3D`, use `prepare_points`, `set_prepared_points`,
  `enqueue_prepared_points`, `create_live_frame`, LOD, and auto quality.
- Avoid rebuilding surrounding panels when only point data changes.
- Keep scalar color arrays and point arrays the same length.
- Re-fit only when bounds or data domain changes; do not fit every frame unless
  that interaction is intentional.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/scatter_plot_2d_probe.py",
                "examples/css_feature_probes/scatter3d_dense_probe.py",
                "examples/css_feature_probes/scatter3d_frame_benchmark_probe.py",
            ]
        },
    )
    perf_paint_widgets = _section(
        "paint_widgets",
        "Paint Widget Performance",
        "Fast paths for custom PaintWidget rendering.",
        """
Rules:
- Keep `paint(ctx)` deterministic and cheap.
- Call `repaint()` only when display-list state changes.
- Repaints containing shapes or text avoid style and layout work; obsolete
  pending display-list snapshots for the same widget are coalesced.
- Image-bearing repaints retain the full resource-discovery fallback.
- Prefer a small number of batched primitives over many tiny display-list items.
- Cache text, geometry, and normalized values in Python object state when they
  do not change every frame.
- Use pointer/key callbacks to update state and schedule repaint, not to do slow
  work.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/paint_widget_sparkline_probe.py",
                "examples/css_feature_probes/paint_widget_events_probe.py",
            ]
        },
    )
    perf_layout_scroll = _section(
        "layout_scroll",
        "Layout And Scroll Performance",
        "Avoid layout churn and scroll jank in large composite UIs.",
        """
Rules:
- Keep one scroll owner per region.
- Bound tables, logs, code editors, plots, and nested panels with height or
  flex constraints.
- Use `GridLayout(masonry=True)` for variable-height cards instead of
  row-aligned cards with blank space.
- Avoid changing fixed sizes every frame; update content values instead.
- Use layout stress probes when a new composite widget clips, overlaps, or
  creates duplicate scrollbars.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/layout_flex_stress_probe.py",
                "examples/css_feature_probes/layout_scrollable_composites_probe.py",
                "examples/css_feature_probes/v4_scroll_benchmark_probe.py",
            ]
        },
    )
    perf_layout = _section(
        "layout",
        "Layout Performance",
        "Avoid expensive layout churn and scroll conflicts.",
        """
Rules:
- Avoid rebuilding large widget subtrees every frame.
- Use `GridLayout(masonry=True)` for variable-height cards instead of forcing
  row-aligned card heights.
- Keep one scroll owner per region.
- Avoid unbounded nested panels around large plots/tables/logs.
- Use live methods and CSS class changes for targeted updates.
""",
    )
    perf_custom = _section(
        "custom_widgets",
        "Custom Widget Performance",
        "Keep PaintWidget and ExtensionWidget updates cheap.",
        """
Rules:
- Keep `PaintWidget.paint(ctx)` deterministic and fast.
- Call `repaint()` only when display-list state changes.
- Prefer theme tokens and simple primitives for reusable custom widgets.
- For high-frequency custom widgets, benchmark display-list serialization and
  consider resource-backed data paths before sending very large display lists.
- Keep extension pointer/key callbacks lightweight.

Relevant probes: `paint_widget_sparkline_probe.py`,
`paint_widget_events_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/paint_widget_sparkline_probe.py",
                "examples/css_feature_probes/paint_widget_events_probe.py",
            ]
        },
    )
    performance = _section(
        "performance",
        "Performance",
        "Patterns for large data, streaming, and smooth interaction.",
        """
Performance guidance:
- Python should not rebuild large widget trees every frame.
- Use live setters and packed data paths for plots/tables.
- For `Scatter3D`, use `prepare_points`, `set_prepared_points`,
  `enqueue_prepared_points`, `create_live_frame`, LOD, and auto quality.
- For `LinePlot`, use `append_points` or prepared series payloads.
- Use `DataFrameTable.set_frame` instead of replacing surrounding layout.
- Group one telemetry frame of ordinary setters, including many `LimitsBar`
  values, inside `app.update_batch()`.
- Avoid nested unconstrained scroll containers.
- Use `app.debug_snapshot()` and benchmark probes to inspect frame timings.
""",
        [
            perf_callbacks,
            perf_tables,
            perf_line_plots,
            perf_scatter,
            perf_paint_widgets,
            perf_layout_scroll,
            perf_plots,
            perf_layout,
            perf_custom,
        ],
    )
    performance.aliases.update(
        {
            "line_plot": perf_line_plots,
            "lineplot": perf_line_plots,
            "scroll": perf_layout_scroll,
            "scrolling": perf_layout_scroll,
            "paint": perf_paint_widgets,
        }
    )
    dashboard_recipe = _section(
        "dashboard",
        "Dashboard Recipe",
        "A stable multi-panel dashboard layout.",
        """
Pattern:
```python
win = dg.Window("Dashboard", width=1280, height=820)
with dg.VLayout(style={"gap": 12, "padding": 12}):
    with dg.HLayout(style={"gap": 12}):
        with dg.Panel("Controls", width=320): ...
        with dg.VLayout(style={"flex_grow": 1, "gap": 12}):
            with dg.GridLayout(columns=2, min_column_width=320, gap=12):
                dg.Panel("Metric A")
                dg.Panel("Metric B")
            dg.LinePlot(frame, y=["loss", "accuracy"], show_toolbar=True)
app.run(win)
```

Use one primary scroll owner if total content can exceed the viewport. Use
`GridLayout(masonry=True)` when card heights differ.

Related example: `examples/older/all_features_v3_demo.py`.
""",
    )
    form_recipe = _section(
        "form",
        "Form Recipe",
        "Building clean controls and inspector panels.",
        """
Prefer `PropertyGrid` for schema-driven settings and `Property` for hand-built
rows.

Manual row:
```python
with dg.Property("Learning rate", dg.NumberInput(0.001, step=0.0001, parent=None)):
    pass
```

For custom rows, keep labels fixed-width and editors flexible:
```python
with dg.HLayout(style={"gap": 8, "align_items": "center"}):
    dg.Label("Batch size", style={"width": 120})
    dg.NumberInput(64, min=1, step=1, style={"flex_grow": 1})
```

Related probe: `examples/css_feature_probes/property_grid_probe.py`.
""",
    )
    plotting_recipe = _section(
        "plotting",
        "Plotting Recipe",
        "Choosing the right plot widget and update path.",
        """
Choose:
- `LinePlot` for time series, training curves, sensors, and streaming lines.
- `ScatterPlot2D` for dense 2D point clouds.
- `Scatter3D` for real 3D point clouds and scenes.
- `Histogram` for distributions.
- `BarChart` for categorical totals/rankings.
- `Heatmap` for matrices.
- `PieChart` for composition summaries.

For streaming, create the plot once and call live update methods. Do not
replace the entire panel each frame.

Related probes: `examples/css_feature_probes/layout_plot_embedding_probe.py`,
`examples/css_feature_probes/scatter_plot_2d_probe.py`.
""",
    )
    app_shell_recipe = _section(
        "app_shell",
        "App Shell Recipe",
        "Menu/body/status layout for full applications.",
        """
Pattern:
```python
win = dg.Window("Workbench", width=1280, height=820)
with dg.VLayout(style={"height": "100%", "gap": 8, "padding": 10}):
    with dg.MenuBar():
        with dg.Menu("File"):
            dg.MenuItem("Open", on_click=open_file)
    with dg.HLayout(style={"flex_grow": 1, "gap": 10, "min_height": 0}):
        with dg.Sidebar(title="Navigation", width=220): ...
        with dg.ScrollArea(style={"flex_grow": 1, "min_height": 0}): ...
    with dg.StatusBar():
        dg.Label("Ready")
```

Keep one primary scroll owner in the body. Give the body `flex_grow` and
`min_height: 0` so it fits the window instead of pushing below the status bar.

Related example: `examples/older/all_features_v3_demo.py`.
""",
    )
    settings_panel_recipe = _section(
        "settings_panel",
        "Settings Panel Recipe",
        "Inspector and settings forms with stable label/editor sizing.",
        """
Use `PropertyGrid` for schema-driven panels and `Property` rows for manual
layouts. Editors should usually get `flex_grow: 1` and a sane `min_width`.

```python
with dg.Panel("Inspector", width=360):
    dg.PropertyGrid({
        "enabled": dg.Checkbox("Enabled", checked=True, parent=None),
        "lr": dg.NumberInput(0.001, step=0.0001, parent=None),
    })
```

For custom rows, align to center and avoid fixed widths that exceed the panel.

Related probe: `examples/css_feature_probes/property_grid_probe.py`.
""",
    )
    streaming_line_recipe = _section(
        "streaming_line_plot",
        "Streaming Line Plot Recipe",
        "High-rate line plotting without rebuilding the layout.",
        """
Create the plot once, then append or replace series data through live methods:

```python
plot = dg.LinePlot(frame, x="step", y=["loss", "accuracy"], show_toolbar=True)

def on_batch(step, loss, accuracy):
    plot.append_points([step], [loss], series="loss")
    plot.append_points([step], [accuracy], series="accuracy")
```

`LinePlot.append_points(...)` is the common path for small streaming batches.
Batch high-rate samples before updating the UI. Keep smoothing/antialiasing
settings consistent with the target frame budget.

Related probe: `examples/css_feature_probes/layout_plot_embedding_probe.py`.
""",
    )
    streaming_scatter_recipe = _section(
        "streaming_scatter",
        "Streaming Scatter Recipe",
        "Packed scatter update flow for dense 2D and 3D point clouds.",
        """
Use prepared payloads for large or repeated scatter updates:

```python
scatter = dg.Scatter3D(frame, x="x", y="y", z="z", color="loss")
prepared = scatter.prepare_points(frame, x="x", y="y", z="z", color="loss")
scatter.set_prepared_points(prepared, fit=True)
```

For worker threads, enqueue prepared payloads with `app.call_soon_threadsafe`
or the scatter live-frame helpers. Avoid sending millions of Python objects per
frame.

Related probes: `examples/css_feature_probes/scatter_plot_2d_probe.py`,
`examples/css_feature_probes/scatter3d_dense_probe.py`.
""",
    )
    table_browser_recipe = _section(
        "data_table_browser",
        "Data Table Browser Recipe",
        "Scrollable, sortable table view with filtering controls.",
        """
Pattern:
```python
with dg.Panel("Data"):
    dg.SearchBox(placeholder="Filter rows")
    table = dg.DataFrameTable(frame, sortable=True, on_select=select_row)
```

Use `DataFrameTable.set_frame(...)` when filters change. Keep the table in a
bounded panel or scroll owner so the rest of the page remains stable.

Related probe: `examples/css_feature_probes/data_table_upgrades_probe.py`.
""",
    )
    drag_drop_recipe = _section(
        "drag_drop",
        "Drag Drop Recipe",
        "Lane and target layouts using DragonGUI drag/drop widgets.",
        """
Use `DragSource` for the draggable item and `DropTarget` or `DropZone` for
receivers. Use badges or ghost previews so users can see what is being dragged.

```python
with dg.DragSource({"metric": "latency"}, drag_kind="metric"):
    dg.Badge("Latency")

dg.DropZone("Drop metric here", accept="metric", on_drop=handle_drop)
```

Keep drag rows in `FlowLayout` or flexible `HLayout` containers so badges do
not run into panel edges.

Related probe: `examples/css_feature_probes/drag_drop_probe.py`.
""",
    )
    command_palette_recipe = _section(
        "command_palette",
        "Command Palette Recipe",
        "Searchable command launcher with overlay behavior.",
        """
Define commands once and show the palette as an overlay:

```python
commands = [
    dg.Command("refresh", "Refresh data", on_run=refresh),
    dg.Command("export", "Export report", on_run=export),
]
palette = dg.CommandPalette(commands, open=False)
```

Use a close affordance on the modal/palette chrome and keep the search field
compact enough that result rows remain visible.

Related probe: `examples/css_feature_probes/command_palette_probe.py`.
""",
    )
    custom_composite_recipe = _section(
        "custom_composite",
        "Custom Composite Recipe",
        "Reusable third-party style widgets built from public primitives.",
        """
Prefer `@dg.component` for third-party widgets that can be composed from
existing DragonGUI primitives:

```python
@dg.component
def MetricTile(ctx, title, value, level="info"):
    with dg.Panel(parent=None) as panel:
        dg.Label(title)
        dg.Badge(value, level=level)
    return panel
```

Use `ExtensionWidget` only when a renderer/native extension leaf is required.

Related probes: `examples/css_feature_probes/custom_composite_widget_probe.py`,
`examples/css_feature_probes/custom_properties_probe.py`.
""",
    )
    pytorch_dashboard_recipe = _section(
        "pytorch_dashboard",
        "PyTorch Dashboard Recipe",
        "Training dashboard structure based on `examples/older/pytorch_training_dashboard.py`.",
        """
Use an app-shell layout with:
- left-side run configuration and hyperparameters,
- central loss/accuracy plots,
- right-side metrics, hardware status, and logs,
- progress bars and status badges for training state.

Keep training work off the UI thread. Push metric updates through
`app.call_soon_threadsafe(...)`, `LinePlot.append_points(...)`,
`ProgressBar.set_value(...)`, `LogView.append_line(...)`, and table/label
setters.

Related example: `examples/older/pytorch_training_dashboard.py`.
""",
    )
    recipes = _section(
        "recipes",
        "Recipes",
        "Copyable construction patterns for common application shapes.",
        "Use these sections as starting points when generating complete apps.",
        [
            dashboard_recipe,
            form_recipe,
            plotting_recipe,
            app_shell_recipe,
            settings_panel_recipe,
            streaming_line_recipe,
            streaming_scatter_recipe,
            table_browser_recipe,
            drag_drop_recipe,
            command_palette_recipe,
            custom_composite_recipe,
            pytorch_dashboard_recipe,
        ],
    )

    extensions = _section(
        "extensions",
        "Extension Widgets",
        "Current hooks for third-party/composite widgets and planned lower-level hooks.",
        """
Current extension path:
- Build reusable composites with `@dg.component`.
- Use `ExtensionWidget(extension_type=..., props=...)` for renderer/runtime
  extension leaves.
- Use `on_click` for simple extension click callbacks.
- Use `on_pointer_down`, `on_pointer_move`, `on_pointer_up`, and `on_wheel`
  when a custom leaf needs local pointer coordinates or wheel deltas.
- Use `on_key_down` for focused custom leaf keyboard input.
- Use `style`, `class_`, and CSS parts on the composite children or extension
  leaf.

Example:
```python
@dg.component
def StatusTile(ctx, title, value, level="info"):
    with dg.Panel(parent=None) as panel:
        dg.Label(title)
        dg.Badge(value, level=level)
    return panel
```

V5 currently includes `PaintWidget`/`PaintContext` for native display-list
drawing plus basic pointer, wheel, click, and key-down callbacks. Drag
semantics and key-up events are still planned.

`ExtensionWidget` signature:
`ExtensionWidget(extension_type, props=None, intrinsic_width=None,
intrinsic_height=None, width=None, height=None, on_click=None,
on_pointer_down=None, on_pointer_move=None, on_pointer_up=None,
on_wheel=None, on_key_down=None, disabled=False, ...)`

`props` must be JSON-compatible. Use `intrinsic_width` and `intrinsic_height`
to tell layout how much natural space the extension leaf wants before CSS
width/height overrides.

For native display-list drawing, subclass `PaintWidget` and override
`measure(...)` plus `paint(ctx)`. Use `ctx.rect`, `ctx.rounded_rect`,
`ctx.line`, `ctx.polyline`, `ctx.circle`, `ctx.text`, and `ctx.image`, then call
`repaint()` after changing any state used by `paint(ctx)`.
""",
    )

    layout_decision = _section(
        "layout",
        "Layout Decision Guide",
        "How to choose the right container for a layout problem.",
        """
Use:
- `Panel` when content needs a titled/visual group.
- `VLayout` for ordinary stacked content.
- `HLayout` for rows, sidebars, and compact tool groups.
- `GridLayout` for card dashboards or fixed column structures.
- `GridLayout(masonry=True)` for cards with different natural heights.
- `FlowLayout` for chips, badges, and wrapping controls.
- `ScrollArea` when one region should own overflow.
- `Splitter`/`Pane` when the user should resize neighboring regions.

Avoid:
- fixed pixel widths everywhere,
- nested scroll owners unless the interaction requires it,
- using a `Panel` only to get padding when a layout container would be enough.
""",
    )
    data_viz_decision = _section(
        "data_visualization",
        "Data Visualization Decision Guide",
        "How to choose plot and table widgets.",
        """
Use:
- `LinePlot` for ordered x/y series, trends, and streaming time-series data.
- `ScatterPlot2D` for dense flat point clouds.
- `Scatter3D` only when depth, orbiting, or 3D axes matter.
- `Heatmap` for matrix/2D scalar fields.
- `Histogram` for distributions.
- `BarChart` for categorical comparisons.
- `DataFrameTable` for browsing rows/columns with selection and sorting.

Performance rules:
- Use packed/prepared payloads for large scatter data.
- Batch high-rate line-plot updates with `append_points`.
- Bound tables with `page_size` and a scroll owner.
""",
    )
    forms_decision = _section(
        "forms",
        "Forms Decision Guide",
        "How to choose form controls and schema-driven editors.",
        """
Use:
- `PropertyGrid` when editing a mapping or schema-driven settings object.
- manual `Label` + control rows when the form layout is highly custom.
- `NumberInput` for typed numeric entry.
- `DragNumber` for interactive tuning.
- `Slider`/`RangeSlider` for bounded continuous values.
- `Dropdown`, `RadioGroup`, or `SelectableList` for choices depending on
  available space and whether all options should be visible.

Keep forms in responsive rows with `flex_grow` rather than hard-coded widths.
""",
    )
    extension_decision = _section(
        "extensions",
        "Extension Decision Guide",
        "When to use components, extension leaves, and custom paint widgets.",
        """
Use:
- `@dg.component` for reusable widgets made from existing DragonGUI primitives.
- `ExtensionWidget` for a leaf owned by a native/third-party renderer or custom
  event surface.
- `PaintWidget` for pure-Python custom drawing through native display lists.

Prefer components first. Move to `PaintWidget` only when composition cannot
produce the needed visual or interaction with acceptable complexity.
""",
    )
    decisions = _section(
        "decisions",
        "Decision Guides",
        "Use-this-vs-that guidance for generating DragonGUI UIs.",
        "These guides help choose the smallest widget/layout abstraction that fits the task.",
        [layout_decision, data_viz_decision, forms_decision, extension_decision],
    )

    troubleshooting_clipping = _section(
        "clipping",
        "Clipping And Overflow",
        "Diagnose widgets cut off at panel edges or running outside parents.",
        """
Symptoms:
- controls run off the right edge,
- badges touch panel edges,
- plot labels or colorbar labels disappear,
- content draws into a neighboring panel.

Checks:
- Is the child in a bounded row with no room to shrink?
- Does the row need `flex_wrap`/`FlowLayout` instead of a single `HLayout`?
- Does the child need `flex_grow: 1`, `min_width: 0`, or a smaller fixed width?
- Is the content meant to scroll? Put it in one explicit `ScrollArea`.

Common fixes:
- Prefer `GridLayout` for card dashboards.
- Prefer `FlowLayout` for badges/chips/action rows.
- Give text-heavy fields room with `flex_grow`.
- Bound large widgets with a height and a scroll owner.

Relevant probes: `layout_flex_stress_probe.py`,
`layout_panel_bounds_probe.py`, `layout_plot_embedding_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/layout_flex_stress_probe.py",
                "examples/css_feature_probes/layout_panel_bounds_probe.py",
                "examples/css_feature_probes/layout_plot_embedding_probe.py",
            ]
        },
    )
    troubleshooting_scroll = _section(
        "scroll_owners",
        "Scroll Owners",
        "Diagnose nested scrollbars, dead scrollbars, and scroll content bleeding.",
        """
Symptoms:
- two scrollbars appear for one area,
- a scrollbar overlaps a status bar or footer,
- wheel input scrolls the wrong panel,
- text from a scroll body appears over the next panel.

Rules:
- Choose exactly one scroll owner for a region.
- Bound scroll owners with `height`, `flex_grow`, or a containing pane.
- Avoid wrapping a table/log/code editor in an extra scrolling container unless
  that wrapper is intentionally the scroll owner.
- For text/code widgets, use their own horizontal/vertical scroll behavior
  instead of clipping long text without a scroll path.

Relevant probes: `overflow_scrollbar_probe.py`,
`layout_scrollable_composites_probe.py`, `layout_panel_bounds_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/overflow_scrollbar_probe.py",
                "examples/css_feature_probes/layout_scrollable_composites_probe.py",
                "examples/css_feature_probes/layout_panel_bounds_probe.py",
            ]
        },
    )
    troubleshooting_flex = _section(
        "flex_sizing",
        "Flex Sizing",
        "Diagnose rows that waste space, refuse to shrink, or align unrelated panels.",
        """
Symptoms:
- a compact control leaves a large empty area,
- rows force card heights to match when masonry packing is desired,
- a child stretches wider than its visual content,
- a control's right-side border has unexpected empty space.

Rules:
- Use `flex_grow` only for widgets that should consume remaining space.
- Use `GridLayout(masonry=True)` for independent card heights.
- Use `FlowLayout` for flexible badges/chips.
- Prefer explicit compact widths for small controls and flexible width for text
  inputs or plot/table regions.

Relevant probes: `layout_flex_stress_probe.py`,
`layout_grid_masonry_probe.py`, `property_grid_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/layout_flex_stress_probe.py",
                "examples/css_feature_probes/layout_grid_masonry_probe.py",
                "examples/css_feature_probes/property_grid_probe.py",
            ]
        },
    )
    troubleshooting_overlays = _section(
        "overlays",
        "Overlays And Popups",
        "Diagnose popups that push layout, clip incorrectly, or cannot be closed.",
        """
Symptoms:
- modal/menu/palette pushes panels down,
- close affordance is duplicated or misplaced,
- overlay content is cut off and cannot scroll,
- tooltip hides underlying text rather than drawing above it.

Rules:
- Overlay widgets should be positioned above content, not inserted as normal
  layout flow.
- Modal bodies need a bounded scroll region when content can exceed the modal.
- Close buttons should be part of overlay chrome, not duplicate clear actions.
- Tooltip/hover labels should draw as overlays and avoid erasing underlying
  content unless the design explicitly calls for it.

Relevant probes: `layout_overlay_collision_probe.py`,
`overlay_stack_probe.py`, `menu_overlays_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/layout_overlay_collision_probe.py",
                "examples/css_feature_probes/overlay_stack_probe.py",
                "examples/css_feature_probes/menu_overlays_probe.py",
            ]
        },
    )
    troubleshooting_css = _section(
        "css",
        "CSS Styling Not Applying",
        "Diagnose styles that do not affect a widget or one of its parts.",
        """
Checks:
- Confirm the widget type selector in `dg.help.reference.css_selectors`.
- Type names are exact and case-sensitive; use `SearchBox`, not `search_box` or a native render kind.
- Confirm registered parts in `dg.help.reference.css_parts`.
- Use `class_="name"` plus `.name { ... }` for targeted styling.
- Use state selectors only from `dg.help.reference.css_states`.
- Remember that not every widget exposes every visual part.
- Inspect `app.debug_snapshot()` for the node's `css_types`, `matched_selectors`,
  `stylesheets.unmatched_user_selectors`, and per-property `provenance`.

Common fixes:
- Move style from a nonexistent part to the widget root.
- Add a CSS part in the framework when a real widget sub-region needs styling.
- Use theme tokens for reusable colors and literal colors only for data.

Relevant probes: `selectors_probe.py`, `color_syntax_probe.py`,
`border_outline_shadow_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/selectors_probe.py",
                "examples/css_feature_probes/color_syntax_probe.py",
                "examples/css_feature_probes/border_outline_shadow_probe.py",
            ]
        },
    )
    troubleshooting_alignment = _section(
        "alignment",
        "Text And Control Alignment",
        "Diagnose text or symbols that look off-center in buttons, badges, dropdowns, and inputs.",
        """
Symptoms:
- badge text is vertically off-center in one theme,
- dropdown item text sits too high or low,
- icon glyphs are too large or not centered,
- progress bar rounding spills outside the track at low values.

Checks:
- Compare line-height, padding, border width, and control height across styles.
- For icon controls, verify the icon coordinate system and glyph scale.
- For badges/buttons, prefer framework-level centering fixes over per-example
  padding hacks when the issue appears in multiple themes.

Relevant probes: `tool_buttons_probe.py`, `data_table_upgrades_probe.py`,
`older/pytorch_training_dashboard.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/tool_buttons_probe.py",
                "examples/css_feature_probes/data_table_upgrades_probe.py",
            ],
            "examples": ["examples/older/pytorch_training_dashboard.py"],
        },
    )
    troubleshooting_plots = _section(
        "plots",
        "Plot Layout And Performance",
        "Diagnose plot labels, toolbar spacing, dense points, and streaming stutter.",
        """
Symptoms:
- colorbar/tick labels run off the card,
- toolbar buttons are clipped or too far from the plot,
- dense scatter points look segmented or disappear,
- streaming line plots stutter during updates.

Rules:
- Keep plot cards bounded and give label/colorbar regions explicit padding.
- Prefer packed/prepared payloads for dense scatter.
- Batch streaming line updates and keep callbacks short.
- Recheck performance with benchmark probes after visual fixes.

Relevant probes: `layout_plot_embedding_probe.py`,
`line_plot_stream_benchmark_probe.py`, `scatter3d_frame_benchmark_probe.py`.
""",
        metadata={
            "probes": [
                "examples/css_feature_probes/layout_plot_embedding_probe.py",
                "examples/css_feature_probes/line_plot_stream_benchmark_probe.py",
                "examples/css_feature_probes/scatter3d_frame_benchmark_probe.py",
            ]
        },
    )
    troubleshooting = _section(
        "troubleshooting",
        "Troubleshooting",
        "Practical diagnosis guides for layout, styling, overlays, and performance.",
        """
Start here when generated UI code looks visually wrong. These sections point to
the most likely framework/layout cause and the feature probes that isolate it.
""",
        [
            troubleshooting_clipping,
            troubleshooting_scroll,
            troubleshooting_flex,
            troubleshooting_overlays,
            troubleshooting_css,
            troubleshooting_alignment,
            troubleshooting_plots,
        ],
    )

    debugging = _section(
        "debugging",
        "Debugging And Tests",
        "Inspection, smoke testing, and common failure modes.",
        """
Useful tools:
- `app.debug_snapshot()` returns runtime, layout, style, command, and widget data.
- `python -m py_compile path/to/demo.py` catches Python syntax errors.
- Set `DRAGONGUI_SMOKE_FRAMES=3` to run short GUI smoke checks.
- Feature probes in `examples/css_feature_probes` isolate widgets and layout cases.

Renderer tuning:
- DragonGUI uses WGPU's automatic backend selection on every platform. On
  Windows this commonly selects Vulkan when available because its pipeline
  startup is substantially faster than DX12 on some drivers.
- `DRAGONGUI_WGPU_BACKEND=auto|dx12|vulkan|gl` overrides backend selection.
- `DRAGONGUI_PROFILE=pi` opts into GPU limits for lower-capability adapters and
  defaults to GL/GLES. The attachment limit is at most four and is lowered to
  match the adapter. Leave the profile unset for desktop GPU defaults.
- For an X11 Pi desktop, use `DRAGONGUI_WINDOW_BACKEND=x11`. The Pi profile
  also accepts `wayland` or `auto`. By default, GL prefers X11 when DISPLAY is set.
  To use Vulkan with Pi limits, set both `DRAGONGUI_PROFILE=pi` and
  `DRAGONGUI_WGPU_BACKEND=vulkan`.
  `dx12` is Windows-only. `gl` can use substantially less memory on some
  systems, but may reduce live-update throughput and may not support window
  screenshots; treat it as an opt-in compatibility/low-memory mode.
- DragonGUI defaults to WGPU's memory-oriented allocator. Set
  `DRAGONGUI_WGPU_MEMORY_HINT=performance` only after measuring that its larger
  allocation blocks benefit the target workload.
- Vulkan pipeline compilation is cached between runs. Set
  `DRAGONGUI_PIPELINE_CACHE=off` to disable it or
  `DRAGONGUI_PIPELINE_CACHE_DIR=...` to choose the cache directory. WGPU
  validates adapter, driver, and cache-version compatibility before reuse.
- `app.debug_snapshot()` exposes `renderer.backend_policy`,
  `renderer.adapter_backend`, `renderer.memory_hint`, and
  `renderer.pipeline_cache` so tests can verify the effective configuration
  rather than assuming it.

When layout looks wrong, inspect the scroll owner, fixed sizes, `flex_grow`,
wrapping containers, and whether an overlay is being inserted as normal content.
The `normal-flow-descendant-overlap` diagnostic identifies a descendant that
paints outside its owner's allocation into a sibling. It includes `subject_id`,
`sibling_id`, and the visible `overlap` rectangle; clipped scroll contents and
absolute/fixed overlay subtrees are excluded.
""",
    )
    reference = _build_reference_sections()

    root = _section(
        "",
        "DragonGUI Built-In Manual",
        "LLM-oriented index for DragonGUI usage, APIs, layout rules, styling, and performance.",
        """
Usage:
- `dg.help()` returns this index.
- `dg.help.layout.panels()` returns a nested section.
- `dg.help("widgets.plots")` returns a section by path.
- `dg.help.search("scatter streaming")` returns matching section metadata.
- `dg.help.to_dict()` returns structured data for tool or LLM ingestion.

Readiness warning: `NodeGraph`, all `NodeGraph*` runtime/binding models, and
`multi_agent_node_templates` are experimental and NOT READY FOR USAGE. Do not
use or recommend them for applications or production workflows.
""",
        [
            llm_rules,
            quickstart,
            reference,
            app_model,
            layout,
            widgets,
            styling,
            callbacks,
            live_updates,
            components,
            validation,
            decisions,
            recipes,
            performance,
            extensions,
            troubleshooting,
            debugging,
        ],
        metadata={"not_ready_subsystems": ["NodeGraph"]},
    )

    root.aliases.update(
        {
            "panels": panels,
            "flex": flex,
            "flow": flow,
            "grids": grids,
            "grid": grids,
            "splitters": splitters,
            "splitter": splitters,
            "scroll": scroll,
            "overlays": overlays,
            "inputs": inputs,
            "forms": forms,
            "tables": tables,
            "plots": plots,
            "charts": plots,
            "scatter": scatter_plot,
            "line_plot": line_plot,
            "node_graph": node_graph_help,
            "css": styling,
            "parts": parts,
            "themes": themes,
            "events": callbacks,
            "live": live_updates,
            "validation": validation,
            "errors": validation,
            "bad_inputs": validation,
            "reference": reference,
            "exports": reference.exports,
            "dialogs": reference.dialogs,
            "drag_drop": reference.drag_drop,
            "recipes": recipes,
            "decisions": decisions,
            "choose": decisions,
            "extensions": extensions,
            "troubleshooting": troubleshooting,
            "trouble": troubleshooting,
            "clipping": troubleshooting_clipping,
            "scrollbars": troubleshooting_scroll,
            "llm": llm_rules,
        }
    )
    return root


help = _build_manual()


__all__ = ["HelpSection", "help"]

