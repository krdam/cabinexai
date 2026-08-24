import { useEffect } from "react";
import {
  BoxSelect,
  Copy,
  History as HistoryIcon,
  Plus,
  Redo2,
  Save,
  Trash2,
  Undo2,
} from "lucide-react";
import { api } from "./api/client";
import { MaterialsMode } from "./materials/MaterialsMode";
import { ProductionMode } from "./production/ProductionMode";
import { ProjectTree } from "./project-tree/ProjectTree";
import { PropertiesPanel } from "./properties/PropertiesPanel";
import { goToIssue, run, useApp } from "./state/store";
import { Viewport } from "./viewer/Viewport";
import type { Mode } from "./api/types";

function Toolbar() {
  const project = useApp((s) => s.project);
  const mode = useApp((s) => s.mode);
  const selectedIds = useApp((s) => s.selectedIds);
  const showHistory = useApp((s) => s.showHistory);
  if (!project) return null;

  const align = async (axis: "x" | "y" | "z") => {
    if (selectedIds.length < 2) return;
    const parts = project.parts.filter((p) => selectedIds.includes(p.id));
    const v = Math.min(...parts.map((p) => p.transform[axis]));
    for (const p of parts) {
      await api.patchPart(project.id, p.id, { transform: { ...p.transform, [axis]: v } });
    }
    useApp.getState().setProject(await api.getProject(project.id));
  };

  return (
    <header className="toolbar">
      <span className="brand">CabinetX AI</span>
      <button
        onClick={async () => {
          const name = window.prompt("Project name", "Untitled") || "Untitled";
          const p = await api.createProject(name, true);
          useApp.getState().setProject(p);
          useApp.getState().connectWs();
        }}
      >
        Project
      </button>
      <button
        onClick={async () => {
          useApp.setState({ status: "saving" });
          try {
            useApp.getState().setProject(await api.save(project.id));
            useApp.setState({ status: "saved" });
          } catch (e) {
            useApp.getState().applyError(e);
          }
        }}
      >
        <Save size={14} /> Save
      </button>
      <button
        onClick={async () => {
          const name = window.prompt("Save as", project.name + " copy");
          if (!name) return;
          const p = await api.saveAs(project.id, name);
          useApp.getState().setProject(p);
          useApp.getState().connectWs();
        }}
      >
        Save as
      </button>
      <span className="sep" />
      <button onClick={() => void run(() => api.undo(project.id))}>
        <Undo2 size={14} /> Undo
      </button>
      <button onClick={() => void run(() => api.redo(project.id))}>
        <Redo2 size={14} /> Redo
      </button>
      <button onClick={() => useApp.setState({ showHistory: !showHistory })}>
        <HistoryIcon size={14} /> History
      </button>
      <span className="sep" />
      <button
        onClick={() =>
          void run(() =>
            api.createPart(project.id, {
              name: "Panel",
              length: 600,
              width: 400,
              thickness: 18,
              x: 300,
              y: 200,
              z: 400,
            })
          )
        }
      >
        <Plus size={14} /> Part
      </button>
      <button disabled={!selectedIds[0]} onClick={() => selectedIds[0] && void run(() => api.duplicatePart(project.id, selectedIds[0]))}>
        <Copy size={14} /> Duplicate
      </button>
      <button
        disabled={!selectedIds[0]}
        onClick={() => selectedIds[0] && void run(() => api.deletePart(project.id, selectedIds[0]))}
      >
        <Trash2 size={14} /> Delete
      </button>
      <button onClick={() => void align("x")}>Align X</button>
      <button onClick={() => void align("y")}>Align Y</button>
      <button onClick={() => void align("z")}>Align Z</button>
      <span className="sep" />
      <button onClick={() => useApp.setState({ isolate: !useApp.getState().isolate })}>Isolate</button>
      <button onClick={() => useApp.setState({ exploded: !useApp.getState().exploded })}>Explode</button>
      <button onClick={() => useApp.setState({ transparent: !useApp.getState().transparent })}>Transparent</button>
      <button onClick={() => useApp.setState({ measuring: !useApp.getState().measuring, measurePts: [], measureDist: null })}>
        <BoxSelect size={14} /> Measure
      </button>
      <div className="modes">
        {(["design", "inspect", "materials", "production"] as Mode[]).map((m) => (
          <button key={m} className={mode === m ? "active" : ""} onClick={() => useApp.getState().setMode(m)}>
            {m[0].toUpperCase() + m.slice(1)}
          </button>
        ))}
      </div>
    </header>
  );
}

function InspectToggles() {
  const s = useApp();
  return (
    <div className="overlay-tools" style={{ top: 44 }}>
      <button onClick={() => useApp.setState({ showGrid: !s.showGrid })}>grid</button>
      <button onClick={() => useApp.setState({ showAxes: !s.showAxes })}>axes</button>
      <button onClick={() => useApp.setState({ showBBox: !s.showBBox })}>bbox</button>
      <button onClick={() => useApp.setState({ showDims: !s.showDims })}>dims</button>
      <button onClick={() => useApp.setState({ showHardware: !s.showHardware })}>hardware</button>
      <button onClick={() => useApp.setState({ showEdges: !s.showEdges })}>edges</button>
      <button onClick={() => useApp.setState({ showMachining: !s.showMachining })}>machining</button>
      <button onClick={() => useApp.setState({ showFaceAB: !s.showFaceAB })}>faces A/B</button>
    </div>
  );
}

function StatusBar() {
  const project = useApp((s) => s.project);
  const status = useApp((s) => s.status);
  const mcp = useApp((s) => s.mcpConnected);
  const validation = useApp((s) => s.validation);
  const dist = useApp((s) => s.measureDist);
  return (
    <footer className="status">
      <span className={status === "unsaved" ? "dirty" : "ok"}>{status.toUpperCase()}</span>
      {project && (
        <span>
          {project.name} rev {project.revision} {project.dirty ? "•" : ""}
        </span>
      )}
      <span className={mcp ? "ok" : "warn"}>{mcp ? "LIVE SYNC" : "SYNC RETRY"}</span>
      {validation && (
        <span className={validation.error_count ? "bad" : validation.warning_count ? "warn" : "ok"}>
          {validation.error_count} errors · {validation.warning_count} warnings
        </span>
      )}
      {dist != null && <span>Distance {dist.toFixed(1)} mm</span>}
      <span style={{ marginLeft: "auto" }}>mm · X width · Y depth · Z height</span>
    </footer>
  );
}

function ValidationStrip() {
  const validation = useApp((s) => s.validation);
  if (!validation?.issues.length) return null;
  return (
    <div style={{ maxHeight: 120, overflow: "auto", borderTop: "1px solid var(--color-border)", background: "var(--color-card)" }}>
      {validation.issues.map((i) => (
        <div key={i.id} className={`issue ${i.severity.toLowerCase()}`} onClick={() => goToIssue(i)}>
          <strong>{i.severity}</strong> {i.code} — {i.message}{" "}
          <span style={{ color: "var(--color-muted-foreground)" }}>{i.entity_id}</span>
        </div>
      ))}
    </div>
  );
}

function HistoryDrawer() {
  const project = useApp((s) => s.project);
  const show = useApp((s) => s.showHistory);
  if (!show || !project) return null;
  return (
    <div className="drawer">
      <h2>History</h2>
      {[...project.history].reverse().map((h) => (
        <div key={h.id} className="issue info">
          <div>
            r{h.revision} {h.source} {h.operation} {h.entity}
          </div>
          <div style={{ color: "var(--color-muted-foreground)" }}>{h.timestamp}</div>
        </div>
      ))}
    </div>
  );
}

export function App() {
  const load = useApp((s) => s.load);
  const mode = useApp((s) => s.mode);
  const error = useApp((s) => s.error);
  const project = useApp((s) => s.project);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const t = window.setInterval(() => {
      const p = useApp.getState().project;
      if (p?.dirty) {
        useApp.setState({ status: "saving" });
        void api.save(p.id).then((np) => {
          useApp.getState().setProject(np);
          useApp.setState({ status: "saved" });
        }).catch((e) => useApp.getState().applyError(e));
      }
    }, 20000);
    return () => window.clearInterval(t);
  }, []);

  return (
    <div className="app">
      <Toolbar />
      <div className={`workspace ${mode === "materials" || mode === "production" ? mode : ""}`}>
        {mode === "materials" && <MaterialsMode />}
        {mode === "production" && <ProductionMode />}
        {(mode === "design" || mode === "inspect") && (
          <>
            <ProjectTree />
            <div style={{ position: "relative", minHeight: 0, display: "grid", gridTemplateRows: "1fr auto" }}>
              <Viewport />
              {mode === "inspect" && <InspectToggles />}
              <HistoryDrawer />
              <ValidationStrip />
            </div>
            <PropertiesPanel />
          </>
        )}
      </div>
      <StatusBar />
      {error && (
        <div className="toast">
          <div>{error.slice(0, 400)}</div>
          <button onClick={() => useApp.setState({ error: null })}>Dismiss</button>
          <details>
            <summary>Details</summary>
            <pre>{error}</pre>
          </details>
        </div>
      )}
      {!project && <div className="toast">Loading project…</div>}
    </div>
  );
}
