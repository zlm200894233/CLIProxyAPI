from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    repo_root: Path
    assets_root: Path


def get_settings() -> Settings:
    repo_root = Path(
        os.environ.get(
            "GRAPHICS_MCP_REPO_ROOT",
            str(Path(__file__).resolve().parents[3]),
        )
    )
    assets_root = Path(
        os.environ.get(
            "GRAPHICS_MCP_ASSETS_ROOT",
            str(repo_root / "graphics" / "assets"),
        )
    )
    return Settings(repo_root=repo_root, assets_root=assets_root)
