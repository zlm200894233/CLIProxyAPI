from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from html import escape as escape_xml
from pathlib import Path
from typing import Any

from graphics_mcp.config import get_settings
from graphics_mcp.models import GraphicAsset


def build_diagram_preview_svg(title: str, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> str:
    width = max((node["x"] for node in nodes), default=80) + 220
    height = max((node["y"] for node in nodes), default=80) + 140
    edge_paths: list[str] = []
    for edge in edges:
        start = edge["points"][0]
        end = edge["points"][1]
        edge_paths.append(
            f'<path d="M {start["x"]} {start["y"]} L {end["x"]} {end["y"]}" stroke="#64748b" stroke-width="3" fill="none" />'
        )
        if edge.get("label"):
            label_x = (start["x"] + end["x"]) // 2
            label_y = (start["y"] + end["y"]) // 2 - 8
            edge_paths.append(
                f'<text x="{label_x}" y="{label_y}" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="14" fill="#334155">{escape_xml(str(edge["label"]))}</text>'
            )

    node_boxes = []
    for node in nodes:
        node_boxes.append(
            f'<rect x="{node["x"]}" y="{node["y"]}" width="160" height="56" rx="14" fill="#ffffff" stroke="#2563eb" stroke-width="2" />'
        )
        node_boxes.append(
            f'<text x="{node["x"] + 80}" y="{node["y"] + 34}" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="18" font-weight="600" fill="#0f172a">{escape_xml(str(node["label"]))}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
  <title>{escape_xml(title)}</title>
  <rect x="0" y="0" width="{width}" height="{height}" fill="#f8fafc" />
  {"".join(edge_paths)}
  {"".join(node_boxes)}
</svg>'''


def _safe_name(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-._")
    return cleaned[:64] or "asset"


def render_preview(asset: GraphicAsset) -> Path:
    assets_root = get_settings().assets_root
    source_path = asset.source_file(assets_root)
    preview_path = asset.preview_file(assets_root)

    if asset.kind == "svg":
        preview_path.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
        return preview_path

    preview_svg = asset.metadata.get("preview_svg")
    if not isinstance(preview_svg, str) or not preview_svg.strip():
        raise ValueError(f"Asset {asset.asset_id} does not include preview_svg metadata")

    preview_path.write_text(preview_svg, encoding="utf-8")
    return preview_path


def export_asset(asset: GraphicAsset, format: str, output_name: str | None = None) -> Path:
    assets_root = get_settings().assets_root
    export_dir = assets_root / asset.asset_id / "export"
    export_dir.mkdir(parents=True, exist_ok=True)
    stem = _safe_name(output_name or asset.metadata.get("name", asset.asset_id))

    if format == "svg":
        target = export_dir / f"{stem}.svg"
        if asset.kind == "svg":
            source_path = asset.source_file(assets_root)
            target.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
            return target

        preview_path = asset.preview_file(assets_root)
        if not preview_path.exists():
            render_preview(asset)
        if not preview_path.exists():
            raise ValueError(f"Asset {asset.asset_id} does not include an SVG preview for export")
        target.write_text(preview_path.read_text(encoding="utf-8"), encoding="utf-8")
        return target

    if format == asset.source_format:
        target = export_dir / f"{stem}.{asset.source_format}"
        target.write_text(asset.source_file(assets_root).read_text(encoding="utf-8"), encoding="utf-8")
        return target

    raise ValueError(f"Unsupported export format for MVP: {format}")


def validate_asset(asset: GraphicAsset) -> dict[str, Any]:
    assets_root = get_settings().assets_root
    text = asset.source_file(assets_root).read_text(encoding="utf-8")
    errors: list[str] = []

    if asset.kind == "svg":
        try:
            ET.fromstring(text)
        except ET.ParseError as exc:
            errors.append(f"XML parse error: {exc}")
        if "viewBox" not in text:
            errors.append("SVG is missing viewBox")
    elif asset.kind == "mermaid":
        if not any(token in text for token in ("flowchart ", "graph ", "sequenceDiagram", "classDiagram")):
            errors.append("Mermaid source is missing a supported diagram header")
    elif asset.kind == "excalidraw":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            errors.append(f"Excalidraw JSON parse error: {exc}")
        else:
            if payload.get("type") != "excalidraw":
                errors.append("Excalidraw JSON missing type=excalidraw")
    elif asset.kind == "drawio":
        try:
            ET.fromstring(text)
        except ET.ParseError as exc:
            errors.append(f"draw.io XML parse error: {exc}")
        if "<mxGraphModel" not in text:
            errors.append("draw.io XML missing mxGraphModel")

    return {
        "status": "pass" if not errors else "fail",
        "errors": errors,
    }
