import sys
import os
from pprint import pprint
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
load_dotenv(env_path)

# Ensure we can import from current dir
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scraper_service import SeleniumScraper

if __name__ == '__main__':
    person = "Steve Jobs"
    print(f"Testing search_person for {person}...")
    with SeleniumScraper(headless=True) as scraper:
        results = scraper.search_person(person, max_results=4, include_youtube=True)
        print(f"\nFound {len(results)} total results.")
        for i, r in enumerate(results, 1):
            print(f"{i}. [{r.source}] ({r.content_type}) - {r.title}")
