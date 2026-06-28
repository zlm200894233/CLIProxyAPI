from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from html import unescape as html_unescape
from pathlib import Path
from typing import Any

from mcp.server import FastMCP

from graphics_mcp.adapters.chart_spec import generate_chart_spec_asset
from graphics_mcp.adapters.cliproxy_image import generate_image as generate_cliproxy_image
from graphics_mcp.adapters.scientific_figure import (
    compose_multi_panel_figure_asset,
    export_publication_package_asset,
    generate_figure_caption_for_asset,
)
from graphics_mcp.adapters.scientific_plot import render_scientific_plot_asset
from graphics_mcp.adapters.diagram_drawio import (
    DEFAULT_DRAWIO_SHAPES,
    edit_drawio_asset,
    generate_drawio_asset,
)
from graphics_mcp.adapters.diagram_excalidraw import edit_excalidraw_asset, generate_excalidraw_asset
from graphics_mcp.adapters.diagram_mermaid import edit_mermaid_asset, generate_mermaid_asset
from graphics_mcp.adapters.diagram_spec import layout_nodes, route_edges
from graphics_mcp.adapters.ui_figma import (
    generate_design_tokens_for_asset,
    generate_ui_spec_asset,
    ingest_figma_context_asset,
)
from graphics_mcp.adapters.ui_mockup import export_ui_code_bundle_asset, export_ui_mockup_asset
from graphics_mcp.adapters.vector_svg import (
    edit_svg_asset_source,
    extract_svg_palette_for_asset,
    generate_svg_icon_asset,
    generate_svg_illustration_asset,
    generate_svg_logo_asset,
    normalize_svg_asset_dimensions,
    optimize_svg_asset_source,
    trace_raster_underlay_to_svg,
)
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.config import get_settings
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import build_diagram_preview_svg, export_asset, render_preview, validate_asset


mcp = FastMCP("cliproxy-image")


def get_store() -> AssetStore:
    return AssetStore(get_settings().assets_root)


def _asset_payload(asset: GraphicAsset) -> dict[str, Any]:
    payload = asset.to_dict()
    assets_root = get_settings().assets_root

    def _absolute_path(stored_path: str) -> str:
        path = Path(stored_path)
        if path.is_absolute():
            return path.resolve().as_posix()
        return (assets_root / asset.asset_id / path).resolve().as_posix()

    payload["source_path"] = _absolute_path(payload["source_path"])
    payload["preview_path"] = _absolute_path(payload["preview_path"])
    payload["exports"] = [path.resolve().as_posix() for path in asset.export_files(assets_root)]
    return payload


def _record_export(asset: GraphicAsset, store: AssetStore, export_path: Path) -> None:
    relative_export_path = f"export/{export_path.name}"
    if relative_export_path not in asset.exports:
        asset.exports.append(relative_export_path)
        store.save_asset(asset)


def _render_non_svg_preview(asset: GraphicAsset, source_text: str) -> str:
    if asset.kind == "mermaid":
        title_match = re.search(r"^\s*%%\s*(.*)$", source_text, re.MULTILINE)
        title = html_unescape(title_match.group(1)) if title_match else str(asset.metadata.get("title", asset.asset_id))
        node_pattern = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\["((?:[^"\\]|\\.)*)"\]\s*$', re.MULTILINE)
        edge_pattern = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s+-->(?:\|((?:[^|\\]|\\.)*)\|)?\s+([A-Za-z_][A-Za-z0-9_]*)\s*$', re.MULTILINE)
        nodes: list[dict[str, Any]] = []
        seen: set[str] = set()
        for match in node_pattern.finditer(source_text):
            node_id = match.group(1)
            if node_id in seen:
                continue
            seen.add(node_id)
            nodes.append({"id": node_id, "label": html_unescape(match.group(2))})
        edges: list[dict[str, Any]] = []
        for match in edge_pattern.finditer(source_text):
            edge: dict[str, Any] = {"source": match.group(1), "target": match.group(3)}
            if match.group(2):
                edge["label"] = html_unescape(match.group(2))
            edges.append(edge)
        if nodes:
            laid_out = layout_nodes(nodes)
            routed = route_edges(laid_out, edges) if edges else []
            return build_diagram_preview_svg(title, laid_out, routed)
        return ""

    if asset.kind == "excalidraw":
        try:
            payload = json.loads(source_text)
        except json.JSONDecodeError:
            return ""
        if not isinstance(payload, dict):
            return ""
        app_state = payload.get("appState")
        if not isinstance(app_state, dict):
            app_state = {}
        elements = payload.get("elements")
        if not isinstance(elements, list):
            return ""
        title = str(app_state.get("name", asset.metadata.get("title", asset.asset_id)))
        rectangles: dict[str, dict[str, int]] = {}
        labels: dict[str, str] = {}
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        for element in elements:
            if not isinstance(element, dict):
                continue
            if element.get("type") == "rectangle" and str(element.get("id", "")).endswith("-rect"):
                node_id = str(element["id"])[:-5]
                rectangles[node_id] = {
                    "x": int(element.get("x", 0)),
                    "y": int(element.get("y", 0)),
                }
            elif element.get("type") == "text":
                labels[str(element.get("id", ""))] = str(element.get("text", ""))
            elif element.get("type") == "arrow":
                points = element.get("points") or []
                if len(points) < 2:
                    continue
                start_x = int(element.get("x", 0))
                start_y = int(element.get("y", 0))
                edge: dict[str, Any] = {
                    "source": str(element.get("source", "")),
                    "target": str(element.get("target", "")),
                    "points": [
                        {"x": start_x, "y": start_y},
                        {"x": start_x + int(points[1][0]), "y": start_y + int(points[1][1])},
                    ],
                }
                label = element.get("label")
                if isinstance(label, dict) and label.get("text"):
                    edge["label"] = str(label["text"])
                edges.append(edge)
        for node_id, label in labels.items():
            rectangle = rectangles.get(node_id, {})
            nodes.append(
                {
                    "id": node_id,
                    "label": label,
                    "x": int(rectangle.get("x", 0)),
                    "y": int(rectangle.get("y", 0)),
                }
            )
        if nodes:
            return build_diagram_preview_svg(title, nodes, edges)
        return ""

    if asset.kind == "drawio":
        try:
            root = ET.fromstring(source_text)
        except ET.ParseError:
            return ""

        title = str(asset.metadata.get("title", asset.asset_id))
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        cells = root.findall(".//mxCell")
        for cell in cells:
            if cell.attrib.get("vertex") != "1":
                continue
            geometry = cell.find("mxGeometry")
            if geometry is None:
                continue
            nodes.append(
                {
                    "id": cell.attrib.get("id", ""),
                    "label": cell.attrib.get("value", ""),
                    "x": int(float(geometry.attrib.get("x", "0"))),
                    "y": int(float(geometry.attrib.get("y", "0"))),
                }
            )

        node_index = {node["id"]: node for node in nodes}
        for cell in cells:
            if cell.attrib.get("edge") != "1":
                continue
            geometry = cell.find("mxGeometry")
            if geometry is None:
                continue
            points: list[dict[str, int]] = []
            points_array = geometry.find("Array")
            if points_array is not None:
                for point in points_array.findall("mxPoint"):
                    points.append({"x": int(float(point.attrib.get("x", "0"))), "y": int(float(point.attrib.get("y", "0")))})
            if len(points) < 2:
                source = node_index.get(cell.attrib.get("source", ""))
                target = node_index.get(cell.attrib.get("target", ""))
                if source is None or target is None:
                    continue
                points = [
                    {"x": source["x"] + 80, "y": source["y"] + 28},
                    {"x": target["x"] - 80, "y": target["y"] + 28},
                ]
            edges.append(
                {
                    "source": cell.attrib.get("source", ""),
                    "target": cell.attrib.get("target", ""),
                    "label": cell.attrib.get("value", ""),
                    "points": points[:2],
                }
            )
        if nodes:
            return build_diagram_preview_svg(title, nodes, edges)
        return ""

    preview_svg = asset.metadata.get("preview_svg")
    return preview_svg if isinstance(preview_svg, str) else ""


@mcp.tool()
def generate_image(
    prompt: str,
    size: str = "1024x1024",
    model: str | None = None,
    output_name: str | None = None,
    output_dir: str | None = None,
) -> dict[str, str]:
    return generate_cliproxy_image(
        prompt=prompt,
        size=size,
        model=model,
        output_name=output_name,
        output_dir=output_dir,
    )


@mcp.tool()
def create_graphic_asset(name: str, kind: str, source_format: str) -> dict[str, Any]:
    asset = get_store().create_asset(name=name, kind=kind, source_format=source_format)
    return _asset_payload(asset)


@mcp.tool()
def save_graphic_asset(asset_id: str, source_text: str) -> dict[str, Any]:
    store = get_store()
    asset = store.save_source_text(asset_id=asset_id, source_text=source_text)
    if asset.kind == "svg":
        render_preview(asset)
    else:
        preview_svg = _render_non_svg_preview(asset, source_text)
        if preview_svg:
            asset.metadata["preview_svg"] = preview_svg
            store.save_asset(asset)
        render_preview(asset)
    return _asset_payload(asset)


@mcp.tool()
def ingest_figma_context(name: str, context_path: str) -> dict[str, Any]:
    asset = ingest_figma_context_asset(get_store(), name=name, context_path=context_path)
    return _asset_payload(asset)


@mcp.tool()
def generate_chart_spec(
    name: str,
    title: str,
    chart_type: str,
    x_label: str,
    y_label: str,
    series: list[dict[str, Any]],
) -> dict[str, Any]:
    asset = generate_chart_spec_asset(
        get_store(),
        name=name,
        title=title,
        chart_type=chart_type,
        x_label=x_label,
        y_label=y_label,
        series=series,
    )
    return _asset_payload(asset)


@mcp.tool()
def render_scientific_plot(asset_id: str, output_name: str | None = None) -> dict[str, Any]:
    store = get_store()
    asset = render_scientific_plot_asset(store, asset_id=asset_id, output_name=output_name)
    export_path = export_asset(asset, format="svg", output_name=output_name)

    _record_export(asset, store, export_path)

    return {"asset_id": asset.asset_id, "file_path": str(export_path), "format": "svg"}


@mcp.tool()
def compose_multi_panel_figure(name: str, title: str, panels: list[dict[str, Any]]) -> dict[str, Any]:
    asset = compose_multi_panel_figure_asset(get_store(), name=name, title=title, panels=panels)
    return _asset_payload(asset)


@mcp.tool()
def generate_figure_caption(asset_id: str, focus: str) -> dict[str, Any]:
    return generate_figure_caption_for_asset(get_store(), asset_id=asset_id, focus=focus)


@mcp.tool()
def export_publication_package(asset_id: str, output_name: str | None = None) -> dict[str, Any]:
    package_dir = export_publication_package_asset(get_store(), asset_id=asset_id, output_name=output_name)
    return {"asset_id": asset_id, "package_dir": str(package_dir)}


@mcp.tool()
def generate_ui_spec(
    name: str,
    title: str,
    screen_width: int,
    screen_height: int,
    components: list[dict[str, Any]],
) -> dict[str, Any]:
    asset = generate_ui_spec_asset(
        get_store(),
        name=name,
        title=title,
        screen_width=screen_width,
        screen_height=screen_height,
        components=components,
    )
    return _asset_payload(asset)


@mcp.tool()
def generate_design_tokens(asset_id: str) -> dict[str, Any]:
    return generate_design_tokens_for_asset(get_store(), asset_id=asset_id)


@mcp.tool()
def export_ui_mockup(asset_id: str, output_name: str | None = None) -> dict[str, Any]:
    export_path = export_ui_mockup_asset(get_store(), asset_id=asset_id, output_name=output_name)
    return {"asset_id": asset_id, "file_path": str(export_path), "format": "svg"}


@mcp.tool()
def export_ui_code_bundle(asset_id: str, output_name: str | None = None) -> dict[str, Any]:
    bundle_dir = export_ui_code_bundle_asset(get_store(), asset_id=asset_id, output_name=output_name)
    return {"asset_id": asset_id, "bundle_dir": str(bundle_dir)}


@mcp.tool()
def load_graphic_asset(asset_id: str) -> dict[str, Any]:
    asset = get_store().load_asset(asset_id)
    return _asset_payload(asset)


@mcp.tool()
def list_graphic_assets() -> list[dict[str, Any]]:
    return [_asset_payload(asset) for asset in get_store().list_assets()]


@mcp.tool()
def preview_graphic_asset(asset_id: str) -> dict[str, Any]:
    store = get_store()
    asset = store.load_asset(asset_id)
    preview_path = render_preview(asset)
    return {
        "asset_id": asset.asset_id,
        "preview_path": str(preview_path),
    }


@mcp.tool()
def export_graphic_asset(asset_id: str, format: str, output_name: str | None = None) -> dict[str, Any]:
    store = get_store()
    asset = store.load_asset(asset_id)
    export_path = export_asset(asset, format=format, output_name=output_name)

    _record_export(asset, store, export_path)

    return {
        "asset_id": asset.asset_id,
        "file_path": str(export_path),
        "format": format,
    }


@mcp.tool()
def validate_graphic_asset(asset_id: str) -> dict[str, Any]:
    asset = get_store().load_asset(asset_id)
    result = validate_asset(asset)
    return {
        "asset_id": asset.asset_id,
        **result,
    }


@mcp.tool()
def generate_svg_icon(
    name: str,
    label: str,
    shape: str = "rounded-square",
    primary_color: str = "#111827",
    accent_color: str = "#60a5fa",
) -> dict[str, Any]:
    asset = generate_svg_icon_asset(
        get_store(),
        name=name,
        label=label,
        shape=shape,
        primary_color=primary_color,
        accent_color=accent_color,
    )
    return _asset_payload(asset)


@mcp.tool()
def generate_svg_logo(
    name: str,
    wordmark: str,
    primary_color: str = "#111827",
    accent_color: str = "#22c55e",
) -> dict[str, Any]:
    asset = generate_svg_logo_asset(
        get_store(),
        name=name,
        wordmark=wordmark,
        primary_color=primary_color,
        accent_color=accent_color,
    )
    return _asset_payload(asset)


@mcp.tool()
def generate_svg_illustration(
    name: str,
    title: str,
    subtitle: str = "",
    primary_color: str = "#111827",
    accent_color: str = "#60a5fa",
) -> dict[str, Any]:
    asset = generate_svg_illustration_asset(
        get_store(),
        name=name,
        title=title,
        subtitle=subtitle,
        primary_color=primary_color,
        accent_color=accent_color,
    )
    return _asset_payload(asset)


@mcp.tool()
def edit_svg_asset(asset_id: str, replacements: dict[str, str]) -> dict[str, Any]:
    asset = edit_svg_asset_source(get_store(), asset_id=asset_id, replacements=replacements)
    return _asset_payload(asset)


@mcp.tool()
def normalize_svg_dimensions(asset_id: str, width: int = 256, height: int = 256) -> dict[str, Any]:
    asset = normalize_svg_asset_dimensions(get_store(), asset_id=asset_id, width=width, height=height)
    return _asset_payload(asset)


@mcp.tool()
def extract_svg_palette(asset_id: str) -> list[str]:
    return extract_svg_palette_for_asset(get_store(), asset_id=asset_id)


@mcp.tool()
def optimize_svg_asset(asset_id: str) -> dict[str, Any]:
    asset = optimize_svg_asset_source(get_store(), asset_id=asset_id)
    return _asset_payload(asset)


@mcp.tool()
def trace_raster_to_svg(name: str, image_path: str) -> dict[str, Any]:
    asset = trace_raster_underlay_to_svg(get_store(), name=name, image_path=image_path)
    return _asset_payload(asset)


@mcp.tool()
def layout_diagram_nodes(
    nodes: list[dict[str, Any]],
    columns: int = 2,
    cell_width: int = 240,
    cell_height: int = 140,
) -> list[dict[str, Any]]:
    return layout_nodes(nodes, columns=columns, cell_width=cell_width, cell_height=cell_height)


@mcp.tool()
def route_diagram_edges(
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return route_edges(nodes, edges)


@mcp.tool()
def search_diagram_shapes(
    query: str,
    limit: int = 10,
    shapes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    needle = query.strip().lower()
    if not needle:
        return []

    def _haystack(value: Any) -> str:
        if isinstance(value, dict):
            return " ".join(_haystack(item) for item in value.values())
        if isinstance(value, list):
            return " ".join(_haystack(item) for item in value)
        if value is None:
            return ""
        return str(value)

    catalog = DEFAULT_DRAWIO_SHAPES if shapes is None else shapes
    matches: list[dict[str, Any]] = []
    for shape in catalog:
        if needle in _haystack(shape).lower():
            matches.append(shape)
            if len(matches) >= limit:
                break
    return matches


@mcp.tool()
def generate_mermaid_diagram(
    name: str,
    title: str,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> dict[str, Any]:
    asset = generate_mermaid_asset(get_store(), name=name, title=title, nodes=nodes, edges=edges)
    return _asset_payload(asset)


@mcp.tool()
def edit_mermaid_diagram(
    asset_id: str,
    title: str | None = None,
    nodes: list[dict[str, Any]] | None = None,
    edges: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    asset = edit_mermaid_asset(get_store(), asset_id=asset_id, title=title, nodes=nodes, edges=edges)
    return _asset_payload(asset)


@mcp.tool()
def generate_excalidraw_diagram(
    name: str,
    title: str,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> dict[str, Any]:
    asset = generate_excalidraw_asset(name=name, title=title, nodes=nodes, edges=edges)
    return _asset_payload(asset)


@mcp.tool()
def edit_excalidraw_diagram(
    asset_id: str,
    title: str | None = None,
    nodes: list[dict[str, Any]] | None = None,
    edges: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    asset = edit_excalidraw_asset(asset_id=asset_id, title=title, nodes=nodes, edges=edges)
    return _asset_payload(asset)


@mcp.tool()
def generate_drawio_diagram(
    name: str,
    title: str,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> dict[str, Any]:
    asset = generate_drawio_asset(name=name, title=title, nodes=nodes, edges=edges)
    return _asset_payload(asset)


@mcp.tool()
def edit_drawio_diagram(
    asset_id: str,
    title: str | None = None,
    nodes: list[dict[str, Any]] | None = None,
    edges: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    asset = edit_drawio_asset(asset_id=asset_id, title=title, nodes=nodes, edges=edges)
    return _asset_payload(asset)
