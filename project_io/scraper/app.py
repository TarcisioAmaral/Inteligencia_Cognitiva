"""
Flask API for Selenium Scraper Service
Provides endpoints for web scraping and content collection
Includes YouTube transcript extraction
"""

import os
import json
import subprocess
import sys
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from dataclasses import asdict

# Add scraper to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper_service import SeleniumScraper, search_person_content
from twitter_service import get_twitter_service
from twitter_scraper_service import get_twitter_scraper_service
from identity_resolver import IdentityResolver
from book_detector_service import BookDetectorService
from podcast_service import PodcastService
from news_service import NewsService
from linkedin_service import LinkedInService
from medium_service import MediumService
from instagram_service import InstagramService
from site_scraper_service import SiteScraperService

# CrewAI YouTube Agent (import lazily to avoid heavy startup)
_crewai_youtube_available = True

# Load environment variables from parent directory
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env')
load_dotenv(env_path)

# Also try local .env as fallback
load_dotenv()

app = Flask(__name__)
CORS(app, origins=['http://localhost:3210', 'http://localhost:3000'])

# Initialize YouTube service lazily
_youtube_service = None

# Initialize new ETL services
identity_resolver = IdentityResolver()
book_svc = BookDetectorService()
podcast_svc = PodcastService()
news_svc = NewsService()
linkedin_svc = LinkedInService()
medium_svc = MediumService()
instagram_svc = InstagramService()
site_scraper_svc = SiteScraperService()

def get_youtube_service():
    """Get or create YouTube transcript service"""
    global _youtube_service
    if _youtube_service is None:
        try:
            from youtube_transcript_service import YouTubeTranscriptService
            # Debug: Check if API key is loaded
            api_key = os.getenv('YOUTUBE_API_KEY')
            print(f"DEBUG: YOUTUBE_API_KEY loaded: {'Yes' if api_key else 'No'}")
            if api_key:
                print(f"DEBUG: API Key prefix: {api_key[:10]}...")
            _youtube_service = YouTubeTranscriptService()
        except Exception as e:
            print(f"Warning: YouTube service not available: {e}")
            import traceback
            traceback.print_exc()
            return None
    return _youtube_service

# Configuration
SCRAPER_PORT = int(os.getenv('SCRAPER_PORT', 5000))
SCRAPER_HEADLESS = os.getenv('SCRAPER_HEADLESS', 'true').lower() == 'true'


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'service': 'selenium-scraper',
        'headless': SCRAPER_HEADLESS
    })


@app.route('/diagnostics', methods=['GET'])
def diagnostics():
    """
    Diagnostics endpoint — checks status of all external services.
    Returns detailed health info for: YouTube API, transcript API, Selenium, BraveSearch.
    """
    diag = {
        'youtube_api': {'status': 'not_checked'},
        'transcript_api': {'status': 'not_checked'},
        'selenium': {'status': 'not_checked'},
        'brave_search': {'status': 'not_checked'}
    }
    
    # 1. YouTube API key check
    yt_service = get_youtube_service()
    if yt_service:
        try:
            diag['youtube_api'] = yt_service.check_api_key()
        except Exception as e:
            diag['youtube_api'] = {'status': 'error', 'error': str(e)}
    else:
        diag['youtube_api'] = {'status': 'error', 'error': 'YouTube service could not be initialized'}
    
    # 2. youtube-transcript-api library check
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        diag['transcript_api'] = {'status': 'ok', 'version': 'installed'}
    except ImportError:
        diag['transcript_api'] = {'status': 'error', 'error': 'youtube-transcript-api not installed'}
    
    # 3. Selenium/Chrome driver check
    try:
        scraper = SeleniumScraper(headless=True)
        scraper.close()
        diag['selenium'] = {'status': 'ok'}
    except Exception as e:
        diag['selenium'] = {'status': 'error', 'error': str(e)}
    
    # 4. BraveSearch API key check
    brave_key = os.getenv('BRAVE_SEARCH_API_KEY', '')
    if brave_key:
        diag['brave_search'] = {
            'status': 'configured',
            'api_key_prefix': brave_key[:8] + '...'
        }
    else:
        diag['brave_search'] = {
            'status': 'not_configured',
            'note': 'Set BRAVE_SEARCH_API_KEY in .env for fallback web search'
        }
    
    # Overall status
    all_ok = all(d.get('status') in ('ok', 'configured', 'not_configured') for d in diag.values())
    
    return jsonify({
        'overall': 'ok' if all_ok else 'degraded',
        'services': diag
    })


@app.route('/search', methods=['POST'])
def search_person():
    """
    Search for content about a person.
    
    Request body:
    {
        "personName": "Elon Musk",
        "maxResults": 10,
        "saveToDb": false,
        "mindId": "optional-mind-id"
    }
    """
    try:
        data = request.get_json()
        person_name = data.get('personName')
        max_results = data.get('maxResults', 10)
        save_to_db = data.get('saveToDb', False)
        mind_id = data.get('mindId')

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        print(f"Searching for: {person_name} (max: {max_results})")

        # Perform search
        results = search_person_content(
            person_name=person_name,
            max_results=max_results,
            headless=SCRAPER_HEADLESS
        )

        response = {
            'personName': person_name,
            'totalResults': len(results),
            'results': results
        }

        # Optionally save to database via Node.js API
        if save_to_db and mind_id:
            saved_count = save_results_to_db(results, mind_id)
            response['savedToDb'] = saved_count

        return jsonify(response), 200

    except Exception as e:
        print(f"Error in search_person: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/search/quick', methods=['GET'])
def quick_search():
    """
    Quick search endpoint (GET).
    Query params: name, maxResults
    """
    try:
        person_name = request.args.get('name')
        max_results = int(request.args.get('maxResults', 5))

        if not person_name:
            return jsonify({'error': 'name parameter is required'}), 400

        results = search_person_content(
            person_name=person_name,
            max_results=max_results,
            headless=SCRAPER_HEADLESS
        )

        return jsonify({
            'personName': person_name,
            'totalResults': len(results),
            'results': results
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/scrape-url', methods=['POST'])
def scrape_url():
    """
    Scrape content from a specific URL.
    
    Request body:
    {
        "url": "https://example.com/article"
    }
    """
    try:
        data = request.get_json()
        url = data.get('url')

        if not url:
            return jsonify({'error': 'url is required'}), 400

        with SeleniumScraper(headless=SCRAPER_HEADLESS) as scraper:
            content = scraper._scrape_page_content(url)
            
            return jsonify({
                'url': url,
                'content': content,
                'contentLength': len(content)
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/youtube', methods=['POST'])
def search_youtube():
    """
    Search YouTube for videos about a person.
    
    Request body:
    {
        "personName": "Elon Musk",
        "maxResults": 10
    }
    """
    try:
        data = request.get_json()
        person_name = data.get('personName')
        max_results = data.get('maxResults', 10)

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        with SeleniumScraper(headless=SCRAPER_HEADLESS) as scraper:
            results = scraper._search_youtube(person_name, max_results)
            
            return jsonify({
                'personName': person_name,
                'totalResults': len(results),
                'results': [r.__dict__ for r in results]
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/youtube/transcripts', methods=['POST'])
def get_youtube_transcripts():
    """
    Search YouTube and extract transcripts for videos about a person.
    
    Request body:
    {
        "personName": "Elon Musk",
        "maxVideos": 10,
        "minTranscriptLength": 500,
        "saveToDb": false,
        "mindId": "optional-mind-id"
    }
    """
    try:
        data = request.get_json()
        person_name = data.get('personName')
        max_videos = data.get('maxVideos', 10)
        min_transcript_length = data.get('minTranscriptLength', 500)
        save_to_db = data.get('saveToDb', False)
        mind_id = data.get('mindId')

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        youtube_service = get_youtube_service()
        if not youtube_service:
            return jsonify({
                'error': 'YouTube transcript service not available',
                'hint': 'Install youtube-transcript-api: pip install youtube-transcript-api'
            }), 503

        # Collect videos with transcripts
        result = youtube_service.collect_person_videos(
            person_name=person_name,
            max_videos=max_videos,
            include_transcripts=True,
            min_transcript_length=min_transcript_length
        )

        response = {
            'personName': result.person_name,
            'totalVideos': result.total_videos,
            'totalTranscripts': result.total_transcripts,
            'searchQueries': result.search_queries,
            'videos': [asdict(v) for v in result.videos]
        }

        # Optionally save to database
        if save_to_db and mind_id:
            etl_data = youtube_service.format_for_etl(result)
            saved_count = save_youtube_to_db(etl_data, mind_id)
            response['savedToDb'] = saved_count

        return jsonify(response), 200

    except Exception as e:
        print(f"Error in get_youtube_transcripts: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/youtube/transcript/<video_id>', methods=['GET'])
def get_single_transcript(video_id):
    """
    Get transcript for a single YouTube video.
    
    Query params:
        languages: comma-separated language codes (default: en,pt,es)
    """
    try:
        languages = request.args.get('languages', 'en,pt,es').split(',')

        youtube_service = get_youtube_service()
        if not youtube_service:
            return jsonify({
                'error': 'YouTube transcript service not available'
            }), 503

        result = youtube_service.get_transcript(video_id, languages)

        return jsonify({
            'videoId': video_id,
            'transcript': result.get('transcript', ''),
            'language': result.get('language'),
            'isAutoGenerated': result.get('is_auto_generated', False),
            'segmentsCount': result.get('segments_count', 0),
            'error': result.get('error')
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/youtube/search', methods=['GET'])
def search_youtube_videos():
    """
    Search YouTube videos without transcripts (faster).
    
    Query params:
        q: search query
        maxResults: maximum results (default: 10)
    """
    try:
        query = request.args.get('q')
        max_results = int(request.args.get('maxResults', 10))

        if not query:
            return jsonify({'error': 'q parameter is required'}), 400

        youtube_service = get_youtube_service()
        if not youtube_service:
            return jsonify({
                'error': 'YouTube service not available'
            }), 503

        videos, queries, _errors = youtube_service.search_videos_by_person(
            person_name=query,
            max_results=max_results
        )

        return jsonify({
            'query': query,
            'totalResults': len(videos),
            'videos': videos
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ─── CrewAI YouTube Agent endpoint ────────────────────────
@app.route('/youtube/crew-collect', methods=['POST'])
def youtube_crew_collect():
    """
    Collect YouTube videos + transcripts using CrewAI agent.
    
    Request body:
    {
        "personName": "Steve Jobs",
        "maxVideos": 10,
        "minTranscriptLength": 200
    }
    """
    try:
        from youtube_crew_agent import collect_youtube_transcripts, format_for_etl

        data = request.get_json()
        person_name = data.get('personName')
        max_videos = data.get('maxVideos', 10)
        min_length = data.get('minTranscriptLength', 200)

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        result = collect_youtube_transcripts(
            person_name=person_name,
            max_videos=max_videos,
            min_transcript_length=min_length,
        )

        etl_content = format_for_etl(result)

        return jsonify({
            'personName': result['person_name'],
            'totalVideos': result['total_videos'],
            'totalTranscripts': result['total_transcripts'],
            'errors': result['errors'],
            'results': etl_content,
        }), 200

    except ImportError as e:
        return jsonify({'error': f'CrewAI not available: {e}'}), 503
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/collect/full', methods=['POST'])
def collect_full():
    """
    Complete collection: Web scraping + YouTube transcripts + ETL services.
    
    Request body:
    {
        "personName": "Elon Musk",
        "maxResults": 10,
        "includeYouTube": true,
        "saveToDb": true,
        "mindId": "required-if-saveToDb"
    }
    """
    try:
        data = request.get_json()
        person_name = data.get('personName')
        max_results = data.get('maxResults', 10)
        include_youtube = data.get('includeYouTube', True)
        save_to_db = data.get('saveToDb', False)
        mind_id = data.get('mindId')

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        if save_to_db and not mind_id:
            return jsonify({'error': 'mindId is required when saveToDb is true'}), 400

        all_content = []
        stats = {
            'youtubeVideos': 0,
            'youtubeTranscripts': 0,
            'webArticles': 0,
            'seleniumYouTubeResults': 0,
            'books': 0,
            'podcastAppearances': 0,
            'newsArticles': 0,
            'savedToDb': 0,
            'errors': []
        }

        youtube_api_succeeded = False

        # 1. YouTube collection with transcripts (PRIMARY: CrewAI Agent)
        if include_youtube:
            print(f"[COLLECT] Starting YouTube collection for: {person_name}")

            # Try CrewAI agent first (no API quota issues, no IP blocking)
            crewai_tried = False
            if _crewai_youtube_available:
                try:
                    from youtube_crew_agent import collect_youtube_transcripts as crew_collect, format_for_etl as crew_format
                    print(f"[COLLECT] Using CrewAI YouTube Agent (primary)")
                    crewai_tried = True

                    crew_result = crew_collect(
                        person_name=person_name,
                        max_videos=max_results,
                        min_transcript_length=200,
                    )

                    stats['youtubeVideos'] = crew_result['total_videos']
                    stats['youtubeTranscripts'] = crew_result['total_transcripts']

                    if crew_result.get('errors'):
                        for err in crew_result['errors']:
                            stats['errors'].append(f"[CrewAI] {err}")

                    if crew_result['total_videos'] > 0:
                        youtube_api_succeeded = True

                    yt_content = crew_format(crew_result)
                    for item in yt_content:
                        all_content.append(item)

                    print(f"[COLLECT] CrewAI YouTube: {crew_result['total_videos']} videos, {crew_result['total_transcripts']} transcripts")

                except ImportError:
                    print(f"[COLLECT] CrewAI not available, falling back to youtube_transcript_service")
                except Exception as e:
                    error_msg = f"CrewAI YouTube error: {e}"
                    print(f"[COLLECT] {error_msg}")
                    stats['errors'].append(error_msg)
                    import traceback
                    traceback.print_exc()

            # Fallback to old YouTube service if CrewAI didn't succeed
            if not youtube_api_succeeded and not crewai_tried:
                print(f"[COLLECT] Using youtube_transcript_service (fallback)")
                youtube_service = get_youtube_service()
                if youtube_service:
                    try:
                        yt_result = youtube_service.collect_person_videos(
                            person_name=person_name,
                            max_videos=max_results,
                            include_transcripts=True,
                            min_transcript_length=500
                        )
                        stats['youtubeVideos'] = yt_result.total_videos
                        stats['youtubeTranscripts'] = yt_result.total_transcripts

                        if yt_result.search_errors:
                            for err in yt_result.search_errors:
                                stats['errors'].append(err)

                        if yt_result.total_videos > 0:
                            youtube_api_succeeded = True

                        yt_content = youtube_service.format_for_etl(yt_result)
                        for item in yt_content:
                            all_content.append({
                                'title': item['title'],
                                'url': item['source_url'],
                                'content': item['raw_text'],
                                'source': 'youtube.com',
                                'content_type': 'video',
                                'metadata': item['metadata']
                            })
                        print(f"[COLLECT] YouTube API: {yt_result.total_videos} videos, {yt_result.total_transcripts} transcripts")
                    except Exception as e:
                        error_msg = f"YouTube API error: {e}"
                        print(f"[COLLECT] {error_msg}")
                        stats['errors'].append(error_msg)
                        import traceback
                        traceback.print_exc()
                else:
                    stats['errors'].append("YouTube service not available")
                    print("[COLLECT] YouTube service not available")

        # 2. Web scraping for articles (SECONDARY SOURCE)
        #    Only skip YouTube URLs if YouTube API successfully collected videos
        print(f"[COLLECT] Starting web scraping for: {person_name}")
        try:
            web_results = search_person_content(
                person_name=person_name,
                max_results=max_results,
                headless=SCRAPER_HEADLESS,
                include_youtube=not youtube_api_succeeded  # Include YouTube links if API failed
            )
            
            youtube_urls_count = 0
            web_articles_added = 0
            
            for r in web_results:
                url = r.get('url', '')
                is_youtube = 'youtube.com' in url or 'youtu.be' in url
                
                if is_youtube:
                    youtube_urls_count += 1
                    # Only skip YouTube URLs if YouTube API already collected them
                    if youtube_api_succeeded:
                        continue
                    else:
                        # YouTube API failed — keep Selenium YouTube links as fallback
                        print(f"[COLLECT] Keeping Selenium YouTube link (API failed): {r.get('title', 'N/A')[:50]}")
                
                # Only add substantial content (> 200 chars)
                if len(r.get('content', '')) > 200:
                    all_content.append(r)
                    web_articles_added += 1
                else:
                    print(f"[COLLECT] Skipped low-quality result: {r.get('title', 'N/A')[:50]} ({len(r.get('content', ''))} chars)")
            
            stats['webArticles'] = web_articles_added
            stats['seleniumYouTubeResults'] = youtube_urls_count
            if youtube_api_succeeded:
                print(f"[COLLECT] Web: {web_articles_added} articles, {youtube_urls_count} YouTube URLs skipped (from {len(web_results)} total)")
            else:
                print(f"[COLLECT] Web: {web_articles_added} articles+videos (YouTube API failed, kept Selenium results)")
        except Exception as e:
            error_msg = f"Web scraping error: {e}"
            print(f"[COLLECT] {error_msg}")
            stats['errors'].append(error_msg)

        # 3. Books detection
        print(f"[COLLECT] Detecting books for: {person_name}")
        try:
            books = book_svc.detect(person_name)
            if books:
                for b in book_svc.to_dict_list(books):
                    all_content.append({
                        'title': f"Book: {b.get('title', 'Unknown')}",
                        'url': '',
                        'content': json.dumps(b, ensure_ascii=False),
                        'source': 'google_books',
                        'content_type': 'book',
                        'metadata': {'person_name': person_name, 'type': 'book'}
                    })
                stats['books'] = len(books)
                print(f"[COLLECT] Books: {len(books)} detected")
        except Exception as e:
            error_msg = f"Book detection error: {e}"
            print(f"[COLLECT] {error_msg}")
            stats['errors'].append(error_msg)

        # 4. Podcast guest appearances
        print(f"[COLLECT] Searching podcast appearances for: {person_name}")
        try:
            podcast_results = podcast_svc.find_guest_appearances(person_name)
            if podcast_results:
                for ep in podcast_results:
                    all_content.append({
                        'title': ep.get('title_original', ep.get('title', 'Podcast Episode')),
                        'url': ep.get('link', ep.get('url', '')),
                        'content': ep.get('description_original', ep.get('description', '')),
                        'source': ep.get('podcast', {}).get('title_original', 'podcast') if isinstance(ep.get('podcast'), dict) else 'podcast',
                        'content_type': 'podcast',
                        'metadata': {'person_name': person_name, 'type': 'podcast_guest'}
                    })
                stats['podcastAppearances'] = len(podcast_results)
                print(f"[COLLECT] Podcasts: {len(podcast_results)} appearances found")
        except Exception as e:
            error_msg = f"Podcast search error: {e}"
            print(f"[COLLECT] {error_msg}")
            stats['errors'].append(error_msg)

        # 5. News articles
        print(f"[COLLECT] Collecting news for: {person_name}")
        try:
            news_results = news_svc.collect_news(person_name)
            if news_results:
                for article in news_results:
                    all_content.append({
                        'title': article.get('title', 'News Article'),
                        'url': article.get('source_url', article.get('url', '')),
                        'content': article.get('raw_text', article.get('content', '')),
                        'source': article.get('metadata', {}).get('source', 'news') if isinstance(article.get('metadata'), dict) else 'news',
                        'content_type': 'news',
                        'metadata': {'person_name': person_name, 'type': 'news'}
                    })
                stats['newsArticles'] = len(news_results)
                print(f"[COLLECT] News: {len(news_results)} articles collected")
        except Exception as e:
            error_msg = f"News collection error: {e}"
            print(f"[COLLECT] {error_msg}")
            stats['errors'].append(error_msg)

        # 6. Save to database
        if save_to_db and mind_id:
            saved = save_results_to_db(all_content, mind_id)
            stats['savedToDb'] = saved

        print(f"[COLLECT] Complete: {len(all_content)} total items")
        return jsonify({
            'personName': person_name,
            'stats': stats,
            'totalContent': len(all_content),
            'results': all_content
        }), 200

    except Exception as e:
        print(f"Error in collect_full: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────────────────────────
# ANALISTA TWITTER — Endpoints
# ─────────────────────────────────────────────────────────────

@app.route('/twitter/search', methods=['GET'])
def twitter_search_user():
    """
    Encontra o perfil X/Twitter de uma pessoa.
    Query params: name, handle (opcional)
    """
    person_name = request.args.get('name')
    handle = request.args.get('handle')

    if not person_name:
        return jsonify({'error': 'name is required'}), 400

    svc = get_twitter_service()
    user = None
    if handle:
        user = svc.get_user_by_name(handle)
    if not user:
        user = svc.search_user_by_name(person_name)

    if not user:
        return jsonify({'error': 'User not found', 'fallback': '/twitter/scrape'}), 404

    return jsonify({'user': user}), 200


@app.route('/twitter/profile', methods=['POST'])
def twitter_collect_profile():
    """
    Coleta posts, comentários e republicações de um perfil.

    Request body:
    {
        "personName": "Elon Musk",
        "twitterHandle": "@elonmusk",      ← opcional
        "maxPosts": 100,
        "includeReplies": true,
        "includeRetweets": true,
        "saveToDb": false,
        "mindId": "uuid"
    }

    Retorna RATE_LIMIT_EXCEEDED caso caia no limite → usar Opção B
    """
    data = request.get_json()
    person_name = data.get('personName')
    handle = data.get('twitterHandle')
    max_posts = data.get('maxPosts', 100)
    include_replies = data.get('includeReplies', True)
    include_retweets = data.get('includeRetweets', True)
    save_to_db = data.get('saveToDb', False)
    mind_id = data.get('mindId')

    if not person_name:
        return jsonify({'error': 'personName is required'}), 400

    svc = get_twitter_service()
    result = svc.collect_person_twitter(
        person_name=person_name,
        twitter_handle=handle,
        max_posts=max_posts,
        include_replies=include_replies,
        include_retweets=include_retweets
    )

    # Detectar rate limit → sinalizar para usar Opção B
    if result["stats"].get("error") == "RATE_LIMIT_EXCEEDED":
        return jsonify({
            **result,
            "fallback_recommended": True,
            "fallback_endpoint": "/twitter/scrape",
            "hint": "Twitter API rate limit atingido. Use o scraper de perfil como fallback."
        }), 429

    # Salvar no banco se solicitado
    if save_to_db and mind_id and result.get("contents"):
        saved = save_twitter_to_db(result["contents"], mind_id)
        result["stats"]["savedToDb"] = saved

    return jsonify(result), 200


@app.route('/twitter/collect', methods=['POST'])
def twitter_collect_full():
    """
    Endpoint unificado: tenta API (Opção A), cai no Scraper (Opção B) se rate limit.
    
    Request body igual ao /twitter/profile.
    """
    data = request.get_json()
    person_name = data.get('personName')
    
    # --- Tenta Opção A (API Oficial) ---
    svc = get_twitter_service()
    result = svc.collect_person_twitter(
        person_name=person_name,
        twitter_handle=data.get('twitterHandle'),
        max_posts=data.get('maxPosts', 100),
        include_replies=data.get('includeReplies', True),
        include_retweets=data.get('includeRetweets', True)
    )

    method_used = "api"

    # --- Fallback Opção B (Scraper) ---
    if result["stats"].get("error") == "RATE_LIMIT_EXCEEDED" or result["stats"].get("error") == "Usuário não encontrado no Twitter":
        print(f"⚠️  Rate limit Twitter API ou usuario nao encontrado. Ativando scraper fallback para: {person_name}")
        scraper_svc = get_twitter_scraper_service()
        result = scraper_svc.scrape_profile(
            person_name=person_name,
            twitter_handle=data.get('twitterHandle'),
            max_posts=data.get('maxPosts', 100)
        )
        method_used = "scraper_fallback"

    # Salvar no banco
    mind_id = data.get('mindId')
    if data.get('saveToDb') and mind_id and result.get("contents"):
        saved = save_twitter_to_db(result["contents"], mind_id)
        result["stats"]["savedToDb"] = saved

    return jsonify({**result, "method_used": method_used}), 200


# ─────────────────────────────────────────────────────────────
# ETL PHASE 1 — Novos Endpoints de Coleta
# ─────────────────────────────────────────────────────────────

@app.route('/collect/person', methods=['POST'])
def collect_person():
    """
    Ponto de entrada principal: recebe um nome e dispara TODOS os agentes.
    Resolve identidade e inicia coleta de todas as fontes.
    
    Request body:
    {
        "name": "Naval Ravikant",
        "person_id": "uuid-or-string"
    }
    """
    try:
        data = request.get_json()
        name = data.get('name')
        person_id = data.get('person_id')

        if not name:
            return jsonify({'error': 'name is required'}), 400

        # Resolve identidade primeiro
        identity = identity_resolver.resolve(name)

        return jsonify({
            'status': 'collecting',
            'identity_resolved': {
                'youtube': identity.youtube_channel_id,
                'twitter': identity.twitter_handle,
                'linkedin': identity.linkedin_url,
                'instagram': identity.instagram_handle,
                'medium': identity.medium_username,
                'personal_site': identity.personal_site,
                'podcast_rss_urls': identity.podcast_rss_urls
            },
            'message': f'Identidade resolvida para {name}. Use os endpoints individuais para coletar cada fonte.'
        }), 200

    except Exception as e:
        print(f"Error in collect_person: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/collect/books/detect', methods=['POST'])
def detect_books_endpoint():
    """
    Detecta livros publicados por uma pessoa.
    
    Request body:
    {
        "name": "Naval Ravikant"
    }
    """
    try:
        data = request.get_json()
        name = data.get('name')

        if not name:
            return jsonify({'error': 'name is required'}), 400

        books = book_svc.detect(name)

        return jsonify({
            'books': book_svc.to_dict_list(books),
            'count': len(books)
        }), 200

    except Exception as e:
        print(f"Error in detect_books: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/collect/books/ingest', methods=['POST'])
def ingest_book_endpoint():
    """
    Ingere o PDF de um livro após revisão manual.
    
    Request body:
    {
        "person_id": "uuid",
        "pdf_path": "/path/to/book.pdf",
        "book": { "title": "...", "author": "...", ... }
    }
    """
    try:
        data = request.get_json()
        person_id = data.get('person_id')
        pdf_path = data.get('pdf_path')
        book_data = data.get('book', {})

        if not pdf_path or not person_id:
            return jsonify({'error': 'person_id and pdf_path are required'}), 400

        from book_detector_service import BookDetected
        book = BookDetected(
            title=book_data.get('title', ''),
            author=book_data.get('author', ''),
            year=book_data.get('year'),
            publisher=book_data.get('publisher'),
            isbn=book_data.get('isbn'),
            source=book_data.get('source', 'manual')
        )

        result = book_svc.ingest_book_pdf(pdf_path, book, person_id)
        return jsonify(result), 200

    except Exception as e:
        print(f"Error in ingest_book: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/collect/podcast/rss', methods=['POST'])
def collect_podcast_rss():
    """
    Coleta episódios de podcast via RSS.
    
    Request body:
    {
        "rss_url": "https://feeds.example.com/podcast",
        "person_id": "uuid"
    }
    """
    try:
        data = request.get_json()
        rss_url = data.get('rss_url')
        person_id = data.get('person_id', '')

        if not rss_url:
            return jsonify({'error': 'rss_url is required'}), 400

        episodes = podcast_svc.collect_own_podcast(rss_url, person_id)

        return jsonify({
            'episodes': len(episodes),
            'data': episodes
        }), 200

    except Exception as e:
        print(f"Error in collect_podcast_rss: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/collect/podcast/guest', methods=['POST'])
def find_podcast_guest():
    """
    Busca aparições como guest em podcasts de terceiros.
    
    Request body:
    {
        "personName": "Naval Ravikant"
    }
    """
    try:
        data = request.get_json()
        person_name = data.get('personName')

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        results = podcast_svc.find_guest_appearances(person_name)

        return jsonify({
            'appearances': results,
            'count': len(results)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/collect/news', methods=['POST'])
def collect_news_endpoint():
    """
    Coleta artigos de notícia sobre uma pessoa.
    
    Request body:
    {
        "personName": "Naval Ravikant",
        "personId": "uuid",
        "maxResults": 10
    }
    """
    try:
        data = request.get_json()
        person_name = data.get('personName')
        person_id = data.get('personId')
        max_results = data.get('maxResults', 10)

        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        articles = news_svc.collect_news(person_name, person_id, max_results)

        return jsonify({
            'articles': articles,
            'count': len(articles)
        }), 200

    except Exception as e:
        print(f"Error in collect_news: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/collect/linkedin', methods=['POST'])
def collect_linkedin_endpoint():
    """
    Coleta perfil LinkedIn (About + Posts).
    
    Request body:
    {
        "linkedinUrl": "https://www.linkedin.com/in/username",
        "personId": "uuid"
    }
    """
    try:
        data = request.get_json()
        linkedin_url = data.get('linkedinUrl')
        person_id = data.get('personId', '')

        if not linkedin_url:
            return jsonify({'error': 'linkedinUrl is required'}), 400

        result = linkedin_svc.collect_profile(linkedin_url, person_id)

        if result.get('error'):
            return jsonify(result), 503

        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/collect/medium', methods=['POST'])
def collect_medium_endpoint():
    """
    Coleta artigos de Medium/Substack via RSS.
    
    Request body:
    {
        "username": "naval",
        "platform": "medium",
        "personId": "uuid"
    }
    """
    try:
        data = request.get_json()
        username = data.get('username')
        platform = data.get('platform', 'medium')
        person_id = data.get('personId', '')

        if not username:
            return jsonify({'error': 'username is required'}), 400

        articles = medium_svc.collect_articles(username, person_id, platform)

        return jsonify({
            'articles': articles,
            'count': len(articles)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/collect/instagram', methods=['POST'])
def collect_instagram_endpoint():
    """
    Coleta perfil Instagram (bio + captions).
    
    Request body:
    {
        "handle": "navalravikant",
        "personId": "uuid",
        "maxPosts": 20
    }
    """
    try:
        data = request.get_json()
        handle = data.get('handle')
        person_id = data.get('personId', '')
        max_posts = data.get('maxPosts', 20)

        if not handle:
            return jsonify({'error': 'handle is required'}), 400

        result = instagram_svc.collect_profile(handle, person_id, max_posts)

        if result.get('error'):
            return jsonify(result), 503

        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/collect/site', methods=['POST'])
def collect_site_endpoint():
    """
    Scrape um site pessoal / blog.
    
    Request body:
    {
        "url": "https://nav.al",
        "personId": "uuid",
        "maxPages": 10
    }
    """
    try:
        data = request.get_json()
        url = data.get('url')
        person_id = data.get('personId', '')
        max_pages = data.get('maxPages', 10)

        if not url:
            return jsonify({'error': 'url is required'}), 400

        pages = site_scraper_svc.scrape_site(url, person_id, max_pages)

        return jsonify({
            'pages': pages,
            'count': len(pages)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/collect/status/<person_id>', methods=['GET'])
def get_collection_status(person_id):
    """
    Retorna status da coleta para uma pessoa.
    Consulta a tabela contents no Supabase e retorna métricas.
    """
    try:
        api_url = os.getenv('API_URL', 'http://localhost:3210/api')
        import requests as req
        response = req.get(f'{api_url}/v1/collect/status/{person_id}', timeout=10)

        if response.status_code == 200:
            return jsonify(response.json()), 200
        else:
            return jsonify({'error': 'Failed to get status', 'person_id': person_id}), 500

    except Exception as e:
        return jsonify({'error': str(e), 'person_id': person_id}), 500


def save_youtube_to_db(etl_data: list, mind_id: str) -> int:
    """Save YouTube content to database via Node.js API."""
    api_url = os.getenv('API_URL', 'http://localhost:3210/api')
    saved_count = 0

    import requests

    for item in etl_data:
        try:
            response = requests.post(f'{api_url}/v1/contents', json={
                'rawText': item['raw_text'],
                'sourceType': item['source_type'],
                'sourceUrl': item['source_url'],
                'title': item['title'],
                'author': item['author'],
                'metadata': {
                    'mind_id': mind_id,
                    **item['metadata']
                }
            })

            if response.status_code == 201:
                saved_count += 1

        except Exception as e:
            print(f"Error saving YouTube to DB: {e}")
            continue

    return saved_count


def save_twitter_to_db(contents: list, mind_id: str) -> int:
    """Save Twitter content to database via Node.js API."""
    api_url = os.getenv('API_URL', 'http://localhost:3210/api')
    saved_count = 0

    import requests

    for item in contents:
        try:
            response = requests.post(f'{api_url}/v1/contents', json={
                'rawText': item['raw_text'],
                'sourceType': item['source_type'],
                'sourceUrl': item['source_url'],
                'title': item['title'],
                'author': item['author'],
                'metadata': {
                    'mind_id': mind_id,
                    **item['metadata']
                }
            })

            if response.status_code == 201:
                saved_count += 1

        except Exception as e:
            print(f"Error saving Twitter content to DB: {e}")
            continue

    return saved_count


def save_results_to_db(results: list, mind_id: str) -> int:
    """
    Save scraped results to database via Node.js API.
    """
    api_url = os.getenv('API_URL', 'http://localhost:3210/api')
    saved_count = 0

    import requests

    for result in results:
        try:
            response = requests.post(f'{api_url}/v1/contents', json={
                'rawText': result['content'],
                'sourceType': result['content_type'],
                'sourceUrl': result['url'],
                'title': result['title'],
                'author': result.get('metadata', {}).get('person_name', ''),
                'metadata': {
                    'mind_id': mind_id,
                    'source': result['source'],
                    'collected_via': 'selenium_scraper'
                }
            })

            if response.status_code == 201:
                saved_count += 1

        except Exception as e:
            print(f"Error saving to DB: {e}")
            continue

    return saved_count




# ═════════════════════════════════════════════════════════════════════════════
# DEEPSEARCH V2 — Endpoints
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/deepsearch', methods=['POST'])
def deepsearch():
    """
    DeepSearch V2 — Busca universal sobre uma pessoa com cookies opcionais.

    Request body:
    {
        "personName": "Naval Ravikant",
        "maxResults": 50,
        "sources": ["youtube", "web", "reddit", "podcast", "twitter", "instagram", "linkedin"],
        "includeIdentity": true,
        "userCookies": {
            "twitter": "auth_token=XXX; ct0=YYY",
            "instagram": "sessionid=XXX",
            "linkedin": "li_at=XXX"
        }
    }
    """
    try:
        from deepsearch_engine import get_deepsearch_engine

        data = request.get_json()
        if not data:
            return jsonify({'error': 'Request body required'}), 400

        person_name = data.get('personName')
        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        sources     = data.get('sources', None)
        max_results = int(data.get('maxResults', 50))
        user_cookies = data.get('userCookies', {})
        include_identity = data.get('includeIdentity', True)

        engine = get_deepsearch_engine()
        result = engine.run(
            person_name=person_name,
            sources=sources,
            max_results=max_results,
            user_cookies=user_cookies,
            include_identity=include_identity,
        )

        return jsonify(result), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/deepsearch/status/<job_id>', methods=['GET'])
def deepsearch_status(job_id):
    """
    Get status of a DeepSearch job.
    Returns checkpoint data: status, items_found, failed_sources, etc.
    """
    try:
        from checkpoint_store import get_checkpoint_store

        store = get_checkpoint_store()
        job = store.get_job(job_id)

        if not job:
            return jsonify({'error': f'Job {job_id} not found'}), 404

        return jsonify({
            'job_id': job.job_id,
            'person_name': job.person_name,
            'status': job.status,
            'sources': job.sources,
            'items_found': job.items_found,
            'items_processed': job.items_processed,
            'failed_sources': job.failed_sources,
            'created_at': job.created_at,
            'updated_at': job.updated_at,
            'error': job.error,
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/search/universal', methods=['POST'])
def search_universal():
    """
    Alias for /deepsearch with extra options.

    Request body:
    {
        "personName": "Elon Musk",
        "sources": ["youtube", "reddit"],
        "maxResults": 20,
        "saveToDb": false,
        "mindId": "uuid"
    }
    """
    try:
        from deepsearch_engine import get_deepsearch_engine

        data = request.get_json()
        person_name = data.get('personName')
        if not person_name:
            return jsonify({'error': 'personName is required'}), 400

        sources      = data.get('sources', None)
        max_results  = int(data.get('maxResults', 30))
        save_to_db   = data.get('saveToDb', False)
        mind_id      = data.get('mindId')
        user_cookies = data.get('userCookies', {})

        if save_to_db and not mind_id:
            return jsonify({'error': 'mindId required when saveToDb is true'}), 400

        engine = get_deepsearch_engine()
        result = engine.run(
            person_name=person_name,
            sources=sources,
            max_results=max_results,
            user_cookies=user_cookies,
        )

        if save_to_db and mind_id:
            saved = save_results_to_db(result.get('results', []), mind_id)
            result['savedToDb'] = saved

        return jsonify(result), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/deepsearch/circuit-breakers', methods=['GET'])
def circuit_breakers_status():
    """Get status of all circuit breakers."""
    try:
        from infrastructure.circuit_breaker import get_circuit_registry
        registry = get_circuit_registry()
        return jsonify(registry.status_all()), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/deepsearch/circuit-breakers/<platform>/reset', methods=['POST'])
def reset_circuit_breaker(platform: str):
    """Manually reset a circuit breaker for a platform."""
    try:
        from infrastructure.circuit_breaker import get_circuit_breaker
        cb = get_circuit_breaker(platform)
        cb.reset()
        return jsonify({'message': f'Circuit breaker for {platform} reset to CLOSED'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print(f"""
========================================
  Scraper Service — DeepSearch V2
========================================
  Port:     {SCRAPER_PORT}
  Headless: {SCRAPER_HEADLESS}
  API:      http://localhost:{SCRAPER_PORT}

  New endpoints:
    POST /deepsearch
    POST /search/universal
    GET  /deepsearch/status/<job_id>
    GET  /deepsearch/circuit-breakers
    POST /deepsearch/circuit-breakers/<platform>/reset
========================================
    """)

    app.run(
        host='0.0.0.0',
        port=SCRAPER_PORT,
        debug=True
    )
