"""mazegen: standalone, reusable maze generator package.

Public API:
    MazeGenerator  - configure and generate a maze
    Maze           - the generated maze (walls, entry/exit, solver)
    MazeGenerationError
"""

from mazegen.generator import Maze, MazeGenerationError, MazeGenerator

__all__ = ["Maze", "MazeGenerator", "MazeGenerationError"]
__version__ = "1.0.0"
