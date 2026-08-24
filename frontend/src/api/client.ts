import type { Material, Project, ValidationReport } from "./types";

const json = async (r: Response) => {
  if (!r.ok) {
    const t = await r.text();
    throw new Error(t || r.statusText);
  }
  const ct = r.headers.get("content-type") || "";
  if (ct.includes("application/json")) return r.json();
  return r;
};

export const api = {
  listProjects: () => fetch("/api/projects").then(json) as Promise<{ id: string; name: string; revision: number; dirty: boolean }[]>,
  getProject: (id: string): Promise<Project> => fetch(`/api/projects/${id}`).then(json),
  createProject: (name: string, empty = false): Promise<Project> =>
    fetch(`/api/projects?name=${encodeURIComponent(name)}&empty=${empty}`, { method: "POST" }).then(json),
  save: (id: string): Promise<Project> => fetch(`/api/projects/${id}/save`, { method: "POST" }).then(json),
  saveAs: (id: string, name: string): Promise<Project> =>
    fetch(`/api/projects/${id}/save-as?name=${encodeURIComponent(name)}`, { method: "POST" }).then(json),
  patchPart: (pid: string, partId: string, body: unknown): Promise<Project> =>
    fetch(`/api/projects/${pid}/parts/${partId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json),
  createPart: (pid: string, body: unknown): Promise<Project> =>
    fetch(`/api/projects/${pid}/parts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json),
  deletePart: (pid: string, partId: string): Promise<Project> =>
    fetch(`/api/projects/${pid}/parts/${partId}`, { method: "DELETE" }).then(json),
  duplicatePart: (pid: string, partId: string): Promise<Project> =>
    fetch(`/api/projects/${pid}/parts/${partId}/duplicate`, { method: "POST" }).then(json),
  setEdge: (pid: string, partId: string, edge: string, material_id: string | null, thickness: number) =>
    fetch(`/api/projects/${pid}/parts/${partId}/edge`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ edge, material_id, thickness }),
    }).then(json),
  patchOp: (pid: string, partId: string, opId: string, body: unknown): Promise<Project> =>
    fetch(`/api/projects/${pid}/parts/${partId}/operations/${opId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json),
  deleteOp: (pid: string, partId: string, opId: string): Promise<Project> =>
    fetch(`/api/projects/${pid}/parts/${partId}/operations/${opId}`, { method: "DELETE" }).then(json),
  assignMaterial: (pid: string, partId: string, materialId: string): Promise<Project> =>
    fetch(`/api/projects/${pid}/materials/assign?part_id=${partId}&material_id=${materialId}`, { method: "POST" }).then(json),
  materials: (q?: string, type?: string): Promise<Material[]> => {
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    if (type) p.set("type", type);
    return fetch(`/api/materials?${p}`).then(json);
  },
  createMaterial: (m: Material) =>
    fetch("/api/materials", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(m) }).then(json),
  updateMaterial: (m: Material) =>
    fetch(`/api/materials/${m.id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(m) }).then(json),
  deleteMaterial: (id: string) => fetch(`/api/materials/${id}`, { method: "DELETE" }).then(json),
  validate: (id: string): Promise<ValidationReport> => fetch(`/api/projects/${id}/validation`).then(json),
  cutList: (id: string) => fetch(`/api/projects/${id}/cut-list`).then(json),
  nesting: (id: string) => fetch(`/api/projects/${id}/nesting`).then(json),
  preview: (id: string) => fetch(`/api/projects/${id}/manufacturing/preview`).then(json),
  drawing: (id: string, partId: string) => fetch(`/api/projects/${id}/drawings/${partId}`).then(json),
  undo: (id: string): Promise<Project> => fetch(`/api/projects/${id}/undo`, { method: "POST" }).then(json),
  redo: (id: string): Promise<Project> => fetch(`/api/projects/${id}/redo`, { method: "POST" }).then(json),
  nestSettings: (id: string, body: unknown) =>
    fetch(`/api/projects/${id}/nesting/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json),
  packageUrl: (id: string, mode: string, selected: string[], override: boolean, fmt = "pdf") =>
    `/api/projects/${id}/manufacturing/package?mode=${mode}&selected=${selected.join(",")}&override=${override}&fmt=${fmt}`,
};
