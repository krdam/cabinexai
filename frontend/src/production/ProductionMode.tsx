import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useApp } from "../state/store";

export function ProductionMode() {
  const project = useApp((s) => s.project);
  const validation = useApp((s) => s.validation);
  const preview = useApp((s) => s.preview);
  const drawingMode = useApp((s) => s.drawingMode);
  const selectedIds = useApp((s) => s.selectedIds);
  const overrideExport = useApp((s) => s.overrideExport);
  const [tab, setTab] = useState<"summary" | "cut" | "materials" | "nesting" | "drawings">("summary");
  const [drawing, setDrawing] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (!project) return;
    void api.preview(project.id).then((preview) => useApp.setState({ preview }));
  }, [project?.revision, project?.id]);

  if (!project) return null;
  const nest = (preview?.nesting as { sheets?: { sheet_number: number; material_name: string; sheet_width: number; sheet_height: number; utilization: number; parts: { part_id: string; x: number; y: number; length: number; width: number }[] }[] }) || { sheets: [] };
  const cut = (preview?.cut_list as Record<string, unknown>[]) || [];
  const overall = (preview?.overall as { width: number; depth: number; height: number }) || { width: 0, depth: 0, height: 0 };

  const exportPdf = () => {
    const url = api.packageUrl(project.id, drawingMode, selectedIds, overrideExport, "pdf");
    window.open(url, "_blank");
  };

  return (
    <div className="page">
      <h2 style={{ marginTop: 0 }}>Production</h2>
      <div className="tree-tools">
        <button onClick={() => void useApp.getState().refreshValidation()}>Validate project</button>
        <button onClick={() => setTab("cut")}>Preview cut list</button>
        <button onClick={() => setTab("materials")}>Preview materials</button>
        <button onClick={() => setTab("nesting")}>Preview nesting</button>
        <button onClick={() => setTab("drawings")}>Preview part drawings</button>
        <button onClick={exportPdf}>Generate manufacturing package</button>
        <a href={api.packageUrl(project.id, drawingMode, selectedIds, true, "csv")} style={{ color: "var(--color-accent)" }}>CSV</a>
        <a href={api.packageUrl(project.id, drawingMode, selectedIds, true, "json")} style={{ color: "var(--color-accent)" }}>JSON</a>
      </div>
      {validation?.blocking && (
        <div className="issue error">
          Export is blocked by {validation.error_count} error(s). Fix them or enable override.
          <label style={{ marginLeft: 12 }}>
            <input type="checkbox" checked={overrideExport} onChange={(e) => useApp.setState({ overrideExport: e.target.checked })} /> override
          </label>
        </div>
      )}
      <div className="tree-tools">
        {(["summary", "cut", "materials", "nesting", "drawings"] as const).map((t) => (
          <button key={t} className={tab === t ? "active" : ""} onClick={() => setTab(t)}>{t}</button>
        ))}
      </div>
      {tab === "summary" && preview && (
        <div className="cards">
          <div className="card">
            Overall {overall.width} × {overall.depth} × {overall.height} mm
          </div>
          <div className="card">Parts {String(preview.part_count)}</div>
          <div className="card">Sheets {String(preview.sheet_count)}</div>
          <div className="card">Machined {String(preview.machined_part_count)}</div>
        </div>
      )}
      {tab === "cut" && (
        <table className="table">
          <thead>
            <tr>
              {["ID", "Name", "Qty", "L", "W", "T", "Material", "Grain", "Edges"].map((h) => <th key={h}>{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {cut.map((r) => (
              <tr key={String(r.part_id)}>
                <td>{String(r.part_id)}</td>
                <td>{String(r.name)}</td>
                <td>{String(r.quantity)}</td>
                <td>{String(r.length)}</td>
                <td>{String(r.width)}</td>
                <td>{String(r.thickness)}</td>
                <td>{String(r.material)}</td>
                <td>{String(r.grain_direction)}</td>
                <td>{String(r.edge_banding)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {tab === "materials" && (
        <pre style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}>
          {JSON.stringify(preview?.materials_summary, null, 2)}
        </pre>
      )}
      {tab === "nesting" && (
        <div>
          <div className="tree-tools">
            Kerf <input type="number" defaultValue={project.nesting_settings.kerf ?? project.manufacturing_profile.default_kerf} onBlur={(e) => void api.nestSettings(project.id, { ...project.nesting_settings, kerf: Number(e.target.value) })} />
            Margin <input type="number" defaultValue={project.nesting_settings.sheet_margin ?? project.manufacturing_profile.sheet_margin} onBlur={(e) => void api.nestSettings(project.id, { ...project.nesting_settings, sheet_margin: Number(e.target.value) })} />
          </div>
          {nest.sheets?.map((s) => {
            const scale = 360 / s.sheet_width;
            return (
              <div key={s.sheet_number}>
                <h3>
                  Sheet {s.sheet_number} {s.material_name} util {(s.utilization * 100).toFixed(1)}%
                </h3>
                <div className="nest-sheet" style={{ width: s.sheet_width * scale, height: s.sheet_height * scale }}>
                  {s.parts.map((p, i) => (
                    <div
                      key={p.part_id + i}
                      className="nest-part"
                      style={{ left: p.x * scale, top: p.y * scale, width: p.length * scale, height: p.width * scale }}
                    >
                      {p.part_id}
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
      {tab === "drawings" && (
        <div>
          <div className="tree-tools">
            {(["all", "machined", "selected"] as const).map((m) => (
              <button key={m} className={drawingMode === m ? "active" : ""} onClick={() => useApp.setState({ drawingMode: m })}>
                {m}
              </button>
            ))}
          </div>
          {(drawingMode === "selected" ? project.parts.filter((p) => selectedIds.includes(p.id)) : drawingMode === "machined" ? project.parts.filter((p) => p.operations.length) : project.parts).map((p) => (
            <button key={p.id} onClick={() => void api.drawing(project.id, p.id).then(setDrawing)}>
              {p.id} {p.name}
            </button>
          ))}
          {drawing && <pre style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}>{JSON.stringify(drawing, null, 2)}</pre>}
        </div>
      )}
    </div>
  );
}
