"""Facts from the statistics and user lists of a random Wikipedia."""

from .base import Category, Fact

ATTEMPTS_PER_SAMPLE = 10
# Pick only from the most active Wikipedias, so that most players know the wiki.
MOST_ACTIVE_WIKIPEDIAS_COUNT = 150


class ArticleCount(Category):
    key = "article_count"
    max_per_game = 3
    pool_size = 6

    def sample(self, context):
        wiki = context.rng.choice(context.wikis.most_active_wikipedias(MOST_ACTIVE_WIKIPEDIAS_COUNT))
        articles = context.api.site_statistics(wiki)["articles"]
        return Fact(
            category=self.key,
            label=f"Articles on {wiki.name}",
            value=articles,
            source_url=wiki.page_url("Special:Statistics"),
            from_obscure_wiki=context.wikis.is_obscure(wiki),
        )


class ActiveAdmins(Category):
    key = "active_admins"
    max_per_game = 3
    pool_size = 6

    def sample(self, context):
        for _ in range(ATTEMPTS_PER_SAMPLE):
            wiki = context.rng.choice(context.wikis.most_active_wikipedias(MOST_ACTIVE_WIKIPEDIAS_COUNT))
            if context.api.site_statistics(wiki)["admins"] == 0:
                continue
            active_admins = context.api.query_all(
                wiki.api_url, "allusers", augroup="sysop", auactiveusers=1, aulimit="max"
            )
            return Fact(
                category=self.key,
                label=f"Active administrators on {wiki.name}",
                value=sum(1 for _ in active_admins),
                source_url=wiki.page_url("Special:ActiveUsers") + "?groups=sysop",
                from_obscure_wiki=context.wikis.is_obscure(wiki),
                note="Administrators who made an edit or action in the last 30 days.",
            )
        return None
