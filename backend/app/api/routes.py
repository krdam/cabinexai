from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.context import mutation_source
from app.domain.models import (
    DrawingMode,
    EdgeSpec,
    GrainDirection,
    MachiningOperation,
    Material,
    MutationSource,
    NestingSettings,
    PanelGeometry,
    Part,
    ProductionProfile,
    Project,
    Transform,
)
from app.export.pdf import build_manufacturing_pdf
from app.events import bus
from app.geometry import overall_dimensions
from app.manufacturing import cut_list, part_drawing, production_preview
from app.nesting import nest_project
from app.persistence.store import store
from app.validation import validate_project

router = APIRouter()


def dump_project(project: Project) -> dict:
    data = project.model_dump(mode="json")
    data["overall"] = overall_dimensions(project)
    return data


class WsHub:
    def __init__(self) -> None:
        self.clients: dict[str, list[WebSocket]] = {}

    async def connect(self, project_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.setdefault(project_id, []).append(ws)

    def disconnect(self, project_id: str, ws: WebSocket) -> None:
        self.clients[project_id] = [c for c in self.clients.get(project_id, []) if c is not ws]

    async def broadcast(self, project_id: str, payload: dict) -> None:
        dead = []
        for ws in self.clients.get(project_id, []):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(project_id, ws)


hub = WsHub()


async def _on_event(evt) -> None:
    await hub.broadcast(
        evt.project_id,
        {
            "event": evt.event,
            "project_id": evt.project_id,
            "revision": evt.revision,
            "source": evt.source,
            "changed_entities": evt.changed_entities,
            "project": dump_project(store.get(evt.project_id)),
        },
    )


bus.subscribe("project.updated", _on_event)


def _src(_header: str | None = None) -> MutationSource:
    raw = (_header or mutation_source.get() or "USER").upper()
    if raw == "LLM":
        return MutationSource.LLM
    return MutationSource.USER


class PartCreate(BaseModel):
    name: str = "Panel"
    semantic_role: str = "panel"
    assembly_id: str | None = None
    length: float = Field(600, gt=0)
    width: float = Field(400, gt=0)
    thickness: float = Field(18, gt=0)
    x: float = 0
    y: float = 0
    z: float = 0
    rx: float = 0
    ry: float = 0
    rz: float = 0
    material_id: str | None = None
    grain: GrainDirection = GrainDirection.LENGTH


class PartPatch(BaseModel):
    name: str | None = None
    semantic_role: str | None = None
    visibility: bool | None = None
    locked: bool | None = None
    material_id: str | None = None
    grain: GrainDirection | None = None
    color_override: str | None = None
    texture_override: str | None = None
    transform: Transform | None = None
    geometry: PanelGeometry | None = None
    edges: dict[str, Any] | None = None
    quantity: int | None = None


class EdgePatch(BaseModel):
    edge: str
    material_id: str | None = None
    thickness: float = 0


class OpCreate(BaseModel):
    type: str
    face: str = "A"
    x: float = 0
    y: float = 0
    diameter: float | None = None
    width: float | None = None
    length: float | None = None
    depth: float = 10
    offset: float | None = None


@router.get("/health")
def health():
    return {"ok": True, "mcp": True}


@router.get("/projects")
def list_projects():
    return store.list_projects()


@router.post("/projects")
def create_project(name: str = "Untitled", empty: bool = False):
    p = store.create_empty(name) if empty else store.create(name)
    return dump_project(p)


@router.get("/projects/{project_id}")
def get_project(project_id: str):
    try:
        return dump_project(store.get(project_id))
    except KeyError:
        raise HTTPException(404, "Project not found.")


@router.post("/projects/{project_id}/save")
def save_project(project_id: str):
    try:
        return dump_project(store.save(project_id))
    except KeyError:
        raise HTTPException(404, "Project not found.")


@router.post("/projects/{project_id}/save-as")
def save_as(project_id: str, name: str):
    try:
        return dump_project(store.save_as(project_id, name))
    except KeyError:
        raise HTTPException(404, "Project not found.")


@router.get("/projects/{project_id}/dimensions")
def dims(project_id: str):
    return overall_dimensions(store.get(project_id))


@router.websocket("/realtime/projects/{project_id}")
async def ws_project(websocket: WebSocket, project_id: str):
    await hub.connect(project_id, websocket)
    try:
        await websocket.send_json(
            {
                "event": "hello",
                "project_id": project_id,
                "project": dump_project(store.get(project_id)),
            }
        )
        while True:
            await websocket.receive_text()
    except (WebSocketDisconnect, KeyError):
        hub.disconnect(project_id, websocket)


@router.post("/projects/{project_id}/parts")
async def create_part(project_id: str, body: PartCreate, x_source: str | None = None):
    def fn(p: Project) -> Project:
        if body.assembly_id and not p.assembly_by_id(body.assembly_id):
            raise HTTPException(400, "Assembly not found.")
        aid = body.assembly_id or (p.assemblies[0].id if p.assemblies else None)
        if not aid:
            raise HTTPException(400, "Project has no assembly.")
        pid = store.next_part_id(p)
        part = Part(
            id=pid,
            name=body.name,
            semantic_role=body.semantic_role,
            assembly_id=aid,
            geometry=PanelGeometry(length=body.length, width=body.width, thickness=body.thickness),
            transform=Transform(x=body.x, y=body.y, z=body.z, rx=body.rx, ry=body.ry, rz=body.rz),
            material_id=body.material_id or next((m.id for m in p.materials if m.type == "panel"), None),
            grain=body.grain,
        )
        p.parts.append(part)
        asm = p.assembly_by_id(aid)
        if asm and part.id not in asm.part_ids:
            asm.part_ids.append(part.id)
        return p

    try:
        updated = await store.mutate(project_id, _src(x_source), "part:new", "create", fn)
    except KeyError:
        raise HTTPException(404, "Project not found.")
    return dump_project(updated)


@router.patch("/projects/{project_id}/parts/{part_id}")
async def patch_part(project_id: str, part_id: str, body: PartPatch, x_source: str | None = None):
    def fn(p: Project) -> Project:
        part = p.part_by_id(part_id)
        if not part:
            raise HTTPException(404, "Part not found.")
        if part.locked and body.transform is not None:
            raise HTTPException(400, "Part is locked.")
        data = body.model_dump(exclude_unset=True)
        if "edges" in data and data["edges"] is not None:
            for k, v in data.pop("edges").items():
                setattr(part.edges, k, EdgeSpec.model_validate(v))
        for k, v in data.items():
            if k == "transform" and v is not None:
                part.transform = Transform.model_validate(v)
            elif k == "geometry" and v is not None:
                part.geometry = PanelGeometry.model_validate(v)
            elif hasattr(part, k) and v is not None:
                setattr(part, k, v)
        if part.material_id and not p.material_by_id(part.material_id):
            raise HTTPException(400, "Material reference does not exist.")
        return p

    updated = await store.mutate(
        project_id,
        _src(x_source),
        f"part:{part_id}",
        "update",
        fn,
        new_value=body.model_dump(exclude_unset=True),
        changed=[f"part:{part_id}"],
    )
    return dump_project(updated)


@router.post("/projects/{project_id}/parts/{part_id}/duplicate")
async def duplicate_part(project_id: str, part_id: str, x_source: str | None = None):
    def fn(p: Project) -> Project:
        src = p.part_by_id(part_id)
        if not src:
            raise HTTPException(404, "Part not found.")
        clone = Part.model_validate(src.model_dump())
        clone.id = store.next_part_id(p)
        clone.name = src.name + " copy"
        clone.transform.x += 40
        clone.operations = [MachiningOperation.model_validate({**o.model_dump(), "id": f"{clone.id}-{o.id.split('-')[-1]}"}) for o in src.operations]
        p.parts.append(clone)
        asm = p.assembly_by_id(src.assembly_id)
        if asm:
            asm.part_ids.append(clone.id)
        return p

    updated = await store.mutate(project_id, _src(x_source), f"part:{part_id}", "duplicate", fn)
    return dump_project(updated)


@router.delete("/projects/{project_id}/parts/{part_id}")
async def delete_part(project_id: str, part_id: str, x_source: str | None = None):
    def fn(p: Project) -> Project:
        if not p.part_by_id(part_id):
            raise HTTPException(404, "Part not found.")
        p.parts = [x for x in p.parts if x.id != part_id]
        for a in p.assemblies:
            a.part_ids = [i for i in a.part_ids if i != part_id]
        return p

    updated = await store.mutate(project_id, _src(x_source), f"part:{part_id}", "delete", fn)
    return dump_project(updated)


@router.post("/projects/{project_id}/parts/{part_id}/edge")
async def set_edge(project_id: str, part_id: str, body: EdgePatch, x_source: str | None = None):
    if body.edge not in {"top", "bottom", "left", "right"}:
        raise HTTPException(400, "Edge must be top, bottom, left or right.")

    def fn(p: Project) -> Project:
        part = p.part_by_id(part_id)
        if not part:
            raise HTTPException(404, "Part not found.")
        if body.material_id and not p.material_by_id(body.material_id):
            raise HTTPException(400, "Edge band material does not exist.")
        setattr(part.edges, body.edge, EdgeSpec(material_id=body.material_id, thickness=body.thickness))
        return p

    updated = await store.mutate(project_id, _src(x_source), f"part:{part_id}", "set_edge_band", fn)
    return dump_project(updated)


@router.get("/projects/{project_id}/operations")
def list_ops(project_id: str, part_id: str | None = None):
    p = store.get(project_id)
    parts = [p.part_by_id(part_id)] if part_id else p.parts
    out = []
    for part in parts:
        if not part:
            continue
        for op in part.operations:
            out.append({"part_id": part.id, **op.model_dump(mode="json")})
    return out


@router.post("/projects/{project_id}/parts/{part_id}/operations")
async def create_op(project_id: str, part_id: str, body: OpCreate, x_source: str | None = None):
    def fn(p: Project) -> Project:
        part = p.part_by_id(part_id)
        if not part:
            raise HTTPException(404, "Part not found.")
        n = len(part.operations) + 1
        op = MachiningOperation(
            id=f"{part_id}-OP{n:02d}",
            type=body.type,
            face=body.face,
            x=body.x,
            y=body.y,
            diameter=body.diameter,
            width=body.width,
            length=body.length,
            depth=body.depth,
            offset=body.offset,
        )
        part.operations.append(op)
        return p

    updated = await store.mutate(project_id, _src(x_source), f"part:{part_id}", "operation.create", fn)
    return dump_project(updated)


@router.patch("/projects/{project_id}/parts/{part_id}/operations/{op_id}")
async def patch_op(project_id: str, part_id: str, op_id: str, body: dict, x_source: str | None = None):
    def fn(p: Project) -> Project:
        part = p.part_by_id(part_id)
        if not part:
            raise HTTPException(404, "Part not found.")
        op = next((o for o in part.operations if o.id == op_id), None)
        if not op:
            raise HTTPException(404, "Operation not found.")
        for k, v in body.items():
            if hasattr(op, k) and k != "id":
                setattr(op, k, v)
        return p

    updated = await store.mutate(project_id, _src(x_source), f"operation:{op_id}", "update", fn)
    return dump_project(updated)


@router.delete("/projects/{project_id}/parts/{part_id}/operations/{op_id}")
async def delete_op(project_id: str, part_id: str, op_id: str, x_source: str | None = None):
    def fn(p: Project) -> Project:
        part = p.part_by_id(part_id)
        if not part:
            raise HTTPException(404, "Part not found.")
        part.operations = [o for o in part.operations if o.id != op_id]
        return p

    updated = await store.mutate(project_id, _src(x_source), f"operation:{op_id}", "delete", fn)
    return dump_project(updated)


@router.get("/materials")
def list_materials(q: str | None = None, type: str | None = None):
    mats = store.library_materials()
    if q:
        ql = q.lower()
        mats = [m for m in mats if ql in m.name.lower() or ql in m.code.lower() or ql in m.manufacturer.lower()]
    if type:
        mats = [m for m in mats if m.type == type]
    return [m.model_dump(mode="json") for m in mats]


@router.get("/materials/{material_id}")
def get_material(material_id: str):
    mats = [m for m in store.library_materials() if m.id == material_id]
    if not mats:
        raise HTTPException(404, "Material not found.")
    return mats[0].model_dump(mode="json")


@router.post("/materials")
def create_material(body: Material):
    body.custom = True
    return store.upsert_library_material(body).model_dump(mode="json")


@router.put("/materials/{material_id}")
def update_material(material_id: str, body: Material):
    body.id = material_id
    return store.upsert_library_material(body).model_dump(mode="json")


@router.delete("/materials/{material_id}")
def delete_material(material_id: str):
    store.delete_library_material(material_id)
    return {"ok": True}


@router.post("/projects/{project_id}/materials/assign")
async def assign_material(project_id: str, part_id: str, material_id: str, x_source: str | None = None):
    def fn(p: Project) -> Project:
        part = p.part_by_id(part_id)
        if not part:
            raise HTTPException(404, "Part not found.")
        lib = next((m for m in store.library_materials() if m.id == material_id), None)
        if not lib and not p.material_by_id(material_id):
            raise HTTPException(400, "Material does not exist.")
        if lib and not p.material_by_id(lib.id):
            p.materials.append(lib)
        part.material_id = material_id
        mat = p.material_by_id(material_id)
        if mat and mat.type != "edge_band":
            part.geometry.thickness = mat.thickness
        return p

    updated = await store.mutate(project_id, _src(x_source), f"part:{part_id}", "set_material", fn)
    return dump_project(updated)


@router.get("/projects/{project_id}/validation")
def validation(project_id: str):
    report = validate_project(store.get(project_id))
    return {
        **report.model_dump(mode="json"),
        "error_count": report.error_count,
        "warning_count": report.warning_count,
        "blocking": report.blocking,
    }


@router.get("/projects/{project_id}/cut-list")
def get_cut_list(project_id: str):
    return [r.model_dump(mode="json") for r in cut_list(store.get(project_id))]


@router.get("/projects/{project_id}/nesting")
def get_nesting(project_id: str):
    return nest_project(store.get(project_id)).model_dump(mode="json")


@router.put("/projects/{project_id}/nesting/settings")
async def nest_settings(project_id: str, body: NestingSettings):
    def fn(p: Project) -> Project:
        p.nesting_settings = body
        return p

    updated = await store.mutate(project_id, MutationSource.USER, "nesting", "settings", fn)
    return updated.nesting_settings.model_dump()


@router.get("/projects/{project_id}/manufacturing/preview")
def mfg_preview(project_id: str):
    return production_preview(store.get(project_id))


@router.get("/projects/{project_id}/drawings/{part_id}")
def drawing(project_id: str, part_id: str):
    try:
        return part_drawing(store.get(project_id), part_id)
    except KeyError:
        raise HTTPException(404, "Part not found.")


@router.get("/projects/{project_id}/manufacturing/package")
def mfg_package(
    project_id: str,
    mode: DrawingMode = DrawingMode.MACHINED,
    selected: str = "",
    override: bool = False,
    fmt: str = "pdf",
):
    project = store.get(project_id)
    ids = [s for s in selected.split(",") if s]
    if fmt == "json":
        return production_preview(project)
    if fmt == "csv":
        rows = cut_list(project)
        lines = ["part_id,name,qty,length,width,thickness,material,grain,edges"]
        for r in rows:
            lines.append(
                f"{r.part_id},{r.name},{r.quantity},{r.length},{r.width},{r.thickness},{r.material},{r.grain_direction.value},{r.edge_banding.replace(',', ';')}"
            )
        return Response("\n".join(lines), media_type="text/csv")
    try:
        pdf = build_manufacturing_pdf(project, mode=mode, selected_ids=ids, override_errors=override)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{project.name}-manufacturing.pdf"'},
    )


@router.post("/projects/{project_id}/undo")
async def undo(project_id: str):
    try:
        p = store.undo(project_id)
        from app.domain.models import ProjectEvent

        await bus.publish(
            ProjectEvent(project_id=project_id, revision=p.revision, source="USER", changed_entities=["history"])
        )
        return dump_project(p)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/projects/{project_id}/redo")
async def redo(project_id: str):
    try:
        p = store.redo(project_id)
        from app.domain.models import ProjectEvent

        await bus.publish(
            ProjectEvent(project_id=project_id, revision=p.revision, source="USER", changed_entities=["history"])
        )
        return dump_project(p)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/projects/{project_id}/history")
def history(project_id: str):
    return [h.model_dump(mode="json") for h in store.get(project_id).history]


@router.get("/settings")
def get_settings():
    return store.settings().model_dump(mode="json")


@router.put("/settings")
def put_settings(body: dict):
    s = store.settings()
    if "production_profile" in body:
        s.production_profile = ProductionProfile.model_validate(body["production_profile"])
    if "autosave_seconds" in body:
        s.autosave_seconds = body["autosave_seconds"]
    return store.save_settings(s).model_dump(mode="json")


@router.get("/assemblies/{project_id}")
def assemblies(project_id: str):
    return [a.model_dump(mode="json") for a in store.get(project_id).assemblies]
