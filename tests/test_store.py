import pytest

from sugang.services import EnrollmentService
from tests.conftest import make


def test_crud_roundtrip(store, catalog):
    svc = EnrollmentService(store, catalog)
    e = svc.add(make("자료구조", 3, code="128323"))
    assert e.id is not None
    e.grade = "B+"
    svc.update(e)
    assert store.get(e.id).grade == "B+"
    svc.delete(e.id)
    assert svc.list() == []


def test_from_catalog_fills_fields(store, catalog):
    svc = EnrollmentService(store, catalog)
    e = svc.from_catalog("104135", 2025, "1")
    assert (e.name, e.credits, e.category) == ("알고리즘", 3.0, "전공선택")


def test_validation_errors(store, catalog):
    svc = EnrollmentService(store, catalog)
    with pytest.raises(ValueError, match="성적"):
        svc.add(make("X", grade="Z"))
    with pytest.raises(ValueError, match="교양필수"):
        svc.add(make("참삶의길I", 2, category="교양필수"))


def test_empty_grade_means_in_progress(store, catalog):
    svc = EnrollmentService(store, catalog)
    e = svc.add(make("X", grade=""))
    assert store.get(e.id).grade is None


def test_plan_crud(store):
    from sugang.models import PlannedCourse

    manual = store.add_plan(PlannedCourse("알고리즘", 3, "전공선택", 2027, "1", code="104135"))
    store.add_plans([PlannedCourse("자유선택 1", 3, "일반선택", 2027, "1", auto=True)])
    assert [p.auto for p in store.list_plans()] == [False, True]
    manual.term = "2"
    store.update_plan(manual)
    store.clear_auto_plans()
    plans = store.list_plans()
    assert len(plans) == 1 and plans[0].term == "2"
    store.delete_plan(plans[0].id)
    assert store.list_plans() == []


def test_settings(store):
    assert store.get_setting("k", "d") == "d"
    store.set_setting("k", "1")
    store.set_setting("k", "2")
    assert store.get_setting("k") == "2"
