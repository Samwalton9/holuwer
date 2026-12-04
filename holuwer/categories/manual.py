"""Facts with values that a person enters in config/manual_facts.toml."""

import tomllib

from .. import settings
from .base import Category, Fact

MANUAL_FACTS_PATH = settings.CONFIG_DIR / "manual_facts.toml"


class ManualFact(Category):
    key = "manual"

    def __init__(self):
        with MANUAL_FACTS_PATH.open("rb") as config_file:
            entries = tomllib.load(config_file).get("fact", [])
        # Ignore entries that do not have a value yet.
        self.entries = [entry for entry in entries if isinstance(entry.get("value"), int)]
        self.pool_size = len(self.entries)
        self.max_per_game = 1
        self._unused_entries = []

    def sample(self, context):
        if not self._unused_entries:
            self._unused_entries = list(self.entries)
            context.rng.shuffle(self._unused_entries)
        entry = self._unused_entries.pop()
        return Fact(
            category=f"manual:{entry['key']}",
            label=entry["label"],
            value=entry["value"],
            source_url=entry.get("source_url", ""),
            note=entry.get("note", ""),
        )
