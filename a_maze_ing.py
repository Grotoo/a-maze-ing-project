#!/usr/bin/env python3

from __future__ import annotations

import sys

from mazegen.generator import MazeGenerationError as CoreMazeGenerationError
from src.config_parser import load_config
from src.controller import run
from src.errors import AMazeIngError


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"Usage: python3 {argv[0]} <config_file>", file=sys.stderr)
        return 1

    try:
        config = load_config(argv[1])
        run(config)
    except AMazeIngError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except CoreMazeGenerationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
