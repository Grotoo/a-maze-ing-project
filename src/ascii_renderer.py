from __future__ import annotations

from typing import Dict, List, Tuple

from mazegen.generator import Maze

# ---------------------------------------------------------------------------
#  CONFIG: tweak these to change the "chunkiness" of the maze
# ---------------------------------------------------------------------------
CELL_W = 3          # interior width of each cell (in characters)
CELL_H = 2          # interior height of each cell (in character rows)
# ---------------------------------------------------------------------------

# Foreground ANSI colour codes to cycle through for "change wall colours".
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
    """Render `maze` as a coloured ASCII string ready to print().

    Each logical maze cell is drawn as a block of CELL_W x CELL_H characters,
    surrounded by walls.  Corner joints are drawn with '+'.

    Args:
        maze: The maze to render.
        show_path: If True, mark every cell on the shortest entry->exit
            path with '.'.
        color_index: Index into WALL_COLORS, used for the "rotate wall
            colours" interaction.

    Returns:
        A multi-line string containing ANSI colour escapes.
    """
    w, h = maze.width, maze.height

    # Canvas dimensions:
    #   horizontal: (CELL_W + 1) per cell  +  1 trailing wall
    #   vertical  : (CELL_H + 1) per cell  +  1 trailing wall
    canvas_w = w * (CELL_W + 1) + 1
    canvas_h = h * (CELL_H + 1) + 1
    canvas = [[" "] * canvas_w for _ in range(canvas_h)]

    # --- draw horizontal wall rows (including corners) --------------------
    # These sit at row 0, CELL_H+1, 2*(CELL_H+1), ...
    for row_idx in range(0, canvas_h, CELL_H + 1):
        for col_idx in range(canvas_w):
            # corner every (CELL_W + 1) columns
            if col_idx % (CELL_W + 1) == 0:
                canvas[row_idx][col_idx] = "+"
            else:
                canvas[row_idx][col_idx] = "-"

    # --- draw vertical wall columns (including corners) -------------------
    # These sit at col 0, CELL_W+1, 2*(CELL_W+1), ...
    for col_idx in range(0, canvas_w, CELL_W + 1):
        for row_idx in range(canvas_h):
            if row_idx % (CELL_H + 1) == 0:
                # already a '+' from the horizontal pass
                continue
            canvas[row_idx][col_idx] = "|"

    # --- open walls according to maze data -------------------------------
    for y in range(h):
        for x in range(w):
            cell = maze.walls[y][x]
            # top-left interior coordinate of this cell block
            base_row = y * (CELL_H + 1) + 1
            base_col = x * (CELL_W + 1) + 1

            # North wall (row above interior)
            if not (cell & 1):          # bit 1 = NORTH closed
                for c in range(base_col, base_col + CELL_W):
                    canvas[base_row - 1][c] = " "

            # South wall (row below interior)
            if not (cell & 4):          # bit 4 = SOUTH closed
                for c in range(base_col, base_col + CELL_W):
                    canvas[base_row + CELL_H][c] = " "

            # West wall (col left of interior)
            if not (cell & 8):          # bit 8 = WEST closed
                for r in range(base_row, base_row + CELL_H):
                    canvas[r][base_col - 1] = " "

            # East wall (col right of interior)
            if not (cell & 2):          # bit 2 = EAST closed
                for r in range(base_row, base_row + CELL_H):
                    canvas[r][base_col + CELL_W] = " "

    # --- fill cell interiors (S, X, #, ., or blank) ---------------------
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

    # --- apply ANSI colour to wall characters ----------------------------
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
