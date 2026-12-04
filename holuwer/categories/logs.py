"""Facts that count log entries this year on one of the most active Wikipedias."""

from .. import replicas
from .base import Category, Fact

MOST_ACTIVE_WIKIPEDIAS_COUNT = 100
# Outside Toolforge the API is the fallback. Stop after this many entries,
# because a count from a large wiki takes too many requests.
API_FALLBACK_MAX_ENTRIES = 20000


class LogActionCount(Category):
    max_per_game = 3
    pool_size = 3

    def __init__(self, log_type, log_action, label_template):
        self.log_type = log_type
        self.log_action = log_action
        self.label_template = label_template
        self.key = f"log_{log_type}_{log_action}"

    def sample(self, context):
        wiki = context.rng.choice(context.wikis.most_active_wikipedias(MOST_ACTIVE_WIKIPEDIAS_COUNT))
        year_start = f"{context.year}0101000000"
        if replicas.is_available():
            entry_count = replicas.query_scalar(
                wiki.dbname,
                "SELECT COUNT(*) FROM logging_logindex"
                " WHERE log_type = %s AND log_action = %s AND log_timestamp >= %s",
                (self.log_type, self.log_action, year_start),
            )
        else:
            entry_count = self._count_with_api(context, wiki, year_start)
            if entry_count is None:
                return None
        return Fact(
            category=self.key,
            label=self.label_template.format(wiki=wiki.name, year=context.year),
            value=entry_count,
            source_url=wiki.page_url(f"Special:Log/{self.log_type}"),
            from_obscure_wiki=context.wikis.is_obscure(wiki),
        )

    def _count_with_api(self, context, wiki, year_start):
        log_entries = context.api.query_all(
            wiki.api_url,
            "logevents",
            leaction=f"{self.log_type}/{self.log_action}",
            ledir="newer",
            lestart=year_start,
            leprop="ids",
            lelimit="max",
        )
        entry_count = 0
        for _ in log_entries:
            entry_count += 1
            if entry_count > API_FALLBACK_MAX_ENTRIES:
                return None
        return entry_count
