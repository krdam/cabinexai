from __future__ import annotations

from io import BytesIO
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Flowable,
)
from reportlab.lib.styles import getSampleStyleSheet

from app.domain.models import DrawingMode, Project
from app.manufacturing import cut_list, part_drawing, production_preview
from app.nesting import nest_project
from app.validation import validate_project

NAVY = colors.HexColor("#0F172A")
LINE = colors.HexColor("#334155")


class NestDiagram(Flowable):
    def __init__(self, sheet, width=170 * mm, height=110 * mm):
        super().__init__()
        self.sheet = sheet
        self.width = width
        self.height = height

    def draw(self):
        s = self.sheet
        scale = min(self.width / s.sheet_width, self.height / s.sheet_height)
        w, h = s.sheet_width * scale, s.sheet_height * scale
        self.canv.setStrokeColor(LINE)
        self.canv.setFillColor(colors.HexColor("#E2E8F0"))
        self.canv.rect(0, 0, w, h, fill=1, stroke=1)
        self.canv.setFont("Helvetica", 6)
        for p in s.parts:
            self.canv.setFillColor(colors.HexColor("#BBF7D0"))
            self.canv.rect(p.x * scale, p.y * scale, p.length * scale, p.width * scale, fill=1, stroke=1)
            self.canv.setFillColor(NAVY)
            self.canv.drawString(p.x * scale + 2, p.y * scale + 2, p.part_id)


def _table_style(header=NAVY):
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), header),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.3, LINE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]
    )


def build_manufacturing_pdf(
    project: Project,
    mode: DrawingMode = DrawingMode.MACHINED,
    selected_ids: list[str] | None = None,
    override_errors: bool = False,
) -> bytes:
    report = validate_project(project)
    if report.blocking and not override_errors:
        raise ValueError(
            "Unable to generate manufacturing package.\n\nReason:\n"
            + "\n".join(f"• {i.message}" for i in report.issues if i.severity.value == "ERROR")
        )

    preview = production_preview(project)
    nest = nest_project(project)
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    story = []
    dims = preview["overall"]

    story.append(Paragraph("Manufacturing Package", styles["Title"]))
    story.append(Paragraph(project.name, styles["Heading1"]))
    story.append(Paragraph(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), styles["Normal"]))
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            f"Overall {dims['width']:.0f} × {dims['depth']:.0f} × {dims['height']:.0f} mm "
            f"(W × D × H) · {preview['part_count']} parts · {preview['sheet_count']} sheets · "
            f"{preview['machined_part_count']} machined",
            styles["Normal"],
        )
    )
    mats = ", ".join(sorted({m["name"] for m in preview["materials"]}))
    story.append(Paragraph(f"Main materials: {mats}", styles["Normal"]))
    story.append(Paragraph("Units: millimetres. Global CS: +X width, +Y depth, +Z height.", styles["Italic"]))

    story.append(PageBreak())
    story.append(Paragraph("Section 2 — General views", styles["Heading1"]))
    view_data = [
        ["View", "Horizontal", "Vertical", "Notes"],
        ["Front", "Width", "Height", "Looking −Y"],
        ["Top", "Width", "Depth", "Looking −Z"],
        ["Side", "Depth", "Height", "Looking +X"],
        ["Isometric", "—", "—", "See GUI 3D viewport"],
    ]
    t = Table(view_data, colWidths=[80, 80, 80, 220])
    t.setStyle(_table_style())
    story.append(t)

    story.append(PageBreak())
    story.append(Paragraph("Section 3 — Materials", styles["Heading1"]))
    mat_rows = [["Name", "Code", "Type", "Thk", "Sheet", "Parts"]]
    for m in project.materials:
        sheet = f"{m.sheet_width:.0f}×{m.sheet_height:.0f}" if m.sheet_width else "—"
        count = sum(p.quantity for p in project.parts if p.material_id == m.id)
        mat_rows.append([m.name, m.code, m.type, f"{m.thickness:g}", sheet, str(count)])
    mt = Table(mat_rows, colWidths=[180, 80, 70, 40, 80, 40])
    mt.setStyle(_table_style())
    story.append(mt)

    story.append(PageBreak())
    story.append(Paragraph("Section 4 — Cut list", styles["Heading1"]))
    cl = [["ID", "Name", "Qty", "L", "W", "T", "Material", "Grain", "Edges"]]
    for r in cut_list(project):
        cl.append(
            [
                r.part_id,
                r.name,
                str(r.quantity),
                f"{r.length:g}",
                f"{r.width:g}",
                f"{r.thickness:g}",
                r.material[:28],
                r.grain_direction.value,
                r.edge_banding[:42],
            ]
        )
    ct = Table(cl, colWidths=[36, 70, 24, 40, 40, 28, 110, 48, 150])
    ct.setStyle(_table_style())
    story.append(ct)

    story.append(PageBreak())
    story.append(Paragraph("Section 5 — Nesting", styles["Heading1"]))
    story.append(
        Paragraph(
            f"Kerf {nest.kerf:g} mm · sheet margin {nest.sheet_margin:g} mm · {len(nest.sheets)} sheet(s).",
            styles["Normal"],
        )
    )
    for s in nest.sheets:
        story.append(
            Paragraph(
                f"Sheet {s.sheet_number}: {s.material_name} {s.thickness:g} mm "
                f"{s.sheet_width:.0f}×{s.sheet_height:.0f}  util {s.utilization:.1%}  "
                f"parts {', '.join(p.part_id for p in s.parts)}",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 6))
        story.append(NestDiagram(s))
        story.append(Spacer(1, 10))
    if nest.unplaced:
        story.append(Paragraph("Unplaced: " + ", ".join(nest.unplaced), styles["Normal"]))

    parts = list(project.parts)
    if mode == DrawingMode.MACHINED:
        parts = [p for p in parts if p.operations]
    elif mode == DrawingMode.SELECTED:
        allow = set(selected_ids or [])
        parts = [p for p in parts if p.id in allow]

    story.append(PageBreak())
    story.append(Paragraph("Section 6 — Part drawings", styles["Heading1"]))
    story.append(Paragraph(f"Mode: {mode.value}. Default is machined parts only.", styles["Italic"]))

    for part in parts:
        d = part_drawing(project, part.id)
        story.append(Paragraph(f"{d['part_id']}  {d['name']}", styles["Heading2"]))
        story.append(
            Paragraph(
                f"Material {d['material']} · Thk {d['thickness']:g} mm · Blank "
                f"{d['blank']['length']:g} × {d['blank']['width']:g} × {d['blank']['thickness']:g} · "
                f"Qty {d['quantity']} · Grain {d['grain']}",
                styles["Normal"],
            )
        )
        story.append(
            Paragraph(
                f"Origin {d['origin']} · X {d['x_direction']} · Y {d['y_direction']} · "
                f"Face A {d['face_a']} · Face B {d['face_b']} · {d['orientation']}",
                styles["Normal"],
            )
        )
        edges = d["edges"]
        story.append(
            Paragraph(
                "Edge banding — "
                + ", ".join(
                    f"{k}: {v['material_id'] or 'none'} {v['thickness'] or 0:g}mm" for k, v in edges.items()
                ),
                styles["Normal"],
            )
        )
        if d["operations"]:
            orows = [["Type", "Face", "X", "Y", "Ø/W", "Len", "Depth", "Offset"]]
            for op in d["operations"]:
                orows.append(
                    [
                        op["type"],
                        op["face"],
                        f"{op['x']:g}",
                        f"{op['y']:g}",
                        f"{(op['diameter'] or op['width'] or 0):g}",
                        f"{(op['length'] or 0):g}",
                        f"{op['depth']:g}",
                        f"{(op['offset'] or 0):g}",
                    ]
                )
            ot = Table(orows, colWidths=[70, 45, 45, 45, 45, 45, 45, 45])
            ot.setStyle(_table_style(colors.HexColor("#1E293B")))
            story.append(Spacer(1, 4))
            story.append(ot)
        story.append(Spacer(1, 10))

    if override_errors and report.blocking:
        story.append(Paragraph("Exported with override: blocking validation errors were present.", styles["Heading2"]))

    doc.build(story)
    return buf.getvalue()
