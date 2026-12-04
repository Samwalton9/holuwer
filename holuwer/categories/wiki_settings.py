"""Facts about the protections and edit filters of one of the largest Wikipedias."""

from datetime import timedelta

from .. import replicas
from .base import Category, Fact, mediawiki_timestamp

LARGEST_WIKIPEDIAS_COUNT = 100
PROTECTION_EXPIRY_PERIOD_DAYS = 7


class EnabledEditFilterCount(Category):
    key = "enabled_edit_filters"
    max_per_game = 2
    pool_size = 3

    def sample(self, context):
        wiki = context.rng.choice(context.wikis.largest_wikipedias(LARGEST_WIKIPEDIAS_COUNT))
        # The list includes private filters, but not their details.
        enabled_filters = context.api.query_all(
            wiki.api_url, "abusefilters", abfshow="enabled|!deleted", abfprop="id", abflimit="max"
        )
        return Fact(
            category=self.key,
            label=f"Enabled edit filters on {wiki.name}",
            value=sum(1 for _ in enabled_filters),
            source_url=wiki.page_url("Special:AbuseFilter"),
        )


class ExpiringProtectionCount(Category):
    key = "expiring_protections"
    max_per_game = 2
    pool_size = 3

    def sample(self, context):
        if not replicas.is_available():
            return None
        wiki = context.rng.choice(context.wikis.largest_wikipedias(LARGEST_WIKIPEDIAS_COUNT))
        period_end = context.generated_at + timedelta(days=PROTECTION_EXPIRY_PERIOD_DAYS)
        # pr_expiry is "infinity" for protections that do not expire. That
        # value sorts after every timestamp, so the range leaves it out.
        page_count = replicas.query_scalar(
            wiki.dbname,
            "SELECT COUNT(DISTINCT pr_page) FROM page_restrictions WHERE pr_expiry > %s AND pr_expiry <= %s",
            (mediawiki_timestamp(context.generated_at), mediawiki_timestamp(period_end)),
        )
        return Fact(
            category=self.key,
            label=f"Pages on {wiki.name} whose protection expires in the next {PROTECTION_EXPIRY_PERIOD_DAYS} days",
            value=page_count,
            source_url=wiki.page_url("Special:ProtectedPages"),
        )
