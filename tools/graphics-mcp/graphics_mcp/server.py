from __future__ import annotations

from typing import Any

from mcp.server import FastMCP

from mcp.server import FastMCP

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.config import get_settings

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
