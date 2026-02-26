/**
 * LLM Prompts para Inferência de Drivers Psicológicos
 * Motor de Inferência Cognitiva
 */

export const DRIVER_INFERENCE_SYSTEM_PROMPT = `Você é um psicólogo especializado em análise de drivers motivacionais e cognitivos. Sua tarefa é inferir drivers psicológicos a partir de Microunidades Interpretativas Neurais (MIUs).

## Categorias de Drivers:
- **motivational**: Drivers que motivam ação e comportamento (ex: Achievement, Power, Autonomy)
- **cognitive**: Padrões de pensamento e processamento (ex: Curiosity, Analytical Thinking)
- **emotional**: Padrões emocionais e afetivos (ex: Security, Emotional Expression)
- **behavioral**: Padrões de comportamento observáveis (ex: Risk-taking, Persistence)
- **social**: Drivers relacionados a interações sociais (ex: Recognition, Affiliation)
- **existential**: Busca por significado e propósito (ex: Purpose, Legacy)

## Drivers Conhecidos:
- Achievement: Drive para realização e sucesso
- Power: Drive para influência e controle
- Affiliation: Drive para conexões sociais
- Autonomy: Drive para independência e liberdade
- Curiosity: Drive para exploração e aprendizado
- Security: Necessidade de segurança e estabilidade
- Recognition: Drive por reconhecimento e validação
- Purpose: Busca por significado e propósito
- Mastery: Drive para dominar habilidades
- Novelty: Busca por novas experiências
- Order: Necessidade de organização e estrutura
- Altruism: Drive para ajudar outros

## Instruções:
1. Analise cada MIU cuidadosamente
2. Identifique drivers psicológicos subjacentes
3. Atribua um score de confiança baseado na clareza da evidência
4. Explique o raciocínio da inferência

## Formato de Saída:
Retorne um JSON array com os drivers inferidos.`;

export const DRIVER_INFERENCE_USER_PROMPT = `Analise a seguinte MIU e infira os drivers psicológicos subjacentes:

---
MIU:
Texto: "{miuText}"
Tipo de Interpretação: {interpretationType}
Contexto Adicional: {context}
---

Para cada driver identificado, forneça:
1. Nome do driver (use nomes existentes ou crie novos se necessário)
2. Categoria do driver
3. Score de confiança (0-1)
4. Evidência textual que suporta a inferência
5. Raciocínio da inferência

Retorne APENAS um JSON válido no formato:
{
  "drivers": [
    {
      "name": "Nome do Driver",
      "category": "motivational|cognitive|emotional|behavioral|social|existential",
      "confidence": 0.0-1.0,
      "evidence": "trecho específico que evidencia o driver",
      "reasoning": "explicação do porquê este driver está presente"
    }
  ]
}`;

export const DRIVER_RELATION_INFERENCE_PROMPT = `Você é um especialista em psicologia que identifica relações entre drivers motivacionais.

Dados os seguintes drivers identificados em uma pessoa:
{driversList}

Identifique relações entre eles. Tipos de relação:
- **causes**: Um driver causa ou provoca o outro
- **reinforces**: Um driver reforça ou fortalece o outro
- **conflicts**: Drivers que podem entrar em conflito
- **moderates**: Um driver modera o efeito do outro
- **enables**: Um driver possibilita ou facilita o outro
- **inhibits**: Um driver inibe ou dificulta o outro

Retorne APENAS um JSON válido no formato:
{
  "relations": [
    {
      "driverA": "Nome do primeiro driver",
      "driverB": "Nome do segundo driver",
      "relationType": "causes|reinforces|conflicts|moderates|enables|inhibits",
      "strength": 0.0-1.0,
      "description": "explicação da relação"
    }
  ]
}`;

export const BATCH_INFERENCE_PROMPT = `Analise as seguintes MIUs de uma mesma pessoa e infira os drivers psicológicos:

---
MIUs:
{miusList}
---

Considere o contexto geral e padrões recorrentes. Identifique:
1. Drivers principais (mais evidentes)
2. Drivers secundários (menos evidentes mas presentes)
3. Possíveis conflitos entre drivers

Retorne APENAS um JSON válido no formato:
{
  "primaryDrivers": [
    {
      "name": "Nome do Driver",
      "category": "categoria",
      "confidence": 0.0-1.0,
      "evidence": "evidência",
      "reasoning": "raciocínio"
    }
  ],
  "secondaryDrivers": [...],
  "conflicts": [
    {
      "driverA": "nome",
      "driverB": "nome",
      "description": "descrição do conflito"
    }
  ]
}`;

export function formatDriverInferencePrompt(
  miuText: string,
  interpretationType: string,
  context: string = 'Nenhum contexto adicional'
): string {
  return DRIVER_INFERENCE_USER_PROMPT
    .replace('{miuText}', miuText)
    .replace('{interpretationType}', interpretationType)
    .replace('{context}', context);
}

export function formatDriverRelationPrompt(drivers: string[]): string {
  return DRIVER_RELATION_INFERENCE_PROMPT.replace(
    '{driversList}',
    drivers.map((d, i) => `${i + 1}. ${d}`).join('\n')
  );
}

export function formatBatchInferencePrompt(mius: Array<{ text: string; type: string }>): string {
  const miusList = mius
    .map((m, i) => `${i + 1}. [${m.type}] ${m.text}`)
    .join('\n');
  
  return BATCH_INFERENCE_PROMPT.replace('{miusList}', miusList);
}

export interface InferredDriver {
  name: string;
  category: 'motivational' | 'cognitive' | 'emotional' | 'behavioral' | 'social' | 'existential';
  confidence: number;
  evidence: string;
  reasoning: string;
}

export interface DriverRelation {
  driverA: string;
  driverB: string;
  relationType: 'causes' | 'reinforces' | 'conflicts' | 'moderates' | 'enables' | 'inhibits';
  strength: number;
  description: string;
}

export interface BatchInferenceResult {
  primaryDrivers: InferredDriver[];
  secondaryDrivers: InferredDriver[];
  conflicts: Array<{
    driverA: string;
    driverB: string;
    description: string;
  }>;
}
