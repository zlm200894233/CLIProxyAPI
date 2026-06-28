from __future__ import annotations

import io
import json
import math
from typing import Any

from matplotlib.backends.backend_svg import FigureCanvasSVG
from matplotlib.figure import Figure

from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import render_preview


SUPPORTED_CHART_TYPES = {"line", "scatter", "bar"}


def _svg_from_chart_spec(spec: dict[str, Any]) -> str:
    fig = Figure(figsize=(8, 5), dpi=100)
    FigureCanvasSVG(fig)
    ax = fig.add_subplot(111)
    ax.set_title(str(spec.get("title", "Scientific Plot")))
    ax.set_xlabel(str(spec.get("x_label", "")))
    ax.set_ylabel(str(spec.get("y_label", "")))

    chart_type = str(spec.get("chart_type", "line")).lower()
    for series in spec.get("series", []):
        x = list(series.get("x", []))
        y = list(series.get("y", []))
        label = str(series.get("name", "series"))
        if chart_type == "scatter":
            ax.scatter(x, y, label=label)
        elif chart_type == "bar":
            ax.bar(x, y, label=label)
        else:
            ax.plot(x, y, marker="o", label=label)

    if spec.get("series"):
        ax.legend(frameon=False)
    ax.grid(True, alpha=0.2)
    fig.tight_layout()

    buffer = io.StringIO()
    fig.savefig(buffer, format="svg", metadata={"Date": None})
    svg = buffer.getvalue()
    return svg.replace("<dc:date>None</dc:date>", "")


def render_scientific_plot_asset(store: AssetStore, *, asset_id: str, output_name: str | None = None) -> GraphicAsset:
    chart_asset = store.load_asset(asset_id)
    source_text = chart_asset.source_file(store.assets_root).read_text(encoding="utf-8")
    try:
        spec = json.loads(source_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid chart spec source JSON for asset {asset_id}") from exc
    if not isinstance(spec, dict):
        raise ValueError(f"Chart spec source JSON must be an object for asset {asset_id}")
    if "title" in spec and not isinstance(spec["title"], str):
        raise ValueError(f"Chart spec source JSON title must be a string for asset {asset_id}")
    if isinstance(spec.get("title"), str) and not spec["title"].strip():
        raise ValueError(f"Chart spec source JSON title must not be blank for asset {asset_id}")
    if "chart_type" not in spec:
        raise ValueError(f"Chart spec source JSON missing chart_type for asset {asset_id}")
    chart_type_normalized = str(spec["chart_type"]).strip().lower()
    if chart_type_normalized not in SUPPORTED_CHART_TYPES:
        raise ValueError(f"Chart spec source JSON chart_type must be one of: bar, line, scatter for asset {asset_id}")
    if "x_label" not in spec:
        raise ValueError(f"Chart spec source JSON missing x_label for asset {asset_id}")
    if not isinstance(spec["x_label"], str):
        raise ValueError(f"Chart spec source JSON x_label must be a string for asset {asset_id}")
    if not spec["x_label"].strip():
        raise ValueError(f"Chart spec source JSON x_label must not be blank for asset {asset_id}")
    if "y_label" not in spec:
        raise ValueError(f"Chart spec source JSON missing y_label for asset {asset_id}")
    if not isinstance(spec["y_label"], str):
        raise ValueError(f"Chart spec source JSON y_label must be a string for asset {asset_id}")
    if not spec["y_label"].strip():
        raise ValueError(f"Chart spec source JSON y_label must not be blank for asset {asset_id}")
    if not isinstance(spec.get("series"), list):
        raise ValueError(f"Chart spec source JSON series must be a list for asset {asset_id}")
    if not spec["series"]:
        raise ValueError(f"Chart spec series must not be empty for asset {asset_id}")
    spec = {**spec, "chart_type": chart_type_normalized}

    for series in spec["series"]:
        if not isinstance(series, dict):
            raise ValueError(f"Chart spec series entries must be objects for asset {asset_id}")
        if not isinstance(series.get("name"), str) or not series["name"].strip():
            raise ValueError(f"Chart spec series entries must include name for asset {asset_id}")
        if not isinstance(series.get("x"), list) or not isinstance(series.get("y"), list):
            raise ValueError(f"Chart spec series x/y values must be lists for asset {asset_id}")
        if not series["x"] or not series["y"]:
            raise ValueError(f"Chart spec series x/y values must not be empty for asset {asset_id}")
        if len(series["x"]) != len(series["y"]):
            raise ValueError(f"Chart spec series x/y values must have matching lengths for asset {asset_id}")
        if any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in series["y"]):
            raise ValueError(f"Chart spec series x/y values must be numeric for asset {asset_id}")
        if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in series["y"]):
            raise ValueError(f"Chart spec series x/y values must be finite numbers for asset {asset_id}")
        if str(spec["chart_type"]).strip().lower() == "bar":
            if any(not isinstance(value, (int, float, str)) or isinstance(value, bool) or (isinstance(value, str) and not value.strip()) for value in series["x"]):
                raise ValueError(f"Chart spec bar-series x values must be numeric or non-empty strings for asset {asset_id}")
            if any(isinstance(value, (int, float)) and not math.isfinite(value) for value in series["x"]):
                raise ValueError(f"Chart spec series x/y values must be finite numbers for asset {asset_id}")
        elif any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in series["x"]):
            raise ValueError(f"Chart spec series x/y values must be numeric for asset {asset_id}")
        elif any(isinstance(value, (int, float)) and not math.isfinite(value) for value in series["x"]):
            raise ValueError(f"Chart spec series x/y values must be finite numbers for asset {asset_id}")
    svg = _svg_from_chart_spec(spec)

    asset_name = str(output_name or spec.get("title") or chart_asset.metadata.get("name") or chart_asset.asset_id)
    asset = store.create_asset(name=asset_name, kind="svg", source_format="svg")
    asset.metadata.update(
        {
            "design_intent": "scientific-plot",
            "title": str(spec.get("title", asset_name)),
            "source_asset_id": chart_asset.asset_id,
            "source_tool": "chart-spec",
            "chart_type": str(spec.get("chart_type", "line")),
        }
    )
    store.save_asset(asset)
    asset = store.save_source_text(asset.asset_id, svg)
    render_preview(asset)

    chart_asset.metadata.update(
        {
            "title": str(spec.get("title", chart_asset.metadata.get("title", chart_asset.asset_id))),
            "chart_type": chart_type_normalized,
            "preview_svg": svg,
            "rendered_asset_id": asset.asset_id,
        }
    )
    store.save_asset(chart_asset)
    render_preview(chart_asset)

    return asset
