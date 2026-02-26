-- ============================================
-- PROJECT_IO - Schema de Banco de Dados
-- Sistema de Clonagem Cognitiva e Personalização
-- ============================================

-- Habilitar extensões necessárias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ============================================
-- FASE 1 - COLETA
-- ============================================

-- Tipos de fonte de conteúdo
CREATE TYPE content_source_type AS ENUM (
  'podcast',
  'article', 
  'tweet',
  'interview',
  'book',
  'blog',
  'news',
  'thread',
  'video'
);

-- Conteúdos coletados
CREATE TABLE contents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  source_type content_source_type NOT NULL,
  source_url TEXT,
  title TEXT,
  author TEXT,
  raw_text TEXT NOT NULL,
  metadata JSONB DEFAULT '{}',
  collected_at TIMESTAMPTZ DEFAULT NOW(),
  processed BOOLEAN DEFAULT FALSE,
  processed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para contents
CREATE INDEX idx_contents_source_type ON contents(source_type);
CREATE INDEX idx_contents_processed ON contents(processed);
CREATE INDEX idx_contents_collected_at ON contents(collected_at DESC);

-- ============================================
-- FASE 2 - EXTRAÇÃO
-- ============================================

-- Fragmentos extraídos
CREATE TABLE fragments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  content_id UUID REFERENCES contents(id) ON DELETE CASCADE,
  text TEXT NOT NULL,
  position INTEGER,
  start_offset INTEGER,
  end_offset INTEGER,
  extracted_at TIMESTAMPTZ DEFAULT NOW(),
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para fragments
CREATE INDEX idx_fragments_content_id ON fragments(content_id);
CREATE INDEX idx_fragments_position ON fragments(position);

-- Tipos de interpretação
CREATE TYPE interpretation_type AS ENUM (
  'behavior',
  'storytelling',
  'belief',
  'value',
  'emotion',
  'reasoning'
);

-- Microunidades Interpretativas Neurais (MIUs)
CREATE TABLE mius (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  fragment_id UUID REFERENCES fragments(id) ON DELETE CASCADE,
  text TEXT NOT NULL,
  interpretation_type interpretation_type,
  validated BOOLEAN DEFAULT FALSE,
  validation_score DECIMAL(3,2),
  validation_notes TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  validated_at TIMESTAMPTZ
);

-- Índices para mius
CREATE INDEX idx_mius_fragment_id ON mius(fragment_id);
CREATE INDEX idx_mius_validated ON mius(validated);
CREATE INDEX idx_mius_interpretation_type ON mius(interpretation_type);

-- Views para MIUs validadas e rejeitadas
CREATE VIEW mius_ok AS
SELECT 
  m.*,
  f.text as fragment_text,
  c.source_type,
  c.author
FROM mius m
JOIN fragments f ON m.fragment_id = f.id
JOIN contents c ON f.content_id = c.id
WHERE m.validated = TRUE;

CREATE VIEW mius_rejected AS
SELECT 
  m.*,
  f.text as fragment_text,
  c.source_type,
  c.author
FROM mius m
JOIN fragments f ON m.fragment_id = f.id
JOIN contents c ON f.content_id = c.id
WHERE m.validated = FALSE;

-- ============================================
-- FASE 3 - INFERÊNCIA
-- ============================================

-- Categorias de drivers
CREATE TYPE driver_category AS ENUM (
  'motivational',
  'cognitive',
  'emotional',
  'behavioral',
  'social',
  'existential'
);

-- Drivers psicológicos identificados
CREATE TABLE mind_drivers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  code TEXT UNIQUE,
  category driver_category,
  description TEXT,
  definition TEXT,
  examples TEXT[],
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para mind_drivers
CREATE INDEX idx_mind_drivers_category ON mind_drivers(category);
CREATE INDEX idx_mind_drivers_name ON mind_drivers(name);

-- Tipos de relação entre drivers
CREATE TYPE driver_relation_type AS ENUM (
  'causes',
  'reinforces',
  'conflicts',
  'moderates',
  'enables',
  'inhibits'
);

-- Relações entre drivers
CREATE TABLE driver_relationships (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  driver_a_id UUID REFERENCES mind_drivers(id) ON DELETE CASCADE,
  driver_b_id UUID REFERENCES mind_drivers(id) ON DELETE CASCADE,
  relationship_type driver_relation_type NOT NULL,
  strength DECIMAL(3,2) DEFAULT 0.5,
  description TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(driver_a_id, driver_b_id, relationship_type)
);

-- Índices para driver_relationships
CREATE INDEX idx_driver_rel_a ON driver_relationships(driver_a_id);
CREATE INDEX idx_driver_rel_b ON driver_relationships(driver_b_id);

-- Evidências que conectam MIUs a drivers
CREATE TABLE miu_driver_evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  miu_id UUID REFERENCES mius(id) ON DELETE CASCADE,
  driver_id UUID REFERENCES mind_drivers(id) ON DELETE CASCADE,
  evidence_text TEXT,
  confidence_score DECIMAL(3,2) DEFAULT 0.5,
  inference_reasoning TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(miu_id, driver_id)
);

-- Índices para miu_driver_evidence
CREATE INDEX idx_miu_evidence_miu ON miu_driver_evidence(miu_id);
CREATE INDEX idx_miu_evidence_driver ON miu_driver_evidence(driver_id);

-- ============================================
-- FASE 4 - MAPEAMENTO
-- ============================================

-- Sistemas de mapeamento cognitivo
CREATE TABLE mapping_systems (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  slug TEXT UNIQUE,
  description TEXT,
  methodology TEXT,
  version TEXT DEFAULT '1.0',
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Componentes dos sistemas cognitivos
CREATE TABLE system_components (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mapping_system_id UUID REFERENCES mapping_systems(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  slug TEXT,
  description TEXT,
  weight DECIMAL(3,2) DEFAULT 1.0,
  category TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mapping_system_id, slug)
);

-- Índices para system_components
CREATE INDEX idx_components_system ON system_components(mapping_system_id);

-- Mapeamento entre drivers e componentes
CREATE TABLE component_driver_map (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  component_id UUID REFERENCES system_components(id) ON DELETE CASCADE,
  driver_id UUID REFERENCES mind_drivers(id) ON DELETE CASCADE,
  contribution_weight DECIMAL(3,2) DEFAULT 1.0,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(component_id, driver_id)
);

-- Índices para component_driver_map
CREATE INDEX idx_cdm_component ON component_driver_map(component_id);
CREATE INDEX idx_cdm_driver ON component_driver_map(driver_id);

-- ============================================
-- FASE 5 - PERFIL
-- ============================================

-- Perfis cognitivos (Mentes)
CREATE TABLE minds (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  slug TEXT NOT NULL UNIQUE,
  description TEXT,
  obsessions TEXT[] DEFAULT '{}',
  values JSONB DEFAULT '{}',
  cognitive_profile JSONB DEFAULT '{}',
  metadata JSONB DEFAULT '{}',
  is_public BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para minds
CREATE INDEX idx_minds_slug ON minds(slug);
CREATE INDEX idx_minds_name ON minds(name);
CREATE INDEX idx_minds_is_public ON minds(is_public);

-- Mapeamento de sistemas para mentes
CREATE TABLE mind_system_mapping (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id) ON DELETE CASCADE,
  mapping_system_id UUID REFERENCES mapping_systems(id) ON DELETE CASCADE,
  mapped_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, mapping_system_id)
);

-- Scores de componentes para cada mente
CREATE TABLE mind_component_scores (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id) ON DELETE CASCADE,
  component_id UUID REFERENCES system_components(id) ON DELETE CASCADE,
  score DECIMAL(5,2) NOT NULL,
  confidence DECIMAL(3,2) DEFAULT 0.5,
  calculated_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, component_id)
);

-- Índices para mind_component_scores
CREATE INDEX idx_mcs_mind ON mind_component_scores(mind_id);
CREATE INDEX idx_mcs_component ON mind_component_scores(component_id);

-- Drivers associados a cada mente
CREATE TABLE mind_driver_associations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id) ON DELETE CASCADE,
  driver_id UUID REFERENCES mind_drivers(id) ON DELETE CASCADE,
  strength DECIMAL(3,2) DEFAULT 0.5,
  evidence_count INTEGER DEFAULT 0,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, driver_id)
);

-- Índices para mind_driver_associations
CREATE INDEX idx_mda_mind ON mind_driver_associations(mind_id);
CREATE INDEX idx_mda_driver ON mind_driver_associations(driver_id);

-- ============================================
-- FASE 6 - RECOMENDAÇÃO
-- ============================================

-- Categorias de ferramentas
CREATE TYPE tool_category AS ENUM (
  'framework',
  'heuristic',
  'mental_model',
  'technique',
  'principle',
  'methodology'
);

-- Catálogo de ferramentas e artefatos cognitivos
CREATE TABLE tools (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  slug TEXT UNIQUE,
  category tool_category,
  description TEXT,
  source TEXT,
  source_url TEXT,
  application_domains TEXT[],
  prerequisites UUID[],
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para tools
CREATE INDEX idx_tools_category ON tools(category);
CREATE INDEX idx_tools_slug ON tools(slug);

-- Afinidade entre ferramentas e drivers
CREATE TABLE tool_driver_affinities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tool_id UUID REFERENCES tools(id) ON DELETE CASCADE,
  driver_id UUID REFERENCES mind_drivers(id) ON DELETE CASCADE,
  affinity_score DECIMAL(3,2) NOT NULL DEFAULT 0.5,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(tool_id, driver_id)
);

-- Índices para tool_driver_affinities
CREATE INDEX idx_tda_tool ON tool_driver_affinities(tool_id);
CREATE INDEX idx_tda_driver ON tool_driver_affinities(driver_id);

-- Tipos de relação entre ferramentas
CREATE TYPE tool_relation_type AS ENUM (
  'complements',
  'conflicts',
  'prerequisite',
  'alternative',
  'enhances',
  'replaces'
);

-- Relações entre ferramentas
CREATE TABLE tools_relations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tool_a_id UUID REFERENCES tools(id) ON DELETE CASCADE,
  tool_b_id UUID REFERENCES tools(id) ON DELETE CASCADE,
  relation_type tool_relation_type NOT NULL,
  strength DECIMAL(3,2) DEFAULT 0.5,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(tool_a_id, tool_b_id, relation_type)
);

-- Ferramentas recomendadas para cada mente
CREATE TABLE recommended_tools (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id) ON DELETE CASCADE,
  tool_id UUID REFERENCES tools(id) ON DELETE CASCADE,
  recommendation_score DECIMAL(3,2) DEFAULT 0.5,
  reason TEXT,
  priority INTEGER DEFAULT 0,
  recommended_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, tool_id)
);

-- Índices para recommended_tools
CREATE INDEX idx_rec_tools_mind ON recommended_tools(mind_id);
CREATE INDEX idx_rec_tools_score ON recommended_tools(recommendation_score DESC);

-- Gaps de desenvolvimento identificados
CREATE TYPE gap_severity AS ENUM (
  'low',
  'medium',
  'high',
  'critical'
);

CREATE TABLE development_gaps (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id) ON DELETE CASCADE,
  gap_type TEXT NOT NULL,
  description TEXT,
  severity gap_severity DEFAULT 'medium',
  severity_score DECIMAL(3,2) DEFAULT 0.5,
  suggested_tools UUID[],
  identified_at TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para development_gaps
CREATE INDEX idx_gaps_mind ON development_gaps(mind_id);
CREATE INDEX idx_gaps_severity ON development_gaps(severity);

-- Ferramentas associadas a cada mente
CREATE TYPE usage_frequency AS ENUM (
  'daily',
  'weekly',
  'monthly',
  'rarely',
  'never'
);

CREATE TABLE mind_tools (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mind_id UUID REFERENCES minds(id) ON DELETE CASCADE,
  tool_id UUID REFERENCES tools(id) ON DELETE CASCADE,
  proficiency_level DECIMAL(3,2) DEFAULT 0.5,
  usage_frequency usage_frequency DEFAULT 'rarely',
  first_used_at TIMESTAMPTZ,
  last_used_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(mind_id, tool_id)
);

-- Índices para mind_tools
CREATE INDEX idx_mind_tools_mind ON mind_tools(mind_id);
CREATE INDEX idx_mind_tools_tool ON mind_tools(tool_id);

-- ============================================
-- VIEWS ÚTEIS
-- ============================================

-- Perfil agregado completo
CREATE VIEW perfil_agregado AS
SELECT 
  m.id,
  m.name,
  m.slug,
  m.obsessions,
  m.values,
  m.cognitive_profile,
  m.metadata,
  (
    SELECT json_agg(DISTINCT md.name)
    FROM mind_driver_associations mda
    JOIN mind_drivers md ON mda.driver_id = md.id
    WHERE mda.mind_id = m.id
  ) as drivers,
  (
    SELECT json_agg(json_build_object(
      'component', sc.name,
      'score', mcs.score,
      'confidence', mcs.confidence
    ))
    FROM mind_component_scores mcs
    JOIN system_components sc ON mcs.component_id = sc.id
    WHERE mcs.mind_id = m.id
  ) as component_scores,
  (
    SELECT json_agg(top_tools)
    FROM (
      SELECT json_build_object(
        'tool', t.name,
        'score', rt.recommendation_score,
        'reason', rt.reason
      ) as top_tools
      FROM recommended_tools rt
      JOIN tools t ON rt.tool_id = t.id
      WHERE rt.mind_id = m.id
      ORDER BY rt.recommendation_score DESC
      LIMIT 10
    ) sub
  ) as top_tools
FROM minds m;

-- ============================================
-- FUNÇÕES E TRIGGERS
-- ============================================

-- Função para atualizar updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers para updated_at
CREATE TRIGGER update_contents_updated_at
  BEFORE UPDATE ON contents
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_minds_updated_at
  BEFORE UPDATE ON minds
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Função para marcar conteúdo como processado
CREATE OR REPLACE FUNCTION mark_content_processed(content_uuid UUID)
RETURNS void AS $$
BEGIN
  UPDATE contents 
  SET processed = TRUE, processed_at = NOW()
  WHERE id = content_uuid;
END;
$$ LANGUAGE plpgsql;

-- Função para calcular score de componente
CREATE OR REPLACE FUNCTION calculate_component_score(p_mind_id UUID, p_component_id UUID)
RETURNS DECIMAL(5,2) AS $$
DECLARE
  v_score DECIMAL(5,2);
BEGIN
  SELECT COALESCE(
    SUM(cdm.contribution_weight * mda.strength) / 
    NULLIF(SUM(cdm.contribution_weight), 0),
    0
  ) INTO v_score
  FROM component_driver_map cdm
  JOIN mind_driver_associations mda ON cdm.driver_id = mda.driver_id
  WHERE cdm.component_id = p_component_id
    AND mda.mind_id = p_mind_id;
    
  RETURN v_score * 100;
END;
$$ LANGUAGE plpgsql;

-- ============================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================

-- Habilitar RLS em todas as tabelas principais
ALTER TABLE minds ENABLE ROW LEVEL SECURITY;
ALTER TABLE contents ENABLE ROW LEVEL SECURITY;
ALTER TABLE mius ENABLE ROW LEVEL SECURITY;

-- Políticas para minds (exemplo - ajustar conforme necessidade)
CREATE POLICY "Minds públicas são visíveis para todos" ON minds
  FOR SELECT USING (is_public = TRUE);

CREATE POLICY "Usuários podem gerenciar suas próprias mentes" ON minds
  FOR ALL USING (auth.uid()::text = metadata->>'owner_id');

-- ============================================
-- DADOS INICIAIS (SEEDS)
-- ============================================

-- Inserir sistema de mapeamento padrão
INSERT INTO mapping_systems (name, slug, description, methodology) VALUES
('Big Five Personality', 'big-five', 'Modelo dos Cinco Grandes Fatores de Personalidade', 'Análise baseada em OCEAN: Openness, Conscientiousness, Extraversion, Agreeableness, Neuroticism'),
('Cognitive Functions', 'cognitive-functions', 'Sistema de funções cognitivas Junguianas', 'Análise baseada nas 8 funções cognitivas de Carl Jung'),
('Values & Drivers', 'values-drivers', 'Sistema de valores e drivers motivacionais', 'Mapeamento de valores fundamentais e drivers motivacionais');

-- Inserir componentes para Big Five
INSERT INTO system_components (mapping_system_id, name, slug, description, weight) VALUES
((SELECT id FROM mapping_systems WHERE slug = 'big-five'), 'Openness', 'openness', 'Abertura a novas experiências', 1.0),
((SELECT id FROM mapping_systems WHERE slug = 'big-five'), 'Conscientiousness', 'conscientiousness', 'Conscienciosidade e organização', 1.0),
((SELECT id FROM mapping_systems WHERE slug = 'big-five'), 'Extraversion', 'extraversion', 'Extroversão e sociabilidade', 1.0),
((SELECT id FROM mapping_systems WHERE slug = 'big-five'), 'Agreeableness', 'agreeableness', 'Amabilidade e cooperação', 1.0),
((SELECT id FROM mapping_systems WHERE slug = 'big-five'), 'Neuroticism', 'neuroticism', 'Neuroticismo e estabilidade emocional', 1.0);

-- Inserir alguns drivers psicológicos comuns
INSERT INTO mind_drivers (name, code, category, description) VALUES
('Achievement', 'ACH', 'motivational', 'Drive para realização e sucesso'),
('Power', 'POW', 'motivational', 'Drive para influência e controle'),
('Affiliation', 'AFF', 'motivational', 'Drive para conexões sociais'),
('Autonomy', 'AUT', 'motivational', 'Drive para independência e liberdade'),
('Curiosity', 'CUR', 'cognitive', 'Drive para exploração e aprendizado'),
('Security', 'SEC', 'emotional', 'Necessidade de segurança e estabilidade'),
('Recognition', 'REC', 'social', 'Drive por reconhecimento e validação'),
('Purpose', 'PUR', 'existential', 'Busca por significado e propósito');

-- Inserir algumas ferramentas cognitivas
INSERT INTO tools (name, slug, category, description, source) VALUES
('First Principles Thinking', 'first-principles', 'mental_model', 'Decompor problemas em verdades fundamentais', 'Aristotle/Elon Musk'),
('Inversion', 'inversion', 'mental_model', 'Pensar ao contrário para encontrar soluções', 'Charlie Munger'),
('Circle of Competence', 'circle-competence', 'framework', 'Conhecer os limites do seu conhecimento', 'Warren Buffett'),
('Pareto Principle', 'pareto', 'heuristic', '80% dos resultados vêm de 20% das causas', 'Vilfredo Pareto'),
('Occams Razor', 'occams-razor', 'principle', 'A explicação mais simples é geralmente a correta', 'William of Ockham'),
('Second-Order Thinking', 'second-order', 'mental_model', 'Considerar consequências das consequências', 'Howard Marks'),
('Regret Minimization', 'regret-minimization', 'framework', 'Projetar-se no futuro para minimizar arrependimentos', 'Jeff Bezos'),
('Lollapalooza Effect', 'lollapalooza', 'mental_model', 'Combinação de forças criando resultado exponencial', 'Charlie Munger');
