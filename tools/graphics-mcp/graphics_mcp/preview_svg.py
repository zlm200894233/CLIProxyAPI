from __future__ import annotations

import json
import math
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


WINDOWS_RESERVED_NAMES = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{index}" for index in range(1, 10)),
    *(f"lpt{index}" for index in range(1, 10)),
}



def _safe_name(value: str, fallback: str = "asset") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-._")
    cleaned = cleaned[:64] or fallback
    stem = cleaned.split(".", 1)[0].lower()
    if stem in WINDOWS_RESERVED_NAMES:
        suffix = re.sub(r"[^a-zA-Z0-9_-]+", "-", fallback).strip("-._") or "asset"
        cleaned = f"{cleaned}-{suffix}"[:64].rstrip("-._") or suffix
    return cleaned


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
            if not isinstance(payload, dict):
                errors.append("Excalidraw JSON must be an object")
            elif payload.get("type") != "excalidraw":
                errors.append("Excalidraw JSON missing type=excalidraw")
            elif not isinstance(payload.get("elements"), list):
                errors.append("Excalidraw JSON elements must be a list")
    elif asset.kind == "drawio":
        try:
            ET.fromstring(text)
        except ET.ParseError as exc:
            errors.append(f"draw.io XML parse error: {exc}")
        if "<mxGraphModel" not in text:
            errors.append("draw.io XML missing mxGraphModel")
    elif asset.kind == "ui-spec":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            errors.append(f"UI spec JSON parse error: {exc}")
        else:
            if not isinstance(payload, dict):
                errors.append("UI spec JSON must be an object")
            else:
                if "title" in payload and not isinstance(payload["title"], str):
                    errors.append("UI spec JSON title must be a string")
                elif isinstance(payload.get("title"), str) and not payload["title"].strip():
                    errors.append("UI spec JSON title must not be blank")
                if "screen_width" not in payload:
                    errors.append("UI spec JSON missing screen_width")
                elif not isinstance(payload["screen_width"], int) or isinstance(payload["screen_width"], bool):
                    errors.append("UI spec JSON screen_width must be an integer")
                elif payload["screen_width"] <= 0:
                    errors.append("UI spec JSON screen_width must be positive")
                if "screen_height" not in payload:
                    errors.append("UI spec JSON missing screen_height")
                elif not isinstance(payload["screen_height"], int) or isinstance(payload["screen_height"], bool):
                    errors.append("UI spec JSON screen_height must be an integer")
                elif payload["screen_height"] <= 0:
                    errors.append("UI spec JSON screen_height must be positive")
                if "components" not in payload:
                    errors.append("UI spec JSON missing components")
                elif not isinstance(payload.get("components"), list):
                    errors.append("UI spec JSON components must be a list")
                else:
                    for component in payload["components"]:
                        if not isinstance(component, dict):
                            errors.append("UI spec JSON component entries must be objects")
                            break
                        missing = [field for field in ("id", "type") if field not in component]
                        if missing:
                            errors.append(f"UI spec JSON component missing required field: {', '.join(missing)}")
                            break
                        fills = component.get("fills") or []
                        if not isinstance(fills, list):
                            errors.append("UI spec JSON component fills must be a list")
                            break
    elif asset.kind == "chart-spec":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            errors.append(f"Chart spec JSON parse error: {exc}")
        else:
            if not isinstance(payload, dict):
                errors.append("Chart spec JSON must be an object")
            else:
                if "title" in payload and not isinstance(payload["title"], str):
                    errors.append("Chart spec JSON title must be a string")
                elif isinstance(payload.get("title"), str) and not payload["title"].strip():
                    errors.append("Chart spec JSON title must not be blank")
                if "chart_type" not in payload:
                    errors.append("Chart spec JSON missing chart_type")
                elif str(payload["chart_type"]).strip().lower() not in {"bar", "line", "scatter"}:
                    errors.append("Chart spec JSON chart_type must be one of: bar, line, scatter")
                if "x_label" not in payload:
                    errors.append("Chart spec JSON missing x_label")
                elif not isinstance(payload["x_label"], str):
                    errors.append("Chart spec JSON x_label must be a string")
                elif not payload["x_label"].strip():
                    errors.append("Chart spec JSON x_label must not be blank")
                if "y_label" not in payload:
                    errors.append("Chart spec JSON missing y_label")
                elif not isinstance(payload["y_label"], str):
                    errors.append("Chart spec JSON y_label must be a string")
                elif not payload["y_label"].strip():
                    errors.append("Chart spec JSON y_label must not be blank")
                if "series" not in payload:
                    errors.append("Chart spec JSON missing series")
                elif not isinstance(payload.get("series"), list):
                    errors.append("Chart spec JSON series must be a list")
                elif not payload["series"]:
                    errors.append("Chart spec series must not be empty")
                else:
                    for series in payload["series"]:
                        if not isinstance(series, dict):
                            errors.append("Chart spec series entries must be objects")
                            break
                        if not isinstance(series.get("name"), str) or not series["name"].strip():
                            errors.append("Chart spec series entries must include name")
                            break
                        if not isinstance(series.get("x"), list) or not isinstance(series.get("y"), list):
                            errors.append("Chart spec series x/y values must be lists")
                            break
                        if not series["x"] or not series["y"]:
                            errors.append("Chart spec series x/y values must not be empty")
                            break
                        if len(series["x"]) != len(series["y"]):
                            errors.append("Chart spec series x/y values must have matching lengths")
                            break
                        if any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in series["y"]):
                            errors.append("Chart spec series x/y values must be numeric")
                            break
                        if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in series["y"]):
                            errors.append("Chart spec series x/y values must be finite numbers")
                            break
                        if str(payload["chart_type"]).strip().lower() == "bar":
                            if any(not isinstance(value, (int, float, str)) or isinstance(value, bool) or (isinstance(value, str) and not value.strip()) for value in series["x"]):
                                errors.append("Chart spec bar-series x values must be numeric or non-empty strings")
                                break
                            if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in series["x"]):
                                errors.append("Chart spec series x/y values must be finite numbers")
                                break
                        elif any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in series["x"]):
                            errors.append("Chart spec series x/y values must be numeric")
                            break
                        elif any(isinstance(value, (int, float)) and not math.isfinite(value) for value in series["x"]):
                            errors.append("Chart spec series x/y values must be finite numbers")
                            break
    elif asset.kind == "figure":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            errors.append(f"Figure JSON parse error: {exc}")
        else:
            if not isinstance(payload, dict):
                errors.append("Figure JSON must be an object")
            else:
                if "title" in payload and not isinstance(payload["title"], str):
                    errors.append("Figure JSON title must be a string")
                elif isinstance(payload.get("title"), str) and not payload["title"].strip():
                    errors.append("Figure JSON title must not be blank")
                if "panels" not in payload:
                    errors.append("Figure JSON missing panels")
                elif not isinstance(payload.get("panels"), list):
                    errors.append("Figure JSON panels must be a list")
                elif not payload["panels"]:
                    errors.append("Figure JSON panels must not be empty")
                else:
                    for panel in payload["panels"]:
                        if not isinstance(panel, dict):
                            errors.append("Figure JSON panel entries must be objects")
                            break
                        if "label" in panel and not isinstance(panel["label"], str):
                            errors.append("Figure JSON panel label must be a string")
                            break
                        if isinstance(panel.get("label"), str) and not panel["label"].strip():
                            errors.append("Figure JSON panel label must not be blank")
                            break
                        if not panel.get("asset_id"):
                            errors.append("Figure JSON panels must include asset_id")
                            break
                        if not isinstance(panel.get("asset_id"), str):
                            errors.append("Figure JSON panel asset_id must be a string")
                            break
                        if not panel["asset_id"].strip():
                            errors.append("Figure JSON panel asset_id must not be blank")
                            break
                        panel_asset_path = Path(panel["asset_id"])
                        if len(panel_asset_path.parts) != 1 or panel["asset_id"] != panel_asset_path.name or panel_asset_path.parts[0] in {"", ".", ".."}:
                            errors.append("Figure JSON panel asset_id must be a safe asset identifier")
                            break
                        if not (assets_root / panel["asset_id"] / "meta.json").exists():
                            errors.append("Figure JSON panel asset_id must reference an existing asset")
                            break

    return {
        "status": "pass" if not errors else "fail",
        "errors": errors,
    }
