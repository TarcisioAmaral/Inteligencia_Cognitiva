/**
 * PROJECT_IO - Entry Point
 * Sistema de Clonagem Cognitiva e Personalização
 */

import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import compression from 'compression';
import { config, validateConfig } from './config/index.js';
import { apiRouter } from './api/routes/index.js';
import logger from './lib/utils/logger.js';

// Validar configuração
validateConfig();

// Verbose startup logging
logger.info('STARTUP', 'Initializing PROJECT_IO...');
logger.debug('STARTUP', `Environment: ${config.nodeEnv}`);
logger.debug('STARTUP', `Log level: ${config.logging.level}`);
logger.debug('STARTUP', `Port: ${config.port}`);

// Criar aplicação Express
const app = express();

// Middlewares de segurança e parsing
logger.debug('STARTUP', 'Loading middlewares...');
app.use(helmet());
app.use(cors());
app.use(compression());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Request logging middleware (verbose)
app.use((req, res, next) => {
  logger.debug('HTTP', `${req.method} ${req.url}`);
  next();
});

// Rotas da API
logger.debug('STARTUP', 'Loading API routes...');
app.use('/api', apiRouter);

// Rota raiz
app.get('/', (_req, res) => {
  res.json({
    name: 'PROJECT_IO',
    description: 'Sistema de Clonagem Cognitiva e Personalização',
    version: '0.1.0',
    phases: [
      'FASE 1 - COLETA',
      'FASE 2 - EXTRAÇÃO',
      'FASE 3 - INFERÊNCIA',
      'FASE 4 - MAPEAMENTO',
      'FASE 5 - PERFIL',
      'FASE 6 - RECOMENDAÇÃO',
    ],
    endpoints: {
      health: 'GET /api/health',
      contents: 'GET/POST /api/v1/contents',
      mius: 'GET /api/v1/mius/*',
      drivers: 'GET /api/v1/drivers',
      systems: 'GET /api/v1/systems',
      minds: 'GET/POST /api/v1/minds',
      tools: 'GET /api/v1/tools',
    },
  });
});

// Middleware de erro 404
app.use((_req, res) => {
  res.status(404).json({ error: 'Not found' });
});

// Middleware de erro global
app.use((err: Error, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  logger.error('HTTP', `Unhandled error: ${err.message}`);
  logger.debug('HTTP', `Error stack: ${err.stack}`);
  res.status(500).json({ error: 'Internal server error' });
});

// Iniciar servidor
const PORT = config.port || 3210;

app.listen(PORT, () => {
  console.log(`\n========================================`);
  console.log(`  PROJECT_IO - Clonagem Cognitiva`);
  console.log(`========================================`);
  console.log(`  Server running on port ${PORT}`);
  console.log(`  Environment: ${config.nodeEnv}`);
  console.log(`  Log Level: ${config.logging.level}`);
  console.log(`  API: http://localhost:${PORT}/api`);
  console.log(`========================================\n`);
  logger.info('STARTUP', `Server ready - listening on port ${PORT}`);
});

export default app;