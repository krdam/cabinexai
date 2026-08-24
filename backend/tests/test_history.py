from copy import deepcopy

from app.persistence.store import FurnitureStore


def test_undo_restores_model(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # Store uses module-level DATA paths; mutate the singleton instead
    from app.persistence import store as store_mod
    import app.persistence.store as s

    st = store_mod.store
    p = st.get("project-001")
    original_len = len(p.parts)

    import asyncio
    from app.domain.models import MutationSource, Project

    def fn(proj: Project) -> Project:
        proj.parts = proj.parts[:-1]
        return proj

    asyncio.run(st.mutate("project-001", MutationSource.USER, "part", "delete", fn))
    assert len(st.get("project-001").parts) == original_len - 1
    st.undo("project-001")
    assert len(st.get("project-001").parts) == original_len
