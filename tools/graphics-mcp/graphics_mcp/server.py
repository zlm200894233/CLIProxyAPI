from __future__ import annotations

from typing import Any

from mcp.server import FastMCP

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.config import get_settings
from graphics_mcp.preview_svg import render_svg_preview, validate_svg_preview

mcp = FastMCP("graphics-mcp")


def get_store() -> AssetStore:
    return AssetStore(get_settings().assets_root)


def _asset_payload(asset: Any) -> dict[str, Any]:
    payload = asset.to_dict()
    assets_root = get_settings().assets_root
    payload["source_path"] = (assets_root / asset.asset_id / payload["source_path"]).resolve().as_posix()
    payload["preview_path"] = (assets_root / asset.asset_id / payload["preview_path"]).resolve().as_posix()
    payload["exports"] = [
        (assets_root / asset.asset_id / export_path).resolve().as_posix()
        for export_path in payload.get("exports", [])
    ]
    return payload


def _source_text(asset: Any) -> str:
    return asset.source_file(get_settings().assets_root).read_text(encoding="utf-8")


@mcp.tool()
def create_graphic_asset(name: str, kind: str, source_format: str) -> dict[str, Any]:
    asset = get_store().create_asset(name=name, kind=kind, source_format=source_format)
    return _asset_payload(asset)


@mcp.tool()
def save_graphic_asset(asset_id: str, source_text: str) -> dict[str, Any]:
    asset = get_store().save_source_text(asset_id=asset_id, source_text=source_text)
    return _asset_payload(asset)


@mcp.tool()
def load_graphic_asset(asset_id: str) -> dict[str, Any]:
    asset = get_store().load_asset(asset_id)
    return _asset_payload(asset)


@mcp.tool()
def list_graphic_assets() -> list[dict[str, Any]]:
    return [_asset_payload(asset) for asset in get_store().list_assets()]


@mcp.tool()
def preview_graphic_asset(asset_id: str) -> dict[str, Any]:
    store = get_store()
    asset = store.load_asset(asset_id)
    source_text = _source_text(asset)
    preview_text = render_svg_preview(source_text) if asset.source_format == "svg" else source_text
    preview_path = asset.preview_file(store.assets_root)
    preview_path.write_text(preview_text, encoding="utf-8")
    store.save_asset(asset)
    return _asset_payload(asset)


@mcp.tool()
def export_graphic_asset(asset_id: str, export_format: str) -> dict[str, Any]:
    store = get_store()
    asset = store.load_asset(asset_id)
    export_dir = store.assets_root / asset.asset_id / "export"
    export_dir.mkdir(parents=True, exist_ok=True)
    export_path = export_dir / f"main.{export_format}"
    export_path.write_text(_source_text(asset), encoding="utf-8")
    relative_export = f"export/main.{export_format}"
    if relative_export not in asset.exports:
        asset.exports.append(relative_export)
    store.save_asset(asset)
    return _asset_payload(asset)


@mcp.tool()
def validate_graphic_asset(asset_id: str) -> dict[str, Any]:
    store = get_store()
    asset = store.load_asset(asset_id)
    source_text = _source_text(asset)
    valid = True
    if asset.source_format == "svg":
        valid = validate_svg_preview(source_text)
    elif not source_text.strip():
        valid = False
    return {
        "asset_id": asset.asset_id,
        "valid": valid,
        "kind": asset.kind,
        "source_format": asset.source_format,
    }
