import os
import sys

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from news_service import NewsService

def test_news_collection():
    print("Testing NewsService with Selenium integration...")
    
    service = NewsService()
    
    # Test collection
    print("\nCollecting news for 'Elon Musk' via Selenium...")
    try:
        # Note: This requires the scraper service to be running or importable
        articles = service.collect_news("Elon Musk", max_results=2)
        print(f"\nFound {len(articles)} articles.")
        
        for i, article in enumerate(articles, 1):
            print(f"\n[{i}] {article['title']}")
            print(f"    Source: {article.get('source_url')}")
            print(f"    Via: {article['metadata'].get('collected_via')}")
            
    except Exception as e:
        print(f"Error collecting news: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    from dotenv import load_dotenv
    # Load .env from project root
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env')
    load_dotenv(env_path)
    
    test_news_collection()
