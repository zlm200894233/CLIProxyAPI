from __future__ import annotations

from xml.etree import ElementTree as ET


def render_svg_preview(source_text: str) -> str:
    preview = source_text.strip()
    if preview:
        return preview
    return "<svg xmlns='http://www.w3.org/2000/svg'></svg>"


def validate_svg_preview(source_text: str) -> bool:
    try:
        root = ET.fromstring(source_text)
    except ET.ParseError:
        return False

    return root.tag == "svg" or root.tag.endswith("}svg")
