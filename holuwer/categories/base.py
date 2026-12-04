"""The interface that each category of fact implements."""

from dataclasses import asdict, dataclass
from datetime import datetime


@dataclass(frozen=True)
class Fact:
    category: str
    label: str
    value: int
    source_url: str
    note: str = ""
    # True for a Wikipedia that most players do not know. Facts that do not
    # come from one wiki are never obscure.
    from_obscure_wiki: bool = False

    def to_dict(self):
        return asdict(self)


@dataclass
class GenerationContext:
    api: object
    wikis: object
    rng: object
    year: int
    generated_at: datetime


def mediawiki_timestamp(moment):
    """Return a datetime in the 14-digit format that MediaWiki tables use."""
    return moment.strftime("%Y%m%d%H%M%S")


class Category:
    """A kind of fact. Subclasses set the attributes and implement sample()."""

    key = ""
    # The maximum number of facts from this category in one game.
    max_per_game = 1
    # The number of facts to sample for the pool. A larger pool gives
    # the pairing step more choice.
    pool_size = 1

    def sample(self, context):
        """Return one Fact, or None if this attempt found no usable fact."""
        raise NotImplementedError
