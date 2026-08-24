import { create } from "zustand";
import { api } from "../api/client";
import type { Material, Mode, Project, ValidationIssue, ValidationReport } from "../api/types";

export type CameraView = "iso" | "front" | "back" | "left" | "right" | "top" | "bottom" | "reset";

interface AppState {
  status: "loading" | "ready" | "saving" | "saved" | "unsaved" | "export-failed";
  error: string | null;
  project: Project | null;
  mode: Mode;
  selectedIds: string[];
  selectedOpId: string | null;
  validation: ValidationReport | null;
  mcpConnected: boolean;
  showHistory: boolean;
  cameraView: CameraView;
  cameraNonce: number;
  ortho: boolean;
  showGrid: boolean;
  showAxes: boolean;
  showBBox: boolean;
  showDims: boolean;
  showHardware: boolean;
  showEdges: boolean;
  showMachining: boolean;
  showFaceAB: boolean;
  isolate: boolean;
  transparent: boolean;
  exploded: boolean;
  measuring: boolean;
  measurePts: [number, number, number][];
  measureDist: number | null;
  treeFilter: "all" | "machined" | "material";
  treeMaterial: string;
  library: Material[];
  libraryQuery: string;
  preview: Record<string, unknown> | null;
  drawingMode: "all" | "machined" | "selected";
  overrideExport: boolean;
  connectWs: () => void;
  load: () => Promise<void>;
  setProject: (p: Project) => void;
  select: (ids: string[], additive?: boolean) => void;
  selectOp: (id: string | null) => void;
  setMode: (m: Mode) => void;
  refreshValidation: () => Promise<void>;
  applyError: (e: unknown) => void;
}

let ws: WebSocket | null = null;
let wsTimer: number | null = null;

export const useApp = create<AppState>((set, get) => ({
  status: "loading",
  error: null,
  project: null,
  mode: "design",
  selectedIds: [],
  selectedOpId: null,
  validation: null,
  mcpConnected: false,
  showHistory: false,
  cameraView: "iso",
  cameraNonce: 0,
  ortho: false,
  showGrid: true,
  showAxes: true,
  showBBox: false,
  showDims: true,
  showHardware: true,
  showEdges: true,
  showMachining: true,
  showFaceAB: false,
  isolate: false,
  transparent: false,
  exploded: false,
  measuring: false,
  measurePts: [],
  measureDist: null,
  treeFilter: "all",
  treeMaterial: "",
  library: [],
  libraryQuery: "",
  preview: null,
  drawingMode: "machined",
  overrideExport: false,

  setProject: (p) =>
    set({
      project: p,
      status: p.dirty ? "unsaved" : "saved",
    }),

  select: (ids, additive) => {
    if (additive) {
      const cur = new Set(get().selectedIds);
      ids.forEach((id) => (cur.has(id) ? cur.delete(id) : cur.add(id)));
      set({ selectedIds: [...cur], selectedOpId: null });
    } else {
      set({ selectedIds: ids, selectedOpId: null });
    }
  },
  selectOp: (id) => set({ selectedOpId: id }),
  setMode: (m) => set({ mode: m }),

  applyError: (e) => set({ error: e instanceof Error ? e.message : String(e), status: get().status === "saving" ? "unsaved" : get().status }),

  refreshValidation: async () => {
    const p = get().project;
    if (!p) return;
    try {
      const v = await api.validate(p.id);
      set({ validation: v });
    } catch (e) {
      get().applyError(e);
    }
  },

  connectWs: () => {
    const p = get().project;
    if (!p) return;
    ws?.close();
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${proto}://${location.host}/realtime/projects/${p.id}`);
    ws = socket;
    socket.onopen = () => set({ mcpConnected: true });
    socket.onclose = () => {
      set({ mcpConnected: false });
      if (wsTimer) window.clearTimeout(wsTimer);
      wsTimer = window.setTimeout(() => get().connectWs(), 2000);
    };
    socket.onerror = () => set({ mcpConnected: false });
    socket.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.project) get().setProject(msg.project);
      if (msg.event === "project.updated") void get().refreshValidation();
    };
  },

  load: async () => {
    set({ status: "loading", error: null });
    try {
      const list = await api.listProjects();
      const id = list[0]?.id;
      const project = id ? await api.getProject(id) : await api.createProject("Untitled");
      const library = await api.materials();
      set({ project, library, status: project.dirty ? "unsaved" : "saved" });
      get().connectWs();
      await get().refreshValidation();
    } catch (e) {
      set({ error: e instanceof Error ? e.message : String(e), status: "ready" });
    }
  },
}));

export function partById() {
  const p = useApp.getState().project;
  return (id: string) => p?.parts.find((x) => x.id === id);
}

export async function run(fn: () => Promise<Project>) {
  const s = useApp.getState();
  try {
    s.setProject(await fn());
    await s.refreshValidation();
  } catch (e) {
    s.applyError(e);
  }
}

export function goToIssue(issue: ValidationIssue) {
  const s = useApp.getState();
  if (issue.entity_type === "PART") {
    s.select([issue.entity_id]);
    const op = issue.details?.operation_id;
    if (typeof op === "string") s.selectOp(op);
    useApp.setState({ cameraNonce: s.cameraNonce + 1, cameraView: "iso", isolate: false });
  }
}
