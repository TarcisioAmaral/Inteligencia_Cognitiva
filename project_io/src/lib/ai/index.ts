/**
 * LLM Service - Integração com OpenAI
 * Serviço para chamadas de LLM para extração e inferência
 */

import OpenAI from 'openai';
import {
  MIU_EXTRACTION_SYSTEM_PROMPT,
  MIU_EXTRACTION_USER_PROMPT,
  MiuExtractionResult,
} from './prompts/extraction.js';
import {
  DRIVER_INFERENCE_SYSTEM_PROMPT,
  DRIVER_INFERENCE_USER_PROMPT,
  DRIVER_RELATION_INFERENCE_PROMPT,
  InferredDriver,
  DriverRelation,
  BatchInferenceResult,
} from './prompts/inference.js';

export interface LLMServiceOptions {
  apiKey?: string;
  model?: string;
  maxTokens?: number;
  temperature?: number;
}

/**
 * Serviço de LLM usando OpenAI
 */
export class LLMService {
  private openai: OpenAI;
  private model: string;
  private maxTokens: number;
  private temperature: number;

  constructor(options: LLMServiceOptions = {}) {
    const apiKey = options.apiKey || process.env.OPENAI_API_KEY;
    
    if (!apiKey) {
      throw new Error('OPENAI_API_KEY not found in environment variables');
    }

    this.openai = new OpenAI({ apiKey });
    this.model = options.model || 'gpt-4o-mini';
    this.maxTokens = options.maxTokens || 2000;
    this.temperature = options.temperature || 0.3;
  }

  /**
   * Faz uma chamada genérica ao LLM
   */
  async chat(
    systemPrompt: string,
    userPrompt: string,
    options?: { temperature?: number; maxTokens?: number }
  ): Promise<string> {
    const response = await this.openai.chat.completions.create({
      model: this.model,
      messages: [
        { role: 'system', content: systemPrompt },
        { role: 'user', content: userPrompt },
      ],
      temperature: options?.temperature ?? this.temperature,
      max_tokens: options?.maxTokens ?? this.maxTokens,
    });

    return response.choices[0]?.message?.content || '';
  }

  /**
   * Faz uma chamada ao LLM esperando resposta JSON
   */
  async chatJSON<T>(
    systemPrompt: string,
    userPrompt: string,
    options?: { temperature?: number; maxTokens?: number }
  ): Promise<T> {
    const response = await this.openai.chat.completions.create({
      model: this.model,
      messages: [
        { role: 'system', content: systemPrompt },
        { role: 'user', content: userPrompt },
      ],
      temperature: options?.temperature ?? this.temperature,
      max_tokens: options?.maxTokens ?? this.maxTokens,
      response_format: { type: 'json_object' },
    });

    const content = response.choices[0]?.message?.content || '{}';
    
    try {
      return JSON.parse(content) as T;
    } catch {
      console.error('Failed to parse LLM response as JSON:', content);
      throw new Error('Failed to parse LLM response as JSON');
    }
  }

  /**
   * Extrai MIUs de um texto
   */
  async extractMius(text: string): Promise<MiuExtractionResult[]> {
    const userPrompt = MIU_EXTRACTION_USER_PROMPT.replace('{text}', text);
    
    const result = await this.chatJSON<any>(
      MIU_EXTRACTION_SYSTEM_PROMPT,
      userPrompt,
      { temperature: 0.2 }
    );

    const mius = Array.isArray(result) ? result : (result.mius || []);
    
    // Normalizar campos (aceitar snake_case ou camelCase do LLM)
    return mius.map((m: any) => ({
      text: m.text,
      interpretationType: m.interpretationType || m.interpretation_type,
      confidence: m.confidence,
      evidence: m.evidence
    }));
  }

  /**
   * Infere drivers de uma MIU
   */
  async inferDrivers(
    miuText: string,
    interpretationType: string,
    context?: string
  ): Promise<InferredDriver[]> {
    const userPrompt = DRIVER_INFERENCE_USER_PROMPT
      .replace('{miuText}', miuText)
      .replace('{interpretationType}', interpretationType)
      .replace('{context}', context || 'Nenhum contexto adicional');

    const result = await this.chatJSON<any>(
      DRIVER_INFERENCE_SYSTEM_PROMPT,
      userPrompt,
      { temperature: 0.3 }
    );

    const drivers = Array.isArray(result) ? result : (result.drivers || []);
    
    // Normalizar campos
    return drivers.map((d: any) => ({
      name: d.name,
      category: d.category,
      confidence: d.confidence,
      evidence: d.evidence,
      reasoning: d.reasoning
    }));
  }

  /**
   * Infere relações entre drivers
   */
  async inferDriverRelations(drivers: string[]): Promise<DriverRelation[]> {
    const driversList = drivers.map((d, i) => `${i + 1}. ${d}`).join('\n');
    const userPrompt = DRIVER_RELATION_INFERENCE_PROMPT.replace('{driversList}', driversList);

    const result = await this.chatJSON<any>(
      DRIVER_INFERENCE_SYSTEM_PROMPT,
      userPrompt,
      { temperature: 0.3 }
    );

    if (Array.isArray(result)) return result;
    return result.relations || [];
  }

  /**
   * Análise em lote de MIUs
   */
  async batchInference(
    mius: Array<{ text: string; type: string }>
  ): Promise<BatchInferenceResult> {
    const miusList = mius
      .map((m, i) => `${i + 1}. [${m.type}] ${m.text}`)
      .join('\n');

    const userPrompt = `Analise as seguintes MIUs de uma mesma pessoa:

${miusList}

Identifique drivers principais, secundários e conflitos.`;

    const result = await this.chatJSON<BatchInferenceResult>(
      DRIVER_INFERENCE_SYSTEM_PROMPT,
      userPrompt,
      { temperature: 0.3, maxTokens: 3000 }
    );

    return result;
  }

  /**
   * Processa um texto completo: extração + inferência
   */
  async processText(text: string): Promise<{
    mius: MiuExtractionResult[];
    drivers: InferredDriver[];
  }> {
    // Extrai MIUs
    const mius = await this.extractMius(text);

    // Se não há MIUs, retorna vazio
    if (mius.length === 0) {
      return { mius: [], drivers: [] };
    }

    // Infere drivers das MIUs
    const allDrivers: InferredDriver[] = [];

    for (const miu of mius) {
      const drivers = await this.inferDrivers(
        miu.text,
        miu.interpretationType,
        miu.evidence
      );
      allDrivers.push(...drivers);
    }

    // Remove duplicatas, mantendo o de maior confiança
    const uniqueDrivers = new Map<string, InferredDriver>();
    for (const driver of allDrivers) {
      const existing = uniqueDrivers.get(driver.name);
      if (!existing || driver.confidence > existing.confidence) {
        uniqueDrivers.set(driver.name, driver);
      }
    }

    return {
      mius,
      drivers: Array.from(uniqueDrivers.values()),
    };
  }
}

// Singleton instance
let llmServiceInstance: LLMService | null = null;

export function getLLMService(options?: LLMServiceOptions): LLMService {
  if (!llmServiceInstance) {
    llmServiceInstance = new LLMService(options);
  }
  return llmServiceInstance;
}

export function createLLMService(options?: LLMServiceOptions): LLMService {
  return new LLMService(options);
}

export default LLMService;
