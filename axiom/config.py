"""Formatting configuration with sensible defaults."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path


@dataclass
class Config:
    line_width: int = 80
    indent_width: int = 2
    indent_char: str = " "
    quote_style: str = "double"      # "double" | "single"
    semicolons: bool = True
    trailing_commas: str = "all"      # "none" | "es5" | "all"
    preserve_comments: bool = True

    @classmethod
    def defaults(cls) -> "Config":
        return cls()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        known = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)

    @classmethod
    def load(cls, path: str | Path | None) -> "Config":
        if path is None:
            return cls.defaults()
        p = Path(path)
        if not p.exists():
            return cls.defaults()
        data = json.loads(p.read_text(encoding="utf-8"))
        return cls.from_dict(data)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
