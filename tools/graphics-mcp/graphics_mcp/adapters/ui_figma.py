from __future__ import annotations

import json
from html import escape as escape_xml
from pathlib import Path
from typing import Any

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import render_preview
from graphics_mcp.ui_models import DesignTokenSet, UIComponent, UIScreenSpec


def _extract_color(fill: Any) -> str:
    if isinstance(fill, str):
        return fill
    if not isinstance(fill, dict):
        return "#000000"

    color = fill.get("color", "#000000")
    if isinstance(color, str):
        return color
    if not isinstance(color, dict):
        return "#000000"

    try:
        red = max(0, min(255, int(float(color.get("r", 0)) * 255)))
        green = max(0, min(255, int(float(color.get("g", 0)) * 255)))
        blue = max(0, min(255, int(float(color.get("b", 0)) * 255)))
        alpha = color.get("a", 1)
        alpha_value = 1.0 if alpha is None else float(alpha)
    except (TypeError, ValueError):
        return "#000000"

    if alpha_value >= 1:
        return f"#{red:02x}{green:02x}{blue:02x}"
    return f"rgba({red}, {green}, {blue}, {alpha_value:g})"


def _normalize_text_node(node: dict[str, Any]) -> UIComponent:
    box = node.get("absoluteBoundingBox")
    if not isinstance(box, dict):
        raise ValueError(f"Figma text node {node.get('id', '<unknown>')} is missing absoluteBoundingBox")
    fills = node.get("fills") or []
    return UIComponent(
        id=str(node["id"]),
        type="text",
        name=str(node.get("name", node["id"])),
        x=int(box["x"]),
        y=int(box["y"]),
        width=int(box["width"]),
        height=int(box["height"]),
        text=str(node.get("characters", "")),
        fills=[_extract_color(fill) for fill in fills],
    )


def _collect_text_nodes(node: dict[str, Any]) -> list[UIComponent]:
    components: list[UIComponent] = []
    if node.get("type") == "TEXT":
        components.append(_normalize_text_node(node))
    for child in node.get("children", []) or []:
        if isinstance(child, dict):
            components.extend(_collect_text_nodes(child))
    return components


def _build_ui_preview(spec: UIScreenSpec) -> str:
    items = [
        f'<rect x="0" y="0" width="{spec.screen_width}" height="{spec.screen_height}" rx="24" fill="#ffffff" stroke="#cbd5e1" stroke-width="2" />'
    ]
    for component in spec.components:
        fill = escape_xml(component.fills[0]) if component.fills else "#111827"
        items.append(
            f'<text x="{component.x}" y="{component.y + 24}" font-family="Inter, Arial, sans-serif" font-size="20" fill="{fill}">{escape_xml(component.text)}</text>'
        )
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{spec.screen_width}" height="{spec.screen_height}" viewBox="0 0 {spec.screen_width} {spec.screen_height}">{"".join(items)}</svg>'


def _normalize_component(component: dict[str, Any]) -> UIComponent:
    if not isinstance(component, dict):
        raise ValueError("UI spec component must be a mapping")

    missing = [field for field in ("id", "type") if field not in component]
    if missing:
        raise ValueError(f"Malformed UI spec component missing required component field: {', '.join(missing)}")

    fills = component.get("fills") or []
    if not isinstance(fills, list):
        raise ValueError("Malformed UI spec component fills must be a list")

    component_id = str(component["id"])
    return UIComponent(
        id=component_id,
        type=str(component["type"]),
        name=str(component.get("name", component_id)),
        x=int(component.get("x", 0)),
        y=int(component.get("y", 0)),
        width=int(component.get("width", 0)),
        height=int(component.get("height", 0)),
        text=str(component.get("text", "")),
        fills=[_extract_color(fill) for fill in fills],
    )


def _save_ui_spec_asset(store: AssetStore, *, name: str, spec: UIScreenSpec, design_intent: str, toolchain: str) -> GraphicAsset:
    asset = store.create_asset(name=name, kind="ui-spec", source_format="ui-spec.json")
    asset.metadata.update(
        {
            "design_intent": design_intent,
            "title": spec.title,
            "toolchain": toolchain,
            "preview_svg": _build_ui_preview(spec),
        }
    )
    store.save_asset(asset)
    asset = store.save_source_text(asset.asset_id, json.dumps(spec.to_dict(), ensure_ascii=False, indent=2) + "\n")
    render_preview(asset)
    return store.load_asset(asset.asset_id)


def ingest_figma_context_asset(store: AssetStore, *, name: str, context_path: str) -> GraphicAsset:
    context_file = Path(context_path)
    try:
        payload = json.loads(context_file.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Figma context file not found: {context_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid Figma context JSON: {context_path}") from exc

    document = payload.get("document")
    if not isinstance(document, dict):
        raise ValueError("Figma context payload is missing a document object")

    box = document.get("absoluteBoundingBox")
    if not isinstance(box, dict):
        raise ValueError(f"Figma document {document.get('id', '<unknown>')} is missing absoluteBoundingBox")

    components = _collect_text_nodes(document)
    return generate_ui_spec_asset(
        store,
        name=name,
        title=str(document.get("name", name)),
        screen_width=int(box["width"]),
        screen_height=int(box["height"]),
        components=[
            {
                "id": component.id,
                "type": component.type,
                "name": component.name,
                "x": component.x,
                "y": component.y,
                "width": component.width,
                "height": component.height,
                "text": component.text,
                "fills": component.fills,
            }
            for component in components
        ],
    )


def generate_ui_spec_asset(
    store: AssetStore,
    *,
    name: str,
    title: str,
    screen_width: int,
    screen_height: int,
    components: list[dict[str, Any]],
) -> GraphicAsset:
    if not isinstance(title, str):
        raise ValueError("UI spec title must be a string")
    if not title.strip():
        raise ValueError("UI spec title must not be blank")
    if not isinstance(screen_width, int) or isinstance(screen_width, bool):
        raise ValueError("UI spec screen_width must be an integer")
    if screen_width <= 0:
        raise ValueError("UI spec screen_width must be positive")
    if not isinstance(screen_height, int) or isinstance(screen_height, bool):
        raise ValueError("UI spec screen_height must be an integer")
    if screen_height <= 0:
        raise ValueError("UI spec screen_height must be positive")

    spec = UIScreenSpec(
        title=title,
        screen_width=screen_width,
        screen_height=screen_height,
        components=[_normalize_component(component) for component in components],
    )
    return _save_ui_spec_asset(store, name=name, spec=spec, design_intent="ui-spec", toolchain="ui-spec-generator")


def generate_design_tokens_for_asset(store: AssetStore, *, asset_id: str) -> dict[str, Any]:
    asset = store.load_asset(asset_id)
    source_path = asset.source_file(store.assets_root)
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid UI spec source JSON for asset {asset_id}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"UI spec source JSON must be an object for asset {asset_id}")

    components = payload.get("components")
    if not isinstance(components, list):
        raise ValueError(f"Invalid UI spec source JSON for asset {asset_id}: components must be a list")

    colors: dict[str, str] = {}
    headline = ""
    for index, component in enumerate(components, start=1):
        if not isinstance(component, dict):
            raise ValueError(f"Invalid UI spec source JSON for asset {asset_id}: component {index} must be a mapping")
        fills = component.get("fills") or []
        if not isinstance(fills, list):
            raise ValueError(f"Invalid UI spec source JSON for asset {asset_id}: component {index} fills must be a list")
        if fills:
            colors[f"color-{index}"] = _extract_color(fills[0])
        if component.get("type") == "text" and not headline:
            headline = str(component.get("text", ""))
    tokens = DesignTokenSet(colors=colors, typography={"headline": headline}).to_dict()
    asset.metadata["design_tokens"] = tokens
    store.save_asset(asset)
    return tokens
