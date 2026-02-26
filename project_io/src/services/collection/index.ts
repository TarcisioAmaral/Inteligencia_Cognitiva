/**
 * FASE 1 - COLETA
 * Serviço responsável por coletar dados de múltiplas fontes
 */

import { getSupabaseClient, Json } from '../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

export type ContentSourceType =
  | 'podcast'
  | 'article'
  | 'tweet'
  | 'interview'
  | 'book'
  | 'blog'
  | 'news'
  | 'thread'
  | 'video';

export interface CollectionOptions {
  sourceType: ContentSourceType;
  sourceUrl?: string;
  title?: string;
  author?: string;
  metadata?: Record<string, unknown>;
}

export interface CollectionResult {
  id: string;
  sourceType: ContentSourceType;
  collectedAt: string;
}

export interface Content {
  id: string;
  source_type: ContentSourceType;
  source_url: string | null;
  title: string | null;
  author: string | null;
  raw_text: string;
  metadata: Json;
  collected_at: string;
  processed: boolean;
  processed_at: string | null;
  created_at: string;
  updated_at: string;
}

/**
 * Serviço de Coleta - FASE 1
 */
export class CollectionService {
  private supabase = getSupabaseClient();

  /**
   * Coletar conteúdo de uma fonte
   */
  async collectContent(
    rawText: string,
    options: CollectionOptions
  ): Promise<CollectionResult> {
    const content = {
      id: uuidv4(),
      source_type: options.sourceType,
      source_url: options.sourceUrl || null,
      title: options.title || null,
      author: options.author || null,
      raw_text: rawText,
      metadata: (options.metadata || {}) as Json,
      processed: false,
    };

    const { data, error } = await this.supabase
      .from('contents')
      .insert(content)
      .select('id, source_type, collected_at')
      .single();

    if (error) {
      throw new Error(`Failed to collect content: ${error.message}`);
    }

    return {
      id: data.id,
      sourceType: data.source_type,
      collectedAt: data.collected_at,
    };
  }

  /**
   * Coletar múltiplos conteúdos em batch
   */
  async collectBatch(
    items: Array<{ rawText: string; options: CollectionOptions }>
  ): Promise<CollectionResult[]> {
    const contents = items.map((item) => ({
      id: uuidv4(),
      source_type: item.options.sourceType,
      source_url: item.options.sourceUrl || null,
      title: item.options.title || null,
      author: item.options.author || null,
      raw_text: item.rawText,
      metadata: (item.options.metadata || {}) as Json,
      processed: false,
    }));

    const { data, error } = await this.supabase
      .from('contents')
      .insert(contents)
      .select('id, source_type, collected_at');

    if (error) {
      throw new Error(`Failed to collect batch: ${error.message}`);
    }

    return data.map((item: { id: string; source_type: ContentSourceType; collected_at: string }) => ({
      id: item.id,
      sourceType: item.source_type,
      collectedAt: item.collected_at,
    }));
  }

  /**
   * Listar conteúdos
   */
  async listContents(options?: {
    sourceType?: ContentSourceType;
    processed?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<Content[]> {
    let query = this.supabase
      .from('contents')
      .select('*')
      .order('collected_at', { ascending: false });

    if (options?.sourceType) {
      query = query.eq('source_type', options.sourceType);
    }
    if (options?.processed !== undefined) {
      query = query.eq('processed', options.processed);
    }
    if (options?.limit) {
      query = query.limit(options.limit);
    }
    if (options?.offset) {
      query = query.range(options.offset, options.offset + (options.limit || 10) - 1);
    }

    const { data, error } = await query;

    if (error) {
      throw new Error(`Failed to list contents: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter conteúdo por ID
   */
  async getContent(id: string): Promise<Content | null> {
    const { data, error } = await this.supabase
      .from('contents')
      .select('*')
      .eq('id', id)
      .single();

    if (error) {
      if (error.code === 'PGRST116') return null;
      throw new Error(`Failed to get content: ${error.message}`);
    }

    return data;
  }

  /**
   * Marcar conteúdo como processado
   */
  async markProcessed(id: string): Promise<void> {
    await this.supabase
      .from('contents')
      .update({ processed: true, processed_at: new Date().toISOString() })
      .eq('id', id);
  }

  /**
   * Deletar conteúdo
   */
  async deleteContent(id: string): Promise<void> {
    const { error } = await this.supabase
      .from('contents')
      .delete()
      .eq('id', id);

    if (error) {
      throw new Error(`Failed to delete content: ${error.message}`);
    }
  }
}

// Export singleton
export const collectionService = new CollectionService();
export default collectionService;