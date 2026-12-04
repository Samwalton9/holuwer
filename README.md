# Holuwer

A daily higher-or-lower game about Wikimedia project data, for users with
extended rights. Each day every player sees the same 10 pairs of numbers
and picks the larger one in each pair.

Hosted on Toolforge at https://holuwer.toolforge.org.

## How it works

- `holuwer/generate.py` runs once a day as a Toolforge job. It samples facts
  from each category in `holuwer/categories/`, pairs them so that each pair
  is fair (no ties, no lopsided values), and saves the game as JSON in the
  data directory. By default it builds tomorrow's game.
- `holuwer/web.py` is a Flask app that serves the page and `/api/today`.
- `static/app.js` is the Vue + Codex front end. Progress and streaks are kept
  in the browser's local storage. Vue and Codex are in `static/vendor/`,
  because Toolforge does not allow pages to load assets from third-party CDNs.

### Adding a category

Subclass `Category` in `holuwer/categories/`, implement `sample()` to return
a `Fact`, and add it to `all_categories()`. Set `max_per_game` and `pool_size`.

### Manual facts

Numbers that cannot be fetched go in `config/manual_facts.toml`.

## Local development

Local development uses example data instead of the live wikis:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
HOLUWER_EXAMPLE_GAME=1 flask --app holuwer.web run --debug
python3 -m unittest discover -s tests -t .
```

## Deployment on Toolforge

```sh
ssh login.toolforge.org
become holuwer
toolforge build start https://github.com/Samwalton9/holuwer
toolforge webservice buildservice start --mount=all
# Build tomorrow's game at 23:00 UTC, and try again at 23:30 if it failed.
toolforge jobs run generate --image tool-holuwer/tool-holuwer:latest \
  --command generate --schedule "0 23 * * *" --mount=all --emails onfailure
toolforge jobs run generate-retry --image tool-holuwer/tool-holuwer:latest \
  --command generate --schedule "30 23 * * *" --mount=all --emails onfailure
```

To build today's game by hand: `toolforge jobs run generate-now --image
tool-holuwer/tool-holuwer:latest --command "generate $(date -u +%F)" --mount=all`.

## License

MIT. See `LICENSE`.
