from __future__ import annotations

from typing import Any

from graphics_mcp.adapters.diagram_spec import layout_nodes, route_edges
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import build_diagram_preview_svg, render_preview


def _build_mermaid_source(title: str, nodes: list[dict[str, object]], edges: list[dict[str, object]]) -> str:
    lines = ["flowchart TD", f"  %% {title}"]
    for node in nodes:
        lines.append(f'  {node["id"]}[{node["label"]}]')
    for edge in edges:
        if edge.get("label"):
            lines.append(f'  {edge["source"]} -->|{edge["label"]}| {edge["target"]}')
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
    final_title = title or diagram_spec["title"]
    final_nodes = nodes or diagram_spec["nodes"]
    final_edges = edges or diagram_spec["edges"]

    updated = generate_mermaid_asset(
        store,
        name=asset.metadata.get("name", asset.asset_id),
        title=final_title,
        nodes=final_nodes,
        edges=final_edges,
    )
    updated.lineage.append(asset.asset_id)
    store.save_asset(updated)
    return store.load_asset(updated.asset_id)
