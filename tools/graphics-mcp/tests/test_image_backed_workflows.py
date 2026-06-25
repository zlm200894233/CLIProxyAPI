import sys
from pathlib import Path
from unittest.mock import patch

import pytest

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from graphics_mcp.adapters.cliproxy_image import ImageToolError
from graphics_mcp.server import (
    export_ui_mockup,
    generate_svg_icon,
    generate_svg_illustration,
    generate_svg_logo,
    generate_ui_spec,
    load_graphic_asset,
)


def test_export_ui_mockup_clears_stale_mockup_linkage_on_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    ui_asset = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[{"id": "heading", "type": "text", "name": "Heading", "x": 24, "y": 24, "width": 180, "height": 32, "text": "Preferences", "fills": ["#111827"]}],
    )

    draft_png = tmp_path / "generated-images" / "mockup-draft.png"
    draft_png.parent.mkdir(parents=True, exist_ok=True)
    draft_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)

    with patch(
        "graphics_mcp.adapters.ui_mockup.generate_visual_draft",
        return_value={"file_path": str(draft_png), "model": "gpt-image-2", "size": "1024x1024"},
    ):
        exported = export_ui_mockup(ui_asset["asset_id"], output_name="settings-panel")

    assert Path(exported["file_path"]).is_file()
    mockup_svg = Path(exported["file_path"]).read_text(encoding="utf-8")
    assert "data:image/png;base64," in mockup_svg

    source_asset = load_graphic_asset(ui_asset["asset_id"])
    mockup_asset_id = source_asset["metadata"]["mockup_asset_id"]
    assert mockup_asset_id
    assert mockup_asset_id != source_asset["asset_id"]
    mockup_asset = load_graphic_asset(mockup_asset_id)
    assert mockup_asset["metadata"]["image_backend"] == "cliproxy-image2"
    assert mockup_asset["metadata"]["source_asset_id"] == source_asset["asset_id"]
    assert mockup_asset["metadata"]["source_raster_path"].endswith("mockup-draft.png")
    assert mockup_asset["metadata"]["source_image_model"] == "gpt-image-2"

    with patch("graphics_mcp.adapters.ui_mockup.generate_visual_draft", side_effect=ImageToolError("offline")):
        fallback_export = export_ui_mockup(ui_asset["asset_id"], output_name="settings-panel-fallback")

    assert Path(fallback_export["file_path"]).is_file()
    fallback_source_asset = load_graphic_asset(ui_asset["asset_id"])
    assert "mockup_asset_id" not in fallback_source_asset["metadata"]
    assert "rendered_asset_id" not in fallback_source_asset["metadata"]
    assert fallback_source_asset["metadata"]["preview_svg"]


def test_export_ui_mockup_falls_back_when_image_backed_branch_hits_missing_raster(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    ui_asset = generate_ui_spec(
        name="profile-card",
        title="Profile Card",
        screen_width=360,
        screen_height=240,
        components=[{"id": "avatar", "type": "shape", "name": "Avatar", "x": 24, "y": 24, "width": 72, "height": 72, "fills": ["#dbeafe"]}],
    )

    missing_draft = tmp_path / "generated-images" / "missing-draft.png"

    with patch(
        "graphics_mcp.adapters.ui_mockup.generate_visual_draft",
        return_value={"file_path": str(missing_draft), "model": "gpt-image-2", "size": "1024x1024"},
    ):
        exported = export_ui_mockup(ui_asset["asset_id"], output_name="profile-card")

    assert Path(exported["file_path"]).is_file()
    fallback_svg = Path(exported["file_path"]).read_text(encoding="utf-8")
    assert fallback_svg.startswith("<svg")
    assert "data:image/png;base64," not in fallback_svg

    source_asset = load_graphic_asset(ui_asset["asset_id"])
    assert "mockup_asset_id" not in source_asset["metadata"]
    assert "rendered_asset_id" not in source_asset["metadata"]
    assert "<svg" in source_asset["metadata"]["preview_svg"]


def test_export_ui_mockup_propagates_internal_errors_from_image_backed_branch(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    ui_asset = generate_ui_spec(
        name="error-panel",
        title="Error Panel",
        screen_width=320,
        screen_height=200,
        components=[{"id": "message", "type": "text", "name": "Message", "x": 20, "y": 20, "width": 200, "height": 24, "text": "Hello", "fills": ["#0f172a"]}],
    )

    draft_png = tmp_path / "generated-images" / "error-draft.png"
    draft_png.parent.mkdir(parents=True, exist_ok=True)
    draft_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"3" * 32)

    with patch(
        "graphics_mcp.adapters.ui_mockup.generate_visual_draft",
        return_value={"file_path": str(draft_png), "model": "gpt-image-2", "size": "1024x1024"},
    ), patch(
        "graphics_mcp.adapters.ui_mockup._save_image_backed_mockup_asset",
        side_effect=RuntimeError("unexpected internal bug"),
    ):
        with pytest.raises(RuntimeError, match="unexpected internal bug"):
            export_ui_mockup(ui_asset["asset_id"], output_name="error-panel")


def test_generate_svg_icon_uses_cliproxy_draft_and_persists_svg_asset(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    draft_png = tmp_path / "generated-images" / "icon-draft.png"
    draft_png.parent.mkdir(parents=True, exist_ok=True)
    draft_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)

    with patch(
        "graphics_mcp.adapters.vector_svg.generate_visual_draft",
        return_value={"file_path": str(draft_png), "model": "gpt-image-2", "size": "1024x1024"},
    ):
        created = generate_svg_icon(name="agent-icon", label="AI")

    source_text = Path(created["source_path"]).read_text(encoding="utf-8")
    assert created["kind"] == "svg"
    assert "data:image/png;base64," in source_text
    assert 'width="256"' in source_text
    assert 'height="256"' in source_text
    assert created["metadata"]["image_backend"] == "cliproxy-image2"
    assert created["metadata"]["source_raster_path"].endswith("icon-draft.png")


def test_generate_svg_logo_image_backed_uses_logo_geometry_and_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    draft_png = tmp_path / "generated-images" / "logo-draft.png"
    draft_png.parent.mkdir(parents=True, exist_ok=True)
    draft_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"1" * 32)

    with patch(
        "graphics_mcp.adapters.vector_svg.generate_visual_draft",
        return_value={"file_path": str(draft_png), "model": "gpt-image-2", "size": "1024x1024"},
    ):
        created = generate_svg_logo(name="brand-logo", wordmark="Acme", primary_color="#112233", accent_color="#445566")

    source_text = Path(created["source_path"]).read_text(encoding="utf-8")
    assert created["kind"] == "svg"
    assert created["metadata"]["design_intent"] == "logo"
    assert created["metadata"]["wordmark"] == "Acme"
    assert created["metadata"]["primary_color"] == "#112233"
    assert created["metadata"]["accent_color"] == "#445566"
    assert created["metadata"]["source_image_model"] == "gpt-image-2"
    assert created["metadata"]["source_image_size"] == "1024x1024"
    assert 'width="512"' in source_text
    assert 'height="192"' in source_text
    assert 'viewBox="0 0 512 192"' in source_text
    assert '<image href="data:image/png;base64,' in source_text


def test_generate_svg_illustration_image_backed_uses_illustration_geometry_and_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    draft_png = tmp_path / "generated-images" / "illustration-draft.png"
    draft_png.parent.mkdir(parents=True, exist_ok=True)
    draft_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"2" * 32)

    with patch(
        "graphics_mcp.adapters.vector_svg.generate_visual_draft",
        return_value={"file_path": str(draft_png), "model": "gpt-image-2", "size": "1024x1024"},
    ):
        created = generate_svg_illustration(name="hero-illustration", title="Navigation", subtitle="Image backed")

    source_text = Path(created["source_path"]).read_text(encoding="utf-8")
    assert created["kind"] == "svg"
    assert created["metadata"]["design_intent"] == "illustration"
    assert created["metadata"]["title"] == "Navigation"
    assert created["metadata"]["subtitle"] == "Image backed"
    assert created["metadata"]["primary_color"] == "#111827"
    assert created["metadata"]["accent_color"] == "#60a5fa"
    assert created["metadata"]["source_image_model"] == "gpt-image-2"
    assert created["metadata"]["source_image_size"] == "1024x1024"
    assert 'width="960"' in source_text
    assert 'height="540"' in source_text
    assert 'viewBox="0 0 960 540"' in source_text
    assert '<image href="data:image/png;base64,' in source_text
