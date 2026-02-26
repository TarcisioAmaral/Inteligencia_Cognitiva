-- ============================================
-- PROJECT_IO - Expand Contents for ETL Phase 1
-- Adds fields needed by new collection agents
-- ============================================

-- Adiciona campo ingestion_method se não existir
ALTER TABLE contents
  ADD COLUMN IF NOT EXISTS ingestion_method TEXT DEFAULT 'scraping'
    CHECK (ingestion_method IN ('api_official', 'scraping', 'manual')),
  ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'raw'
    CHECK (status IN ('raw', 'processing', 'processed', 'failed'));

-- Tabela separada para livros detectados (gestão manual)
CREATE TABLE IF NOT EXISTS books_detected (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  person_id UUID REFERENCES minds(id),
  title TEXT NOT NULL,
  author TEXT,
  year INTEGER,
  publisher TEXT,
  isbn TEXT,
  source TEXT,
  manual_ingestion_needed BOOLEAN DEFAULT TRUE,
  ingested BOOLEAN DEFAULT FALSE,
  content_id UUID REFERENCES contents(id),
  detected_at TIMESTAMPTZ DEFAULT NOW()
);

-- View útil para relatório de coleta
CREATE OR REPLACE VIEW collection_summary AS
  SELECT
    person_id,
    source_type,
    COUNT(*) as total_items,
    SUM(CASE WHEN status = 'processed' THEN 1 ELSE 0 END) as processed,
    MIN(collected_at) as first_collected,
    MAX(collected_at) as last_collected
  FROM contents
  GROUP BY person_id, source_type;
