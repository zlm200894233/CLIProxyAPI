from __future__ import annotations

import html
from typing import Any

from graphics_mcp.adapters.diagram_spec import layout_nodes, route_edges
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import build_diagram_preview_svg, render_preview


_MERMAID_ESCAPE_TABLE = str.maketrans(
    {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
        "[": "&#91;",
        "]": "&#93;",
        "{": "&#123;",
        "}": "&#125;",
        "|": "&#124;",
    }
)


def _escape_mermaid_text(value: str) -> str:
    return value.translate(_MERMAID_ESCAPE_TABLE)


def _build_mermaid_source(title: str, nodes: list[dict[str, object]], edges: list[dict[str, object]]) -> str:
    lines = ["flowchart TD", f"  %% {html.escape(title, quote=True)}"]
    for node in nodes:
        lines.append(f'  {node["id"]}["{_escape_mermaid_text(str(node["label"]))}"]')
    for edge in edges:
        if edge.get("label"):
            lines.append(
                f'  {edge["source"]} -->|{_escape_mermaid_text(str(edge["label"]))}| {edge["target"]}'
            )
        else:
            lines.append(f'  {edge["source"]} --> {edge["target"]}')
    return "\n".join(lines) + "\n"


def generate_mermaid_asset(
    store: AssetStore,
    *,
    name: str,
    title: str,
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> GraphicAsset:
    laid_out = layout_nodes(nodes)
    routed = route_edges(laid_out, edges)
    source = _build_mermaid_source(title, laid_out, routed)
    preview_svg = build_diagram_preview_svg(title, laid_out, routed)

    asset = store.create_asset(name=name, kind="mermaid", source_format="mmd")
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


def edit_mermaid_asset(
    store: AssetStore,
    *,
    asset_id: str,
    title: str | None = None,
    nodes: list[dict[str, Any]] | None = None,
    edges: list[dict[str, Any]] | None = None,
) -> GraphicAsset:
    asset = store.load_asset(asset_id)
    diagram_spec = asset.metadata["diagram_spec"]
    final_title = diagram_spec["title"] if title is None else title
    final_nodes = diagram_spec["nodes"] if nodes is None else nodes
    final_edges = diagram_spec["edges"] if edges is None else edges

    laid_out = layout_nodes(final_nodes)
    routed = route_edges(laid_out, final_edges)
    source = _build_mermaid_source(final_title, laid_out, routed)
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
