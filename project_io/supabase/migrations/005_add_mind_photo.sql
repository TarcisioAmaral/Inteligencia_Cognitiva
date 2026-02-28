-- Adicionar coluna photo_url à tabela minds
ALTER TABLE minds ADD COLUMN IF NOT EXISTS photo_url TEXT;

-- Atualizar a view perfil_agregado para incluir photo_url
DROP VIEW IF EXISTS perfil_agregado;
CREATE VIEW perfil_agregado AS
SELECT 
  m.id,
  m.name,
  m.slug,
  m.photo_url,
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
