"""Formatting configuration with formal type/range validation.

Axiom's core options (``line_width``, ``indent_width``, ...) are validated
here. Not every option applies to every formatter — see
:meth:`Config.supported_options` and :data:`FORMATTER_OPTIONS`. Backends that
do not support an option either ignore it or document the limitation; invalid
values are always rejected with a :class:`~axiom.errors.ConfigError`.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import ClassVar

from .errors import ConfigError

#: Minimum / maximum accepted ``line_width``.
LINE_WIDTH_MIN = 10
LINE_WIDTH_MAX = 500

#: Minimum / maximum accepted ``indent_width``.
INDENT_WIDTH_MIN = 1
INDENT_WIDTH_MAX = 16

#: Valid values for ``indent_char``.
INDENT_CHAR_CHOICES = (" ", "\t")

#: Valid values for ``quote_style``.
QUOTE_STYLE_CHOICES = ("double", "single")

#: Valid values for ``trailing_commas``.
TRAILING_COMMAS_CHOICES = ("none", "es5", "all")

#: Formatter name -> set of config options that formatter actually honours.
#: Options not listed for a formatter are accepted by :class:`Config` but have
#: no effect on that backend (documented per formatter).
FORMATTER_OPTIONS: dict[str, frozenset[str]] = {
    "json": frozenset({"indent_width", "preserve_comments"}),
    "yaml": frozenset({"indent_width", "preserve_comments"}),
    "prettier": frozenset(
        {
            "line_width",
            "indent_width",
            "indent_char",
            "quote_style",
            "semicolons",
            "trailing_commas",
            "preserve_comments",
        }
    ),
    "python": frozenset({"line_width", "indent_width"}),
    "properties": frozenset({"preserve_comments"}),
}


@dataclass
class Config:
    line_width: int = 80
    indent_width: int = 2
    indent_char: str = " "
    quote_style: str = "double"  # "double" | "single"
    semicolons: bool = True
    trailing_commas: str = "all"  # "none" | "es5" | "all"
    preserve_comments: bool = True

    #: Human-readable description of each option, used by docs/playground.
    OPTION_DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "line_width": "Maximum line width in characters.",
        "indent_width": "Number of indent characters per level.",
        "indent_char": "Indent character: space or tab.",
        "quote_style": "Quote style for strings: double or single.",
        "semicolons": "Whether to terminate statements with semicolons.",
        "trailing_commas": "Trailing comma policy: none, es5, or all.",
        "preserve_comments": "Whether to preserve comments in output.",
    }

    def __post_init__(self) -> None:
        self._validate_all()

    def _validate_all(self) -> None:
        errors: list[str] = []
        self.line_width = self._validate_line_width(self.line_width, errors)
        self.indent_width = self._validate_indent_width(
            self.indent_width, errors
        )
        self.indent_char = self._validate_indent_char(self.indent_char, errors)
        self.quote_style = self._validate_quote_style(self.quote_style, errors)
        self.semicolons = self._validate_bool(
            self.semicolons, "semicolons", errors
        )
        self.trailing_commas = self._validate_trailing_commas(
            self.trailing_commas, errors
        )
        self.preserve_comments = self._validate_bool(
            self.preserve_comments, "preserve_comments", errors
        )
        if errors:
            raise ConfigError(
                "Invalid configuration: " + "; ".join(errors),
                recovery="Fix the config values and retry, or omit invalid options.",
            )

    # ------------------------------------------------------------------ #
    # Individual validators                                              #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate_int(
        value: object, name: str, minimum: int, maximum: int, errors: list[str]
    ) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(
                f"{name} must be an integer (got {type(value).__name__})"
            )
            return 0  # placeholder; __post_init__ raises before use
        if value < minimum or value > maximum:
            errors.append(
                f"{name} must be between {minimum} and {maximum} (got {value})"
            )
        return value  # type: ignore[return-value]

    def _validate_line_width(self, value: object, errors: list[str]) -> int:
        return self._validate_int(
            value, "line_width", LINE_WIDTH_MIN, LINE_WIDTH_MAX, errors
        )

    def _validate_indent_width(self, value: object, errors: list[str]) -> int:
        return self._validate_int(
            value, "indent_width", INDENT_WIDTH_MIN, INDENT_WIDTH_MAX, errors
        )

    @staticmethod
    def _validate_indent_char(value: object, errors: list[str]) -> str:
        if value not in INDENT_CHAR_CHOICES:
            errors.append(
                f"indent_char must be one of {list(INDENT_CHAR_CHOICES)!r} "
                f"(got {value!r})"
            )
        return value  # type: ignore[return-value]

    @staticmethod
    def _validate_quote_style(value: object, errors: list[str]) -> str:
        if value not in QUOTE_STYLE_CHOICES:
            errors.append(
                f"quote_style must be one of {list(QUOTE_STYLE_CHOICES)!r} "
                f"(got {value!r})"
            )
        return value  # type: ignore[return-value]

    @staticmethod
    def _validate_trailing_commas(value: object, errors: list[str]) -> str:
        if value not in TRAILING_COMMAS_CHOICES:
            errors.append(
                f"trailing_commas must be one of {list(TRAILING_COMMAS_CHOICES)!r} "
                f"(got {value!r})"
            )
        return value  # type: ignore[return-value]

    @staticmethod
    def _validate_bool(value: object, name: str, errors: list[str]) -> bool:
        if not isinstance(value, bool):
            errors.append(
                f"{name} must be a boolean (got {type(value).__name__})"
            )
        return value  # type: ignore[return-value]

    # ------------------------------------------------------------------ #
    # Public API                                                         #
    # ------------------------------------------------------------------ #

    @classmethod
    def defaults(cls) -> Config:
        return cls()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Config:
        known = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)

    @classmethod
    def supported_options(cls, formatter_name: str) -> frozenset[str]:
        """Return the config options a given formatter actually honours.

        Unknown formatter names return an empty frozenset.
        """
        return FORMATTER_OPTIONS.get(formatter_name, frozenset())

    @classmethod
    def all_options(cls) -> frozenset[str]:
        """Return every config option :class:`Config` accepts."""
        return frozenset(f.name for f in fields(cls))

    @classmethod
    def load(cls, path: str | Path | None) -> Config:
        if path is not None:
            return cls._load_file(path)
        # Auto-discover project config: .axiom.toml or .axiom.json in cwd.
        for name in (".axiom.toml", ".axiom.json"):
            p = Path.cwd() / name
            if p.exists():
                return cls._load_file(p)
        return cls.defaults()

    @classmethod
    def _load_file(cls, path: str | Path) -> Config:
        p = Path(path)
        if not p.exists():
            return cls.defaults()
        if p.suffix == ".toml":
            try:
                import tomllib  # Python 3.11+
            except ModuleNotFoundError:
                try:
                    import tomli as tomllib  # backport for Python <3.11
                except ModuleNotFoundError as exc:
                    raise ConfigError(
                        "TOML config requires `tomli` (Python <3.11) "
                        "or Python >=3.11. Install with `pip install tomli`."
                    ) from exc
            with p.open("rb") as f:
                data = tomllib.load(f)
        else:
            data = json.loads(p.read_text(encoding="utf-8"))
        return cls.from_dict(data)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
