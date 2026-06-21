from pathlib import Path

from graphics_mcp.preview_svg import render_svg_preview, validate_svg_preview
from graphics_mcp.server import (
    create_graphic_asset,
    export_graphic_asset,
    load_graphic_asset,
    preview_graphic_asset,
    save_graphic_asset,
    validate_graphic_asset,
)


def test_svg_preview_helper_preserves_valid_svg_markup():
    svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><rect width='10' height='10'/></svg>"

    preview = render_svg_preview(svg)

    assert preview.startswith("<svg")
    assert "viewBox='0 0 10 10'" in preview
    assert validate_svg_preview(preview) is True


def test_preview_export_validate_tools_handle_svg_and_generic_assets(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    svg_asset = create_graphic_asset(name="router-hub", kind="svg", source_format="svg")
    save_graphic_asset(
        asset_id=svg_asset["asset_id"],
        source_text="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><circle cx='5' cy='5' r='4'/></svg>",
    )

    svg_preview = preview_graphic_asset(svg_asset["asset_id"])
    assert Path(svg_preview["preview_path"]).read_text(encoding="utf-8").startswith("<svg")
    assert validate_graphic_asset(svg_asset["asset_id"]) ["valid"] is True

    svg_export = export_graphic_asset(svg_asset["asset_id"], export_format="svg")
    assert Path(svg_export["exports"][-1]).read_text(encoding="utf-8").startswith("<svg")

    generic_asset = create_graphic_asset(name="diagram-notes", kind="diagram", source_format="txt")
    save_graphic_asset(asset_id=generic_asset["asset_id"], source_text="plain diagram notes")

    generic_preview = preview_graphic_asset(generic_asset["asset_id"])
    assert Path(generic_preview["preview_path"]).read_text(encoding="utf-8") == "plain diagram notes"
    assert validate_graphic_asset(generic_asset["asset_id"]) ["valid"] is True

    generic_export = export_graphic_asset(generic_asset["asset_id"], export_format="txt")
    assert Path(generic_export["exports"][-1]).read_text(encoding="utf-8") == "plain diagram notes"

    loaded = load_graphic_asset(generic_asset["asset_id"])
    assert loaded["exports"][-1].endswith("export/main.txt")
