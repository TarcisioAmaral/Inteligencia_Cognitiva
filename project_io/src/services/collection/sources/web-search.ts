/**
 * Web Search Service - Selenium API Integration
 * Uses Python Selenium scraper for web content collection
 */

import { getSupabaseClient, Json } from '../../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

// Selenium scraper API configuration
const SCRAPER_API_URL = process.env.SCRAPER_API_URL || 'http://localhost:5000';

interface SeleniumSearchResult {
  title: string;
  url: string;
  content: string;
  source: string;
  content_type: string;
  metadata: Record<string, any>;
}

interface SeleniumSearchResponse {
  personName: string;
  totalResults: number;
  results: SeleniumSearchResult[];
}

interface YouTubeTranscriptResponse {
  personName: string;
  totalVideos: number;
  totalTranscripts: number;
  videos: Array<{
    video_id: string;
    title: string;
    url: string;
    transcript: string;
    duration: number;
    metadata: Record<string, any>;
  }>;
}

export interface PersonSearchResult {
  contentId: string;
  title: string;
  url: string;
  snippet: string;
  fullContent?: string;
  source: string;
  contentType: string;
}

export interface WebSearchOptions {
  maxResults?: number;
  includeYouTube?: boolean;
  minTranscriptLength?: number;
}

/**
 * Web Search Service using Selenium Scraper API
 */
export class WebSearchService {
  private scraperApiUrl: string;
  private supabase = getSupabaseClient();

  constructor() {
    this.scraperApiUrl = SCRAPER_API_URL;
  }

  /**
   * Check if the scraper service is healthy
   */
  async healthCheck(): Promise<boolean> {
    try {
      const response = await fetch(`${this.scraperApiUrl}/health`);
      return response.ok;
    } catch {
      return false;
    }
  }

  /**
   * Search the web for information about a person using Selenium scraper
   */
  async searchPerson(
    personName: string,
    options: WebSearchOptions = {}
  ): Promise<PersonSearchResult[]> {
    const { maxResults = 10 } = options;

    try {
      const response = await fetch(`${this.scraperApiUrl}/search`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          personName,
          maxResults: maxResults,
        }),
      });

      if (!response.ok) {
        const error = await response.text();
        throw new Error(`Selenium scraper API error: ${error}`);
      }

      const data = await response.json() as SeleniumSearchResponse;

      return data.results.map((result) => ({
        contentId: uuidv4(),
        title: result.title,
        url: result.url,
        snippet: result.content.substring(0, 500),
        fullContent: result.content,
        source: result.source,
        contentType: result.content_type,
      }));
    } catch (error) {
      console.error('Selenium search failed:', error);
      throw error;
    }
  }

  /**
   * Search YouTube and get transcripts using Selenium scraper
   */
  async searchYouTubeTranscripts(
    personName: string,
    options: WebSearchOptions = {}
  ): Promise<PersonSearchResult[]> {
    const { maxResults = 10, minTranscriptLength = 500 } = options;

    try {
      const response = await fetch(`${this.scraperApiUrl}/youtube/transcripts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          personName,
          maxVideos: maxResults,
          minTranscriptLength,
        }),
      });

      if (!response.ok) {
        const error = await response.text();
        throw new Error(`YouTube transcript API error: ${error}`);
      }

      const data = await response.json() as YouTubeTranscriptResponse;

      return data.videos
        .filter((video) => video.transcript && video.transcript.length >= minTranscriptLength)
        .map((video) => ({
          contentId: uuidv4(),
          title: video.title,
          url: video.url,
          snippet: video.transcript.substring(0, 500),
          fullContent: video.transcript,
          source: 'youtube.com',
          contentType: 'video',
        }));
    } catch (error) {
      console.error('YouTube transcript search failed:', error);
      return []; // Return empty array instead of throwing for YouTube failures
    }
  }

  /**
   * Full collection: Web scraping + YouTube transcripts
   */
  async collectFull(
    personName: string,
    options: WebSearchOptions = {}
  ): Promise<PersonSearchResult[]> {
    const { maxResults = 10, includeYouTube = true, minTranscriptLength = 500 } = options;

    try {
      const response = await fetch(`${this.scraperApiUrl}/collect/full`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          personName,
          maxResults,
          includeYouTube,
        }),
      });

      if (!response.ok) {
        const error = await response.text();
        throw new Error(`Full collection API error: ${error}`);
      }

      const data = await response.json() as { results: Array<{
        title: string;
        url: string;
        content: string;
        source: string;
        content_type: string;
      }> };

      return data.results.map((result) => ({
        contentId: uuidv4(),
        title: result.title,
        url: result.url,
        snippet: result.content?.substring(0, 500) || '',
        fullContent: result.content,
        source: result.source,
        contentType: result.content_type,
      }));
    } catch (error) {
      console.error('Full collection failed:', error);
      throw error;
    }
  }

  /**
   * Search and save content to database
   */
  async searchAndSave(
    personName: string,
    mindId: string,
    options: WebSearchOptions = {}
  ): Promise<{ contents: PersonSearchResult[]; totalSaved: number }> {
    // Use full collection for comprehensive results
    const results = await this.collectFull(personName, options);
    const savedContents: PersonSearchResult[] = [];

    for (const result of results) {
      try {
        const rawText = result.fullContent || result.snippet;
        
        if (!rawText || rawText.length < 100) {
          continue; // Skip very short content
        }

        const content = {
          id: result.contentId,
          source_type: result.contentType === 'video' ? 'video' : 'article',
          source_url: result.url,
          title: result.title,
          author: personName,
          raw_text: rawText,
          metadata: {
            mind_id: mindId,
            source: result.source,
            collected_via: 'selenium_scraper',
          } as Json,
          processed: false,
        };

        const { error } = await this.supabase
          .from('contents')
          .insert(content);

        if (!error) {
          savedContents.push(result);
        }
      } catch (error) {
        console.error(`Failed to save content from ${result.url}:`, error);
      }
    }

    return {
      contents: savedContents,
      totalSaved: savedContents.length,
    };
  }

  /**
   * Scrape content from a specific URL
   */
  async scrapeUrl(url: string): Promise<{ content: string; contentLength: number }> {
    try {
      const response = await fetch(`${this.scraperApiUrl}/scrape-url`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ url }),
      });

      if (!response.ok) {
        const error = await response.text();
        throw new Error(`URL scrape error: ${error}`);
      }

      const data = await response.json() as { content: string; contentLength: number };
      return {
        content: data.content,
        contentLength: data.contentLength,
      };
    } catch (error) {
      console.error(`Failed to scrape URL ${url}:`, error);
      throw error;
    }
  }

  /**
   * Get transcript for a specific YouTube video
   */
  async getYouTubeTranscript(
    videoId: string,
    languages: string[] = ['en', 'pt', 'es']
  ): Promise<{ transcript: string; language?: string; error?: string }> {
    try {
      const response = await fetch(
        `${this.scraperApiUrl}/youtube/transcript/${videoId}?languages=${languages.join(',')}`
      );

      if (!response.ok) {
        const error = await response.text();
        throw new Error(`Transcript API error: ${error}`);
      }

      const data = await response.json() as { 
        transcript: string; 
        language?: string; 
        error?: string;
      };
      return {
        transcript: data.transcript,
        language: data.language,
        error: data.error,
      };
    } catch (error) {
      console.error(`Failed to get transcript for ${videoId}:`, error);
      return {
        transcript: '',
        error: error instanceof Error ? error.message : 'Unknown error',
      };
    }
  }

  /**
   * Search YouTube videos (without transcripts - faster)
   */
  async searchYouTubeVideos(
    personName: string,
    maxResults: number = 10
  ): Promise<Array<{ videoId: string; title: string; description: string }>> {
    try {
      const response = await fetch(
        `${this.scraperApiUrl}/youtube/search?q=${encodeURIComponent(personName + ' interview podcast')}&maxResults=${maxResults}`
      );

      if (!response.ok) {
        throw new Error(`YouTube search error: ${response.statusText}`);
      }

      const data = await response.json() as { 
        videos: Array<{ 
          video_id?: string; 
          id?: string;
          title: string; 
          description?: string;
        }> 
      };

      return data.videos.map((video) => ({
        videoId: video.video_id || video.id || '',
        title: video.title,
        description: video.description || '',
      }));
    } catch (error) {
      console.error('YouTube search failed:', error);
      return [];
    }
  }
}

// Export singleton
export const webSearchService = new WebSearchService();
export default webSearchService;
