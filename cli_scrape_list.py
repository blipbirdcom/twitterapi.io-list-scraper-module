import argparse
import os
import json
from twitter_list_scraper.api_client import TwitterAPIClient
from twitter_list_scraper.list_scraper import ListScraper
from twitter_list_scraper.file_handler import FileHandler

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blipbird", action="store_true",
                        help="Read public lists using BLIPBIRD_API_KEY (billed per search result)")
    if parser.parse_args().blipbird:
        client = TwitterAPIClient(blipbird=True)
    else:
        api_key = os.environ.get("TWITTER_API_KEY")
        if not api_key:
            api_key = input("Enter your Twitter API key: ").strip()
        client = TwitterAPIClient(api_key=api_key)
    list_id = input("Enter Twitter list ID or URL: ").strip()
    scraper = ListScraper(api_client=client)
    tweets = scraper.scrape_list(list_id)
    folder = list_id if list_id.isdigit() else list_id.split("/")[-1].split("?")[0]
    if not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)
    out_path = os.path.join(folder, "tweets.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(tweets, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(tweets)} tweets to {out_path}")

if __name__ == "__main__":
    main() 