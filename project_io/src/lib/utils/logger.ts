/**
 * Logger Utility - Verbose/Debug Logging Support
 * Respects LOG_LEVEL environment variable (error, warn, info, debug)
 */

import { config } from '../../config/index.js';

type LogLevel = 'error' | 'warn' | 'info' | 'debug';

const LOG_LEVELS: Record<LogLevel, number> = {
  error: 0,
  warn: 1,
  info: 2,
  debug: 3,
};

const currentLevel = LOG_LEVELS[config.logging.level] ?? LOG_LEVELS.info;

function timestamp(): string {
  return new Date().toISOString();
}

function formatMessage(level: LogLevel, context: string, message: string, ...args: unknown[]): string {
  const prefix = `[${timestamp()}] [${level.toUpperCase()}] [${context}]`;
  return `${prefix} ${message}`;
}

export const logger = {
  error(context: string, message: string, ...args: unknown[]): void {
    if (currentLevel >= LOG_LEVELS.error) {
      console.error(formatMessage('error', context, message), ...args);
    }
  },

  warn(context: string, message: string, ...args: unknown[]): void {
    if (currentLevel >= LOG_LEVELS.warn) {
      console.warn(formatMessage('warn', context, message), ...args);
    }
  },

  info(context: string, message: string, ...args: unknown[]): void {
    if (currentLevel >= LOG_LEVELS.info) {
      console.log(formatMessage('info', context, message), ...args);
    }
  },

  debug(context: string, message: string, ...args: unknown[]): void {
    if (currentLevel >= LOG_LEVELS.debug) {
      console.log(formatMessage('debug', context, message), ...args);
    }
  },

  // Convenience methods for common contexts
  api: {
    debug: (message: string, ...args: unknown[]) => logger.debug('API', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('API', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('API', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('API', message, ...args),
  },

  db: {
    debug: (message: string, ...args: unknown[]) => logger.debug('DB', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('DB', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('DB', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('DB', message, ...args),
  },

  ai: {
    debug: (message: string, ...args: unknown[]) => logger.debug('AI', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('AI', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('AI', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('AI', message, ...args),
  },

  scraper: {
    debug: (message: string, ...args: unknown[]) => logger.debug('SCRAPER', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('SCRAPER', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('SCRAPER', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('SCRAPER', message, ...args),
  },

  collection: {
    debug: (message: string, ...args: unknown[]) => logger.debug('COLLECTION', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('COLLECTION', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('COLLECTION', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('COLLECTION', message, ...args),
  },

  extraction: {
    debug: (message: string, ...args: unknown[]) => logger.debug('EXTRACTION', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('EXTRACTION', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('EXTRACTION', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('EXTRACTION', message, ...args),
  },

  inference: {
    debug: (message: string, ...args: unknown[]) => logger.debug('INFERENCE', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('INFERENCE', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('INFERENCE', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('INFERENCE', message, ...args),
  },

  profiling: {
    debug: (message: string, ...args: unknown[]) => logger.debug('PROFILING', message, ...args),
    info: (message: string, ...args: unknown[]) => logger.info('PROFILING', message, ...args),
    warn: (message: string, ...args: unknown[]) => logger.warn('PROFILING', message, ...args),
    error: (message: string, ...args: unknown[]) => logger.error('PROFILING', message, ...args),
  },
};

export default logger;
