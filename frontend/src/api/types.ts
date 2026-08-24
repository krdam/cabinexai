export type Grain = "NONE" | "LENGTH" | "WIDTH";
export type FaceId = "A" | "B" | "LEFT" | "RIGHT" | "TOP" | "BOTTOM";
export type OpType = "HOLE" | "EDGE_HOLE" | "GROOVE" | "RABBET" | "CUTOUT" | "MILL";
export type Mode = "design" | "inspect" | "materials" | "production";

export interface Transform {
  x: number; y: number; z: number;
  rx: number; ry: number; rz: number;
}
export interface Geometry { length: number; width: number; thickness: number; }
export interface EdgeSpec { material_id: string | null; thickness: number; }
export interface PartEdges { top: EdgeSpec; bottom: EdgeSpec; left: EdgeSpec; right: EdgeSpec; }
export interface Operation {
  id: string; type: OpType; face: FaceId;
  x: number; y: number;
  diameter: number | null; width: number | null; length: number | null;
  depth: number; offset: number | null; visible: boolean; notes: string;
}
export interface Part {
  id: string; name: string; semantic_role: string; assembly_id: string;
  geometry: Geometry; transform: Transform;
  material_id: string | null; grain: Grain; edges: PartEdges;
  operations: Operation[]; constraints: string[];
  visibility: boolean; locked: boolean; quantity: number;
  color_override: string | null; texture_override: string | null;
}
export interface Assembly {
  id: string; name: string; parent_id: string | null;
  part_ids: string[]; hardware_ids: string[];
}
export interface Material {
  id: string; name: string; manufacturer: string; code: string; type: string;
  thickness: number; sheet_width: number; sheet_height: number;
  grain_direction: Grain; texture: string; color: string;
  available_edge_bands: string[]; custom: boolean;
}
export interface Assumption {
  id: string; key: string; value: string; provenance: string; message: string; entity_id: string | null;
}
export interface HistoryEntry {
  id: string; timestamp: string; source: string; entity: string;
  operation: string; old_value: unknown; new_value: unknown; revision: number;
}
export interface Project {
  id: string; name: string; revision: number; dirty: boolean;
  assemblies: Assembly[]; parts: Part[]; materials: Material[];
  hardware: { id: string; name: string; type: string; quantity: number; part_ids: string[] }[];
  constraints: { id: string; type: string; entity_ids: string[]; resolved: boolean; message: string }[];
  manufacturing_profile: {
    id: string; name: string; default_kerf: number; sheet_margin: number;
    min_reusable_offcut: number; allow_rotation: boolean; respect_grain: boolean;
    default_visible_edge: string; default_hidden_edge: string;
    default_construction_assumptions: string;
  };
  nesting_settings: {
    kerf: number | null; sheet_margin: number | null; min_reusable_offcut: number | null;
    allow_rotation: boolean | null; respect_grain: boolean | null;
  };
  metadata: { created_at: string; updated_at: string; units: string; notes: string; assumptions: Assumption[] };
  history: HistoryEntry[];
}
export interface ValidationIssue {
  id: string; severity: "INFO" | "WARNING" | "ERROR"; code: string; message: string;
  entity_type: string; entity_id: string; property: string | null; details: Record<string, unknown>;
}
export interface ValidationReport {
  project_id: string; revision: number; issues: ValidationIssue[];
  error_count: number; warning_count: number; blocking: boolean;
}
export interface NestedSheet {
  sheet_number: number; material_id: string; material_name: string; thickness: number;
  sheet_width: number; sheet_height: number;
  parts: { part_id: string; x: number; y: number; length: number; width: number; rotated: boolean }[];
  remaining_area: number; utilization: number;
}
