from __future__ import annotations

from typing import Any


def layout_nodes(
    nodes: list[dict[str, Any]],
    columns: int = 2,
    cell_width: int = 240,
    cell_height: int = 140,
    start_x: int = 80,
    start_y: int = 80,
) -> list[dict[str, Any]]:
    if columns <= 0:
        raise ValueError("columns must be a positive integer")

    laid_out: list[dict[str, Any]] = []
    for index, node in enumerate(nodes):
        row = index // columns
        column = index % columns
        laid_out.append(
            {
                **node,
                "x": start_x + column * cell_width,
                "y": start_y + row * cell_height,
            }
        )
    return laid_out


def route_edges(
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    node_index = {node["id"]: node for node in nodes}
    routed: list[dict[str, Any]] = []
    for edge_index, edge in enumerate(edges):
        source_id = edge.get("source")
        if source_id is None:
            raise ValueError(f"Invalid diagram edge #{edge_index}: missing source field")

        target_id = edge.get("target")
        if target_id is None:
            raise ValueError(f"Invalid diagram edge #{edge_index}: missing target field")

        source = node_index.get(source_id)
        if source is None:
            raise ValueError(f"Invalid diagram edge #{edge_index}: missing source node {source_id!r}")

        target = node_index.get(target_id)
        if target is None:
            raise ValueError(f"Invalid diagram edge #{edge_index}: missing target node {target_id!r}")

        routed.append(
            {
                **edge,
                "points": [
                    {"x": source["x"] + 80, "y": source["y"] + 28},
                    {"x": target["x"] - 80, "y": target["y"] + 28},
                ],
            }
        )
    return routed
