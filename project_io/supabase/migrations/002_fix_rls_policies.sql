-- ============================================
-- Fix RLS Policies - Permitir operações com service role
-- ============================================

-- Desabilitar RLS para desenvolvimento (service role bypass)
-- Em produção, configurar políticas adequadas com autenticação

-- Remover políticas existentes
DROP POLICY IF EXISTS "Minds públicas são visíveis para todos" ON minds;
DROP POLICY IF EXISTS "Usuários podem gerenciar suas próprias mentes" ON minds;

-- Criar políticas permissivas para desenvolvimento
CREATE POLICY "Allow all operations on minds" ON minds
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on contents" ON contents
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mius" ON mius
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on fragments" ON fragments
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mind_drivers" ON mind_drivers
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on driver_relationships" ON driver_relationships
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on miu_driver_evidence" ON miu_driver_evidence
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mapping_systems" ON mapping_systems
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on system_components" ON system_components
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on component_driver_map" ON component_driver_map
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mind_system_mapping" ON mind_system_mapping
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mind_component_scores" ON mind_component_scores
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mind_driver_associations" ON mind_driver_associations
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on tools" ON tools
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on tool_driver_affinities" ON tool_driver_affinities
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on tools_relations" ON tools_relations
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on recommended_tools" ON recommended_tools
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on development_gaps" ON development_gaps
  FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all operations on mind_tools" ON mind_tools
  FOR ALL USING (true) WITH CHECK (true);

-- Habilitar RLS nas tabelas restantes
ALTER TABLE fragments ENABLE ROW LEVEL SECURITY;
ALTER TABLE mind_drivers ENABLE ROW LEVEL SECURITY;
ALTER TABLE driver_relationships ENABLE ROW LEVEL SECURITY;
ALTER TABLE miu_driver_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE mapping_systems ENABLE ROW LEVEL SECURITY;
ALTER TABLE system_components ENABLE ROW LEVEL SECURITY;
ALTER TABLE component_driver_map ENABLE ROW LEVEL SECURITY;
ALTER TABLE mind_system_mapping ENABLE ROW LEVEL SECURITY;
ALTER TABLE mind_component_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE mind_driver_associations ENABLE ROW LEVEL SECURITY;
ALTER TABLE tools ENABLE ROW LEVEL SECURITY;
ALTER TABLE tool_driver_affinities ENABLE ROW LEVEL SECURITY;
ALTER TABLE tools_relations ENABLE ROW LEVEL SECURITY;
ALTER TABLE recommended_tools ENABLE ROW LEVEL SECURITY;
ALTER TABLE development_gaps ENABLE ROW LEVEL SECURITY;
ALTER TABLE mind_tools ENABLE ROW LEVEL SECURITY;
