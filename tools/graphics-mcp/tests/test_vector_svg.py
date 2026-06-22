import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from graphics_mcp import asset_store as asset_store_module
from graphics_mcp.server import (
    edit_svg_asset,
    extract_svg_palette,
    generate_svg_icon,
    generate_svg_illustration,
    generate_svg_logo,
    normalize_svg_dimensions,
    optimize_svg_asset,
    trace_raster_to_svg,
)


def test_generate_svg_icon_creates_editable_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_icon(
        name="router-hub & <core>",
        label='R&H "core" <1>',
        shape="rounded-square",
        primary_color="#111827",
        accent_color="#60a5fa",
    )

    source = Path(created["source_path"]).read_text(encoding="utf-8")
    assert 'viewBox="0 0 256 256"' in source
    assert "#111827" in source
    assert "&amp;" in source
    assert "&lt;core&gt;" in source
    assert "R&amp;H &quot;core&quot; &lt;1&gt;" in source
    assert "<core>" not in source
    assert '"core"' not in source


def test_optimize_svg_asset_returns_absolute_asset_payload(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_logo(
        name="cliproxy",
        wordmark="CLIProxy",
        primary_color="#111827",
        accent_color="#22c55e",
    )

    optimized = optimize_svg_asset(asset_id=created["asset_id"])

    assert Path(optimized["source_path"]).is_absolute()
    assert Path(optimized["preview_path"]).is_absolute()
    assert optimized["source_path"].endswith("source/main.svg")
    assert optimized["preview_path"].endswith("preview/main.svg")


def test_generate_svg_illustration_creates_previewable_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_illustration(
        name="product-storyboard",
        title='Product Storyboard & <Launch>',
        subtitle='Flow "A" <B>',
        primary_color="#0f172a",
        accent_color="#38bdf8",
    )

    source_path = Path(created["source_path"])
    preview_path = Path(created["preview_path"])
    source = source_path.read_text(encoding="utf-8")

    assert created["metadata"]["design_intent"] == "illustration"
    assert Path(created["source_path"]).is_absolute()
    assert Path(created["preview_path"]).is_absolute()
    assert preview_path.exists()
    assert 'width="960"' in source
    assert 'height="540"' in source
    assert 'viewBox="0 0 960 540"' in source
    assert "Product Storyboard &amp; &lt;Launch&gt;" in source
    assert "Flow &quot;A&quot; &lt;B&gt;" in source
    assert "<Launch>" not in source


def test_edit_svg_asset_recolors_existing_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_logo(
        name="cliproxy",
        wordmark="CLIProxy",
        primary_color="#111827",
        accent_color="#22c55e",
    )

    updated = edit_svg_asset(
        asset_id=created["asset_id"],
        replacements={"#22c55e": "#ef4444"},
    )

    source = Path(updated["source_path"]).read_text(encoding="utf-8")
    assert "#ef4444" in source
    assert "#22c55e" not in source


@pytest.mark.parametrize(
    ("mutator", "kwargs"),
    [
        (edit_svg_asset, {"replacements": {"#22c55e": "#ef4444"}}),
        (optimize_svg_asset, {}),
        (normalize_svg_dimensions, {"width": 512, "height": 192}),
    ],
)
def test_svg_mutations_snapshot_history(tmp_path, monkeypatch, mutator, kwargs):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    fixed_timestamp = datetime(2026, 6, 21, 12, 0, 0, tzinfo=UTC)
    uuid_values = iter(
        [
            UUID("11111111-1111-4111-8111-111111111111"),
            UUID("22222222-2222-4222-8222-222222222222"),
            UUID("33333333-3333-4333-8333-333333333333"),
        ]
    )

    class FixedDateTime:
        @staticmethod
        def now(tz=None):
            return fixed_timestamp

    def fake_uuid4():
        return next(uuid_values)

    monkeypatch.setattr(asset_store_module, "datetime", FixedDateTime)
    monkeypatch.setattr(asset_store_module, "uuid4", fake_uuid4)

    created = generate_svg_logo(
        name="cliproxy",
        wordmark="CLIProxy",
        primary_color="#111827",
        accent_color="#22c55e",
    )
    history_dir = Path(created["source_path"]).parents[1] / "history"
    assert len(list(history_dir.glob("*.svg"))) == 1

    updated = mutator(asset_id=created["asset_id"], **kwargs)

    assert updated["asset_id"] == created["asset_id"]
    history_files = list(history_dir.glob("*.svg"))
    assert len(history_files) == 2


def test_extract_svg_palette_returns_unique_hex_colors(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_icon(
        name="palette-test",
        label="PT",
        shape="circle",
        primary_color="#111827",
        accent_color="#60a5fa",
    )

    palette = extract_svg_palette(created["asset_id"])
    assert palette == ["#111827", "#60a5fa", "#ffffff"]


def test_normalize_svg_dimensions_injects_size_if_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_icon(
        name="normalize-test",
        label="NT",
        shape="circle",
        primary_color="#111827",
        accent_color="#60a5fa",
    )

    source_path = Path(created["source_path"])
    source_path.write_text(
        "<svg xmlns='http://www.w3.org/2000/svg'><rect x='0' y='0' width='16' height='16'/></svg>",
        encoding="utf-8",
    )

    updated = normalize_svg_dimensions(created["asset_id"], width=128, height=128)
    source = Path(updated["source_path"]).read_text(encoding="utf-8")
    assert 'width="128"' in source
    assert 'height="128"' in source
    assert 'viewBox="0 0 128 128"' in source


def test_normalize_svg_dimensions_preserves_self_closing_root_tag(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_svg_icon(
        name="normalize-self-closing",
        label="NS",
        shape="circle",
        primary_color="#111827",
        accent_color="#60a5fa",
    )

    source_path = Path(created["source_path"])
    source_path.write_text("<svg xmlns='http://www.w3.org/2000/svg' />", encoding="utf-8")

    updated = normalize_svg_dimensions(created["asset_id"], width=128, height=128)
    source = Path(updated["source_path"]).read_text(encoding="utf-8")
    assert source.strip().endswith("/>")
    assert 'width="128"' in source
    assert 'height="128"' in source
    assert 'viewBox="0 0 128 128"' in source


def test_trace_raster_to_svg_wraps_png_in_svg_image_tag(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    png_path = tmp_path / "seed.png"
    png_path.write_bytes(b"\x89PNG\r\n\x1a\nseed")

    created = trace_raster_to_svg(name="trace-seed", image_path=str(png_path))
    source = Path(created["source_path"]).read_text(encoding="utf-8")

    assert "data:image/png;base64," in source
    assert "trace_mode" in source or created["metadata"]["trace_mode"] == "embedded-raster"



def test_trace_raster_to_svg_wraps_webp_in_svg_image_tag(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    webp_path = tmp_path / "seed.webp"
    webp_path.write_bytes(b"RIFFseedWEBPVP8 ")

    created = trace_raster_to_svg(name="trace-seed", image_path=str(webp_path))
    source = Path(created["source_path"]).read_text(encoding="utf-8")

    assert "data:image/webp;base64," in source
