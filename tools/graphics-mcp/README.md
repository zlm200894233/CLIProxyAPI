# cliproxy-image

`cliproxy-image` is the repo-local MCP server for prompt-to-image generation and structured graphic asset workflows in this repository.

## Registration

This project is registered through the repo-local `.mcp.json` file at the repository root. The `cliproxy-image` entry launches `tools/graphics-mcp/graphics_mcp_server.py` with Python.

## Usage styles

`cliproxy-image` supports two complementary usage styles:

1. One-shot image generation with `generate_image(...)` such as `generate_image(prompt, size, model, output_name, output_dir)` for quick prompt-to-image requests.
2. Structured graphics workflows for editable assets, diagrams, icons, and other reusable source files.

## Runtime data

By default, runtime data is stored under `E:/MyData/ClaudeCode/cliproxy-image`.

- `E:/MyData/ClaudeCode/cliproxy-image/assets/` stores reusable source assets and intermediate files.
- `E:/MyData/ClaudeCode/cliproxy-image/generated-images/` stores rendered outputs produced by the server.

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
