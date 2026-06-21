from __future__ import annotations

from typing import Any

from mcp.server import FastMCP

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.config import get_settings
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import export_asset, render_preview, validate_asset

mcp = FastMCP("graphics-mcp")


def get_store() -> AssetStore:
    return AssetStore(get_settings().assets_root)


def _asset_payload(asset: GraphicAsset) -> dict[str, Any]:
    payload = asset.to_dict()
    assets_root = get_settings().assets_root
    payload["source_path"] = (assets_root / asset.asset_id / payload["source_path"]).resolve().as_posix()
    payload["preview_path"] = (assets_root / asset.asset_id / payload["preview_path"]).resolve().as_posix()
    payload["exports"] = [
        (assets_root / asset.asset_id / export_path).resolve().as_posix()
        for export_path in payload.get("exports", [])
    ]
    return payload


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
    preview_path = render_preview(asset)
    return {
        "asset_id": asset.asset_id,
        "preview_path": str(preview_path),
    }


@mcp.tool()
def export_graphic_asset(asset_id: str, format: str, output_name: str | None = None) -> dict[str, Any]:
    store = get_store()
    asset = store.load_asset(asset_id)
    export_path = export_asset(asset, format=format, output_name=output_name)

    relative_export_path = f"export/{export_path.name}"
    if relative_export_path not in asset.exports:
        asset.exports.append(relative_export_path)
    store.save_asset(asset)

    return {
        "asset_id": asset.asset_id,
        "file_path": str(export_path),
        "format": format,
    }


@mcp.tool()
def validate_graphic_asset(asset_id: str) -> dict[str, Any]:
    asset = get_store().load_asset(asset_id)
    result = validate_asset(asset)
    return {
        "asset_id": asset.asset_id,
        **result,
    }
