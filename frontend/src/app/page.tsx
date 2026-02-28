'use client';

import { useEffect, useState } from 'react';
import {
  Brain,
  Youtube,
  FileText,
  Users,
  BarChart3,
  Settings,
  Plus,
  Search,
  Loader2,
  Menu,
  X,
  Database,
  Zap,
  Trash2,
  Wrench,
  Tag,
  Sparkles,
} from 'lucide-react';

import { useStore } from '@/lib/store';
import { MindCard } from '@/components/MindCard';
import { CognitiveProfile } from '@/components/CognitiveProfile';
import { PipelineRunner } from '@/components/PipelineRunner';
import { CreateMindModal } from '@/components/CreateMindModal';
import { api } from '@/lib/api';
import clsx from 'clsx';

export default function Home() {
  const {
    minds,
    selectedMind,
    mindProfile,
    profileLoading,
    mindsLoading,
    contents,
    contentsLoading,
    drivers,
    recommendations,
    gaps,
    componentScores,
    stats,
    tools,
    toolsLoading,
    fetchMinds,
    selectMind,
    fetchMindProfile,
    fetchContents,
    fetchDrivers,
    fetchStats,
    fetchRecommendations,
    fetchGaps,
    fetchComponentScores,
    fetchTools,
    mapMind,
    runRecommendation,
    updateMindData,
    deleteMind,
    isUpdatingData,
    isRunningRecommendations,
    mindProfiles,
  } = useStore();

  const [toolsSearchQuery, setToolsSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  // Fetch initial data
  useEffect(() => {
    fetchMinds();
    fetchContents(20);
    fetchDrivers();
    fetchStats();
  }, [fetchMinds, fetchContents, fetchDrivers, fetchStats]);

  // Fetch tools when tools tab is opened
  useEffect(() => {
    if (activeTab === 'tools' && tools.length === 0) {
      fetchTools();
    }
  }, [activeTab, tools.length, fetchTools]);

  // Fetch profile data when mind is selected
  useEffect(() => {
    if (selectedMind) {
      fetchMindProfile(selectedMind.id);
      fetchComponentScores(selectedMind.id);
      fetchRecommendations(selectedMind.id);
      fetchGaps(selectedMind.id);
    }
  }, [selectedMind, fetchMindProfile, fetchComponentScores, fetchRecommendations, fetchGaps]);

  // Filter minds by search
  const filteredMinds = minds.filter(
    (m) =>
      m.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.slug.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleSelectMind = (mind: typeof selectedMind) => {
    selectMind(mind);
    setActiveTab('profile');
  };

  const handleRunRecommendation = async () => {
    if (selectedMind) {
      await runRecommendation(selectedMind.id);
    }
  };

  const handleUpdateMindData = async () => {
    if (selectedMind) {
      if (confirm('Deseja coletar novos dados e atualizar o perfil desta mente? Isso pode levar alguns minutos.')) {
        await updateMindData(selectedMind.id);
      }
    }
  };

  const handleMapMind = async () => {
    if (selectedMind) {
      await mapMind(selectedMind.id);
    }
  };

  const handleDeleteMind = async (mind: typeof selectedMind, e: React.MouseEvent) => {
    e.stopPropagation();
    if (mind && confirm(`Tem certeza que deseja excluir a mente "${mind.name}"?`)) {
      await deleteMind(mind.id);
    }
  };

  return (
    <main className="min-h-screen bg-background text-foreground flex">
      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed left-0 top-0 h-full bg-card border-r border-border z-40 transition-all duration-300',
          sidebarOpen ? 'w-72' : 'w-0 -translate-x-full'
        )}
      >
        <div className="p-4 h-full flex flex-col">
          {/* Logo */}
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary to-primary/60 flex items-center justify-center">
              <Brain className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-lg">PROJECT_IO</h1>
              <p className="text-xs text-muted-foreground">Clonagem Cognitiva</p>
            </div>
          </div>

          {/* Search */}
          <div className="relative mb-4">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground/60" />
            <input
              type="text"
              placeholder="Buscar mentes..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-secondary border border-border rounded-lg pl-10 pr-4 py-2 text-sm focus:outline-none focus:border-primary"
            />
          </div>

          {/* Minds List */}
          <div className="flex-1 overflow-y-auto">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-muted-foreground uppercase">
                Mentes ({filteredMinds.length})
              </span>
              <button
                onClick={() => setCreateModalOpen(true)}
                className="p-1 hover:bg-secondary rounded transition"
              >
                <Plus className="w-4 h-4" />
              </button>
            </div>

            {mindsLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="w-6 h-6 animate-spin text-primary" />
              </div>
            ) : filteredMinds.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground/60">
                <Brain className="w-8 h-8 mx-auto mb-2 opacity-50" />
                <p className="text-sm">Nenhuma mente encontrada</p>
              </div>
            ) : (
              <div className="space-y-2">
                {filteredMinds.map((mind) => (
                  <div
                    key={mind.id}
                    className={clsx(
                      'group flex items-center gap-2 p-3 rounded-lg transition cursor-pointer',
                      selectedMind?.id === mind.id
                        ? 'bg-primary/20 border border-primary/50'
                        : 'hover:bg-secondary border border-transparent'
                    )}
                    onClick={() => handleSelectMind(mind)}
                  >
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary to-primary/60 flex items-center justify-center text-sm font-bold shrink-0">
                      {mind.name.charAt(0).toUpperCase()}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium truncate">{mind.name}</p>
                      <p className="text-xs text-muted-foreground">@{mind.slug}</p>
                    </div>
                    <button
                      onClick={(e) => handleDeleteMind(mind, e)}
                      className="p-1.5 opacity-0 group-hover:opacity-100 hover:bg-red-500/20 hover:text-red-400 rounded transition shrink-0"
                      title="Excluir mente"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="pt-4 border-t border-border">
            <p className="text-xs text-muted-foreground/60 text-center">
              IP Personalização © 2024
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div
        className={clsx(
          'flex-1 transition-all duration-300',
          sidebarOpen ? 'ml-72' : 'ml-0'
        )}
      >
        {/* Header */}
        <header className="sticky top-0 z-30 bg-card/80 backdrop-blur-sm border-b border-border">
          <div className="container mx-auto px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="p-2 hover:bg-secondary rounded-lg transition"
              >
                {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>

              {/* Tabs */}
              <nav className="flex items-center gap-1">
                <TabButton
                  active={activeTab === 'dashboard'}
                  onClick={() => setActiveTab('dashboard')}
                  icon={<BarChart3 className="w-4 h-4" />}
                  label="Dashboard"
                />
                <TabButton
                  active={activeTab === 'collect'}
                  onClick={() => setActiveTab('collect')}
                  icon={<Database className="w-4 h-4" />}
                  label="Coletar"
                />
                <TabButton
                  active={activeTab === 'profile'}
                  onClick={() => setActiveTab('profile')}
                  icon={<Users className="w-4 h-4" />}
                  label="Perfil"
                />
                <TabButton
                  active={activeTab === 'tools'}
                  onClick={() => setActiveTab('tools')}
                  icon={<Zap className="w-4 h-4" />}
                  label="Ferramentas"
                />
              </nav>
            </div>

            <button
              onClick={() => setCreateModalOpen(true)}
              className="flex items-center gap-2 px-4 py-2 bg-primary hover:bg-primary/90 rounded-lg transition"
            >
              <Plus className="w-4 h-4" />
              Nova Mente
            </button>
          </div>
        </header>

        {/* Content */}
        <div className="container mx-auto px-4 py-6">
          {/* Dashboard Tab */}
          {activeTab === 'dashboard' && (
            <div className="space-y-6">
              <h2 className="text-2xl font-bold">Dashboard</h2>

              {/* Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <StatCard
                  title="Conteúdos Coletados"
                  value={stats.contents}
                  icon={<FileText className="w-5 h-5" />}
                  color="blue"
                />
                <StatCard
                  title="MIUs Extraídas"
                  value={stats.mius}
                  icon={<Brain className="w-5 h-5" />}
                  color="purple"
                />
                <StatCard
                  title="Drivers Identificados"
                  value={stats.drivers}
                  icon={<Zap className="w-5 h-5" />}
                  color="yellow"
                />
                <StatCard
                  title="Mentes Criadas"
                  value={stats.minds}
                  icon={<Users className="w-5 h-5" />}
                  color="green"
                />
              </div>

              {/* Pipeline Overview */}
              <div className="bg-card rounded-xl p-6 border border-border">
                <h3 className="text-lg font-semibold mb-4">Pipeline de 6 Fases</h3>
                <PipelineSteps />
              </div>

              {/* Recent Minds */}
              <div>
                <h3 className="text-lg font-semibold mb-4">Mentes Recentes</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {minds.slice(0, 6).map((mind) => (
                    <MindCard
                      key={mind.id}
                      mind={mind}
                      onClick={() => handleSelectMind(mind)}
                      selected={selectedMind?.id === mind.id}
                      profileData={mindProfiles[mind.id]}
                    />
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Collect Tab */}
          {activeTab === 'collect' && (
            <div className="space-y-6">
              <h2 className="text-2xl font-bold">Coletar Conteúdo</h2>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Pipeline Runner */}
                <PipelineRunner
                  mindId={selectedMind?.id}
                  onComplete={() => {
                    fetchContents(20);
                    fetchStats();
                    if (selectedMind) {
                      fetchMindProfile(selectedMind.id);
                    }
                  }}
                />

                {/* Recent Contents */}
                <div className="bg-card rounded-xl p-6 border border-border">
                  <h3 className="text-lg font-semibold mb-4">Conteúdos Recentes</h3>
                  {contentsLoading ? (
                    <div className="flex items-center justify-center py-8">
                      <Loader2 className="w-6 h-6 animate-spin text-primary" />
                    </div>
                  ) : contents.length === 0 ? (
                    <p className="text-muted-foreground text-center py-8">
                      Nenhum conteúdo coletado ainda
                    </p>
                  ) : (
                    <div className="space-y-3 max-h-96 overflow-y-auto">
                      {contents.slice(0, 10).map((content) => (
                        <div
                          key={content.id}
                          className="p-3 bg-secondary rounded-lg border border-border"
                        >
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-xs px-2 py-1 bg-primary/20 text-primary rounded-full">
                              {content.source_type}
                            </span>
                            <span className="text-xs text-muted-foreground/60">
                              {new Date(content.collected_at).toLocaleDateString('pt-BR')}
                            </span>
                          </div>
                          <p className="text-sm truncate">
                            {content.title || content.raw_text.slice(0, 100)}...
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Profile Tab */}
          {activeTab === 'profile' && (
            <CognitiveProfile
              profile={mindProfile}
              isLoading={profileLoading}
              isUpdatingData={isUpdatingData}
              isRunningRecommendations={isRunningRecommendations}
              componentScores={componentScores}
              recommendations={recommendations}
              gaps={gaps}
              onRunRecommendation={handleRunRecommendation}
              onUpdateData={handleUpdateMindData}
              onMapMind={handleMapMind}
            />
          )}

          {/* Tools Tab */}
          {activeTab === 'tools' && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-2xl font-bold">Catálogo de Ferramentas</h2>
                  <p className="text-muted-foreground mt-1">
                    Artefatos cognitivos: frameworks, heurísticas e modelos mentais das maiores mentes.
                  </p>
                </div>
                <div className="flex items-center gap-2 text-sm">
                  <Wrench className="w-4 h-4 text-primary" />
                  <span className="text-foreground/70 font-medium">{tools.length} ferramentas</span>
                </div>
              </div>

              {/* Search and Filter */}
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <input
                    type="text"
                    placeholder="Buscar ferramentas..."
                    value={toolsSearchQuery}
                    onChange={(e) => setToolsSearchQuery(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 bg-card border border-border rounded-lg text-sm focus:outline-none focus:border-primary transition-colors"
                  />
                </div>
                {/* Category Filters */}
                <div className="flex gap-2 flex-wrap">
                  <button
                    onClick={() => setSelectedCategory(null)}
                    className={clsx(
                      'px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-200',
                      !selectedCategory ? 'bg-primary text-primary-foreground' : 'bg-secondary text-muted-foreground hover:text-foreground'
                    )}
                  >
                    Todas
                  </button>
                  {Array.from(new Set(tools.map(t => t.category).filter(Boolean))).slice(0, 5).map(cat => (
                    <button
                      key={cat}
                      onClick={() => setSelectedCategory(cat === selectedCategory ? null : cat)}
                      className={clsx(
                        'px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-200',
                        selectedCategory === cat ? 'bg-primary text-primary-foreground' : 'bg-secondary text-muted-foreground hover:text-foreground'
                      )}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              </div>

              {/* Recommended Tools for selected mind */}
              {selectedMind && recommendations.length > 0 && (
                <div className="bg-gradient-to-r from-primary/10 to-card rounded-xl p-6 border border-primary/20">
                  <h3 className="text-lg font-semibold mb-3 flex items-center gap-2">
                    <Sparkles className="w-5 h-5 text-primary" />
                    Recomendadas para {selectedMind.name}
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                    {recommendations.slice(0, 6).map((rec, i) => (
                      <div
                        key={i}
                        className="bg-secondary/80 rounded-lg p-4 border border-border hover:border-primary transition-all duration-200"
                      >
                        <div className="flex items-center justify-between mb-2">
                          <h4 className="font-medium text-sm">{rec.toolName}</h4>
                          <span className="text-xs text-primary font-semibold bg-primary/20 px-2 py-0.5 rounded-full">
                            {Math.round(rec.score * 100)}%
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground line-clamp-2">{rec.reason}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tools Grid */}
              {toolsLoading ? (
                <div className="flex items-center justify-center py-16">
                  <Loader2 className="w-8 h-8 animate-spin text-primary" />
                  <span className="ml-3 text-muted-foreground">Carregando ferramentas...</span>
                </div>
              ) : tools.length === 0 ? (
                <div className="bg-card rounded-xl p-12 border border-border text-center">
                  <Wrench className="w-16 h-16 text-muted-foreground/40 mx-auto mb-4" />
                  <p className="text-muted-foreground text-lg">Nenhuma ferramenta cadastrada</p>
                  <p className="text-muted-foreground/60 text-sm mt-2">Execute o pipeline para popular o catálogo</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {tools
                    .filter(t => {
                      const matchesSearch = !toolsSearchQuery ||
                        t.name.toLowerCase().includes(toolsSearchQuery.toLowerCase()) ||
                        t.description?.toLowerCase().includes(toolsSearchQuery.toLowerCase());
                      const matchesCategory = !selectedCategory || t.category === selectedCategory;
                      return matchesSearch && matchesCategory;
                    })
                    .slice(0, 30)
                    .map((tool) => (
                      <div
                        key={tool.id}
                        className="bg-card rounded-xl p-5 border border-border hover:border-primary hover:shadow-lg hover:shadow-primary/5 transition-all duration-200 group"
                      >
                        <div className="flex items-start justify-between mb-3">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center group-hover:bg-primary/30 transition-colors">
                              <Wrench className="w-5 h-5 text-primary" />
                            </div>
                            <div>
                              <h4 className="font-semibold">{tool.name}</h4>
                              <p className="text-xs text-muted-foreground/60">@{tool.slug}</p>
                            </div>
                          </div>
                        </div>
                        {tool.description && (
                          <p className="text-sm text-muted-foreground mb-3 line-clamp-2">{tool.description}</p>
                        )}
                        <div className="flex items-center gap-2">
                          {tool.category && (
                            <span className="flex items-center gap-1 px-2 py-1 bg-secondary text-muted-foreground text-xs rounded-full">
                              <Tag className="w-3 h-3" />
                              {tool.category}
                            </span>
                          )}
                          {tool.source && (
                            <span className="px-2 py-1 bg-secondary text-muted-foreground/60 text-xs rounded-full">
                              {tool.source}
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Create Mind Modal */}
      <CreateMindModal
        isOpen={createModalOpen}
        onClose={() => setCreateModalOpen(false)}
        onSuccess={(mindId) => {
          fetchMinds();
          fetchStats();
          const mind = minds.find((m) => m.id === mindId);
          if (mind) handleSelectMind(mind);
        }}
      />
    </main>
  );
}

// Tab Button Component
function TabButton({
  active,
  onClick,
  icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: React.ReactNode;
  label: string;
}) {
  return (
    <button
      onClick={onClick}
      className={clsx(
        'flex items-center gap-2 px-3 py-2 rounded-lg transition',
        active ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-secondary hover:text-foreground'
      )}
    >
      {icon}
      <span className="hidden sm:inline">{label}</span>
    </button>
  );
}

// Stat Card Component
function StatCard({
  title,
  value,
  icon,
  color,
}: {
  title: string;
  value: number;
  icon: React.ReactNode;
  color: 'blue' | 'purple' | 'yellow' | 'green';
}) {
  const colors = {
    blue: 'text-blue-400 bg-blue-500/20',
    purple: 'text-purple-400 bg-purple-500/20',
    yellow: 'text-yellow-400 bg-yellow-500/20',
    green: 'text-green-400 bg-green-500/20',
  };

  return (
    <div className="bg-card rounded-xl p-4 border border-border">
      <div className="flex items-center justify-between mb-2">
        <span className="text-muted-foreground text-sm">{title}</span>
        <span className={clsx('p-2 rounded-lg', colors[color])}>{icon}</span>
      </div>
      <p className="text-3xl font-bold">{value}</p>
    </div>
  );
}

// Pipeline Steps Component
function PipelineSteps() {
  const steps = [
    { number: 1, title: 'Coleta', desc: 'ETL de fontes' },
    { number: 2, title: 'Extração', desc: 'MIUs' },
    { number: 3, title: 'Inferência', desc: 'Drivers' },
    { number: 4, title: 'Mapeamento', desc: 'Componentes' },
    { number: 5, title: 'Perfil', desc: 'Mente' },
    { number: 6, title: 'Recomendação', desc: 'Ferramentas' },
  ];

  return (
    <div className="grid grid-cols-6 gap-3">
      {steps.map((step) => (
        <div
          key={step.number}
          className="p-4 bg-secondary rounded-lg border border-border text-center"
        >
          <div className="text-2xl font-bold text-primary mb-1">{step.number}</div>
          <div className="text-sm font-medium">{step.title}</div>
          <div className="text-xs text-muted-foreground/60">{step.desc}</div>
        </div>
      ))}
    </div>
  );
}
