"""
List Scraper module for fetching tweets from Twitter lists
"""
from typing import Dict, List, Any
import concurrent.futures
import os

from .api_client import TwitterAPIClient

class ListScraper:
    """Handles scraping tweets from Twitter lists"""
    
    def __init__(self, api_client=None, max_workers=4):
        self.api_client = api_client or TwitterAPIClient()
        self.max_workers = max_workers
    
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
    
    def scrape_list(self, list_id: str) -> List[Dict[str, Any]]:
        print(f"Directly scraping tweets from list ID: {list_id}")
        list_id = self._extract_list_id(list_id)
        tweets = self.api_client.get_list_tweets(list_id)
        processed_tweets = []
        filtered_count = 0
        for tweet in tweets:
            is_reply = bool(tweet.get("in_reply_to_status_id")) or bool(tweet.get("in_reply_to_user_id"))
            tweet_text = tweet.get("text", "").strip()
            if not is_reply and tweet_text and tweet_text.startswith("@"):
                is_reply = True
            if is_reply:
                filtered_count += 1
                continue
            processed_tweet = {
                "id": tweet.get("id", ""),
                "text": tweet_text,
                "author_handle": tweet.get("author", {}).get("userName", ""),
                "url": tweet.get("url", ""),
                "is_repost": bool(tweet.get("retweeted_tweet")),
                "is_quote_tweet": bool(tweet.get("quoted_tweet"))
            }
            media_url = ""
            media_list = tweet.get("extendedEntities", {}).get("media", [])
            if media_list:
                media_url = media_list[0].get("media_url_https")
            if media_url:
                processed_tweet["media_url_https"] = media_url
            if processed_tweet["is_repost"] and tweet.get("retweeted_tweet"):
                retweet = tweet["retweeted_tweet"]
                processed_tweet["reposted_content"] = {
                    "id": retweet.get("id", ""),
                    "text": retweet.get("text", ""),
                    "author_handle": retweet.get("author", {}).get("userName", ""),
                    "url": retweet.get("url", "")
                }
            if processed_tweet["is_quote_tweet"] and tweet.get("quoted_tweet"):
                quote = tweet["quoted_tweet"]
                processed_tweet["quoted_content"] = {
                    "id": quote.get("id", ""),
                    "text": quote.get("text", ""),
                    "author_handle": quote.get("author", {}).get("userName", ""),
                    "url": quote.get("url", "")
                }
            processed_tweets.append(processed_tweet)
        print(f"Retrieved {len(tweets)} tweets from list ID: {list_id}")
        print(f"Filtered out {filtered_count} replies")
        print(f"Processed {len(processed_tweets)} non-reply tweets")
        return processed_tweets
    
    def _extract_list_id(self, list_id_or_url: str) -> str:
        if list_id_or_url.strip().isdigit():
            return list_id_or_url.strip()
        if "twitter.com/i/lists/" in list_id_or_url:
            return list_id_or_url.split("/")[-1].split("?")[0].strip()
        return list_id_or_url.strip()
    
    def _scrape_list_worker(self, list_id: str) -> Dict[str, Any]:
        try:
            client = TwitterAPIClient()
            temp_scraper = ListScraper(api_client=client, max_workers=self.max_workers)
            result = temp_scraper.scrape_list(list_id)
            return {
                "list_id": list_id,
                "tweets": result,
                "success": True
            }
        except Exception as e:
            print(f"Error scraping list {list_id}: {str(e)}")
            return {
                "list_id": list_id,
                "tweets": [],
                "success": False,
                "error": str(e)
            }
    
    def scrape_category_lists(self, category: str, list_urls: List[str]) -> List[Dict[str, Any]]:
        all_category_tweets = []
        print(f"Starting parallel scraping for category: {category}")
        print(f"Lists to scrape: {len(list_urls)}")
        print(f"Using {self.max_workers} workers for parallel processing")
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_list = {executor.submit(self._scrape_list_worker, list_id): list_id for list_id in list_urls}
            for future in concurrent.futures.as_completed(future_to_list):
                list_id = future_to_list[future]
                try:
                    result = future.result()
                    if result["success"]:
                        all_category_tweets.extend(result["tweets"])
                        print(f"Successfully processed list {list_id}. Got {len(result['tweets'])} tweets.")
                    else:
                        print(f"Failed to process list {list_id}: {result.get('error', 'Unknown error')}")
                except Exception as e:
                    print(f"Exception processing result for list {list_id}: {str(e)}")
        print(f"Completed scraping for category: {category}")
        print(f"Total tweets collected: {len(all_category_tweets)}")
        return all_category_tweets 