from dataclasses import replace

from sugang.models import Course
from sugang.services import CERT_KEYS, check_graduation
from tests.conftest import make


def _all_major_required(catalog, grade="A0"):
    return [
        make(c.name, c.credits, category=c.category, code=c.code, grade=grade)
        for c in catalog.courses
        if c.category == "전공필수"
    ]


def _all_ge(catalog):
    return [make(r.name, r.credits, category="교양필수", ge_area=r.id) for r in catalog.rules.ge_required]


def test_empty_record_not_satisfied(catalog):
    r = check_graduation(catalog, [])
    assert not r.satisfied
    assert r.total.remaining == 130
    assert len(r.missing_major_required) == len([c for c in catalog.courses if c.category == "전공필수"])


def test_full_record_satisfied(catalog):
    es = _all_major_required(catalog)  # 24학점
    es += [make(f"전선{i}", 3, code=f"X{i}") for i in range(16)]  # 48학점 → 전공 72
    es += _all_ge(catalog)  # 17학점
    es += [make(f"일선{i}", 3, category="일반선택") for i in range(14)]  # 42학점 → 총 131
    cert = dict.fromkeys(CERT_KEYS, True)
    r = check_graduation(catalog, es, cert)
    assert r.major.earned == 72
    assert r.total.earned == 131
    assert r.general_required.satisfied
    assert r.satisfied


def test_certification_missing_blocks_graduation(catalog):
    es = _all_major_required(catalog) + [make(f"전선{i}", 3) for i in range(16)] + _all_ge(catalog)
    es += [make(f"일선{i}", 3, category="일반선택") for i in range(14)]
    assert not check_graduation(catalog, es, {}).satisfied


def test_failed_required_course_is_missing(catalog):
    es = _all_major_required(catalog)
    es[0].grade = "F"
    r = check_graduation(catalog, es)
    assert [c.code for c in r.missing_major_required] == [es[0].code]


def test_in_progress_required_course_listed_separately(catalog):
    es = _all_major_required(catalog)
    es[0].grade = None
    r = check_graduation(catalog, es)
    assert not r.missing_major_required
    assert [c.code for c in r.in_progress_major_required] == [es[0].code]
    assert r.major.in_progress == es[0].credits


def test_ge_matched_by_course_name_without_area(catalog):
    r = check_graduation(catalog, [make("독서와토론", 2, category="교양필수")])
    status = {i.requirement.id: i.satisfied for i in r.ge_items}
    assert status["reading"] and not status["chamsam1"]


def test_foreign_language_needs_four_credits(catalog):
    es = [make("실용영어Ⅰ", 2, category="교양필수", ge_area="foreign_lang")]
    item = next(i for i in check_graduation(catalog, es).ge_items if i.requirement.id == "foreign_lang")
    assert item.earned == 2 and not item.satisfied
    es.append(make("실용영어Ⅱ", 2, category="교양필수", ge_area="foreign_lang", term="2"))
    item = next(i for i in check_graduation(catalog, es).ge_items if i.requirement.id == "foreign_lang")
    assert item.satisfied


def test_cross_listed_major_credits_capped(catalog):
    # 크로스리스팅 과목은 21학점까지만 전공 인정
    extra = [
        Course(code=f"CL{i}", name=f"타과{i}", category="전공선택", credits=3, year=2, semesters=("1",),
               scope="cross_listed")
        for i in range(8)
    ]
    cat = replace(catalog, courses=[*catalog.courses, *extra])
    es = [make(c.name, 3, code=c.code) for c in extra]  # 24학점
    es.append(make("알고리즘", 3, code="104135"))
    r = check_graduation(cat, es)
    assert r.cross_listed_excess == 3
    assert r.major.earned == 21 + 3
    assert r.total.earned == 27  # 총 학점에는 모두 포함


def test_retake_after_fail_counts_once(catalog):
    es = [
        make("알고리즘", 3, code="104135", year=2024, grade="F"),
        make("알고리즘", 3, code="104135", year=2025, grade="B0"),
    ]
    r = check_graduation(catalog, es)
    assert r.total.earned == 3 and r.major.earned == 3
