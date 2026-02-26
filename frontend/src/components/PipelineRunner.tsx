/**
 * PipelineRunner Component - Execute and visualize the 6-phase pipeline
 */

'use client';

import { useState } from 'react';
import {
  Upload,
  Youtube,
  FileText,
  Brain,
  Target,
  TrendingUp,
  Users,
  Play,
  Loader2,
  CheckCircle,
  Circle,
  ArrowRight,
} from 'lucide-react';
import { api } from '@/lib/api';
import clsx from 'clsx';

interface PipelineStep {
  id: number;
  name: string;
  description: string;
  status: 'pending' | 'running' | 'completed' | 'error';
  result?: string;
}

const initialSteps: PipelineStep[] = [
  { id: 1, name: 'Coleta', description: 'Capturar dados brutos', status: 'pending' },
  { id: 2, name: 'Extração', description: 'Extrair MIUs', status: 'pending' },
  { id: 3, name: 'Inferência', description: 'Inferir drivers psicológicos', status: 'pending' },
  { id: 4, name: 'Mapeamento', description: 'Mapear componentes', status: 'pending' },
  { id: 5, name: 'Perfil', description: 'Criar perfil agregado', status: 'pending' },
  { id: 6, name: 'Recomendação', description: 'Recomendar ferramentas', status: 'pending' },
];

interface PipelineRunnerProps {
  onComplete?: (result: { contentId: string; fragments: number; mius: number; drivers: number }) => void;
  mindId?: string;
}

export function PipelineRunner({ onComplete, mindId }: PipelineRunnerProps) {
  const [mode, setMode] = useState<'youtube' | 'text'>('text');
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [rawText, setRawText] = useState('');
  const [loading, setLoading] = useState(false);
  const [steps, setSteps] = useState<PipelineStep[]>(initialSteps);
  const [result, setResult] = useState<any>(null);

  const updateStep = (stepId: number, updates: Partial<PipelineStep>) => {
    setSteps((prev) =>
      prev.map((s) => (s.id === stepId ? { ...s, ...updates } : s))
    );
  };

  const runPipeline = async () => {
    if (mode === 'youtube' && !youtubeUrl) return;
    if (mode === 'text' && !rawText) return;

    setLoading(true);
    setSteps(initialSteps);

    let contentId = '';

    try {
      // Step 1: Collection
      updateStep(1, { status: 'running' });

      let textForInference = rawText;

      // Step 1: Collection - Criar conteúdo associado à mente
      if (mode === 'youtube') {
        const collectResult = await api.collectYoutube(youtubeUrl, mindId);
        contentId = collectResult.contentId;
        updateStep(1, { status: 'completed', result: `Vídeo coletado: ${collectResult.title}` });

        const fullContent = await api.getContent(contentId);
        textForInference = fullContent.raw_text;
      } else {
        // Criar conteúdo com mind_id no metadata se fornecido
        const content = await api.createContent({
          rawText,
          sourceType: 'article',
          metadata: mindId ? { mind_id: mindId } : undefined,
        });
        contentId = content.id;
        textForInference = rawText;
        updateStep(1, { status: 'completed', result: `${rawText.length} caracteres coletados` });
      }

      // Se mindId fornecido, usar pipeline completo que processa tudo
      if (mindId) {
        // Step 2-6: Pipeline completo para a mente
        updateStep(2, { status: 'running' });
        updateStep(3, { status: 'running' });
        updateStep(4, { status: 'running' });
        updateStep(5, { status: 'running' });
        updateStep(6, { status: 'running' });

        try {
          const pipelineResult = await fetch(
            `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3210/api'}/v1/pipeline/mind/${mindId}`,
            {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ maxSearchResults: 0 }), // Não buscar mais, já temos conteúdo
            }
          );

          if (pipelineResult.ok) {
            const result = await pipelineResult.json();

            // Step 2: Extraction
            updateStep(2, {
              status: 'completed',
              result: `${result.phases?.extraction?.fragments || 0} fragmentos, ${result.phases?.extraction?.mius || 0} MIUs`
            });

            // Step 3: Inference
            updateStep(3, {
              status: 'completed',
              result: `${result.phases?.inference?.drivers || 0} drivers identificados`
            });

            // Step 4: Mapping
            updateStep(4, {
              status: 'completed',
              result: `${result.phases?.mapping?.components || 0} componentes mapeados`
            });

            // Step 5: Profile
            updateStep(5, { status: 'completed', result: 'Perfil atualizado' });

            // Step 6: Recommendation
            updateStep(6, {
              status: 'completed',
              result: `${result.phases?.recommendation?.tools || 0} recomendações, ${result.phases?.recommendation?.gaps || 0} gaps`
            });

            const combinedResult = {
              contentId,
              fragments: result.phases?.extraction?.fragments || 0,
              mius: result.phases?.extraction?.mius || 0,
              drivers: result.phases?.inference?.drivers || 0,
            };
            setResult(combinedResult);
            onComplete?.(combinedResult);
            return;
          } else {
            throw new Error(`Pipeline failed: ${pipelineResult.statusText}`);
          }
        } catch (pipelineError) {
          console.error('Pipeline error:', pipelineError);
          updateStep(2, { status: 'error', result: String(pipelineError) });
          updateStep(3, { status: 'error' });
          updateStep(4, { status: 'error' });
          updateStep(5, { status: 'error' });
          updateStep(6, { status: 'error' });
          throw pipelineError;
        }
      } else {
        // Modo sem mente: apenas extração e inferência básica
        // Step 2: Extraction
        updateStep(2, { status: 'running' });
        const extractionResult = await api.extractMius(contentId);
        updateStep(2, {
          status: 'completed',
          result: `${extractionResult.fragments} fragmentos, ${extractionResult.mius} MIUs`
        });

        // Step 3: Inference (usa texto do conteúdo, não URL)
        updateStep(3, { status: 'running' });
        const pipelineResult = await api.runPipeline(textForInference);
        const driversCount = Array.isArray(pipelineResult?.drivers) ? pipelineResult.drivers.length : 0;
        updateStep(3, {
          status: 'completed',
          result: `${driversCount} drivers identificados`
        });

        // Skip steps 4-6 if no mind selected
        updateStep(4, { status: 'pending', result: 'Selecione uma mente' });
        updateStep(5, { status: 'pending', result: 'Selecione uma mente' });
        updateStep(6, { status: 'pending', result: 'Selecione uma mente' });

        const combinedResult = {
          contentId,
          fragments: extractionResult.fragments,
          mius: Array.isArray(pipelineResult?.mius) ? pipelineResult.mius.length : extractionResult.mius,
          drivers: Array.isArray(pipelineResult?.drivers) ? pipelineResult.drivers.length : 0,
        };
        setResult(combinedResult);
        onComplete?.(combinedResult);
        return;
      }
    } catch (error) {
      console.error('Pipeline error:', error);
      // Find the running step and mark as error
      const runningStep = steps.find((s) => s.status === 'running');
      if (runningStep) {
        updateStep(runningStep.id, { status: 'error', result: String(error) });
      }
      onComplete?.({ contentId, fragments: 0, mius: 0, drivers: 0 });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-card rounded-xl p-6 border border-border">
      <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
        <Play className="w-5 h-5 text-primary" />
        Pipeline de 6 Fases
      </h3>

      {/* Mode Toggle */}
      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setMode('youtube')}
          className={clsx(
            'flex-1 py-3 px-4 rounded-lg flex items-center justify-center gap-2 transition',
            mode === 'youtube'
              ? 'bg-red-500/20 text-red-400 border border-red-500/50'
              : 'bg-secondary text-muted-foreground border border-border hover:border-border/80'
          )}
        >
          <Youtube className="w-5 h-5" />
          YouTube
        </button>
        <button
          onClick={() => setMode('text')}
          className={clsx(
            'flex-1 py-3 px-4 rounded-lg flex items-center justify-center gap-2 transition',
            mode === 'text'
              ? 'bg-blue-500/20 text-blue-400 border border-blue-500/50'
              : 'bg-secondary text-muted-foreground border border-border hover:border-border/80'
          )}
        >
          <FileText className="w-5 h-5" />
          Texto
        </button>
      </div>

      {/* Input Area */}
      {mode === 'youtube' ? (
        <input
          type="text"
          placeholder="URL do vídeo do YouTube"
          value={youtubeUrl}
          onChange={(e) => setYoutubeUrl(e.target.value)}
          className="w-full bg-secondary border border-border rounded-lg px-4 py-3 mb-4 focus:outline-none focus:border-primary"
        />
      ) : (
        <textarea
          placeholder="Cole aqui o texto para análise cognitiva..."
          value={rawText}
          onChange={(e) => setRawText(e.target.value)}
          className="w-full h-40 bg-secondary border border-border rounded-lg px-4 py-3 mb-4 focus:outline-none focus:border-primary resize-none"
        />
      )}

      {/* Run Button */}
      <button
        onClick={runPipeline}
        disabled={loading || (mode === 'youtube' ? !youtubeUrl : !rawText)}
        className="w-full bg-primary hover:bg-primary/90 disabled:opacity-50 py-3 rounded-lg flex items-center justify-center gap-2 transition font-medium"
      >
        {loading ? (
          <>
            <Loader2 className="w-5 h-5 animate-spin" />
            Processando...
          </>
        ) : (
          <>
            <Play className="w-5 h-5" />
            Executar Pipeline
          </>
        )}
      </button>

      {/* Pipeline Steps Visualization */}
      <div className="mt-6">
        <div className="flex items-center justify-between">
          {steps.map((step, i) => (
            <div key={step.id} className="flex items-center">
              <div className="flex flex-col items-center">
                <div
                  className={clsx(
                    'w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all',
                    step.status === 'pending' && 'border-border bg-secondary text-muted-foreground',
                    step.status === 'running' && 'border-primary bg-primary/20 text-primary animate-pulse',
                    step.status === 'completed' && 'border-green-500 bg-green-500/20 text-green-400',
                    step.status === 'error' && 'border-red-500 bg-red-500/20 text-red-400'
                  )}
                >
                  {step.status === 'completed' ? (
                    <CheckCircle className="w-5 h-5" />
                  ) : step.status === 'running' ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <span className="text-sm font-bold">{step.id}</span>
                  )}
                </div>
                <span className="text-xs mt-2 text-muted-foreground">{step.name}</span>
                {step.result && (
                  <span className="text-xs mt-1 text-muted-foreground/60 text-center max-w-20 truncate">
                    {step.result}
                  </span>
                )}
              </div>
              {i < steps.length - 1 && (
                <ArrowRight className="w-4 h-4 text-border mx-2" />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Result */}
      {result && (
        <div className="mt-6 p-4 bg-secondary rounded-lg border border-border">
          <h4 className="font-medium mb-2">Resultado</h4>
          <div className="grid grid-cols-3 gap-4 text-center">
            <div>
              <p className="text-2xl font-bold text-primary">{result.fragments}</p>
              <p className="text-xs text-muted-foreground">Fragmentos</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-green-400">{result.mius}</p>
              <p className="text-xs text-muted-foreground">MIUs</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-blue-400">{result.drivers}</p>
              <p className="text-xs text-muted-foreground">Drivers</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default PipelineRunner;