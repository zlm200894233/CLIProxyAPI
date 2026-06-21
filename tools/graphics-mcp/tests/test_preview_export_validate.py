import sys
from pathlib import Path

import pytest

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from graphics_mcp.server import (
    create_graphic_asset,
    export_graphic_asset,
    preview_graphic_asset,
    save_graphic_asset,
    validate_graphic_asset,
)


def test_preview_graphic_asset_copies_svg_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("status-badge", "svg", "svg")
    save_graphic_asset(
        created["asset_id"],
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><circle cx='8' cy='8' r='7'/></svg>",
    )

    preview = preview_graphic_asset(created["asset_id"])
    preview_text = Path(preview["preview_path"]).read_text(encoding="utf-8")
    assert "<circle" in preview_text


def test_export_graphic_asset_writes_requested_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("status-badge", "svg", "svg")
    save_graphic_asset(
        created["asset_id"],
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect width='16' height='16'/></svg>",
    )
    preview_graphic_asset(created["asset_id"])

    exported = export_graphic_asset(created["asset_id"], format="svg", output_name="status-badge")
    assert Path(exported["file_path"]).exists()
    assert exported["file_path"].endswith("status-badge.svg")


def test_export_graphic_asset_rejects_non_svg_without_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("flowchart", "mermaid", "mmd")
    save_graphic_asset(created["asset_id"], "flowchart TD\n  A-->B")

    with pytest.raises(ValueError, match="does not include an SVG preview for export"):
        export_graphic_asset(created["asset_id"], format="svg", output_name="flowchart")


def test_validate_graphic_asset_rejects_invalid_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("broken-badge", "svg", "svg")
    save_graphic_asset(created["asset_id"], "<svg><g></svg>")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert "XML parse error" in result["errors"][0]
