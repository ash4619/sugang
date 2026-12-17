from sugang.models import PlannedCourse
from sugang.repository import catalog_for_entry_year, discover_catalogs
from sugang.services.whatif import current, what_if
from tests.conftest import make


def _with_ids(es):
    for i, e in enumerate(es, 1):
        e.id = i
    return es


def test_in_progress_counted_only_in_what_if(catalog):
    es = _with_ids([make("A", 3, grade="A0"), make("알고리즘", 3, code="104135", grade=None)])
    assert current(catalog, es).report.total.earned == 3
    assert what_if(catalog, es, []).report.total.earned == 6


def test_hypothetical_f_fails_course(catalog):
    es = _with_ids([make("A", 3, grade="A0"), make("알고리즘", 3, code="104135", grade=None)])
    s = what_if(catalog, es, [], grade_overrides={2: "F"})
    assert s.report.total.earned == 3
    assert s.gpa.gpa == 2.0  # (4.0*3 + 0*3) / 6


def test_hypothetical_grade_changes_gpa(catalog):
    es = _with_ids([make("A", 3, grade="B0"), make("B", 3, grade=None)])
    assert what_if(catalog, es, [], grade_overrides={2: "A+"}).gpa.gpa == 3.75


def test_include_plans(catalog):
    plans = [PlannedCourse("자료구조", 3, "전공선택", 2027, "1", code="128323")]
    assert what_if(catalog, [], plans, include_plans=False).report.major.earned == 0
    assert what_if(catalog, [], plans, include_plans=True).report.major.earned == 3


def test_discover_catalogs():
    refs = discover_catalogs()
    paths = [r.path for r in refs]
    assert "dcu/computer_engineering/2026" in paths
    assert "dcu/computer_engineering/2027" not in paths  # 졸업요건 파일 없음 → 제외
    r = next(r for r in refs if r.year == "2026")
    assert r.major == "컴퓨터공학전공" and r.dept_path == "dcu/computer_engineering"


def test_catalog_for_entry_year():
    refs = discover_catalogs()
    assert catalog_for_entry_year(refs, "dcu/computer_engineering", 2026).year == "2026"
    assert catalog_for_entry_year(refs, "dcu/computer_engineering", 2030).year == "2026"
    assert catalog_for_entry_year(refs, "dcu/computer_engineering", 2023).year == "2023"
    assert catalog_for_entry_year(refs, "dcu/computer_engineering", 2018).year == "2020"  # 더 오래된 게 없음
    assert catalog_for_entry_year(refs, "nope/nope", 2026) is None
