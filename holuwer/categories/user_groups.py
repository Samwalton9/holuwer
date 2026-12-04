"""Facts about how many users hold a right on a wiki from a fixed list."""

import tomllib

from .. import settings
from .base import Category, Fact

FUNCTIONARY_WIKIS_PATH = settings.CONFIG_DIR / "functionary_wikis.toml"


class GroupMemberCount(Category):
    max_per_game = 2
    pool_size = 3

    def __init__(self, group, group_label):
        self.group = group
        self.group_label = group_label
        self.key = f"{group}_count"

    def sample(self, context):
        with FUNCTIONARY_WIKIS_PATH.open("rb") as config_file:
            dbnames = tomllib.load(config_file)[self.group]
        wiki = context.wikis.get(context.rng.choice(dbnames))
        if wiki is None:
            return None
        members = context.api.query_all(wiki.api_url, "allusers", augroup=self.group, aulimit="max")
        return Fact(
            category=self.key,
            label=f"{self.group_label} on {wiki.name}",
            value=sum(1 for _ in members),
            source_url=wiki.page_url(f"Special:ListUsers/{self.group}"),
            from_obscure_wiki=context.wikis.is_obscure(wiki),
        )
