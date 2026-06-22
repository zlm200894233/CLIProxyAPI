from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from itertools import count
from pathlib import Path
from uuid import UUID

import pytest

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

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
    uuid_values = (
        UUID("11111111-1111-4111-8111-111111111111"),
        UUID("22222222-2222-4222-8222-222222222222"),
    )
    uuid_calls = count()

    class FixedDateTime:
        @staticmethod
        def now(tz=None):
            return fixed_timestamp

    def fake_uuid4():
        return uuid_values[next(uuid_calls)]

    monkeypatch.setattr(asset_store_module, "datetime", FixedDateTime)
    monkeypatch.setattr(asset_store_module, "uuid4", fake_uuid4)

    store.save_source_text(asset.asset_id, "first version")
    store.save_source_text(asset.asset_id, "second version")

    history_dir = tmp_path / "assets" / asset.asset_id / "history"
    history_files = list(history_dir.glob("*.mmd"))
    assert len(history_files) == 2
    assert {path.read_text(encoding="utf-8") for path in history_files} == {
        "first version",
        "second version",
    }
    assert len({path.name for path in history_files}) == 2
    assert all(path.name.startswith("20260621T120000.000000Z-") for path in history_files)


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


@pytest.mark.parametrize(
    ("field_name", "stored_path"),
    [
        ("source_path", "../outside.txt"),
        ("source_path", "source/../../meta.json"),
        ("preview_path", "preview/../source/main.mmd"),
    ],
)
def test_load_asset_rejects_traversal_paths_from_meta_json(tmp_path, field_name, stored_path):
    store = AssetStore(tmp_path / "assets")
    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )

    meta_path = tmp_path / "assets" / asset.asset_id / "meta.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    data[field_name] = stored_path
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="Stored asset path"):
        store.load_asset(asset.asset_id)


@pytest.mark.parametrize("stored_path", ["../outside.txt", "source/../../meta.json"])
def test_save_source_text_rejects_traversal_source_paths(tmp_path, stored_path):
    store = AssetStore(tmp_path / "assets")
    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )

    meta_path = tmp_path / "assets" / asset.asset_id / "meta.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    data["source_path"] = stored_path
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="Stored asset path"):
        store.save_source_text(asset.asset_id, "blocked")


@pytest.mark.parametrize("stored_path", ["../outside.svg", "export/../../meta.json"])
def test_load_asset_rejects_traversal_export_paths(tmp_path, stored_path):
    store = AssetStore(tmp_path / "assets")
    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )

    meta_path = tmp_path / "assets" / asset.asset_id / "meta.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    data["exports"] = [stored_path]
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="Stored asset path"):
        store.load_asset(asset.asset_id)



def test_load_asset_rejects_traversal_asset_id(tmp_path):
    store = AssetStore(tmp_path / "assets")
    escaped_dir = tmp_path / "escaped"
    (escaped_dir / "source").mkdir(parents=True)
    (escaped_dir / "preview").mkdir(parents=True)
    (escaped_dir / "history").mkdir(parents=True)
    (escaped_dir / "meta.json").write_text(
        json.dumps(
            {
                "asset_id": "../escaped",
                "kind": "mermaid",
                "source_format": "mmd",
                "source_path": "source/main.mmd",
                "preview_path": "preview/main.svg",
                "exports": [],
                "metadata": {},
                "lineage": [],
                "status": "draft",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (escaped_dir / "source" / "main.mmd").write_text("flowchart TD", encoding="utf-8")
    (escaped_dir / "preview" / "main.svg").write_text("<svg viewBox='0 0 1 1'></svg>", encoding="utf-8")

    with pytest.raises(ValueError, match="asset_id"):
        store.load_asset("../escaped")



def test_load_asset_rejects_traversal_asset_id_from_meta_json(tmp_path):
    store = AssetStore(tmp_path / "assets")
    asset = store.create_asset(
        name="router-diagram",
        kind="mermaid",
        source_format="mmd",
    )

    escaped_dir = tmp_path / "escaped"
    (escaped_dir / "source").mkdir(parents=True)
    (escaped_dir / "preview").mkdir(parents=True)
    (escaped_dir / "source" / "main.mmd").write_text("flowchart TD", encoding="utf-8")
    (escaped_dir / "preview" / "main.svg").write_text("<svg viewBox='0 0 1 1'></svg>", encoding="utf-8")

    meta_path = tmp_path / "assets" / asset.asset_id / "meta.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    data["asset_id"] = "../escaped"
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with pytest.raises(ValueError, match="asset_id"):
        store.load_asset(asset.asset_id)
