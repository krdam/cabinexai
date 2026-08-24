from app.domain.demo import demo_cabinet
from app.domain.models import Project


def test_roundtrip():
    p = demo_cabinet()
    raw = p.model_dump_json()
    q = Project.model_validate_json(raw)
    assert q.id == p.id
    assert len(q.parts) == 6
    assert q.parts[0].geometry.length == p.parts[0].geometry.length
    assert q.parts[0].operations
    assert q.materials
