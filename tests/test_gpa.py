import pytest

from sugang.services import cumulative_gpa, term_gpas
from tests.conftest import make


def test_cumulative_weighted_by_credits(catalog):
    es = [make("A", 3, grade="A+"), make("B", 2, grade="B0")]
    r = cumulative_gpa(es, catalog.grade_scale)
    assert r.gpa == pytest.approx((4.5 * 3 + 3.0 * 2) / 5, abs=0.01)
    assert r.earned_credits == 5


def test_pass_counts_credits_but_not_gpa(catalog):
    es = [make("A", 3, grade="A0"), make("봉사", 1, grade="P")]
    r = cumulative_gpa(es, catalog.grade_scale)
    assert r.gpa == 4.0
    assert r.gpa_credits == 3
    assert r.earned_credits == 4


def test_f_counts_in_gpa_but_earns_nothing(catalog):
    r = cumulative_gpa([make("A", 3, grade="A+"), make("B", 3, grade="F")], catalog.grade_scale)
    assert r.gpa == 2.25
    assert r.earned_credits == 3


def test_retake_uses_latest_grade(catalog):
    es = [
        make("자료구조", 3, code="128323", year=2024, term="1", grade="F"),
        make("자료구조", 3, code="128323", year=2025, term="1", grade="B+"),
    ]
    r = cumulative_gpa(es, catalog.grade_scale)
    assert r.gpa == 3.5
    assert r.earned_credits == 3


def test_in_progress_ignored(catalog):
    r = cumulative_gpa([make("A", 3, grade=None)], catalog.grade_scale)
    assert r.gpa is None and r.earned_credits == 0


def test_term_gpas_sorted_and_separate(catalog):
    es = [
        make("C", 3, year=2024, term="2", grade="B0"),
        make("A", 3, year=2024, term="1", grade="A+"),
        make("W", 3, year=2024, term="여름", grade="C0"),
    ]
    terms = term_gpas(es, catalog.grade_scale)
    assert [(t.taken_year, t.term, t.gpa) for t in terms] == [(2024, "1", 4.5), (2024, "여름", 2.0), (2024, "2", 3.0)]
