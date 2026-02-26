import dotenv from 'dotenv';
import { z } from 'zod';

// Carregar variáveis de ambiente
dotenv.config();

// Schema de configuração
const configSchema = z.object({
  nodeEnv: z.enum(['development', 'production', 'test']).default('development'),
  port: z.number().default(3210),
  
  // Supabase
  supabase: z.object({
    url: z.string().url().optional(),
    anonKey: z.string().optional(),
    serviceRoleKey: z.string().optional(),
    projectId: z.string().optional(),
  }),
  
  // OpenAI
  openai: z.object({
    apiKey: z.string().optional(),
    model: z.string().default('gpt-4-turbo-preview'),
  }),
  
  // Anthropic
  anthropic: z.object({
    apiKey: z.string().optional(),
    model: z.string().default('claude-3-opus-20240229'),
  }),
  
  // Redis (para filas BullMQ)
  redis: z.object({
    host: z.string().default('localhost'),
    port: z.number().default(6379),
    password: z.string().optional(),
  }),
  
  // Logging
  logging: z.object({
    level: z.enum(['error', 'warn', 'info', 'debug']).default('info'),
  }),
});

// Tipo da configuração
export type Config = z.infer<typeof configSchema>;

// Parse e validação da configuração
function loadConfig(): Config {
  return configSchema.parse({
    nodeEnv: process.env.NODE_ENV,
    port: parseInt(process.env.PORT || '3210', 10),
    
    supabase: {
      url: process.env.SUPABASE_URL,
      anonKey: process.env.SUPABASE_ANON_KEY,
      serviceRoleKey: process.env.SUPABASE_SERVICE_ROLE_KEY,
      projectId: process.env.SUPABASE_PROJECT_ID,
    },
    
    openai: {
      apiKey: process.env.OPENAI_API_KEY,
      model: process.env.OPENAI_MODEL,
    },
    
    anthropic: {
      apiKey: process.env.ANTHROPIC_API_KEY,
      model: process.env.ANTHROPIC_MODEL,
    },
    
    redis: {
      host: process.env.REDIS_HOST,
      port: parseInt(process.env.REDIS_PORT || '6379', 10),
      password: process.env.REDIS_PASSWORD,
    },
    
    logging: {
      level: process.env.LOG_LEVEL as 'error' | 'warn' | 'info' | 'debug',
    },
  });
}

// Exportar configuração singleton
export const config = loadConfig();

// Verificar se configuração mínima está presente
export function validateConfig(): void {
  const errors: string[] = [];
  
  if (!config.supabase.url) {
    errors.push('SUPABASE_URL is required');
  }
  if (!config.supabase.serviceRoleKey) {
    errors.push('SUPABASE_SERVICE_ROLE_KEY is required');
  }
  
  if (errors.length > 0) {
    console.warn('Configuration warnings:', errors.join(', '));
  }
}

export default config;