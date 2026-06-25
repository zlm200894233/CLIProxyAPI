from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from graphics_mcp.adapters.ui_figma import _build_ui_preview, _extract_color, generate_design_tokens_for_asset
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.server import generate_design_tokens, generate_ui_spec, ingest_figma_context, load_graphic_asset, validate_graphic_asset


def test_ingest_figma_context_creates_ui_spec_asset(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    context_path = tmp_path / "figma-card.json"
    context_path.write_text(
        json.dumps(
            {
                "document": {
                    "id": "screen-1",
                    "name": "Marketing Card",
                    "type": "FRAME",
                    "absoluteBoundingBox": {"x": 0, "y": 0, "width": 360, "height": 240},
                    "fills": [{"color": "#ffffff"}],
                    "children": [
                        {
                            "id": "title-1",
                            "name": "Headline",
                            "type": "TEXT",
                            "characters": "Ship faster",
                            "absoluteBoundingBox": {"x": 24, "y": 32, "width": 180, "height": 32},
                            "fills": [{"color": "#111827"}],
                        }
                    ],
                }
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    created = ingest_figma_context(name="marketing-card", context_path=str(context_path))
    source = Path(created["source_path"])
    preview = Path(created["preview_path"])
    payload = json.loads(source.read_text(encoding="utf-8"))

    assert created["kind"] == "ui-spec"
    assert created["source_format"] == "ui-spec.json"
    assert payload["title"] == "Marketing Card"
    assert payload["screen_width"] == 360
    assert payload["components"][0]["type"] == "text"
    assert payload["components"][0]["text"] == "Ship faster"
    assert preview.exists()


def test_ingest_figma_context_rejects_missing_file(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match="Figma context file not found"):
        ingest_figma_context(name="missing-card", context_path=str(tmp_path / "missing.json"))


def test_ingest_figma_context_rejects_malformed_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    context_path = tmp_path / "broken.json"
    context_path.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid Figma context JSON"):
        ingest_figma_context(name="broken-card", context_path=str(context_path))


def test_ingest_figma_context_rejects_missing_bounding_box(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    context_path = tmp_path / "missing-box.json"
    context_path.write_text(
        json.dumps(
            {
                "document": {
                    "id": "screen-1",
                    "name": "Broken Card",
                    "type": "FRAME",
                    "children": [
                        {
                            "id": "title-1",
                            "name": "Headline",
                            "type": "TEXT",
                            "characters": "Ship faster",
                            "fills": [{"color": "#111827"}],
                        }
                    ],
                }
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing absoluteBoundingBox"):
        ingest_figma_context(name="broken-card", context_path=str(context_path))


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        (
            {
                "document": {
                    "id": "screen-1",
                    "name": "   ",
                    "type": "FRAME",
                    "absoluteBoundingBox": {"x": 0, "y": 0, "width": 360, "height": 240},
                    "children": [],
                }
            },
            "UI spec title must not be blank",
        ),
        (
            {
                "document": {
                    "id": "screen-1",
                    "name": "Broken Card",
                    "type": "FRAME",
                    "absoluteBoundingBox": {"x": 0, "y": 0, "width": 0, "height": 240},
                    "children": [],
                }
            },
            "UI spec screen_width must be positive",
        ),
        (
            {
                "document": {
                    "id": "screen-1",
                    "name": "Broken Card",
                    "type": "FRAME",
                    "absoluteBoundingBox": {"x": 0, "y": 0, "width": 360, "height": 0},
                    "children": [],
                }
            },
            "UI spec screen_height must be positive",
        ),
    ],
)
def test_ingest_figma_context_rejects_invalid_ui_spec_values(tmp_path, monkeypatch, payload, match):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    context_path = tmp_path / "invalid-ui-spec.json"
    context_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match=match):
        ingest_figma_context(name="broken-card", context_path=str(context_path))


@pytest.mark.parametrize(
    ("components", "match"),
    [
        ([{"type": "text"}], "missing required component field"),
        ([{"id": "heading", "type": "text", "fills": "#111827"}], "component fills must be a list"),
    ],
)
def test_generate_ui_spec_rejects_malformed_components(tmp_path, monkeypatch, components, match):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match=match):
        generate_ui_spec(
            name="settings-panel",
            title="Settings Panel",
            screen_width=400,
            screen_height=280,
            components=components,
        )


def test_generate_ui_spec_rejects_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match="UI spec title must not be blank"):
        generate_ui_spec(
            name="settings-panel",
            title="   ",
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



def test_generate_ui_spec_rejects_non_positive_screen_width(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match="UI spec screen_width must be positive"):
        generate_ui_spec(
            name="settings-panel",
            title="Settings Panel",
            screen_width=0,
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



def test_generate_ui_spec_rejects_non_positive_screen_height(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match="UI spec screen_height must be positive"):
        generate_ui_spec(
            name="settings-panel",
            title="Settings Panel",
            screen_width=400,
            screen_height=0,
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



def test_generate_ui_spec_rejects_non_integer_screen_width(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match="UI spec screen_width must be an integer"):
        generate_ui_spec(
            name="settings-panel",
            title="Settings Panel",
            screen_width="400",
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



def test_generate_ui_spec_rejects_non_integer_screen_height(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match="UI spec screen_height must be an integer"):
        generate_ui_spec(
            name="settings-panel",
            title="Settings Panel",
            screen_width=400,
            screen_height="280",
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



def test_generate_design_tokens_for_asset_normalizes_saved_fill_values(tmp_path, monkeypatch):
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

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    payload["components"][0]["fills"] = [{"color": {"r": 0.1, "g": 0.2, "b": 0.3, "a": 0.5}}]
    Path(created["source_path"]).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    store = AssetStore(tmp_path / "assets")
    tokens = generate_design_tokens_for_asset(store, asset_id=created["asset_id"])

    assert tokens["colors"]["color-1"] == "rgba(25, 51, 76, 0.5)"


def test_extract_color_handles_malformed_values():
    assert _extract_color(42) == "#000000"
    assert _extract_color(None) == "#000000"
    assert _extract_color({"color": {"r": 1, "g": 0, "b": 0, "a": "maybe"}}) == "#000000"


def test_build_ui_preview_escapes_fill_strings():
    preview = _build_ui_preview(
        type("Spec", (), {"screen_width": 100, "screen_height": 100, "components": [type("Component", (), {"x": 10, "y": 10, "text": "Hello", "fills": ['red" onload="alert(1)']})()]})()
    )

    assert 'onload="alert(1)' not in preview
    assert 'fill="red&amp;quot; onload=&amp;quot;alert(1)"' in preview or 'fill="red&quot; onload=&quot;alert(1)"' in preview


def test_generate_ui_spec_and_tokens(tmp_path, monkeypatch):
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

    tokens = generate_design_tokens(created["asset_id"])
    source = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    reloaded = load_graphic_asset(created["asset_id"])

    assert source["title"] == "Settings Panel"
    assert tokens["colors"]["color-1"] == "#111827"
    assert tokens["typography"]["headline"] == "Preferences"
    assert reloaded["metadata"]["design_tokens"] == tokens



def test_generate_design_tokens_rejects_non_object_source_json(tmp_path, monkeypatch):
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
        generate_design_tokens(created["asset_id"])
    except ValueError as exc:
        assert "UI spec source JSON must be an object" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-object UI spec source JSON")



def test_validate_graphic_asset_rejects_invalid_ui_spec_json(tmp_path, monkeypatch):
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

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("UI spec JSON must be an object" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_ui_spec_with_non_object_component(tmp_path, monkeypatch):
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

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    payload["components"] = ["heading"]
    Path(created["source_path"]).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("UI spec JSON component entries must be objects" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_ui_spec_with_blank_title(tmp_path, monkeypatch):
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

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    payload["title"] = "   "
    Path(created["source_path"]).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("UI spec JSON title must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_ui_spec_with_non_positive_screen_width(tmp_path, monkeypatch):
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

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    payload["screen_width"] = 0
    Path(created["source_path"]).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("UI spec JSON screen_width must be positive" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_ui_spec_with_non_positive_screen_height(tmp_path, monkeypatch):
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

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    payload["screen_height"] = 0
    Path(created["source_path"]).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("UI spec JSON screen_height must be positive" in error for error in result["errors"])
