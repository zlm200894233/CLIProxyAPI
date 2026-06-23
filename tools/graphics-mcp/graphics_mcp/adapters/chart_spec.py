from __future__ import annotations

import json
import math
from html import escape as escape_xml
from typing import Any

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import render_preview
from graphics_mcp.science_models import ChartSeries, ChartSpec


SUPPORTED_CHART_TYPES = {"line", "scatter", "bar"}


def _placeholder_preview(spec: ChartSpec) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" viewBox="0 0 640 400"><rect width="640" height="400" fill="#ffffff" /><text x="48" y="72" font-size="28" fill="#111827">{escape_xml(spec.title)}</text></svg>'



def generate_chart_spec_asset(
    store: AssetStore,
    *,
    name: str,
    title: str,
    chart_type: str,
    x_label: str,
    y_label: str,
    series: list[dict[str, Any]],
) -> GraphicAsset:
    if not isinstance(title, str):
        raise ValueError("Chart spec title must be a string")
    if not title.strip():
        raise ValueError("Chart spec title must not be blank")
    if not isinstance(chart_type, str):
        raise ValueError("Chart spec chart_type must be a string")
    if not isinstance(x_label, str):
        raise ValueError("Chart spec x_label must be a string")
    if not x_label.strip():
        raise ValueError("Chart spec x_label must not be blank")
    if not isinstance(y_label, str):
        raise ValueError("Chart spec y_label must be a string")
    if not y_label.strip():
        raise ValueError("Chart spec y_label must not be blank")
    chart_type_normalized = chart_type.strip().lower()
    if chart_type_normalized not in SUPPORTED_CHART_TYPES:
        raise ValueError("Chart spec chart_type must be one of: bar, line, scatter")
    if not series:
        raise ValueError("Chart spec series must not be empty")

    normalized_series: list[ChartSeries] = []
    for item in series:
        if not isinstance(item, dict):
            raise ValueError("Chart spec series entries must be objects")
        if any(key not in {"name", "x", "y"} for key in item):
            raise ValueError("Chart spec series entries contain unsupported fields")
        if not isinstance(item.get("name"), str) or not item["name"].strip():
            raise ValueError("Chart spec series entries must include name")
        if not isinstance(item.get("x"), list) or not isinstance(item.get("y"), list):
            raise ValueError("Chart spec series x/y values must be lists")
        if not item["x"] or not item["y"]:
            raise ValueError("Chart spec series x/y values must not be empty")
        if len(item["x"]) != len(item["y"]):
            raise ValueError("Chart spec series x/y values must have matching lengths")
        if any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in item["y"]):
            raise ValueError("Chart spec series x/y values must be numeric")
        if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in item["y"]):
            raise ValueError("Chart spec series x/y values must be finite numbers")
        if chart_type_normalized == "bar":
            if any(not isinstance(value, (int, float, str)) or isinstance(value, bool) or (isinstance(value, str) and not value.strip()) for value in item["x"]):
                raise ValueError("Chart spec bar-series x values must be numeric or non-empty strings")
            if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in item["x"]):
                raise ValueError("Chart spec series x/y values must be finite numbers")
        elif any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in item["x"]):
            raise ValueError("Chart spec series x/y values must be numeric")
        elif any(isinstance(value, (int, float)) and not math.isfinite(value) for value in item["x"]):
            raise ValueError("Chart spec series x/y values must be finite numbers")
        normalized_series.append(ChartSeries(**item))

    spec = ChartSpec(
        title=title,
        chart_type=chart_type_normalized,
        x_label=x_label,
        y_label=y_label,
        series=normalized_series,
    )
    asset = store.create_asset(name=name, kind="chart-spec", source_format="chart-spec.json")
    asset.metadata.update(
        {
            "design_intent": "scientific-plot",
            "title": title,
            "toolchain": "chart-spec",
            "preview_svg": _placeholder_preview(spec),
        }
    )
    store.save_asset(asset)
    asset = store.save_source_text(asset.asset_id, json.dumps(spec.to_dict(), ensure_ascii=False, indent=2) + "\n")
    render_preview(asset)
    return store.load_asset(asset.asset_id)
