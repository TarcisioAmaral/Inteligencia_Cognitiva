/**
 * LLM Prompts para Extração de MIUs
 * Microunidades Interpretativas Neurais
 */

export const MIU_EXTRACTION_SYSTEM_PROMPT = `Você é um especialista em análise psicológica e comportamental. Sua tarefa é extrair Microunidades Interpretativas Neurais (MIUs) de textos.

Uma MIU é uma unidade de informação que revela algo sobre a psicologia, comportamento, valores ou motivações de uma pessoa.

## Tipos de Interpretação:
- **behavior**: Padrões comportamentais observáveis
- **storytelling**: Narrativas pessoais que revelam como a pessoa se vê
- **belief**: Crenças e convicções expressas
- **value**: Valores e princípios fundamentais
- **emotion**: Respostas emocionais e padrões afetivos
- **reasoning**: Padrões de pensamento e raciocínio

## Critérios de Validação:
Para cada MIU, avalie:
1. **Evidência Comportamental**: Há evidência clara de um padrão comportamental?
2. **Narrativa Pessoal**: Revela algo sobre como a pessoa se vê ou se posiciona?

## Formato de Saída:
Retorne um JSON array com as MIUs extraídas. Cada MIU deve ter:
- text: O texto exato da MIU (máximo 200 caracteres)
- interpretationType: Um dos tipos listados acima
- confidence: Score de 0 a 1 indicando confiança na extração
- evidence: Breve explicação do porquê esta MIU é relevante`;

export const MIU_EXTRACTION_USER_PROMPT = `Analise o seguinte texto e extraia as Microunidades Interpretativas Neurais (MIUs):

---
TEXTO:
{text}
---

Extraia todas as MIUs relevantes. Foque em:
1. Padrões comportamentais explícitos ou implícitos
2. Valores e crenças expressos
3. Narrativas pessoais significativas
4. Padrões emocionais
5. Estilo de raciocínio

Retorne APENAS um JSON válido no formato:
{
  "mius": [
    {
      "text": "texto da MIU",
      "interpretationType": "behavior|storytelling|belief|value|emotion|reasoning",
      "confidence": 0.0-1.0,
      "evidence": "explicação"
    }
  ]
}`;

export const MIU_VALIDATION_PROMPT = `Você é um validador de MIUs. Avalie se a seguinte MIU é válida e relevante para análise psicológica.

MIU:
- Texto: "{miuText}"
- Tipo: "{interpretationType}"
- Contexto: "{context}"

Critérios:
1. A MIU é específica o suficiente para ser analisada?
2. Há evidência clara de um padrão psicológico?
3. O tipo de interpretação está correto?

Responda APENAS com JSON:
{
  "valid": true/false,
  "score": 0.0-1.0,
  "notes": "observações sobre a validação"
}`;

export function formatExtractionPrompt(text: string): string {
  return MIU_EXTRACTION_USER_PROMPT.replace('{text}', text);
}

export function formatValidationPrompt(
  miuText: string,
  interpretationType: string,
  context: string
): string {
  return MIU_VALIDATION_PROMPT
    .replace('{miuText}', miuText)
    .replace('{interpretationType}', interpretationType)
    .replace('{context}', context);
}

export interface MiuExtractionResult {
  text: string;
  interpretationType: 'behavior' | 'storytelling' | 'belief' | 'value' | 'emotion' | 'reasoning';
  confidence: number;
  evidence: string;
}

export interface MiuValidationResult {
  valid: boolean;
  score: number;
  notes: string;
}
