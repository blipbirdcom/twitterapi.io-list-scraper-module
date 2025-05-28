"""
File Handler module for managing data input and output
"""
import os
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

class FileHandler:
    """Handles reading and writing files for the scraper"""
    def __init__(self, output_dir=None):
        self.output_dir = output_dir or os.environ.get("TWITTER_SCRAPER_OUTPUT_DIR", "output")
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)
            print(f"Created output directory: {self.output_dir}")
        self.start_time = time.time()
        self._config_cache = {}

    def save_category_tweets(self, category: str, tweets: List[Dict[str, Any]]) -> str:
        if not tweets:
            print(f"No tweets to save for category: {category}")
            return ""
        target_date = os.environ.get('TARGET_DATE')
        if target_date:
            date_folder = target_date
            try:
                date_obj = datetime.strptime(target_date, "%Y%m%d")
                date_string = date_obj.strftime("%Y-%m-%d")
            except ValueError:
                print(f"Warning: Invalid TARGET_DATE format: {target_date}. Using yesterday's date instead.")
                yesterday = datetime.now() - timedelta(days=1)
                date_folder = yesterday.strftime("%Y%m%d")
                date_string = yesterday.strftime("%Y-%m-%d")
        else:
            yesterday = datetime.now() - timedelta(days=1)
            date_folder = yesterday.strftime("%Y%m%d")
            date_string = yesterday.strftime("%Y-%m-%d")
        date_dir = os.path.join(self.output_dir, date_folder)
        if not os.path.exists(date_dir):
            os.makedirs(date_dir, exist_ok=True)
            print(f"Created date directory: {date_dir}")
        filename = os.path.join(date_dir, f"{category}_Tweets.json")
        start_save_time = time.time()
        metadata = {
            "category": category,
            "tweet_count": len(tweets),
            "date": date_string,
            "timestamp": datetime.now().isoformat(),
            "processing_time_seconds": time.time() - self.start_time
        }
        output_file = filename
        print(f"Saving {len(tweets)} tweets for category {category}")
        print(f"Saving to path: {date_dir}")
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('{' + '\n')
                f.write(f'  "metadata": {json.dumps(metadata, ensure_ascii=False)},\n')
                f.write('  "tweets": [\n')
                for i, tweet in enumerate(tweets):
                    tweet_json = json.dumps(tweet, ensure_ascii=False, indent=2)
                    if i < len(tweets) - 1:
                        f.write('    ' + tweet_json + ',\n')
                    else:
                        f.write('    ' + tweet_json + '\n')
                f.write('  ]\n}')
            save_time = time.time() - start_save_time
            file_size = os.path.getsize(output_file) / 1024
            print(f"Saved {len(tweets)} tweets to {output_file}")
            print(f"File size: {file_size:.1f} KB, Save time: {save_time:.2f} seconds")
            return output_file
        except Exception as e:
            print(f"Error saving tweets: {str(e)}")
            return ""

    def _estimate_size(self, tweets: List[Dict[str, Any]]) -> int:
        sample_size = min(10, len(tweets))
        if sample_size == 0:
            return 0
        total_size = 0
        for i in range(sample_size):
            tweet_json = json.dumps(tweets[i], ensure_ascii=False)
            total_size += len(tweet_json.encode('utf-8'))
        avg_size = total_size / sample_size
        return int(avg_size * len(tweets))

    def load_category_configuration(self, config_file: str = None) -> Dict[str, List[str]]:
        cache_key = config_file or "client_config"
        if cache_key in self._config_cache:
            print(f"Using cached configuration for {cache_key}")
            return self._config_cache[cache_key]
        if not config_file:
            print("No config file provided. Returning empty config.")
            return {}
        if not os.path.exists(config_file):
            print(f"Configuration file not found: {config_file}")
            return {}
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            self._config_cache[config_file] = config
            valid = self._validate_config(config)
            if not valid:
                print("WARNING: Configuration format may be invalid")
            return config
        except json.JSONDecodeError:
            print(f"Error decoding JSON from {config_file}")
            return {}
        except Exception as e:
            print(f"Error loading configuration: {str(e)}")
            return {}

    def _validate_config(self, config: Dict[str, Any]) -> bool:
        if not isinstance(config, dict):
            return False
        for category, lists in config.items():
            if not isinstance(lists, list):
                print(f"WARNING: Category {category} should have a list of list IDs")
                return False
            for list_id in lists:
                if not isinstance(list_id, str):
                    print(f"WARNING: List ID {list_id} in category {category} should be a string")
                    return False
        return True 