from __future__ import annotations

import json
from pathlib import Path

from graphics_mcp.server import export_ui_code_bundle, export_ui_mockup, generate_design_tokens, generate_ui_spec


def test_export_ui_mockup_writes_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    exported = export_ui_mockup(created["asset_id"], output_name="settings-panel")
    exported_text = Path(exported["file_path"]).read_text(encoding="utf-8")

    assert exported["format"] == "svg"
    assert "Preferences" in exported_text


def test_export_ui_code_bundle_writes_static_files(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    bundle = export_ui_code_bundle(created["asset_id"], output_name="settings-panel")
    bundle_dir = Path(bundle["bundle_dir"])

    assert (bundle_dir / "index.html").exists()
    assert (bundle_dir / "styles.css").exists()
    assert (bundle_dir / "tokens.json").exists()
    manifest = json.loads((bundle_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["asset_id"] == created["asset_id"]



def test_export_ui_mockup_rebuilds_from_updated_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    source_path = Path(created["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["components"][0]["text"] = "Updated preferences"
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    exported = export_ui_mockup(created["asset_id"], output_name="settings-panel")
    exported_text = Path(exported["file_path"]).read_text(encoding="utf-8")

    assert "Updated preferences" in exported_text
    assert "Preferences" not in exported_text



def test_export_ui_mockup_updates_preview_from_updated_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    source_path = Path(created["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["components"][0]["text"] = "Updated preferences"
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    export_ui_mockup(created["asset_id"], output_name="settings-panel")
    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")

    assert "Updated preferences" in preview_text
    assert "Preferences" not in preview_text



def test_export_ui_code_bundle_rebuilds_tokens_from_updated_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    source_path = Path(created["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["components"][0]["fills"] = ["#ff0000"]
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    bundle = export_ui_code_bundle(created["asset_id"], output_name="settings-panel")
    bundle_dir = Path(bundle["bundle_dir"])
    tokens = json.loads((bundle_dir / "tokens.json").read_text(encoding="utf-8"))

    assert tokens["colors"]["color-1"] == "#ff0000"
    assert tokens["colors"]["color-1"] != "#111827"



def test_export_ui_code_bundle_sanitizes_output_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    bundle = export_ui_code_bundle(created["asset_id"], output_name="../../escape/bundle-name")
    bundle_dir = Path(bundle["bundle_dir"])

    assert bundle_dir.parent.name == "export"
    assert ".." not in bundle_dir.parts



def test_export_ui_mockup_rejects_malformed_source_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    Path(created["source_path"]).write_text("{not valid json", encoding="utf-8")

    try:
        export_ui_mockup(created["asset_id"], output_name="settings-panel")
    except ValueError as exc:
        assert "Invalid UI spec source JSON" in str(exc)
    else:
        raise AssertionError("Expected ValueError for malformed UI spec source JSON")



def test_export_ui_mockup_rejects_non_object_source_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    Path(created["source_path"]).write_text("[]", encoding="utf-8")

    try:
        export_ui_mockup(created["asset_id"], output_name="settings-panel")
    except ValueError as exc:
        assert "UI spec source JSON must be an object" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-object UI spec source JSON")



def test_export_ui_code_bundle_matches_generate_design_tokens_output(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_ui_spec(
        name="settings-panel",
        title="Settings Panel",
        screen_width=400,
        screen_height=280,
        components=[
            {
                "id": "heading",
                "type": "text",
                "name": "Heading",
                "x": 24,
                "y": 24,
                "width": 180,
                "height": 32,
                "text": "Preferences",
                "fills": ["#111827"],
            }
        ],
    )

    source_path = Path(created["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["components"][0]["fills"] = [{"color": {"r": 0.1, "g": 0.2, "b": 0.3, "a": 0.5}}]
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    tokens = generate_design_tokens(created["asset_id"])
    bundle = export_ui_code_bundle(created["asset_id"], output_name="settings-panel")
    bundle_dir = Path(bundle["bundle_dir"])
    bundle_tokens = json.loads((bundle_dir / "tokens.json").read_text(encoding="utf-8"))

    assert bundle_tokens == tokens
