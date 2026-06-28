from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from graphics_mcp.adapters.diagram_spec import layout_nodes, route_edges
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.config import get_settings
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import build_diagram_preview_svg, render_preview


DEFAULT_DRAWIO_SHAPES: list[dict[str, Any]] = [
    {"id": "client", "label": "Client", "kind": "actor"},
    {"id": "proxy", "label": "CLIProxyAPI", "kind": "service"},
    {"id": "model", "label": "Model", "kind": "service"},
    {"id": "database", "label": "Database", "kind": "database"},
    {"id": "cache", "label": "Cache", "kind": "cache"},
    {"id": "queue", "label": "Queue", "kind": "queue"},
]


def _build_drawio_document(title: str, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> str:
    root = ET.Element("mxfile", host="graphics-mcp", version="24.7.4")
    diagram = ET.SubElement(root, "diagram", name=title, id="diagram-1")
    mxgraph = ET.SubElement(diagram, "mxGraphModel", dx="1200", dy="800", grid="1", gridSize="10")
    root_cell = ET.SubElement(mxgraph, "root")
    ET.SubElement(root_cell, "mxCell", id="0")
    ET.SubElement(root_cell, "mxCell", id="1", parent="0")

    for index, node in enumerate(nodes, start=2):
        cell = ET.SubElement(
            root_cell,
            "mxCell",
            id=node["id"],
            value=str(node["label"]),
            style="rounded=1;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#2563eb;",
            vertex="1",
            parent="1",
        )
        ET.SubElement(
            cell,
            "mxGeometry",
            attrib={
                "x": str(node["x"]),
                "y": str(node["y"]),
                "width": "160",
                "height": "56",
                "as": "geometry",
            },
        )

    for index, edge in enumerate(edges, start=1):
        cell = ET.SubElement(
            root_cell,
            "mxCell",
            id=f'edge-{edge["source"]}-{edge["target"]}-{index}',
            value=str(edge.get("label", "")),
            style="endArrow=block;html=1;rounded=0;strokeColor=#64748b;",
            edge="1",
            parent="1",
            source=edge["source"],
            target=edge["target"],
        )
        geometry = ET.SubElement(cell, "mxGeometry", attrib={"relative": "1", "as": "geometry"})
        points = ET.SubElement(geometry, "Array", attrib={"as": "points"})
        for point in edge["points"]:
            ET.SubElement(points, "mxPoint", attrib={"x": str(point["x"]), "y": str(point["y"])} )

    return ET.tostring(root, encoding="unicode")


def generate_drawio_asset(
    *,
    name: str,
    title: str,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> GraphicAsset:
    store = AssetStore(get_settings().assets_root)
    laid_out = layout_nodes(nodes)
    routed = route_edges(laid_out, edges)
    source = _build_drawio_document(title, laid_out, routed)
    preview_svg = build_diagram_preview_svg(title, laid_out, routed)

    asset = store.create_asset(name=name, kind="drawio", source_format="drawio")
    asset.metadata.update(
        {
            "design_intent": "diagram",
            "title": title,
            "diagram_spec": {"title": title, "nodes": laid_out, "edges": routed},
            "preview_svg": preview_svg,
        }
    )
    store.save_asset(asset)
    asset = store.save_source_text(asset.asset_id, source)
    render_preview(asset)
    return store.load_asset(asset.asset_id)


def edit_drawio_asset(
    *,
    asset_id: str,
    title: str | None = None,
    nodes: list[dict[str, Any]] | None = None,
    edges: list[dict[str, Any]] | None = None,
) -> GraphicAsset:
    store = AssetStore(get_settings().assets_root)
    asset = store.load_asset(asset_id)
    diagram_spec = asset.metadata["diagram_spec"]
    final_title = diagram_spec["title"] if title is None else title
    final_nodes = diagram_spec["nodes"] if nodes is None else nodes
    final_edges = diagram_spec["edges"] if edges is None else edges

    laid_out = layout_nodes(final_nodes)
    routed = route_edges(laid_out, final_edges)
    source = _build_drawio_document(final_title, laid_out, routed)
    preview_svg = build_diagram_preview_svg(final_title, laid_out, routed)

    asset.metadata.update(
        {
            "title": final_title,
            "diagram_spec": {"title": final_title, "nodes": laid_out, "edges": routed},
            "preview_svg": preview_svg,
        }
    )
    store.save_asset(asset)
    updated = store.save_source_text(asset.asset_id, source)
    render_preview(updated)
    return store.load_asset(asset.asset_id)
