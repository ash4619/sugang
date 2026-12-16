from sugang.services import recommend
from tests.conftest import make


def _codes(recs):
    return [r.course.code for r in recs]


def test_only_offered_semester(catalog):
    recs = recommend(catalog, [], target_year=2, target_term="1")
    by_code = catalog.by_code()
    assert recs
    assert all("1" in by_code[c].semesters for c in _codes(recs))


def test_overdue_major_required_first(catalog):
    recs = recommend(catalog, [], target_year=2, target_term="1")
    first = recs[0]
    assert first.course.category == "전공필수" and first.course.year == 1
    assert first.priority == 0


def test_passed_and_in_progress_excluded(catalog):
    es = [
        make("이산수학", 2, code="111373", category="전공필수"),
        make("자바프로그래밍", 2, code="110571", category="전공필수", grade=None),
    ]
    codes = _codes(recommend(catalog, es, target_year=2, target_term="1"))
    assert "111373" not in codes and "110571" not in codes


def test_failed_course_is_recommended_again(catalog):
    es = [make("이산수학", 2, code="111373", category="전공필수", grade="F")]
    assert "111373" in _codes(recommend(catalog, es, target_year=2, target_term="1"))


def test_missing_recommended_prereq_is_noted(catalog):
    recs = {r.course.code: r for r in recommend(catalog, [], target_year=2, target_term="1")}
    ds = recs["128323"]  # 자료구조 ← C프로그래밍 (권장)
    assert [p.code for p in ds.missing_prereqs] == ["109988"]
    assert not ds.blocked


def test_required_prereq_blocks(catalog):
    recs = {r.course.code: r for r in recommend(catalog, [], target_year=4, target_term="1")}
    capstone2 = recs["111545"]  # 소프트웨어창의설계2 ← 1 (필수)
    assert capstone2.blocked
    assert recommend(catalog, [], 4, "1", include_blocked=False) and "111545" not in _codes(
        recommend(catalog, [], 4, "1", include_blocked=False)
    )


def test_teaching_courses_excluded_by_default(catalog):
    recs = recommend(catalog, [], target_year=3, target_term="1")
    assert all(r.course.category != "교직" for r in recs)
    assert any(r.course.category == "교직" for r in recommend(catalog, [], 3, "1", include_teaching=True))


def test_far_future_courses_not_recommended(catalog):
    recs = recommend(catalog, [], target_year=1, target_term="1")
    assert all(r.course.year <= 2 for r in recs)


def test_curriculum_for_lists_only_that_term(catalog):
    from sugang.services.recommend import curriculum_for

    recs = curriculum_for(catalog, 3, "1")
    assert recs and all(r.course.year == 3 and "1" in r.course.semesters for r in recs)
    assert all(r.course.category != "교직" for r in recs)
    req = [r.priority for r in recs]
    assert req == sorted(req)  # 전공필수 먼저
