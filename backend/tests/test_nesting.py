from app.domain.demo import demo_cabinet
from app.nesting import nest_project


def test_nesting_places_panels():
    result = nest_project(demo_cabinet())
    placed = [p.part_id for s in result.sheets for p in s.parts]
    assert "P01" in placed
    assert "P06" in placed
    assert result.sheets
    assert all(0 <= np.utilization <= 1 for np in result.sheets)
