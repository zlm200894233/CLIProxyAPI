from __future__ import annotations

import base64
import json
from html import escape as escape_xml
from pathlib import Path
from typing import Any

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import _safe_name, export_asset, render_preview
from graphics_mcp.science_models import FigureSpec


def _compose_preview(store: AssetStore, title: str, panels: list[dict[str, Any]]) -> str:
    panel_items: list[str] = []
    label_items: list[str] = []
    panel_spacing = 220
    preview_width = 960
    preview_height = max(540, len(panels) * panel_spacing + 40)
    for index, panel in enumerate(panels):
        if not isinstance(panel, dict):
            continue
        label_items.append(
            f'<text x="40" y="{84 + index * panel_spacing}" font-size="28" fill="#111827">{escape_xml(str(panel.get("label", "")))}</text>'
        )
        panel_asset_id = panel.get("asset_id")
        if not panel_asset_id:
            continue
        panel_asset = store.load_asset(str(panel_asset_id))
        panel_preview_path = render_preview(panel_asset)
        panel_svg = panel_preview_path.read_text(encoding="utf-8")
        panel_svg_uri = base64.b64encode(panel_svg.encode("utf-8")).decode("ascii")
        panel_items.append(
            f'<image href="data:image/svg+xml;base64,{panel_svg_uri}" x="120" y="{40 + index * panel_spacing}" width="780" height="180" preserveAspectRatio="xMidYMid meet" />'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{preview_width}" height="{preview_height}" viewBox="0 0 {preview_width} {preview_height}">'
        f'<rect width="{preview_width}" height="{preview_height}" fill="#ffffff" />'
        f'<text x="40" y="40" font-size="32" fill="#111827">{escape_xml(title)}</text>'
        f"{''.join(label_items)}{''.join(panel_items)}"
        "</svg>"
    )


def compose_multi_panel_figure_asset(
    store: AssetStore,
    *,
    name: str,
    title: str,
    panels: list[dict[str, Any]],
) -> GraphicAsset:
    if not isinstance(title, str):
        raise ValueError("Figure title must be a string")
    if not title.strip():
        raise ValueError("Figure title must not be blank")
    if not panels:
        raise ValueError("Figure panels must not be empty")
    for panel in panels:
        if not isinstance(panel, dict):
            raise ValueError("Figure panel entries must be objects")
        if not panel.get("asset_id"):
            raise ValueError("Figure panels must include asset_id")
        if not isinstance(panel.get("asset_id"), str):
            raise ValueError("Figure panel asset_id must be a string")
        if "label" in panel and not isinstance(panel["label"], str):
            raise ValueError("Figure panel label must be a string")
        if isinstance(panel.get("label"), str) and not panel["label"].strip():
            raise ValueError("Figure panel label must not be blank")
        if not panel["asset_id"].strip():
            raise ValueError("Figure panel asset_id must not be blank")
        panel_asset_path = Path(panel["asset_id"])
        if len(panel_asset_path.parts) != 1 or panel["asset_id"] != panel_asset_path.name or panel_asset_path.parts[0] in {"", ".", ".."}:
            raise ValueError("Figure panel asset_id must be a safe asset identifier")
        if not (store.assets_root / panel["asset_id"] / "meta.json").exists():
            raise ValueError("Figure panel asset_id must reference an existing asset")

    spec = FigureSpec(title=title, panels=panels)
    asset = store.create_asset(name=name, kind="figure", source_format="figure.json")
    asset.metadata.update(
        {
            "design_intent": "scientific-figure",
            "title": title,
            "toolchain": "scientific-figure",
            "preview_svg": _compose_preview(store, title, panels),
        }
    )
    store.save_asset(asset)
    asset = store.save_source_text(asset.asset_id, json.dumps(spec.to_dict(), ensure_ascii=False, indent=2) + "\n")
    render_preview(asset)
    return store.load_asset(asset.asset_id)


def generate_figure_caption_for_asset(store: AssetStore, *, asset_id: str, focus: str) -> dict[str, str]:
    asset = store.load_asset(asset_id)
    source_text = asset.source_file(store.assets_root).read_text(encoding="utf-8")
    try:
        payload = json.loads(source_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid figure source JSON for asset {asset_id}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Figure source JSON must be an object for asset {asset_id}")
    if "title" in payload and not isinstance(payload["title"], str):
        raise ValueError(f"Figure source JSON title must be a string for asset {asset_id}")
    if isinstance(payload.get("title"), str) and not payload["title"].strip():
        raise ValueError(f"Figure source JSON title must not be blank for asset {asset_id}")
    if not isinstance(payload.get("panels"), list):
        raise ValueError(f"Figure source JSON panels must be a list for asset {asset_id}")
    if not payload["panels"]:
        raise ValueError(f"Figure source JSON panels must not be empty for asset {asset_id}")
    for panel in payload["panels"]:
        if not isinstance(panel, dict):
            raise ValueError(f"Figure source JSON panel entries must be objects for asset {asset_id}")
        if not panel.get("asset_id"):
            raise ValueError(f"Figure source JSON panels must include asset_id for asset {asset_id}")
        if not isinstance(panel.get("asset_id"), str):
            raise ValueError(f"Figure source JSON panel asset_id must be a string for asset {asset_id}")
        if "label" in panel and not isinstance(panel["label"], str):
            raise ValueError(f"Figure source JSON panel label must be a string for asset {asset_id}")
        if isinstance(panel.get("label"), str) and not panel["label"].strip():
            raise ValueError(f"Figure source JSON panel label must not be blank for asset {asset_id}")
        if not panel["asset_id"].strip():
            raise ValueError(f"Figure source JSON panel asset_id must not be blank for asset {asset_id}")
        panel_asset_path = Path(panel["asset_id"])
        if len(panel_asset_path.parts) != 1 or panel["asset_id"] != panel_asset_path.name or panel_asset_path.parts[0] in {"", ".", ".."}:
            raise ValueError(f"Figure source JSON panel asset_id must be a safe asset identifier for asset {asset_id}")
        if not (store.assets_root / panel["asset_id"] / "meta.json").exists():
            raise ValueError(f"Figure source JSON panel asset_id must reference an existing asset for asset {asset_id}")
    title = str(payload.get("title", asset.asset_id))
    caption = f"{title} summarizes the figure panels with emphasis on {focus}."
    return {"asset_id": asset.asset_id, "caption": caption}


def export_publication_package_asset(
    store: AssetStore,
    *,
    asset_id: str,
    output_name: str | None = None,
) -> Path:
    asset = store.load_asset(asset_id)
    package_name = _safe_name(output_name or str(asset.metadata.get("name", asset.asset_id)))
    package_dir = store.assets_root / asset.asset_id / "export" / f"{package_name}.package"
    package_dir.mkdir(parents=True, exist_ok=True)

    source_text = asset.source_file(store.assets_root).read_text(encoding="utf-8")
    try:
        payload = json.loads(source_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid figure source JSON for asset {asset_id}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Figure source JSON must be an object for asset {asset_id}")

    asset.metadata["preview_svg"] = _compose_preview(store, str(payload.get("title", asset.asset_id)), payload["panels"])
    store.save_asset(asset)
    figure_svg_path = render_preview(asset)
    caption = generate_figure_caption_for_asset(store, asset_id=asset_id, focus="publication summary")
    metadata = {
        "asset_id": asset.asset_id,
        "title": payload.get("title", asset.asset_id),
        "package_name": package_name,
        "source_format": asset.source_format,
    }

    (package_dir / "figure.svg").write_text(figure_svg_path.read_text(encoding="utf-8"), encoding="utf-8")
    (package_dir / "caption.md").write_text(caption["caption"] + "\n", encoding="utf-8")
    (package_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return package_dir
