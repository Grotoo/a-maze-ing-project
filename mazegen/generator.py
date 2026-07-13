"""mazegen: a reusable, standalone maze generator.

This module is the "reusable module/class" required by the subject: it
has no dependency on the rest of the a_maze_ing project (config parsing,
file export, rendering all live outside this package) and can be
installed independently via pip and imported into any future project.

Wall encoding (matches the subject's output file format exactly, which
is why exporting the maze later is a one-line operation):

    bit 0 (value 1) = North wall closed
    bit 1 (value 2) = East  wall closed
    bit 2 (value 4) = South wall closed
    bit 3 (value 8) = West  wall closed

A cell's bitmask starts at 15 (0b1111, all walls closed) and bits are
cleared as passages are carved.

Basic usage
-----------
    from mazegen.generator import MazeGenerator

    gen = MazeGenerator(width=20, height=15, entry=(0, 0), exit=(19, 14),
                         perfect=True, seed=42)
    maze = gen.generate()
    print(maze.seed)                 # the seed actually used
    print(maze.shortest_path())      # e.g. ['E', 'E', 'S', ...]
    print(maze.to_hex_rows())        # ['9139551115...', ...]
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Tuple

# --- Wall bit constants -----------------------------------------------

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_CLOSED = NORTH | EAST | SOUTH | WEST  # 15

# For each direction: (dx, dy, bit-on-this-cell, bit-on-the-neighbour)
# The neighbour's bit is the opposite wall of the same shared edge —
# this is exactly what "coherent walls between neighbours" means.
_DIRECTIONS: Dict[str, Tuple[int, int, int, int]] = {
    "N": (0, -1, NORTH, SOUTH),
    "E": (1, 0, EAST, WEST),
    "S": (0, 1, SOUTH, NORTH),
    "W": (-1, 0, WEST, EAST),
}

Coord = Tuple[int, int]


class MazeGenerationError(Exception):
    """Raised when a maze cannot be produced for the given parameters."""


def _open_count(cell: int) -> int:
    """Number of open walls (0-4) for a single cell's bitmask."""
    return 4 - bin(cell & ALL_CLOSED).count("1")


# --- The "42" pixel pattern --------------------------------------------
# Each digit is a 5-row bitmap; 1 = fully-closed decorative cell.
# Placed with a 1-column gap between the two digits.
_DIGIT_4 = [
    "1001",
    "1001",
    "1111",
    "0001",
    "0001",
]
_DIGIT_2 = [
    "1110",
    "0001",
    "1110",
    "1000",
    "1111",
]


def _pattern_cells() -> List[Tuple[int, int]]:
    """Relative (col, row) offsets of every closed cell in the '42' glyph."""
    cells: List[Tuple[int, int]] = []
    for row, (d4_row, d2_row) in enumerate(zip(_DIGIT_4, _DIGIT_2)):
        for col, bit in enumerate(d4_row):
            if bit == "1":
                cells.append((col, row))
        gap = len(d4_row) + 1
        for col, bit in enumerate(d2_row):
            if bit == "1":
                cells.append((gap + col, row))
    return cells


_PATTERN_WIDTH = len(_DIGIT_4[0]) + 1 + len(_DIGIT_2[0])  # 4 + 1 + 4 = 9
_PATTERN_HEIGHT = len(_DIGIT_4)  # 5


@dataclass
class Maze:
    """A fully generated maze, ready to export, solve, or render.

    Attributes:
        width: Number of columns.
        height: Number of rows.
        walls: walls[y][x] is the bitmask of closed walls for that cell.
        entry: (x, y) of the entry cell.
        exit: (x, y) of the exit cell.
        perfect: Whether this maze was generated in PERFECT mode.
        seed: The RNG seed actually used (always concrete, even if the
            caller didn't supply one, so the run can be reproduced).
        blocked: Cells forming the "42" decorative pattern (fully closed,
            intentionally excluded from connectivity). Empty if the
            maze was too small to fit it.
    """

    width: int
    height: int
    walls: List[List[int]]
    entry: Coord
    exit: Coord
    perfect: bool
    seed: int
    blocked: FrozenSet[Coord] = field(default_factory=frozenset)

    def is_wall(self, x: int, y: int, direction: str) -> bool:
        """True if the wall in `direction` ('N'/'E'/'S'/'W') is closed."""
        _, _, bit, _ = _DIRECTIONS[direction]
        return bool(self.walls[y][x] & bit)

    def shortest_path(self) -> List[str]:
        """BFS shortest path from entry to exit as a list of 'N'/'E'/'S'/'W'.

        Returns:
            The list of single-letter moves. Empty list if entry == exit
            (which validation elsewhere should already prevent).

        Raises:
            MazeGenerationError: If exit is unreachable from entry, which
                would indicate a bug in generation (should never happen
                for a maze produced by MazeGenerator).
        """
        start, goal = self.entry, self.exit
        if start == goal:
            return []

        came_from: Dict[Coord, Tuple[Coord, str]] = {}
        visited = {start}
        queue: deque[Coord] = deque([start])

        while queue:
            cx, cy = queue.popleft()
            if (cx, cy) == goal:
                break
            for name, (dx, dy, bit, _) in _DIRECTIONS.items():
                if self.walls[cy][cx] & bit:
                    continue  # wall closed, can't pass
                nxt = (cx + dx, cy + dy)
                if nxt not in visited:
                    visited.add(nxt)
                    came_from[nxt] = ((cx, cy), name)
                    queue.append(nxt)

        if goal not in visited:
            raise MazeGenerationError(
                f"Exit {goal} is unreachable from entry {start} "
                "(this indicates a generation bug)"
            )

        moves: List[str] = []
        node = goal
        while node != start:
            prev, name = came_from[node]
            moves.append(name)
            node = prev
        moves.reverse()
        return moves

    def to_hex_rows(self) -> List[str]:
        """The maze as one hex-digit-per-cell string per row."""
        return [
            "".join(format(cell, "x") for cell in row) for row in self.walls
        ]


class MazeGenerator:
    """Generates a Maze according to the subject's mandatory rules.

    This is the reusable class required by the "Code reusability"
    chapter: instantiate it with your parameters and call generate().
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: Coord,
        exit: Coord,
        perfect: bool = True,
        seed: Optional[int] = None,
        place_42_pattern: bool = True,
    ) -> None:
        """
        Args:
            width: Number of columns (> 0).
            height: Number of rows (> 0).
            entry: (x, y) entry cell, inside bounds.
            exit: (x, y) exit cell, inside bounds, different from entry.
            perfect: True for a single-path perfect maze; False (the
                subject's default) for a Pac-Man-like playable board
                with loops.
            seed: RNG seed for reproducibility. If None, a random seed
                is generated and reported on the resulting Maze so the
                exact run can be replayed later.
            place_42_pattern: Whether to carve the mandatory visible
                "42" pattern of closed cells. Automatically skipped
                (with a console message) if the maze is too small.
        """
        if width <= 0 or height <= 0:
            raise MazeGenerationError("width and height must be positive")
        for name, (x, y) in (("entry", entry), ("exit", exit)):
            if not (0 <= x < width and 0 <= y < height):
                raise MazeGenerationError(f"{name} {(x, y)} is out of bounds")
        if entry == exit:
            raise MazeGenerationError("entry and exit must be different cells")

        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit
        self.perfect = perfect
        self.place_42_pattern = place_42_pattern
        if seed is None:
            seed = random.SystemRandom().randrange(2**31)
        self.seed = seed

    # -- public API ------------------------------------------------

    def generate(self) -> Maze:
        """Generate and return a new, fully validated Maze."""
        rng = random.Random(self.seed)
        blocked = self._compute_pattern_cells()
        walls = self._spanning_tree(rng, blocked)

        if not self.perfect:
            self._make_playable(walls, rng, blocked)

        for (bx, by) in blocked:
            walls[by][bx] = ALL_CLOSED

        return Maze(
            width=self.width,
            height=self.height,
            walls=walls,
            entry=self.entry,
            exit=self.exit,
            perfect=self.perfect,
            seed=self.seed,
            blocked=frozenset(blocked),
        )

    # -- "42" pattern placement --------------------------------------

    def _compute_pattern_cells(self) -> List[Coord]:
        if not self.place_42_pattern:
            return []
        if self.width < _PATTERN_WIDTH or self.height < _PATTERN_HEIGHT:
            print(
                "Notice: maze too small to fit the '42' pattern "
                f"(needs at least {_PATTERN_WIDTH}x{_PATTERN_HEIGHT}); "
                "omitting it."
            )
            return []

        base_col = (self.width - _PATTERN_WIDTH) // 2
        base_row = (self.height - _PATTERN_HEIGHT) // 2

        # Corners/centre only need to stay open in Pac-Man mode (IV.4);
        # a perfect maze has no such constraint, only entry/exit matter.
        reserved = {self.entry, self.exit}
        if not self.perfect:
            reserved |= {
                (0, 0), (self.width - 1, 0),
                (0, self.height - 1), (self.width - 1, self.height - 1),
                (self.width // 2, self.height // 2),
            }

        # Try nearby offsets, closest to dead-centre first, so the
        # pattern stays visually central whenever a valid spot exists.
        candidate_offsets = sorted(
            {(dc, dr) for dc in range(-6, 7) for dr in range(-4, 5)},
            key=lambda o: o[0] ** 2 + o[1] ** 2,
        )
        for off_c, off_r in candidate_offsets:
            col = base_col + off_c
            row = base_row + off_r
            if col < 0 or row < 0 or col + _PATTERN_WIDTH > self.width \
                    or row + _PATTERN_HEIGHT > self.height:
                continue
            cells = [(col + c, row + r) for c, r in _pattern_cells()]
            if reserved.isdisjoint(cells):
                return cells

        print("Notice: could not place the '42' pattern without covering "
              "entry/exit/corners/centre; omitting it.")
        return []

    # -- perfect maze (spanning tree) ---------------------------------

    def _spanning_tree(
        self, rng: random.Random, blocked: List[Coord]
    ) -> List[List[int]]:
        """Recursive backtracker restricted to non-blocked cells.

        Because blocked cells are never visited, the walls around them
        are never opened — they stay at ALL_CLOSED on both sides,
        which is exactly what keeps them isolated and wall-coherent
        with their neighbours "for free".
        """
        blocked_set = set(blocked)
        walls = [[ALL_CLOSED] * self.width for _ in range(self.height)]
        visited = [[False] * self.width for _ in range(self.height)]

        start = next(
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in blocked_set
        )
        visited[start[1]][start[0]] = True
        stack: List[Coord] = [start]

        while stack:
            x, y = stack[-1]
            options = []
            for name, (dx, dy, bit, obit) in _DIRECTIONS.items():
                nx, ny = x + dx, y + dy
                in_bounds = 0 <= nx < self.width and 0 <= ny < self.height
                free = in_bounds and not visited[ny][nx] and (
                    (nx, ny) not in blocked_set
                )
                if in_bounds and free:
                    options.append((dx, dy, bit, obit, nx, ny))
            if not options:
                stack.pop()
                continue
            dx, dy, bit, obit, nx, ny = rng.choice(options)
            walls[y][x] &= ~bit
            walls[ny][nx] &= ~obit
            visited[ny][nx] = True
            stack.append((nx, ny))

        return walls

    # -- Pac-Man mode: add loops, trim dead ends -----------------------

    def _make_playable(
        self,
        walls: List[List[int]],
        rng: random.Random,
        blocked: List[Coord],
        min_loops: int = 2,
        max_dead_ends: int = 2,
        max_attempts: int = 4000,
    ) -> None:
        """Open extra (non-tree) walls to add loops and shrink dead ends.

        Each wall opened here connects two cells that were already
        connected through the spanning tree, so it necessarily closes
        a cycle: opening k such walls guarantees at least k independent
        loops (standard graph-theory fact: cycle-rank = edges - nodes +
        1 for a connected graph). We stop once we have enough loops
        *and* few enough dead ends, or we run out of attempts.
        """
        blocked_set = set(blocked)

        def dead_ends() -> List[Coord]:
            return [
                (x, y)
                for y in range(self.height)
                for x in range(self.width)
                if (x, y) not in blocked_set and _open_count(walls[y][x]) == 1
            ]

        loops_added = 0
        attempts = 0
        while attempts < max_attempts:
            des = dead_ends()
            if loops_added >= min_loops and len(des) <= max_dead_ends:
                break
            attempts += 1

            if des:
                x, y = rng.choice(des)
            else:
                x, y = rng.randrange(self.width), rng.randrange(self.height)
            if (x, y) in blocked_set:
                continue

            candidates = []
            for _, (dx, dy, bit, obit) in _DIRECTIONS.items():
                nx, ny = x + dx, y + dy
                if (0 <= nx < self.width and 0 <= ny < self.height
                        and (nx, ny) not in blocked_set
                        and walls[y][x] & bit):  # currently closed
                    candidates.append((dx, dy, bit, obit, nx, ny))
            rng.shuffle(candidates)

            for dx, dy, bit, obit, nx, ny in candidates:
                walls[y][x] &= ~bit
                walls[ny][nx] &= ~obit
                if self._creates_3x3_open_area(walls):
                    walls[y][x] |= bit
                    walls[ny][nx] |= obit
                    continue
                loops_added += 1
                break

    def _creates_3x3_open_area(self, walls: List[List[int]]) -> bool:
        """True if any 3x3 block of cells has all 12 internal walls open.

        A tree can never trigger this (see docstring above), so this
        check only ever matters while adding loops in Pac-Man mode.
        """
        for top in range(self.height - 2):
            for left in range(self.width - 2):
                if self._block_fully_open(walls, left, top):
                    return True
        return False

    @staticmethod
    def _block_fully_open(walls: List[List[int]], left: int, top: int) -> bool:
        for y in range(top, top + 3):
            for x in range(left, left + 2):
                if walls[y][x] & EAST:
                    return False
        for y in range(top, top + 2):
            for x in range(left, left + 3):
                if walls[y][x] & SOUTH:
                    return False
        return True
