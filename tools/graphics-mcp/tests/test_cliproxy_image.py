import base64
from pathlib import Path
from unittest.mock import Mock, patch

from graphics_mcp.adapters.cliproxy_image import ImageToolError
from graphics_mcp.server import generate_image

PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO7Z0XcAAAAASUVORK5CYII="
)


def _set_stable_env(monkeypatch):
    monkeypatch.setenv("CLIPROXY_API_KEY", "test-key")
    monkeypatch.delenv("CLIPROXY_IMAGE_MODEL", raising=False)
    monkeypatch.delenv("CLIPROXY_BASE_URL", raising=False)
    monkeypatch.delenv("CLIPROXY_IMAGE_DATA_ROOT", raising=False)


def _mock_success_response():
    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "data": [{"b64_json": base64.b64encode(PNG_BYTES).decode("ascii")}],
    }
    return response


def test_generate_image_posts_to_cliproxy_and_saves_png(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path))

    response = _mock_success_response()

    with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response) as post:
        result = generate_image(prompt="blue square", size="1024x1024")

    assert Path(result["file_path"]).is_file()
    assert result["model"] == "gpt-image-2"
    assert result["size"] == "1024x1024"
    post.assert_called_once()
    payload = post.call_args.kwargs["json"]
    assert payload == {
        "model": "gpt-image-2",
        "prompt": "blue square",
        "size": "1024x1024",
        "n": 1,
    }


def test_generate_image_uses_unique_filename_for_same_second(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path))

    response = _mock_success_response()

    with patch("graphics_mcp.adapters.cliproxy_image.time.strftime", return_value="20260101-010101"):
        with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response):
            first = generate_image(prompt="blue square", output_name="figure.png")
            second = generate_image(prompt="blue square", output_name="figure.png")

    assert first["file_path"] != second["file_path"]
    assert Path(first["file_path"]).is_file()
    assert Path(second["file_path"]).is_file()


def test_generate_image_wraps_output_dir_creation_errors(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "nested"))

    response = _mock_success_response()

    with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response):
        with patch("pathlib.Path.mkdir", side_effect=PermissionError("no mkdir")):
            try:
                generate_image(prompt="blue square")
            except ImageToolError as exc:
                assert "CLIProxyAPI image output directory failed" in str(exc)
            else:
                raise AssertionError("Expected ImageToolError for mkdir failure")


def test_generate_image_wraps_write_errors(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path))

    response = _mock_success_response()

    with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response):
        with patch("pathlib.Path.write_bytes", side_effect=PermissionError("no write")):
            try:
                generate_image(prompt="blue square")
            except ImageToolError as exc:
                assert "failed to write image file" in str(exc)
            else:
                raise AssertionError("Expected ImageToolError for write failure")


def test_generate_image_rejects_non_object_json(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path))

    response = Mock()
    response.status_code = 200
    response.json.return_value = []

    with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response):
        try:
            generate_image(prompt="blue square")
        except ImageToolError as exc:
            assert "non-object JSON" in str(exc)
        else:
            raise AssertionError("Expected ImageToolError for non-object JSON")


def test_generate_image_treats_whitespace_model_override_as_blank(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setenv("CLIPROXY_IMAGE_MODEL", "configured-default")

    response = _mock_success_response()

    with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response) as post:
        result = generate_image(prompt="blue square", model="   ")

    assert result["model"] == "configured-default"
    assert post.call_args.kwargs["json"]["model"] == "configured-default"


def test_generate_image_resolves_relative_output_dir_under_generated_images_root(tmp_path, monkeypatch):
    _set_stable_env(monkeypatch)
    monkeypatch.setenv("CLIPROXY_IMAGE_OUTPUT_DIR", str(tmp_path / "generated-images"))

    response = _mock_success_response()

    with patch("graphics_mcp.adapters.cliproxy_image.requests.post", return_value=response):
        result = generate_image(prompt="blue square", output_dir="nested")

    assert Path(result["file_path"]).parent == tmp_path / "generated-images" / "nested"



def test_generate_image_rejects_missing_api_key(monkeypatch):
    monkeypatch.delenv("CLIPROXY_API_KEY", raising=False)

    try:
        generate_image(prompt="blue square")
    except RuntimeError as exc:
        assert "CLIPROXY_API_KEY is not set" in str(exc)
    else:
        raise AssertionError("Expected RuntimeError for missing API key")
