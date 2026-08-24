from __future__ import annotations

import math

from app.domain.models import Part, Project, Transform


def _rot_matrix(rx: float, ry: float, rz: float) -> list[list[float]]:
    ax, ay, az = map(math.radians, (rx, ry, rz))
    cx, sx = math.cos(ax), math.sin(ax)
    cy, sy = math.cos(ay), math.sin(ay)
    cz, sz = math.cos(az), math.sin(az)
    # Rz * Ry * Rx
    return [
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ]


def _mul(m: list[list[float]], v: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    )


def part_corners(part: Part) -> list[tuple[float, float, float]]:
    g = part.geometry
    hx, hy, hz = g.length / 2, g.width / 2, g.thickness / 2
    local = [
        (-hx, -hy, -hz),
        (hx, -hy, -hz),
        (hx, hy, -hz),
        (-hx, hy, -hz),
        (-hx, -hy, hz),
        (hx, -hy, hz),
        (hx, hy, hz),
        (-hx, hy, hz),
    ]
    t = part.transform
    m = _rot_matrix(t.rx, t.ry, t.rz)
    return [(_mul(m, c)[0] + t.x, _mul(m, c)[1] + t.y, _mul(m, c)[2] + t.z) for c in local]


def part_aabb(part: Part) -> tuple[float, float, float, float, float, float]:
    pts = part_corners(part)
    xs, ys, zs = zip(*pts)
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def aabb_intersect(
    a: tuple[float, float, float, float, float, float],
    b: tuple[float, float, float, float, float, float],
    eps: float = 0.2,
) -> bool:
    return not (
        a[3] <= b[0] + eps
        or b[3] <= a[0] + eps
        or a[4] <= b[1] + eps
        or b[4] <= a[1] + eps
        or a[5] <= b[2] + eps
        or b[5] <= a[2] + eps
    )


def project_aabb(project: Project) -> tuple[float, float, float]:
    vis = [p for p in project.parts if p.visibility]
    if not vis:
        return 0.0, 0.0, 0.0
    boxes = [part_aabb(p) for p in vis]
    minx = min(b[0] for b in boxes)
    miny = min(b[1] for b in boxes)
    minz = min(b[2] for b in boxes)
    maxx = max(b[3] for b in boxes)
    maxy = max(b[4] for b in boxes)
    maxz = max(b[5] for b in boxes)
    return maxx - minx, maxy - miny, maxz - minz


def overall_dimensions(project: Project) -> dict[str, float]:
    w, d, h = project_aabb(project)
    return {"width": round(w, 2), "depth": round(d, 2), "height": round(h, 2)}
