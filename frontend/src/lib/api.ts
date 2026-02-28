/**
 * API Client for PROJECT_IO Backend
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3210/api';

// Types
export interface Mind {
  id: string;
  name: string;
  slug: string;
  description?: string;
  photo_url?: string;
  obsessions: string[];
  values: Record<string, unknown>;
  cognitive_profile: {
    drivers?: Array<{ name: string; strength: number }>;
    [key: string]: unknown;
  };
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export interface Content {
  id: string;
  source_type: string;
  source_url?: string;
  title?: string;
  author?: string;
  raw_text: string;
  metadata: Record<string, unknown>;
  processed: boolean;
  collected_at: string;
}

export interface Miu {
  id: string;
  fragment_id: string;
  text: string;
  interpretation_type: string;
  validated: boolean;
  validation_score: number | null;
  created_at: string;
}

export interface Driver {
  id: string;
  name: string;
  category: string;
  description?: string;
  confidence?: number;
  evidence?: string;
}

export interface ComponentScore {
  componentId: string;
  componentName: string;
  score: number;
  confidence: number;
}

export interface Tool {
  id: string;
  name: string;
  slug: string;
  category: string;
  description?: string;
  source?: string;
}

export interface RecommendedTool {
  toolId: string;
  toolName: string;
  category: string | null;
  score: number;
  reason: string;
}

export interface GapAnalysis {
  gapType: string;
  description: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  suggestedTools: string[];
}

export interface ProfileAggregated {
  id: string;
  name: string;
  slug: string;
  photo_url?: string;
  obsessions: string[];
  values: Record<string, unknown>;
  drivers: Array<{ name: string; strength: number }>;
  componentScores: ComponentScore[];
  topTools: RecommendedTool[];
}

export interface PipelineResult {
  contentId: string;
  fragments: number;
  mius: number;
  drivers: number;
}

// API Client
class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_URL) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ error: 'Unknown error' }));
      throw new Error(error.error || `HTTP ${response.status}`);
    }

    return response.json();
  }

  // Minds
  async getMinds(): Promise<Mind[]> {
    return this.request<Mind[]>('/v1/minds');
  }

  async getMind(id: string): Promise<Mind> {
    return this.request<Mind>(`/v1/minds/${id}`);
  }

  async getMindBySlug(slug: string): Promise<Mind> {
    return this.request<Mind>(`/v1/minds/slug/${slug}`);
  }

  async getMindProfile(id: string): Promise<ProfileAggregated> {
    return this.request<ProfileAggregated>(`/v1/minds/${id}/profile`);
  }

  async createMind(data: { name: string; slug: string; description?: string; photo_url?: string }): Promise<Mind> {
    return this.request<Mind>('/v1/minds', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateMind(id: string, data: Partial<Mind>): Promise<Mind> {
    return this.request<Mind>(`/v1/minds/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  async deleteMind(id: string): Promise<void> {
    const url = `${this.baseUrl}/v1/minds/${id}`;
    const response = await fetch(url, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ error: 'Unknown error' }));
      throw new Error(error.error || `HTTP ${response.status}`);
    }

    // 204 No Content - no JSON to parse
    return;
  }

  async addObsession(mindId: string, obsession: string): Promise<void> {
    return this.request(`/v1/minds/${mindId}/obsessions`, {
      method: 'POST',
      body: JSON.stringify({ obsession }),
    });
  }

  // Contents
  async getContents(options?: { sourceType?: string; limit?: number }): Promise<Content[]> {
    const params = new URLSearchParams();
    if (options?.sourceType) params.set('sourceType', options.sourceType);
    if (options?.limit) params.set('limit', options.limit.toString());
    const query = params.toString() ? `?${params.toString()}` : '';
    return this.request<Content[]>(`/v1/contents${query}`);
  }

  async getContent(id: string): Promise<Content> {
    return this.request<Content>(`/v1/contents/${id}`);
  }

  async createContent(data: {
    rawText: string;
    sourceType: string;
    sourceUrl?: string;
    title?: string;
    author?: string;
    metadata?: Record<string, unknown>;
  }): Promise<Content> {
    return this.request<Content>('/v1/contents', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Collection
  async collectYoutube(videoUrl: string, mindId?: string): Promise<{ contentId: string; title: string; transcript: string }> {
    return this.request('/v1/collect/youtube', {
      method: 'POST',
      body: JSON.stringify({ videoUrl, mindId }),
    });
  }

  // Extraction
  async extractMius(contentId: string): Promise<{ fragments: number; mius: number }> {
    return this.request(`/v1/extract/content/${contentId}`, {
      method: 'POST',
    });
  }

  async getPendingMius(): Promise<Miu[]> {
    return this.request<Miu[]>('/v1/mius/pending');
  }

  async getValidatedMius(): Promise<Miu[]> {
    return this.request<Miu[]>('/v1/mius/validated');
  }

  async validateMiu(miuId: string, validated: boolean, score?: number): Promise<Miu> {
    return this.request<Miu>(`/v1/mius/${miuId}/validate`, {
      method: 'PATCH',
      body: JSON.stringify({ validated, score }),
    });
  }

  // Inference
  async inferDrivers(miuId: string): Promise<{ drivers: Driver[] }> {
    return this.request(`/v1/infer/${miuId}`, {
      method: 'POST',
    });
  }

  async runPipeline(text: string): Promise<PipelineResult> {
    return this.request<PipelineResult>('/v1/pipeline', {
      method: 'POST',
      body: JSON.stringify({ text }),
    });
  }

  async runMindPipeline(mindId: string, options?: { maxSearchResults?: number; includeYouTube?: boolean }): Promise<any> {
    return this.request(`/v1/pipeline/mind/${mindId}`, {
      method: 'POST',
      body: JSON.stringify(options || {}),
    });
  }

  async getDrivers(): Promise<Driver[]> {
    return this.request<Driver[]>('/v1/drivers');
  }

  // Mapping
  async mapMind(mindId: string, systemId?: string): Promise<{ systemId: string; components: ComponentScore[] }> {
    return this.request('/v1/map', {
      method: 'POST',
      body: JSON.stringify({ mindId, systemId }),
    });
  }

  async getMappingSystems(): Promise<Array<{ id: string; name: string; description: string }>> {
    return this.request('/v1/systems');
  }

  async getMindScores(mindId: string): Promise<Array<{ systemName: string; components: ComponentScore[] }>> {
    return this.request(`/v1/minds/${mindId}/scores`);
  }

  // Recommendation
  async getRecommendations(mindId: string): Promise<RecommendedTool[]> {
    return this.request<RecommendedTool[]>(`/v1/minds/${mindId}/tools`);
  }

  async runRecommendation(mindId: string): Promise<{ recommendations: number; gaps: number }> {
    return this.request(`/v1/recommend/${mindId}`, {
      method: 'POST',
    });
  }

  async getGaps(mindId: string): Promise<GapAnalysis[]> {
    return this.request<GapAnalysis[]>(`/v1/minds/${mindId}/gaps`);
  }

  // Tools
  async getTools(category?: string): Promise<Tool[]> {
    const query = category ? `?category=${category}` : '';
    return this.request<Tool[]>(`/v1/tools${query}`);
  }

  async getToolBySlug(slug: string): Promise<Tool> {
    return this.request<Tool>(`/v1/tools/slug/${slug}`);
  }

  // Stats
  async getStats(): Promise<{ contents: number; mius: number; drivers: number; minds: number }> {
    return this.request<{ contents: number; mius: number; drivers: number; minds: number }>('/stats');
  }
}

export const api = new ApiClient();
export default api;
