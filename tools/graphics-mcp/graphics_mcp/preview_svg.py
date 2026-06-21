from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from graphics_mcp.config import get_settings
from graphics_mcp.models import GraphicAsset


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
        source_path = asset.preview_file(assets_root)
        if not source_path.exists():
            source_path = asset.source_file(assets_root)
        target = export_dir / f"{stem}.svg"
        target.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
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
