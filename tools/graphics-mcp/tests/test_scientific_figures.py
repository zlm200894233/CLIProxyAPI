from __future__ import annotations

import base64
import json
import re
import sys
from pathlib import Path

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from graphics_mcp.server import (
    compose_multi_panel_figure,
    export_publication_package,
    generate_chart_spec,
    generate_figure_caption,
    load_graphic_asset,
    render_scientific_plot,
    validate_graphic_asset,
)


def test_generate_chart_spec_creates_chart_asset(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[
            {"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]},
        ],
    )

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))

    assert created["kind"] == "chart-spec"
    assert created["source_format"] == "chart-spec.json"
    assert payload["chart_type"] == "line"
    assert payload["series"][0]["name"] == "control"



def test_generate_chart_spec_escapes_preview_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title='Growth <Curve> & "Check"',
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "Growth &lt;Curve&gt; &amp; &quot;Check&quot;" in preview_text



def test_generate_chart_spec_rejects_non_string_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title=["Growth Curve"],
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec title must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string chart spec title")



def test_generate_chart_spec_rejects_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="   ",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec title must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec title")



def test_generate_chart_spec_rejects_non_mapping_series_entries(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=["not-a-mapping"],
        )
    except ValueError as exc:
        assert "Chart spec series entries must be objects" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-mapping chart spec series entry")



def test_generate_chart_spec_rejects_non_list_series_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": "not-a-list", "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec series x/y values must be lists" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-list chart spec series axes")



def test_generate_chart_spec_rejects_empty_series(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[],
        )
    except ValueError as exc:
        assert "Chart spec series must not be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty chart spec series")



def test_generate_chart_spec_rejects_unsupported_chart_type(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="pie",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec chart_type must be one of" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unsupported chart spec chart_type")



def test_generate_chart_spec_rejects_non_string_chart_type(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type=["line"],
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec chart_type must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string chart spec chart_type")



def test_generate_chart_spec_rejects_non_string_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label=["bad"],
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec x_label must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string chart spec x_label")



def test_generate_chart_spec_rejects_blank_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="   ",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec x_label must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec x_label")



def test_generate_chart_spec_rejects_blank_y_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="   ",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec y_label must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec y_label")



def test_generate_chart_spec_rejects_mismatched_series_axis_lengths(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec series x/y values must have matching lengths" in str(exc)
    else:
        raise AssertionError("Expected ValueError for mismatched chart spec series axis lengths")



def test_generate_chart_spec_rejects_non_numeric_series_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, "bad"], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec series x/y values must be numeric" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-numeric chart spec series values")



def test_generate_chart_spec_rejects_non_finite_series_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, float("nan")], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec series x/y values must be finite numbers" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-finite chart spec series values")



def test_generate_chart_spec_accepts_categorical_bar_x_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="bar",
        x_label="Condition",
        y_label="OD600",
        series=[{"name": "control", "x": ["A", "B"], "y": [0.1, 0.2]}],
    )

    payload = json.loads(Path(created["source_path"]).read_text(encoding="utf-8"))
    assert payload["chart_type"] == "bar"
    assert payload["series"][0]["x"] == ["A", "B"]



def test_render_scientific_plot_accepts_categorical_bar_x_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="bar",
        x_label="Condition",
        y_label="OD600",
        series=[{"name": "control", "x": ["A", "B"], "y": [0.1, 0.2]}],
    )

    rendered = render_scientific_plot(created["asset_id"], output_name="growth-curve")
    export_text = Path(rendered["file_path"]).read_text(encoding="utf-8")

    assert rendered["format"] == "svg"
    assert "Condition" in export_text



def test_validate_graphic_asset_accepts_categorical_bar_x_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="bar",
        x_label="Condition",
        y_label="OD600",
        series=[{"name": "control", "x": ["A", "B"], "y": [0.1, 0.2]}],
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "pass"
    assert result["errors"] == []



def test_generate_chart_spec_rejects_empty_series_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [], "y": []}],
        )
    except ValueError as exc:
        assert "Chart spec series x/y values must not be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty chart spec series axes")



def test_generate_chart_spec_rejects_series_missing_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec series entries must include name" in str(exc)
    else:
        raise AssertionError("Expected ValueError for chart spec series missing name")



def test_generate_chart_spec_rejects_series_with_extra_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2], "color": "red"}],
        )
    except ValueError as exc:
        assert "Chart spec series entries contain unsupported fields" in str(exc)
    else:
        raise AssertionError("Expected ValueError for chart spec series with extra fields")



def test_generate_chart_spec_rejects_blank_series_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        generate_chart_spec(
            name="growth-curve",
            title="Growth Curve",
            chart_type="line",
            x_label="Day",
            y_label="OD600",
            series=[{"name": "   ", "x": [0, 1], "y": [0.1, 0.2]}],
        )
    except ValueError as exc:
        assert "Chart spec series entries must include name" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec series name")


def test_render_scientific_plot_updates_preview_and_svg_export(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    generated = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[
            {"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]},
        ],
    )

    rendered = render_scientific_plot(generated["asset_id"], output_name="growth-curve")
    loaded = load_graphic_asset(rendered["asset_id"])

    preview_text = Path(loaded["preview_path"]).read_text(encoding="utf-8")
    export_text = Path(rendered["file_path"]).read_text(encoding="utf-8")

    assert rendered["asset_id"] == loaded["asset_id"]
    assert rendered["format"] == "svg"
    assert rendered["file_path"].endswith("growth-curve.svg")
    assert loaded["preview_path"].endswith("preview/main.svg")
    assert "Growth Curve" in preview_text
    assert "Growth Curve" in export_text


def test_render_scientific_plot_refreshes_source_metadata_from_updated_spec(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    generated = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[
            {"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]},
        ],
    )

    source_path = Path(generated["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["title"] = "Updated Growth Curve"
    payload["chart_type"] = "bar"
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rendered = render_scientific_plot(generated["asset_id"], output_name="growth-curve")
    loaded = load_graphic_asset(generated["asset_id"])

    assert rendered["asset_id"] == loaded["metadata"]["rendered_asset_id"]
    assert loaded["metadata"]["title"] == "Updated Growth Curve"
    assert loaded["metadata"]["chart_type"] == "bar"
    assert loaded["metadata"]["preview_svg"]



def test_render_scientific_plot_rejects_non_object_source_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text("[]", encoding="utf-8")

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON must be an object" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-object chart spec JSON")



def test_render_scientific_plot_rejects_non_string_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": ["Growth Curve"],
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON title must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string chart spec title")



def test_render_scientific_plot_rejects_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "   ",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON title must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec title")



def test_render_scientific_plot_rejects_missing_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON missing x_label" in str(exc)
    else:
        raise AssertionError("Expected ValueError for missing chart spec x_label")



def test_render_scientific_plot_rejects_non_string_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": ["bad"],
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON x_label must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string chart spec x_label")



def test_render_scientific_plot_rejects_blank_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "   ",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON x_label must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec x_label")



def test_render_scientific_plot_rejects_blank_y_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "   ",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON y_label must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank chart spec y_label")



def test_render_scientific_plot_rejects_unsupported_chart_type(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "pie",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON chart_type must be one of" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unsupported chart spec chart_type")



def test_render_scientific_plot_strips_chart_type_whitespace(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": " bar ",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    rendered = render_scientific_plot(created["asset_id"], output_name="growth-curve")
    loaded = load_graphic_asset(rendered["asset_id"])

    assert loaded["metadata"]["chart_type"] == "bar"



def test_render_scientific_plot_rejects_empty_series(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series must not be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty chart spec series")



def test_render_scientific_plot_rejects_series_with_empty_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [], "y": []}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series x/y values must not be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty chart spec series axes")



def test_render_scientific_plot_rejects_malformed_source_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text("{not valid json", encoding="utf-8")

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Invalid chart spec source JSON" in str(exc)
    else:
        raise AssertionError("Expected ValueError for malformed chart spec JSON")



def test_render_scientific_plot_rejects_non_list_series(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": "not-a-list",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec source JSON series must be a list" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-list chart spec series")



def test_render_scientific_plot_rejects_non_mapping_series_entries(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": ["not-a-mapping"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series entries must be objects" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-mapping chart spec series entry")



def test_render_scientific_plot_rejects_non_list_series_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": "not-a-list", "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series x/y values must be lists" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-list chart spec series axes")



def test_render_scientific_plot_rejects_missing_series_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series entries must include name" in str(exc)
    else:
        raise AssertionError("Expected ValueError for chart spec series missing name")



def test_render_scientific_plot_rejects_mismatched_series_axis_lengths(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series x/y values must have matching lengths" in str(exc)
    else:
        raise AssertionError("Expected ValueError for mismatched chart spec series axis lengths")



def test_render_scientific_plot_rejects_non_numeric_series_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, "bad"], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series x/y values must be numeric" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-numeric chart spec series values")



def test_render_scientific_plot_rejects_non_finite_series_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )

    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, float("nan")], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    try:
        render_scientific_plot(created["asset_id"], output_name="growth-curve")
    except ValueError as exc:
        assert "Chart spec series x/y values must be finite numbers" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-finite chart spec series values")


def test_compose_multi_panel_figure_creates_figure_asset(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])

    figure = compose_multi_panel_figure(
        name="figure-1",
        title="Figure 1",
        panels=[{"asset_id": chart["asset_id"], "label": "A"}],
    )

    payload = json.loads(Path(figure["source_path"]).read_text(encoding="utf-8"))
    assert figure["kind"] == "figure"
    assert payload["panels"][0]["label"] == "A"



def test_compose_multi_panel_figure_rejects_non_string_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])

    try:
        compose_multi_panel_figure(name="figure-1", title=["Figure 1"], panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    except ValueError as exc:
        assert "Figure title must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string figure title")



def test_compose_multi_panel_figure_rejects_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])

    try:
        compose_multi_panel_figure(name="figure-1", title="   ", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    except ValueError as exc:
        assert "Figure title must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank figure title")



def test_compose_multi_panel_figure_rejects_non_string_panel_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": 123}])
    except ValueError as exc:
        assert "Figure panel label must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string figure panel label")



def test_compose_multi_panel_figure_rejects_blank_panel_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "   "}])
    except ValueError as exc:
        assert "Figure panel label must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank figure panel label")



def test_compose_multi_panel_figure_rejects_empty_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[])
    except ValueError as exc:
        assert "Figure panels must not be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty figure panels")



def test_compose_multi_panel_figure_rejects_panel_missing_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"label": "A"}])
    except ValueError as exc:
        assert "Figure panels must include asset_id" in str(exc)
    else:
        raise AssertionError("Expected ValueError for figure panel missing asset_id")



def test_compose_multi_panel_figure_rejects_missing_panel_asset_reference(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": "missing-asset", "label": "A"}])
    except ValueError as exc:
        assert "Figure panel asset_id must reference an existing asset" in str(exc)
    else:
        raise AssertionError("Expected ValueError for missing figure panel asset reference")



def test_compose_multi_panel_figure_rejects_non_string_panel_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": 123, "label": "A"}])
    except ValueError as exc:
        assert "Figure panel asset_id must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string figure panel asset_id")



def test_compose_multi_panel_figure_rejects_blank_panel_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": "   ", "label": "A"}])
    except ValueError as exc:
        assert "Figure panel asset_id must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank figure panel asset_id")



def test_compose_multi_panel_figure_rejects_pathlike_panel_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    try:
        compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": "../escape", "label": "A"}])
    except ValueError as exc:
        assert "Figure panel asset_id must be a safe asset identifier" in str(exc)
    else:
        raise AssertionError("Expected ValueError for pathlike figure panel asset_id")



def test_compose_multi_panel_figure_escapes_preview_text(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])

    figure = compose_multi_panel_figure(
        name="figure-1",
        title="Figure <1>",
        panels=[{"asset_id": chart["asset_id"], "label": "A & B"}],
    )

    preview_text = Path(figure["preview_path"]).read_text(encoding="utf-8")
    assert "Figure &lt;1&gt;" in preview_text
    assert "A &amp; B" in preview_text



def test_compose_multi_panel_figure_uses_rendered_plot_preview_for_chart_spec_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    placeholder_preview = Path(chart["preview_path"]).read_text(encoding="utf-8")
    rendered = render_scientific_plot(chart["asset_id"])
    rendered_svg = Path(rendered["file_path"]).read_text(encoding="utf-8")

    figure = compose_multi_panel_figure(
        name="figure-1",
        title="Figure 1",
        panels=[{"asset_id": chart["asset_id"], "label": "A"}],
    )

    preview_text = Path(figure["preview_path"]).read_text(encoding="utf-8")
    match = re.search(r'data:image/svg\+xml;base64,([^\"]+)', preview_text)
    assert match is not None
    embedded_svg = base64.b64decode(match.group(1)).decode("utf-8")

    assert embedded_svg != placeholder_preview
    assert embedded_svg == rendered_svg



def test_compose_multi_panel_figure_expands_preview_height_for_all_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])

    figure = compose_multi_panel_figure(
        name="figure-1",
        title="Figure 1",
        panels=[
            {"asset_id": chart["asset_id"], "label": "A"},
            {"asset_id": chart["asset_id"], "label": "B"},
            {"asset_id": chart["asset_id"], "label": "C"},
        ],
    )

    preview_text = Path(figure["preview_path"]).read_text(encoding="utf-8")
    assert 'height="700"' in preview_text
    assert 'viewBox="0 0 960 700"' in preview_text


def test_generate_figure_caption_returns_deterministic_caption(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    result = generate_figure_caption(figure["asset_id"], focus="growth trend")
    assert "growth trend" in result["caption"]



def test_generate_figure_caption_rejects_malformed_source_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text("{not valid json", encoding="utf-8")

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Invalid figure source JSON" in str(exc)
    else:
        raise AssertionError("Expected ValueError for malformed figure source JSON")



def test_generate_figure_caption_rejects_non_object_source_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text("[]", encoding="utf-8")

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON must be an object" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-object figure source JSON")



def test_generate_figure_caption_rejects_non_string_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": ["Figure 1"], "panels": [{"asset_id": chart["asset_id"], "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON title must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string figure title")



def test_generate_figure_caption_rejects_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "   ", "panels": [{"asset_id": chart["asset_id"], "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON title must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank figure title")



def test_generate_figure_caption_rejects_non_list_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": "not-a-list"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panels must be a list" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-list figure panels")



def test_generate_figure_caption_rejects_panel_missing_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panels must include asset_id" in str(exc)
    else:
        raise AssertionError("Expected ValueError for figure panel missing asset_id")



def test_generate_figure_caption_rejects_empty_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": []}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panels must not be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty figure panels")



def test_generate_figure_caption_rejects_non_string_panel_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": 123, "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panel asset_id must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string figure panel asset_id")



def test_generate_figure_caption_rejects_non_string_panel_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": chart["asset_id"], "label": 123}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panel label must be a string" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-string figure panel label")



def test_generate_figure_caption_rejects_blank_panel_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": chart["asset_id"], "label": "   "}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panel label must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank figure panel label")



def test_generate_figure_caption_rejects_blank_panel_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": "   ", "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panel asset_id must not be blank" in str(exc)
    else:
        raise AssertionError("Expected ValueError for blank figure panel asset_id")



def test_generate_figure_caption_rejects_pathlike_panel_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": "../escape", "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panel asset_id must be a safe asset identifier" in str(exc)
    else:
        raise AssertionError("Expected ValueError for pathlike figure panel asset_id")



def test_generate_figure_caption_rejects_missing_panel_asset_reference(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": "missing-asset", "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        generate_figure_caption(figure["asset_id"], focus="growth trend")
    except ValueError as exc:
        assert "Figure source JSON panel asset_id must reference an existing asset" in str(exc)
    else:
        raise AssertionError("Expected ValueError for missing figure panel asset reference")


def test_export_publication_package_writes_svg_caption_and_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    exported = export_publication_package(figure["asset_id"], output_name="figure-1")
    package_dir = Path(exported["package_dir"])

    assert (package_dir / "figure.svg").exists()
    assert (package_dir / "caption.md").exists()
    assert (package_dir / "metadata.json").exists()
    assert "data:image/svg+xml;base64," in (package_dir / "figure.svg").read_text(encoding="utf-8")



def test_export_publication_package_rebuilds_metadata_from_updated_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    source_path = Path(figure["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["title"] = "Updated Figure 1"
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    exported = export_publication_package(figure["asset_id"], output_name="figure-1")
    package_dir = Path(exported["package_dir"])
    metadata = json.loads((package_dir / "metadata.json").read_text(encoding="utf-8"))

    assert metadata["title"] == "Updated Figure 1"



def test_export_publication_package_rebuilds_figure_svg_from_updated_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.3, 0.5]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    source_path = Path(figure["source_path"])
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload["title"] = "Updated Figure 1"
    source_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    exported = export_publication_package(figure["asset_id"], output_name="figure-1")
    package_dir = Path(exported["package_dir"])
    figure_svg = (package_dir / "figure.svg").read_text(encoding="utf-8")
    metadata = json.loads((package_dir / "metadata.json").read_text(encoding="utf-8"))

    assert metadata["title"] == "Updated Figure 1"
    assert ">Updated Figure 1<" in figure_svg
    assert ">Figure 1<" not in figure_svg



def test_validate_graphic_asset_rejects_invalid_chart_spec_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text("{not valid json", encoding="utf-8")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON parse error" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_string_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": ["Growth Curve"],
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON title must be a string" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "   ",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON title must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_empty_series(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series must not be empty" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_missing_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON missing x_label" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_string_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": ["bad"],
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON x_label must be a string" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_blank_x_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "   ",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON x_label must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_blank_y_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "   ",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON y_label must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_unsupported_chart_type(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "pie",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON chart_type must be one of" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_empty_series_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [], "y": []}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series x/y values must not be empty" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_list_series(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": "not-a-list",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec JSON series must be a list" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_mapping_series_entries(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": ["not-a-mapping"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series entries must be objects" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_missing_series_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"x": [0, 1], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series entries must include name" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_list_series_axes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": "not-a-list", "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series x/y values must be lists" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_mismatched_series_axis_lengths(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, 1, 2], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series x/y values must have matching lengths" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_numeric_series_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, "bad"], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series x/y values must be numeric" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_chart_spec_with_non_finite_series_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    Path(created["source_path"]).write_text(
        json.dumps(
            {
                "title": "Growth Curve",
                "chart_type": "line",
                "x_label": "Day",
                "y_label": "OD600",
                "series": [{"name": "control", "x": [0, float("nan")], "y": [0.1, 0.2]}],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Chart spec series x/y values must be finite numbers" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_invalid_figure_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text("{not valid json", encoding="utf-8")

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON parse error" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_with_non_string_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": ["Figure 1"], "panels": [{"asset_id": chart["asset_id"], "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON title must be a string" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_with_blank_title(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "   ", "panels": [{"asset_id": chart["asset_id"], "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON title must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_with_non_list_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": "not-a-list"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panels must be a list" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_with_non_mapping_panel_entries(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": ["not-a-mapping"]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel entries must be objects" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_missing_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panels must include asset_id" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_with_non_string_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": 123, "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel asset_id must be a string" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_with_non_string_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": chart["asset_id"], "label": 123}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel label must be a string" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_with_blank_label(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": chart["asset_id"], "label": "   "}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel label must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_with_blank_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": "   ", "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel asset_id must not be blank" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_with_pathlike_asset_id(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": "../escape", "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel asset_id must be a safe asset identifier" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_panel_with_missing_asset_reference(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": [{"asset_id": "missing-asset", "label": "A"}]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panel asset_id must reference an existing asset" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_figure_with_empty_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])
    Path(figure["source_path"]).write_text(
        json.dumps({"title": "Figure 1", "panels": []}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(figure["asset_id"])
    assert result["status"] == "fail"
    assert any("Figure JSON panels must not be empty" in error for error in result["errors"])



def test_export_publication_package_sanitizes_output_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    exported = export_publication_package(figure["asset_id"], output_name="../../escape/pkg")
    package_dir = Path(exported["package_dir"])

    assert package_dir.parent.name == "export"
    assert ".." not in package_dir.parts



def test_export_publication_package_sanitizes_windows_reserved_output_name(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    chart = generate_chart_spec(
        name="growth-curve",
        title="Growth Curve",
        chart_type="line",
        x_label="Day",
        y_label="OD600",
        series=[{"name": "control", "x": [0, 1], "y": [0.1, 0.2]}],
    )
    render_scientific_plot(chart["asset_id"])
    figure = compose_multi_panel_figure(name="figure-1", title="Figure 1", panels=[{"asset_id": chart["asset_id"], "label": "A"}])

    exported = export_publication_package(figure["asset_id"], output_name="CON")
    package_dir = Path(exported["package_dir"])

    assert package_dir.exists()
    assert package_dir.name.lower() != "con.package"
