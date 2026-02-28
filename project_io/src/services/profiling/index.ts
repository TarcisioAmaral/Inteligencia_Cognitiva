/**
 * FASE 5 - PERFIL
 * Agrega todos os dados em um perfil cognitivo completo
 */

import { getSupabaseClient, Json } from '../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

export interface CreateMindOptions {
  name: string;
  slug: string;
  description?: string;
  photo_url?: string;
  isPublic?: boolean;
  metadata?: Record<string, unknown>;
}

export interface ProfileAggregated {
  id: string;
  name: string;
  slug: string;
  photo_url?: string;
  obsessions: string[];
  values: Record<string, unknown>;
  drivers: Array<{ name: string; strength: number }>;
  componentScores: Array<{
    component: string;
    score: number;
    confidence: number;
  }>;
  topTools: Array<{
    tool: string;
    score: number;
    reason: string;
  }>;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyRecord = Record<string, any>;

/**
 * Serviço de Perfil - FASE 5
 */
export class ProfilingService {
  private supabase = getSupabaseClient();

  /**
   * Criar nova mente
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async createMind(options: CreateMindOptions): Promise<any> {
    // Store photo_url in metadata if provided (frontend handles photos)
    const metadata = {
      ...(options.metadata || {}),
      ...(options.photo_url ? { photo_url: options.photo_url } : {}),
    };

    const mind = {
      id: uuidv4(),
      name: options.name,
      slug: options.slug,
      description: options.description || null,
      is_public: options.isPublic || false,
      metadata: metadata as Json,
      obsessions: [],
      values: {},
      cognitive_profile: {},
    };

    const { data, error } = await this.supabase
      .from('minds')
      .insert(mind)
      .select('*')
      .single();

    if (error) {
      throw new Error(`Failed to create mind: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter mente por ID
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getMind(id: string): Promise<any | null> {
    const { data, error } = await this.supabase
      .from('minds')
      .select('*')
      .eq('id', id)
      .single();

    if (error) {
      if (error.code === 'PGRST116') return null;
      throw new Error(`Failed to get mind: ${error.message}`);
    }

    // Add photo_url from metadata to top level for frontend compatibility
    if (data?.metadata?.photo_url) {
      data.photo_url = data.metadata.photo_url;
    }

    return data;
  }

  /**
   * Obter mente por slug
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getMindBySlug(slug: string): Promise<any | null> {
    const { data, error } = await this.supabase
      .from('minds')
      .select('*')
      .eq('slug', slug)
      .single();

    if (error) {
      if (error.code === 'PGRST116') return null;
      throw new Error(`Failed to get mind: ${error.message}`);
    }

    // Add photo_url from metadata to top level for frontend compatibility
    if (data?.metadata?.photo_url) {
      data.photo_url = data.metadata.photo_url;
    }

    return data;
  }

  /**
   * Listar mentes
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async listMinds(options?: {
    isPublic?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<any[]> {
    let query = this.supabase
      .from('minds')
      .select('*')
      .order('created_at', { ascending: false });

    if (options?.isPublic !== undefined) {
      query = query.eq('is_public', options.isPublic);
    }
    if (options?.limit) {
      query = query.limit(options.limit);
    }
    if (options?.offset) {
      query = query.range(
        options.offset,
        options.offset + (options.limit || 10) - 1
      );
    }

    const { data, error } = await query;

    if (error) {
      throw new Error(`Failed to list minds: ${error.message}`);
    }

    // Add photo_url from metadata to each mind for frontend compatibility
    if (data) {
      for (const mind of data) {
        if (mind?.metadata?.photo_url) {
          mind.photo_url = mind.metadata.photo_url;
        }
      }
    }

    return data || [];
  }

  /**
   * Atualizar mente
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async updateMind(id: string, updates: AnyRecord): Promise<any> {
    // Handle photo_url - store in metadata instead of separate column
    let finalUpdates = { ...updates };
    if (updates.photo_url !== undefined) {
      const mind = await this.getMind(id);
      const existingMetadata = (mind?.metadata as Record<string, unknown>) || {};
      finalUpdates = {
        ...updates,
        metadata: {
          ...existingMetadata,
          photo_url: updates.photo_url,
        },
      };
      // Remove photo_url from direct column update
      delete finalUpdates.photo_url;
    }

    const { data, error } = await this.supabase
      .from('minds')
      .update(finalUpdates)
      .eq('id', id)
      .select('*')
      .single();

    if (error) {
      throw new Error(`Failed to update mind: ${error.message}`);
    }

    return data;
  }

  /**
   * Associar driver a mente
   */
  async associateDriver(
    mindId: string,
    driverId: string,
    strength: number = 0.5,
    evidenceCount: number = 1
  ): Promise<void> {
    const association = {
      mind_id: mindId,
      driver_id: driverId,
      strength,
      evidence_count: evidenceCount,
    };

    const { error } = await this.supabase
      .from('mind_driver_associations')
      .upsert(association, { onConflict: 'mind_id,driver_id' });

    if (error) {
      throw new Error(`Failed to associate driver: ${error.message}`);
    }
  }

  /**
   * Calcular força de driver baseado em evidências
   */
  async calculateDriverStrength(
    mindId: string,
    driverId: string
  ): Promise<number> {
    // Get MIUs for this mind's contents
    const { data: contents } = await this.supabase
      .from('contents')
      .select('id')
      .contains('metadata', { mind_id: mindId });

    if (!contents || contents.length === 0) return 0;

    const contentIds = contents.map((c: any) => c.id);

    // Get fragments for these contents
    const { data: fragments } = await this.supabase
      .from('fragments')
      .select('id')
      .in('content_id', contentIds);

    if (!fragments || fragments.length === 0) return 0;

    const fragmentIds = fragments.map((f: any) => f.id);

    // Get MIUs for these fragments
    const { data: mius } = await this.supabase
      .from('mius')
      .select('id')
      .in('fragment_id', fragmentIds);

    if (!mius || mius.length === 0) return 0;

    const miuIds = mius.map((m: any) => m.id);

    // Get evidence for this driver from these MIUs
    const { data, error } = await this.supabase
      .from('miu_driver_evidence')
      .select('confidence_score')
      .eq('driver_id', driverId)
      .in('miu_id', miuIds);

    if (error || !data || data.length === 0) {
      return 0;
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const avgConfidence = (data as any[]).reduce(
      (sum: number, e: any) => sum + (e.confidence_score || 0),
      0
    ) / data.length;

    return Math.min(1, avgConfidence);
  }

  /**
   * Sincronizar associações de drivers
   */
  async syncDriverAssociations(mindId: string): Promise<number> {
    // Get MIUs for this mind's contents
    const { data: contents } = await this.supabase
      .from('contents')
      .select('id')
      .contains('metadata', { mind_id: mindId });

    if (!contents || contents.length === 0) return 0;

    const contentIds = contents.map((c: any) => c.id);

    // Get fragments for these contents
    const { data: fragments } = await this.supabase
      .from('fragments')
      .select('id')
      .in('content_id', contentIds);

    if (!fragments || fragments.length === 0) return 0;

    const fragmentIds = fragments.map((f: any) => f.id);

    // Get MIUs for these fragments
    const { data: mius } = await this.supabase
      .from('mius')
      .select('id')
      .in('fragment_id', fragmentIds);

    if (!mius || mius.length === 0) return 0;

    const miuIds = mius.map((m: any) => m.id);

    // Get evidence for these MIUs
    const { data: evidences, error } = await this.supabase
      .from('miu_driver_evidence')
      .select('driver_id, confidence_score')
      .in('miu_id', miuIds);

    if (error) {
      throw new Error(`Failed to get evidences: ${error.message}`);
    }

    if (!evidences || evidences.length === 0) {
      return 0;
    }

    const driverStrengths = new Map<string, number[]>();

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const evidence of evidences as any[]) {
      const existing = driverStrengths.get(evidence.driver_id) || [];
      existing.push(evidence.confidence_score);
      driverStrengths.set(evidence.driver_id, existing);
    }

    for (const [driverId, scores] of driverStrengths) {
      const avgStrength = scores.reduce((a, b) => a + b, 0) / scores.length;
      await this.associateDriver(mindId, driverId, avgStrength, scores.length);
    }

    return driverStrengths.size;
  }

  /**
   * Obter perfil agregado completo
   */
  async getAggregatedProfile(mindId: string): Promise<ProfileAggregated | null> {
    const { data, error } = await this.supabase
      .from('perfil_agregado')
      .select('*')
      .eq('id', mindId)
      .single();

    if (error) {
      if (error.code === 'PGRST116') return null;
      throw new Error(`Failed to get profile: ${error.message}`);
    }

    return {
      id: data.id,
      name: data.name,
      slug: data.slug,
      // photo_url is stored in metadata (frontend handles photos)
      photo_url: (data.metadata as any)?.photo_url || null,
      obsessions: data.obsessions || [],
      values: (data.values as Record<string, unknown>) || {},
      drivers: (data.drivers as Array<{ name: string; strength: number }>) || [],
      componentScores:
        (data.component_scores as Array<{
          component: string;
          score: number;
          confidence: number;
        }>) || [],
      topTools:
        (data.top_tools as Array<{
          tool: string;
          score: number;
          reason: string;
        }>) || [],
    };
  }

  /**
   * Deletar mente
   */
  async deleteMind(id: string): Promise<void> {
    // First, delete associated contents (linked via metadata)
    const { error: contentError } = await this.supabase
      .from('contents')
      .delete()
      .contains('metadata', { mind_id: id });

    if (contentError) {
      console.warn(`Failed to delete associated contents for mind ${id}: ${contentError.message}`);
      // Proceed with mind deletion anyway
    }

    const { error } = await this.supabase
      .from('minds')
      .delete()
      .eq('id', id);

    if (error) {
      throw new Error(`Failed to delete mind: ${error.message}`);
    }
  }

  /**
   * Adicionar obsessão à mente
   */
  async addObsession(mindId: string, obsession: string): Promise<void> {
    const mind = await this.getMind(mindId);
    if (!mind) throw new Error('Mind not found');

    const obsessions = [...new Set([...(mind.obsessions || []), obsession])];

    await this.updateMind(mindId, { obsessions });
  }

  /**
   * Definir valor da mente
   */
  async setValue(
    mindId: string,
    key: string,
    value: unknown
  ): Promise<void> {
    const mind = await this.getMind(mindId);
    if (!mind) throw new Error('Mind not found');

    const values = {
      ...(mind.values as Record<string, unknown>),
      [key]: value,
    };

    await this.updateMind(mindId, { values });
  }
}

export const profilingService = new ProfilingService();
export default profilingService;