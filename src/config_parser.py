from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Tuple

from src.errors import ConfigError

REQUIRED_KEYS = ("WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT")

# Values accepted for the boolean PERFECT key, case-insensitively.
_TRUE_VALUES = {"true", "1", "yes"}
_FALSE_VALUES = {"false", "0", "no"}


@dataclass(frozen=True)
class MazeConfig:
    width: int
    height: int
    entry: Tuple[int, int]
    exit: Tuple[int, int]
    output_file: str
    perfect: bool
    seed: int | None = None
    extra: Dict[str, str] = field(default_factory=dict)


def _read_raw_pairs(path: Path) -> Dict[str, str]:
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")

    raw: Dict[str, str] = {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                if "=" not in stripped:
                    raise ConfigError(
                        f"Line {line_number} is not a valid KEY=VALUE pair: "
                        f"{stripped!r}"
                    )
                key, _, value = stripped.partition("=")
                raw[key.strip().upper()] = value.strip()
    except OSError as exc:
        raise ConfigError(f"Could not read config file {path}: {exc}") from exc

    return raw


def _parse_int(raw: Dict[str, str], key: str) -> int:
    try:
        return int(raw[key])
    except ValueError as exc:
        raise ConfigError(
            f"{key} must be an integer, got {raw[key]!r}"
        ) from exc


def _parse_coordinate(raw: Dict[str, str], key: str) -> Tuple[int, int]:
    value = raw[key]
    parts = value.split(",")
    if len(parts) != 2:
        raise ConfigError(f"{key} must be formatted as 'x,y', got {value!r}")
    try:
        x, y = int(parts[0]), int(parts[1])
    except ValueError as exc:
        raise ConfigError(
            f"{key} coordinates must be integers, got {value!r}"
        ) from exc
    return x, y


def _parse_bool(raw: Dict[str, str], key: str) -> bool:
    value = raw[key].strip().lower()
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    raise ConfigError(f"{key} must be True or False, got {raw[key]!r}")


def load_config(path: str | Path) -> MazeConfig:
    path = Path(path)
    raw = _read_raw_pairs(path)

    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ConfigError(
            f"Missing mandatory config key(s): {', '.join(missing)}"
        )

    width = _parse_int(raw, "WIDTH")
    height = _parse_int(raw, "HEIGHT")
    if width <= 0 or height <= 0:
        raise ConfigError(
            f"WIDTH and HEIGHT must be positive (got {width}x{height})"
        )

    entry = _parse_coordinate(raw, "ENTRY")
    exit_ = _parse_coordinate(raw, "EXIT")

    for name, (x, y) in (("ENTRY", entry), ("EXIT", exit_)):
        if not (0 <= x < width and 0 <= y < height):
            raise ConfigError(
                f"{name}={x},{y} is out of bounds for a {width}x{height} maze"
            )
    if entry == exit_:
        raise ConfigError(
            f"ENTRY and EXIT must be different cells (both {entry})"
        )

    perfect = _parse_bool(raw, "PERFECT")
    output_file = raw["OUTPUT_FILE"]
    if not output_file:
        raise ConfigError("OUTPUT_FILE must not be empty")

    seed: int | None = None
    if "SEED" in raw:
        seed = _parse_int(raw, "SEED")

    consumed = set(REQUIRED_KEYS) | {"SEED"}
    extra = {k: v for k, v in raw.items() if k not in consumed}

    return MazeConfig(
        width=width,
        height=height,
        entry=entry,
        exit=exit_,
        output_file=output_file,
        perfect=perfect,
        seed=seed,
        extra=extra,
    )
