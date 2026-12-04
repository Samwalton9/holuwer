"""Paths and runtime settings, read from the environment."""

import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_DIR / "config"

# On Toolforge the build service sets TOOL_DATA_DIR to the tool home.
DATA_DIR = Path(
    os.environ.get("HOLUWER_DATA_DIR")
    or (Path(os.environ["TOOL_DATA_DIR"]) / "data" if "TOOL_DATA_DIR" in os.environ else PROJECT_DIR / "data")
)
GAMES_DIR = DATA_DIR / "games"

USER_AGENT = os.environ.get(
    "HOLUWER_USER_AGENT",
    "holuwer/0.1 (https://holuwer.toolforge.org; https://github.com/Samwalton9/holuwer)",
)

PAIRS_PER_GAME = 10

# For local development: serve dev/example_game.json instead of a stored game.
USE_EXAMPLE_GAME = os.environ.get("HOLUWER_EXAMPLE_GAME") == "1"
EXAMPLE_GAME_PATH = PROJECT_DIR / "dev" / "example_game.json"
