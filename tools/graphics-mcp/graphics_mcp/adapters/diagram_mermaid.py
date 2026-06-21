from __future__ import annotations

import html
import re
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


def _mermaid_identifier_map(nodes: list[dict[str, object]]) -> dict[str, str]:
    seen: dict[str, int] = {}
    identifier_map: dict[str, str] = {}

    for node in nodes:
        original_id = str(node["id"])
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", original_id):
            safe_id = original_id
        else:
            base = re.sub(r"[^a-zA-Z0-9_]+", "_", original_id).strip("_") or "node"
            if base[0].isdigit():
                base = f"node_{base}"
            safe_id = f"m_{base}"
        occurrence = seen.get(safe_id, 0) + 1
        seen[safe_id] = occurrence
        if occurrence > 1:
            safe_id = f"{safe_id}_{occurrence}"
        identifier_map[original_id] = safe_id

    return identifier_map



def _build_mermaid_source(title: str, nodes: list[dict[str, object]], edges: list[dict[str, object]]) -> str:
    identifier_map = _mermaid_identifier_map(nodes)
    lines = ["flowchart TD", f"  %% {html.escape(title, quote=True)}"]
    for node in nodes:
        lines.append(
            f'  {identifier_map[str(node["id"])]}["{_escape_mermaid_text(str(node["label"]))}"]'
        )
    for edge in edges:
        source_id = identifier_map[str(edge["source"])]
        target_id = identifier_map[str(edge["target"])]
        if edge.get("label"):
            lines.append(
                f'  {source_id} -->|{_escape_mermaid_text(str(edge["label"]))}| {target_id}'
            )
        else:
            lines.append(f"  {source_id} --> {target_id}")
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
