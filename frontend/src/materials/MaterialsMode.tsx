import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Material } from "../api/types";
import { useApp } from "../state/store";

const blank = (): Material => ({
  id: `mat-custom-${Date.now()}`,
  name: "Custom panel",
  manufacturer: "",
  code: "",
  type: "panel",
  thickness: 18,
  sheet_width: 2800,
  sheet_height: 2070,
  grain_direction: "LENGTH",
  texture: "solid",
  color: "#e8e4dc",
  available_edge_bands: [],
  custom: true,
});

export function MaterialsMode() {
  const library = useApp((s) => s.library);
  const q = useApp((s) => s.libraryQuery);
  const project = useApp((s) => s.project);
  const selectedIds = useApp((s) => s.selectedIds);
  const [type, setType] = useState("");
  const [edit, setEdit] = useState<Material | null>(null);

  useEffect(() => {
    void api.materials(q, type || undefined).then((library) => useApp.setState({ library }));
  }, [q, type]);

  const filtered = library.filter((m) => !q || `${m.name} ${m.code} ${m.manufacturer}`.toLowerCase().includes(q.toLowerCase()));

  return (
    <div className="page">
      <h2 style={{ marginTop: 0 }}>Materials library</h2>
      <div className="tree-tools">
        <input placeholder="Search" value={q} onChange={(e) => useApp.setState({ libraryQuery: e.target.value })} />
        <select value={type} onChange={(e) => setType(e.target.value)}>
          <option value="">All types</option>
          <option value="panel">panel</option>
          <option value="back">back</option>
          <option value="edge_band">edge band</option>
        </select>
        <button onClick={() => setEdit(blank())}>New material</button>
      </div>
      <div className="cards">
        {filtered.map((m) => (
          <div className="card" key={m.id}>
            <div className="swatch" style={{ background: m.color }} />
            <strong>{m.name}</strong>
            <div style={{ color: "var(--color-muted-foreground)" }}>
              {m.manufacturer} {m.code} · {m.thickness} mm
            </div>
            <div>
              Sheet {m.sheet_width || "—"} × {m.sheet_height || "—"} · grain {m.grain_direction}
            </div>
            <div style={{ marginTop: 8, display: "flex", gap: 6 }}>
              <button
                onClick={() => {
                  if (project && selectedIds[0]) void api.assignMaterial(project.id, selectedIds[0], m.id).then((p) => useApp.getState().setProject(p));
                }}
              >
                Assign to part
              </button>
              <button onClick={() => setEdit({ ...m })}>Edit</button>
              {m.custom && (
                <button
                  onClick={async () => {
                    await api.deleteMaterial(m.id);
                    useApp.setState({ library: await api.materials(q) });
                  }}
                >
                  Delete
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
      {edit && (
        <div className="card" style={{ marginTop: 16, maxWidth: 480 }}>
          <h3>Material editor</h3>
          {(["name", "manufacturer", "code", "type", "texture"] as const).map((k) => (
            <div className="field" key={k}>
              <label>{k}</label>
              <input value={(edit as never)[k]} onChange={(e) => setEdit({ ...edit, [k]: e.target.value })} />
            </div>
          ))}
          <div className="field">
            <label>thickness</label>
            <input type="number" value={edit.thickness} onChange={(e) => setEdit({ ...edit, thickness: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>sheet W</label>
            <input type="number" value={edit.sheet_width} onChange={(e) => setEdit({ ...edit, sheet_width: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>sheet H</label>
            <input type="number" value={edit.sheet_height} onChange={(e) => setEdit({ ...edit, sheet_height: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>color</label>
            <input type="color" value={edit.color} onChange={(e) => setEdit({ ...edit, color: e.target.value })} />
          </div>
          <div className="field">
            <label>grain</label>
            <select value={edit.grain_direction} onChange={(e) => setEdit({ ...edit, grain_direction: e.target.value as Material["grain_direction"] })}>
              <option>NONE</option>
              <option>LENGTH</option>
              <option>WIDTH</option>
            </select>
          </div>
          <div className="field">
            <label>edge bands</label>
            <input
              value={edit.available_edge_bands.join(",")}
              onChange={(e) => setEdit({ ...edit, available_edge_bands: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })}
            />
          </div>
          <button
            onClick={async () => {
              const exists = library.some((x) => x.id === edit.id && !edit.custom);
              await (library.find((x) => x.id === edit.id) ? api.updateMaterial(edit) : api.createMaterial(edit));
              useApp.setState({ library: await api.materials() });
              setEdit(null);
              void exists;
            }}
          >
            Save
          </button>
          <button onClick={() => setEdit(null)}>Cancel</button>
        </div>
      )}
    </div>
  );
}
