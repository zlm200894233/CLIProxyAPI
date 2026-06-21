from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server import FastMCP

from graphics_mcp.adapters.diagram_drawio import edit_drawio_asset, generate_drawio_asset
from graphics_mcp.adapters.diagram_excalidraw import edit_excalidraw_asset, generate_excalidraw_asset
from graphics_mcp.adapters.diagram_mermaid import edit_mermaid_asset, generate_mermaid_asset
from graphics_mcp.adapters.diagram_spec import layout_nodes, route_edges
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
from graphics_mcp.preview_svg import export_asset, render_preview, validate_asset



def _refresh_preview_if_available(asset: GraphicAsset) -> None:
    if asset.kind == "svg":
        render_preview(asset)
        return

    preview_svg = asset.metadata.get("preview_svg")
    if isinstance(preview_svg, str) and preview_svg.strip():
        render_preview(asset)

mcp = FastMCP("graphics-mcp")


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


@mcp.tool()
def create_graphic_asset(name: str, kind: str, source_format: str) -> dict[str, Any]:
    asset = get_store().create_asset(name=name, kind=kind, source_format=source_format)
    return _asset_payload(asset)


@mcp.tool()
def save_graphic_asset(asset_id: str, source_text: str) -> dict[str, Any]:
    store = get_store()
    asset = store.save_source_text(asset_id=asset_id, source_text=source_text)
    _refresh_preview_if_available(asset)
    return _asset_payload(asset)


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

    relative_export_path = f"export/{export_path.name}"
    if relative_export_path not in asset.exports:
        asset.exports.append(relative_export_path)
    store.save_asset(asset)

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
    shapes: list[dict[str, Any]],
    query: str,
    limit: int = 10,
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

    matches: list[dict[str, Any]] = []
    for shape in shapes:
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
