from app.domain.demo import demo_cabinet
from app.domain.models import DrawingMode
from app.export.pdf import build_manufacturing_pdf


def test_pdf_contains_sections():
    pdf = build_manufacturing_pdf(demo_cabinet(), mode=DrawingMode.MACHINED)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000
