/**
 * FASE 6 - RECOMENDAÇÃO
 * Motor de recomendação de ferramentas cognitivas
 */

import { getSupabaseClient } from '../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

export type ToolCategory =
  | 'framework'
  | 'heuristic'
  | 'mental_model'
  | 'technique'
  | 'principle'
  | 'methodology';

export type GapSeverity = 'low' | 'medium' | 'high' | 'critical';

export type UsageFrequency = 'daily' | 'weekly' | 'monthly' | 'rarely' | 'never';

export interface ToolRecommendation {
  toolId: string;
  toolName: string;
  category: ToolCategory | null;
  score: number;
  reason: string;
}

export interface GapAnalysis {
  gapType: string;
  description: string;
  severity: GapSeverity;
  suggestedTools: string[];
}

/**
 * Serviço de Recomendação - FASE 6
 */
export class RecommendationService {
  private supabase = getSupabaseClient();

  /**
   * Listar todas as ferramentas
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async listTools(options?: { category?: ToolCategory; limit?: number }): Promise<any[]> {
    let query = this.supabase
      .from('tools')
      .select('*')
      .order('name', { ascending: true });

    if (options?.category) {
      query = query.eq('category', options.category);
    }
    if (options?.limit) {
      query = query.limit(options.limit);
    }

    const { data, error } = await query;

    if (error) {
      throw new Error(`Failed to list tools: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter ferramenta por slug
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getToolBySlug(slug: string): Promise<any | null> {
    const { data, error } = await this.supabase
      .from('tools')
      .select('*')
      .eq('slug', slug)
      .single();

    if (error) {
      if (error.code === 'PGRST116') return null;
      throw new Error(`Failed to get tool: ${error.message}`);
    }

    return data;
  }

  /**
   * Criar nova ferramenta
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async createTool(tool: Record<string, unknown>): Promise<any> {
    const newTool = {
      id: uuidv4(),
      ...tool,
    };

    const { data, error } = await this.supabase
      .from('tools')
      .insert(newTool)
      .select('*')
      .single();

    if (error) {
      throw new Error(`Failed to create tool: ${error.message}`);
    }

    return data;
  }

  /**
   * Definir afinidade entre ferramenta e driver
   */
  async setToolDriverAffinity(
    toolId: string,
    driverId: string,
    affinityScore: number
  ): Promise<void> {
    const affinity = {
      id: uuidv4(),
      tool_id: toolId,
      driver_id: driverId,
      affinity_score: affinityScore,
    };

    const { error } = await this.supabase
      .from('tool_driver_affinities')
      .upsert(affinity, { onConflict: 'tool_id,driver_id' });

    if (error) {
      throw new Error(`Failed to set affinity: ${error.message}`);
    }
  }

  /**
   * Calcular recomendações para uma mente
   */
  async calculateRecommendations(mindId: string): Promise<ToolRecommendation[]> {
    const { data: driverAssociations, error: driverError } = await this.supabase
      .from('mind_driver_associations')
      .select('driver_id, strength')
      .eq('mind_id', mindId);

    if (driverError || !driverAssociations) {
      throw new Error(`Failed to get mind drivers: ${driverError?.message}`);
    }

    if (driverAssociations.length === 0) {
      return [];
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const driverIds = (driverAssociations as any[]).map((d) => d.driver_id);

    const { data: affinities, error: affinityError } = await this.supabase
      .from('tool_driver_affinities')
      .select('tool_id, driver_id, affinity_score')
      .in('driver_id', driverIds);

    if (affinityError || !affinities) {
      throw new Error(`Failed to get affinities: ${affinityError?.message}`);
    }

    const toolScores = new Map<string, number>();

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const affinity of affinities as any[]) {
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const driverAssoc = (driverAssociations as any[]).find(
        (d) => d.driver_id === affinity.driver_id
      );
      if (!driverAssoc) continue;

      const contribution = driverAssoc.strength * affinity.affinity_score;
      const currentScore = toolScores.get(affinity.tool_id) || 0;
      toolScores.set(affinity.tool_id, currentScore + contribution);
    }

    const maxScore = Math.max(...toolScores.values(), 1);

    const toolIds = Array.from(toolScores.keys());
    const { data: tools, error: toolsError } = await this.supabase
      .from('tools')
      .select('id, name, category')
      .in('id', toolIds);

    if (toolsError || !tools) {
      throw new Error(`Failed to get tools: ${toolsError?.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const recommendations: ToolRecommendation[] = (tools as any[]).map((tool) => {
      const rawScore = toolScores.get(tool.id) || 0;
      const normalizedScore = rawScore / maxScore;

      return {
        toolId: tool.id,
        toolName: tool.name,
        category: tool.category,
        score: Math.round(normalizedScore * 100) / 100,
        reason: `Alinhado com seus drivers psicológicos`,
      };
    });

    recommendations.sort((a, b) => b.score - a.score);

    return recommendations;
  }

  /**
   * Salvar recomendações para uma mente
   */
  async saveRecommendations(
    mindId: string,
    recommendations: ToolRecommendation[]
  ): Promise<number> {
    let saved = 0;

    for (let i = 0; i < recommendations.length; i++) {
      const rec = recommendations[i];

      const recData = {
        id: uuidv4(),
        mind_id: mindId,
        tool_id: rec.toolId,
        recommendation_score: rec.score,
        reason: rec.reason,
        priority: i,
      };

      const { error } = await this.supabase
        .from('recommended_tools')
        .upsert(recData, { onConflict: 'mind_id,tool_id' });

      if (!error) saved++;
    }

    return saved;
  }

  /**
   * Obter recomendações salvas
   */
  async getRecommendations(mindId: string): Promise<ToolRecommendation[]> {
    const { data, error } = await this.supabase
      .from('recommended_tools')
      .select(`recommendation_score, reason, tool_id, tools (id, name, category)`)
      .eq('mind_id', mindId)
      .order('recommendation_score', { ascending: false });

    if (error) {
      throw new Error(`Failed to get recommendations: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return (data as any[]).map((r) => ({
      toolId: r.tool_id,
      toolName: r.tools?.name || '',
      category: r.tools?.category,
      score: r.recommendation_score,
      reason: r.reason || '',
    }));
  }

  /**
   * Identificar gaps de desenvolvimento
   */
  async identifyGaps(mindId: string): Promise<GapAnalysis[]> {
    const { data: scores, error } = await this.supabase
      .from('mind_component_scores')
      .select(`score, component_id, system_components (id, name, description)`)
      .eq('mind_id', mindId);

    if (error || !scores) {
      throw new Error(`Failed to get scores: ${error?.message}`);
    }

    const gaps: GapAnalysis[] = [];

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const scoreData of scores as any[]) {
      const score = scoreData.score;
      const component = scoreData.system_components;

      if (score < 50) {
        const { data: componentDrivers } = await this.supabase
          .from('component_driver_map')
          .select('driver_id')
          .eq('component_id', scoreData.component_id);

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const driverIds = (componentDrivers as any[])?.map((d) => d.driver_id) || [];

        const { data: toolAffinities } = await this.supabase
          .from('tool_driver_affinities')
          .select('tool_id')
          .in('driver_id', driverIds)
          .order('affinity_score', { ascending: false })
          .limit(3);

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const suggestedToolIds = (toolAffinities as any[])?.map((t) => t.tool_id) || [];

        let severity: GapSeverity = 'medium';
        if (score < 20) severity = 'critical';
        else if (score < 35) severity = 'high';
        else if (score >= 45) severity = 'low';

        gaps.push({
          gapType: component?.name || 'Unknown',
          description: component?.description || `Score baixo: ${score.toFixed(1)}`,
          severity,
          suggestedTools: suggestedToolIds,
        });
      }
    }

    const severityOrder: Record<GapSeverity, number> = {
      critical: 0,
      high: 1,
      medium: 2,
      low: 3,
    };

    gaps.sort((a, b) => severityOrder[a.severity] - severityOrder[b.severity]);

    return gaps;
  }

  /**
   * Salvar gaps identificados
   */
  async saveGaps(mindId: string, gaps: GapAnalysis[]): Promise<number> {
    // Clear existing gaps for this mind to avoid duplicates
    await this.supabase
      .from('development_gaps')
      .delete()
      .eq('mind_id', mindId);

    if (gaps.length === 0) return 0;

    let saved = 0;
    const gapsData = gaps.map(gap => ({
      id: uuidv4(),
      mind_id: mindId,
      gap_type: gap.gapType,
      description: gap.description,
      severity: gap.severity,
      severity_score:
        gap.severity === 'critical'
          ? 0.9
          : gap.severity === 'high'
            ? 0.7
            : gap.severity === 'medium'
              ? 0.5
              : 0.3,
      suggested_tools: gap.suggestedTools,
    }));

    const { error } = await this.supabase
      .from('development_gaps')
      .insert(gapsData);

    if (!error) saved = gapsData.length;
    else console.error('Error saving gaps:', error);

    return saved;
  }

  /**
   * Obter gaps de uma mente
   */
  async getGaps(mindId: string): Promise<GapAnalysis[]> {
    const { data, error } = await this.supabase
      .from('development_gaps')
      .select('*')
      .eq('mind_id', mindId)
      .order('severity_score', { ascending: false });

    if (error) {
      throw new Error(`Failed to get gaps: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return (data as any[]).map((g) => ({
      gapType: g.gap_type,
      description: g.description || '',
      severity: g.severity,
      suggestedTools: g.suggested_tools || [],
    }));
  }

  /**
   * Associar ferramenta a mente
   */
  async associateToolToMind(
    mindId: string,
    toolId: string,
    proficiencyLevel: number = 0.5,
    usageFrequency: UsageFrequency = 'rarely'
  ): Promise<void> {
    const association = {
      id: uuidv4(),
      mind_id: mindId,
      tool_id: toolId,
      proficiency_level: proficiencyLevel,
      usage_frequency: usageFrequency,
    };

    const { error } = await this.supabase
      .from('mind_tools')
      .upsert(association, { onConflict: 'mind_id,tool_id' });

    if (error) {
      throw new Error(`Failed to associate tool: ${error.message}`);
    }
  }

  /**
   * Obter ferramentas de uma mente
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getMindTools(mindId: string): Promise<any[]> {
    const { data, error } = await this.supabase
      .from('mind_tools')
      .select(`proficiency_level, usage_frequency, tool_id, tools (id, name)`)
      .eq('mind_id', mindId);

    if (error) {
      throw new Error(`Failed to get mind tools: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return (data as any[]).map((t) => ({
      toolId: t.tool_id,
      toolName: t.tools?.name,
      proficiency: t.proficiency_level,
      frequency: t.usage_frequency,
    }));
  }

  /**
   * Executar pipeline completo de recomendação
   */
  async runRecommendationPipeline(mindId: string): Promise<{
    recommendations: number;
    gaps: number;
  }> {
    const recommendations = await this.calculateRecommendations(mindId);
    const savedRecs = await this.saveRecommendations(mindId, recommendations);

    const gaps = await this.identifyGaps(mindId);
    const savedGaps = await this.saveGaps(mindId, gaps);

    return {
      recommendations: savedRecs,
      gaps: savedGaps,
    };
  }
}

export const recommendationService = new RecommendationService();
export default recommendationService;