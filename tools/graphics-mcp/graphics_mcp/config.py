from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


DEFAULT_DATA_ROOT = Path("E:/MyData/ClaudeCode/cliproxy-image")
DEFAULT_BASE_URL = "http://127.0.0.1:8317"
DEFAULT_IMAGE_MODEL = "gpt-image-2"


@dataclass(frozen=True)
class Settings:
    repo_root: Path
    data_root: Path
    assets_root: Path
    generated_images_root: Path
    cliproxy_base_url: str
    cliproxy_api_key: str
    cliproxy_image_model: str


def _get_env_path(name: str, default: Path) -> Path:
    value = os.environ.get(name, "").strip()
    return Path(value) if value else default


def _get_env_text(name: str, default: str) -> str:
    value = os.environ.get(name, "").strip()
    return value or default


def get_settings() -> Settings:
    repo_root = _get_env_path(
        "GRAPHICS_MCP_REPO_ROOT",
        Path(__file__).resolve().parents[3],
    )
    data_root = _get_env_path("CLIPROXY_IMAGE_DATA_ROOT", DEFAULT_DATA_ROOT)
    assets_root = _get_env_path("GRAPHICS_MCP_ASSETS_ROOT", data_root / "assets")
    generated_images_root = _get_env_path(
        "CLIPROXY_IMAGE_OUTPUT_DIR",
        data_root / "generated-images",
    )
    cliproxy_base_url = _get_env_text("CLIPROXY_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    cliproxy_api_key = os.environ.get("CLIPROXY_API_KEY", "").strip()
    cliproxy_image_model = _get_env_text("CLIPROXY_IMAGE_MODEL", DEFAULT_IMAGE_MODEL)
    return Settings(
        repo_root=repo_root,
        data_root=data_root,
        assets_root=assets_root,
        generated_images_root=generated_images_root,
        cliproxy_base_url=cliproxy_base_url,
        cliproxy_api_key=cliproxy_api_key,
        cliproxy_image_model=cliproxy_image_model,
    )
