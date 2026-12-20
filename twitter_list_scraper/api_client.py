"""
Twitter API Client for interacting with twitterapi.io
"""
import os
import time
import requests
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
import random

class TwitterAPIClient:
    """Client for making requests to the Twitter API via twitterapi.io"""
    def __init__(self, api_key=None, base_url=None, max_retry_attempts=3, *, blipbird=False):
        self.blipbird = blipbird
        if blipbird:
            if api_key is not None or base_url is not None:
                raise ValueError("Use only BLIPBIRD_API_KEY with blipbird=True")
            self.base_url = "https://api.blipbird.com"
            self.api_key = os.getenv("BLIPBIRD_API_KEY", "").strip()
            if not self.api_key:
                raise ValueError("Set BLIPBIRD_API_KEY before fetching lists")
        else:
            self.base_url = base_url or os.environ.get("TWITTER_API_BASE_URL", "https://api.twitterapi.io")
            self.api_key = api_key or os.environ.get("TWITTER_API_KEY")
            if not self.api_key:
                raise ValueError("API key must be provided via argument or TWITTER_API_KEY environment variable.")
        self.headers = {
            "X-API-Key": self.api_key,
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate"
        }
        self.rate_limit_attempts = 0
        self.max_retry_attempts = max_retry_attempts
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=self.max_retry_attempts,
            pool_maxsize=self.max_retry_attempts * 2,
            max_retries=0 if blipbird else 1
        )
        self.session.mount('https://', adapter)
        self.session.mount('http://', adapter)
        print(f"Initialized API client for {self.base_url}")

    def _safe_get_env_int(self, env_var: str, default_value: int) -> int:
        try:
            value = os.environ.get(env_var)
            if value is None:
                return default_value
            clean_value = value.split('#')[0].strip()
            return int(clean_value)
        except (ValueError, TypeError):
            print(f"WARNING: Invalid value for {env_var}, using default: {default_value}")
            return default_value

    def _handle_rate_limit(self, response: requests.Response) -> bool:
        if response.status_code != 400:
            self.rate_limit_attempts = 0
            return False
        rate_limit_wait = self._safe_get_env_int('RATE_LIMIT_WAIT', 60)
        self.rate_limit_attempts += 1
        if self.rate_limit_attempts > self.max_retry_attempts:
            print(f"Exceeded maximum retry attempts ({self.max_retry_attempts}). Giving up.")
            return False
        wait_time = rate_limit_wait * (2 ** (self.rate_limit_attempts - 1))
        jitter = random.uniform(0.5, 1.5)
        wait_time = wait_time * jitter
        print(f"Rate limited. Retry attempt {self.rate_limit_attempts}/{self.max_retry_attempts}. Waiting {wait_time:.1f} seconds...")
        time.sleep(wait_time)
        return True

    def get_list_tweets(self, list_id: str) -> List[Dict[str, Any]]:
        list_id = list_id.strip()
        print(f"Fetching tweets for list ID: {list_id}")
        url = f"{self.base_url}/twitter/list/tweets"
        days_to_scrape = self._safe_get_env_int('DAYS_TO_SCRAPE', 1)
        since_time = int((datetime.now(timezone.utc) - timedelta(days=days_to_scrape)).timestamp())
        params = {
            "listId": list_id,
            "sinceTime": since_time,
            "includeReplies": False
        }
        print(f"Making request for list {list_id} since {days_to_scrape} days ago")
        all_tweets = []
        seen_cursors = set()
        current_cursor = None
        page_count = 0
        while True:
            page_count += 1
            current_page_cursor = current_cursor
            if current_cursor:
                params["cursor"] = current_cursor
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=30,
                    allow_redirects=False
                )
                if self.blipbird and response.status_code != 200:
                    raise RuntimeError(f"List request failed (HTTP {response.status_code})")
                if response.status_code == 400:
                    print(f"Rate limited on page {page_count}. Will retry this specific page.")
                    if self._handle_rate_limit(response):
                        current_cursor = current_page_cursor
                        continue
                if response.status_code != 200:
                    print(f"Error response ({response.status_code}): {response.text}")
                    break
                content_length = response.headers.get('Content-Length')
                if content_length:
                    print(f"Response size: {int(content_length) / 1024:.1f} KB")
                data = response.json()
                if self.blipbird and (not isinstance(data, dict) or not isinstance(data.get("tweets"), list)):
                    raise RuntimeError("Invalid list response")
                tweets_in_page = data.get("tweets", [])
                if tweets_in_page:
                    tweets_count = len(tweets_in_page)
                    all_tweets.extend(tweets_in_page)
                    print(f"Page {page_count}: Retrieved {tweets_count} tweets. Total: {len(all_tweets)}")
                else:
                    if self.blipbird and data.get("has_next_page"):
                        raise RuntimeError("Empty page before end of list")
                    print("No tweets found in response")
                    break
                if self.blipbird and data.get("has_next_page"):
                    cursor = data.get("next_cursor")
                    if not cursor or cursor in seen_cursors:
                        raise RuntimeError("List pagination did not advance")
                    seen_cursors.add(cursor)
                if data.get("has_next_page") and data.get("next_cursor"):
                    current_cursor = data["next_cursor"]
                    print(f"Getting next page with cursor: {current_cursor}")
                else:
                    print("No more pages")
                    break
            except requests.exceptions.Timeout:
                if self.blipbird:
                    raise
                print(f"Request timed out. Retrying page {page_count}...")
                current_cursor = current_page_cursor
                continue
            except requests.exceptions.ConnectionError as e:
                if self.blipbird:
                    raise
                print(f"Connection error: {str(e)}. Retrying in 5 seconds...")
                current_cursor = current_page_cursor
                time.sleep(5)
                continue
            except Exception as e:
                if self.blipbird:
                    raise
                print(f"Exception in API request: {str(e)}")
                break
        print(f"Completed fetching tweets for list {list_id}. Retrieved {len(all_tweets)} tweets.")
        return all_tweets

    def __del__(self):
        if hasattr(self, 'session'):
            try:
                self.session.close()
            except:
                pass 