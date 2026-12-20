# twitter_list_scraper

A modular, pluggable Python package for scraping tweets from Twitter lists via a configurable client. Designed to be easily integrated into any Python project.

## Features
- Fetch tweets from any public Twitter list
- Parallel scraping of multiple lists
- Configurable via arguments or environment variables
- Saves results in structured JSON format

## Installation

Clone this repository and install dependencies:

```bash
pip install -r requirements.txt  # if you have a requirements file
```

Or copy the `twitter_list_scraper/` directory into your project.

## Configuration

You can configure the package via constructor arguments or environment variables:

TwitterAPI.io has shut down. To read public lists, set `BLIPBIRD_API_KEY` and run
`python cli_scrape_list.py --blipbird` or pass `TwitterAPIClient(blipbird=True)` to
`ListScraper(api_client=...)`. The day filter and reply exclusion use search pricing.
All pages are fetched and returned posts are billed before local filtering.
Omit the flag to restore the legacy client.

- `TWITTER_API_KEY` (legacy client only): Key for the configured endpoint
- `TWITTER_API_BASE_URL` (optional): Override the default API base URL
- `TWITTER_SCRAPER_OUTPUT_DIR` (optional): Output directory for saved files
- `DAYS_TO_SCRAPE` (optional): Number of days of tweets to fetch
- `RATE_LIMIT_WAIT` (optional): Seconds to wait on rate limit
- `TARGET_DATE` (optional): Override output date folder (format: YYYYMMDD)

## Usage Example

```python
from twitter_list_scraper import ListScraper, FileHandler

# Initialize the scraper (API key can be set via env or argument)
scraper = ListScraper()

# Scrape a single list (by ID or URL)
tweets = scraper.scrape_list('1234567890')

# Or scrape multiple lists in parallel
category = 'Tech'
list_urls = [
    'https://twitter.com/i/lists/1234567890',
    'https://twitter.com/i/lists/9876543210',
]
all_tweets = scraper.scrape_category_lists(category, list_urls)

# Save results
file_handler = FileHandler()
file_handler.save_category_tweets(category, all_tweets)
```

## Command Line Usage

You can also use the provided CLI script to scrape a Twitter list interactively and save the tweets to a JSON file inside a folder named after the list ID.

```bash
python cli_scrape_list.py
```

- You will be prompted for your Twitter API key (unless set in the `TWITTER_API_KEY` environment variable).
- Enter the Twitter list ID or full list URL when prompted.
- The script will save the tweets as `tweets.json` inside a folder named after the list ID.

## API Reference

- `ListScraper(api_client=None, max_workers=4)`
    - `.scrape_list(list_id)`
    - `.scrape_category_lists(category, list_urls)`
- `FileHandler(output_dir=None)`
    - `.save_category_tweets(category, tweets)`
    - `.load_category_configuration(config_file=None)`

## License
MIT 