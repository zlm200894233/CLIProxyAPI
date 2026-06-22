from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ChartSeries:
    name: str
    x: list[float]
    y: list[float]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChartSpec:
    title: str
    chart_type: str
    x_label: str
    y_label: str
    series: list[ChartSeries]

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "chart_type": self.chart_type,
            "x_label": self.x_label,
            "y_label": self.y_label,
            "series": [item.to_dict() for item in self.series],
        }


@dataclass
class FigureSpec:
    title: str
    panels: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
