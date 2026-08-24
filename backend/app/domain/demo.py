from __future__ import annotations

from app.domain.models import (
    Assembly,
    Assumption,
    EdgeSpec,
    FaceId,
    GrainDirection,
    Hardware,
    MachiningOperation,
    Material,
    OperationType,
    PanelGeometry,
    Part,
    PartEdges,
    ProductionProfile,
    Project,
    ProjectMetadata,
    Provenance,
    Transform,
)

WHITE = "mat-egger-w1000"
OAK = "mat-egger-h1180"
HDF = "mat-hdf-3"
ABS_WHITE = "eb-abs-white-08"
ABS_OAK = "eb-abs-oak-08"


def default_materials() -> list[Material]:
    return [
        Material(
            id=WHITE,
            name="EGGER W1000 ST9 White Premium",
            manufacturer="EGGER",
            code="W1000 ST9",
            type="panel",
            thickness=18,
            sheet_width=2800,
            sheet_height=2070,
            grain_direction=GrainDirection.LENGTH,
            texture="melamine",
            color="#F4F1EA",
            available_edge_bands=[ABS_WHITE],
        ),
        Material(
            id=OAK,
            name="EGGER H1180 ST37 Natural Halifax Oak",
            manufacturer="EGGER",
            code="H1180 ST37",
            type="panel",
            thickness=18,
            sheet_width=2800,
            sheet_height=2070,
            grain_direction=GrainDirection.LENGTH,
            texture="wood",
            color="#C4A574",
            available_edge_bands=[ABS_OAK],
        ),
        Material(
            id=HDF,
            name="HDF Back 3mm White",
            manufacturer="Generic",
            code="HDF-3-W",
            type="back",
            thickness=3,
            sheet_width=2800,
            sheet_height=2070,
            grain_direction=GrainDirection.NONE,
            texture="solid",
            color="#EFEDE8",
            available_edge_bands=[],
        ),
        Material(
            id=ABS_WHITE,
            name="ABS White 0.8mm",
            manufacturer="EGGER",
            code="ABS-W-08",
            type="edge_band",
            thickness=0.8,
            sheet_width=0,
            sheet_height=0,
            grain_direction=GrainDirection.NONE,
            texture="solid",
            color="#F4F1EA",
        ),
        Material(
            id=ABS_OAK,
            name="ABS Oak 0.8mm",
            manufacturer="EGGER",
            code="ABS-O-08",
            type="edge_band",
            thickness=0.8,
            sheet_width=0,
            sheet_height=0,
            grain_direction=GrainDirection.NONE,
            texture="wood",
            color="#C4A574",
        ),
    ]


def _front_edge() -> PartEdges:
    return PartEdges(right=EdgeSpec(material_id=ABS_WHITE, thickness=0.8))


def shelf_pins(part_id: str, height: float, depth: float, z_positions: list[float]) -> list[MachiningOperation]:
    """Holes on Face A; manufacturing X = height, Y = depth for vertical sides."""
    ops: list[MachiningOperation] = []
    n = 0
    for x in z_positions:
        for y in (32.0, depth - 32.0):
            n += 1
            ops.append(
                MachiningOperation(
                    id=f"{part_id}-H{n:02d}",
                    type=OperationType.HOLE,
                    face=FaceId.A,
                    x=x,
                    y=y,
                    diameter=5.0,
                    depth=12.0,
                )
            )
    return ops


def demo_cabinet() -> Project:
    """800 × 400 × 1800 mm carcass with one shelf and shelf-pin holes."""
    mats = default_materials()
    t = 18.0
    W, D, H = 800.0, 400.0, 1800.0
    back_t = 3.0
    vis = EdgeSpec(material_id=ABS_WHITE, thickness=0.8)

    left = Part(
        id="P01",
        name="Left Side",
        semantic_role="side",
        assembly_id="A01",
        geometry=PanelGeometry(length=H, width=D, thickness=t),
        transform=Transform(x=t / 2, y=D / 2, z=H / 2, ry=90),
        material_id=WHITE,
        grain=GrainDirection.LENGTH,
        edges=PartEdges(top=vis.model_copy(), bottom=EdgeSpec(), left=vis.model_copy(), right=EdgeSpec()),
        operations=shelf_pins("P01", H, D, [400, 800, 1200, 1400]),
    )
    right = Part(
        id="P02",
        name="Right Side",
        semantic_role="side",
        assembly_id="A01",
        geometry=PanelGeometry(length=H, width=D, thickness=t),
        transform=Transform(x=W - t / 2, y=D / 2, z=H / 2, ry=-90),
        material_id=WHITE,
        grain=GrainDirection.LENGTH,
        edges=PartEdges(top=vis.model_copy(), bottom=EdgeSpec(), left=vis.model_copy(), right=EdgeSpec()),
        operations=shelf_pins("P02", H, D, [400, 800, 1200, 1400]),
    )
    bottom = Part(
        id="P03",
        name="Bottom",
        semantic_role="bottom",
        assembly_id="A01",
        geometry=PanelGeometry(length=W - 2 * t, width=D, thickness=t),
        transform=Transform(x=W / 2, y=D / 2, z=t / 2),
        material_id=WHITE,
        grain=GrainDirection.LENGTH,
        edges=_front_edge(),
    )
    top = Part(
        id="P04",
        name="Top",
        semantic_role="top",
        assembly_id="A01",
        geometry=PanelGeometry(length=W - 2 * t, width=D, thickness=t),
        transform=Transform(x=W / 2, y=D / 2, z=H - t / 2),
        material_id=WHITE,
        grain=GrainDirection.LENGTH,
        edges=_front_edge(),
    )
    back = Part(
        id="P05",
        name="Back",
        semantic_role="back",
        assembly_id="A01",
        geometry=PanelGeometry(length=W - 2 * t, width=H - 2 * t, thickness=back_t),
        transform=Transform(x=W / 2, y=D - back_t / 2, z=H / 2, rx=-90),
        material_id=HDF,
        grain=GrainDirection.NONE,
        edges=PartEdges(),
    )
    shelf = Part(
        id="P06",
        name="Shelf",
        semantic_role="shelf",
        assembly_id="A01",
        geometry=PanelGeometry(length=W - 2 * t, width=D - back_t - 2, thickness=t),
        transform=Transform(x=W / 2, y=(D - back_t) / 2, z=800),
        material_id=WHITE,
        grain=GrainDirection.LENGTH,
        edges=_front_edge(),
        operations=[
            MachiningOperation(
                id="P06-G01",
                type=OperationType.GROOVE,
                face=FaceId.B,
                x=20,
                y=(D - back_t - 2) / 2,
                length=W - 2 * t - 40,
                width=4,
                depth=2,
                offset=8,
            )
        ],
    )

    parts = [left, right, bottom, top, back, shelf]
    assembly = Assembly(
        id="A01",
        name="Carcass",
        part_ids=[p.id for p in parts],
        hardware_ids=["HW01"],
    )
    hw = Hardware(
        id="HW01",
        name="Shelf pins Ø5",
        type="shelf_pin",
        quantity=16,
        part_ids=["P01", "P02"],
    )
    return Project(
        id="project-001",
        name="Demo Wardrobe 800",
        revision=1,
        assemblies=[assembly],
        parts=parts,
        materials=mats,
        hardware=[hw],
        constraints=[],
        manufacturing_profile=ProductionProfile(),
        metadata=ProjectMetadata(
            notes="Demo carcass generated as a starting project.",
            assumptions=[
                Assumption(
                    id="asm-01",
                    key="carcass_thickness",
                    value="18 mm",
                    provenance=Provenance.DEFAULT,
                    message="Carcass panels assumed 18 mm EGGER board.",
                ),
                Assumption(
                    id="asm-02",
                    key="back_inset",
                    value="flush at rear",
                    provenance=Provenance.ASSUMED,
                    message="Back panel assumed flush with rear edges, not rebated.",
                    entity_id="P05",
                ),
                Assumption(
                    id="asm-03",
                    key="shelf_height",
                    value="800 mm",
                    provenance=Provenance.USER_SPECIFIED,
                    message="Shelf centre height 800 mm from floor.",
                    entity_id="P06",
                ),
            ],
        ),
    )
