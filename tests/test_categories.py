import random
import re
import unittest
from datetime import datetime, timezone
from unittest import mock

from holuwer.categories import global_actions, wiki_settings
from holuwer.categories.base import GenerationContext, mediawiki_timestamp


def sql_like_matches(pattern, text):
    regex = "".join(".*" if char == "%" else "." if char == "_" else re.escape(char) for char in pattern)
    return re.fullmatch(regex, text, re.DOTALL) is not None


def make_context():
    return GenerationContext(
        api=None, wikis=None, rng=random.Random(1), year=2026,
        generated_at=datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc),
    )


class MediawikiTimestampTest(unittest.TestCase):
    def test_formats_fourteen_digits(self):
        self.assertEqual(mediawiki_timestamp(datetime(2026, 1, 2, 3, 4, 5)), "20260102030405")


class GlobalLockPatternTest(unittest.TestCase):
    pattern = global_actions.global_lock_count().params_pattern

    def test_matches_a_lock(self):
        params = 'a:2:{s:8:"4::added";a:1:{i:0;s:6:"locked";}s:10:"5::removed";a:0:{}}'
        self.assertTrue(sql_like_matches(self.pattern, params))

    def test_matches_a_lock_with_hide(self):
        params = 'a:2:{s:8:"4::added";a:2:{i:0;s:6:"locked";i:1;s:6:"hidden";}s:10:"5::removed";a:0:{}}'
        self.assertTrue(sql_like_matches(self.pattern, params))

    def test_does_not_match_an_unlock(self):
        params = 'a:2:{s:8:"4::added";a:0:{}s:10:"5::removed";a:1:{i:0;s:6:"locked";}}'
        self.assertFalse(sql_like_matches(self.pattern, params))


class GlobalLogCountTest(unittest.TestCase):
    def test_skips_a_zero_count(self):
        with mock.patch.object(global_actions.replicas, "is_available", return_value=True), \
                mock.patch.object(global_actions.replicas, "query_scalar", return_value=0):
            self.assertIsNone(global_actions.global_block_count().sample(make_context()))

    def test_returns_a_fact(self):
        with mock.patch.object(global_actions.replicas, "is_available", return_value=True), \
                mock.patch.object(global_actions.replicas, "query_scalar", return_value=1234) as query:
            fact = global_actions.global_lock_count().sample(make_context())
        self.assertEqual(fact.value, 1234)
        self.assertEqual(fact.label, "Global locks made by stewards in 2026")
        dbname, sql, params = query.call_args.args
        self.assertEqual(dbname, "metawiki")
        self.assertEqual(sql.count("%s"), len(params))


class EnabledEditFilterCountTest(unittest.TestCase):
    def test_skips_a_wiki_that_hides_its_filters(self):
        hidden_wiki = mock.Mock(api_url="https://hidden.example/w/api.php")
        hidden_wiki.name = "Hidden Wikipedia"
        open_wiki = mock.Mock(api_url="https://open.example/w/api.php")
        open_wiki.name = "Open Wikipedia"
        open_wiki.page_url.return_value = ""

        def query_all(api_url, *args, **kwargs):
            if api_url == hidden_wiki.api_url:
                raise wiki_settings.ApiError(api_url, {"code": "permissiondenied"})
            yield from [{"id": 1}, {"id": 2}]

        context = make_context()
        context.rng = mock.Mock()
        context.rng.choice.side_effect = [hidden_wiki, open_wiki]
        context.wikis = mock.Mock()
        context.api = mock.Mock()
        context.api.query_all.side_effect = lambda api_url, *a, **k: query_all(api_url)
        fact = wiki_settings.EnabledEditFilterCount().sample(context)
        self.assertEqual((fact.label, fact.value), ("Enabled edit filters on Open Wikipedia", 2))


if __name__ == "__main__":
    unittest.main()
