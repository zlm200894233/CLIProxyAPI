from pathlib import Path

from graphics_mcp.config import get_settings


def test_get_settings_defaults_to_unified_data_root(monkeypatch):
    monkeypatch.delenv("GRAPHICS_MCP_REPO_ROOT", raising=False)
    monkeypatch.delenv("GRAPHICS_MCP_ASSETS_ROOT", raising=False)
    monkeypatch.delenv("CLIPROXY_IMAGE_DATA_ROOT", raising=False)
    monkeypatch.delenv("CLIPROXY_IMAGE_OUTPUT_DIR", raising=False)
    monkeypatch.delenv("CLIPROXY_BASE_URL", raising=False)
    monkeypatch.delenv("CLIPROXY_API_KEY", raising=False)
    monkeypatch.delenv("CLIPROXY_IMAGE_MODEL", raising=False)

    settings = get_settings()

    assert settings.repo_root == Path(__file__).resolve().parents[3]
    assert settings.data_root.as_posix() == "E:/MyData/ClaudeCode/cliproxy-image"
    assert settings.assets_root.as_posix() == "E:/MyData/ClaudeCode/cliproxy-image/assets"
    assert settings.generated_images_root.as_posix() == "E:/MyData/ClaudeCode/cliproxy-image/generated-images"
    assert settings.cliproxy_base_url == "http://127.0.0.1:8317"
    assert settings.cliproxy_image_model == "gpt-image-2"


def test_get_settings_honors_test_asset_override(monkeypatch, tmp_path):
    monkeypatch.setenv("GRAPHICS_MCP_REPO_ROOT", "   ")
    monkeypatch.setenv("CLIPROXY_IMAGE_DATA_ROOT", str(tmp_path / "runtime-root"))
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "test-assets"))
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))
    monkeypatch.setenv("CLIPROXY_BASE_URL", "http://127.0.0.1:9999")
    monkeypatch.setenv("CLIPROXY_API_KEY", "test-key")
    monkeypatch.setenv("CLIPROXY_IMAGE_MODEL", "custom-model")

    settings = get_settings()

    assert settings.repo_root == Path(__file__).resolve().parents[3]
    assert settings.assets_root == tmp_path / "test-assets"
    assert settings.generated_images_root == tmp_path / "generated-images"
    assert settings.cliproxy_base_url == "http://127.0.0.1:9999"
    assert settings.cliproxy_api_key == "test-key"
    assert settings.cliproxy_image_model == "custom-model"


def test_get_settings_honors_repo_root_override(monkeypatch, tmp_path):
    monkeypatch.setenv("GRAPHICS_MCP_REPO_ROOT", str(tmp_path / "repo-root"))

    settings = get_settings()

    assert settings.repo_root == tmp_path / "repo-root"


def test_get_settings_trims_repo_root_override(monkeypatch, tmp_path):
    monkeypatch.setenv("GRAPHICS_MCP_REPO_ROOT", f"  {tmp_path / 'repo-root'}  ")

    settings = get_settings()

    assert settings.repo_root == tmp_path / "repo-root"
