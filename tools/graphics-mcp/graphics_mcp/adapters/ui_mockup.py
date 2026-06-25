from __future__ import annotations

import json
from html import escape as escape_xml
from pathlib import Path
from typing import Any

from graphics_mcp.adapters.cliproxy_image import ImageToolError, generate_visual_draft
from graphics_mcp.adapters.ui_figma import _extract_color, generate_design_tokens_for_asset
from graphics_mcp.adapters.vector_svg import _save_image_backed_svg_asset
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import _safe_name as _preview_safe_name, export_asset, render_preview


def _load_ui_spec_payload(asset: GraphicAsset, store: AssetStore) -> dict[str, Any]:
    source_path = asset.source_file(store.assets_root)
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid UI spec source JSON for asset {asset.asset_id}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"UI spec source JSON must be an object for asset {asset.asset_id}")
    return payload


def _build_code_bundle_html(payload: dict[str, Any], tokens: dict[str, Any]) -> str:
    title = escape_xml(str(payload.get("title", "UI Mockup")))
    width = int(payload.get("screen_width", 0))
    height = int(payload.get("screen_height", 0))
    components = payload.get("components") or []
    first_text = ""
    items: list[str] = []
    for component in components:
        if not isinstance(component, dict):
            continue
        text = str(component.get("text", ""))
        if not first_text and text:
            first_text = text
        items.append(
            "<div class='component component-{type}' style='left:{x}px; top:{y}px; width:{width}px; height:{height}px;'>"
            "<span class='label'>{label}</span>"
            "</div>".format(
                type=escape_xml(str(component.get("type", "item"))),
                x=int(component.get("x", 0)),
                y=int(component.get("y", 0)),
                width=int(component.get("width", 0)),
                height=int(component.get("height", 0)),
                label=escape_xml(text or str(component.get("name", component.get("id", "")))),
            )
        )

    colors = tokens.get("colors") if isinstance(tokens.get("colors"), dict) else {}
    accent = escape_xml(str(next(iter(colors.values()), "#111827")))
    return f"""<!doctype html>
<html lang=\"en\">
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>{title}</title>
    <link rel=\"stylesheet\" href=\"styles.css\" />
  </head>
  <body>
    <main class=\"screen\" data-width=\"{width}\" data-height=\"{height}\" style=\"--accent:{accent};\">
      <header class=\"screen-header\">
        <h1>{title}</h1>
        <p>{escape_xml(first_text) if first_text else ''}</p>
      </header>
      <section class=\"artboard\">{''.join(items)}</section>
    </main>
  </body>
</html>
"""


def _build_code_bundle_css(payload: dict[str, Any]) -> str:
    width = int(payload.get("screen_width", 0))
    height = int(payload.get("screen_height", 0))
    return f"""* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  min-height: 100vh;
  display: grid;
  place-items: center;
  background: #f8fafc;
  font-family: Inter, Arial, sans-serif;
  color: #0f172a;
}}
.screen {{
  width: {width}px;
  min-height: {height}px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 24px;
  box-shadow: 0 18px 48px rgba(15, 23, 42, 0.12);
  padding: 24px;
  position: relative;
  overflow: hidden;
}}
.screen-header {{
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}}
.screen-header h1 {{
  margin: 0;
  font-size: 28px;
  line-height: 1.1;
}}
.screen-header p {{
  margin: 0;
  color: #475569;
}}
.artboard {{
  position: relative;
  min-height: calc({height}px - 88px);
}}
.component {{
  position: absolute;
  border: 1px solid rgba(37, 99, 235, 0.35);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.78);
  display: grid;
  place-items: center;
  padding: 8px;
}}
.component .label {{
  font-size: 16px;
  font-weight: 600;
  color: var(--accent, #111827);
  text-align: center;
}}
"""


def _safe_bundle_name(value: str) -> str:
    return _preview_safe_name(value, fallback="bundle")


def _build_mockup_svg(payload: dict[str, Any]) -> str:
    width = int(payload.get("screen_width", 0))
    height = int(payload.get("screen_height", 0))
    title = escape_xml(str(payload.get("title", "UI Mockup")))
    components = payload.get("components") or []
    items = [
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="24" fill="#ffffff" stroke="#cbd5e1" stroke-width="2" />'
    ]
    for component in components:
        if not isinstance(component, dict):
            continue
        text = escape_xml(str(component.get("text", component.get("name", component.get("id", "")))))
        fill = component.get("fills") or []
        color = _extract_color(fill[0]) if fill else "#111827"
        items.append(
            f'<text x="{int(component.get("x", 0))}" y="{int(component.get("y", 0)) + 24}" font-family="Inter, Arial, sans-serif" font-size="20" fill="{escape_xml(color)}">{text}</text>'
        )
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><title>{title}</title>{"".join(items)}</svg>'


def _save_image_backed_mockup_asset(
    store: AssetStore,
    *,
    name: str,
    raster_path: str,
    source_asset_id: str,
    metadata: dict[str, Any],
    width: int,
    height: int,
) -> GraphicAsset:
    return _save_image_backed_svg_asset(
        store,
        name=name,
        raster_path=raster_path,
        design_intent="ui-mockup",
        metadata={
            "image_backend": "cliproxy-image2",
            "source_asset_id": source_asset_id,
            "source_raster_path": raster_path,
            **metadata,
        },
        width=width,
        height=height,
    )


def _draft_raster_is_usable(draft: dict[str, Any] | None) -> bool:
    if not draft or not isinstance(draft.get("file_path"), str):
        return False
    try:
        return Path(draft["file_path"]).is_file()
    except OSError:
        return False


def _record_export(asset: GraphicAsset, store: AssetStore, export_path: Path) -> None:
    relative_export_path = f"export/{export_path.name}"
    if relative_export_path not in asset.exports:
        asset.exports.append(relative_export_path)
        store.save_asset(asset)


def export_ui_mockup_asset(store: AssetStore, *, asset_id: str, output_name: str | None = None) -> Path:
    source_asset = store.load_asset(asset_id)
    payload = _load_ui_spec_payload(source_asset, store)
    export_name = output_name or source_asset.metadata.get("name", source_asset.asset_id)
    bundle_name = _safe_bundle_name(export_name)
    prompt = (
        f"Create a polished product UI mockup for {payload.get('title', export_name)!r}. "
        f"Screen size: {int(payload.get('screen_width', 0))}x{int(payload.get('screen_height', 0))}. "
        f"Include the visible interface components from the structured UI spec."
    )

    try:
        draft = generate_visual_draft(prompt=prompt, output_name=f"{bundle_name}-draft")
    except ImageToolError:
        draft = None

    if _draft_raster_is_usable(draft):
        rendered_asset = _save_image_backed_mockup_asset(
            store,
            name=export_name,
            raster_path=draft["file_path"],
            source_asset_id=source_asset.asset_id,
            metadata={
                "source_image_model": draft.get("model"),
                "source_image_size": draft.get("size"),
            },
            width=int(payload.get("screen_width", 0)),
            height=int(payload.get("screen_height", 0)),
        )
        rendered_export_path = export_asset(rendered_asset, format="svg", output_name=bundle_name)
        _record_export(rendered_asset, store, rendered_export_path)

        export_dir = store.assets_root / source_asset.asset_id / "export"
        export_dir.mkdir(parents=True, exist_ok=True)
        export_path = export_dir / f"{bundle_name}.svg"
        export_path.write_text(rendered_export_path.read_text(encoding="utf-8"), encoding="utf-8")
        _record_export(source_asset, store, export_path)

        source_asset.metadata["preview_svg"] = rendered_asset.source_file(store.assets_root).read_text(encoding="utf-8")
        source_asset.metadata["rendered_asset_id"] = rendered_asset.asset_id
        source_asset.metadata["mockup_asset_id"] = rendered_asset.asset_id
        store.save_asset(source_asset)
        render_preview(source_asset)
        return export_path

    svg = _build_mockup_svg(payload)
    export_dir = store.assets_root / source_asset.asset_id / "export"
    export_dir.mkdir(parents=True, exist_ok=True)
    export_path = export_dir / f"{bundle_name}.svg"
    export_path.write_text(svg, encoding="utf-8")
    _record_export(source_asset, store, export_path)
    source_asset.metadata["preview_svg"] = svg
    source_asset.metadata.pop("rendered_asset_id", None)
    source_asset.metadata.pop("mockup_asset_id", None)
    store.save_asset(source_asset)
    render_preview(source_asset)
    return export_path


def export_ui_code_bundle_asset(store: AssetStore, *, asset_id: str, output_name: str | None = None) -> Path:
    asset = store.load_asset(asset_id)
    payload = _load_ui_spec_payload(asset, store)
    bundle_name = _safe_bundle_name(output_name or asset.metadata.get("name", asset.asset_id))
    bundle_dir = store.assets_root / asset.asset_id / "export" / f"{bundle_name}.bundle"
    bundle_dir.mkdir(parents=True, exist_ok=True)

    tokens = generate_design_tokens_for_asset(store, asset_id=asset_id)
    (bundle_dir / "index.html").write_text(_build_code_bundle_html(payload, tokens), encoding="utf-8")
    (bundle_dir / "styles.css").write_text(_build_code_bundle_css(payload), encoding="utf-8")
    (bundle_dir / "tokens.json").write_text(json.dumps(tokens, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (bundle_dir / "manifest.json").write_text(
        json.dumps(
            {
                "asset_id": asset.asset_id,
                "title": payload.get("title", asset.metadata.get("title", asset.asset_id)),
                "output_name": bundle_name,
                "files": ["index.html", "styles.css", "tokens.json"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return bundle_dir
