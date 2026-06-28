from __future__ import annotations

import base64
import re
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

import requests

from graphics_mcp.config import get_settings


class ImageToolError(RuntimeError):
    pass


def _sanitize_file_stem(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-._")
    return cleaned[:80] or "image"


def _resolve_output_dir(output_dir: str | None, default_output_dir: Path) -> Path:
    if output_dir is None:
        path = default_output_dir.expanduser()
    else:
        path = Path(output_dir).expanduser()
        if not path.is_absolute():
            path = default_output_dir.expanduser() / path
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ImageToolError(f"CLIProxyAPI image output directory failed: {exc}") from exc
    return path


def _build_output_path(prompt: str, output_name: str | None, output_dir: Path) -> Path:
    if output_name:
        stem = _sanitize_file_stem(Path(output_name).stem)
    else:
        stem = _sanitize_file_stem(prompt)
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    unique_suffix = uuid4().hex[:8]
    return output_dir / f"{timestamp}-{stem}-{unique_suffix}.png"


def _decode_image_bytes(response_json: Any) -> bytes:
    if not isinstance(response_json, dict):
        raise ImageToolError("CLIProxyAPI image response returned non-object JSON.")
    data = response_json.get("data")
    if not isinstance(data, list) or not data:
        raise ImageToolError("CLIProxyAPI image response does not contain data[0].")
    first = data[0]
    if not isinstance(first, dict):
        raise ImageToolError("CLIProxyAPI image response data[0] is not an object.")
    b64_value = first.get("b64_json")
    if not isinstance(b64_value, str) or not b64_value.strip():
        raise ImageToolError("CLIProxyAPI image response is missing b64_json image data.")
    try:
        return base64.b64decode(b64_value, validate=True)
    except Exception as exc:
        raise ImageToolError(f"CLIProxyAPI returned invalid base64 image data: {exc}") from exc


def _request_image(prompt: str, size: str, model: str, base_url: str, api_key: str) -> dict[str, Any]:
    endpoint = f"{base_url}/v1/images/generations"
    payload = {
        "model": model,
        "prompt": prompt,
        "size": size,
        "n": 1,
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
    }
    try:
        response = requests.post(endpoint, json=payload, headers=headers)
    except requests.RequestException as exc:
        raise ImageToolError(f"CLIProxyAPI image request failed: {exc}") from exc

    if response.status_code >= 400:
        raise ImageToolError(f"CLIProxyAPI returned HTTP {response.status_code}: {response.text[:500]}")

    try:
        return response.json()
    except ValueError as exc:
        raise ImageToolError(f"CLIProxyAPI returned non-JSON response: {response.text[:500]}") from exc


def generate_image(
    prompt: str,
    size: str = "1024x1024",
    model: str | None = None,
    output_name: str | None = None,
    output_dir: str | None = None,
) -> dict[str, str]:
    settings = get_settings()
    if not settings.cliproxy_api_key:
        raise ImageToolError("CLIPROXY_API_KEY is not set. Use an API key from CLIProxyAPI config.yaml api-keys.")
    if not prompt or not prompt.strip():
        raise ImageToolError("prompt is required")

    selected_model = (model or "").strip() or settings.cliproxy_image_model
    target_dir = _resolve_output_dir(output_dir, settings.generated_images_root)
    target_path = _build_output_path(prompt, output_name, target_dir)

    response_json = _request_image(
        prompt=prompt.strip(),
        size=size.strip(),
        model=selected_model,
        base_url=settings.cliproxy_base_url,
        api_key=settings.cliproxy_api_key,
    )
    image_bytes = _decode_image_bytes(response_json)
    try:
        target_path.write_bytes(image_bytes)
    except OSError as exc:
        raise ImageToolError(f"CLIProxyAPI failed to write image file: {exc}") from exc

    return {
        "file_path": str(target_path),
        "model": selected_model,
        "size": size.strip(),
    }


def generate_visual_draft(prompt: str, output_name: str | None = None) -> dict[str, str]:
    return generate_image(prompt=prompt, output_name=output_name)
