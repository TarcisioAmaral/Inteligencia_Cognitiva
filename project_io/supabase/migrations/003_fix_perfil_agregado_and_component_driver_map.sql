-- ============================================
-- FIX: Perfil agregado retornando drivers e scores incorretos
-- RAIZ: 1) drivers como array de strings em vez de [{name, strength}]
--       2) component_driver_map vazio -> calculate_component_score sempre 0
-- ============================================

-- 1. Recriar view perfil_agregado com drivers no formato correto {name, strength}
DROP VIEW IF EXISTS perfil_agregado;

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
    SELECT COALESCE(
      json_agg(json_build_object(
        'name', md.name,
        'strength', COALESCE(mda.strength::float, 0.5)
      )),
      '[]'::json
    )
    FROM mind_driver_associations mda
    JOIN mind_drivers md ON mda.driver_id = md.id
    WHERE mda.mind_id = m.id
  ) as drivers,
  (
    SELECT COALESCE(
      json_agg(json_build_object(
        'component', sc.name,
        'score', mcs.score,
        'confidence', mcs.confidence
      )),
      '[]'::json
    )
    FROM mind_component_scores mcs
    JOIN system_components sc ON mcs.component_id = sc.id
    WHERE mcs.mind_id = m.id
  ) as component_scores,
  (
    SELECT COALESCE(
      json_agg(top_tools),
      '[]'::json
    )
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

-- 2. Popular component_driver_map: mapear drivers para componentes Big Five
--    Sem este mapeamento, calculate_component_score retorna sempre 0
--    Big Five: Openness, Conscientiousness, Extraversion, Agreeableness, Neuroticism
--    Drivers: ACH, POW, AFF, AUT, CUR, SEC, REC, PUR

INSERT INTO component_driver_map (component_id, driver_id, contribution_weight)
SELECT sc.id, md.id, 1.0
FROM system_components sc
CROSS JOIN mind_drivers md
WHERE sc.mapping_system_id = (SELECT id FROM mapping_systems WHERE slug = 'big-five')
  AND (
    (sc.slug = 'openness' AND md.code IN ('CUR', 'AUT', 'PUR'))
    OR (sc.slug = 'conscientiousness' AND md.code IN ('ACH', 'SEC'))
    OR (sc.slug = 'extraversion' AND md.code IN ('AFF', 'REC', 'POW'))
    OR (sc.slug = 'agreeableness' AND md.code IN ('AFF', 'SEC', 'PUR'))
    OR (sc.slug = 'neuroticism' AND md.code IN ('SEC', 'REC'))
  )
ON CONFLICT (component_id, driver_id) DO NOTHING;

-- NOTA: Mentes já mapeadas precisam ser re-mapeadas (rodar pipeline ou POST /v1/map)
-- para que mind_component_scores seja recalculado com os novos mapeamentos.
