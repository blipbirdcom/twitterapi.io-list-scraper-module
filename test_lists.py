import os
import unittest
from unittest.mock import Mock, patch

import requests

from twitter_list_scraper import ListScraper, TwitterAPIClient


def page(tweets, cursor=None):
    response = Mock(status_code=200, headers={})
    response.json.return_value = {"tweets": tweets, "has_next_page": bool(cursor), "next_cursor": cursor}
    return response


@patch.dict(os.environ, {"BLIPBIRD_API_KEY": "new", "TWITTER_API_KEY": "old",
                         "TWITTER_API_BASE_URL": "https://custom.invalid"}, clear=True)
class ListTests(unittest.TestCase):
    def test_filtered_pages_and_keys(self):
        client = TwitterAPIClient(blipbird=True)
        self.assertEqual(client.session.headers["X-API-Key"], "new")
        client.session.get = Mock(side_effect=[
            page([{"id": "1", "text": "hello", "author": {"userName": "user"}}], "next"),
            page([{"id": "2", "text": "@reply"}]),
        ])
        tweets = ListScraper(client).scrape_list("123")
        self.assertEqual([t["author_handle"] for t in tweets], ["user"])
        call = client.session.get.call_args
        self.assertEqual(call.args[0], "https://api.blipbird.com/twitter/list/tweets")
        self.assertFalse(call.kwargs["allow_redirects"])
        self.assertEqual(call.kwargs["params"]["cursor"], "next")
        self.assertFalse(call.kwargs["params"]["includeReplies"])
        self.assertIn("sinceTime", call.kwargs["params"])
        old = TwitterAPIClient()
        self.assertEqual((old.base_url, old.api_key), ("https://custom.invalid", "old"))

    def test_no_key_fallback(self):
        del os.environ["BLIPBIRD_API_KEY"]
        with self.assertRaises(ValueError):
            TwitterAPIClient(blipbird=True)

    def test_failed_or_repeated_page_never_returns_a_partial_list(self):
        for second in (page([{"id": "2"}], "x"), Mock(status_code=429), requests.Timeout()):
            client = TwitterAPIClient(blipbird=True)
            client.session.get = Mock(side_effect=[page([{"id": "1"}], "x"), second])
            with self.assertRaises((RuntimeError, requests.Timeout)):
                client.get_list_tweets("123")
            self.assertEqual(client.session.get.call_count, 2)
