# graphics-mcp

`graphics-mcp` is the local MCP server for graphic asset workflows in this repository.

## Registration

This project is registered through the repo-local `.mcp.json` file at the repository root. The entry launches `tools/graphics-mcp/graphics_mcp_server.py` with Python.

## Skills

Claude Code skills for common workflows live under `.claude/skills/`:

- `graphics`
- `svg-icon`
- `logo-vector`
- `diagram`
- `architecture-diagram`
- `mermaid-diagram`
- `excalidraw-diagram`
- `drawio-diagram`

These skills are intentionally tracked in git so the workflow travels with the project, while the rest of `.claude/` stays ignored.

## Package layout

The implementation lives in `tools/graphics-mcp/graphics_mcp/`, with the CLI entrypoint in `graphics_mcp_server.py`.

## Verification

Run the package tests from `tools/graphics-mcp` with pytest.
