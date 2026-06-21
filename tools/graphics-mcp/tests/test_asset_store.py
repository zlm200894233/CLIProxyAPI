from __future__ import annotations

from datetime import UTC, datetime

from graphics_mcp import asset_store as asset_store_module
from graphics_mcp.asset_store import AssetStore


def test_create_asset_builds_expected_directories_and_relative_paths(tmp_path):
    store = AssetStore(tmp_path / "assets")

    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )

    asset_dir = tmp_path / "assets" / asset.asset_id
    assert asset_dir.is_dir()
    assert (asset_dir / "source").is_dir()
    assert (asset_dir / "preview").is_dir()
    assert (asset_dir / "export").is_dir()
    assert (asset_dir / "history").is_dir()
    assert (asset_dir / "meta.json").exists()
    assert asset.kind == "mermaid"
    assert asset.source_path == "source/main.mmd"
    assert asset.preview_path == "preview/main.svg"


def test_save_source_text_creates_unique_history_snapshots(tmp_path, monkeypatch):
    store = AssetStore(tmp_path / "assets")
    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )

    fixed_timestamp = datetime(2026, 6, 21, 12, 0, 0, tzinfo=UTC)

    class FixedDateTime:
        @staticmethod
        def now(tz=None):
            return fixed_timestamp

    monkeypatch.setattr(asset_store_module, "datetime", FixedDateTime)

    store.save_source_text(asset.asset_id, "first version")
    store.save_source_text(asset.asset_id, "second version")

    history_files = sorted((tmp_path / "assets" / asset.asset_id / "history").glob("*.mmd"))
    assert len(history_files) == 2
    assert history_files[0].read_text(encoding="utf-8") == "first version"
    assert history_files[1].read_text(encoding="utf-8") == "second version"


def test_load_asset_uses_store_root_after_assets_directory_moves(tmp_path):
    store = AssetStore(tmp_path / "assets")
    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )
    store.save_source_text(asset.asset_id, "original")

    moved_assets_root = tmp_path / "moved-assets"
    (tmp_path / "assets").rename(moved_assets_root)

    moved_store = AssetStore(moved_assets_root)
    reloaded_asset = moved_store.load_asset(asset.asset_id)

    assert reloaded_asset.source_path == "source/main.mmd"
    assert reloaded_asset.preview_path == "preview/main.svg"

    moved_store.save_source_text(asset.asset_id, "after move")

    source_path = moved_assets_root / asset.asset_id / "source" / "main.mmd"
    assert source_path.read_text(encoding="utf-8") == "after move"
    assert [loaded.asset_id for loaded in moved_store.list_assets()] == [asset.asset_id]
