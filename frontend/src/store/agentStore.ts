import { create } from "zustand";

export type StepStatus = "pending" | "active" | "done" | "error";

export interface FlowStep {
  id: string;
  label: string;
  status: StepStatus;
}

export interface Generation {
  id: string;
  message: string;
  timestamp: Date;
  script?: string;
  nodeTree?: NodeTreeState;
  viewport?: string; // base64 PNG
  intent?: Record<string, unknown>;
  analysis?: Record<string, unknown>;
  success?: boolean;
  error?: string;
  attempt?: number;
}

export interface NodeTreeState {
  object?: string;
  node_group?: string;
  nodes: NodeState[];
  links: LinkState[];
}

export interface NodeState {
  name: string;
  type: string;
  label: string;
  location: [number, number];
  inputs: { name: string; type: string }[];
  outputs: { name: string; type: string }[];
}

export interface LinkState {
  from_node: string;
  from_socket: string;
  to_node: string;
  to_socket: string;
}

interface AgentStore {
  // Connection
  clientId: string;
  wsConnected: boolean;
  blenderConnected: boolean;
  setWsConnected: (v: boolean) => void;
  setBlenderConnected: (v: boolean) => void;

  // Current flow
  isRunning: boolean;
  steps: FlowStep[];
  currentStepId: string | null;

  // History
  generations: Generation[];
  activeGenerationId: string | null;
  setActiveGeneration: (id: string) => void;

  // Actions
  startFlow: (message: string) => void;
  advanceStep: (stepId: string) => void;
  completeFlow: (result: Partial<Generation>) => void;
  failFlow: (error: string) => void;

  // Current node tree
  currentNodeTree: NodeTreeState | null;
  setNodeTree: (tree: NodeTreeState) => void;
  currentViewport: string;
  setViewport: (b64: string) => void;
}

const STEPS: { id: string; label: string }[] = [
  { id: "classify", label: "Classifying intent" },
  { id: "search", label: "Searching docs" },
  { id: "codegen", label: "Generating code" },
  { id: "complete", label: "Complete — review & run in Blender" },
];

export const useAgentStore = create<AgentStore>((set, get) => ({
  clientId: Math.random().toString(36).slice(2),
  wsConnected: false,
  blenderConnected: false,
  setWsConnected: (v) => set({ wsConnected: v }),
  setBlenderConnected: (v) => set({ blenderConnected: v }),

  isRunning: false,
  steps: STEPS.map((s) => ({ ...s, status: "pending" })),
  currentStepId: null,

  generations: [],
  activeGenerationId: null,
  setActiveGeneration: (id) => set({ activeGenerationId: id }),

  currentNodeTree: null,
  setNodeTree: (tree) => set({ currentNodeTree: tree }),
  currentViewport: "",
  setViewport: (b64) => set({ currentViewport: b64 }),

  startFlow: (message) => {
    const id = Date.now().toString();
    set({
      isRunning: true,
      currentStepId: STEPS[0].id,
      steps: STEPS.map((s) => ({
        ...s,
        status: s.id === STEPS[0].id ? "active" : "pending",
      })),
      generations: [
        {
          id,
          message,
          timestamp: new Date(),
        },
        ...get().generations,
      ],
      activeGenerationId: id,
    });
  },

  advanceStep: (stepId) => {
    set((state) => ({
      currentStepId: stepId,
      steps: state.steps.map((s) => {
        if (s.id === stepId) return { ...s, status: "active" };
        const prevIdx = STEPS.findIndex((x) => x.id === stepId) - 1;
        const sIdx = STEPS.findIndex((x) => x.id === s.id);
        if (sIdx <= prevIdx) return { ...s, status: "done" };
        return s;
      }),
    }));
  },

  completeFlow: (result) => {
    const { activeGenerationId, generations } = get();
    set({
      isRunning: false,
      currentStepId: null,
      steps: STEPS.map((s) => ({ ...s, status: "done" })),
      generations: generations.map((g) =>
        g.id === activeGenerationId ? { ...g, ...result } : g
      ),
    });
    if (result.nodeTree) set({ currentNodeTree: result.nodeTree });
    if (result.viewport) set({ currentViewport: result.viewport });
  },

  failFlow: (error) => {
    const { activeGenerationId, generations } = get();
    set({
      isRunning: false,
      steps: get().steps.map((s) =>
        s.status === "active" ? { ...s, status: "error" } : s
      ),
      generations: generations.map((g) =>
        g.id === activeGenerationId ? { ...g, error, success: false } : g
      ),
    });
  },
}));
