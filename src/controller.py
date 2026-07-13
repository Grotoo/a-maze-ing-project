"""Interactive terminal loop tying the generator, exporter, and renderer
together. Provides the three mandatory interactions (chapter V):
regenerate, show/hide shortest path, change wall colours.
"""

from __future__ import annotations

from mazegen.generator import (
    Maze,
    MazeGenerator,
    MazeGenerationError as CoreMazeGenerationError,
)
from src.ascii_renderer import COLOR_NAMES, render
from src.config_parser import MazeConfig
from src.errors import AMazeIngError, MazeGenerationError
from src.maze_exporter import export_maze


def run(config: MazeConfig) -> None:
    """Run the interactive session for the given configuration.

    Generates an initial maze, writes it to the configured output
    file, then loops on a simple numeric menu until the user quits.
    Every action re-uses the same MazeGenerator parameters (except the
    seed, which is left to vary on regeneration so each run is new,
    while still being reproducible on its own thanks to Maze.seed).
    """
    show_path = False
    color_index = 0

    def generate_and_export(seed: int | None = None) -> Maze:
        try:
            generator = MazeGenerator(
                width=config.width,
                height=config.height,
                entry=config.entry,
                exit=config.exit,
                perfect=config.perfect,
                seed=seed,
            )
            maze = generator.generate()
            export_maze(maze, config.output_file)
            return maze
        except CoreMazeGenerationError as exc:
            raise MazeGenerationError(str(exc)) from exc

    maze = generate_and_export(seed=config.seed)

    while True:
        print(render(maze, show_path=show_path, color_index=color_index))
        print(f"\n=== A-Maze-ing (seed={maze.seed}) ===")
        print("1. Re-generate a new maze")
        print("2. Show / Hide the shortest path")
        print("3. Rotate the wall colours")
        print("4. Quit")

        try:
            choice = input("Choice? (1-4): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return

        if choice == "1":
            try:
                maze = generate_and_export()
            except AMazeIngError as exc:
                print(f"Could not regenerate maze: {exc}")
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            color_index += 1
            print(
                f"Wall colour: {COLOR_NAMES[color_index % len(COLOR_NAMES)]}"
            )
        elif choice == "4":
            print("Goodbye!")
            return
        else:
            print(f"Invalid choice: {choice!r}. Please enter 1-4.")
