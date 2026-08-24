from __future__ import annotations

from collections import defaultdict

from app.domain.models import GrainDirection, NestedPart, NestedSheet, NestingResult, Project


def _resolved(project: Project) -> tuple[float, float, float, bool, bool]:
    p = project.manufacturing_profile
    n = project.nesting_settings
    return (
        n.kerf if n.kerf is not None else p.default_kerf,
        n.sheet_margin if n.sheet_margin is not None else p.sheet_margin,
        n.min_reusable_offcut if n.min_reusable_offcut is not None else p.min_reusable_offcut,
        n.allow_rotation if n.allow_rotation is not None else p.allow_rotation,
        n.respect_grain if n.respect_grain is not None else p.respect_grain,
    )


def nest_project(project: Project) -> NestingResult:
    kerf, margin, _offcut, allow_rot, respect_grain = _resolved(project)
    groups: dict[tuple[str, float], list] = defaultdict(list)
    unplaced: list[str] = []

    for part in project.parts:
        mat = project.material_by_id(part.material_id)
        if not mat or mat.type == "edge_band":
            unplaced.append(part.id)
            continue
        if mat.sheet_width <= 0 or mat.sheet_height <= 0:
            unplaced.append(part.id)
            continue
        for _ in range(max(1, part.quantity)):
            groups[(mat.id, mat.thickness)].append(part)

    sheets: list[NestedSheet] = []
    sheet_no = 0

    for (mat_id, thickness), parts in groups.items():
        mat = project.material_by_id(mat_id)
        assert mat
        inner_w = mat.sheet_width - 2 * margin
        inner_h = mat.sheet_height - 2 * margin
        remaining = list(parts)
        remaining.sort(key=lambda p: p.geometry.length * p.geometry.width, reverse=True)

        while remaining:
            sheet_no += 1
            placed: list[NestedPart] = []
            # skyline-ish: list of (x, y, w) free top segments starting at y=0
            occup: list[tuple[float, float, float, float]] = []  # x,y,w,h

            def fits(x: float, y: float, w: float, h: float) -> bool:
                if x + w > inner_w + 0.01 or y + h > inner_h + 0.01:
                    return False
                for ox, oy, ow, oh in occup:
                    if not (x + w + kerf <= ox or ox + ow + kerf <= x or y + h + kerf <= oy or oy + oh + kerf <= y):
                        return False
                return True

            still: list = []
            for part in remaining:
                pw, ph = part.geometry.length, part.geometry.width
                orientations: list[tuple[float, float, bool]] = [(pw, ph, False)]
                can_rot = allow_rot
                if respect_grain and part.grain not in {GrainDirection.NONE}:
                    can_rot = False
                if can_rot and abs(pw - ph) > 0.01:
                    orientations.append((ph, pw, True))

                placed_one = False
                for w, h, rot in orientations:
                    candidates: list[tuple[float, float]] = [(0.0, 0.0)]
                    for ox, oy, ow, oh in occup:
                        candidates.append((ox + ow + kerf, oy))
                        candidates.append((ox, oy + oh + kerf))
                    candidates = sorted(set(candidates), key=lambda c: (c[1], c[0]))
                    for x, y in candidates:
                        if fits(x, y, w, h):
                            occup.append((x, y, w, h))
                            placed.append(
                                NestedPart(
                                    part_id=part.id,
                                    x=margin + x,
                                    y=margin + y,
                                    length=w,
                                    width=h,
                                    rotated=rot,
                                )
                            )
                            placed_one = True
                            break
                    if placed_one:
                        break
                if not placed_one:
                    still.append(part)

            if not placed:
                for p in still:
                    unplaced.append(p.id)
                break

            used = sum(np.length * np.width for np in placed)
            area = mat.sheet_width * mat.sheet_height
            sheets.append(
                NestedSheet(
                    sheet_number=sheet_no,
                    material_id=mat.id,
                    material_name=mat.name,
                    thickness=thickness,
                    sheet_width=mat.sheet_width,
                    sheet_height=mat.sheet_height,
                    parts=placed,
                    remaining_area=max(area - used, 0),
                    utilization=round(used / area, 4) if area else 0,
                )
            )
            remaining = still

    return NestingResult(sheets=sheets, kerf=kerf, sheet_margin=margin, unplaced=unplaced)
