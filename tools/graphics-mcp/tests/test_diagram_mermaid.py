from pathlib import Path

import pytest

from graphics_mcp.server import edit_mermaid_diagram, generate_mermaid_diagram, layout_diagram_nodes, route_diagram_edges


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


def test_layout_diagram_nodes_rejects_non_positive_columns():
    with pytest.raises(ValueError, match="columns must be a positive integer"):
        layout_diagram_nodes([{"id": "client", "label": "Client"}], columns=0)


def test_route_diagram_edges_uses_laid_out_nodes():
    nodes = [
        {"id": "client", "label": "Client", "x": 80, "y": 80},
        {"id": "proxy", "label": "CLIProxyAPI", "x": 320, "y": 80},
    ]
    edges = [{"source": "client", "target": "proxy", "label": "HTTP"}]

    routed = route_diagram_edges(nodes, edges)
    assert routed[0]["points"][0]["x"] == 160
    assert routed[0]["points"][1]["x"] == 240


@pytest.mark.parametrize(
    ("edges", "message"),
    [
        ([{"target": "proxy"}], "missing source field"),
        ([{"source": "client"}], "missing target field"),
        ([{"source": "missing", "target": "proxy"}], "missing source node 'missing'"),
        ([{"source": "client", "target": "missing"}], "missing target node 'missing'"),
    ],
)
def test_route_diagram_edges_rejects_invalid_edges(edges, message):
    nodes = [{"id": "client", "label": "Client", "x": 80, "y": 80}, {"id": "proxy", "label": "CLIProxyAPI", "x": 320, "y": 80}]

    with pytest.raises(ValueError, match=message):
        route_diagram_edges(nodes, edges)


def test_generate_mermaid_diagram_escapes_text_and_preview_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title='Request <Flow> & "Check"',
        nodes=[
            {"id": "client", "label": 'Client [A] & B'},
            {"id": "proxy", "label": 'CLIProxyAPI | gateway'},
            {"id": "model", "label": 'Model > Engine'},
        ],
        edges=[
            {"source": "client", "target": "proxy", "label": 'HTTP <-> HTTPS'},
            {"source": "proxy", "target": "model", "label": 'Upstream | primary'},
        ],
    )

    source = Path(created["source_path"]).read_text(encoding="utf-8")
    preview = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert '%% Request &lt;Flow&gt; &amp; &quot;Check&quot;' in source
    assert 'client["Client &#91;A&#93; &amp; B"]' in source
    assert 'proxy["CLIProxyAPI &#124; gateway"]' in source
    assert 'client -->|HTTP &lt;-&gt; HTTPS| proxy' in source
    assert 'Upstream &#124; primary' in source
    assert '&lt;Flow&gt;' in preview
    assert 'Client [A] & B' not in preview
    assert 'Client [A] &amp; B' in preview


def test_generate_mermaid_diagram_sanitizes_node_identifiers(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client app", "label": "Client"},
            {"id": "proxy/api", "label": "Proxy"},
            {"id": "proxy api", "label": "Proxy Copy"},
        ],
        edges=[
            {"source": "client app", "target": "proxy/api", "label": "HTTP"},
            {"source": "proxy/api", "target": "proxy api", "label": "Retry"},
        ],
    )

    source = Path(created["source_path"]).read_text(encoding="utf-8")

    assert 'client app["Client"]' not in source
    assert 'proxy/api["Proxy"]' not in source
    assert 'm_client_app["Client"]' in source
    assert 'm_proxy_api["Proxy"]' in source
    assert 'm_proxy_api_2["Proxy Copy"]' in source
    assert 'm_client_app -->|HTTP| m_proxy_api' in source
    assert 'm_proxy_api -->|Retry| m_proxy_api_2' in source


@pytest.mark.parametrize(
    ("edges", "message"),
    [
        ([{"target": "proxy"}], "missing source field"),
        ([{"source": "client"}], "missing target field"),
        ([{"source": "missing", "target": "proxy"}], "missing source node 'missing'"),
        ([{"source": "client", "target": "missing"}], "missing target node 'missing'"),
    ],
)
def test_generate_mermaid_diagram_rejects_invalid_edges(tmp_path, monkeypatch, edges, message):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    with pytest.raises(ValueError, match=message):
        generate_mermaid_diagram(
            name="request-flow",
            title="Request Flow",
            nodes=[{"id": "client", "label": "Client"}, {"id": "proxy", "label": "CLIProxyAPI"}],
            edges=edges,
        )


def test_edit_mermaid_diagram_updates_asset_in_place_and_accepts_empty_values(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Original",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "CLIProxyAPI"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    edited = edit_mermaid_diagram(
        asset_id=created["asset_id"],
        title="",
        nodes=[],
        edges=[],
    )

    assert edited["asset_id"] == created["asset_id"]
    assert edited["metadata"]["title"] == ""
    assert edited["metadata"]["diagram_spec"]["nodes"] == []
    assert edited["metadata"]["diagram_spec"]["edges"] == []
    assert edited["lineage"] == created["lineage"]

    source = Path(edited["source_path"]).read_text(encoding="utf-8")
    assert source.startswith("flowchart TD\n  %% \n")
    assert 'client[' not in source


@pytest.mark.parametrize(
    ("edges", "message"),
    [
        ([{"target": "proxy"}], "missing source field"),
        ([{"source": "client"}], "missing target field"),
        ([{"source": "missing", "target": "proxy"}], "missing source node 'missing'"),
        ([{"source": "client", "target": "missing"}], "missing target node 'missing'"),
    ],
)
def test_edit_mermaid_diagram_rejects_invalid_edges(tmp_path, monkeypatch, edges, message):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Original",
        nodes=[{"id": "client", "label": "Client"}, {"id": "proxy", "label": "CLIProxyAPI"}],
        edges=[{"source": "client", "target": "proxy"}],
    )

    with pytest.raises(ValueError, match=message):
        edit_mermaid_diagram(asset_id=created["asset_id"], edges=edges)
