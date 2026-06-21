from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


def resolve_asset_subpath(
    assets_root: Path,
    asset_id: str,
    stored_path: str,
    expected_root: str,
) -> Path:
    path = Path(stored_path)
    if path.is_absolute():
        raise ValueError(f"Stored asset paths must be relative: {stored_path}")
    if not path.parts:
        raise ValueError("Stored asset paths must not be empty")
    if path.parts[0] != expected_root:
        raise ValueError(
            f"Stored asset path must stay inside '{expected_root}/': {stored_path}"
        )
    if any(part in {".", ".."} for part in path.parts):
        raise ValueError(
            f"Stored asset path must not contain traversal segments: {stored_path}"
        )
    return assets_root / asset_id / path


@dataclass
class DiagramNode:
    id: str
    label: str
    kind: str = "service"
    x: int = 0
    y: int = 0


@dataclass
class DiagramEdge:
    source: str
    target: str
    label: str = ""


@dataclass
class DiagramSpec:
    title: str
    nodes: list[DiagramNode]
    edges: list[DiagramEdge]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_payload(
        cls,
        title: str,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> "DiagramSpec":
        return cls(
            title=title,
            nodes=[DiagramNode(**node) for node in nodes],
            edges=[DiagramEdge(**edge) for edge in edges],
        )


@dataclass
class GraphicAsset:
    asset_id: str
    kind: str
    source_format: str
    source_path: str
    preview_path: str
    exports: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    lineage: list[str] = field(default_factory=list)
    status: str = "draft"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GraphicAsset":
        return cls(
            asset_id=data["asset_id"],
            kind=data["kind"],
            source_format=data["source_format"],
            source_path=str(data["source_path"]),
            preview_path=str(data["preview_path"]),
            exports=list(data.get("exports", [])),
            metadata=dict(data.get("metadata", {})),
            lineage=list(data.get("lineage", [])),
            status=data.get("status", "draft"),
        )

    def source_file(self, assets_root: Path) -> Path:
        return resolve_asset_subpath(
            assets_root,
            self.asset_id,
            self.source_path,
            expected_root="source",
        )

    def preview_file(self, assets_root: Path) -> Path:
        return resolve_asset_subpath(
            assets_root,
            self.asset_id,
            self.preview_path,
            expected_root="preview",
        )

    def export_files(self, assets_root: Path) -> list[Path]:
        return [
            resolve_asset_subpath(
                assets_root,
                self.asset_id,
                stored_path,
                expected_root="export",
            )
            for stored_path in self.exports
        ]
