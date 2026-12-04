"""Access to the MediaWiki Action API and the list of Wikimedia wikis."""

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from . import settings

PROJECT_NAMES = {
    "wiki": "Wikipedia",
    "wiktionary": "Wiktionary",
    "wikibooks": "Wikibooks",
    "wikinews": "Wikinews",
    "wikiquote": "Wikiquote",
    "wikisource": "Wikisource",
    "wikiversity": "Wikiversity",
    "wikivoyage": "Wikivoyage",
}

# The sitematrix gives wrong or vague names for some special wikis.
# Wikipedias outside this many of the most active are "obscure". A pair
# cannot have obscure wikis on both sides.
WELL_KNOWN_WIKIPEDIAS_COUNT = 50

SPECIAL_WIKI_NAMES = {
    "commonswiki": "Wikimedia Commons",
    "metawiki": "Meta-Wiki",
    "specieswiki": "Wikispecies",
    "wikidatawiki": "Wikidata",
}

ACTIVITY_CACHE_MAX_AGE = timedelta(days=7)


class ApiError(RuntimeError):
    def __init__(self, api_url, error):
        super().__init__(f"API error from {api_url}: {error}")
        self.code = error.get("code")


@dataclass(frozen=True)
class Wiki:
    dbname: str
    name: str
    url: str
    project: str

    @property
    def api_url(self):
        return f"{self.url}/w/api.php"

    def page_url(self, title):
        return f"{self.url}/wiki/{urllib.parse.quote(title.replace(' ', '_'), safe=':/')}"


class ApiClient:
    def __init__(self, user_agent=settings.USER_AGENT):
        self.user_agent = user_agent

    def get(self, api_url, **params):
        params = {"format": "json", "formatversion": "2", **params}
        request = urllib.request.Request(
            f"{api_url}?{urllib.parse.urlencode(params)}",
            headers={"User-Agent": self.user_agent},
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    body = json.load(response)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if "error" in body:
            raise ApiError(api_url, body["error"])
        return body

    def query_all(self, api_url, list_name, **params):
        """Yield every entry of a list query. Follow continuation."""
        continue_params = {}
        while True:
            body = self.get(api_url, action="query", list=list_name, **params, **continue_params)
            yield from body.get("query", {}).get(list_name, [])
            if "continue" not in body:
                return
            continue_params = body["continue"]

    def site_statistics(self, wiki):
        body = self.get(wiki.api_url, action="query", meta="siteinfo", siprop="statistics")
        return body["query"]["statistics"]

    def open_wikis(self):
        """Return all public, open Wikimedia wikis from the sitematrix."""
        body = self.get(
            "https://meta.wikimedia.org/w/api.php",
            action="sitematrix",
            smlangprop="code|localname|site",
            smlimit="max",
        )
        open_wikis = []
        for key, entry in body["sitematrix"].items():
            if key == "count":
                continue
            if key == "specials":
                sites = [(site, SPECIAL_WIKI_NAMES.get(site["dbname"], site.get("sitename"))) for site in entry]
            else:
                sites = [
                    (site, f"{entry['localname']} {PROJECT_NAMES.get(site['code'], site['code'])}")
                    for site in entry["site"]
                ]
            for site, name in sites:
                if any(site.get(flag) for flag in ("closed", "private", "fishbowl", "nonglobal")):
                    continue
                open_wikis.append(Wiki(site["dbname"], name, site["url"], site["code"]))
        return open_wikis


class WikiDirectory:
    """The list of wikis, with lookups and a cache of active user counts."""

    def __init__(self, api, wikis):
        self.api = api
        self.by_dbname = {wiki.dbname: wiki for wiki in wikis}
        self._loaded_active_user_counts = None

    def get(self, dbname):
        return self.by_dbname.get(dbname)

    def wikipedias(self):
        return [wiki for wiki in self.by_dbname.values() if wiki.project == "wiki"]

    def most_active_wikipedias(self, count):
        """Return the Wikipedias with the most active users.

        Active users are a better measure than articles, because bots made
        most of the articles on some wikis with small communities.
        """
        if self._loaded_active_user_counts is None:
            self._loaded_active_user_counts = self._active_user_counts()
        active_user_counts = self._loaded_active_user_counts
        ranked = sorted(self.wikipedias(), key=lambda wiki: active_user_counts.get(wiki.dbname, 0), reverse=True)
        return ranked[:count]

    def is_obscure(self, wiki):
        """Return True for a Wikipedia outside the most active ones.

        Other projects, for example Commons and Wikidata, are never obscure.
        """
        return wiki.project == "wiki" and wiki not in self.most_active_wikipedias(WELL_KNOWN_WIKIPEDIAS_COUNT)

    def _active_user_counts(self):
        cache_path = settings.DATA_DIR / "wikipedia_activity.json"
        if cache_path.exists():
            cached = json.loads(cache_path.read_text())
            fetched_at = datetime.fromisoformat(cached["fetched_at"])
            if datetime.now(timezone.utc) - fetched_at < ACTIVITY_CACHE_MAX_AGE:
                return cached["active_user_counts"]

        # Send one request at a time, as the API etiquette asks.
        active_user_counts = {}
        for wiki in self.wikipedias():
            try:
                active_user_counts[wiki.dbname] = self.api.site_statistics(wiki)["activeusers"]
            except (OSError, RuntimeError):
                continue
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "active_user_counts": active_user_counts,
        }))
        return active_user_counts
