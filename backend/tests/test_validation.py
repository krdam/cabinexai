from app.domain.demo import demo_cabinet
from app.domain.models import MachiningOperation, OperationType, FaceId
from app.validation import validate_project


def test_demo_has_no_blocking_errors():
    report = validate_project(demo_cabinet())
    errors = [i for i in report.issues if i.severity.value == "ERROR"]
    assert errors == [], [e.message for e in errors]


def test_hole_outside_is_error():
    p = demo_cabinet()
    part = p.part_by_id("P06")
    part.operations.append(
        MachiningOperation(
            id="P06-BAD",
            type=OperationType.HOLE,
            face=FaceId.A,
            x=9999,
            y=9999,
            diameter=5,
            depth=10,
        )
    )
    report = validate_project(p)
    assert any(i.code == "HOLE_OUTSIDE_BOUNDARY" for i in report.issues)
