"""Read and write the stored game for each day."""

import json

from . import settings


def game_path(game_date):
    return settings.GAMES_DIR / f"{game_date.isoformat()}.json"


def load_game(game_date):
    path = game_path(game_date)
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_game(game_date, game):
    path = game_path(game_date)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temporary file first, so that a reader never sees half a game.
    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(game, indent=1))
    temporary_path.replace(path)
