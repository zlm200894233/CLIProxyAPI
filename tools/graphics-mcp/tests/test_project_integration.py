from __future__ import annotations

from pathlib import Path
import json


EXPECTED_SKILLS = [
    "graphics",
    "svg-icon",
    "logo-vector",
    "diagram",
    "architecture-diagram",
    "mermaid-diagram",
    "excalidraw-diagram",
    "drawio-diagram",
    "ui-figma",
    "ui-mockup",
    "scientific-figure",
]


def test_project_registration_uses_cliproxy_image_name():
    root = Path(__file__).resolve().parents[3]
    payload = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))

    assert "cliproxy-image" in payload["servers"]
    assert "graphics-mcp" not in payload["servers"]

    from graphics_mcp.server import mcp

    assert mcp.name == "cliproxy-image"

    readme = (root / "tools" / "graphics-mcp" / "README.md").read_text(encoding="utf-8")
    assert "cliproxy-image" in readme
    assert "E:/MyData/ClaudeCode/cliproxy-image" in readme


def test_project_registration_files_and_skills_are_present():
    root = Path(__file__).resolve().parents[3]

    assert (root / ".mcp.json").is_file()

    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    assert ".claude/*" in gitignore
    assert "!.claude/skills/" in gitignore or "! .claude/skills/" in gitignore

    readme = (root / "tools" / "graphics-mcp" / "README.md").read_text(encoding="utf-8")
    assert ".mcp.json" in readme
    assert ".claude/skills" in readme
    assert "graphics_mcp" in readme

    skills_root = root / ".claude" / "skills"
    for skill_name in EXPECTED_SKILLS:
        skill_file = skills_root / skill_name / "SKILL.md"
        assert skill_file.is_file(), skill_file


def test_readme_documents_both_usage_styles():
    root = Path(__file__).resolve().parents[3]
    readme = (root / "tools" / "graphics-mcp" / "README.md").read_text(encoding="utf-8")

    assert "generate_image(...)" in readme
    assert "cliproxy-image" in readme
    assert "E:/MyData/ClaudeCode/cliproxy-image/assets" in readme
    assert "E:/MyData/ClaudeCode/cliproxy-image/generated-images" in readme



def test_project_registration_pins_runtime_storage_to_e_drive():
    root = Path(__file__).resolve().parents[3]
    payload = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))

    env = payload["servers"]["cliproxy-image"]["env"]
    assert env["CLIPROXY_IMAGE_DATA_ROOT"] == "E:/MyData/ClaudeCode/cliproxy-image"
    assert env["GRAPHICS_MCP_ASSETS_ROOT"] == "E:/MyData/ClaudeCode/cliproxy-image/assets"
    assert env["CLIPROXY_IMAGE_OUTPUT_DIR"] == "E:/MyData/ClaudeCode/cliproxy-image/generated-images"
    assert env["PYTHONPYCACHEPREFIX"] == "E:/MyData/ClaudeCode/cliproxy-image/pycache"
    assert env["MPLCONFIGDIR"] == "E:/MyData/ClaudeCode/cliproxy-image/matplotlib"
    assert env["TMP"] == "E:/MyData/ClaudeCode/cliproxy-image/tmp"
    assert env["TEMP"] == "E:/MyData/ClaudeCode/cliproxy-image/tmp"
    assert env["TMPDIR"] == "E:/MyData/ClaudeCode/cliproxy-image/tmp"
