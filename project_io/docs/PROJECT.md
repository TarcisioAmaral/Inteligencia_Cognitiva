# PROJECT_IO - Sistema de Clonagem Cognitiva e Personalização

## Visão Geral

O **PROJECT_IO** é um sistema avançado de clonagem cognitiva que permite extrair, analisar e replicar padrões mentais de indivíduos através de um pipeline de 6 fases. O sistema utiliza técnicas de ETL, processamento de linguagem natural e inferência psicológica para criar perfis cognitivos personalizados.

### Tese Central: IP Personalização

O sistema segue a tese de **IP Personalização** (Inteligência de Personalização), permitindo:
- Personalização de **educação**
- Personalização do **processo de vendas**
- Criação de **cursos únicos** por indivíduo
- **Vendas personalizadas** baseadas no perfil cognitivo

---

## Arquitetura do Sistema

### Visão Geral das 6 Fases

```
FASE 1 - COLETA: ETL de fontes brutas (podcasts, artigos, tweets) -> contents
FASE 2 - EXTRAÇÃO: InnerLens extrai mius (zero-inference) com validação
FASE 3 - INFERÊNCIA: Motor psicológico infere `mind_drivers` usando `driver_relationships`
FASE 4 - MAPEAMENTO: Drivers -> Componentes via `component_driver_map` -> Scores
FASE 5 - PERFIL: Agregação em `minds` com obsessões e valores
FASE 6 - RECOMENDAÇÃO: Match tools via `tool_driver_affinities` -> Stack personalizado
```

---

## FASE 1 - COLETA

### Objetivo
Capturar e processar dados brutos de múltiplas fontes de conteúdo.

### Fontes de Entrada
| Fonte | Descrição | Formato |
|-------|-----------|---------|
| **Podcasts** | Áudio de entrevistas e discussões | `.mp3`, `.wav` |
| **Artigos** | Textos de blogs e publicações | `.html`, `.md` |
| **Tweets** | Posts e threads do Twitter/X | JSON API |
| **Entrevistas** | Transcrições de entrevistas | `.txt`, `.pdf` |

### Squad ETL - Equipe Especializada

O Squad ETL é composto por analistas especializados em diferentes fontes:

| Analista | Responsabilidade |
|----------|------------------|
| **Analista de Vídeo do YouTube** | Extração de transcrições e metadados |
| **Analista de Medium** | Processamento de artigos e posts |
| **Analista de Livros** | Extração de textos e insights literários |
| **Analista de Raspagem de Blog** | Web scraping de blogs pessoais |
| **Analista de Raspagem de Site de Notícia** | Coleta de notícias e reportagens |
| **Analista de Raspagem do Threads** | Processamento de threads do Instagram |
| **Analista de Raspagem do X** | Coleta de tweets e threads |

### Entidades da Fase 1

#### `contents`
Armazena o conteúdo bruto coletado.

```sql
CREATE TABLE contents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_type TEXT NOT NULL, -- 'podcast', 'article', 'tweet', 'interview'
  source_url TEXT,
  raw_text TEXT NOT NULL,
  metadata JSONB DEFAULT '{}',
  collected_at TIMESTAMPTZ DEFAULT NOW(),
  processed BOOLEAN DEFAULT FALSE
);
```

### Serviço Responsável
- **Localização**: [`src/services/collection/`](src/services/collection/)
- **Fontes**: [`src/services/collection/sources/`](src/services/collection/sources/)

---

## FASE 2 - EXTRAÇÃO

### Objetivo
Extrair **Microunidades Interpretativas Neurais (MIUs)** do conteúdo coletado, com validação de qualidade.

### Processo de Extração Linguística

1. **Fragmentação**: Separação do texto em fragmentos significativos
2. **Identificação de MIUs**: Extração de microunidades interpretativas
3. **Validação**: Verificação de qualidade e relevância
4. **Classificação**: Aprovação ou rejeição das MIUs

### Validação

O sistema valida se cada fragmento possui:
- **Validação de Comportamento**: Evidência de padrão comportamental
- **Validação de Storytelling**: Evidência da narrativa pessoal

### Entidades da Fase 2

#### `fragments`
Fragmentos de texto extraídos do conteúdo.

```sql
CREATE TABLE fragments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  content_id UUID REFERENCES contents(id),
  text TEXT NOT NULL,
  position INTEGER,
  extracted_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `mius`
Microunidades Interpretativas Neurais extraídas.

```sql
CREATE TABLE mius (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  fragment_id UUID REFERENCES fragments(id),
  text TEXT NOT NULL,
  interpretation_type TEXT, -- 'behavior', 'storytelling'
  validated BOOLEAN DEFAULT FALSE,
  validation_score DECIMAL(3,2),
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `mius_ok`
MIUs validadas e aprovadas para processamento.

```sql
CREATE VIEW mius_ok AS
SELECT * FROM mius WHERE validated = TRUE;
```

#### `rejeitados`
MIUs rejeitadas durante a validação.

```sql
CREATE VIEW rejeitados AS
SELECT * FROM mius WHERE validated = FALSE;
```

### Serviço Responsável
- **Localização**: [`src/services/extraction/`](src/services/extraction/)

---

## FASE 3 - INFERÊNCIA

### Objetivo
Utilizar o **Motor de Inferência** para identificar os drivers psicológicos subjacentes às MIUs validadas.

### Motor de Inferência

O motor de inferência reconstrói os frameworks mentais através de:
1. Análise de padrões linguísticos
2. Identificação de drivers motivacionais
3. Mapeamento de relações entre drivers
4. Geração de evidências comportamentais

### Entidades da Fase 3

#### `mind_drivers`
Drivers psicológicos identificados.

```sql
CREATE TABLE mind_drivers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  category TEXT, -- 'motivational', 'cognitive', 'emotional', 'behavioral'
  description TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `driver_relationships`
Relações entre drivers psicológicos.

```sql
CREATE TABLE driver_relationships (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  driver_a_id UUID REFERENCES mind_drivers(id),
  driver_b_id UUID REFERENCES mind_drivers(id),
  relationship_type TEXT, -- 'causes', 'reinforces', 'conflicts', 'moderates'
  strength DECIMAL(3,2),
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `drivers`
Catálogo de drivers disponíveis no sistema.

```sql
CREATE TABLE drivers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  definition TEXT,
  examples TEXT[],
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `miu_driver_evidence`
Evidências que conectam MIUs a drivers.

```sql
CREATE TABLE miu_driver_evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  miu_id UUID REFERENCES mius(id),
  driver_id UUID REFERENCES mind_drivers(id),
  evidence_text TEXT,
  confidence_score DECIMAL(3,2),
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Serviço Responsável
- **Localização**: [`src/services/inference/`](src/services/inference/)

---

## FASE 4 - MAPEAMENTO

### Objetivo
Mapear drivers identificados para componentes de sistema cognitivo, gerando scores quantitativos.

### Processo de Mapeamento

1. **Mapeamento de Sistemas**: Identificação de sistemas cognitivos
2. **Mapeamento de Componentes**: Definição de componentes do sistema
3. **Mapeamento Driver-Componente**: Conexão de drivers a componentes
4. **Cálculo de Scores**: Quantificação da força de cada componente

### Entidades da Fase 4

#### `mapping_systems`
Sistemas de mapeamento disponíveis.

```sql
CREATE TABLE mapping_systems (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  description TEXT,
  methodology TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `system_components`
Componentes dos sistemas cognitivos.

```sql
CREATE TABLE system_components (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mapping_system_id UUID REFERENCES mapping_systems(id),
  name TEXT NOT NULL,
  description TEXT,
  weight DECIMAL(3,2) DEFAULT 1.0,
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `component_driver_map`
Mapeamento entre drivers e componentes.

```sql
CREATE TABLE component_driver_map (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  component_id UUID REFERENCES system_components(id),
  driver_id UUID REFERENCES mind_drivers(id),
  contribution_weight DECIMAL(3,2) DEFAULT 1.0,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(component_id, driver_id)
);
```

#### `mind_system_mapping`
Mapeamento de sistemas para uma mente específica.

```sql
CREATE TABLE mind_system_mapping (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id),
  mapping_system_id UUID REFERENCES mapping_systems(id),
  mapped_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `mind_component_scores`
Scores de componentes para cada mente.

```sql
CREATE TABLE mind_component_scores (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id),
  component_id UUID REFERENCES system_components(id),
  score DECIMAL(5,2) NOT NULL,
  confidence DECIMAL(3,2),
  calculated_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, component_id)
);
```

### Serviço Responsável
- **Localização**: [`src/services/mapping/`](src/services/mapping/)

---

## FASE 5 - PERFIL

### Objetivo
Agregar todos os dados em um perfil cognitivo completo (`minds`).

### Perfil Agregado

O perfil agregado contém:
- **Obsessões**: Temas recorrentes e focos principais
- **Valores**: Princípios e crenças fundamentais
- **Drivers**: Motivações e forças psicológicas
- **Componentes**: Scores de sistemas cognitivos
- **Ferramentas**: Artefatos cognitivos utilizados

### Entidades da Fase 5

#### `minds`
Perfil cognitivo completo de um indivíduo.

```sql
CREATE TABLE minds (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  slug TEXT NOT NULL UNIQUE,
  obsessions TEXT[],
  values JSONB DEFAULT '{}',
  cognitive_profile JSONB DEFAULT '{}',
  metadata JSONB DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `perfil_agregado`
View consolidada do perfil.

```sql
CREATE VIEW perfil_agregado AS
SELECT 
  m.id,
  m.name,
  m.slug,
  m.obsessions,
  m.values,
  json_agg(DISTINCT md.name) as drivers,
  json_agg(DISTINCT mcs) as component_scores
FROM minds m
LEFT JOIN mind_component_scores mcs ON m.id = mcs.mind_id
LEFT JOIN mind_drivers md ON EXISTS (
  SELECT 1 FROM miu_driver_evidence mde
  JOIN mius ON mde.miu_id = mius.id
  JOIN fragments f ON mius.fragment_id = f.id
  JOIN contents c ON f.content_id = c.id
  WHERE mde.driver_id = md.id
)
GROUP BY m.id, m.name, m.slug, m.obsessions, m.values;
```

### Serviço Responsável
- **Localização**: [`src/services/profiling/`](src/services/profiling/)

---

## FASE 6 - RECOMENDAÇÃO

### Objetivo
Recomendar ferramentas e artefatos cognitivos baseados no perfil da mente.

### Match Engine

O motor de recomendação utiliza:
1. **Afinidade Driver-Ferramenta**: Conexão entre drivers e ferramentas
2. **Relações entre Ferramentas**: Compatibilidade e sinergia
3. **Gaps de Desenvolvimento**: Identificação de áreas para crescimento

### Catálogo de Artefatos Cognitivos

O sistema mantém um catálogo de **1000+ artefatos cognitivos**:
- Frameworks mentais
- Heurísticas
- Modelos mentais
- Ferramentas de pensamento

### Entidades da Fase 6

#### `tools`
Catálogo de ferramentas e artefatos cognitivos.

```sql
CREATE TABLE tools (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  category TEXT, -- 'framework', 'heuristic', 'mental_model', 'technique'
  description TEXT,
  source TEXT, -- 'elon_musk', 'naval_ravikant', 'charlie_munger', etc.
  application_domains TEXT[],
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `tool_driver_affinities`
Afinidade entre ferramentas e drivers.

```sql
CREATE TABLE tool_driver_affinities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tool_id UUID REFERENCES tools(id),
  driver_id UUID REFERENCES mind_drivers(id),
  affinity_score DECIMAL(3,2) NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(tool_id, driver_id)
);
```

#### `tools_relations`
Relações entre ferramentas.

```sql
CREATE TABLE tools_relations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tool_a_id UUID REFERENCES tools(id),
  tool_b_id UUID REFERENCES tools(id),
  relation_type TEXT, -- 'complements', 'conflicts', 'prerequisite', 'alternative'
  strength DECIMAL(3,2),
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `recommended_tools`
Ferramentas recomendadas para cada mente.

```sql
CREATE TABLE recommended_tools (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id),
  tool_id UUID REFERENCES tools(id),
  recommendation_score DECIMAL(3,2),
  reason TEXT,
  recommended_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, tool_id)
);
```

#### `development_gaps`
Gaps de desenvolvimento identificados.

```sql
CREATE TABLE development_gaps (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id),
  gap_type TEXT,
  description TEXT,
  severity DECIMAL(3,2),
  suggested_tools UUID[],
  identified_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### `mind_tools`
Ferramentas associadas a cada mente.

```sql
CREATE TABLE mind_tools (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id),
  tool_id UUID REFERENCES tools(id),
  proficiency_level DECIMAL(3,2),
  usage_frequency TEXT, -- 'daily', 'weekly', 'monthly', 'rarely'
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, tool_id)
);
```

### Serviço Responsável
- **Localização**: [`src/services/recommendation/`](src/services/recommendation/)

---

## Diagrama de Fluxo Completo

```
                    FASE 1 - COLETA
                    ===============
                          |
        +-----------------+-----------------+
        |                 |                 |
   [Podcasts]        [Artigos]         [Tweets]
        |                 |                 |
        +--------+--------+--------+--------+
                 |                 |
          [Squad ETL]       [Entrevistas]
                 |
                 v
            [contents]
                 |
                 v
                 |
               FASE 2 - EXTRAÇÃO
               =================
                 |
                 v
         [Extração Linguística]
                 |
                 v
            [fragments]
                 |
                 v
              [mius]
                 |
        +--------+--------+
        |                 |
   [Validação]      [Rejeitados]
        |
        v
     [MIUS OK]
        |
        v
        |
      FASE 3 - INFERÊNCIA
      ====================
        |
        v
    [Motor de Inferência]
        |
        +--------+--------+--------+
        |        |        |        |
        v        v        v        v
   [mind_drivers] [driver_relationships] [miu_driver_evidence] [drivers]
        |
        v
        |
      FASE 4 - MAPEAMENTO
      ====================
        |
        +--------+--------+
        |        |        |
        v        v        v
 [mapping_systems] [system_components] [component_driver_map]
        |        |        |
        +--------+--------+
                 |
                 v
          [Mapeamento]
                 |
        +--------+--------+
        |                 |
  [mind_system_mapping] [mind_component_scores]
        |
        v
        |
      FASE 5 - PERFIL
      ================
        |
        v
    [Perfil Agregado]
        |
        v
       [minds]
        |
        v
        |
      FASE 6 - RECOMENDAÇÃO
      ======================
        |
        +--------+--------+--------+
        |        |        |        |
        v        v        v        v
     [tools] [tool_driver_affinities] [tools_relations]
        |        |        |        |
        +--------+--------+--------+
                 |
                 v
           [Match Engine]
                 |
        +--------+--------+
        |                 |
 [Recommended Tools] [Development Gaps]
        |
        v
     [mind_tools]
```

---

## Estrutura de Diretórios

```
project_io/
|-- src/
|   |-- api/
|   |   |-- middleware/          # Middlewares de autenticação, rate limiting
|   |   |-- routes/              # Endpoints da API REST
|   |-- config/                  # Configurações do sistema
|   |-- lib/
|   |   |-- ai/
|   |   |   |-- prompts/         # Prompts para LLMs
|   |   |-- db/                  # Conexão e utilitários de banco
|   |   |-- utils/               # Funções utilitárias
|   |-- models/                  # Modelos de dados (ORM)
|   |-- services/
|   |   |-- collection/          # FASE 1 - Coleta
|   |   |   |-- sources/         # Implementações por fonte
|   |   |-- extraction/          # FASE 2 - Extração
|   |   |-- inference/           # FASE 3 - Inferência
|   |   |-- mapping/             # FASE 4 - Mapeamento
|   |   |-- profiling/           # FASE 5 - Perfil
|   |   |-- recommendation/      # FASE 6 - Recomendação
|-- supabase/
|   |-- migrations/              # Scripts de migração SQL
|   |-- seeds/                   # Dados iniciais
|   |-- tests/                   # Testes de banco de dados
|-- docs/
|   |-- PROJECT.md               # Este documento
|   |-- inteligencia cognitiva.png
|   |-- Clonagem + Marketing.canvas
|-- .env                         # Variáveis de ambiente
|-- .env.example                 # Exemplo de configuração
```

---

## API Endpoints

### Collection (FASE 1)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/contents` | Criar novo conteúdo |
| `GET` | `/api/v1/contents` | Listar conteúdos |
| `GET` | `/api/v1/contents/:id` | Obter conteúdo específico |
| `DELETE` | `/api/v1/contents/:id` | Deletar conteúdo |
| `POST` | `/api/v1/collect/youtube` | Coletar vídeo do YouTube |
| `POST` | `/api/v1/collect/youtube/batch` | Coletar múltiplos vídeos |
| `GET` | `/api/v1/collect/youtube/search` | Buscar vídeos no YouTube |

### Extraction (FASE 2)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/extract/fragment` | Fragmentar conteúdo |
| `POST` | `/api/v1/extract/mius` | Extrair MIUs de fragmento |
| `POST` | `/api/v1/extract/llm` | Extrair MIUs usando LLM |
| `POST` | `/api/v1/extract/content/:contentId` | Processar conteúdo completo |
| `GET` | `/api/v1/mius/pending` | Listar MIUs pendentes |
| `GET` | `/api/v1/mius/validated` | Listar MIUs validadas |
| `PATCH` | `/api/v1/mius/:id/validate` | Validar MIU |

### Inference (FASE 3)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/infer` | Inferir drivers de MIU |
| `POST` | `/api/v1/infer/llm` | Inferir drivers usando LLM |
| `POST` | `/api/v1/infer/batch` | Inferência em lote |
| `POST` | `/api/v1/pipeline` | Pipeline completo (texto → MIUs → Drivers) |
| `GET` | `/api/v1/drivers` | Listar drivers |
| `GET` | `/api/v1/drivers/:id/relationships` | Obter relações do driver |
| `GET` | `/api/v1/mius/:miuId/evidences` | Obter evidências de MIU |

### Mapping (FASE 4)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/map` | Executar mapeamento |
| `GET` | `/api/v1/systems` | Listar sistemas de mapeamento |
| `GET` | `/api/v1/systems/:systemId/components` | Obter componentes |
| `GET` | `/api/v1/minds/:mindId/scores` | Obter scores de mente |

### Profiling (FASE 5)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/minds` | Criar nova mente |
| `GET` | `/api/v1/minds` | Listar mentes |
| `GET` | `/api/v1/minds/slug/:slug` | Obter mente por slug |
| `GET` | `/api/v1/minds/:id` | Obter mente por ID |
| `GET` | `/api/v1/minds/:id/profile` | Obter perfil agregado |
| `PATCH` | `/api/v1/minds/:id` | Atualizar mente |
| `DELETE` | `/api/v1/minds/:id` | Deletar mente |
| `POST` | `/api/v1/minds/:id/obsessions` | Adicionar obsessão |

### Recommendation (FASE 6)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/recommend/:mindId` | Gerar recomendações |
| `GET` | `/api/v1/tools` | Listar ferramentas |
| `GET` | `/api/v1/tools/slug/:slug` | Obter ferramenta por slug |
| `GET` | `/api/v1/minds/:mindId/tools` | Ferramentas recomendadas |
| `POST` | `/api/v1/minds/:mindId/tools` | Associar ferramenta |
| `GET` | `/api/v1/minds/:mindId/gaps` | Gaps de desenvolvimento |

---

## Casos de Uso

### 1. Clonagem de Mente de Personalidade

```javascript
// Exemplo: Clonar mente do Elon Musk
const mind = await createMind({ name: 'Elon Musk' });

// FASE 1: Coletar conteúdo
await collectContent({ mind_id: mind.id, sources: ['twitter', 'interviews', 'podcasts'] });

// FASE 2-5: Pipeline automático
await runPipeline({ mind_id: mind.id });

// FASE 6: Obter recomendações
const tools = await getRecommendedTools({ mind_id: mind.id });
```

### 2. Análise de Compatibilidade de Sociedade

```javascript
// Analisar compatibilidade entre duas mentes
const compatibility = await analyzeCompatibility({
  mind_a_id: 'bruno_mind_id',
  mind_b_id: 'al_mind_id'
});
// Retorna: análise de drivers complementares, conflitos, gaps
```

### 3. Personalização de Venda

```javascript
// Gerar abordagem de venda personalizada
const salesApproach = await generateSalesApproach({
  mind_id: 'prospect_mind_id',
  product: 'curso_x'
});
// Retorna: argumentos alinhados aos drivers, objeções previstas
```

---

## Tecnologias

| Camada | Tecnologia |
|--------|------------|
| **Runtime** | Node.js / Bun |
| **Framework** | Express / Fastify |
| **Banco de Dados** | Supabase (PostgreSQL) |
| **ORM** | Prisma / Drizzle |
| **AI/LLM** | OpenAI / Anthropic |
| **Vector Store** | pgvector |
| **Cache** | Redis |
| **Queue** | BullMQ |

---

## Roadmap

### v0.1 - MVP ✅
- [x] FASE 1: Coleta de tweets e artigos
- [x] FASE 2: Extração de MIUs
- [x] FASE 3: Motor de inferência básico
- [x] API REST completa
- [x] Integração com YouTube
- [x] Integração com OpenAI para extração/inferência

### v0.2 - Core
- [x] FASE 4: Mapeamento de componentes
- [x] FASE 5: Criação de perfis
- [x] FASE 6: Motor de recomendação
- [ ] Interface CLI

### v0.3 - Recomendação
- [x] Catálogo de ferramentas (seeds iniciais)
- [ ] Catálogo de 1000+ ferramentas
- [ ] Interface web (frontend)

### v1.0 - Produção
- [ ] Interface web completa
- [ ] Autenticação e multi-tenancy
- [ ] Integrações com plataformas externas (X/Twitter, etc)

---

## Contribuição

Ver arquivo [AGENTS.md](AGENTS.md) para diretrizes de desenvolvimento e agentes disponíveis.

---

## Licença

Proprietária - Uso interno BELLION