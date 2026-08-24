"""stdio MCP server. Tools mutate Furniture Core through the local HTTP API."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

API = os.environ.get("FURNITURE_API", "http://127.0.0.1:8000")
mcp = FastMCP("ai-furniture-editor")


def _client() -> httpx.Client:
    return httpx.Client(base_url=API, timeout=30.0, headers={"x-source": "LLM"})


def _raise(r: httpx.Response) -> Any:
    if r.status_code >= 400:
        raise RuntimeError(r.text)
    if r.headers.get("content-type", "").startswith("application/json"):
        return r.json()
    return {"ok": True, "bytes": len(r.content)}


@mcp.tool()
def project_list() -> Any:
    """List local furniture projects."""
    with _client() as c:
        return _raise(c.get("/projects"))


@mcp.tool()
def project_get(project_id: str) -> Any:
    """Get the full Project Model (single source of truth)."""
    with _client() as c:
        return _raise(c.get(f"/projects/{project_id}"))


@mcp.tool()
def project_create(name: str = "Untitled", empty: bool = False) -> Any:
    """Create a project. empty=false seeds the demo wardrobe."""
    with _client() as c:
        return _raise(c.post("/projects", params={"name": name, "empty": empty}))


@mcp.tool()
def project_save(project_id: str) -> Any:
    """Persist project.json to local disk."""
    with _client() as c:
        return _raise(c.post(f"/projects/{project_id}/save"))


@mcp.tool()
def parts_list(project_id: str) -> Any:
    """List parts in a project."""
    with _client() as c:
        p = _raise(c.get(f"/projects/{project_id}"))
        return [
            {
                "id": x["id"],
                "name": x["name"],
                "semantic_role": x["semantic_role"],
                "geometry": x["geometry"],
                "transform": x["transform"],
                "material_id": x["material_id"],
            }
            for x in p["parts"]
        ]


@mcp.tool()
def parts_get(project_id: str, part_id: str) -> Any:
    with _client() as c:
        p = _raise(c.get(f"/projects/{project_id}"))
        part = next((x for x in p["parts"] if x["id"] == part_id), None)
        if not part:
            raise RuntimeError(f"Part {part_id} not found")
        return part


@mcp.tool()
def parts_create(
    project_id: str,
    name: str,
    length: float,
    width: float,
    thickness: float,
    x: float = 0,
    y: float = 0,
    z: float = 0,
    rx: float = 0,
    ry: float = 0,
    rz: float = 0,
    semantic_role: str = "panel",
    material_id: str | None = None,
) -> Any:
    """Create a parametric panel part. Dimensions millimetres. Position is panel centre in global CS."""
    with _client() as c:
        return _raise(
            c.post(
                f"/projects/{project_id}/parts",
                json={
                    "name": name,
                    "semantic_role": semantic_role,
                    "length": length,
                    "width": width,
                    "thickness": thickness,
                    "x": x,
                    "y": y,
                    "z": z,
                    "rx": rx,
                    "ry": ry,
                    "rz": rz,
                    "material_id": material_id,
                },
            )
        )


@mcp.tool()
def parts_update(project_id: str, part_id: str, patch: dict) -> Any:
    """Patch a part. Transform/geometry values are millimetres and degrees."""
    with _client() as c:
        return _raise(c.patch(f"/projects/{project_id}/parts/{part_id}", json=patch))


@mcp.tool()
def parts_delete(project_id: str, part_id: str) -> Any:
    with _client() as c:
        return _raise(c.delete(f"/projects/{project_id}/parts/{part_id}"))


@mcp.tool()
def parts_duplicate(project_id: str, part_id: str) -> Any:
    with _client() as c:
        return _raise(c.post(f"/projects/{project_id}/parts/{part_id}/duplicate"))


@mcp.tool()
def parts_set_transform(
    project_id: str, part_id: str, x: float, y: float, z: float, rx: float = 0, ry: float = 0, rz: float = 0
) -> Any:
    return parts_update(project_id, part_id, {"transform": {"x": x, "y": y, "z": z, "rx": rx, "ry": ry, "rz": rz}})


@mcp.tool()
def parts_set_dimensions(project_id: str, part_id: str, length: float, width: float, thickness: float) -> Any:
    if min(length, width, thickness) <= 0:
        raise ValueError("Dimensions must be positive millimetres.")
    return parts_update(
        project_id, part_id, {"geometry": {"length": length, "width": width, "thickness": thickness}}
    )


@mcp.tool()
def parts_set_material(project_id: str, part_id: str, material_id: str) -> Any:
    with _client() as c:
        return _raise(
            c.post(
                f"/projects/{project_id}/materials/assign",
                params={"part_id": part_id, "material_id": material_id},
            )
        )


@mcp.tool()
def parts_set_edge_band(
    project_id: str, part_id: str, edge: str, material_id: str | None, thickness: float = 0.8
) -> Any:
    """edge is top|bottom|left|right in manufacturing CS."""
    with _client() as c:
        return _raise(
            c.post(
                f"/projects/{project_id}/parts/{part_id}/edge",
                json={"edge": edge, "material_id": material_id, "thickness": thickness},
            )
        )


@mcp.tool()
def materials_list(q: str | None = None, type: str | None = None) -> Any:
    with _client() as c:
        params = {}
        if q:
            params["q"] = q
        if type:
            params["type"] = type
        return _raise(c.get("/materials", params=params))


@mcp.tool()
def materials_get(material_id: str) -> Any:
    with _client() as c:
        return _raise(c.get(f"/materials/{material_id}"))


@mcp.tool()
def materials_search(query: str) -> Any:
    return materials_list(q=query)


@mcp.tool()
def materials_create(material: dict) -> Any:
    with _client() as c:
        return _raise(c.post("/materials", json=material))


@mcp.tool()
def materials_update(material_id: str, material: dict) -> Any:
    material["id"] = material_id
    with _client() as c:
        return _raise(c.put(f"/materials/{material_id}", json=material))


@mcp.tool()
def operations_list(project_id: str, part_id: str | None = None) -> Any:
    with _client() as c:
        params = {"part_id": part_id} if part_id else {}
        return _raise(c.get(f"/projects/{project_id}/operations", params=params))


@mcp.tool()
def operations_create(
    project_id: str,
    part_id: str,
    type: str,
    x: float,
    y: float,
    depth: float,
    face: str = "A",
    diameter: float | None = None,
    width: float | None = None,
    length: float | None = None,
    offset: float | None = None,
) -> Any:
    with _client() as c:
        return _raise(
            c.post(
                f"/projects/{project_id}/parts/{part_id}/operations",
                json={
                    "type": type,
                    "face": face,
                    "x": x,
                    "y": y,
                    "depth": depth,
                    "diameter": diameter,
                    "width": width,
                    "length": length,
                    "offset": offset,
                },
            )
        )


@mcp.tool()
def operations_update(project_id: str, part_id: str, op_id: str, patch: dict) -> Any:
    with _client() as c:
        return _raise(c.patch(f"/projects/{project_id}/parts/{part_id}/operations/{op_id}", json=patch))


@mcp.tool()
def operations_delete(project_id: str, part_id: str, op_id: str) -> Any:
    with _client() as c:
        return _raise(c.delete(f"/projects/{project_id}/parts/{part_id}/operations/{op_id}"))


@mcp.tool()
def validation_run(project_id: str) -> Any:
    with _client() as c:
        return _raise(c.get(f"/projects/{project_id}/validation"))


@mcp.tool()
def manufacturing_preview(project_id: str) -> Any:
    with _client() as c:
        return _raise(c.get(f"/projects/{project_id}/manufacturing/preview"))


@mcp.tool()
def nesting_preview(project_id: str) -> Any:
    with _client() as c:
        return _raise(c.get(f"/projects/{project_id}/nesting"))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
