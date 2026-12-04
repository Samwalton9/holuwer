"""Facts about how often particular pages are edited."""

from datetime import timedelta

from .. import replicas
from .base import Category, Fact, mediawiki_timestamp

ANI_NAMESPACE = 4
ANI_TITLE = "Administrators'_noticeboard/Incidents"
SANDBOX_WIKIDATA_ITEM = "Q3938"
SANDBOX_MOST_ACTIVE_WIKIPEDIAS_COUNT = 30
SANDBOX_PERIOD_DAYS = 7


class AniRevisionCount(Category):
    key = "ani_revisions"

    def sample(self, context):
        if not replicas.is_available():
            return None
        revision_count = replicas.query_scalar(
            "enwiki",
            "SELECT COUNT(*) FROM revision WHERE rev_timestamp >= %s AND rev_page ="
            " (SELECT page_id FROM page WHERE page_namespace = %s AND page_title = %s)",
            (f"{context.year}0101000000", ANI_NAMESPACE, ANI_TITLE),
        )
        return Fact(
            category=self.key,
            label=f"Edits to the English Wikipedia's Administrators' noticeboard/Incidents in {context.year}",
            value=revision_count,
            source_url="https://en.wikipedia.org/w/index.php?title=Wikipedia:Administrators%27_noticeboard/Incidents&action=history",
        )


class SandboxEditCount(Category):
    key = "sandbox_edits"
    max_per_game = 2
    pool_size = 3

    def sample(self, context):
        if not replicas.is_available():
            return None
        sandbox_titles = self._sandbox_titles(context)
        candidate_wikis = [
            wiki for wiki in context.wikis.most_active_wikipedias(SANDBOX_MOST_ACTIVE_WIKIPEDIAS_COUNT)
            if wiki.dbname in sandbox_titles
        ]
        wiki = context.rng.choice(candidate_wikis)
        sandbox_title = sandbox_titles[wiki.dbname]
        pages = context.api.get(wiki.api_url, action="query", titles=sandbox_title, redirects=1)["query"]["pages"]
        if not pages or "missing" in pages[0]:
            return None
        period_start = context.generated_at - timedelta(days=SANDBOX_PERIOD_DAYS)
        revision_count = replicas.query_scalar(
            wiki.dbname,
            "SELECT COUNT(*) FROM revision WHERE rev_page = %s AND rev_timestamp >= %s",
            (pages[0]["pageid"], mediawiki_timestamp(period_start)),
        )
        return Fact(
            category=self.key,
            label=f"Edits to the sandbox on {wiki.name} in the last {SANDBOX_PERIOD_DAYS} days",
            value=revision_count,
            source_url=wiki.page_url(pages[0]["title"]) + "?action=history",
            from_obscure_wiki=context.wikis.is_obscure(wiki),
        )

    def _sandbox_titles(self, context):
        """Return the sandbox title for each wiki, from the Wikidata sitelinks."""
        if not hasattr(self, "_cached_sandbox_titles"):
            entity = context.api.get(
                "https://www.wikidata.org/w/api.php",
                action="wbgetentities", ids=SANDBOX_WIKIDATA_ITEM, props="sitelinks",
            )["entities"][SANDBOX_WIKIDATA_ITEM]
            self._cached_sandbox_titles = {
                dbname: sitelink["title"] for dbname, sitelink in entity["sitelinks"].items()
            }
        return self._cached_sandbox_titles
