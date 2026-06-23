# cliproxy-image Unification Design

**Date:** 2026-06-24  
**Status:** Draft for user review

## Goal

Unify the current repo-local `graphics-mcp` and the separate `cliproxy-image` image-generation MCP into a single MCP exposed under the external name `cliproxy-image`, while preserving the existing `generate_image(...)` compatibility interface and routing visual-generation steps through cliproxy/image2.

All generated source, asset data, previews, exports, histories, and direct image outputs should live under:

- `E:/MyData/ClaudeCode/cliproxy-image`

## Context

### Current state

There are currently two separate systems:

1. **`graphics-mcp`** in this repository
   - Local stdio MCP server launched from repo-local `.mcp.json`
   - Source-first, deterministic graphic asset workflows
   - Supports SVG, diagram, UI/Figma, chart-spec, scientific plot, multi-panel figures, validation, export, preview, and asset history
   - Stores runtime assets under its configured assets root (currently local-first by default)

2. **`cliproxy-image`** at `C:/Users/Administrator/mcp-image-tools`
   - Small image-generation MCP server
   - Calls CLIProxyAPI over HTTP
   - Uses environment variables like:
     - `CLIPROXY_BASE_URL`
     - `CLIPROXY_API_KEY`
     - `CLIPROXY_IMAGE_MODEL`
     - `CLIPROXY_IMAGE_OUTPUT_DIR`
   - Exposes a `generate_image(...)` tool
   - Is optimized for prompt → image file workflows rather than editable asset pipelines

### User intent

The user wants the image2-backed capability to become the default generation backend for as many graphics workflows as reasonable, while still keeping the structured, editable graphics asset model that has already been built.

The desired end state is:

- one MCP entrypoint named `cliproxy-image`
- direct HTTP calls from the unified MCP to local cliproxy/image2
- all generated source and data stored in `E:/MyData/ClaudeCode/cliproxy-image`
- old `generate_image(...)` callers still work
- `graphics-mcp` as a separate public MCP is no longer needed as the primary entrypoint

## Recommended architecture

## 1. Public interface

Expose a single MCP server under the external name:

- `cliproxy-image`

This server should contain:

- the existing `generate_image(...)` compatibility tool
- all current graphics asset workflow tools from `graphics-mcp`

This means users can continue using the old direct-image workflow while also gaining access to:

- SVG / vector generation tools
- diagram tools
- UI / Figma tools
- scientific figure tools
- asset preview/export/validate tools

## 2. Internal backend split

Internally, keep two clear backend classes of behavior.

### A. cliproxy/image2 backend

Use direct HTTP calls to cliproxy for image generation, based on the proven request pattern already used by `C:/Users/Administrator/mcp-image-tools/image_mcp_server.py`.

This backend is responsible for:

- text prompt → image generation
- visual draft generation for higher-level graphics workflows
- receiving the returned image bytes/base64/url payloads
- normalizing them into file assets inside the unified storage root

This backend should not own asset history, preview, export, or validation logic.

### B. local structured graphics backend

Retain the current local deterministic graphics pipeline for:

- source asset creation and mutation
- asset indexing and persistence
- validation
- preview generation
- export generation
- chart / figure composition
- design token derivation
- diagram routing/layout
- scientific plot rendering from structured chart specs

This backend remains the source of truth for structured workflows.

## 3. Generation policy

Not every tool should become model-only.

### Tools that should prefer image2

These should call image2 directly or use it as their default generation backend:

- `generate_image(...)` compatibility tool
- `generate_svg_illustration`
- `generate_svg_logo`
- `generate_svg_icon`
- `export_ui_mockup`
- optional visual draft paths for diagram / figure workflows
- optional raster-first intermediate steps for trace workflows

### Tools that should remain local-first / deterministic

These should remain structured and local-first:

- `generate_chart_spec`
- `render_scientific_plot`
- `compose_multi_panel_figure`
- `generate_figure_caption`
- `generate_ui_spec`
- `generate_design_tokens`
- diagram layout/routing helpers
- `validate_graphic_asset`
- asset preview/export/history bookkeeping

This preserves the main value of the current graphics pipeline: editable, inspectable, reproducible assets.

## 4. Storage design

All runtime-generated data should be rooted under:

- `E:/MyData/ClaudeCode/cliproxy-image`

### Recommended layout

- `E:/MyData/ClaudeCode/cliproxy-image/assets/`
  - unified graphics asset store
- `E:/MyData/ClaudeCode/cliproxy-image/generated-images/`
  - compatibility outputs for old `generate_image(...)`
- `E:/MyData/ClaudeCode/cliproxy-image/cache/` (optional)
  - transient generation caches if needed later
- `E:/MyData/ClaudeCode/cliproxy-image/tmp/` (optional)
  - intermediate files if later needed

### Asset layout inside `assets/`

Keep the existing per-asset folder structure:

- `source/`
- `preview/`
- `export/`
- `history/`
- `meta.json`

### Why this root should be external to the repo

This keeps:

- generated data out of git
- runtime outputs stable across repo copies/worktrees
- one durable shared asset home for the unified MCP
- a clear separation between implementation code and user-generated assets

## 5. Naming and migration strategy

### Recommended migration approach

Keep the internal Python package structure centered on `graphics_mcp`, because that is where the mature workflow code already exists.

Do **not** immediately rewrite the package name everywhere.

Instead:

- keep the implementation package as `graphics_mcp`
- add a cliproxy image backend adapter module inside it
- change the MCP registration / entrypoint behavior so the externally visible server is named `cliproxy-image`
- preserve `generate_image(...)` as a compatibility tool inside the unified server

This minimizes risk and avoids a broad rename that would add no user value.

### Deprecation strategy

The separate `C:/Users/Administrator/mcp-image-tools` server should become a migration reference / fallback, not the long-term primary tool.

Short term:

- keep it available while validating the unified implementation
- compare request/response behavior if needed

Long term:

- route users to the unified `cliproxy-image`
- retire the standalone image-only MCP once the unified server is stable

## 6. Configuration model

The unified server should use a single configuration model for cliproxy/image2 access and storage.

### Required runtime inputs

At minimum:

- cliproxy base URL
- cliproxy API key
- image model name
- unified data root

### User-selected constraint for this design

The user wants the cliproxy connection style to behave like a fixed local endpoint rather than dynamic discovery.

So the runtime should assume a fixed local cliproxy target, based on the same pattern used by the current image MCP.

### Recommended implementation detail

Even with a fixed local default, keep a single centralized config layer rather than scattering hardcoded values across tools.

That means:

- one config source resolves cliproxy base URL
- one config source resolves image model
- one config source resolves `E:/MyData/ClaudeCode/cliproxy-image`

This preserves maintainability while still behaving like a fixed local tool.

## 7. Tool compatibility model

### Old compatibility contract

Keep the old-style direct image tool:

- `generate_image(prompt, size, model, output_name, output_dir)`

Expected behavior to preserve:

- prompt-based image generation
- file saved to disk
- return `file_path`, model, size metadata

### New workflow contract

Also expose higher-level graphics workflows in the same MCP, for example:

- source asset creation
- mockup generation
- chart/figure generation
- export / preview / validate

The design principle is:

- **one MCP name**
- **two usage styles**
  - one-shot image generation
  - structured asset workflows

## 8. Testing strategy

### A. Backend unit tests

Add tests for the new cliproxy image backend adapter:

- request payload formation
- environment/config resolution
- output directory resolution under `E:/MyData/ClaudeCode/cliproxy-image`
- image response normalization
- error handling for HTTP errors / malformed responses / oversized outputs

### B. Compatibility tests

Verify the compatibility tool still behaves as expected:

- `generate_image(...)` still produces a file path
- model override still works
- output directory override behavior is still correct

### C. Graphics workflow integration tests

Verify image2-backed workflows still land in the asset model correctly:

- image-generated draft → asset saved under unified root
- preview/export paths under the new root
- local deterministic follow-up steps still work on the resulting asset

### D. Migration tests

Verify the unified entrypoint exposes both:

- old image tool(s)
- new graphics workflow tools

### E. End-to-end manual verification

At least one live path should be exercised against local cliproxy:

- generate a direct image
- generate a higher-level visual workflow output (for example mockup or illustration)
- confirm all outputs land under `E:/MyData/ClaudeCode/cliproxy-image`

## 9. Risks and mitigations

### Risk: overfitting all graphics behavior to image2

Mitigation:
- keep structured tools local-first where determinism matters

### Risk: breaking existing `generate_image(...)` users

Mitigation:
- preserve the old tool signature and return shape
- add explicit compatibility tests

### Risk: path confusion between repo and external runtime root

Mitigation:
- one centralized settings/config layer
- explicit tests for storage root resolution

### Risk: trying to do MCP-to-MCP orchestration

Mitigation:
- do not route through the standalone image MCP at runtime
- call cliproxy directly from the unified graphics/image server

## 10. Recommended implementation sequence

1. Add a cliproxy-image backend adapter inside the graphics package
2. Add centralized runtime config for cliproxy and the external data root
3. Re-root asset storage to `E:/MyData/ClaudeCode/cliproxy-image`
4. Recreate the old `generate_image(...)` compatibility interface inside the unified server
5. Switch external MCP registration/name to `cliproxy-image`
6. Convert selected visual-generation tools to prefer image2
7. Keep structured scientific/UI/diagram tools local-first
8. Add compatibility and end-to-end verification

## Result

The final system should feel like a single upgraded `cliproxy-image` MCP:

- old pure image generation still works
- new graphics workflows are available in the same MCP
- image2 is the preferred visual generation backend
- all generated source/data live under `E:/MyData/ClaudeCode/cliproxy-image`
- structured graphics workflows remain editable, testable, and deterministic where needed
