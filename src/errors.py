from __future__ import annotations


class AMazeIngError(Exception):
    """Base class for every error"""


class ConfigError(AMazeIngError):
    """Raised when the configuration file is missing, malformed, or
    contains values that don't make sense"""


class MazeGenerationError(AMazeIngError):
    """Raised when a maze cannot be generated for the given parameters
    (including 42 pattern)"""


class ExportError(AMazeIngError):
    """Raised when the maze cannot be written to the output file"""
