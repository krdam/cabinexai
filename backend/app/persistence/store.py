from __future__ import annotations

import json
import sqlite3
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from app.domain.demo import default_materials, demo_cabinet
from app.domain.models import (
    AppSettings,
    Assembly,
    HistoryEntry,
    Material,
    MutationSource,
    Part,
    Project,
    ProjectEvent,
)
from app.events import bus

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PROJECTS = DATA / "projects"
DB = DATA / "library.sqlite"
SETTINGS = DATA / "settings.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class FurnitureStore:
    """Authoritative Project Model owner (Furniture Core)."""

    def __init__(self) -> None:
        DATA.mkdir(parents=True, exist_ok=True)
        PROJECTS.mkdir(parents=True, exist_ok=True)
        self._projects: dict[str, Project] = {}
        self._undo: dict[str, list[Project]] = {}
        self._redo: dict[str, list[Project]] = {}
        self._init_sqlite()
        self._load_all()
        if not self._projects:
            demo = demo_cabinet()
            self._projects[demo.id] = demo
            self._persist(demo)

    def _init_sqlite(self) -> None:
        con = sqlite3.connect(DB)
        con.execute(
            """CREATE TABLE IF NOT EXISTS materials (
                id TEXT PRIMARY KEY,
                json TEXT NOT NULL
            )"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS hardware_library (
                id TEXT PRIMARY KEY,
                json TEXT NOT NULL
            )"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS kv (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )"""
        )
        cur = con.execute("SELECT COUNT(*) FROM materials")
        if cur.fetchone()[0] == 0:
            for m in default_materials():
                con.execute(
                    "INSERT INTO materials(id, json) VALUES(?, ?)",
                    (m.id, m.model_dump_json()),
                )
        con.commit()
        con.close()

    def library_materials(self) -> list[Material]:
        con = sqlite3.connect(DB)
        rows = con.execute("SELECT json FROM materials").fetchall()
        con.close()
        return [Material.model_validate_json(r[0]) for r in rows]

    def upsert_library_material(self, material: Material) -> Material:
        con = sqlite3.connect(DB)
        con.execute(
            "INSERT OR REPLACE INTO materials(id, json) VALUES(?, ?)",
            (material.id, material.model_dump_json()),
        )
        con.commit()
        con.close()
        return material

    def delete_library_material(self, material_id: str) -> None:
        con = sqlite3.connect(DB)
        con.execute("DELETE FROM materials WHERE id=?", (material_id,))
        con.commit()
        con.close()

    def _load_all(self) -> None:
        for path in PROJECTS.glob("*/project.json"):
            project = Project.model_validate_json(path.read_text())
            self._projects[project.id] = project

    def _dir(self, project: Project) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in project.name).strip("-")
        d = PROJECTS / f"{safe}-{project.id}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _persist(self, project: Project) -> None:
        path = self._dir(project) / "project.json"
        path.write_text(project.model_dump_json(indent=2))
        self._touch_recent(project.id)

    def _touch_recent(self, project_id: str) -> None:
        settings = self.settings()
        rec = [project_id] + [x for x in settings.recent_projects if x != project_id]
        settings.recent_projects = rec[:12]
        SETTINGS.write_text(settings.model_dump_json(indent=2))

    def settings(self) -> AppSettings:
        if SETTINGS.exists():
            return AppSettings.model_validate_json(SETTINGS.read_text())
        return AppSettings()

    def save_settings(self, settings: AppSettings) -> AppSettings:
        SETTINGS.write_text(settings.model_dump_json(indent=2))
        return settings

    def list_projects(self) -> list[dict]:
        out = []
        for p in self._projects.values():
            out.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "revision": p.revision,
                    "dirty": p.dirty,
                    "updated_at": p.metadata.updated_at.isoformat(),
                }
            )
        return sorted(out, key=lambda x: x["updated_at"], reverse=True)

    def get(self, project_id: str) -> Project:
        if project_id not in self._projects:
            raise KeyError(project_id)
        return self._projects[project_id]

    async def mutate(
        self,
        project_id: str,
        source: MutationSource,
        entity: str,
        operation: str,
        fn,
        old_value=None,
        new_value=None,
        changed: list[str] | None = None,
    ) -> Project:
        project = self.get(project_id)
        snapshot = Project.model_validate(project.model_dump())
        try:
            updated: Project = fn(deepcopy(project))
        except Exception:
            raise
        if not isinstance(updated, Project):
            raise TypeError("mutation must return Project")
        updated.revision = project.revision + 1
        updated.dirty = True
        updated.metadata.updated_at = _now()
        entry = HistoryEntry(
            id=str(uuid.uuid4())[:10],
            source=source,
            entity=entity,
            operation=operation,
            old_value=old_value,
            new_value=new_value,
            revision=updated.revision,
        )
        updated.history = [*project.history, entry][-500:]
        self._undo.setdefault(project_id, []).append(snapshot)
        self._redo[project_id] = []
        self._projects[project_id] = updated
        await bus.publish(
            ProjectEvent(
                project_id=project_id,
                revision=updated.revision,
                source=source.value,
                changed_entities=changed or [entity],
            )
        )
        return updated

    def save(self, project_id: str) -> Project:
        p = self.get(project_id)
        p.dirty = False
        self._persist(p)
        return p

    def save_as(self, project_id: str, name: str) -> Project:
        src = self.get(project_id)
        clone = Project.model_validate(src.model_dump())
        clone.id = str(uuid.uuid4())[:8]
        clone.name = name
        clone.revision = 1
        clone.dirty = False
        clone.history = []
        self._projects[clone.id] = clone
        self._persist(clone)
        return clone

    def create(self, name: str = "Untitled") -> Project:
        p = demo_cabinet()
        p.id = str(uuid.uuid4())[:8]
        p.name = name
        p.revision = 1
        p.history = []
        p.dirty = True
        # empty new project option: keep demo as template for v1 usability
        self._projects[p.id] = p
        return p

    def create_empty(self, name: str = "Untitled") -> Project:
        mats = default_materials()
        p = Project(
            id=str(uuid.uuid4())[:8],
            name=name,
            assemblies=[Assembly(id="A01", name="Assembly", part_ids=[])],
            parts=[],
            materials=mats,
            dirty=True,
        )
        self._projects[p.id] = p
        return p

    def open_path(self, path: str) -> Project:
        project = Project.model_validate_json(Path(path).read_text())
        self._projects[project.id] = project
        self._touch_recent(project.id)
        return project

    def undo(self, project_id: str) -> Project:
        stack = self._undo.get(project_id) or []
        if not stack:
            raise ValueError("Nothing to undo.")
        current = self.get(project_id)
        prev = stack.pop()
        self._redo.setdefault(project_id, []).append(Project.model_validate(current.model_dump()))
        prev.dirty = True
        self._projects[project_id] = prev
        return prev

    def redo(self, project_id: str) -> Project:
        stack = self._redo.get(project_id) or []
        if not stack:
            raise ValueError("Nothing to redo.")
        current = self.get(project_id)
        nxt = stack.pop()
        self._undo.setdefault(project_id, []).append(Project.model_validate(current.model_dump()))
        nxt.dirty = True
        self._projects[project_id] = nxt
        return nxt

    def next_part_id(self, project: Project) -> str:
        n = 1
        ids = {p.id for p in project.parts}
        while f"P{n:02d}" in ids:
            n += 1
        return f"P{n:02d}"


store = FurnitureStore()
