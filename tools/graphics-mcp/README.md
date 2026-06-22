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
- `ui-figma`
- `ui-mockup`

These skills are intentionally tracked in git so the workflow travels with the project, while the rest of `.claude/` stays ignored.

## UI / Figma tools

- `ingest_figma_context`
- `generate_ui_spec`
- `generate_design_tokens`
- `export_ui_mockup`
- `export_ui_code_bundle`

## Scientific figure tools

- `generate_chart_spec`
- `render_scientific_plot`
- `compose_multi_panel_figure`
- `generate_figure_caption`
- `export_publication_package`

Phase 2 keeps the flow local-first: export Figma context to disk, then ingest that file through the MCP.

## Package layout

The implementation lives in `tools/graphics-mcp/graphics_mcp/`, with the CLI entrypoint in `graphics_mcp_server.py`.

## Verification

Run the package tests from `tools/graphics-mcp` with pytest.
