from __future__ import annotations

import hashlib
import json
from html import escape as escape_xml
from typing import Any

from graphics_mcp.adapters.diagram_spec import layout_nodes, route_edges
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.config import get_settings
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import build_diagram_preview_svg, render_preview


def _stable_seed(*parts: Any) -> int:
    digest = hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _build_excalidraw_elements(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    elements: list[dict[str, Any]] = []
    for node in nodes:
        elements.append(
            {
                "id": f'{node["id"]}-rect',
                "type": "rectangle",
                "x": node["x"],
                "y": node["y"],
                "width": 160,
                "height": 56,
                "backgroundColor": "#ffffff",
                "strokeColor": "#2563eb",
                "roughness": 0,
                "seed": _stable_seed(node["id"], "rect"),
            }
        )
        elements.append(
            {
                "id": node["id"],
                "type": "text",
                "x": node["x"] + 16,
                "y": node["y"] + 18,
                "width": 128,
                "height": 20,
                "text": str(node["label"]),
                "fontSize": 18,
                "strokeColor": "#0f172a",
                "backgroundColor": "transparent",
                "roughness": 0,
                "seed": _stable_seed(node["id"], "text"),
            }
        )

    edge_counts: dict[tuple[str, str], int] = {}
    for edge in edges:
        points = edge["points"]
        label = str(edge.get("label", "")).strip()
        edge_key = (str(edge["source"]), str(edge["target"]))
        edge_counts[edge_key] = edge_counts.get(edge_key, 0) + 1
        edge_index = edge_counts[edge_key]
        connector = {
            "id": f'edge-{edge_key[0]}-{edge_key[1]}-{edge_index}',
            "type": "arrow",
            "x": points[0]["x"],
            "y": points[0]["y"],
            "width": points[1]["x"] - points[0]["x"],
            "height": points[1]["y"] - points[0]["y"],
            "points": [
                [0, 0],
                [points[1]["x"] - points[0]["x"], points[1]["y"] - points[0]["y"]],
            ],
            "strokeColor": "#64748b",
            "backgroundColor": "#64748b",
            "roughness": 0,
            "source": edge_key[0],
            "target": edge_key[1],
            "seed": _stable_seed(edge_key[0], edge_key[1], edge_index, "arrow"),
        }
        if label:
            connector["label"] = {
                "type": "text",
                "text": label,
                "fontSize": 14,
            }
        elements.append(connector)

    return elements


def _build_excalidraw_source(title: str, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> str:
    document = {
        "type": "excalidraw",
        "version": 2,
        "source": "graphics-mcp",
        "elements": _build_excalidraw_elements(nodes, edges),
        "appState": {
            "name": title,
            "viewBackgroundColor": "#f8fafc",
            "gridSize": None,
        },
        "files": {},
    }
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def generate_excalidraw_asset(
    *,
    name: str,
    title: str,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> GraphicAsset:
    store = AssetStore(get_settings().assets_root)
    laid_out = layout_nodes(nodes)
    routed = route_edges(laid_out, edges)
    source = _build_excalidraw_source(title, laid_out, routed)
    preview_svg = build_diagram_preview_svg(title, laid_out, routed)

    asset = store.create_asset(name=name, kind="excalidraw", source_format="excalidraw.json")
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


def edit_excalidraw_asset(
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
    source = _build_excalidraw_source(final_title, laid_out, routed)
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
