/**
 * FASE 2 - EXTRAÇÃO
 * Serviço responsável por extrair MIUs (Microunidades Interpretativas Neurais)
 */

import { getSupabaseClient, Json } from '../../lib/db/index.js';
import { v4 as uuidv4 } from 'uuid';

export type InterpretationType =
  | 'behavior'
  | 'storytelling'
  | 'belief'
  | 'value'
  | 'emotion'
  | 'reasoning';

export interface ExtractionOptions {
  contentId: string;
  fragmentSize?: number;
  overlap?: number;
}

export interface FragmentResult {
  id: string;
  text: string;
  position: number;
}

export interface MiuExtraction {
  text: string;
  interpretationType?: InterpretationType;
  confidence?: number;
}

export interface MiuResult {
  id: string;
  fragmentId: string;
  text: string;
  interpretationType: InterpretationType | null;
  validated: boolean;
}

export interface Fragment {
  id: string;
  content_id: string;
  text: string;
  position: number | null;
  start_offset: number | null;
  end_offset: number | null;
  extracted_at: string;
  created_at: string;
}

export interface Miu {
  id: string;
  fragment_id: string;
  text: string;
  interpretation_type: InterpretationType | null;
  validated: boolean;
  validation_score: number | null;
  validation_notes: string | null;
  created_at: string;
  validated_at: string | null;
}

/**
 * Serviço de Extração - FASE 2
 */
export class ExtractionService {
  private supabase = getSupabaseClient();

  /**
   * Fragmentar conteúdo em pedaços menores
   */
  async fragmentContent(options: ExtractionOptions): Promise<FragmentResult[]> {
    const { data: content, error: contentError } = await this.supabase
      .from('contents')
      .select('raw_text')
      .eq('id', options.contentId)
      .single();

    if (contentError || !content) {
      throw new Error(`Content not found: ${options.contentId}`);
    }

    const fragmentSize = options.fragmentSize || 500;
    const overlap = options.overlap || 50;
    const text = content.raw_text as string;
    const fragments: Array<{
      id: string;
      content_id: string;
      text: string;
      position: number;
      start_offset: number;
      end_offset: number;
    }> = [];

    let position = 0;
    let start = 0;

    while (start < text.length) {
      const end = Math.min(start + fragmentSize, text.length);
      const fragmentText = text.slice(start, end).trim();

      if (fragmentText.length > 0) {
        fragments.push({
          id: uuidv4(),
          content_id: options.contentId,
          text: fragmentText,
          position,
          start_offset: start,
          end_offset: end,
        });
        position++;
      }

      start += fragmentSize - overlap;
      if (start >= text.length) break;
    }

    const { data, error } = await this.supabase
      .from('fragments')
      .insert(fragments)
      .select('id, text, position');

    if (error) {
      throw new Error(`Failed to insert fragments: ${error.message}`);
    }

    return data.map((f: { id: string; text: string; position: number }) => ({
      id: f.id,
      text: f.text,
      position: f.position,
    }));
  }

  /**
   * Extrair MIUs de um fragmento
   */
  async extractMius(
    fragmentId: string,
    extractions: MiuExtraction[]
  ): Promise<MiuResult[]> {
    const mius = extractions.map((e) => ({
      id: uuidv4(),
      fragment_id: fragmentId,
      text: e.text,
      interpretation_type: e.interpretationType || null,
      validated: false,
      validation_score: e.confidence || null,
    }));

    const { data, error } = await this.supabase
      .from('mius')
      .insert(mius)
      .select('id, fragment_id, text, interpretation_type, validated');

    if (error) {
      throw new Error(`Failed to insert MIUs: ${error.message}`);
    }

    return data.map((m: { id: string; fragment_id: string; text: string; interpretation_type: InterpretationType | null; validated: boolean }) => ({
      id: m.id,
      fragmentId: m.fragment_id,
      text: m.text,
      interpretationType: m.interpretation_type,
      validated: m.validated,
    }));
  }

  /**
   * Validar uma MIU
   */
  async validateMiu(
    miuId: string,
    validated: boolean,
    score?: number,
    notes?: string
  ): Promise<Miu> {
    const { data, error } = await this.supabase
      .from('mius')
      .update({
        validated,
        validation_score: score || null,
        validation_notes: notes || null,
        validated_at: new Date().toISOString(),
      })
      .eq('id', miuId)
      .select('*')
      .single();

    if (error) {
      throw new Error(`Failed to validate MIU: ${error.message}`);
    }

    return data;
  }

  /**
   * Listar MIUs pendentes de validação
   */
  async listPendingMius(limit = 50): Promise<Miu[]> {
    const { data, error } = await this.supabase
      .from('mius')
      .select('*')
      .eq('validated', false)
      .is('validated_at', null)
      .order('created_at', { ascending: true })
      .limit(limit);

    if (error) {
      throw new Error(`Failed to list pending MIUs: ${error.message}`);
    }

    return data;
  }

  /**
   * Listar MIUs validadas
   */
  async listValidatedMius(limit = 100): Promise<Miu[]> {
    const { data, error } = await this.supabase
      .from('mius')
      .select('*')
      .eq('validated', true)
      .not('validated_at', 'is', null)
      .order('validated_at', { ascending: false })
      .limit(limit);

    if (error) {
      throw new Error(`Failed to list validated MIUs: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter fragmentos de um conteúdo
   */
  async getFragmentsByContent(contentId: string): Promise<Fragment[]> {
    const { data, error } = await this.supabase
      .from('fragments')
      .select('*')
      .eq('content_id', contentId)
      .order('position', { ascending: true });

    if (error) {
      throw new Error(`Failed to get fragments: ${error.message}`);
    }

    return data;
  }

  /**
   * Obter MIUs de um fragmento
   */
  async getMiusByFragment(fragmentId: string): Promise<Miu[]> {
    const { data, error } = await this.supabase
      .from('mius')
      .select('*')
      .eq('fragment_id', fragmentId)
      .order('created_at', { ascending: true });

    if (error) {
      throw new Error(`Failed to get MIUs: ${error.message}`);
    }

    return data;
  }

  /**
   * Processar extração completa de um conteúdo
   */
  async processContent(
    contentId: string,
    miuExtractor: (fragment: string) => Promise<MiuExtraction[]>
  ): Promise<{
    fragments: number;
    mius: number;
    validated: number;
  }> {
    const fragments = await this.fragmentContent({
      contentId,
      fragmentSize: 500,
      overlap: 50,
    });

    let totalMius = 0;
    let totalValidated = 0;

    for (const fragment of fragments) {
      const extractions = await miuExtractor(fragment.text);

      if (extractions.length > 0) {
        const mius = await this.extractMius(fragment.id, extractions);
        totalMius += mius.length;

        for (let i = 0; i < mius.length; i++) {
          if (extractions[i].confidence && extractions[i].confidence! >= 0.8) {
            await this.validateMiu(mius[i].id, true, extractions[i].confidence);
            totalValidated++;
          }
        }
      }
    }

    await this.supabase
      .from('contents')
      .update({ processed: true, processed_at: new Date().toISOString() })
      .eq('id', contentId);

    return {
      fragments: fragments.length,
      mius: totalMius,
      validated: totalValidated,
    };
  }
}

export const extractionService = new ExtractionService();
export default extractionService;