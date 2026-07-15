from __future__ import annotations

from typing import Dict, List, Tuple

from mazegen.generator import Maze


CELL_W = 3
CELL_H = 2

WALL_COLORS: List[str] = ["37", "32", "36", "33", "35", "31"]
COLOR_NAMES: List[str] = ["white", "green", "cyan", "yellow", "magenta", "red"]

_DELTA: Dict[str, Tuple[int, int]] = {
    "N": (0, -1),
    "E": (1, 0),
    "S": (0, 1),
    "W": (-1, 0)
}


def _path_cells(maze: Maze) -> set[Tuple[int, int]]:
    x, y = maze.entry
    cells = {(x, y)}
    for direction in maze.shortest_path():
        dx, dy = _DELTA[direction]
        x, y = x + dx, y + dy
        cells.add((x, y))
    return cells


def render(maze: Maze, show_path: bool = False, color_index: int = 0) -> str:
    w, h = maze.width, maze.height

    canvas_w = w * (CELL_W + 1) + 1
    canvas_h = h * (CELL_H + 1) + 1
    canvas = [[" "] * canvas_w for _ in range(canvas_h)]

    for row_idx in range(0, canvas_h, CELL_H + 1):
        for col_idx in range(canvas_w):
            if col_idx % (CELL_W + 1) == 0:
                canvas[row_idx][col_idx] = "+"
            else:
                canvas[row_idx][col_idx] = "-"

    for col_idx in range(0, canvas_w, CELL_W + 1):
        for row_idx in range(canvas_h):
            if row_idx % (CELL_H + 1) == 0:
                continue
            canvas[row_idx][col_idx] = "|"

    for y in range(h):
        for x in range(w):
            cell = maze.walls[y][x]
            base_row = y * (CELL_H + 1) + 1
            base_col = x * (CELL_W + 1) + 1

            if not (cell & 1):
                for c in range(base_col, base_col + CELL_W):
                    canvas[base_row - 1][c] = " "

            if not (cell & 4):
                for c in range(base_col, base_col + CELL_W):
                    canvas[base_row + CELL_H][c] = " "

            if not (cell & 8):
                for r in range(base_row, base_row + CELL_H):
                    canvas[r][base_col - 1] = " "

            if not (cell & 2):
                for r in range(base_row, base_row + CELL_H):
                    canvas[r][base_col + CELL_W] = " "

    path_cells = _path_cells(maze) if show_path else set()
    for y in range(h):
        for x in range(w):
            base_row = y * (CELL_H + 1) + 1
            base_col = x * (CELL_W + 1) + 1

            if (x, y) == maze.entry:
                ch = "S"
            elif (x, y) == maze.exit:
                ch = "X"
            elif (x, y) in maze.blocked:
                ch = "#"
            elif (x, y) in path_cells:
                ch = "."
            else:
                ch = " "

            for r in range(base_row, base_row + CELL_H):
                for c in range(base_col, base_col + CELL_W):
                    canvas[r][c] = ch

    color = WALL_COLORS[color_index % len(WALL_COLORS)]
    lines: List[str] = []
    for row_chars in canvas:
        chars = []
        for ch in row_chars:
            if ch in ("-", "|", "+"):
                chars.append(f"\x1b[{color}m{ch}\x1b[0m")
            else:
                chars.append(ch)
        lines.append("".join(chars))
    return "\n".join(lines)
