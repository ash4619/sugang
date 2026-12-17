"""교양필수 외국어: 1학기에 I(실용영어 I 말하기·회화 등), 2학기에 II (교양교육과정 기초교양-외국어)."""

import pytest

from sugang.models import Enrollment, PlannedCourse
from sugang.repository import load_catalog_ref
from sugang.services import auto_plan
from sugang.services.graduation import check_graduation


def cat(year=2026):
    return load_catalog_ref(f"dcu/computer_engineering/{year}")


def lang_plans(plans):
    return [(*p.term_key, p.credits) for p in plans if p.ge_area == "foreign_lang"]


@pytest.mark.parametrize("year", range(2020, 2027))
def test_offered_courses_and_steps(year):
    req = next(g for g in cat(year).rules.ge_required if g.id == "foreign_lang")
    assert len(req.offered) == 22
    assert [(s.term, s.credits) for s in req.steps] == [("1", 2), ("2", 2)]
    by_name = {o.name: o for o in req.offered}
    assert by_name["실용영어 I(말하기)초급"].term == "1" and by_name["실용영어 I(말하기)초급"].credits == 1
    assert by_name["실용영어 II(회화)초급"].term == "2"
    assert by_name["실용중국어II"].credits == 2


def test_names_match_automatically():
    es = [
        Enrollment("실용영어 I(말하기)초급", 1, "교양필수", 2026, "1", "A0"),
        Enrollment("실용영어 I(회화) 초급", 1, "교양필수", 2026, "1", "B+"),  # 띄어쓰기 달라도
    ]
    item = next(i for i in check_graduation(cat(), es).ge_items if i.requirement.id == "foreign_lang")
    assert item.earned == 2 and not item.satisfied


def test_auto_plan_puts_I_in_spring_and_II_in_fall():
    plans = auto_plan(cat(), [], [], (2026, "1"), 2026)
    assert lang_plans(plans) == [(2026, "1", 2), (2026, "2", 2)]
    names = [p.name for p in plans if p.ge_area == "foreign_lang"]
    assert "I " in names[0] and "II" in names[1]


def test_starting_in_fall_waits_for_spring():
    plans = auto_plan(cat(), [], [], (2026, "2"), 2026)
    assert lang_plans(plans) == [(2027, "1", 2), (2027, "2", 2)]


def test_after_I_done_plans_II_in_next_fall():
    es = [
        Enrollment("실용영어 I(말하기)초급", 1, "교양필수", 2026, "1", "A0"),
        Enrollment("실용영어 I(회화)초급", 1, "교양필수", 2026, "1", "A0"),
    ]
    assert lang_plans(auto_plan(cat(), es, [], (2027, "1"), 2026)) == [(2027, "2", 2)]


def test_half_of_step_I_done():
    es = [Enrollment("실용영어 I(말하기)초급", 1, "교양필수", 2026, "1", "A0")]
    assert lang_plans(auto_plan(cat(), es, [], (2026, "2"), 2026)) == [(2027, "1", 1), (2027, "2", 2)]


def test_manual_plan_counts():
    manual = [PlannedCourse("실용중국어I", 2, "교양필수", 2026, "1", ge_area="foreign_lang")]
    assert lang_plans(auto_plan(cat(), [], manual, (2026, "1"), 2026)) == [(2026, "2", 2)]
