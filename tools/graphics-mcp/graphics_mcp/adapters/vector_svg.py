from __future__ import annotations

import base64
import mimetypes
import re
from html import escape as escape_xml
from pathlib import Path
from typing import Any

from graphics_mcp.adapters.cliproxy_image import ImageToolError, generate_visual_draft
from graphics_mcp.asset_store import AssetStore
from graphics_mcp.models import GraphicAsset
from graphics_mcp.preview_svg import _safe_name as _preview_safe_name, render_preview


def _save_svg_asset(
    store: AssetStore,
    *,
    name: str,
    svg: str,
    design_intent: str,
    metadata: dict[str, Any],
) -> GraphicAsset:
    asset = store.create_asset(name=name, kind="svg", source_format="svg")
    asset.metadata.update({"design_intent": design_intent, **metadata})
    store.save_asset(asset)
    asset = store.save_source_text(asset.asset_id, svg)
    render_preview(asset)
    return asset


def _save_image_backed_svg_asset(
    store: AssetStore,
    *,
    name: str,
    raster_path: str,
    design_intent: str,
    metadata: dict[str, Any],
    width: int,
    height: int,
) -> GraphicAsset:
    asset = trace_raster_underlay_to_svg(store, name=name, image_path=raster_path, width=width, height=height)
    asset.metadata.update({
        "design_intent": design_intent,
        "image_backend": "cliproxy-image2",
        "source_raster_path": raster_path,
        **metadata,
    })
    store.save_asset(asset)
    return store.load_asset(asset.asset_id)


def _icon_background(shape: str, primary_color: str, accent_color: str) -> str:
    if shape == "circle":
        return (
            f'<circle cx="128" cy="128" r="112" fill="{escape_xml(primary_color, quote=True)}" />'
            f'<circle cx="128" cy="128" r="84" fill="{escape_xml(accent_color, quote=True)}" opacity="0.22" />'
        )
    return (
        f'<rect x="24" y="24" width="208" height="208" rx="48" fill="{escape_xml(primary_color, quote=True)}" />'
        f'<circle cx="176" cy="80" r="36" fill="{escape_xml(accent_color, quote=True)}" opacity="0.24" />'
    )


def generate_svg_icon_asset(
    store: AssetStore,
    *,
    name: str,
    label: str,
    shape: str,
    primary_color: str,
    accent_color: str,
) -> GraphicAsset:
    prompt = (
        f"Create a clean app icon for {name!r} with label {label!r}. "
        f"Style: {shape}, primary color {primary_color}, accent color {accent_color}."
    )
    try:
        draft = generate_visual_draft(prompt=prompt, output_name=f"{name}-draft")
    except ImageToolError:
        draft = None

    if draft and isinstance(draft.get("file_path"), str):
        return _save_image_backed_svg_asset(
            store,
            name=name,
            raster_path=draft["file_path"],
            design_intent="icon",
            metadata={
                "shape": shape,
                "primary_color": primary_color,
                "accent_color": accent_color,
                "source_image_model": draft.get("model"),
                "source_image_size": draft.get("size"),
            },
            width=256,
            height=256,
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256" role="img" aria-labelledby="title">
  <title>{escape_xml(name)}</title>
  {_icon_background(shape, primary_color, accent_color)}
  <text x="128" y="148" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="84" font-weight="700" fill="#ffffff">{escape_xml(label)}</text>
</svg>'''
    return _save_svg_asset(
        store,
        name=name,
        svg=svg,
        design_intent="icon",
        metadata={
            "shape": shape,
            "primary_color": primary_color,
            "accent_color": accent_color,
        },
    )


def generate_svg_logo_asset(
    store: AssetStore,
    *,
    name: str,
    wordmark: str,
    primary_color: str,
    accent_color: str,
) -> GraphicAsset:
    prompt = (
        f"Create a minimal brand logo for {name!r} with the wordmark {wordmark!r}. "
        f"Use primary color {primary_color} and accent color {accent_color}."
    )
    try:
        draft = generate_visual_draft(prompt=prompt, output_name=f"{name}-draft")
    except ImageToolError:
        draft = None

    if draft and isinstance(draft.get("file_path"), str):
        return _save_image_backed_svg_asset(
            store,
            name=name,
            raster_path=draft["file_path"],
            design_intent="logo",
            metadata={
                "wordmark": wordmark,
                "primary_color": primary_color,
                "accent_color": accent_color,
                "source_image_model": draft.get("model"),
                "source_image_size": draft.get("size"),
            },
            width=512,
            height=192,
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="192" viewBox="0 0 512 192" role="img" aria-labelledby="title">
  <title>{escape_xml(name)}</title>
  <rect x="24" y="24" width="120" height="120" rx="28" fill="{escape_xml(primary_color, quote=True)}" />
  <circle cx="84" cy="84" r="24" fill="{escape_xml(accent_color, quote=True)}" />
  <rect x="176" y="52" width="288" height="18" rx="9" fill="{escape_xml(accent_color, quote=True)}" opacity="0.8" />
  <text x="176" y="120" font-family="Inter, Arial, sans-serif" font-size="64" font-weight="700" fill="{escape_xml(primary_color, quote=True)}">{escape_xml(wordmark)}</text>
</svg>'''
    return _save_svg_asset(
        store,
        name=name,
        svg=svg,
        design_intent="logo",
        metadata={
            "wordmark": wordmark,
            "primary_color": primary_color,
            "accent_color": accent_color,
        },
    )


def generate_svg_illustration_asset(
    store: AssetStore,
    *,
    name: str,
    title: str,
    subtitle: str = "",
    primary_color: str = "#111827",
    accent_color: str = "#60a5fa",
) -> GraphicAsset:
    prompt = (
        f"Create a polished editorial illustration for {title!r}. "
        f"Subtitle: {subtitle!r}. Use primary color {primary_color} and accent color {accent_color}."
    )
    try:
        draft = generate_visual_draft(prompt=prompt, output_name=f"{name}-draft")
    except ImageToolError:
        draft = None

    if draft and isinstance(draft.get("file_path"), str):
        return _save_image_backed_svg_asset(
            store,
            name=name,
            raster_path=draft["file_path"],
            design_intent="illustration",
            metadata={
                "title": title,
                "subtitle": subtitle,
                "primary_color": primary_color,
                "accent_color": accent_color,
                "source_image_model": draft.get("model"),
                "source_image_size": draft.get("size"),
            },
            width=960,
            height=540,
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540" role="img" aria-labelledby="title desc">
  <title>{escape_xml(title)}</title>
  <desc>{escape_xml(subtitle or title)}</desc>
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{escape_xml(primary_color, quote=True)}" />
      <stop offset="100%" stop-color="{escape_xml(accent_color, quote=True)}" />
    </linearGradient>
  </defs>
  <rect width="960" height="540" rx="48" fill="url(#bg)" />
  <circle cx="168" cy="140" r="72" fill="#ffffff" opacity="0.14" />
  <circle cx="800" cy="128" r="108" fill="#ffffff" opacity="0.08" />
  <path d="M140 392 C252 292, 370 266, 480 316 C590 366, 714 362, 820 260" fill="none" stroke="#ffffff" stroke-width="18" stroke-linecap="round" stroke-linejoin="round" opacity="0.88" />
  <rect x="120" y="340" width="220" height="104" rx="28" fill="#ffffff" opacity="0.18" />
  <rect x="396" y="232" width="220" height="212" rx="36" fill="#ffffff" opacity="0.2" />
  <rect x="682" y="304" width="160" height="120" rx="24" fill="#ffffff" opacity="0.16" />
  <text x="120" y="106" font-family="Inter, Arial, sans-serif" font-size="58" font-weight="700" fill="#ffffff">{escape_xml(title)}</text>
  <text x="120" y="160" font-family="Inter, Arial, sans-serif" font-size="28" font-weight="500" fill="#ffffff" opacity="0.88">{escape_xml(subtitle)}</text>
</svg>'''
    return _save_svg_asset(
        store,
        name=name,
        svg=svg,
        design_intent="illustration",
        metadata={
            "title": title,
            "subtitle": subtitle,
            "primary_color": primary_color,
            "accent_color": accent_color,
        },
    )


def edit_svg_asset_source(store: AssetStore, *, asset_id: str, replacements: dict[str, str]) -> GraphicAsset:
    asset = store.load_asset(asset_id)
    source = asset.source_file(store.assets_root).read_text(encoding="utf-8")
    for old, new in replacements.items():
        source = source.replace(old, new)
    asset = store.save_source_text(asset.asset_id, source)
    render_preview(asset)
    return store.load_asset(asset.asset_id)


def optimize_svg_asset_source(store: AssetStore, *, asset_id: str) -> GraphicAsset:
    asset = store.load_asset(asset_id)
    source = asset.source_file(store.assets_root).read_text(encoding="utf-8")
    source = re.sub(r">\s+<", "><", source.strip())
    source = re.sub(r"\s{2,}", " ", source)
    asset = store.save_source_text(asset.asset_id, source)
    render_preview(asset)
    return store.load_asset(asset.asset_id)


def _inject_svg_dimensions(source: str, width: int, height: int) -> str:
    match = re.search(r"<svg\b[^>]*?/?>", source, re.IGNORECASE)
    if not match:
        return source

    svg_tag = match.group(0)
    attrs: list[str] = []
    if 'width=' not in svg_tag:
        attrs.append(f'width="{width}"')
    if 'height=' not in svg_tag:
        attrs.append(f'height="{height}"')
    if 'viewBox=' not in svg_tag:
        attrs.append(f'viewBox="0 0 {width} {height}"')
    if not attrs:
        return source

    tag_body = svg_tag[:-2].rstrip() if svg_tag.endswith("/>") else svg_tag[:-1].rstrip()
    tag_suffix = " />" if svg_tag.endswith("/>") else ">"
    injected_tag = f'{tag_body} {" ".join(attrs)}{tag_suffix}'
    return source[:match.start()] + injected_tag + source[match.end():]


def normalize_svg_asset_dimensions(
    store: AssetStore,
    *,
    asset_id: str,
    width: int,
    height: int,
) -> GraphicAsset:
    asset = store.load_asset(asset_id)
    source = asset.source_file(store.assets_root).read_text(encoding="utf-8")
    source = _inject_svg_dimensions(source, width, height)
    asset = store.save_source_text(asset.asset_id, source)
    render_preview(asset)
    return store.load_asset(asset.asset_id)


def extract_svg_palette_for_asset(store: AssetStore, *, asset_id: str) -> list[str]:
    asset = store.load_asset(asset_id)
    source_path = asset.source_file(store.assets_root)
    source = source_path.read_text(encoding="utf-8")
    colors = re.findall(r"#[0-9A-Fa-f]{6}", source)
    palette: list[str] = []
    for color in colors:
        normalized = color.lower()
        if normalized not in palette:
            palette.append(normalized)
    return palette


def trace_raster_underlay_to_svg(
    store: AssetStore,
    *,
    name: str,
    image_path: str,
    width: int = 256,
    height: int = 256,
) -> GraphicAsset:
    source_bytes = Path(image_path).read_bytes()
    mime, _ = mimetypes.guess_type(image_path)
    if not mime or not mime.startswith("image/"):
        mime = "image/webp" if Path(image_path).suffix.lower() == ".webp" else "image/png"
    encoded = base64.b64encode(source_bytes).decode("ascii")
    padding = 8
    inner_x = padding * 2
    inner_width = max(width - inner_x * 2, 0)
    inner_y = padding * 2
    inner_height = max(height - inner_y * 2, 0)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
  <title>{escape_xml(name)}</title>
  <rect x="{padding}" y="{padding}" width="{width - padding * 2}" height="{height - padding * 2}" rx="18" fill="#ffffff" stroke="#cbd5e1" stroke-width="2" />
  <image href="data:{mime};base64,{encoded}" x="{inner_x}" y="{inner_y}" width="{inner_width}" height="{inner_height}" preserveAspectRatio="xMidYMid meet" />
</svg>'''
    return _save_svg_asset(
        store,
        name=name,
        svg=svg,
        design_intent="trace-underlay",
        metadata={
            "source_image": image_path,
            "trace_mode": "embedded-raster",
        },
    )
