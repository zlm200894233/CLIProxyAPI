from __future__ import annotations

import builtins
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from graphics_mcp.adapters.diagram_drawio import edit_drawio_asset, generate_drawio_asset
from graphics_mcp.adapters.diagram_excalidraw import edit_excalidraw_asset, generate_excalidraw_asset
from graphics_mcp.config import get_settings
from graphics_mcp.server import search_diagram_shapes


def test_generate_excalidraw_asset_writes_valid_document_and_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    asset = generate_excalidraw_asset(
        name="request-flow",
        title='Request <Flow> & "Check"',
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

    source = get_settings().assets_root / asset.asset_id / asset.source_path
    preview = get_settings().assets_root / asset.asset_id / asset.preview_path
    document = json.loads(source.read_text(encoding="utf-8"))

    assert asset.kind == "excalidraw"
    assert asset.source_format == "excalidraw.json"
    assert asset.source_path.endswith("source/main.excalidraw.json")
    assert document["type"] == "excalidraw"
    assert document["elements"]
    assert document["appState"]["viewBackgroundColor"] == "#f8fafc"
    assert preview.exists()
    assert "Request &lt;Flow&gt; &amp; &quot;Check&quot;" in preview.read_text(encoding="utf-8")


def test_generate_excalidraw_asset_uses_deterministic_seeds(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))
    monkeypatch.setattr(builtins, "hash", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("hash() must not be used")))

    first = generate_excalidraw_asset(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "CLIProxyAPI"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )
    second = generate_excalidraw_asset(
        name="request-flow-copy",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "CLIProxyAPI"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    first_source = (get_settings().assets_root / first.asset_id / first.source_path).read_text(encoding="utf-8")
    second_source = (get_settings().assets_root / second.asset_id / second.source_path).read_text(encoding="utf-8")
    assert first_source == second_source


def test_edit_excalidraw_asset_updates_existing_document_in_place(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_asset(
        name="request-flow",
        title="Original",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "CLIProxyAPI"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    edited = edit_excalidraw_asset(
        asset_id=created.asset_id,
        title="",
        nodes=[],
        edges=[],
    )

    document = json.loads((get_settings().assets_root / edited.asset_id / edited.source_path).read_text(encoding="utf-8"))
    assert edited.asset_id == created.asset_id
    assert edited.lineage == created.lineage
    assert document["appState"]["name"] == ""
    assert document["elements"] == []



def test_generate_excalidraw_asset_uses_unique_edge_ids_for_parallel_edges(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    asset = generate_excalidraw_asset(
        name="parallel-edges",
        title="Parallel Edges",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[
            {"source": "client", "target": "proxy", "label": "HTTP"},
            {"source": "client", "target": "proxy", "label": "gRPC"},
        ],
    )

    document = json.loads((get_settings().assets_root / asset.asset_id / asset.source_path).read_text(encoding="utf-8"))
    arrows = [element for element in document["elements"] if element["type"] == "arrow"]

    assert [element["id"] for element in arrows] == ["edge-client-proxy-1", "edge-client-proxy-2"]
    assert [element["source"] for element in arrows] == ["client", "client"]
    assert [element["target"] for element in arrows] == ["proxy", "proxy"]


def test_generate_drawio_asset_writes_valid_xml_and_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    asset = generate_drawio_asset(
        name="request-flow",
        title='Request <Flow> & "Check"',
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

    source = get_settings().assets_root / asset.asset_id / asset.source_path
    preview = get_settings().assets_root / asset.asset_id / asset.preview_path
    xml = source.read_text(encoding="utf-8")
    root = ET.fromstring(xml)
    edge_geometry = root.find(".//mxCell[@edge='1']/mxGeometry")

    assert asset.kind == "drawio"
    assert asset.source_format == "drawio"
    assert root.tag == "mxfile"
    assert root.find("diagram") is not None
    assert edge_geometry is not None
    assert edge_geometry.find("Array") is not None
    assert edge_geometry.find("mxPoint") is None
    assert 'as="geometry"' in xml
    assert 'as_=' not in xml
    assert preview.exists()
    assert "Request &lt;Flow&gt; &amp; &quot;Check&quot;" in preview.read_text(encoding="utf-8")


def test_edit_drawio_asset_updates_existing_document_in_place(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_drawio_asset(
        name="request-flow",
        title="Original",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "CLIProxyAPI"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    edited = edit_drawio_asset(
        asset_id=created.asset_id,
        title="",
        nodes=[{"id": "client", "label": "Client"}],
        edges=[],
    )

    xml = (get_settings().assets_root / edited.asset_id / edited.source_path).read_text(encoding="utf-8")
    assert edited.asset_id == created.asset_id
    assert edited.lineage == created.lineage
    assert "Original" not in xml
    assert "<diagram name=\"\"" in xml
    assert 'as="geometry"' in xml
    assert 'as_=' not in xml


def test_generate_drawio_asset_uses_unique_edge_ids_for_parallel_edges(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    asset = generate_drawio_asset(
        name="parallel-edges",
        title="Parallel Edges",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[
            {"source": "client", "target": "proxy", "label": "HTTP"},
            {"source": "client", "target": "proxy", "label": "gRPC"},
        ],
    )

    xml = (get_settings().assets_root / asset.asset_id / asset.source_path).read_text(encoding="utf-8")
    root = ET.fromstring(xml)
    edge_ids = [cell.attrib["id"] for cell in root.findall(".//mxCell[@edge='1']")]

    assert edge_ids == ["edge-client-proxy-1", "edge-client-proxy-2"]


def test_search_diagram_shapes_finds_matching_shapes():
    shapes = [
        {"id": "client", "label": "Client", "kind": "actor"},
        {"id": "proxy", "label": "CLIProxyAPI", "kind": "service"},
        {"id": "model", "label": "Model", "kind": "service"},
    ]

    matches = search_diagram_shapes(shapes=shapes, query="proxy", limit=5)

    assert matches == [shapes[1]]



def test_search_diagram_shapes_uses_builtin_catalog_when_shapes_omitted():
    matches = search_diagram_shapes(query="proxy", limit=5)

    assert matches
    assert any(shape["id"] == "proxy" for shape in matches)
