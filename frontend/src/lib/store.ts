/**
 * Global State Store using Zustand
 */

import { create } from 'zustand';
import { api, Mind, Content, Driver, ProfileAggregated, RecommendedTool, GapAnalysis, ComponentScore, Tool } from './api';

interface AppState {
  // Minds
  minds: Mind[];
  selectedMind: Mind | null;
  mindProfile: ProfileAggregated | null;
  profileLoading: boolean;
  mindsLoading: boolean;

  // Contents
  contents: Content[];
  contentsLoading: boolean;

  // Drivers
  drivers: Driver[];
  driversLoading: boolean;

  // Recommendations
  recommendations: RecommendedTool[];
  gaps: GapAnalysis[];

  // Component Scores
  componentScores: Array<{ systemName: string; components: ComponentScore[] }>;

  // Tools Catalog
  tools: Tool[];
  toolsLoading: boolean;

  // Stats
  stats: { contents: number; mius: number; drivers: number; minds: number };
  statsLoading: boolean;

  // UI State
  activeTab: string;
  sidebarOpen: boolean;
  isUpdatingData: boolean;
  isRunningRecommendations: boolean;
  mindProfiles: Record<string, ProfileAggregated>;

  // Actions
  setActiveTab: (tab: string) => void;
  toggleSidebar: () => void;

  // Mind Actions
  fetchMinds: () => Promise<void>;
  fetchAllMindProfiles: () => Promise<void>;
  selectMind: (mind: Mind | null) => void;
  fetchMindProfile: (mindId: string) => Promise<void>;
  createMind: (data: { name: string; slug: string; description?: string; autoCollect?: boolean }) => Promise<any>;
  updateMindData: (mindId: string) => Promise<void>;
  deleteMind: (mindId: string) => Promise<void>;

  // Content Actions
  fetchContents: (limit?: number) => Promise<void>;

  // Driver Actions
  fetchDrivers: () => Promise<void>;

  // Stats Actions
  fetchStats: () => Promise<void>;

  // Recommendation Actions
  fetchRecommendations: (mindId: string) => Promise<void>;
  fetchGaps: (mindId: string) => Promise<void>;
  runRecommendation: (mindId: string) => Promise<void>;

  // Mapping Actions
  fetchComponentScores: (mindId: string) => Promise<void>;
  mapMind: (mindId: string) => Promise<void>;

  // Tools Actions
  fetchTools: (category?: string) => Promise<void>;

  // Pipeline Actions
  runFullPipeline: (text: string, mindId?: string) => Promise<void>;
}

export const useStore = create<AppState>((set, get) => ({
  // Initial State
  minds: [],
  selectedMind: null,
  mindProfile: null,
  profileLoading: false,
  mindsLoading: false,

  contents: [],
  contentsLoading: false,

  drivers: [],
  driversLoading: false,

  recommendations: [],
  gaps: [],

  componentScores: [],

  tools: [],
  toolsLoading: false,

  stats: { contents: 0, mius: 0, drivers: 0, minds: 0 },
  statsLoading: false,

  activeTab: 'dashboard',
  sidebarOpen: true,
  isUpdatingData: false,
  isRunningRecommendations: false,
  mindProfiles: {},

  // UI Actions
  setActiveTab: (tab) => set({ activeTab: tab }),
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),

  // Mind Actions
  fetchMinds: async () => {
    set({ mindsLoading: true });
    try {
      const minds = await api.getMinds();
      set({ minds, mindsLoading: false });
      // Bulk fetch profiles after minds are loaded
      get().fetchAllMindProfiles();
    } catch (error) {
      console.error('Failed to fetch minds:', error);
      set({ mindsLoading: false });
    }
  },

  fetchAllMindProfiles: async () => {
    const { minds } = get();
    for (const mind of minds) {
      try {
        const profile = await api.getMindProfile(mind.id);
        set((state) => ({
          mindProfiles: { ...state.mindProfiles, [mind.id]: profile }
        }));
      } catch (err) {
        console.warn(`Failed to fetch profile for mind ${mind.id}:`, err);
      }
    }
  },

  selectMind: (mind) => {
    set({ selectedMind: mind, profileLoading: !!mind, recommendations: [], gaps: [] });
    if (mind && get().mindProfiles[mind.id]) {
      set({ mindProfile: get().mindProfiles[mind.id] });
    }
  },

  fetchMindProfile: async (mindId) => {
    set({ profileLoading: true });
    try {
      const profile = await api.getMindProfile(mindId);
      set({ mindProfile: profile, profileLoading: false });
    } catch (error) {
      console.error('Failed to fetch mind profile:', error);
      set({ profileLoading: false });
    }
  },

  createMind: async (data) => {
    const mind = await api.createMind(data);
    set((state) => ({ minds: [...state.minds, mind] }));
    return mind;
  },

  deleteMind: async (mindId) => {
    await api.deleteMind(mindId);
    set((state) => ({
      minds: state.minds.filter((m) => m.id !== mindId),
      selectedMind: state.selectedMind?.id === mindId ? null : state.selectedMind,
      mindProfile: state.selectedMind?.id === mindId ? null : state.mindProfile,
    }));
  },

  // Content Actions
  fetchContents: async (limit = 50) => {
    set({ contentsLoading: true });
    try {
      const contents = await api.getContents({ limit });
      set({ contents, contentsLoading: false });
    } catch (error) {
      console.error('Failed to fetch contents:', error);
      set({ contentsLoading: false });
    }
  },

  // Driver Actions
  fetchDrivers: async () => {
    set({ driversLoading: true });
    try {
      const drivers = await api.getDrivers();
      set({ drivers, driversLoading: false });
    } catch (error) {
      console.error('Failed to fetch drivers:', error);
      set({ driversLoading: false });
    }
  },

  // Stats Actions
  fetchStats: async () => {
    set({ statsLoading: true });
    try {
      const stats = await api.getStats();
      set({ stats, statsLoading: false });
    } catch (error) {
      console.error('Failed to fetch stats:', error);
      set({ statsLoading: false });
    }
  },

  // Recommendation Actions
  fetchRecommendations: async (mindId) => {
    try {
      const recommendations = await api.getRecommendations(mindId);
      set({ recommendations });
    } catch (error) {
      console.error('Failed to fetch recommendations:', error);
    }
  },

  fetchGaps: async (mindId) => {
    try {
      const gaps = await api.getGaps(mindId);
      set({ gaps });
    } catch (error) {
      console.error('Failed to fetch gaps:', error);
    }
  },

  runRecommendation: async (mindId) => {
    set({ isRunningRecommendations: true });
    try {
      await api.runRecommendation(mindId);
      // Refresh data
      await get().fetchMindProfile(mindId);
      await get().fetchRecommendations(mindId);
      await get().fetchGaps(mindId);
      set({ isRunningRecommendations: false });
    } catch (error) {
      console.error('Failed to run recommendation:', error);
      set({ isRunningRecommendations: false });
    }
  },

  // Mapping Actions
  fetchComponentScores: async (mindId) => {
    try {
      const componentScores = await api.getMindScores(mindId);
      set({ componentScores });
    } catch (error) {
      console.error('Failed to fetch component scores:', error);
    }
  },

  mapMind: async (mindId) => {
    try {
      await api.mapMind(mindId);
      // Refresh scores after mapping
      const componentScores = await api.getMindScores(mindId);
      set({ componentScores });
    } catch (error) {
      console.error('Failed to map mind:', error);
    }
  },

  // Tools Actions
  fetchTools: async (category) => {
    set({ toolsLoading: true });
    try {
      const tools = await api.getTools(category);
      set({ tools, toolsLoading: false });
    } catch (error) {
      console.error('Failed to fetch tools:', error);
      set({ toolsLoading: false });
    }
  },

  // Pipeline Actions
  runFullPipeline: async (text, mindId) => {
    try {
      // Run the pipeline
      const result = await api.runPipeline(text);

      // If mindId provided, run mapping and recommendation
      if (mindId) {
        await api.mapMind(mindId);
        await api.runRecommendation(mindId);
        await get().fetchMindProfile(mindId);
        await get().fetchComponentScores(mindId);
        await get().fetchRecommendations(mindId);
        await get().fetchGaps(mindId);
      }

      // Refresh contents
      await get().fetchMinds();
    } catch (error) {
      console.error('Failed to run pipeline:', error);
      throw error;
    }
  },

  updateMindData: async (mindId) => {
    set({ isUpdatingData: true });
    try {
      await api.runMindPipeline(mindId);
      // Comprehensive refresh of all profile data
      await get().fetchMindProfile(mindId);
      await get().fetchComponentScores(mindId);
      await get().fetchRecommendations(mindId);
      await get().fetchGaps(mindId);
      await get().fetchStats();

      set({ isUpdatingData: false });
    } catch (error) {
      console.error('Failed to update mind data:', error);
      set({ isUpdatingData: false });
      throw error;
    }
  },

}));

export default useStore;
