from __future__ import annotations

from app.domain.models import CutListRow, Project
from app.geometry import overall_dimensions
from app.nesting import nest_project


def _edge_summary(part, project: Project) -> str:
    bits = []
    for name, spec in (
        ("T", part.edges.top),
        ("B", part.edges.bottom),
        ("L", part.edges.left),
        ("R", part.edges.right),
    ):
        if spec.enabled:
            mat = project.material_by_id(spec.material_id)
            label = mat.code or mat.name if mat else spec.material_id
            bits.append(f"{name}:{label} {spec.thickness:g}")
        else:
            bits.append(f"{name}:—")
    return " ".join(bits)


def cut_list(project: Project) -> list[CutListRow]:
    rows = []
    for part in project.parts:
        mat = project.material_by_id(part.material_id)
        rows.append(
            CutListRow(
                part_id=part.id,
                name=part.name,
                quantity=part.quantity,
                length=part.geometry.length,
                width=part.geometry.width,
                thickness=part.geometry.thickness,
                material=mat.name if mat else "—",
                material_id=part.material_id,
                grain_direction=part.grain,
                edge_banding=_edge_summary(part, project),
            )
        )
    return rows


def materials_summary(project: Project) -> list[dict]:
    nest = nest_project(project)
    by_mat: dict[str, dict] = {}
    for part in project.parts:
        mat = project.material_by_id(part.material_id)
        if not mat:
            continue
        rec = by_mat.setdefault(
            mat.id,
            {
                "material_id": mat.id,
                "name": mat.name,
                "code": mat.code,
                "type": mat.type,
                "thickness": mat.thickness,
                "sheet_width": mat.sheet_width,
                "sheet_height": mat.sheet_height,
                "part_count": 0,
                "area_mm2": 0.0,
            },
        )
        rec["part_count"] += part.quantity
        rec["area_mm2"] += part.geometry.length * part.geometry.width * part.quantity
    for sheet in nest.sheets:
        rec = by_mat.get(sheet.material_id)
        if rec is not None:
            rec["sheet_count"] = rec.get("sheet_count", 0) + 1
            rec["utilization"] = sheet.utilization
    edge_len = 0.0
    edge_by: dict[str, float] = {}
    for part in project.parts:
        g = part.geometry
        for name, spec in (
            ("top", part.edges.top),
            ("bottom", part.edges.bottom),
            ("left", part.edges.left),
            ("right", part.edges.right),
        ):
            if not spec.enabled:
                continue
            length = g.length if name in {"top", "bottom"} else g.width
            edge_len += length * part.quantity
            edge_by[spec.material_id or ""] = edge_by.get(spec.material_id or "", 0) + length * part.quantity
    return [
        *by_mat.values(),
        {"type": "edge_total_mm", "length_mm": edge_len, "by_material": edge_by},
    ]


def production_preview(project: Project) -> dict:
    dims = overall_dimensions(project)
    nest = nest_project(project)
    machined = [p for p in project.parts if p.operations]
    return {
        "project_id": project.id,
        "name": project.name,
        "revision": project.revision,
        "overall": dims,
        "part_count": len(project.parts),
        "sheet_count": len(nest.sheets),
        "machined_part_count": len(machined),
        "materials": [m.model_dump() for m in project.materials if m.type != "edge_band"],
        "assumptions": [a.model_dump() for a in project.metadata.assumptions],
        "cut_list": [r.model_dump() for r in cut_list(project)],
        "nesting": nest.model_dump(),
        "materials_summary": materials_summary(project),
    }


def part_drawing(project: Project, part_id: str) -> dict:
    part = project.part_by_id(part_id)
    if not part:
        raise KeyError(part_id)
    mat = project.material_by_id(part.material_id)
    ops = []
    for op in part.operations:
        ops.append(
            {
                "id": op.id,
                "type": op.type.value,
                "face": op.face.value,
                "x": op.x,
                "y": op.y,
                "diameter": op.diameter,
                "width": op.width,
                "length": op.length,
                "depth": op.depth,
                "offset": op.offset,
            }
        )
    return {
        "part_id": part.id,
        "name": part.name,
        "material": mat.name if mat else None,
        "thickness": part.geometry.thickness,
        "blank": {
            "length": part.geometry.length,
            "width": part.geometry.width,
            "thickness": part.geometry.thickness,
        },
        "quantity": part.quantity,
        "grain": part.grain.value,
        "origin": "Face A lower-left",
        "x_direction": "+Length",
        "y_direction": "+Width",
        "face_a": "manufacturing +Z",
        "face_b": "manufacturing -Z",
        "orientation": "blank, independent of assembly transform",
        "edges": part.edges.model_dump(),
        "operations": ops,
    }
