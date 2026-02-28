# Análise: Gary Vee - Extração de Dados e Gaps de Desenvolvimento

## 1. Arquitetura do Sistema de Extração

### Pipeline Completo (6 Fases)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     PIPELINE DE CLONAGEM COGNITIVA                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  FASE 1: COLETA                                                            │
│  ├── Fontes: YouTube, Web, Podcasts, Twitter, Instagram, LinkedIn        │
│  ├── Scraping via DeepSearch V2 (Python)                                   │
│  └── Armazenamento: tabela `contents`                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│  FASE 2: EXTRAÇÃO                                                          │
│  ├── Fragmentação do conteúdo em pedaços menores (500-1000 chars)          │
│  ├── Armazenamento: tabela `fragments`                                     │
│  └── Extração de MIUs via LLM (GPT-4)                                      │
│      - MIUs = Microunidades Interpretativas Neurais                      │
│      - Tipos: behavior, storytelling, belief, value, emotion, reasoning  │
│      - Armazenamento: tabela `mius`                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  FASE 3: INFERÊNCIA                                                         │
│  ├── Inferência de Drivers Psicológicos via LLM                           │
│  ├── Drivers: Achievement, Power, Affiliation, Autonomy, Curiosity, etc.  │
│  ├── Armazenamento: tabela `mind_drivers`                                   │
│  └── Evidências: tabela `miu_driver_evidence`                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  FASE 4: MAPEAMENTO                                                         │
│  ├── Mapeamento de Drivers para Componentes Cognitivos                    │
│  ├── Sistema: Big Five (Openness, Conscientiousness, Extraversion,         │
│  │            Agreeableness, Neuroticism)                                 │
│  ├── Tabelas: `mapping_systems`, `system_components`, `component_driver_map`│
│  └── Cálculo de scores: função PostgreSQL `calculate_component_score()`   │
├─────────────────────────────────────────────────────────────────────────────┤
│  FASE 5: PERFILAGEM                                                        │
│  ├── Criação do perfil cognitivo agregado                                   │
│  ├── Tabela: `minds` (perfis cognitivos)                                  │
│  └── Scores: tabela `mind_component_scores`                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  FASE 6: RECOMENDAÇÃO                                                      │
│  ├── Identificação de Gaps de Desenvolvimento                              │
│  ├── Lógica: Componentes com score < 50 são gaps                         │
│  │   - score < 20: critical                                               │
│  │   - score < 35: high                                                   │
│  │   - score < 45: medium                                                 │
│  │   - score >= 45: low                                                   │
│  └── Armazenamento: tabela `development_gaps`                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Fontes de Dados Coletados

### Fontes Implementadas (Scraper)

| Fonte | Endpoint | Descrição |
|-------|----------|-----------|
| **YouTube** | `/youtube/transcripts` | Transcrições de vídeos com busca por nome |
| **Web** | `/search/universal` | Busca universal via Bing/DuckDuckGo |
| **Podcasts** | `/collect/podcast/guest` | Buscas em appearing como guest |
| **Twitter/X** | `/twitter/collect` | Posts, replies, retweets |
| **Instagram** | `/collect/instagram` | Bio e captions |
| **LinkedIn** | `/collect/linkedin` | Perfil About e posts |
| **Medium/Substack** | `/collect/medium` | Artigos via RSS |
| **News** | `/collect/news` | Artigos de notícias |

### Dados Extraídos por Fonte

Para cada fonte, o sistema extrai:
- **title**: Título do conteúdo
- **url**: URL de origem
- **raw_text**: Texto completo extraído
- **source_type**: Tipo (podcast, article, video, etc.)
- **metadata**: Metadados adicionais (autor, data, etc.)

---

## 3. Onde os Dados São Armazenados

### Tabelas do Banco de Dados (PostgreSQL/Supabase)

```sql
-- FASE 1: COLETA
contents (
  id UUID PRIMARY KEY,
  source_type content_source_type,  -- podcast, article, tweet, video, etc.
  source_url TEXT,
  title TEXT,
  author TEXT,
  raw_text TEXT,                     -- conteúdo completo extraído
  metadata JSONB,                    -- mind_id, collected_via, etc.
  processed BOOLEAN,                  -- se já foi processado
  processed_at TIMESTAMPTZ
)

-- FASE 2: EXTRAÇÃO
fragments (
  id UUID PRIMARY KEY,
  content_id UUID REFERENCES contents,
  text TEXT,                          -- fragmento do conteúdo
  position INTEGER,
  start_offset INTEGER,
  end_offset INTEGER
)

mius (
  id UUID PRIMARY KEY,
  fragment_id UUID REFERENCES fragments,
  text TEXT,                          -- MIU extraída
  interpretation_type,                -- behavior, storytelling, belief, value, emotion, reasoning
  validated BOOLEAN,
  validation_score DECIMAL(3,2)
)

-- FASE 3: INFERÊNCIA
mind_drivers (
  id UUID PRIMARY KEY,
  name TEXT UNIQUE,                   -- Achievement, Power, Curiosity, etc.
  category driver_category,            -- motivational, cognitive, emotional, etc.
  description TEXT
)

miu_driver_evidence (
  id UUID PRIMARY KEY,
  miu_id UUID REFERENCES mius,
  driver_id UUID REFERENCES mind_drivers,
  evidence_text TEXT,
  confidence_score DECIMAL(3,2)
)

-- FASE 4: MAPEAMENTO
mapping_systems (
  id UUID PRIMARY KEY,
  name TEXT,                          -- 'Big Five Personality'
  slug TEXT
)

system_components (
  id UUID PRIMARY KEY,
  mapping_system_id UUID,
  name TEXT,                          -- Openness, Conscientiousness, etc.
  slug TEXT,
  description TEXT
)

component_driver_map (
  id UUID PRIMARY KEY,
  component_id UUID REFERENCES system_components,
  driver_id UUID REFERENCES mind_drivers,
  contribution_weight DECIMAL(3,2)
)

mind_component_scores (
  id UUID PRIMARY KEY,
  mind_id UUID,
  component_id UUID REFERENCES system_components,
  score DECIMAL(5,2),                 -- 0-100
  confidence DECIMAL(3,2)
)

-- FASE 6: RECOMENDAÇÃO
development_gaps (
  id UUID PRIMARY KEY,
  mind_id UUID,
  gap_type TEXT,                      -- nome do componente
  description TEXT,
  severity gap_severity,              -- low, medium, high, critical
  severity_score DECIMAL(3,2),
  suggested_tools UUID[]
)
```

---

## 4. Análise: Por que os Gaps de Desenvolvimento Estão Ausentes no Gary Vee?

### CAUSA RAIZ IDENTIFICADA

Existem **5 possíveis pontos de falha** no pipeline que podem resultar em gaps ausentes:

#### 🔴 Ponto de Falha 1: Conteúdo Não Coletado
**Verificação:**
```sql
SELECT * FROM contents 
WHERE metadata->>'mind_id' = '<gary-vee-mind-id>'
  AND processed = false;
```
Se não há conteúdo, o pipeline para aqui.

#### 🔴 Ponto de Falha 2: MIUs Não Extraídas
**Verificação:**
```sql
SELECT COUNT(*) FROM mius m
JOIN fragments f ON m.fragment_id = f.id
JOIN contents c ON f.content_id = c.id
WHERE c.metadata->>'mind_id' = '<gary-vee-mind-id>';
```
Se MIUs = 0, o LLM não extraiu nenhuma unidade interpretativa.

#### 🔴 Ponto de Falha 3: Drivers Não Inferidos
**Verificação:**
```sql
SELECT COUNT(*) FROM miu_driver_evidence e
JOIN mius m ON e.miu_id = m.id
JOIN fragments f ON m.fragment_id = f.id
JOIN contents c ON f.content_id = c.id
WHERE c.metadata->>'mind_id' = '<gary-vee-mind-id>';
```
Se não há evidências, a inferência falhou ou MIUs não foram validadas.

#### 🔴 Ponto de Falha 4: Mapeamento Driver → Componente Ausente
**Verificação:**
```sql
SELECT * FROM component_driver_map 
WHERE driver_id IN (
  SELECT id FROM mind_drivers 
  WHERE name IN ('Achievement', 'Power', 'Curiosity', etc.)
);
```
Se não há mapeamentos, os drivers não estão conectados aos componentes do Big Five.

#### 🟢 Ponto de Falha 5: Scores Acima de 50 (Gaps não gerados)
**Verificação:**
```sql
SELECT component_id, score, system_components.name as component_name
FROM mind_component_scores mcs
JOIN system_components sc ON mcs.component_id = sc.id
WHERE mind_id = '<gary-vee-mind-id>'
  AND score >= 50;
```
Se TODOS os scores são >= 50, nenhum gap é gerado (veja lógica abaixo).

---

### Lógica de Geração de Gaps (src/services/recommendation/index.ts:264-327)

```typescript
async identifyGaps(mindId: string): Promise<GapAnalysis[]> {
  // Busca scores de componentes para esta mente
  const { data: scores } = await this.supabase
    .from('mind_component_scores')
    .select(`score, component_id, system_components`)
    .eq('mind_id', mindId);

  const gaps: GapAnalysis[] = [];

  for (const scoreData of scores) {
    const score = scoreData.score;
    const component = scoreData.system_components;

    // *** CRÍTICO: SÓ GERA GAP SE SCORE < 50 ***
    if (score < 50) {
      // ... gera gap
      gaps.push({
        gapType: component?.name || 'Unknown',
        description: component?.description || `Score baixo: ${score.toFixed(1)}`,
        severity,
        suggestedTools: suggestedToolIds,
      });
    }
    // Se score >= 50, NENHUM gap é criado para este componente
  }

  return gaps;  // Retorna array VAZIO se todos os scores >= 50
}
```

---

## 5. Cenários Possíveis para Gary Vee

### Cenário A: Pipeline Incompleto (Mais Provável)
O pipeline de 6 fases não foi executado completamente. Possíveis causas:
- Apenas a Fase 1 (Coleta) foi executada
- Fases 2-6 não foram iniciadas
- API `/pipeline/mind/:mindId` não foi chamada

### Cenário B: Conteúdo Insuficiente
O conteúdo coletado não tinha profundidade suficiente para extrair MIUs relevantes sobre padrões comportamentais, valores ou crenças.

### Cenário C: Falha na Inferência de Drivers
O LLM pode não ter encontrado drivers psychological nos MIUs extraídos.

### Cenário D: Mapeamento Incompleto
O `component_driver_map` pode não ter sido populado corretamente para conectar os drivers inferred aos componentes do Big Five.

### Cenário E: Scores Acima de 50
Gary Vee pode ter scores altos em todos os componentes (alta abertura, alta conscienciosidade, etc.), resultando em zero gaps porque ele "não tem fraquezas" segundo o modelo.

---

## 6. Como Verificar o Estado Atual

### Query 1: Verificar se há conteúdo coletado
```sql
SELECT c.id, c.title, c.source_type, c.processed, c.metadata
FROM contents c
WHERE c.metadata->>'mind_id' = 'gary-vee-uuid'
ORDER BY c.collected_at DESC;
```

### Query 2: Verificar se há MIUs extraídas
```sql
SELECT m.id, m.text, m.interpretation_type, m.validated
FROM mius m
JOIN fragments f ON m.fragment_id = f.id
JOIN contents c ON f.content_id = c.id
WHERE c.metadata->>'mind_id' = 'gary-vee-uuid'
LIMIT 10;
```

### Query 3: Verificar se há drivers inferidos
```sql
SELECT DISTINCT md.name, md.category, e.confidence_score
FROM miu_driver_evidence e
JOIN mius m ON e.miu_id = m.id
JOIN fragments f ON m.fragment_id = f.id
JOIN contents c ON f.content_id = c.id
JOIN mind_drivers md ON e.driver_id = md.id
WHERE c.metadata->>'mind_id' = 'gary-vee-uuid';
```

### Query 4: Verificar component scores
```sql
SELECT sc.name as component, mcs.score
FROM mind_component_scores mcs
JOIN system_components sc ON mcs.component_id = sc.id
WHERE mcs.mind_id = 'gary-vee-uuid'
ORDER BY mcs.score ASC;
```

### Query 5: Verificar gaps identificados
```sql
SELECT gap_type, description, severity
FROM development_gaps
WHERE mind_id = 'gary-vee-uuid'
ORDER BY severity_score DESC;
```

---

## 7. Como Executar o Pipeline Completo

### Endpoint Principal
```
POST /api/v1/pipeline/mind/:mindId
```

### Corpo da Requisição
```json
{
  "maxSearchResults": 50,
  "includeYouTube": true
}
```

### Fases Executadas
1. **Collection**: Coleta conteúdo da web
2. **Extraction**: Fragmenta e extrai MIUs
3. **Inference**: Infere drivers psicológicos
4. **Mapping**: Calcula component scores
5. **Profiling**: Gera perfil agregado
6. **Recommendation**: Identifica gaps e recomenda ferramentas

---

## 8. Conclusão

### Causa Raiz Mais Provável

**O pipeline completo de 6 fases NÃO foi executado para Gary Vee.**

Para que os "Gaps de Desenvolvimento" apareçam, é necessário:
1. ✅ Conteúdo coletado na tabela `contents`
2. ✅ MIUs extraídas na tabela `mius`
3. ✅ Drivers inferidos na tabela `mind_drivers` com evidências em `miu_driver_evidence`
4. ✅ Mapeamentos em `component_driver_map`
5. ✅ Scores calculados em `mind_component_scores`
6. ❌ **Este passo está faltando**: Execução do `/pipeline/mind/:mindId`

### Solução
Executar o pipeline completo via API:
```
POST http://localhost:3210/api/v1/pipeline/mind/{gary-vee-mind-id}
```

Isso irá:
1. Extrair MIUs do conteúdo coletado
2. Inferir drivers psicológicos
3. Mapear drivers para componentes Big Five
4. Calcular scores de componentes
5. **Gerar gaps** para componentes com score < 50
