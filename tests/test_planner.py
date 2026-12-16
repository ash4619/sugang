from sugang.models import PlannedCourse
from sugang.services import auto_plan, outlook, planning_start
from sugang.services.planner import next_regular_term, requirements_met, student_grade, term_order
from sugang.services.graduation import check_graduation
from sugang.services.planner import project
from tests.conftest import make


def test_term_helpers():
    assert next_regular_term((2026, "1")) == (2026, "2")
    assert next_regular_term((2026, "2")) == (2027, "1")
    assert next_regular_term((2026, "여름")) == (2026, "2")
    assert next_regular_term((2026, "겨울")) == (2027, "1")
    assert student_grade((2028, "1"), 2026) == 3
    assert student_grade((2035, "1"), 2026) == 4


def test_planning_start():
    assert planning_start([], 2026, 2030) == (2026, "1")
    es = [make("a", year=2026, term="1"), make("b", year=2026, term="2", grade=None)]
    assert planning_start(es, 2026, 2030) == (2027, "1")


def test_auto_plan_from_scratch_meets_requirements(catalog):
    plan = auto_plan(catalog, [], [], start=(2026, "1"), entry_year=2026)
    assert plan and all(p.auto for p in plan)
    assert requirements_met(check_graduation(catalog, project([], plan)))
    # 학기당 최대 학점
    per_term = {}
    for p in plan:
        per_term[p.term_key] = per_term.get(p.term_key, 0) + p.credits
    assert max(per_term.values()) <= 18
    # 4년 안에
    o = outlook(catalog, [], plan)
    assert o.graduation_term is not None and term_order(o.graduation_term) <= term_order((2029, "2"))


def test_auto_plan_respects_offered_semester(catalog):
    by_code = catalog.by_code()
    for p in auto_plan(catalog, [], [], (2026, "1"), 2026):
        if p.code:
            assert p.term in by_code[p.code].semesters


def test_auto_plan_orders_required_prerequisite(catalog):
    plan = {p.code: p for p in auto_plan(catalog, [], [], (2026, "1"), 2026) if p.code}
    one, two = plan["111544"], plan["111545"]  # 소프트웨어창의설계 1 → 2
    assert term_order(one.term_key) < term_order(two.term_key)


def test_auto_plan_keeps_manual_plans_and_skips_their_courses(catalog):
    manual = [PlannedCourse("알고리즘", 3, "전공선택", 2027, "1", code="104135")]
    plan = auto_plan(catalog, [], manual, (2026, "1"), 2026)
    assert all(p.code != "104135" for p in plan)


def test_auto_plan_skips_passed_courses(catalog):
    es = [make("이산수학", 2, code="111373", category="전공필수", year=2026, term="1")]
    plan = auto_plan(catalog, es, [], (2026, "2"), 2026)
    assert all(p.code != "111373" for p in plan)


def test_failed_required_course_is_replanned(catalog):
    es = [make("오픈소스소프트웨어개발및활용", 1, code="111535", category="전공필수", year=2025, term="2", grade="F")]
    plan = auto_plan(catalog, es, [], (2026, "1"), 2025)
    retake = [p for p in plan if p.code == "111535"]
    assert len(retake) == 1 and retake[0].term == "2"  # 2학기 개설 과목
    assert requirements_met(check_graduation(catalog, project(es, plan)))


def test_nothing_to_plan_when_requirements_met(catalog):
    es = [make(c.name, c.credits, category=c.category, code=c.code) for c in catalog.courses if c.category == "전공필수"]
    es += [make(f"전선{i}", 3) for i in range(16)]
    es += [make(r.name, r.credits, category="교양필수", ge_area=r.id) for r in catalog.rules.ge_required]
    es += [make(f"일선{i}", 3, category="일반선택") for i in range(14)]
    assert auto_plan(catalog, es, [], (2027, "1"), 2024) == []
    assert outlook(catalog, es, []).already_met


def test_outlook_reports_shortfalls(catalog):
    o = outlook(catalog, [], [])
    assert o.graduation_term is None and not o.already_met
    assert any("졸업학점" in s for s in o.shortfalls)


def test_calendar_term():
    from sugang.services.planner import calendar_term

    assert calendar_term(2025, 3, "1") == (2027, "1")
    assert calendar_term(2026, 1, "2") == (2026, "2")
