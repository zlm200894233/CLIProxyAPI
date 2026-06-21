from pathlib import Path

from graphics_mcp.server import generate_mermaid_diagram, layout_diagram_nodes, route_diagram_edges


def test_layout_diagram_nodes_assigns_grid_positions():
    nodes = [
        {"id": "client", "label": "Client"},
        {"id": "proxy", "label": "CLIProxyAPI"},
        {"id": "model", "label": "Model"},
    ]

    laid_out = layout_diagram_nodes(nodes, columns=2, cell_width=240, cell_height=140)
    assert laid_out[0]["x"] == 80
    assert laid_out[1]["x"] == 320
    assert laid_out[2]["y"] == 220


def test_route_diagram_edges_uses_laid_out_nodes():
    nodes = [
        {"id": "client", "label": "Client", "x": 80, "y": 80},
        {"id": "proxy", "label": "CLIProxyAPI", "x": 320, "y": 80},
    ]
    edges = [{"source": "client", "target": "proxy", "label": "HTTP"}]

    routed = route_diagram_edges(nodes, edges)
    assert routed[0]["points"][0]["x"] == 160
    assert routed[0]["points"][1]["x"] == 240


def test_generate_mermaid_diagram_writes_source_and_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "CLIProxyAPI"},
            {"id": "model", "label": "Model"},
        ],
        edges=[
            {"source": "client", "target": "proxy", "label": "HTTP"},
            {"source": "proxy", "target": "model", "label": "Upstream"},
        ],
    )

    source = Path(created["source_path"]).read_text(encoding="utf-8")
    preview = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "flowchart TD" in source
    assert "client[Client]" in source
    assert "CLIProxyAPI" in preview
