from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Provenance(str, Enum):
    USER_SPECIFIED = "USER_SPECIFIED"
    OBSERVED = "OBSERVED"
    CALCULATED = "CALCULATED"
    DEFAULT = "DEFAULT"
    ASSUMED = "ASSUMED"


class MutationSource(str, Enum):
    USER = "USER"
    LLM = "LLM"
    SYSTEM = "SYSTEM"


class OperationType(str, Enum):
    HOLE = "HOLE"
    EDGE_HOLE = "EDGE_HOLE"
    GROOVE = "GROOVE"
    RABBET = "RABBET"
    CUTOUT = "CUTOUT"
    MILL = "MILL"


class FaceId(str, Enum):
    A = "A"
    B = "B"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    TOP = "TOP"
    BOTTOM = "BOTTOM"


class GrainDirection(str, Enum):
    NONE = "NONE"
    LENGTH = "LENGTH"
    WIDTH = "WIDTH"


class Severity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Assumption(BaseModel):
    id: str
    key: str
    value: str
    provenance: Provenance = Provenance.ASSUMED
    message: str = ""
    entity_id: str | None = None


class Transform(BaseModel):
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0


class PanelGeometry(BaseModel):
    length: float = Field(..., gt=0, description="Blank length (mm), manufacturing +X")
    width: float = Field(..., gt=0, description="Blank width (mm), manufacturing +Y")
    thickness: float = Field(..., gt=0, description="Panel thickness (mm), manufacturing +Z")


class EdgeSpec(BaseModel):
    material_id: str | None = None
    thickness: float = 0.0

    @property
    def enabled(self) -> bool:
        return bool(self.material_id) and self.thickness > 0


class PartEdges(BaseModel):
    top: EdgeSpec = Field(default_factory=EdgeSpec)
    bottom: EdgeSpec = Field(default_factory=EdgeSpec)
    left: EdgeSpec = Field(default_factory=EdgeSpec)
    right: EdgeSpec = Field(default_factory=EdgeSpec)


class MachiningOperation(BaseModel):
    id: str
    type: OperationType
    face: FaceId = FaceId.A
    x: float = 0.0
    y: float = 0.0
    diameter: float | None = None
    width: float | None = None
    length: float | None = None
    depth: float = 0.0
    offset: float | None = None
    visible: bool = True
    notes: str = ""


class Constraint(BaseModel):
    id: str
    type: str
    entity_ids: list[str] = Field(default_factory=list)
    params: dict[str, Any] = Field(default_factory=dict)
    resolved: bool = True
    message: str = ""


class Hardware(BaseModel):
    id: str
    name: str
    type: str = "generic"
    quantity: int = 1
    part_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Material(BaseModel):
    id: str
    name: str
    manufacturer: str = ""
    code: str = ""
    type: str = "panel"
    thickness: float = 18.0
    sheet_width: float = 2800.0
    sheet_height: float = 2070.0
    grain_direction: GrainDirection = GrainDirection.LENGTH
    texture: str = "solid"
    color: str = "#E8E4DC"
    available_edge_bands: list[str] = Field(default_factory=list)
    custom: bool = False


class Part(BaseModel):
    id: str
    name: str
    semantic_role: str = "panel"
    assembly_id: str
    geometry: PanelGeometry
    transform: Transform = Field(default_factory=Transform)
    material_id: str | None = None
    grain: GrainDirection = GrainDirection.LENGTH
    edges: PartEdges = Field(default_factory=PartEdges)
    operations: list[MachiningOperation] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    visibility: bool = True
    locked: bool = False
    quantity: int = 1
    color_override: str | None = None
    texture_override: str | None = None


class Assembly(BaseModel):
    id: str
    name: str
    parent_id: str | None = None
    part_ids: list[str] = Field(default_factory=list)
    hardware_ids: list[str] = Field(default_factory=list)


class ProductionProfile(BaseModel):
    id: str = "default"
    name: str = "Default production"
    default_kerf: float = 4.4
    sheet_margin: float = 10.0
    min_reusable_offcut: float = 100.0
    allow_rotation: bool = True
    respect_grain: bool = True
    default_visible_edge: str = "ABS 0.8"
    default_hidden_edge: str = "none"
    default_construction_assumptions: str = "18mm panel carcass, 0.8mm ABS on visible edges"


class NestingSettings(BaseModel):
    kerf: float | None = None
    sheet_margin: float | None = None
    min_reusable_offcut: float | None = None
    allow_rotation: bool | None = None
    respect_grain: bool | None = None


class ProjectMetadata(BaseModel):
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    units: Literal["mm"] = "mm"
    notes: str = ""
    assumptions: list[Assumption] = Field(default_factory=list)


class HistoryEntry(BaseModel):
    id: str
    timestamp: datetime = Field(default_factory=utcnow)
    source: MutationSource
    entity: str
    operation: str
    old_value: Any = None
    new_value: Any = None
    revision: int = 0


class Project(BaseModel):
    id: str
    name: str
    revision: int = 1
    dirty: bool = False
    assemblies: list[Assembly] = Field(default_factory=list)
    parts: list[Part] = Field(default_factory=list)
    materials: list[Material] = Field(default_factory=list)
    hardware: list[Hardware] = Field(default_factory=list)
    constraints: list[Constraint] = Field(default_factory=list)
    manufacturing_profile: ProductionProfile = Field(default_factory=ProductionProfile)
    nesting_settings: NestingSettings = Field(default_factory=NestingSettings)
    metadata: ProjectMetadata = Field(default_factory=ProjectMetadata)
    history: list[HistoryEntry] = Field(default_factory=list)

    def part_by_id(self, part_id: str) -> Part | None:
        return next((p for p in self.parts if p.id == part_id), None)

    def material_by_id(self, material_id: str | None) -> Material | None:
        if not material_id:
            return None
        return next((m for m in self.materials if m.id == material_id), None)

    def assembly_by_id(self, assembly_id: str) -> Assembly | None:
        return next((a for a in self.assemblies if a.id == assembly_id), None)


class ValidationIssue(BaseModel):
    id: str
    severity: Severity
    code: str
    message: str
    entity_type: str
    entity_id: str
    property: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class ValidationReport(BaseModel):
    project_id: str
    revision: int
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.WARNING)

    @property
    def blocking(self) -> bool:
        return self.error_count > 0


class CutListRow(BaseModel):
    part_id: str
    name: str
    quantity: int
    length: float
    width: float
    thickness: float
    material: str
    material_id: str | None
    grain_direction: GrainDirection
    edge_banding: str


class NestedPart(BaseModel):
    part_id: str
    x: float
    y: float
    length: float
    width: float
    rotated: bool = False


class NestedSheet(BaseModel):
    sheet_number: int
    material_id: str
    material_name: str
    thickness: float
    sheet_width: float
    sheet_height: float
    parts: list[NestedPart] = Field(default_factory=list)
    remaining_area: float = 0.0
    utilization: float = 0.0


class NestingResult(BaseModel):
    sheets: list[NestedSheet] = Field(default_factory=list)
    kerf: float
    sheet_margin: float
    unplaced: list[str] = Field(default_factory=list)


class ProjectEvent(BaseModel):
    event: str = "project.updated"
    project_id: str
    revision: int
    source: str
    changed_entities: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=utcnow)


class DrawingMode(str, Enum):
    ALL = "all"
    MACHINED = "machined"
    SELECTED = "selected"


class AppSettings(BaseModel):
    production_profile: ProductionProfile = Field(default_factory=ProductionProfile)
    recent_projects: list[str] = Field(default_factory=list)
    autosave_seconds: int = 20
