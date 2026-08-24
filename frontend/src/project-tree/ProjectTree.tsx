import { Eye, EyeOff, Lock, Unlock } from "lucide-react";
import { api } from "../api/client";
import { run, useApp } from "../state/store";

export function ProjectTree() {
  const project = useApp((s) => s.project);
  const selectedIds = useApp((s) => s.selectedIds);
  const filter = useApp((s) => s.treeFilter);
  const treeMaterial = useApp((s) => s.treeMaterial);
  if (!project) return null;

  let parts = project.parts;
  if (filter === "machined") parts = parts.filter((p) => p.operations.length);
  if (filter === "material" && treeMaterial) parts = parts.filter((p) => p.material_id === treeMaterial);

  return (
    <aside className="panel">
      <h2>Project tree</h2>
      <div className="tree-tools">
        <select value={filter} onChange={(e) => useApp.setState({ treeFilter: e.target.value as never })}>
          <option value="all">All types</option>
          <option value="machined">Machined</option>
          <option value="material">By material</option>
        </select>
        {filter === "material" && (
          <select value={treeMaterial} onChange={(e) => useApp.setState({ treeMaterial: e.target.value })}>
            <option value="">Material…</option>
            {project.materials.filter((m) => m.type !== "edge_band").map((m) => (
              <option key={m.id} value={m.id}>
                {m.code || m.name}
              </option>
            ))}
          </select>
        )}
      </div>
      <div className="tree-item" onClick={() => useApp.getState().select([])}>
        <strong>{project.name}</strong>
      </div>
      {project.assemblies.map((a) => (
        <div key={a.id}>
          <div className="tree-item" style={{ paddingLeft: 12 }}>
            {a.name}
          </div>
          {parts
            .filter((p) => p.assembly_id === a.id)
            .map((p) => (
              <div
                key={p.id}
                className={`tree-item ${selectedIds.includes(p.id) ? "selected" : ""} ${p.visibility ? "" : "hidden"}`}
                onClick={(e) => useApp.getState().select([p.id], e.ctrlKey || e.metaKey)}
                onDoubleClick={() =>
                  void run(() => api.patchPart(project.id, p.id, { name: window.prompt("Name", p.name) || p.name }))
                }
              >
                <span style={{ flex: 1 }}>
                  {p.id} {p.name}
                </span>
                <button
                  className="icon-btn"
                  title={p.visibility ? "Hide" : "Show"}
                  onClick={(e) => {
                    e.stopPropagation();
                    void run(() => api.patchPart(project.id, p.id, { visibility: !p.visibility }));
                  }}
                >
                  {p.visibility ? <Eye size={12} /> : <EyeOff size={12} />}
                </button>
                <button
                  className="icon-btn"
                  title={p.locked ? "Unlock" : "Lock"}
                  onClick={(e) => {
                    e.stopPropagation();
                    void run(() => api.patchPart(project.id, p.id, { locked: !p.locked }));
                  }}
                >
                  {p.locked ? <Lock size={12} /> : <Unlock size={12} />}
                </button>
              </div>
            ))}
          {a.hardware_ids.length > 0 && (
            <div className="tree-item" style={{ paddingLeft: 20, color: "var(--color-muted-foreground)" }}>
              Hardware
            </div>
          )}
        </div>
      ))}
    </aside>
  );
}
