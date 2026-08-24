from __future__ import annotations

import uuid

from app.domain.models import (
    FaceId,
    OperationType,
    Part,
    Project,
    Severity,
    ValidationIssue,
    ValidationReport,
)
from app.geometry import aabb_intersect, part_aabb


def _issue(
    severity: Severity,
    code: str,
    message: str,
    entity_type: str,
    entity_id: str,
    property_name: str | None = None,
    **details,
) -> ValidationIssue:
    return ValidationIssue(
        id=str(uuid.uuid4())[:8],
        severity=severity,
        code=code,
        message=message,
        entity_type=entity_type,
        entity_id=entity_id,
        property=property_name,
        details=details,
    )


def _in_blank(part: Part, x: float, y: float, margin: float = 0.0) -> bool:
    return margin <= x <= part.geometry.length - margin and margin <= y <= part.geometry.width - margin


def validate_project(project: Project) -> ValidationReport:
    issues: list[ValidationIssue] = []
    mat_ids = {m.id for m in project.materials}
    edge_ids = {m.id for m in project.materials if m.type == "edge_band"}
    panel_ids = {m.id for m in project.materials if m.type != "edge_band"}

    for part in project.parts:
        g = part.geometry
        if g.length <= 0 or g.width <= 0 or g.thickness <= 0:
            issues.append(
                _issue(
                    Severity.ERROR,
                    "MISSING_DIMENSIONS",
                    f"{part.name} has invalid dimensions.",
                    "PART",
                    part.id,
                    "geometry",
                )
            )
        if not part.material_id:
            issues.append(
                _issue(
                    Severity.ERROR,
                    "MISSING_MATERIAL",
                    f"{part.name} has no material assigned.",
                    "PART",
                    part.id,
                    "material_id",
                )
            )
        else:
            mat = project.material_by_id(part.material_id)
            if part.material_id not in mat_ids:
                issues.append(
                    _issue(
                        Severity.ERROR,
                        "UNRESOLVED_ENTITY",
                        f"{part.name} references unknown material {part.material_id}.",
                        "PART",
                        part.id,
                        "material_id",
                    )
                )
            elif mat and abs(mat.thickness - g.thickness) > 0.15 and mat.type != "edge_band":
                issues.append(
                    _issue(
                        Severity.WARNING,
                        "UNKNOWN_THICKNESS",
                        f"{part.name} thickness {g.thickness} mm does not match material {mat.thickness} mm.",
                        "PART",
                        part.id,
                        "geometry.thickness",
                    )
                )
            if mat and mat.type != "edge_band" and (mat.sheet_width <= 0 or mat.sheet_height <= 0):
                issues.append(
                    _issue(
                        Severity.ERROR,
                        "MISSING_NESTING_DATA",
                        f"Material {mat.name} has no sheet size.",
                        "MATERIAL",
                        mat.id,
                        "sheet_width",
                    )
                )

        for edge_name, spec in (
            ("top", part.edges.top),
            ("bottom", part.edges.bottom),
            ("left", part.edges.left),
            ("right", part.edges.right),
        ):
            if spec.material_id:
                if spec.material_id not in mat_ids:
                    issues.append(
                        _issue(
                            Severity.ERROR,
                            "INVALID_EDGE_BANDING",
                            f"{part.name} {edge_name} edge references unknown material.",
                            "PART",
                            part.id,
                            f"edges.{edge_name}",
                        )
                    )
                elif spec.material_id not in edge_ids and spec.material_id in panel_ids:
                    issues.append(
                        _issue(
                            Severity.WARNING,
                            "INVALID_EDGE_BANDING",
                            f"{part.name} {edge_name} uses a panel material as edge band.",
                            "PART",
                            part.id,
                            f"edges.{edge_name}",
                        )
                    )
                if spec.thickness <= 0:
                    issues.append(
                        _issue(
                            Severity.ERROR,
                            "INVALID_EDGE_BANDING",
                            f"{part.name} {edge_name} edge has material but zero thickness.",
                            "PART",
                            part.id,
                            f"edges.{edge_name}",
                        )
                    )

        for op in part.operations:
            r = (op.diameter or 0) / 2
            margin = r if op.type.value in {"HOLE", "EDGE_HOLE"} else 0
            if op.type.value in {"HOLE", "EDGE_HOLE", "CUTOUT", "MILL"}:
                if not _in_blank(part, op.x, op.y, margin):
                    issues.append(
                        _issue(
                            Severity.ERROR,
                            "HOLE_OUTSIDE_BOUNDARY" if "HOLE" in op.type.value else "OPERATION_OUTSIDE_PART",
                            f"{op.type.value} {op.id} lies outside {part.name} boundary.",
                            "PART",
                            part.id,
                            "operations",
                            operation_id=op.id,
                        )
                    )
            if op.depth <= 0:
                issues.append(
                    _issue(
                        Severity.ERROR,
                        "INVALID_HOLE_DEPTH",
                        f"Operation {op.id} has invalid depth {op.depth}.",
                        "PART",
                        part.id,
                        "operations",
                        operation_id=op.id,
                    )
                )
            elif op.depth > g.thickness + 0.01 and op.face in {FaceId.A, FaceId.B}:
                issues.append(
                    _issue(
                        Severity.ERROR,
                        "INVALID_HOLE_DEPTH",
                        f"Operation {op.id} depth {op.depth} mm exceeds thickness {g.thickness} mm.",
                        "PART",
                        part.id,
                        "operations",
                        operation_id=op.id,
                    )
                )
            if op.type == OperationType.GROOVE and op.length and op.x + op.length > g.length + 0.01:
                issues.append(
                    _issue(
                        Severity.ERROR,
                        "OPERATION_OUTSIDE_PART",
                        f"Groove {op.id} extends past {part.name} length.",
                        "PART",
                        part.id,
                        "operations",
                        operation_id=op.id,
                    )
                )

        # operation pairwise distance (simple conflict)
        holes = [o for o in part.operations if o.type.value in {"HOLE", "EDGE_HOLE"} and o.diameter]
        for i, a in enumerate(holes):
            for b in holes[i + 1 :]:
                dx, dy = a.x - b.x, a.y - b.y
                min_d = ((a.diameter or 0) + (b.diameter or 0)) / 2
                if dx * dx + dy * dy < min_d * min_d - 0.01:
                    issues.append(
                        _issue(
                            Severity.WARNING,
                            "OPERATION_CONFLICT",
                            f"Holes {a.id} and {b.id} overlap on {part.name}.",
                            "PART",
                            part.id,
                            "operations",
                        )
                    )

    for c in project.constraints:
        if not c.resolved:
            issues.append(
                _issue(
                    Severity.ERROR,
                    "UNRESOLVED_CONSTRAINT",
                    c.message or f"Constraint {c.id} is unresolved.",
                    "CONSTRAINT",
                    c.id,
                )
            )
        for eid in c.entity_ids:
            if not project.part_by_id(eid) and eid not in {h.id for h in project.hardware}:
                issues.append(
                    _issue(
                        Severity.ERROR,
                        "UNRESOLVED_ENTITY",
                        f"Constraint {c.id} references missing entity {eid}.",
                        "CONSTRAINT",
                        c.id,
                    )
                )

    vis_parts = [p for p in project.parts if p.visibility]
    boxes = [(p, part_aabb(p)) for p in vis_parts]
    for i, (pa, ba) in enumerate(boxes):
        for pb, bb in boxes[i + 1 :]:
            if aabb_intersect(ba, bb, eps=0.5):
                issues.append(
                    _issue(
                        Severity.WARNING,
                        "PART_INTERSECTION",
                        f"{pa.name} intersects {pb.name}.",
                        "PART",
                        pa.id,
                        None,
                        other_id=pb.id,
                    )
                )

    return ValidationReport(project_id=project.id, revision=project.revision, issues=issues)
