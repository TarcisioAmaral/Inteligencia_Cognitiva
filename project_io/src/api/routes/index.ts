/**
 * API Routes - Todos os endpoints do sistema
 */

import { Router, Request, Response } from 'express';
import { collectionService } from '../../services/collection/index.js';
import { extractionService } from '../../services/extraction/index.js';
import { inferenceService } from '../../services/inference/index.js';
import { mappingService } from '../../services/mapping/index.js';
import { profilingService } from '../../services/profiling/index.js';
import { recommendationService } from '../../services/recommendation/index.js';
import { createYouTubeCollector } from '../../services/collection/sources/youtube.js';
import { getLLMService } from '../../lib/ai/index.js';

// Router principal
export const apiRouter = Router();

// ============================================
// HEALTH CHECK
// ============================================

apiRouter.get('/health', (_req: Request, res: Response) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// ============================================
// STATS ENDPOINT
// ============================================

apiRouter.get('/stats', async (_req: Request, res: Response) => {
  try {
    const supabase = collectionService['supabase'];

    // Get counts from all tables
    const [contentsResult, miusResult, driversResult, mindsResult] = await Promise.all([
      supabase.from('contents').select('id', { count: 'exact', head: true }),
      supabase.from('mius').select('id', { count: 'exact', head: true }),
      supabase.from('mind_drivers').select('id', { count: 'exact', head: true }),
      supabase.from('minds').select('id', { count: 'exact', head: true }),
    ]);

    res.json({
      contents: contentsResult.count || 0,
      mius: miusResult.count || 0,
      drivers: driversResult.count || 0,
      minds: mindsResult.count || 0,
    });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// ============================================
// FASE 1 - COLLECTION ROUTES
// ============================================

const collectionRouter = Router();

// Criar conteúdo
collectionRouter.post('/contents', async (req: Request, res: Response) => {
  try {
    const { rawText, sourceType, sourceUrl, title, author, metadata } = req.body;

    if (!rawText || !sourceType) {
      return res.status(400).json({ error: 'rawText and sourceType are required' });
    }

    const result = await collectionService.collectContent(rawText, {
      sourceType,
      sourceUrl,
      title,
      author,
      metadata,
    });

    res.status(201).json(result);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Listar conteúdos
collectionRouter.get('/contents', async (req: Request, res: Response) => {
  try {
    const { sourceType, processed, limit, offset } = req.query;

    const contents = await collectionService.listContents({
      sourceType: sourceType as any,
      processed: processed === 'true' ? true : processed === 'false' ? false : undefined,
      limit: limit ? parseInt(limit as string, 10) : undefined,
      offset: offset ? parseInt(offset as string, 10) : undefined,
    });

    res.json(contents);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter conteúdo por ID
collectionRouter.get('/contents/:id', async (req: Request, res: Response) => {
  try {
    const content = await collectionService.getContent(req.params.id);

    if (!content) {
      return res.status(404).json({ error: 'Content not found' });
    }

    res.json(content);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Atualizar conteúdo
collectionRouter.patch('/contents/:id', async (req: Request, res: Response) => {
  try {
    const { metadata, ...updates } = req.body;

    const updateData: any = { ...updates };
    if (metadata) {
      // Merge metadata com existente
      const content = await collectionService.getContent(req.params.id);
      if (content) {
        const existingMetadata = (content.metadata as Record<string, unknown>) || {};
        updateData.metadata = { ...existingMetadata, ...metadata } as any;
      } else {
        updateData.metadata = metadata as any;
      }
    }

    const { data, error } = await collectionService['supabase']
      .from('contents')
      .update(updateData)
      .eq('id', req.params.id)
      .select('*')
      .single();

    if (error) {
      throw new Error(`Failed to update content: ${error.message}`);
    }

    res.json(data);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Deletar conteúdo
collectionRouter.delete('/contents/:id', async (req: Request, res: Response) => {
  try {
    await collectionService.deleteContent(req.params.id);
    res.status(204).send();
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// ============================================
// YOUTUBE COLLECTION ROUTES
// ============================================

// Coletar vídeo do YouTube
collectionRouter.post('/collect/youtube', async (req: Request, res: Response) => {
  try {
    const { videoUrl, mindId } = req.body;

    if (!videoUrl) {
      return res.status(400).json({ error: 'videoUrl is required' });
    }

    const collector = createYouTubeCollector();
    const result = await collector.collectAndSave(videoUrl, mindId ? { mind_id: mindId } : undefined);

    res.status(201).json({
      ...result,
      contentId: result.id,
    });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Coletar múltiplos vídeos do YouTube
collectionRouter.post('/collect/youtube/batch', async (req: Request, res: Response) => {
  try {
    const { videoUrls } = req.body;

    if (!videoUrls || !Array.isArray(videoUrls)) {
      return res.status(400).json({ error: 'videoUrls array is required' });
    }

    const collector = createYouTubeCollector();
    const results = await collector.collectAndSaveBatch(videoUrls);

    res.status(201).json({ collected: results.length, videos: results });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Buscar vídeos no YouTube
collectionRouter.get('/collect/youtube/search', async (req: Request, res: Response) => {
  try {
    const { query, maxResults } = req.query;

    if (!query) {
      return res.status(400).json({ error: 'query is required' });
    }

    const collector = createYouTubeCollector();
    const videos = await collector.searchVideos(
      query as string,
      maxResults ? parseInt(maxResults as string, 10) : 10
    );

    res.json(videos);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Collect YouTube videos with transcripts for a person
collectionRouter.post('/collect/youtube/transcripts', async (req: Request, res: Response) => {
  try {
    const { personName, maxVideos = 10, minTranscriptLength = 500, mindId } = req.body;

    if (!personName) {
      return res.status(400).json({ error: 'personName is required' });
    }

    const scraperUrl = process.env.SCRAPER_URL || 'http://localhost:5000';

    const scraperResponse = await fetch(`${scraperUrl}/youtube/transcripts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        personName,
        maxVideos,
        minTranscriptLength,
        saveToDb: !!mindId,
        mindId,
      }),
    });

    if (!scraperResponse.ok) {
      const errorData = await scraperResponse.json().catch(() => ({})) as { error?: string };
      return res.status(scraperResponse.status).json({
        error: errorData.error || 'YouTube transcript service error',
        hint: 'Make sure Python scraper service is running with youtube-transcript-api installed',
      });
    }

    const data = await scraperResponse.json();
    res.status(201).json(data);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Get transcript for a single YouTube video
collectionRouter.get('/collect/youtube/transcript/:videoId', async (req: Request, res: Response) => {
  try {
    const { videoId } = req.params;
    const { languages } = req.query;

    const scraperUrl = process.env.SCRAPER_URL || 'http://localhost:5000';

    const scraperResponse = await fetch(
      `${scraperUrl}/youtube/transcript/${videoId}?languages=${languages || 'en,pt,es'}`
    );

    if (!scraperResponse.ok) {
      return res.status(scraperResponse.status).json({
        error: 'Failed to get transcript',
      });
    }

    const data = await scraperResponse.json();
    res.json(data);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// ============================================
// PERSON SEARCH & COLLECTION ROUTES
// ============================================

// Search and collect content about a person using Selenium scraper
collectionRouter.post('/collect/person', async (req: Request, res: Response) => {
  try {
    const { personName, mindId, maxResults, includeYouTube } = req.body;

    if (!personName) {
      return res.status(400).json({ error: 'personName is required' });
    }

    // Call Python Selenium scraper service
    const scraperUrl = process.env.SCRAPER_URL || 'http://localhost:5000';

    try {
      // Use the full collection endpoint that includes YouTube transcripts
      const scraperResponse = await fetch(`${scraperUrl}/collect/full`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          personName,
          maxResults: maxResults || 10,
          includeYouTube: includeYouTube !== false, // Default to true
          saveToDb: true,
          mindId: mindId || null,
        }),
      });

      if (!scraperResponse.ok) {
        throw new Error(`Scraper service error: ${scraperResponse.statusText}`);
      }

      const scraperData = await scraperResponse.json() as {
        stats?: {
          webResults?: number;
          youtubeVideos?: number;
          youtubeTranscripts?: number;
          savedToDb?: number;
        };
        totalContent?: number;
        results: Array<{
          title: string;
          url: string;
          content: string;
          source: string;
          content_type: string;
        }>;
      };

      res.status(201).json({
        personName,
        contentsCollected: scraperData.stats?.savedToDb || scraperData.totalContent || 0,
        contents: scraperData.results,
        stats: scraperData.stats,
        totalResults: scraperData.totalContent || scraperData.results?.length || 0,
      });
    } catch (fetchError) {
      // Fallback: try to spawn Python process directly
      console.log('Scraper service not available, trying direct Python execution...');

      // For now, return a message that scraper needs to be running
      res.status(503).json({
        error: 'Scraper service not running',
        message: 'Please start the Python scraper service: cd scraper && python app.py',
        personName,
      });
    }
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Search person (without saving) - quick preview
collectionRouter.get('/collect/person/search', async (req: Request, res: Response) => {
  try {
    const { name, maxResults } = req.query;

    if (!name) {
      return res.status(400).json({ error: 'name is required' });
    }

    const scraperUrl = process.env.SCRAPER_URL || 'http://localhost:5000';

    const scraperResponse = await fetch(
      `${scraperUrl}/search/quick?name=${encodeURIComponent(name as string)}&maxResults=${maxResults || 5}`
    );

    if (!scraperResponse.ok) {
      throw new Error(`Scraper service error: ${scraperResponse.statusText}`);
    }

    const data = await scraperResponse.json();
    res.json(data);
  } catch (error) {
    res.status(500).json({
      error: (error as Error).message,
      hint: 'Make sure Python scraper service is running on port 5000'
    });
  }
});

// ============================================
// ETL PHASE 1 - COLLECTION AGENT PROXY ROUTES
// ============================================

const scraperBaseUrl = () => process.env.SCRAPER_URL || 'http://localhost:5000';

// Resolve identidade de uma pessoa (nome → handles sociais)
collectionRouter.post('/collect/identity', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/person`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({
      error: 'Scraper service not available',
      hint: 'Start the Python scraper: cd scraper && python app.py',
    });
  }
});

// Detectar livros de uma pessoa
collectionRouter.post('/collect/books/detect', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/books/detect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Ingerir PDF de livro
collectionRouter.post('/collect/books/ingest', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/books/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Coletar podcast via RSS
collectionRouter.post('/collect/podcast/rss', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/podcast/rss`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Buscar aparições como guest em podcasts
collectionRouter.post('/collect/podcast/guest', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/podcast/guest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Coletar notícias sobre uma pessoa
collectionRouter.post('/collect/news', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/news`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Coletar perfil LinkedIn
collectionRouter.post('/collect/linkedin', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/linkedin`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Coletar artigos Medium/Substack
collectionRouter.post('/collect/medium', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/medium`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Coletar perfil Instagram
collectionRouter.post('/collect/instagram', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/instagram`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Scraper de site pessoal
collectionRouter.post('/collect/site', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(`${scraperBaseUrl()}/collect/site`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req.body),
    });
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

// Status da coleta de uma pessoa
collectionRouter.get('/collect/status/:personId', async (req: Request, res: Response) => {
  try {
    const scraperResponse = await fetch(
      `${scraperBaseUrl()}/collect/status/${req.params.personId}`
    );
    const data = await scraperResponse.json();
    res.status(scraperResponse.status).json(data);
  } catch (error) {
    res.status(503).json({ error: 'Scraper service not available' });
  }
});

apiRouter.use('/v1', collectionRouter);

// ============================================
// FASE 2 - EXTRACTION ROUTES
// ============================================

const extractionRouter = Router();

// Fragmentar conteúdo
extractionRouter.post('/extract/fragment', async (req: Request, res: Response) => {
  try {
    const { contentId, fragmentSize, overlap } = req.body;

    if (!contentId) {
      return res.status(400).json({ error: 'contentId is required' });
    }

    const fragments = await extractionService.fragmentContent({
      contentId,
      fragmentSize,
      overlap,
    });

    res.status(201).json({ fragments, count: fragments.length });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Extrair MIUs
extractionRouter.post('/extract/mius', async (req: Request, res: Response) => {
  try {
    const { fragmentId, extractions } = req.body;

    if (!fragmentId || !extractions || !Array.isArray(extractions)) {
      return res.status(400).json({ error: 'fragmentId and extractions array are required' });
    }

    const mius = await extractionService.extractMius(fragmentId, extractions);
    res.status(201).json({ mius, count: mius.length });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Validar MIU
extractionRouter.patch('/mius/:id/validate', async (req: Request, res: Response) => {
  try {
    const { validated, score, notes } = req.body;

    const miu = await extractionService.validateMiu(
      req.params.id,
      validated,
      score,
      notes
    );

    res.json(miu);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Listar MIUs pendentes
extractionRouter.get('/mius/pending', async (req: Request, res: Response) => {
  try {
    const { limit } = req.query;
    const mius = await extractionService.listPendingMius(
      limit ? parseInt(limit as string, 10) : 50
    );
    res.json(mius);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Listar MIUs validadas
extractionRouter.get('/mius/validated', async (req: Request, res: Response) => {
  try {
    const { limit } = req.query;
    const mius = await extractionService.listValidatedMius(
      limit ? parseInt(limit as string, 10) : 100
    );
    res.json(mius);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter fragmentos de um conteúdo
extractionRouter.get('/contents/:contentId/fragments', async (req: Request, res: Response) => {
  try {
    const fragments = await extractionService.getFragmentsByContent(req.params.contentId);
    res.json(fragments);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// ============================================
// LLM-POWERED EXTRACTION ROUTES
// ============================================

// Extrair MIUs usando LLM
extractionRouter.post('/extract/llm', async (req: Request, res: Response) => {
  try {
    const { text } = req.body;

    if (!text) {
      return res.status(400).json({ error: 'text is required' });
    }

    const llmService = getLLMService();
    const mius = await llmService.extractMius(text);

    res.json({ mius, count: mius.length });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Processar conteúdo completo com LLM (fragmentação + extração)
extractionRouter.post('/extract/content/:contentId', async (req: Request, res: Response) => {
  try {
    const { contentId } = req.params;

    // Fragmentar conteúdo
    const fragments = await extractionService.fragmentContent({
      contentId,
      fragmentSize: 1000,
      overlap: 100,
    });

    const llmService = getLLMService();
    const allMius: Array<{ fragmentId: string; mius: any[] }> = [];

    // Extrair MIUs de cada fragmento
    for (const fragment of fragments) {
      const mius = await llmService.extractMius(fragment.text);

      if (mius.length > 0) {
        // Salvar MIUs no banco
        await extractionService.extractMius(fragment.id, mius.map(m => ({
          text: m.text,
          interpretationType: m.interpretationType,
          confidence: m.confidence,
        })));

        allMius.push({ fragmentId: fragment.id, mius });
      }
    }

    // Marcar conteúdo como processado
    await collectionService.markProcessed(contentId);

    const totalMius = allMius.reduce((sum, f) => sum + f.mius.length, 0);
    res.json({
      fragments: fragments.length,
      mius: totalMius,
      totalMius,
      details: allMius,
    });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

apiRouter.use('/v1', extractionRouter);

// ============================================
// FASE 3 - INFERENCE ROUTES
// ============================================

const inferenceRouter = Router();

// Listar drivers
inferenceRouter.get('/drivers', async (req: Request, res: Response) => {
  try {
    const { category, limit } = req.query;
    const drivers = await inferenceService.listDrivers({
      category: category as any,
      limit: limit ? parseInt(limit as string, 10) : undefined,
    });
    res.json(drivers);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Inferir drivers de MIU
inferenceRouter.post('/infer', async (req: Request, res: Response) => {
  try {
    const { miuId, drivers } = req.body;

    if (!miuId || !drivers || !Array.isArray(drivers)) {
      return res.status(400).json({ error: 'miuId and drivers array are required' });
    }

    const result = await inferenceService.inferDriversFromMiu(miuId, drivers);
    res.status(201).json(result);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter relações de um driver
inferenceRouter.get('/drivers/:id/relationships', async (req: Request, res: Response) => {
  try {
    const relations = await inferenceService.getDriverRelations(req.params.id);
    res.json(relations);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter evidências de uma MIU
inferenceRouter.get('/mius/:miuId/evidences', async (req: Request, res: Response) => {
  try {
    const evidences = await inferenceService.getMiuEvidences(req.params.miuId);
    res.json(evidences);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// ============================================
// LLM-POWERED INFERENCE ROUTES
// ============================================

// Inferir drivers de uma MIU usando LLM
inferenceRouter.post('/infer/llm', async (req: Request, res: Response) => {
  try {
    const { miuText, interpretationType, context } = req.body;

    if (!miuText) {
      return res.status(400).json({ error: 'miuText is required' });
    }

    const llmService = getLLMService();
    const drivers = await llmService.inferDrivers(
      miuText,
      interpretationType || 'behavior',
      context
    );

    res.json({ drivers, count: drivers.length });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Processar inferência em lote de MIUs validadas
inferenceRouter.post('/infer/batch', async (req: Request, res: Response) => {
  try {
    const { limit } = req.body;

    // Buscar MIUs validadas
    const mius = await extractionService.listValidatedMius(limit || 50);

    if (mius.length === 0) {
      return res.json({ message: 'No validated MIUs to process' });
    }

    const llmService = getLLMService();
    let totalDrivers = 0;

    for (const miu of mius) {
      // Inferir drivers
      const drivers = await llmService.inferDrivers(
        miu.text,
        miu.interpretation_type || 'behavior'
      );

      // Salvar inferências
      if (drivers.length > 0) {
        await inferenceService.inferDriversFromMiu(miu.id, drivers.map(d => ({
          name: d.name,
          category: d.category as any,
          confidence: d.confidence,
          evidence: d.evidence,
        })));
        totalDrivers += drivers.length;
      }
    }

    res.json({
      processedMius: mius.length,
      totalDrivers,
    });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Pipeline completo: texto -> MIUs -> Drivers
inferenceRouter.post('/pipeline', async (req: Request, res: Response) => {
  try {
    const { text } = req.body;

    if (!text) {
      return res.status(400).json({ error: 'text is required' });
    }

    const llmService = getLLMService();
    const result = await llmService.processText(text);

    res.json(result);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

apiRouter.use('/v1', inferenceRouter);

// ============================================
// FASE 4 - MAPPING ROUTES
// ============================================

const mappingRouter = Router();

// Listar sistemas de mapeamento
mappingRouter.get('/systems', async (_req: Request, res: Response) => {
  try {
    const systems = await mappingService.listMappingSystems();
    res.json(systems);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter componentes de um sistema
mappingRouter.get('/systems/:systemId/components', async (req: Request, res: Response) => {
  try {
    const components = await mappingService.getSystemComponents(req.params.systemId);
    res.json(components);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Mapear sistema para mente
mappingRouter.post('/map', async (req: Request, res: Response) => {
  try {
    const { mindId, systemId } = req.body;

    if (!mindId) {
      return res.status(400).json({ error: 'mindId is required' });
    }

    let resolvedSystemId = systemId;
    if (!resolvedSystemId) {
      const systems = await mappingService.listMappingSystems();
      console.log('[MAP DEBUG] Available systems:', systems?.length, systems?.map((s: any) => s.name));
      if (!systems || systems.length === 0) {
        return res.status(400).json({ error: 'No mapping systems available. Create a system first.' });
      }
      resolvedSystemId = systems[0].id;
    }

    console.log(`[MAP DEBUG] Mapping mind ${mindId} to system ${resolvedSystemId}`);
    const result = await mappingService.mapSystemToMind(mindId, resolvedSystemId);
    console.log('[MAP DEBUG] Result:', JSON.stringify(result, null, 2));
    res.status(201).json(result);
  } catch (error) {
    console.error('[MAP DEBUG] Error:', (error as Error).message);
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter scores de uma mente
mappingRouter.get('/minds/:mindId/scores', async (req: Request, res: Response) => {
  try {
    const mindId = req.params.mindId;
    console.log(`[SCORES DEBUG] Fetching scores for mind ${mindId}`);

    // Debug: check component_driver_map
    const { getSupabaseClient } = await import('../../lib/db/index.js');
    const supabase = getSupabaseClient();

    const { data: cdmCount } = await supabase
      .from('component_driver_map')
      .select('id', { count: 'exact', head: true });
    console.log(`[SCORES DEBUG] component_driver_map rows: ${cdmCount}`);

    const { data: cdmRows } = await supabase
      .from('component_driver_map')
      .select('component_id, driver_id, contribution_weight, system_components (name), mind_drivers (name, code)')
      .limit(20);
    console.log('[SCORES DEBUG] component_driver_map sample:', JSON.stringify(cdmRows, null, 2));

    // Debug: check mind_driver_associations for this mind
    const { data: mdaRows } = await supabase
      .from('mind_driver_associations')
      .select('driver_id, strength, evidence_count, mind_drivers (name, code)')
      .eq('mind_id', mindId);
    console.log(`[SCORES DEBUG] mind_driver_associations for mind ${mindId}:`, JSON.stringify(mdaRows, null, 2));

    // Debug: check mind_system_mapping
    const { data: msmRows } = await supabase
      .from('mind_system_mapping')
      .select('mapping_system_id, mapping_systems (name)')
      .eq('mind_id', mindId);
    console.log(`[SCORES DEBUG] mind_system_mapping for mind ${mindId}:`, JSON.stringify(msmRows, null, 2));

    const scores = await mappingService.getMindScores(mindId);
    console.log(`[SCORES DEBUG] Final scores result:`, JSON.stringify(scores, null, 2));

    res.json(scores);
  } catch (error) {
    console.error('[SCORES DEBUG] Error:', (error as Error).message);
    res.status(500).json({ error: (error as Error).message });
  }
});

apiRouter.use('/v1', mappingRouter);

// ============================================
// FASE 5 - PROFILING ROUTES
// ============================================

const profilingRouter = Router();

// Criar mente
profilingRouter.post('/minds', async (req: Request, res: Response) => {
  try {
    const { name, slug, description, isPublic, metadata } = req.body;

    if (!name || !slug) {
      return res.status(400).json({ error: 'name and slug are required' });
    }

    const mind = await profilingService.createMind({
      name,
      slug,
      description,
      isPublic,
      metadata,
    });

    res.status(201).json(mind);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Listar mentes
profilingRouter.get('/minds', async (req: Request, res: Response) => {
  try {
    const { isPublic, limit, offset } = req.query;

    const minds = await profilingService.listMinds({
      isPublic: isPublic === 'true' ? true : isPublic === 'false' ? false : undefined,
      limit: limit ? parseInt(limit as string, 10) : undefined,
      offset: offset ? parseInt(offset as string, 10) : undefined,
    });

    res.json(minds);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter mente por slug
profilingRouter.get('/minds/slug/:slug', async (req: Request, res: Response) => {
  try {
    const mind = await profilingService.getMindBySlug(req.params.slug);

    if (!mind) {
      return res.status(404).json({ error: 'Mind not found' });
    }

    res.json(mind);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter mente por ID
profilingRouter.get('/minds/:id', async (req: Request, res: Response) => {
  try {
    const mind = await profilingService.getMind(req.params.id);

    if (!mind) {
      return res.status(404).json({ error: 'Mind not found' });
    }

    res.json(mind);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter perfil agregado
profilingRouter.get('/minds/:id/profile', async (req: Request, res: Response) => {
  try {
    const profile = await profilingService.getAggregatedProfile(req.params.id);

    if (!profile) {
      return res.status(404).json({ error: 'Profile not found' });
    }

    res.json(profile);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Atualizar mente
profilingRouter.patch('/minds/:id', async (req: Request, res: Response) => {
  try {
    const { name, description, obsessions, values, cognitiveProfile, isPublic } = req.body;

    const mind = await profilingService.updateMind(req.params.id, {
      name,
      description,
      obsessions,
      values,
      cognitiveProfile,
      isPublic,
    });

    res.json(mind);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Deletar mente
profilingRouter.delete('/minds/:id', async (req: Request, res: Response) => {
  try {
    await profilingService.deleteMind(req.params.id);
    res.status(204).send();
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Adicionar obsessão
profilingRouter.post('/minds/:id/obsessions', async (req: Request, res: Response) => {
  try {
    const { obsession } = req.body;

    if (!obsession) {
      return res.status(400).json({ error: 'obsession is required' });
    }

    await profilingService.addObsession(req.params.id, obsession);
    res.status(204).send();
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

apiRouter.use('/v1', profilingRouter);

// ============================================
// FASE 6 - RECOMMENDATION ROUTES
// ============================================

const recommendationRouter = Router();

// Listar ferramentas
recommendationRouter.get('/tools', async (req: Request, res: Response) => {
  try {
    const { category, limit } = req.query;
    const tools = await recommendationService.listTools({
      category: category as any,
      limit: limit ? parseInt(limit as string, 10) : undefined,
    });
    res.json(tools);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter ferramenta por slug
recommendationRouter.get('/tools/slug/:slug', async (req: Request, res: Response) => {
  try {
    const tool = await recommendationService.getToolBySlug(req.params.slug);

    if (!tool) {
      return res.status(404).json({ error: 'Tool not found' });
    }

    res.json(tool);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Gerar recomendações para mente
recommendationRouter.post('/recommend/:mindId', async (req: Request, res: Response) => {
  try {
    const result = await recommendationService.runRecommendationPipeline(req.params.mindId);
    res.status(201).json(result);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter recomendações de uma mente
recommendationRouter.get('/minds/:mindId/tools', async (req: Request, res: Response) => {
  try {
    const recommendations = await recommendationService.getRecommendations(req.params.mindId);
    res.json(recommendations);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Obter gaps de uma mente
recommendationRouter.get('/minds/:mindId/gaps', async (req: Request, res: Response) => {
  try {
    const gaps = await recommendationService.getGaps(req.params.mindId);
    res.json(gaps);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

// Associar ferramenta a mente
recommendationRouter.post('/minds/:mindId/tools', async (req: Request, res: Response) => {
  try {
    const { toolId, proficiencyLevel, usageFrequency } = req.body;

    if (!toolId) {
      return res.status(400).json({ error: 'toolId is required' });
    }

    await recommendationService.associateToolToMind(
      req.params.mindId,
      toolId,
      proficiencyLevel,
      usageFrequency
    );

    res.status(204).send();
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

apiRouter.use('/v1', recommendationRouter);

// ============================================
// FULL PIPELINE ROUTES - AUTOMATED WORKFLOW
// ============================================

const pipelineRouter = Router();

/**
 * Run complete pipeline for a mind:
 * 1. Search web for content about the person
 * 2. Collect and save content
 * 3. Extract MIUs
 * 4. Infer drivers
 * 5. Map to components
 * 6. Generate recommendations
 */
pipelineRouter.post('/pipeline/mind/:mindId', async (req: Request, res: Response) => {
  try {
    const { mindId } = req.params;
    const { maxSearchResults = 10, includeYouTube = true } = req.body;

    // Get mind info
    const mind = await profilingService.getMind(mindId);
    if (!mind) {
      return res.status(404).json({ error: 'Mind not found' });
    }

    const results = {
      mindId,
      mindName: mind.name,
      phases: {
        collection: { status: 'pending', contents: 0 },
        extraction: { status: 'pending', fragments: 0, mius: 0 },
        inference: { status: 'pending', drivers: 0 },
        mapping: { status: 'pending', components: 0 },
        profiling: { status: 'pending' },
        recommendation: { status: 'pending', tools: 0, gaps: 0 },
      },
    };

    // PHASE 1: Collection - Search and save content
    results.phases.collection.status = 'running';

    const { webSearchService } = await import('../../services/collection/sources/web-search.js');
    const searchResults = await webSearchService.searchAndSave(mind.name, mindId, {
      maxResults: maxSearchResults,
      includeYouTube: includeYouTube,
    });

    results.phases.collection.contents = searchResults.totalSaved;
    results.phases.collection.status = 'completed';

    // Get all unprocessed contents for this mind
    const { data: contents } = await collectionService['supabase']
      .from('contents')
      .select('id')
      .contains('metadata', { mind_id: mindId })
      .eq('processed', false);

    if (!contents || contents.length === 0) {
      return res.json({
        ...results,
        message: 'No content found to process',
      });
    }

    // PHASE 2: Extraction - Extract MIUs from each content
    results.phases.extraction.status = 'running';
    const llmService = getLLMService();
    let totalFragments = 0;
    let totalMius = 0;

    for (const content of contents) {
      try {
        // Fragment content
        const fragments = await extractionService.fragmentContent({
          contentId: content.id,
          fragmentSize: 1000,
          overlap: 100,
        });
        totalFragments += fragments.length;

        // Extract MIUs from each fragment
        for (const fragment of fragments) {
          const mius = await llmService.extractMius(fragment.text);

          if (mius.length > 0) {
            await extractionService.extractMius(fragment.id, mius.map(m => ({
              text: m.text,
              interpretationType: m.interpretationType,
              confidence: m.confidence,
            })));
            totalMius += mius.length;
          }
        }

        // Mark content as processed
        await collectionService.markProcessed(content.id);
      } catch (error) {
        console.error(`Error processing content ${content.id}:`, error);
      }
    }

    results.phases.extraction.fragments = totalFragments;
    results.phases.extraction.mius = totalMius;
    results.phases.extraction.status = 'completed';

    // PHASE 3: Inference - Infer drivers from MIUs
    results.phases.inference.status = 'running';

    // Get all MIUs for this mind's contents (not just validated ones)
    // Step 1: Get content IDs for this mind
    const { data: mindContents } = await collectionService['supabase']
      .from('contents')
      .select('id')
      .contains('metadata', { mind_id: mindId });

    const contentIds = (mindContents || []).map((c: any) => c.id);

    // Step 2: Get fragment IDs for these contents
    let fragmentIds: string[] = [];
    if (contentIds.length > 0) {
      const { data: mindFragments } = await collectionService['supabase']
        .from('fragments')
        .select('id')
        .in('content_id', contentIds);
      fragmentIds = (mindFragments || []).map((f: any) => f.id);
    }

    // Step 3: Get MIUs for these fragments
    let mindMius: any[] = [];
    if (fragmentIds.length > 0) {
      const { data: mius } = await collectionService['supabase']
        .from('mius')
        .select('id, text, interpretation_type')
        .in('fragment_id', fragmentIds);
      mindMius = mius || [];
    }

    let totalDrivers = 0;

    for (const miu of mindMius) {
      try {
        // Auto-validate MIU
        await extractionService.validateMiu(miu.id, true, 0.8);

        const drivers = await llmService.inferDrivers(
          miu.text,
          miu.interpretation_type || 'behavior'
        );

        if (drivers.length > 0) {
          await inferenceService.inferDriversFromMiu(miu.id, drivers.map(d => ({
            name: d.name,
            category: d.category as any,
            confidence: d.confidence,
            evidence: d.evidence,
          })));
          totalDrivers += drivers.length;
        }
      } catch (error) {
        console.error(`Error inferring drivers for MIU ${miu.id}:`, error);
      }
    }

    results.phases.inference.drivers = totalDrivers;
    results.phases.inference.status = 'completed';

    // Sync driver associations for this mind
    await profilingService.syncDriverAssociations(mindId);

    // PHASE 4: Mapping - Map drivers to components
    results.phases.mapping.status = 'running';
    const systems = await mappingService.listMappingSystems();

    if (systems.length > 0) {
      const mappingResult = await mappingService.mapSystemToMind(mindId, systems[0].id);
      results.phases.mapping.components = mappingResult.components?.length || 0;
    }
    results.phases.mapping.status = 'completed';

    // PHASE 5: Profiling - Update aggregated profile
    results.phases.profiling.status = 'running';
    await profilingService.getAggregatedProfile(mindId);
    results.phases.profiling.status = 'completed';

    // PHASE 6: Recommendation - Generate tool recommendations
    results.phases.recommendation.status = 'running';
    const recResult = await recommendationService.runRecommendationPipeline(mindId);
    results.phases.recommendation.tools = recResult.recommendations || 0;
    results.phases.recommendation.gaps = recResult.gaps || 0;
    results.phases.recommendation.status = 'completed';

    res.json(results);
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

/**
 * Create mind and run full pipeline in one request
 */
pipelineRouter.post('/pipeline/create-and-run', async (req: Request, res: Response) => {
  try {
    const { name, slug, description, maxSearchResults = 10 } = req.body;

    if (!name) {
      return res.status(400).json({ error: 'name is required' });
    }

    // Create mind
    const mindSlug = slug || name.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '');
    const mind = await profilingService.createMind({
      name,
      slug: mindSlug,
      description,
    });

    // Run pipeline
    const { webSearchService } = await import('../../services/collection/sources/web-search.js');
    const results = {
      mindId: mind.id,
      mindName: mind.name,
      phases: {
        collection: { status: 'pending', contents: 0 },
        extraction: { status: 'pending', fragments: 0, mius: 0 },
        inference: { status: 'pending', drivers: 0 },
        mapping: { status: 'pending', components: 0 },
        profiling: { status: 'pending' },
        recommendation: { status: 'pending', tools: 0, gaps: 0 },
      },
    };

    // PHASE 1: Collection
    results.phases.collection.status = 'running';
    const searchResults = await webSearchService.searchAndSave(name, mind.id, {
      maxResults: maxSearchResults,
      includeYouTube: true,
    });
    results.phases.collection.contents = searchResults.totalSaved;
    results.phases.collection.status = 'completed';

    // Continue with remaining phases...
    // (Similar to the /pipeline/mind/:mindId endpoint)

    res.status(201).json({
      mind,
      pipeline: results,
      message: 'Mind created. Pipeline started. Use /pipeline/mind/:mindId to run full pipeline.',
    });
  } catch (error) {
    res.status(500).json({ error: (error as Error).message });
  }
});

apiRouter.use('/v1', pipelineRouter);

export default apiRouter;