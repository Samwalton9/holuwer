"""The Flask app that serves the game page and the game data."""

import json
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template

from . import settings, storage

app = Flask(
    __name__,
    template_folder=str(settings.PROJECT_DIR / "templates"),
    static_folder=str(settings.PROJECT_DIR / "static"),
)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/today")
def today_game():
    if settings.USE_EXAMPLE_GAME:
        game = json.loads(settings.EXAMPLE_GAME_PATH.read_text())
        game["date"] = datetime.now(timezone.utc).date().isoformat()
        return jsonify(game)
    game = storage.load_game(datetime.now(timezone.utc).date())
    if game is None:
        return jsonify({"error": "There is no game for today yet."}), 404
    return jsonify(game)
