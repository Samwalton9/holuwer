"""Facts about the protections and edit filters of one of the most active Wikipedias."""

from datetime import timedelta

from .. import replicas
from ..wikis import ApiError
from .base import Category, Fact, mediawiki_timestamp

MOST_ACTIVE_WIKIPEDIAS_COUNT = 100
ATTEMPTS_PER_SAMPLE = 5
PROTECTION_EXPIRY_PERIOD_DAYS = 7


class EnabledEditFilterCount(Category):
    key = "enabled_edit_filters"
    max_per_game = 2
    pool_size = 3

    def sample(self, context):
        for _ in range(ATTEMPTS_PER_SAMPLE):
            wiki = context.rng.choice(context.wikis.most_active_wikipedias(MOST_ACTIVE_WIKIPEDIAS_COUNT))
            # The list includes private filters, but not their details.
            enabled_filters = context.api.query_all(
                wiki.api_url, "abusefilters", abfshow="enabled|!deleted", abfprop="id", abflimit="max"
            )
            try:
                filter_count = sum(1 for _ in enabled_filters)
            except ApiError as error:
                # Some wikis do not let anonymous users see their filters. Try another wiki.
                if error.code == "permissiondenied":
                    continue
                raise
            return Fact(
                category=self.key,
                label=f"Enabled edit filters on {wiki.name}",
                value=filter_count,
                source_url=wiki.page_url("Special:AbuseFilter"),
                from_obscure_wiki=context.wikis.is_obscure(wiki),
            )
        return None


class ExpiringProtectionCount(Category):
    key = "expiring_protections"
    max_per_game = 2
    pool_size = 3

    def sample(self, context):
        if not replicas.is_available():
            return None
        wiki = context.rng.choice(context.wikis.most_active_wikipedias(MOST_ACTIVE_WIKIPEDIAS_COUNT))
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
            from_obscure_wiki=context.wikis.is_obscure(wiki),
        )
