from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class UIComponent:
    id: str
    type: str
    name: str
    x: int
    y: int
    width: int
    height: int
    text: str = ""
    fills: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class UIScreenSpec:
    title: str
    screen_width: int
    screen_height: int
    components: list[UIComponent]

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "screen_width": self.screen_width,
            "screen_height": self.screen_height,
            "components": [component.to_dict() for component in self.components],
        }


@dataclass
class DesignTokenSet:
    colors: dict[str, str]
    typography: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
