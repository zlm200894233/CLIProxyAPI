import sys
from pathlib import Path

import pytest

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from graphics_mcp.server import (
    create_graphic_asset,
    export_graphic_asset,
    generate_mermaid_diagram,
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


def test_save_graphic_asset_keeps_non_svg_preview_exportable_without_manual_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    source_text = Path(created["source_path"]).read_text(encoding="utf-8")
    preview_path = Path(created["preview_path"])
    preview_path.unlink()

    save_graphic_asset(created["asset_id"], source_text)
    exported = export_graphic_asset(created["asset_id"], format="svg", output_name="request-flow")

    assert preview_path.exists()
    assert Path(exported["file_path"]).exists()
    assert "Client" in Path(exported["file_path"]).read_text(encoding="utf-8")


def test_export_graphic_asset_renders_missing_mermaid_preview_from_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    preview_path = Path(created["preview_path"])
    preview_path.unlink()

    exported = export_graphic_asset(created["asset_id"], format="svg", output_name="request-flow")
    exported_text = Path(exported["file_path"]).read_text(encoding="utf-8")

    assert Path(exported["file_path"]).exists()
    assert "<svg" in exported_text
    assert "Client" in exported_text


def test_validate_graphic_asset_rejects_invalid_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("broken-badge", "svg", "svg")
    save_graphic_asset(created["asset_id"], "<svg><g></svg>")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert "XML parse error" in result["errors"][0]
