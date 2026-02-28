/**
 * CognitiveProfile Component - Visualizes a mind's cognitive profile
 * UX: Empathetic data visualization with micro-interactions and meaningful empty states
 */

'use client';

import { Brain, Target, TrendingUp, AlertTriangle, CheckCircle, Loader2, Sparkles, Database } from 'lucide-react';
import { ProfileAggregated, ComponentScore, RecommendedTool, GapAnalysis } from '@/lib/api';
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Cell,
} from 'recharts';
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from '@/components/ui/chart';
import clsx from 'clsx';

interface CognitiveProfileProps {
  profile: ProfileAggregated | null;
  componentScores: Array<{ systemName: string; components: ComponentScore[] }>;
  recommendations: RecommendedTool[];
  gaps: GapAnalysis[];
  onRunRecommendation?: () => void;
  onUpdateData?: () => void;
  onMapMind?: () => void;
  isLoading?: boolean;
  isUpdatingData?: boolean;
  isRunningRecommendations?: boolean;
}

// Category colors for drivers
const CATEGORY_COLORS: Record<string, string> = {
  motivational: '#f59e0b',
  cognitive: '#3b82f6',
  emotional: '#ef4444',
  behavioral: '#10b981',
  social: '#8b5cf6',
  existential: '#ec4899',
};

// Dynamic driver bar colors (gradient-based)
const DRIVER_COLORS = [
  '#6366f1', '#818cf8', '#a78bfa', '#c4b5fd',
  '#7c3aed', '#8b5cf6', '#a855f7', '#c084fc',
  '#6d28d9', '#7e22ce',
];

// Severity colors
const SEVERITY_COLORS: Record<string, string> = {
  low: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50',
  medium: 'bg-orange-500/20 text-orange-400 border-orange-500/50',
  high: 'bg-red-500/20 text-red-400 border-red-500/50',
  critical: 'bg-red-700/20 text-red-300 border-red-700/50',
};

const SEVERITY_LABELS: Record<string, string> = {
  low: 'Baixo',
  medium: 'Médio',
  high: 'Alto',
  critical: 'Crítico',
};

// Chart configurations for shadcn ChartContainer
const radarChartConfig = {
  score: {
    label: "Score",
    color: "hsl(var(--chart-1))",
  },
} satisfies ChartConfig;

const driverChartConfig = {
  strength: {
    label: "Força",
    color: "hsl(var(--chart-2))",
  },
} satisfies ChartConfig;

export function CognitiveProfile({
  profile,
  componentScores,
  recommendations,
  gaps,
  onRunRecommendation,
  onUpdateData,
  onMapMind,
  isLoading = false,
  isUpdatingData = false,
  isRunningRecommendations = false,
}: CognitiveProfileProps) {
  if (isLoading) {
    return (
      <div className="bg-card rounded-xl p-12 border border-border flex flex-col items-center justify-center min-h-[400px] animate-pulse">
        <Loader2 className="w-10 h-10 text-primary animate-spin mb-4" />
        <p className="text-muted-foreground text-lg">Carregando perfil cognitivo...</p>
        <p className="text-muted-foreground/60 text-sm mt-2">Analisando dados da mente</p>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="bg-card rounded-xl p-12 border border-border text-center min-h-[400px] flex flex-col items-center justify-center">
        <Brain className="w-16 h-16 text-muted-foreground/40 mx-auto mb-4" />
        <p className="text-muted-foreground text-lg">Selecione uma mente para visualizar o perfil cognitivo</p>
        <p className="text-muted-foreground/60 text-sm mt-2">Clique em uma mente na barra lateral</p>
      </div>
    );
  }

  // Prepare radar chart data from componentScores (real API data)
  const radarData = componentScores[0]?.components.map((c) => ({
    name: c.componentName || (c as any).component || 'Unknown',
    score: c.score,
    fullMark: 100,
  })) || [];

  // Prepare driver bar chart data - handle both string[] and {name, strength}[] formats
  const driverData = (profile.drivers || []).slice(0, 10).map((d: any, i: number) => {
    if (typeof d === 'string') {
      // API returns string[] — assign descending strength based on position
      return { name: d, strength: Math.max(90 - (i * 8), 30) };
    }
    return { name: d.name, strength: Math.round(d.strength * 100) };
  });

  // Deduplicate gaps by gapType
  const uniqueGaps = gaps.reduce<GapAnalysis[]>((acc, gap) => {
    if (!acc.find(g => g.gapType === gap.gapType)) {
      acc.push(gap);
    }
    return acc;
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-card rounded-xl p-6 border border-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-2xl font-bold">{profile.name}</h2>
            <p className="text-muted-foreground">@{profile.slug}</p>
          </div>
          <div className="flex gap-2">
            {onUpdateData && (
              <button
                onClick={onUpdateData}
                disabled={isUpdatingData}
                className="px-4 py-2 border border-primary/20 hover:bg-primary/5 text-primary rounded-lg flex items-center gap-2 transition-all duration-200 disabled:opacity-50"
                title="Coletar novos dados e atualizar perfil"
              >
                {isUpdatingData ? <Loader2 className="w-4 h-4 animate-spin" /> : <Database className="w-4 h-4" />}
                {isUpdatingData ? 'Atualizando...' : 'Atualizar Dados'}
              </button>
            )}
            {onRunRecommendation && (
              <button
                onClick={onRunRecommendation}
                disabled={isRunningRecommendations}
                className="px-4 py-2 bg-primary hover:bg-primary/90 text-primary-foreground rounded-lg flex items-center gap-2 transition-all duration-200 hover:scale-105 active:scale-95 disabled:opacity-50 disabled:hover:scale-100"
              >
                {isRunningRecommendations ? <Loader2 className="w-4 h-4 animate-spin" /> : <TrendingUp className="w-4 h-4" />}
                {isRunningRecommendations ? 'Processando...' : 'Atualizar Recomendações'}
              </button>
            )}
          </div>
        </div>

        {/* Obsessions */}
        {profile.obsessions?.length > 0 && (
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-muted-foreground mb-2">OBSESSÕES</h3>
            <div className="flex flex-wrap gap-2">
              {profile.obsessions.map((obsession, i) => (
                <span
                  key={i}
                  className="px-3 py-1 bg-primary/20 text-primary rounded-full text-sm"
                >
                  {obsession}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Values */}
        {Object.keys(profile.values || {}).length > 0 && (
          <div>
            <h3 className="text-sm font-semibold text-muted-foreground mb-2">VALORES</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {Object.entries(profile.values).slice(0, 8).map(([key, value], i) => (
                <div key={i} className="bg-secondary rounded-lg p-3">
                  <p className="text-xs text-muted-foreground">{key}</p>
                  <p className="font-medium truncate">{String(value)}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Component Radar Chart — powered by shadcn ChartContainer */}
        <div className="bg-card rounded-xl p-6 border border-border relative overflow-hidden">
          {/* Subtle glow background */}
          <div className="absolute -top-20 -right-20 w-40 h-40 bg-[hsl(259,47%,51%)] opacity-[0.04] rounded-full blur-3xl pointer-events-none" />
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2 relative z-10">
            <Target className="w-5 h-5 text-primary" />
            Componentes Cognitivos
            {radarData.length > 0 && (
              <span className="text-xs bg-primary/20 text-primary px-2 py-0.5 rounded-full">
                {radarData.length} componentes
              </span>
            )}
          </h3>
          {radarData.length > 0 && radarData.some(item => item.score > 0) ? (
            <>
              <ChartContainer
                config={radarChartConfig}
                className="mx-auto aspect-square h-80 relative z-10"
              >
                <RadarChart cx="50%" cy="50%" outerRadius="70%" data={radarData}>
                  <defs>
                    <linearGradient id="radarGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="hsl(258, 90%, 66%)" stopOpacity={0.6} />
                      <stop offset="100%" stopColor="hsl(259, 47%, 51%)" stopOpacity={0.15} />
                    </linearGradient>
                    <filter id="radarGlow">
                      <feGaussianBlur stdDeviation="2" result="blur" />
                      <feMerge>
                        <feMergeNode in="blur" />
                        <feMergeNode in="SourceGraphic" />
                      </feMerge>
                    </filter>
                  </defs>
                  <PolarGrid
                    stroke="hsl(0, 0%, 15%)"
                    strokeDasharray="3 3"
                    strokeOpacity={0.6}
                  />
                  <PolarAngleAxis
                    dataKey="name"
                    tick={{ fill: 'hsl(0, 0%, 63%)', fontSize: 11, fontWeight: 500 }}
                    tickFormatter={(value) => value.length > 14 ? `${value.slice(0, 12)}…` : value}
                  />
                  <PolarRadiusAxis
                    angle={90}
                    domain={[0, 100]}
                    tick={{ fill: 'hsl(0, 0%, 40%)', fontSize: 9 }}
                    tickCount={5}
                    axisLine={false}
                  />
                  <Radar
                    name="Score"
                    dataKey="score"
                    stroke="hsl(258, 90%, 66%)"
                    fill="url(#radarGradient)"
                    fillOpacity={1}
                    strokeWidth={2.5}
                    dot={{
                      r: 4,
                      fill: 'hsl(258, 90%, 66%)',
                      stroke: 'hsl(259, 47%, 51%)',
                      strokeWidth: 2,
                    }}
                    activeDot={{
                      r: 6,
                      fill: 'hsl(258, 90%, 76%)',
                      stroke: 'hsl(258, 90%, 66%)',
                      strokeWidth: 2,
                    }}
                    filter="url(#radarGlow)"
                  />
                  <ChartTooltip
                    content={
                      <ChartTooltipContent
                        className="backdrop-blur-xl bg-background/85 border-border/30 shadow-2xl"
                        formatter={(value, name) => (
                          <div className="flex items-center gap-2">
                            <div
                              className="h-2.5 w-2.5 shrink-0 rounded-[2px]"
                              style={{ background: 'linear-gradient(135deg, hsl(259, 47%, 51%), hsl(258, 90%, 66%))' }}
                            />
                            <span className="text-muted-foreground">Score</span>
                            <span className="font-mono font-medium text-foreground tabular-nums ml-auto">
                              {Math.round(value as number)}%
                            </span>
                          </div>
                        )}
                      />
                    }
                  />
                </RadarChart>
              </ChartContainer>
              {/* Component Score List */}
              <div className="mt-4 grid grid-cols-2 gap-2 relative z-10">
                {radarData.map((component, i) => (
                  <div
                    key={i}
                    className="group flex items-center gap-2 bg-secondary rounded-lg px-3 py-2 text-sm transition-all duration-200 hover:bg-secondary/80 hover:border-primary/30 border border-transparent"
                  >
                    <span className="text-muted-foreground truncate flex-1" title={component.name}>
                      {component.name.length > 15 ? `${component.name.slice(0, 13)}…` : component.name}
                    </span>
                    <div className="flex items-center gap-2 ml-auto">
                      <div className="w-12 h-1.5 bg-border rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all duration-500"
                          style={{
                            width: `${Math.round(component.score)}% `,
                            background: `linear - gradient(90deg, hsl(259, 47 %, 51 %), hsl(258, 90 %, 66 %))`,
                          }}
                        />
                      </div>
                      <span className="text-primary font-semibold tabular-nums w-9 text-right">
                        {Math.round(component.score)}%
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center py-12 relative z-10">
              <div className="w-16 h-16 rounded-full bg-secondary flex items-center justify-center mb-4">
                <Target className="w-8 h-8 text-muted-foreground" />
              </div>
              <p className="text-foreground/70 font-medium">Análise pendente</p>
              <p className="text-muted-foreground text-sm mt-2 mb-4">Dados insuficientes para gerar o gráfico radar</p>
              {onMapMind && (
                <button
                  onClick={onMapMind}
                  className="px-4 py-2 bg-primary text-primary-foreground hover:bg-primary/90 rounded-lg transition-all duration-200 flex items-center gap-2 hover:scale-105 active:scale-95"
                >
                  <Target className="w-4 h-4" />
                  Mapear Componentes
                </button>
              )}
            </div>
          )}
        </div>

        {/* Drivers Bar Chart — powered by shadcn ChartContainer */}
        <div className="bg-card rounded-xl p-6 border border-border">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Brain className="w-5 h-5 text-primary" />
            Drivers Psicológicos
            {driverData.length > 0 && (
              <span className="text-xs bg-primary/20 text-primary px-2 py-0.5 rounded-full">
                {driverData.length} identificados
              </span>
            )}
          </h3>
          {driverData.length > 0 ? (
            <ChartContainer config={driverChartConfig} className="h-80">
              <BarChart data={driverData} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(0, 0%, 15%)" />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  tick={{ fill: 'hsl(0, 0%, 63%)', fontSize: 11 }}
                  tickFormatter={(v) => `${v}% `}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  tick={{ fill: 'hsl(0, 0%, 63%)', fontSize: 11 }}
                  width={120}
                />
                <ChartTooltip
                  content={
                    <ChartTooltipContent
                      className="backdrop-blur-xl bg-background/85 border-border/30 shadow-2xl"
                      formatter={(value) => (
                        <div className="flex items-center gap-2">
                          <span className="text-muted-foreground">Força</span>
                          <span className="font-mono font-medium text-foreground tabular-nums ml-auto">
                            {value}%
                          </span>
                        </div>
                      )}
                    />
                  }
                />
                <Bar dataKey="strength" radius={[0, 6, 6, 0]} animationDuration={800}>
                  {driverData.map((_entry: any, index: number) => (
                    <Cell
                      key={`cell - ${index} `}
                      fill={DRIVER_COLORS[index % DRIVER_COLORS.length]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ChartContainer>
          ) : (
            <div className="flex flex-col items-center justify-center py-12">
              <Brain className="w-12 h-12 text-muted-foreground/40 mb-4" />
              <p className="text-muted-foreground font-medium">Nenhum driver identificado</p>
              <p className="text-muted-foreground/60 text-sm mt-2">Colete mais conteúdo para inferir drivers</p>
            </div>
          )}
        </div>
      </div>

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <div className="bg-card rounded-xl p-6 border border-border">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-500" />
            Ferramentas Recomendadas
            <span className="text-xs bg-green-500/20 text-green-300 px-2 py-0.5 rounded-full">
              {recommendations.length}
            </span>
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {recommendations.slice(0, 6).map((rec, i) => (
              <div
                key={i}
                className="bg-secondary rounded-lg p-4 border border-border hover:border-primary/50 transition-all duration-200 hover:shadow-lg hover:shadow-primary/5"
              >
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium">{rec.toolName}</h4>
                  <span className="text-sm text-primary font-semibold">
                    {Math.round(rec.score * 100)}%
                  </span>
                </div>
                {rec.category && (
                  <span className="text-xs px-2 py-1 bg-primary/20 text-primary rounded-full">
                    {rec.category}
                  </span>
                )}
                <p className="text-sm text-muted-foreground mt-2">{rec.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Development Gaps */}
      {uniqueGaps.length > 0 && (
        <div className="bg-card rounded-xl p-6 border border-border">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-yellow-500" />
            Gaps de Desenvolvimento
            <span className="text-xs bg-yellow-500/20 text-yellow-300 px-2 py-0.5 rounded-full">
              {uniqueGaps.length}
            </span>
          </h3>
          <div className="space-y-3">
            {uniqueGaps.map((gap, i) => (
              <div
                key={i}
                className={clsx(
                  'rounded-lg p-4 border transition-all duration-200 hover:scale-[1.01]',
                  SEVERITY_COLORS[gap.severity]
                )}
              >
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium">{gap.gapType}</h4>
                  <span className="text-xs uppercase font-semibold px-2 py-1 rounded bg-background/30">
                    {SEVERITY_LABELS[gap.severity] || gap.severity}
                  </span>
                </div>
                <p className="text-sm opacity-80">{gap.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default CognitiveProfile;