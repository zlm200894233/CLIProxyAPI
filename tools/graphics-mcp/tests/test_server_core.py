import json
from pathlib import Path

import pytest

from graphics_mcp.server import (
    create_graphic_asset,
    list_graphic_assets,
    load_graphic_asset,
    save_graphic_asset,
)


def test_core_tools_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset(
        name="router-hub",
        kind="svg",
        source_format="svg",
    )
    asset_id = created["asset_id"]

    save_graphic_asset(
        asset_id=asset_id,
        source_text="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'></svg>",
    )

    loaded = load_graphic_asset(asset_id)
    assert loaded["source_path"].endswith("source/main.svg")
    assert Path(loaded["source_path"]).read_text(encoding="utf-8").startswith("<svg")

    listed = list_graphic_assets()
    assert [item["asset_id"] for item in listed] == [asset_id]


def test_load_and_list_graphic_assets_reject_traversal_export_paths(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset(
        name="router-hub",
        kind="svg",
        source_format="svg",
    )
    asset_id = created["asset_id"]

    meta_path = tmp_path / "assets" / asset_id / "meta.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    data["exports"] = ["../outside.svg"]
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="Stored asset path"):
        load_graphic_asset(asset_id)

    with pytest.raises(ValueError, match="Stored asset path"):
        list_graphic_assets()
