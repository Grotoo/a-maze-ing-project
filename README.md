*This project has been created as part of the 42 curriculum by escheffe, fgallape.*

## Description

A-Maze-ing is a Python maze generator and viewer. Given a config file, it
generates either a **perfect maze** (exactly one path between entry and
exit) or a **Pac-Man-style playable board** (fully connected, at least
two independent loops, only a couple of dead ends), writes it to a file
in a compact hexadecimal wall format, and displays it in the terminal
with interactive controls to regenerate, toggle the solution path, and
change wall colours.

## Instructions

```bash
# install dev/lint/build dependencies
make install

# run with the provided default config
make run

# run with a specific config
make run CONFIG=my_config.txt
# (equivalent to: python3 a_maze_ing.py my_config.txt)

# debug with pdb
make debug

# lint (flake8 + mypy, exact flags required by the subject)
make lint

# rebuild reusable package (.whl at repo root)
make build-package

# clean caches/build artefacts
make clean
```

Requires Python 3.10+. No third-party runtime dependencies — only the
standard library.

### Reusable package install (in another project / venv)

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

### Interactive controls

Once running, the terminal menu offers:

1. Re-generate a new maze (new random seed, re-exported to the output file)
2. Show / hide the shortest path from entry to exit
3. Rotate the wall colours
4. Quit

## Configuration file format

One `KEY=VALUE` pair per line; lines starting with `#` are ignored.
Keys are case-insensitive because the parser normalizes them to uppercase.

| Key           | Description                     | Example              |
|---------------|----------------------------------|----------------------|
| `WIDTH`       | Maze width in cells               | `WIDTH=20`           |
| `HEIGHT`      | Maze height in cells               | `HEIGHT=15`          |
| `ENTRY`       | Entry coordinates (x,y)            | `ENTRY=0,0`          |
| `EXIT`        | Exit coordinates (x,y)              | `EXIT=19,14`         |
| `OUTPUT_FILE` | Where to write the generated maze  | `OUTPUT_FILE=maze.txt` |
| `PERFECT`     | `True` for a single-path maze, `False` for a playable board | `PERFECT=True` |
| `SEED`        | *(optional)* RNG seed for reproducibility | `SEED=42`      |

See `default_config.txt` for a working example.

Complete example:

```text
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=False
SEED=42
```

## Maze generation algorithm

**Recursive backtracker (randomized iterative DFS)** to build a spanning
tree over the grid, which by construction is a perfect maze (exactly one
path between any two cells, and provably free of any 3x3 fully-open
area, since a tree can never contain a cycle).

For the default (non-perfect) Pac-Man mode, we start from that same
spanning tree and then selectively open extra, non-tree walls: each one
closes exactly one graph cycle (a standard graph-theory fact — cycle
rank = edges − nodes + 1 for a connected graph), so opening two extra
walls guarantees at least two independent loops. We prioritise opening
walls next to dead-end cells first, to also shrink the dead-end count,
and reject any opening that would create a forbidden 3x3 open area.

**Why this algorithm:** the recursive backtracker is simple to reason
about, guarantees full connectivity and a single path "for free" (no
extra cycle-detection needed for the perfect case), and — crucially —
it reduces the harder Pac-Man mode to "take a perfect maze and carefully
add loops back in", instead of designing playable-board generation from
scratch.

## What's reusable, and how

The entire maze generation core — the `Maze` data model and the
`MazeGenerator` class (spanning-tree generation, loop-adding, 42-pattern
placement, BFS shortest-path solving) — lives in the standalone
`mazegen` package (`mazegen/generator.py`), with **no import of anything
else in this repository**. It's built into `mazegen-1.0.0-py3-none-any.whl`
at the repository root and can be `pip install`-ed and imported into any
future project independently of `a_maze_ing.py`.

Everything else — config parsing, hex-format export, ASCII rendering,
and the interactive controller — is project-specific glue that imports
`mazegen`, not the other way around.

### mazegen usage documentation

Create venvs and install the wheel in each one to test that the package is

```bash
python3 -m venv venv_test && . venv_test/bin/activate
```

Install it on its own:

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

Instantiate and generate a basic maze:

```python
from mazegen.generator import MazeGenerator

generator = MazeGenerator(width=20, height=15, entry=(0, 0), exit=(19, 14))
maze = generator.generate()
```

Pass custom parameters:

```python
generator = MazeGenerator(
    width=30,
    height=20,
    entry=(0, 0),
    exit=(29, 19),
    perfect=False,          # Pac-Man-style playable board (default is True)
    seed=1234,               # reproducible: same seed -> same maze
    place_42_pattern=True,   # carve the "42" pattern of closed cells
)
maze = generator.generate()
print("seed actually used:", maze.seed)  # always concrete, even if you
                                          # didn't pass one yourself
```

Access the generated structure:

```python
maze.width, maze.height      # dimensions
maze.entry, maze.exit        # (x, y) coordinates
maze.walls                   # maze.walls[y][x] -> bitmask of closed walls
                              #   bit 1=North, 2=East, 4=South, 8=West
maze.blocked                 # frozenset of "42"-pattern cells (closed, isolated)
maze.is_wall(x, y, "N")      # True/False for a specific wall
```

Access a solution:

```python
path = maze.shortest_path()  # e.g. ['E', 'E', 'S', 'S', 'W', ...]
```

## Resources

- Recursive backtracker / randomized DFS maze generation (standard
  algorithm, widely documented, e.g. Jamis Buck's "Maze Generation
  Algorithms" write-ups).
- Python `dataclasses`, `typing`, and `pathlib` standard library docs.
- Graph theory background on spanning trees and cycle rank, used to
  reason about the loop-adding step in Pac-Man mode.
- 42 subject attachment: output validator / analyzer scripts used during
  verification of exported maze format and connectivity.

**AI usage:** AI was used for implementation support in specific parts:
ASCII renderer formatting, packaging/wheel setup and final validation
against subject requirements were reviewed and adjusted manually by
escheffe and fgallape before acceptance.

## Team and project management

- **Roles:** 2-person team with shared roles across config parsing,
  generation, solver, export, rendering, packaging, and documentation.
- **Planning:** work was split by milestones and adjusted iteratively
  after testing each stage.
- **What worked well / what we'd improve:** incremental milestones and
  frequent checks worked well; next time we'd formalize review cadence
  earlier.
- **Tools used:** Python, Git, and an AI assistant.

Suggested milestone breakdown used for this project:
1. Config parser
2. Maze data model + perfect maze generation
3. Shortest-path solver
4. Output file export
5. ASCII renderer
6. Interactive controls
7. Non-perfect (Pac-Man) mode + "42" pattern
8. Packaging (`mazegen` wheel), README, Makefile, license
