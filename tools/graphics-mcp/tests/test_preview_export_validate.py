import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

TEST_ROOT = Path(__file__).resolve().parents[1]
if str(TEST_ROOT) not in sys.path:
    sys.path.insert(0, str(TEST_ROOT))

from graphics_mcp.server import (
    create_graphic_asset,
    export_graphic_asset,
    generate_drawio_diagram,
    generate_excalidraw_diagram,
    generate_mermaid_diagram,
    preview_graphic_asset,
    save_graphic_asset,
    validate_graphic_asset,
)


def test_preview_graphic_asset_copies_svg_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("status-badge", "svg", "svg")
    save_graphic_asset(
        created["asset_id"],
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><circle cx='8' cy='8' r='7'/></svg>",
    )

    preview = preview_graphic_asset(created["asset_id"])
    preview_text = Path(preview["preview_path"]).read_text(encoding="utf-8")
    assert "<circle" in preview_text


def test_export_graphic_asset_writes_requested_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("status-badge", "svg", "svg")
    save_graphic_asset(
        created["asset_id"],
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect width='16' height='16'/></svg>",
    )
    preview_graphic_asset(created["asset_id"])

    exported = export_graphic_asset(created["asset_id"], format="svg", output_name="status-badge")
    assert Path(exported["file_path"]).exists()
    assert exported["file_path"].endswith("status-badge.svg")


def test_save_graphic_asset_keeps_non_svg_preview_exportable_without_manual_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    source_text = Path(created["source_path"]).read_text(encoding="utf-8")
    preview_path = Path(created["preview_path"])
    preview_path.unlink()

    save_graphic_asset(created["asset_id"], source_text)
    exported = export_graphic_asset(created["asset_id"], format="svg", output_name="request-flow")

    assert preview_path.exists()
    assert Path(exported["file_path"]).exists()
    assert "Client" in Path(exported["file_path"]).read_text(encoding="utf-8")


def test_save_graphic_asset_refreshes_non_svg_preview_from_new_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    preview_before = Path(created["preview_path"]).read_text(encoding="utf-8")
    updated_source = Path(created["source_path"]).read_text(encoding="utf-8").replace("Proxy", "Gateway")
    save_graphic_asset(created["asset_id"], updated_source)

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "Proxy" in preview_before
    assert "Gateway" in preview_text
    assert "Proxy" not in preview_text


def test_export_graphic_asset_renders_missing_mermaid_preview_from_metadata(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    preview_path = Path(created["preview_path"])
    preview_path.unlink()

    exported = export_graphic_asset(created["asset_id"], format="svg", output_name="request-flow")
    exported_text = Path(exported["file_path"]).read_text(encoding="utf-8")

    assert Path(exported["file_path"]).exists()
    assert "<svg" in exported_text
    assert "Client" in exported_text



def test_save_graphic_asset_refreshes_mermaid_preview_for_node_only_diagram(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_mermaid_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    updated_source = "%% Request Flow\nflowchart LR\n    client[\"Client\"]\n    proxy[\"Gateway\"]\n"
    save_graphic_asset(created["asset_id"], updated_source)

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "Gateway" in preview_text
    assert "HTTP" not in preview_text



def test_save_graphic_asset_refreshes_drawio_preview_when_edge_precedes_nodes(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_drawio_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    root = ET.fromstring(Path(created["source_path"]).read_text(encoding="utf-8"))
    root_cell = root.find(".//root")
    assert root_cell is not None
    edge_cell = root.find(".//mxCell[@edge='1']")
    assert edge_cell is not None
    edge_cell.attrib["value"] = "gRPC"
    geometry = edge_cell.find("mxGeometry")
    assert geometry is not None
    points_array = geometry.find("Array")
    assert points_array is not None
    geometry.remove(points_array)

    edge_index = list(root_cell).index(edge_cell)
    root_cell.remove(edge_cell)
    root_cell.insert(2, edge_cell)
    assert list(root_cell).index(edge_cell) != edge_index

    save_graphic_asset(created["asset_id"], ET.tostring(root, encoding="unicode"))

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "gRPC" in preview_text
    assert "HTTP" not in preview_text



def test_save_graphic_asset_refreshes_drawio_preview_for_node_only_diagram(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_drawio_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    root = ET.fromstring(Path(created["source_path"]).read_text(encoding="utf-8"))
    edge_cell = root.find(".//mxCell[@edge='1']")
    assert edge_cell is not None
    root.find(".//root").remove(edge_cell)
    client_cell = root.find(".//mxCell[@id='client']")
    assert client_cell is not None
    client_cell.attrib["value"] = "Gateway"

    save_graphic_asset(created["asset_id"], ET.tostring(root, encoding="unicode"))

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "Gateway" in preview_text
    assert "HTTP" not in preview_text



def test_save_graphic_asset_refreshes_excalidraw_preview_from_new_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    preview_before = Path(created["preview_path"]).read_text(encoding="utf-8")
    updated_source = Path(created["source_path"]).read_text(encoding="utf-8").replace("Proxy", "Gateway")
    save_graphic_asset(created["asset_id"], updated_source)

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "Proxy" in preview_before
    assert "Gateway" in preview_text
    assert "Proxy" not in preview_text



def test_save_graphic_asset_refreshes_excalidraw_preview_for_node_only_diagram(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    updated_source = Path(created["source_path"]).read_text(encoding="utf-8")
    updated_source = updated_source.replace('"type": "arrow",', '"type": "removed-arrow",', 1)
    updated_source = updated_source.replace("Proxy", "Gateway")
    save_graphic_asset(created["asset_id"], updated_source)

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert "Gateway" in preview_text
    assert "HTTP" not in preview_text



def test_save_graphic_asset_keeps_excalidraw_preview_for_non_object_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    preview_before = Path(created["preview_path"]).read_text(encoding="utf-8")
    save_graphic_asset(created["asset_id"], "[]")

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert preview_text == preview_before
    assert "Proxy" in preview_text



def test_save_graphic_asset_keeps_excalidraw_preview_for_invalid_object_shape(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )

    preview_before = Path(created["preview_path"]).read_text(encoding="utf-8")
    save_graphic_asset(created["asset_id"], '{"appState": [], "elements": []}')

    preview_text = Path(created["preview_path"]).read_text(encoding="utf-8")
    assert preview_text == preview_before
    assert "Proxy" in preview_text


def test_validate_graphic_asset_rejects_invalid_excalidraw_json_shape(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )
    Path(created["source_path"]).write_text("[]", encoding="utf-8")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Excalidraw JSON must be an object" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_excalidraw_with_non_list_elements(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = generate_excalidraw_diagram(
        name="request-flow",
        title="Request Flow",
        nodes=[
            {"id": "client", "label": "Client"},
            {"id": "proxy", "label": "Proxy"},
        ],
        edges=[{"source": "client", "target": "proxy", "label": "HTTP"}],
    )
    Path(created["source_path"]).write_text(
        json.dumps({"type": "excalidraw", "elements": "not-a-list"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert any("Excalidraw JSON elements must be a list" in error for error in result["errors"])



def test_validate_graphic_asset_rejects_invalid_svg(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPHICS_MCP_ASSETS_ROOT", str(tmp_path / "assets"))

    created = create_graphic_asset("broken-badge", "svg", "svg")
    save_graphic_asset(created["asset_id"], "<svg><g></svg>")

    result = validate_graphic_asset(created["asset_id"])
    assert result["status"] == "fail"
    assert "XML parse error" in result["errors"][0]
