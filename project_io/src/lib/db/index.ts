/**
 * Database Client - Simplified for development
 */

import { createClient } from '@supabase/supabase-js';
import { config } from '../../config/index';

// Simple JSON type
export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[];

// Use any for flexibility during development
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyClient = ReturnType<typeof createClient<any>>;

// Singleton
let supabaseClient: AnyClient | null = null;

export function getSupabaseClient(): AnyClient {
  if (!supabaseClient) {
    if (!config.supabase.url || !config.supabase.serviceRoleKey) {
      throw new Error('Supabase URL and Service Role Key are required');
    }
    supabaseClient = createClient(
      config.supabase.url,
      config.supabase.serviceRoleKey,
      {
        auth: {
          autoRefreshToken: false,
          persistSession: false,
        },
      }
    );
  }
  return supabaseClient;
}

export function resetSupabaseClient(): void {
  supabaseClient = null;
}

export default getSupabaseClient;