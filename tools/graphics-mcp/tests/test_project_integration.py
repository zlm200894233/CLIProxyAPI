from __future__ import annotations

from pathlib import Path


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
