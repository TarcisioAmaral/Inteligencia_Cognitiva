/**
 * CreateMindModal Component - Modal for creating a new mind with auto-collection option
 */

'use client';

import { useState } from 'react';
import { X, Brain, Loader2, Search, Sparkles } from 'lucide-react';
import { useStore } from '@/lib/store';
import { api } from '@/lib/api';
import clsx from 'clsx';

interface CreateMindModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (mindId: string) => void;
}

export function CreateMindModal({ isOpen, onClose, onSuccess }: CreateMindModalProps) {
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [description, setDescription] = useState('');
  const [twitterHandle, setTwitterHandle] = useState('');
  const [autoCollect, setAutoCollect] = useState(true);
  const [loading, setLoading] = useState(false);
  const [collecting, setCollecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [collectionStats, setCollectionStats] = useState<{
    webResults?: number;
    youtubeVideos?: number;
    youtubeTranscripts?: number;
    savedToDb?: number;
    twitter?: number;
    twitterMethod?: string;
  } | null>(null);

  const createMind = useStore((s) => s.createMind);

  // Auto-generate slug from name
  const handleNameChange = (value: string) => {
    setName(value);
    setSlug(
      value
        .toLowerCase()
        .replace(/\s+/g, '-')
        .replace(/[^a-z0-9-]/g, '')
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !slug) return;

    setLoading(true);
    setError(null);
    setStatus('Criando mente...');
    setCollectionStats(null);

    try {
      // Create the mind
      const mind = await createMind({ name, slug, description: description || undefined });
      setStatus('Mente criada!');

      // If auto-collect is enabled, search and collect content
      if (autoCollect) {
        setCollecting(true);
        setStatus('🔍 Buscando conteúdo na web e YouTube...');

        try {
          // Call the scraper to collect content (includes YouTube transcripts)
          const collectResult = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3210/api'}/v1/collect/person`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              personName: name,
              mindId: mind.id,
              maxResults: 10,
              includeYouTube: true,
            }),
          });

          if (collectResult.ok) {
            const data = await collectResult.json();
            setCollectionStats(data.stats || null);

            const stats = data.stats || {};
            const totalContent = data.contentsCollected || 0;
            const ytTranscripts = stats.youtubeTranscripts || 0;

            setStatus(`✅ Coletado: ${totalContent} fontes (${ytTranscripts} transcrições YouTube)`);

            // Run the full pipeline
            setStatus('⚙️ Executando pipeline de análise...');

            const pipelineResult = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3210/api'}/v1/pipeline/mind/${mind.id}`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ maxSearchResults: 10 }),
            });

            if (pipelineResult.ok) {
              setStatus('🎉 Pipeline completo! Perfil cognitivo gerado.');
            }
          } else {
            const errData = await collectResult.json();
            setStatus(`⚠️ Aviso: ${errData.message || 'Scraper não disponível'}`);
          }
        } catch (collectError) {
          console.error('Collection error:', collectError);
          setStatus('Mente criada. Clique em "Coletar" para buscar conteúdo.');
        }

        // Twitter Collection
        if (autoCollect) {
          try {
            const SCRAPER_URL = 'http://localhost:5000';
            const twitterResp = await fetch(`${SCRAPER_URL}/twitter/collect`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                personName: name,
                twitterHandle: twitterHandle || undefined,
                maxPosts: 100,
                includeReplies: true,
                includeRetweets: false,
                saveToDb: true,
                mindId: mind.id
              })
            });

            if (twitterResp.ok) {
              const twitterData = await twitterResp.json();
              setCollectionStats(prev => ({
                ...prev,
                twitter: (twitterData.stats?.total_tweets || 0) + (twitterData.stats?.total_replies || 0),
                twitterMethod: twitterData.method_used,
                savedToDb: (prev?.savedToDb || 0) + (twitterData.stats?.savedToDb || 0)
              }));
            }
          } catch (twitterErr) {
            console.error("Twitter collection error", twitterErr);
          }
        }

        setCollecting(false);
      }

      onSuccess?.(mind.id);

      // Close after a brief delay to show status
      setTimeout(() => {
        handleClose();
      }, autoCollect ? 2000 : 500);

    } catch (err) {
      setError(String(err));
      setStatus(null);
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    setName('');
    setSlug('');
    setDescription('');
    setTwitterHandle('');
    setError(null);
    setStatus(null);
    setAutoCollect(true);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={handleClose}
      />

      {/* Modal */}
      <div className="relative bg-card rounded-xl border border-border w-full max-w-md p-6 shadow-xl">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center">
              <Brain className="w-5 h-5 text-primary" />
            </div>
            <h2 className="text-xl font-bold">Nova Mente</h2>
          </div>
          <button
            onClick={handleClose}
            className="p-2 hover:bg-secondary rounded-lg transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Name */}
          <div>
            <label className="block text-sm text-muted-foreground mb-1">Nome *</label>
            <input
              type="text"
              value={name}
              onChange={(e) => handleNameChange(e.target.value)}
              placeholder="Ex: Elon Musk"
              className="w-full bg-secondary border border-border rounded-lg px-4 py-2 focus:outline-none focus:border-primary"
              required
            />
          </div>

          {/* Slug */}
          <div>
            <label className="block text-sm text-muted-foreground mb-1">Slug *</label>
            <div className="flex items-center bg-secondary border border-border rounded-lg overflow-hidden">
              <span className="px-3 text-muted-foreground/60">@</span>
              <input
                type="text"
                value={slug}
                onChange={(e) => setSlug(e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, ''))}
                placeholder="elon-musk"
                className="flex-1 bg-transparent py-2 pr-4 focus:outline-none"
                required
              />
            </div>
            <p className="text-xs text-muted-foreground/60 mt-1">
              Identificador único para a mente
            </p>
          </div>

          {/* Description */}
          <div>
            <label className="block text-sm text-muted-foreground mb-1">Descrição</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Breve descrição da mente..."
              rows={3}
              className="w-full bg-secondary border border-border rounded-lg px-4 py-2 focus:outline-none focus:border-primary resize-none"
            />
          </div>

          {/* Twitter Handle */}
          <div>
            <label className="block text-sm text-muted-foreground mb-1">Handle Twitter/X (opcional)</label>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-muted-foreground">@</span>
              <input
                type="text"
                placeholder="elonmusk"
                value={twitterHandle}
                onChange={(e) => setTwitterHandle(e.target.value)}
                className="flex-1 bg-secondary border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary"
              />
            </div>
            <p className="text-xs text-muted-foreground/60 mt-1">
              Deixe vazio para busca automática por nome
            </p>
          </div>

          {/* Auto-collect toggle */}
          <div className="flex items-center gap-3 p-3 bg-secondary rounded-lg border border-border">
            <div className="flex items-center justify-center w-8 h-8 rounded-full bg-primary/20">
              <Sparkles className="w-4 h-4 text-primary" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-medium">Coleta Automática</p>
              <p className="text-xs text-muted-foreground">
                Buscar conteúdo na web e executar pipeline completa
              </p>
            </div>
            <button
              type="button"
              onClick={() => setAutoCollect(!autoCollect)}
              className={clsx(
                'w-12 h-6 rounded-full transition-colors relative',
                autoCollect ? 'bg-primary' : 'bg-muted'
              )}
            >
              <div
                className={clsx(
                  'absolute top-1 w-4 h-4 rounded-full bg-white transition-transform',
                  autoCollect ? 'translate-x-7' : 'translate-x-1'
                )}
              />
            </button>
          </div>

          {/* Status */}
          {status && (
            <div className="p-3 bg-primary/20 border border-primary/50 rounded-lg text-primary text-sm flex items-center gap-2">
              {collecting ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Search className="w-4 h-4" />
              )}
              {status}
            </div>
          )}

          {/* Collection Stats */}
          {collectionStats && (
            <div className="p-3 bg-secondary rounded-lg border border-border">
              <p className="text-xs text-muted-foreground mb-2">Estatísticas de Coleta:</p>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {collectionStats.webResults !== undefined && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Web:</span>
                    <span className="text-primary">{collectionStats.webResults}</span>
                  </div>
                )}
                {collectionStats.youtubeVideos !== undefined && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">YouTube:</span>
                    <span className="text-red-400">{collectionStats.youtubeVideos}</span>
                  </div>
                )}
                {collectionStats.youtubeTranscripts !== undefined && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Transcrições:</span>
                    <span className="text-green-400">{collectionStats.youtubeTranscripts}</span>
                  </div>
                )}
                {collectionStats.savedToDb !== undefined && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Salvos:</span>
                    <span className="text-blue-400">{collectionStats.savedToDb}</span>
                  </div>
                )}
                {collectionStats.twitter !== undefined && (
                  <div className="flex justify-between col-span-2 border-t border-border pt-1 mt-1">
                    <span className="text-muted-foreground/60">Twitter:</span>
                    <span className="flex items-center gap-2">
                      <span className="text-white">{collectionStats.twitter}</span>
                      {collectionStats.twitterMethod && (
                        <span className="text-[10px] uppercase px-1 rounded bg-muted text-muted-foreground">
                          {collectionStats.twitterMethod === 'api' ? 'API' : 'SCRAPER'}
                        </span>
                      )}
                    </span>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="p-3 bg-red-500/20 border border-red-500/50 rounded-lg text-red-400 text-sm">
              {error}
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={handleClose}
              className="flex-1 py-2 bg-secondary hover:bg-secondary/80 rounded-lg transition"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading || !name || !slug}
              className={clsx(
                'flex-1 py-2 rounded-lg flex items-center justify-center gap-2 transition',
                loading ? 'bg-primary/50' : 'bg-primary hover:bg-primary/90'
              )}
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  {collecting ? 'Processando...' : 'Criando...'}
                </>
              ) : (
                <>
                  {autoCollect ? (
                    <>
                      <Search className="w-4 h-4" />
                      Criar e Coletar
                    </>
                  ) : (
                    'Criar Mente'
                  )}
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default CreateMindModal;