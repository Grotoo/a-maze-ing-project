"""Custom exceptions for the a-maze-ing project.

Using a small, specific exception hierarchy (instead of letting built-in
exceptions like ValueError or KeyError propagate) lets the top-level
program catch one thing per stage and print a clean, user-facing error
message instead of a raw Python traceback.
"""

from __future__ import annotations


class AMazeIngError(Exception):
    """Base class for every error raised by this project.

    Catching this single type at the top level of ``a_maze_ing.py`` is
    enough to guarantee the program never crashes with an unhandled
    traceback, satisfying the subject's "handle all errors gracefully"
    requirement.
    """


class ConfigError(AMazeIngError):
    """Raised when the configuration file is missing, malformed, or
    contains values that don't make sense (out of bounds coordinates,
    non-numeric width, etc.).
    """


class MazeGenerationError(AMazeIngError):
    """Raised when a maze cannot be generated for the given parameters
    (e.g. a size too small to fit the '42' pattern, or an unreachable
    exit).
    """


class ExportError(AMazeIngError):
    """Raised when the maze cannot be written to the output file
    (permissions, disk full, invalid path, etc.).
    """
