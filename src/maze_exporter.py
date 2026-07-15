from __future__ import annotations

from pathlib import Path

from mazegen.generator import Maze
from src.errors import ExportError


def export_maze(maze: Maze, output_path: str | Path) -> None:
    path = Path(output_path)
    try:
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for row in maze.to_hex_rows():
                handle.write(row + "\n")
            handle.write("\n")
            ex, ey = maze.entry
            xx, xy = maze.exit
            handle.write(f"{ex},{ey}\n")
            handle.write(f"{xx},{xy}\n")
            handle.write("".join(maze.shortest_path()) + "\n")
    except OSError as exc:
        raise ExportError(f"Could not write maze to {path}: {exc}") from exc
