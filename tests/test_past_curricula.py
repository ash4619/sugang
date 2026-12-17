"""2020~2025학번 교육과정 데이터 검증 (출처: 교육과정편람·교육과정편성및운영기준·교양교육과정 각 연도)."""

import pytest

from sugang.repository import discover_catalogs, load_catalog_ref
from sugang.services import auto_plan, outlook
from sugang.services.graduation import check_graduation
from sugang.services.planner import project, requirements_met
from sugang.services.recommend import recommend

YEARS = [2020, 2021, 2022, 2023, 2024, 2025, 2026]
# 대학 교육과정편성및운영기준(연도) 학과별 이수학점 기준표의 컴퓨터공학전공 교양필수 합계
GE_TOTAL = {2020: 24, 2021: 24, 2022: 25, 2023: 25, 2024: 25, 2025: 17, 2026: 17}
CROSS_MAX = {2020: 12, 2021: 12, 2022: 12, 2023: 21, 2024: 21, 2025: 21, 2026: 21}


def cat(year):
    return load_catalog_ref(f"dcu/computer_engineering/{year}")


def test_all_years_discovered():
    years = {int(r.year) for r in discover_catalogs() if r.dept_path == "dcu/computer_engineering"}
    assert set(YEARS) <= years


@pytest.mark.parametrize("year", YEARS)
def test_rules_match_official_totals(year):
    c = cat(year)
    r = c.rules
    assert (r.total_min, r.major_min) == (130, 72)
    assert r.general_required_total == GE_TOTAL[year]
    assert sum(g.credits for g in r.ge_required) == GE_TOTAL[year]  # 항목 합 = 기준표 합계
    assert r.cross_listing_max == CROSS_MAX[year]
    assert len({g.id for g in r.ge_required}) == len(r.ge_required)


@pytest.mark.parametrize("year", YEARS)
def test_courses_sane(year):
    c = cat(year)
    codes = [x.code for x in c.courses]
    assert len(codes) == len(set(codes))
    req = [x for x in c.courses if x.category == "전공필수"]
    assert 20 <= sum(x.credits for x in req) <= 26  # 전공필수 학점 (학부공통 + 전공)
    assert all(x.semesters for x in c.courses)
    codes = set(codes)
    assert all(p.course_code in codes and p.prereq_code in codes for p in c.prerequisites)


@pytest.mark.parametrize("year", YEARS)
def test_new_student_can_plan_to_graduation_in_8_terms(year):
    c = cat(year)
    plan = auto_plan(c, [], [], (year, "1"), year)
    assert requirements_met(check_graduation(c, project([], plan)))
    o = outlook(c, [], plan)
    assert o.graduation_term is not None and o.graduation_term <= (year + 3, "2")


@pytest.mark.parametrize("year", YEARS)
def test_cross_listed_not_recommended(year):
    c = cat(year)
    cross = {x.code for x in c.courses if x.scope == "cross_listed"}
    for grade in (1, 2, 3, 4):
        for term in ("1", "2"):
            assert not cross & {r.course.code for r in recommend(c, [], grade, term)}


def test_year_specific_rules():
    # 2022학번부터 글쓰기와말하기 필수, 독서와토론 3 → 2학점
    assert "writing" not in {g.id for g in cat(2021).rules.ge_required}
    assert "writing" in {g.id for g in cat(2022).rules.ge_required}
    assert next(g for g in cat(2021).rules.ge_required if g.id == "reading").credits == 3
    assert next(g for g in cat(2022).rules.ge_required if g.id == "reading").credits == 2
    # 2025학번부터 균형교양 필수 없음
    assert not any(g.id.startswith("balance") for g in cat(2025).rules.ge_required)
    # 미확인 항목은 화면 안내(notes)로 드러난다
    assert any("학과선정" in n for n in check_graduation(cat(2023), []).notes)


def test_balance_course_entered_as_ge_elective_counts():
    from sugang.models import Enrollment

    c = cat(2023)
    es = [Enrollment("컴퓨터과학의이해와탐구", 2, "교양선택", 2023, "1", "A0")]  # 과목명으로 자동 매칭
    es.append(Enrollment("서양미술사", 2, "교양선택", 2023, "1", "B+", ge_area="balance_arts"))  # 항목 직접 지정
    items = {i.requirement.id: i for i in check_graduation(c, es).ge_items}
    assert items["balance_own"].satisfied and items["balance_arts"].satisfied
