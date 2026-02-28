/**
 * CreateMindModal Component - Modal for creating a new mind with auto-collection option
 */

'use client';

import { useState } from 'react';
import { X, Brain, Loader2, Search, Sparkles, ChevronDown, ChevronUp } from 'lucide-react';
import { useStore } from '@/lib/store';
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

  // Advanced Settings (Cookies)
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [instaCookie, setInstaCookie] = useState('');
  const [twitterCookie, setTwitterCookie] = useState('');
  const [linkedinCookie, setLinkedinCookie] = useState('');

  const [autoCollect, setAutoCollect] = useState(true);
  const [loading, setLoading] = useState(false);
  const [collecting, setCollecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [collectionStats, setCollectionStats] = useState<{
    youtube?: number;
    web?: number;
    reddit?: number;
    podcast?: number;
    twitter?: number;
    instagram?: number;
    linkedin?: number;
    savedToDb?: number;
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
        setStatus('🔍 Realizando DeepSearch V2 (Youtube, Web, Sociais)...');

        try {
          // Prepare cookies if provided
          const userCookies: Record<string, string> = {};
          if (instaCookie) userCookies.instagram = `sessionid=${instaCookie.replace('sessionid=', '')}`;
          if (linkedinCookie) userCookies.linkedin = `li_at=${linkedinCookie.replace('li_at=', '')}`;
          if (twitterCookie) userCookies.twitter = twitterCookie; // auth_token=...; ct0=...

          // Call the scraper to collect content
          const collectResult = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3210/api'}/v1/collect/person`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              personName: name,
              mindId: mind.id,
              maxResults: 50,
              userCookies: Object.keys(userCookies).length > 0 ? userCookies : undefined,
              sources: ["youtube", "web", "podcast", "reddit", "twitter", "instagram", "linkedin"]
            }),
          });

          if (collectResult.ok) {
            const data = await collectResult.json();

            // Expected backend stats mapping from V2
            setCollectionStats({
              youtube: data.stats?.by_source?.youtube || 0,
              web: data.stats?.by_source?.web || 0,
              reddit: data.stats?.by_source?.reddit || 0,
              podcast: data.stats?.by_source?.podcast || 0,
              twitter: data.stats?.by_source?.twitter || 0,
              instagram: data.stats?.by_source?.instagram || 0,
              linkedin: data.stats?.by_source?.linkedin || 0,
              savedToDb: data.contentsCollected || 0
            });

            const totalContent = data.contentsCollected || 0;
            setStatus(`✅ DeepSearch Concluído: ${totalContent} itens coletados e salvos.`);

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

        setCollecting(false);
      }

      onSuccess?.(mind.id);

      // Close after a brief delay to show status
      setTimeout(() => {
        handleClose();
      }, autoCollect ? 2500 : 500);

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
    setInstaCookie('');
    setLinkedinCookie('');
    setTwitterCookie('');
    setShowAdvanced(false);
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
        className="absolute inset-0 bg-black/60 backdrop-blur-sm overflow-y-auto"
        onClick={handleClose}
      />

      {/* Modal */}
      <div className="relative bg-card rounded-xl border border-border w-full max-w-md p-6 shadow-xl my-8 z-10 max-h-[90vh] overflow-y-auto custom-scrollbar">
        {/* Header */}
        <div className="flex items-center justify-between mb-6 sticky top-0 bg-card z-20 pb-2">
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
              rows={2}
              className="w-full bg-secondary border border-border rounded-lg px-4 py-2 focus:outline-none focus:border-primary resize-none"
            />
          </div>

          {/* Auto-collect toggle */}
          <div className="flex items-center gap-3 p-3 bg-secondary rounded-lg border border-border">
            <div className="flex items-center justify-center w-8 h-8 rounded-full bg-primary/20">
              <Sparkles className="w-4 h-4 text-primary" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-medium">DeepSearch V2 Coleta</p>
              <p className="text-xs text-muted-foreground">
                Buscar conteúdo multi-plataforma e criar perfil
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

          {/* Advanced Scraping Options */}
          {autoCollect && (
            <div className="border border-border rounded-lg overflow-hidden">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="w-full bg-secondary/50 p-3 flex items-center justify-between text-sm font-medium hover:bg-secondary transition"
              >
                Configurações Avançadas de Busca
                {showAdvanced ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>

              {showAdvanced && (
                <div className="p-4 space-y-4 bg-card text-sm">
                  <p className="text-xs text-muted-foreground mb-2">Para coleta otimizada em redes fechadas, forneça seus cookies de sessão.</p>

                  <div>
                    <label className="block text-muted-foreground mb-1">Instagram Session ID (<code className="text-[10px] bg-secondary px-1">sessionid</code>)</label>
                    <input
                      type="password"
                      value={instaCookie}
                      onChange={(e) => setInstaCookie(e.target.value)}
                      placeholder="Colar sessionid aqui..."
                      className="w-full bg-secondary border border-border rounded px-3 py-1.5 focus:outline-none focus:border-primary font-mono text-xs"
                    />
                  </div>

                  <div>
                    <label className="block text-muted-foreground mb-1">LinkedIn Cookie (<code className="text-[10px] bg-secondary px-1">li_at</code>)</label>
                    <input
                      type="password"
                      value={linkedinCookie}
                      onChange={(e) => setLinkedinCookie(e.target.value)}
                      placeholder="Colar li_at aqui..."
                      className="w-full bg-secondary border border-border rounded px-3 py-1.5 focus:outline-none focus:border-primary font-mono text-xs"
                    />
                  </div>

                  <div>
                    <label className="block text-muted-foreground mb-1">Twitter Cookies (<code className="text-[10px] bg-secondary px-1">auth_token=...; ct0=...</code>)</label>
                    <input
                      type="password"
                      value={twitterCookie}
                      onChange={(e) => setTwitterCookie(e.target.value)}
                      placeholder="auth_token=XXX; ct0=YYY"
                      className="w-full bg-secondary border border-border rounded px-3 py-1.5 focus:outline-none focus:border-primary font-mono text-xs"
                    />
                  </div>
                </div>
              )}
            </div>
          )}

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
              <p className="text-xs text-muted-foreground mb-2">Resultados DeepSearch V2:</p>
              <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
                {collectionStats.youtube !== undefined && collectionStats.youtube > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">YouTube:</span>
                    <span className="text-red-400">{collectionStats.youtube}</span>
                  </div>
                )}
                {collectionStats.web !== undefined && collectionStats.web > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Artigos Web:</span>
                    <span className="text-blue-400">{collectionStats.web}</span>
                  </div>
                )}
                {collectionStats.reddit !== undefined && collectionStats.reddit > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Reddit:</span>
                    <span className="text-orange-400">{collectionStats.reddit}</span>
                  </div>
                )}
                {collectionStats.podcast !== undefined && collectionStats.podcast > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Podcasts:</span>
                    <span className="text-purple-400">{collectionStats.podcast}</span>
                  </div>
                )}
                {collectionStats.twitter !== undefined && collectionStats.twitter > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Twitter/X:</span>
                    <span className="text-blue-300">{collectionStats.twitter}</span>
                  </div>
                )}
                {collectionStats.instagram !== undefined && collectionStats.instagram > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">Instagram:</span>
                    <span className="text-pink-400">{collectionStats.instagram}</span>
                  </div>
                )}
                {collectionStats.linkedin !== undefined && collectionStats.linkedin > 0 && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground/60">LinkedIn:</span>
                    <span className="text-blue-600">{collectionStats.linkedin}</span>
                  </div>
                )}
                {collectionStats.savedToDb !== undefined && (
                  <div className="flex justify-between col-span-2 border-t border-border pt-2 mt-1">
                    <span className="text-muted-foreground font-medium">Total Consolidado Salvo:</span>
                    <span className="text-green-400 font-bold">{collectionStats.savedToDb} items</span>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="p-3 bg-red-500/20 border border-red-500/50 rounded-lg text-red-400 text-sm overflow-hidden break-words">
              {error}
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2 sticky bottom-0 bg-card pb-2 z-20">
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
                  {collecting ? 'Analisando...' : 'Criando...'}
                </>
              ) : (
                <>
                  {autoCollect ? (
                    <>
                      <Search className="w-4 h-4" />
                      Extrair Cérebro
                    </>
                  ) : (
                    'Criar Apenas'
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