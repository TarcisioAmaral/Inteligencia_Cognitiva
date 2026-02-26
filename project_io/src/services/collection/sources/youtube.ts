/**
 * YouTube Source Collector
 * Coleta transcrições e metadados de vídeos do YouTube
 */

import { collectionService, ContentSourceType } from '../index.js';

export interface YouTubeVideoData {
  videoId: string;
  title: string;
  description: string;
  channelTitle: string;
  publishedAt: string;
  transcript: string;
  url: string;
}

export interface YouTubeCollectorOptions {
  apiKey: string;
  maxResults?: number;
}

/**
 * Extrai o ID do vídeo de uma URL do YouTube
 */
export function extractVideoId(url: string): string | null {
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})/,
    /youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})/,
  ];

  for (const pattern of patterns) {
    const match = url.match(pattern);
    if (match) return match[1];
  }

  // Se não for URL, pode ser o próprio ID
  if (/^[a-zA-Z0-9_-]{11}$/.test(url)) {
    return url;
  }

  return null;
}

/**
 * Cliente para coleta de dados do YouTube
 */
export class YouTubeCollector {
  private apiKey: string;
  private maxResults: number;

  constructor(options: YouTubeCollectorOptions) {
    this.apiKey = options.apiKey;
    this.maxResults = options.maxResults || 50;
  }

  /**
   * Busca metadados de um vídeo
   */
  async getVideoMetadata(videoId: string): Promise<{
    title: string;
    description: string;
    channelTitle: string;
    publishedAt: string;
  } | null> {
    const url = `https://www.googleapis.com/youtube/v3/videos?part=snippet&id=${videoId}&key=${this.apiKey}`;

    try {
      const response = await fetch(url);
      const data = await response.json() as { items?: Array<{ snippet?: { title?: string; description?: string; channelTitle?: string; publishedAt?: string } }> };

      if (!data.items || data.items.length === 0) {
        return null;
      }

      const snippet = data.items[0].snippet;
      return {
        title: snippet?.title || '',
        description: snippet?.description || '',
        channelTitle: snippet?.channelTitle || '',
        publishedAt: snippet?.publishedAt || '',
      };
    } catch (error) {
      console.error('Error fetching video metadata:', error);
      return null;
    }
  }

  /**
   * Busca transcrição de um vídeo usando serviços externos
   * Nota: A API do YouTube não fornece transcrições diretamente
   * Esta implementação usa uma abordagem alternativa
   */
  async getTranscript(videoId: string): Promise<string> {
    // Tenta buscar transcrição via YouTube Transcript API
    // Como não temos acesso direto, vamos usar uma abordagem alternativa
    // que funciona com a API de legendas do YouTube
    
    try {
      // Busca legendas disponíveis
      const captionUrl = `https://www.googleapis.com/youtube/v3/captions?part=snippet&videoId=${videoId}&key=${this.apiKey}`;
      const response = await fetch(captionUrl);
      const data = await response.json() as { items?: Array<{ id?: string; snippet?: { language?: string; trackKind?: string } }> };

      if (data.items && data.items.length > 0) {
        // Retorna informação sobre legendas disponíveis
        const captions = data.items.map((item: { id?: string; snippet?: { language?: string; trackKind?: string } }) => ({
          id: item.id,
          language: item.snippet?.language,
          kind: item.snippet?.trackKind,
        }));

        console.log(`Captions available for video ${videoId}:`, captions);
        
        // Nota: Para obter a transcrição real, seria necessário usar
        // a YouTube Data API com OAuth ou um serviço de terceiros
        return `[Transcrição não disponível via API pública. Legendas detectadas: ${JSON.stringify(captions)}]`;
      }

      return '[Sem legendas disponíveis para este vídeo]';
    } catch (error) {
      console.error('Error fetching transcript:', error);
      return '[Erro ao buscar transcrição]';
    }
  }

  /**
   * Coleta dados de um vídeo do YouTube
   */
  async collectVideo(videoUrlOrId: string): Promise<YouTubeVideoData | null> {
    const videoId = extractVideoId(videoUrlOrId);
    if (!videoId) {
      throw new Error('Invalid YouTube URL or video ID');
    }

    const metadata = await this.getVideoMetadata(videoId);
    if (!metadata) {
      throw new Error(`Video not found: ${videoId}`);
    }

    const transcript = await this.getTranscript(videoId);

    return {
      videoId,
      title: metadata.title,
      description: metadata.description,
      channelTitle: metadata.channelTitle,
      publishedAt: metadata.publishedAt,
      transcript,
      url: `https://www.youtube.com/watch?v=${videoId}`,
    };
  }

  /**
   * Coleta vídeos de um canal
   */
  async collectFromChannel(channelId: string, maxVideos?: number): Promise<YouTubeVideoData[]> {
    const limit = maxVideos || this.maxResults;
    const videos: YouTubeVideoData[] = [];

    try {
      // Busca IDs dos vídeos do canal
      const searchUrl = `https://www.googleapis.com/youtube/v3/search?part=id,snippet&channelId=${channelId}&maxResults=${limit}&order=date&type=video&key=${this.apiKey}`;
      
      const response = await fetch(searchUrl);
      const data = await response.json() as { items?: Array<{ id?: { videoId?: string }; snippet?: { title?: string; description?: string; channelTitle?: string; publishedAt?: string } }> };

      if (!data.items) {
        return videos;
      }

      for (const item of data.items) {
        const videoId = item.id?.videoId;
        if (!videoId) continue;

        const videoData = await this.collectVideo(videoId);
        if (videoData) {
          videos.push(videoData);
        }
      }

      return videos;
    } catch (error) {
      console.error('Error collecting from channel:', error);
      return videos;
    }
  }

  /**
   * Busca vídeos por termo de pesquisa
   */
  async searchVideos(query: string, maxVideos?: number): Promise<YouTubeVideoData[]> {
    const limit = maxVideos || this.maxResults;
    const videos: YouTubeVideoData[] = [];

    try {
      const searchUrl = `https://www.googleapis.com/youtube/v3/search?part=id,snippet&q=${encodeURIComponent(query)}&maxResults=${limit}&type=video&key=${this.apiKey}`;
      
      const response = await fetch(searchUrl);
      const data = await response.json() as { items?: Array<{ id?: { videoId?: string }; snippet?: { title?: string; description?: string; channelTitle?: string; publishedAt?: string } }> };

      if (!data.items) {
        return videos;
      }

      for (const item of data.items) {
        const videoId = item.id?.videoId;
        if (!videoId) continue;

        const videoData = await this.collectVideo(videoId);
        if (videoData) {
          videos.push(videoData);
        }
      }

      return videos;
    } catch (error) {
      console.error('Error searching videos:', error);
      return videos;
    }
  }

  /**
   * Coleta e salva vídeo no banco de dados
   */
  async collectAndSave(videoUrlOrId: string, additionalMetadata?: Record<string, unknown>): Promise<{ id: string; title: string }> {
    const videoData = await this.collectVideo(videoUrlOrId);
    
    if (!videoData) {
      throw new Error('Failed to collect video data');
    }

    // Combina título, descrição e transcrição como texto bruto
    const rawText = `
Title: ${videoData.title}
Channel: ${videoData.channelTitle}
Published: ${videoData.publishedAt}
URL: ${videoData.url}

Description:
${videoData.description}

Transcript:
${videoData.transcript}
    `.trim();

    const result = await collectionService.collectContent(rawText, {
      sourceType: 'video' as ContentSourceType,
      sourceUrl: videoData.url,
      title: videoData.title,
      author: videoData.channelTitle,
      metadata: {
        videoId: videoData.videoId,
        publishedAt: videoData.publishedAt,
        platform: 'youtube',
        ...additionalMetadata,
      },
    });

    return {
      id: result.id,
      title: videoData.title,
    };
  }

  /**
   * Coleta e salva múltiplos vídeos
   */
  async collectAndSaveBatch(videoUrlsOrIds: string[]): Promise<Array<{ id: string; title: string }>> {
    const results: Array<{ id: string; title: string }> = [];

    for (const urlOrId of videoUrlsOrIds) {
      try {
        const result = await this.collectAndSave(urlOrId);
        results.push(result);
      } catch (error) {
        console.error(`Failed to collect ${urlOrId}:`, error);
      }
    }

    return results;
  }
}

// Factory function para criar instância com API key do ambiente
export function createYouTubeCollector(): YouTubeCollector {
  const apiKey = process.env.YOUTUBE_API_KEY;
  
  if (!apiKey) {
    throw new Error('YOUTUBE_API_KEY not found in environment variables');
  }

  return new YouTubeCollector({ apiKey });
}

export default YouTubeCollector;
