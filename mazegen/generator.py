from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Tuple


NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_CLOSED = NORTH | EAST | SOUTH | WEST  # 15

_DIRECTIONS: Dict[str, Tuple[int, int, int, int]] = {
    "N": (0, -1, NORTH, SOUTH),
    "E": (1, 0, EAST, WEST),
    "S": (0, 1, SOUTH, NORTH),
    "W": (-1, 0, WEST, EAST),
}

Coord = Tuple[int, int]


class MazeGenerationError(Exception):
    """Raised when a maze cannot be generated due to invalid parameters or
    an internal error."""


def _open_count(cell: int) -> int:
    return 4 - bin(cell & ALL_CLOSED).count("1")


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

    width: int
    height: int
    walls: List[List[int]]
    entry: Coord
    exit: Coord
    perfect: bool
    seed: int
    blocked: FrozenSet[Coord] = field(default_factory=frozenset)

    def is_wall(self, x: int, y: int, direction: str) -> bool:
        _, _, bit, _ = _DIRECTIONS[direction]
        return bool(self.walls[y][x] & bit)

    def shortest_path(self) -> List[str]:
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
        return [
            "".join(format(cell, "x") for cell in row) for row in self.walls
        ]


class MazeGenerator:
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

        reserved = {self.entry, self.exit}
        if not self.perfect:
            reserved |= {
                (0, 0), (self.width - 1, 0),
                (0, self.height - 1), (self.width - 1, self.height - 1),
                (self.width // 2, self.height // 2),
            }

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

    def _make_playable(
        self,
        walls: List[List[int]],
        rng: random.Random,
        blocked: List[Coord],
        min_loops: int = 2,
        max_dead_ends: int = 2,
        max_attempts: int = 4000,
    ) -> None:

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
