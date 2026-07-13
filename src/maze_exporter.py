"""Export a generated Maze to the subject's required output file format.

Format (IV.5): one hex digit per cell, row by row, then a blank line,
then entry coordinates, exit coordinates, and the shortest path using
N/E/S/W — each on its own line, every line ending with '\\n'.
"""

from __future__ import annotations

from pathlib import Path

from mazegen.generator import Maze
from src.errors import ExportError


def export_maze(maze: Maze, output_path: str | Path) -> None:
    """Write `maze` to `output_path` in the mandatory format.

    Raises:
        ExportError: If the file can't be written (bad path,
            permissions, disk full, etc.). Wrapping the OSError keeps
            a_maze_ing.py's error handling generic and simple.
    """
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
