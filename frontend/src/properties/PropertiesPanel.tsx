import { api } from "../api/client";
import type { Project } from "../api/types";
import { run, useApp } from "../state/store";

function Num({ label, value, onCommit }: { label: string; value: number; onCommit: (n: number) => void }) {
  return (
    <div className="field">
      <label>{label}</label>
      <input
        type="number"
        step="0.1"
        defaultValue={value}
        key={label + value}
        onBlur={(e) => {
          const n = Number(e.target.value);
          if (!Number.isNaN(n) && n !== value) onCommit(n);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter") (e.target as HTMLInputElement).blur();
        }}
      />
    </div>
  );
}

export function PropertiesPanel() {
  const project = useApp((s) => s.project);
  const selectedIds = useApp((s) => s.selectedIds);
  const selectedOpId = useApp((s) => s.selectedOpId);
  if (!project) return null;
  const part = project.parts.find((p) => p.id === selectedIds[0]);
  if (!part) {
        const o = (project as Project & { overall?: { width: number; depth: number; height: number } }).overall;
        return (
      <aside className="panel right props">
        <h2>Properties</h2>
        <h3>Project</h3>
        <div className="field">
          <label>Name</label>
          <div>{project.name}</div>
        </div>
        <div className="field">
          <label>W × D × H</label>
          <div>
            {o ? `${o.width.toFixed(0)} × ${o.depth.toFixed(0)} × ${o.height.toFixed(0)} mm` : "—"}
          </div>
        </div>
        <h3>Assumptions</h3>
        {project.metadata.assumptions.map((a) => (
          <div key={a.id} className="issue info">
            <strong>{a.key}</strong> {a.value}
            <div style={{ color: "var(--color-muted-foreground)" }}>
              {a.provenance}: {a.message}
            </div>
          </div>
        ))}
      </aside>
    );
  }

  const patch = (body: unknown) => run(() => api.patchPart(project.id, part.id, body));
  const op = part.operations.find((o) => o.id === selectedOpId);

  return (
    <aside className="panel right props">
      <h2>Properties</h2>
      <h3>Identity</h3>
      <div className="field">
        <label>ID</label>
        <div>{part.id}</div>
      </div>
      <div className="field">
        <label>Name</label>
        <input defaultValue={part.name} key={part.name} onBlur={(e) => { if (e.target.value !== part.name) void patch({ name: e.target.value }); }} />
      </div>
      <div className="field">
        <label>Role</label>
        <input defaultValue={part.semantic_role} key={part.semantic_role} onBlur={(e) => void patch({ semantic_role: e.target.value })} />
      </div>
      <h3>Position</h3>
      <Num label="X" value={part.transform.x} onCommit={(n) => void patch({ transform: { ...part.transform, x: n } })} />
      <Num label="Y" value={part.transform.y} onCommit={(n) => void patch({ transform: { ...part.transform, y: n } })} />
      <Num label="Z" value={part.transform.z} onCommit={(n) => void patch({ transform: { ...part.transform, z: n } })} />
      <Num label="Rot X" value={part.transform.rx} onCommit={(n) => void patch({ transform: { ...part.transform, rx: n } })} />
      <Num label="Rot Y" value={part.transform.ry} onCommit={(n) => void patch({ transform: { ...part.transform, ry: n } })} />
      <Num label="Rot Z" value={part.transform.rz} onCommit={(n) => void patch({ transform: { ...part.transform, rz: n } })} />
      <h3>Size</h3>
      <Num label="Length" value={part.geometry.length} onCommit={(n) => n > 0 && void patch({ geometry: { ...part.geometry, length: n } })} />
      <Num label="Width" value={part.geometry.width} onCommit={(n) => n > 0 && void patch({ geometry: { ...part.geometry, width: n } })} />
      <Num label="Thickness" value={part.geometry.thickness} onCommit={(n) => n > 0 && void patch({ geometry: { ...part.geometry, thickness: n } })} />
      <h3>Material</h3>
      <div className="field">
        <label>Material</label>
        <select value={part.material_id || ""} onChange={(e) => void run(() => api.assignMaterial(project.id, part.id, e.target.value))}>
          {project.materials.filter((m) => m.type !== "edge_band").map((m) => (
            <option key={m.id} value={m.id}>{m.name}</option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Color</label>
        <input type="color" value={part.color_override || project.materials.find((m) => m.id === part.material_id)?.color || "#cccccc"} onChange={(e) => void patch({ color_override: e.target.value })} />
      </div>
      <div className="field">
        <label>Texture</label>
        <select value={part.texture_override || project.materials.find((m) => m.id === part.material_id)?.texture || "solid"} onChange={(e) => void patch({ texture_override: e.target.value })}>
          <option value="solid">solid</option>
          <option value="melamine">melamine</option>
          <option value="wood">wood</option>
        </select>
      </div>
      <div className="field">
        <label>Grain</label>
        <select value={part.grain} onChange={(e) => void patch({ grain: e.target.value })}>
          <option value="NONE">NONE</option>
          <option value="LENGTH">LENGTH</option>
          <option value="WIDTH">WIDTH</option>
        </select>
      </div>
      <h3>Edge banding</h3>
      {(["top", "bottom", "left", "right"] as const).map((edge) => (
        <div className="field" key={edge}>
          <label>{edge}</label>
          <select
            value={part.edges[edge].material_id || ""}
            onChange={(e) => {
              const id = e.target.value || null;
              void run(() => api.setEdge(project.id, part.id, edge, id, id ? 0.8 : 0));
            }}
          >
            <option value="">none</option>
            {project.materials.filter((m) => m.type === "edge_band").map((m) => (
              <option key={m.id} value={m.id}>{m.name}</option>
            ))}
          </select>
        </div>
      ))}
      <h3>Operations</h3>
      {part.operations.length === 0 && <div className="field"><span>No machining</span></div>}
      {part.operations.map((o) => (
        <div
          key={o.id}
          className={`tree-item ${selectedOpId === o.id ? "selected" : ""}`}
          onClick={() => useApp.getState().selectOp(o.id)}
        >
          {o.id} {o.type} {o.face} {o.diameter ? `Ø${o.diameter}` : ""} d={o.depth}
          <button
            className="icon-btn"
            onClick={(e) => {
              e.stopPropagation();
              void run(() => api.deleteOp(project.id, part.id, o.id));
            }}
          >
            ×
          </button>
        </div>
      ))}
      {op && (
        <>
          <h3>Operation {op.id}</h3>
          <Num label="X" value={op.x} onCommit={(n) => void run(() => api.patchOp(project.id, part.id, op.id, { x: n }))} />
          <Num label="Y" value={op.y} onCommit={(n) => void run(() => api.patchOp(project.id, part.id, op.id, { y: n }))} />
          <Num label="Depth" value={op.depth} onCommit={(n) => void run(() => api.patchOp(project.id, part.id, op.id, { depth: n }))} />
          {op.diameter != null && (
            <Num label="Ø" value={op.diameter} onCommit={(n) => void run(() => api.patchOp(project.id, part.id, op.id, { diameter: n }))} />
          )}
        </>
      )}
    </aside>
  );
}
