# mazegen

A standalone, reusable maze generator with no dependency on the rest of
the A-Maze-ing project. Produces either perfect mazes (exactly one path
between two points) or Pac-Man-style playable boards (fully connected,
looped, few dead ends), with reproducible generation via a seed.

## Install

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

## Basic usage

```python
from mazegen.generator import MazeGenerator

generator = MazeGenerator(
    width=20,
    height=15,
    entry=(0, 0),
    exit=(19, 14),
)
maze = generator.generate()
```

## Custom parameters

```python
generator = MazeGenerator(
    width=30,
    height=20,
    entry=(0, 0),
    exit=(29, 19),
    perfect=False,        # Pac-Man-style playable board (default is True)
    seed=1234,             # reproducible: same seed -> same maze
    place_42_pattern=True,  # carve the "42" pattern of closed cells
)
maze = generator.generate()
print("seed actually used:", maze.seed)  # always concrete, even if you
                                          # didn't pass one yourself
```

## Accessing the generated structure

```python
maze.width, maze.height      # dimensions
maze.entry, maze.exit        # (x, y) coordinates
maze.walls                   # maze.walls[y][x] -> bitmask of closed walls
                              #   bit 1=North, 2=East, 4=South, 8=West
maze.blocked                 # frozenset of "42"-pattern cells (closed, isolated)
maze.is_wall(x, y, "N")      # True/False for a specific wall
```

## Accessing a solution

```python
path = maze.shortest_path()  # e.g. ['E', 'E', 'S', 'S', 'W', ...]
```

`maze.to_hex_rows()` is also available if you want the same one-hex-digit-
per-cell rows used by the A-Maze-ing output file format, in case a future
project wants that exact representation.
