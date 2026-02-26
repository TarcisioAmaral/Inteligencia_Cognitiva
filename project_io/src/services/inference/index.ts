/**
 * FASE 3 - INFERÊNCIA
 * Motor de Inferência para identificar drivers psicológicos
 */

import { getSupabaseClient } from '../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

export type DriverCategory =
  | 'motivational'
  | 'cognitive'
  | 'emotional'
  | 'behavioral'
  | 'social'
  | 'existential';

export type DriverRelationType =
  | 'causes'
  | 'reinforces'
  | 'conflicts'
  | 'moderates'
  | 'enables'
  | 'inhibits';

export interface InferredDriver {
  name: string;
  category?: DriverCategory;
  confidence: number;
  evidence: string;
}

export interface DriverRelation {
  driverAName: string;
  driverBName: string;
  relationType: DriverRelationType;
  strength: number;
}

export interface InferenceResult {
  drivers: Array<{ id: string; name: string; confidence: number }>;
  evidences: number;
}

export interface MindDriver {
  id: string;
  name: string;
  code: string | null;
  category: DriverCategory | null;
  description: string | null;
  definition: string | null;
  examples: string[] | null;
  created_at: string;
}

/**
 * Serviço de Inferência - FASE 3
 */
export class InferenceService {
  private supabase = getSupabaseClient();

  /**
   * Obter ou criar driver
   */
  async getOrCreateDriver(
    name: string,
    category?: DriverCategory,
    description?: string
  ): Promise<MindDriver> {
    const { data: existing, error: searchError } = await this.supabase
      .from('mind_drivers')
      .select('*')
      .eq('name', name)
      .maybeSingle();

    if (searchError) {
      throw new Error(`Failed to search driver: ${searchError.message}`);
    }

    if (existing) {
      return existing;
    }

    const driver = {
      id: uuidv4(),
      name,
      category: category || null,
      description: description || null,
    };

    const { data, error } = await this.supabase
      .from('mind_drivers')
      .insert(driver)
      .select('*')
      .single();

    if (error) {
      throw new Error(`Failed to create driver: ${error.message}`);
    }

    return data;
  }

  /**
   * Inferir drivers de uma MIU
   */
  async inferDriversFromMiu(
    miuId: string,
    inferredDrivers: InferredDriver[]
  ): Promise<InferenceResult> {
    const driverIds: Array<{ id: string; name: string; confidence: number }> = [];

    for (const inferred of inferredDrivers) {
      const driver = await this.getOrCreateDriver(
        inferred.name,
        inferred.category
      );

      const evidence = {
        id: uuidv4(),
        miu_id: miuId,
        driver_id: driver.id,
        evidence_text: inferred.evidence,
        confidence_score: inferred.confidence,
      };

      const { error: evidenceError } = await this.supabase
        .from('miu_driver_evidence')
        .upsert(evidence, { onConflict: 'miu_id,driver_id' });

      if (evidenceError) {
        console.error(`Failed to create evidence: ${evidenceError.message}`);
        continue;
      }

      driverIds.push({
        id: driver.id,
        name: driver.name,
        confidence: inferred.confidence,
      });
    }

    return {
      drivers: driverIds,
      evidences: driverIds.length,
    };
  }

  /**
   * Criar relação entre drivers
   */
  async createDriverRelation(relation: DriverRelation): Promise<void> {
    const { data: drivers, error } = await this.supabase
      .from('mind_drivers')
      .select('id, name')
      .in('name', [relation.driverAName, relation.driverBName]);

    if (error || !drivers || drivers.length < 2) {
      throw new Error('Both drivers must exist before creating relation');
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const driverA = drivers.find((d: any) => d.name === relation.driverAName);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const driverB = drivers.find((d: any) => d.name === relation.driverBName);

    if (!driverA || !driverB) {
      throw new Error('Drivers not found');
    }

    const rel = {
      id: uuidv4(),
      driver_a_id: driverA.id,
      driver_b_id: driverB.id,
      relationship_type: relation.relationType,
      strength: relation.strength,
    };

    const { error: insertError } = await this.supabase
      .from('driver_relationships')
      .upsert(rel, {
        onConflict: 'driver_a_id,driver_b_id,relationship_type',
      });

    if (insertError) {
      throw new Error(`Failed to create relation: ${insertError.message}`);
    }
  }

  /**
   * Listar todos os drivers
   */
  async listDrivers(options?: {
    category?: DriverCategory;
    limit?: number;
  }): Promise<MindDriver[]> {
    let query = this.supabase
      .from('mind_drivers')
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
      throw new Error(`Failed to list drivers: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter relações de um driver
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getDriverRelations(driverId: string): Promise<any[]> {
    const { data: relations, error } = await this.supabase
      .from('driver_relationships')
      .select(
        `relationship_type, strength,
         driver_a:driver_a_id (id, name, category, description),
         driver_b:driver_b_id (id, name, category, description)`
      )
      .or(`driver_a_id.eq.${driverId},driver_b_id.eq.${driverId}`);

    if (error) {
      throw new Error(`Failed to get relations: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return relations.map((r: any) => {
      const isDriverA = r.driver_a?.id === driverId;
      return {
        relation: r.relationship_type,
        strength: r.strength,
        relatedDriver: isDriverA ? r.driver_b : r.driver_a,
      };
    });
  }

  /**
   * Obter evidências de uma MIU
   */
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  async getMiuEvidences(miuId: string): Promise<any[]> {
    const { data, error } = await this.supabase
      .from('miu_driver_evidence')
      .select(`driver_id, evidence_text, confidence_score, mind_drivers (id, name)`)
      .eq('miu_id', miuId);

    if (error) {
      throw new Error(`Failed to get evidences: ${error.message}`);
    }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return data.map((e: any) => ({
      driverId: e.driver_id,
      driverName: e.mind_drivers?.name || '',
      evidence: e.evidence_text || '',
      confidence: e.confidence_score,
    }));
  }

  /**
   * Processar inferência em lote de MIUs validadas
   */
  async processBatchInference(
    inferencer: (miu: { id: string; text: string }) => Promise<InferredDriver[]>
  ): Promise<{ processed: number; drivers: number }> {
    const { data: mius, error } = await this.supabase
      .from('mius')
      .select('id, text')
      .eq('validated', true);

    if (error) {
      throw new Error(`Failed to get MIUs: ${error.message}`);
    }

    if (!mius || mius.length === 0) {
      return { processed: 0, drivers: 0 };
    }

    let totalDrivers = 0;

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    for (const miu of mius as any[]) {
      const inferred = await inferencer(miu);
      const result = await this.inferDriversFromMiu(miu.id, inferred);
      totalDrivers += result.drivers.length;
    }

    return {
      processed: mius.length,
      drivers: totalDrivers,
    };
  }
}

export const inferenceService = new InferenceService();
export default inferenceService;