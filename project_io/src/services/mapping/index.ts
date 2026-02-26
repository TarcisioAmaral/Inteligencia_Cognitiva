/**
 * FASE 4 - MAPEAMENTO
 * Mapeia drivers para componentes de sistemas cognitivos
 */

import { getSupabaseClient } from '../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

export interface ComponentScore {
  componentId: string;
  componentName: string;
  score: number;
  confidence: number;
}

export interface MappingResult {
  systemId: string;
  systemName: string;
  components: ComponentScore[];
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyRecord = Record<string, any>;

/**
 * Serviço de Mapeamento - FASE 4
 */
export class MappingService {
  private supabase = getSupabaseClient();

  /**
   * Listar sistemas de mapeamento
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async listMappingSystems(): Promise<any[]> {
    const { data, error } = await this.supabase
      .from('mapping_systems')
      .select('*')
      .eq('is_active', true)
      .order('name', { ascending: true });

    if (error) {
      throw new Error(`Failed to list mapping systems: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter componentes de um sistema
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getSystemComponents(systemId: string): Promise<any[]> {
    const { data, error } = await this.supabase
      .from('system_components')
      .select('*')
      .eq('mapping_system_id', systemId)
      .order('name', { ascending: true });

    if (error) {
      throw new Error(`Failed to get components: ${error.message}`);
    }

    return data;
  }

  /**
   * Mapear driver a componente
   */
  async mapDriverToComponent(
    componentId: string,
    driverId: string,
    weight: number = 1.0
  ): Promise<void> {
    const mapping = {
      id: uuidv4(),
      component_id: componentId,
      driver_id: driverId,
      contribution_weight: weight,
    };

    const { error } = await this.supabase
      .from('component_driver_map')
      .upsert(mapping, { onConflict: 'component_id,driver_id' });

    if (error) {
      throw new Error(`Failed to map driver to component: ${error.message}`);
    }
  }

  /**
   * Calcular score de um componente para uma mente
   */
  async calculateComponentScore(
    mindId: string,
    componentId: string
  ): Promise<number> {
    console.log(`[CALC DEBUG] Calculating score for mind ${mindId}, component ${componentId}`);
    const { data, error } = await this.supabase.rpc('calculate_component_score', {
      p_mind_id: mindId,
      p_component_id: componentId,
    });

    if (error) {
      console.error(`[CALC DEBUG] RPC Error:`, error.message);
      throw new Error(`Failed to calculate score: ${error.message}`);
    }

    console.log(`[CALC DEBUG] RPC returned: ${data} for component ${componentId}`);
    return data || 0;
  }

  /**
   * Calcular todos os scores de componentes para uma mente
   */
  async calculateAllComponentScores(
    mindId: string,
    systemId: string
  ): Promise<ComponentScore[]> {
    const components = await this.getSystemComponents(systemId);
    console.log(`[CALC DEBUG] System ${systemId} has ${components.length} components:`, components.map((c: any) => c.name));
    const scores: ComponentScore[] = [];

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const component of components as any[]) {
      const score = await this.calculateComponentScore(mindId, component.id);

      const scoreData = {
        id: uuidv4(),
        mind_id: mindId,
        component_id: component.id,
        score,
        confidence: 0.7,
      };

      const { error } = await this.supabase
        .from('mind_component_scores')
        .upsert(scoreData, { onConflict: 'mind_id,component_id' });

      if (!error) {
        scores.push({
          componentId: component.id,
          componentName: component.name,
          score,
          confidence: 0.7,
        });
      } else {
        console.error(`[CALC DEBUG] Error upserting score for ${component.name}:`, error.message);
      }
    }

    console.log(`[CALC DEBUG] All scores:`, scores.map(s => `${s.componentName}: ${s.score}`));
    return scores;
  }

  /**
   * Mapear sistema para mente
   */
  async mapSystemToMind(
    mindId: string,
    systemId: string
  ): Promise<MappingResult> {
    const mapping = {
      id: uuidv4(),
      mind_id: mindId,
      mapping_system_id: systemId,
    };

    const { error: mappingError } = await this.supabase
      .from('mind_system_mapping')
      .upsert(mapping, { onConflict: 'mind_id,mapping_system_id' });

    if (mappingError) {
      throw new Error(`Failed to create mapping: ${mappingError.message}`);
    }

    const components = await this.calculateAllComponentScores(mindId, systemId);

    const { data: system } = await this.supabase
      .from('mapping_systems')
      .select('name')
      .eq('id', systemId)
      .single();

    return {
      systemId,
      systemName: system?.name || 'Unknown',
      components,
    };
  }

  /**
   * Obter scores de uma mente
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getMindScores(mindId: string): Promise<any[]> {
    const { data: mappings, error } = await this.supabase
      .from('mind_system_mapping')
      .select(`mapping_system_id, mapping_systems (id, name)`)
      .eq('mind_id', mindId);

    if (error) {
      throw new Error(`Failed to get mappings: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const results: any[] = [];

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const mapping of mappings as any[]) {
      const system = mapping.mapping_systems;

      const { data: scores, error: scoresError } = await this.supabase
        .from('mind_component_scores')
        .select(`score, confidence, component_id, system_components (id, name)`)
        .eq('mind_id', mindId);

      if (scoresError) continue;

      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const components: ComponentScore[] = (scores as any[])
        .filter((s) => s.system_components?.id)
        .map((s) => ({
          componentId: s.component_id,
          componentName: s.system_components?.name,
          score: s.score,
          confidence: s.confidence,
        }));

      results.push({
        systemId: system?.id,
        systemName: system?.name,
        components,
      });
    }

    return results;
  }

  /**
   * Obter drivers mapeados a um componente
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getComponentDrivers(componentId: string): Promise<any[]> {
    const { data, error } = await this.supabase
      .from('component_driver_map')
      .select(`contribution_weight, driver_id, mind_drivers (id, name)`)
      .eq('component_id', componentId);

    if (error) {
      throw new Error(`Failed to get component drivers: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return (data as any[]).map((d) => ({
      driverId: d.driver_id,
      driverName: d.mind_drivers?.name,
      weight: d.contribution_weight,
    }));
  }
}

export const mappingService = new MappingService();
export default mappingService;