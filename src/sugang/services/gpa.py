"""평점(GPA) 계산: 학기별 평점과 누적 평점."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from sugang.models import Enrollment, GradeScale

from .enrollment import is_in_progress, is_passed, latest_attempts


@dataclass(frozen=True)
class GPAResult:
    gpa: float | None  # 평점 대상 과목이 없으면 None
    gpa_credits: float  # 평점에 들어간 학점 (P 제외, F 포함)
    earned_credits: float  # 취득 학점 (P 포함, F/NP 제외)


@dataclass(frozen=True)
class TermGPA(GPAResult):
    taken_year: int = 0
    term: str = ""


def _compute(records: Iterable[Enrollment], scale: GradeScale) -> GPAResult:
    points = gpa_credits = earned = 0.0
    for e in records:
        if is_in_progress(e):
            continue
        if is_passed(e, scale):
            earned += e.credits
        if e.grade in scale.points:
            points += scale.points[e.grade] * e.credits
            gpa_credits += e.credits
    gpa = round(points / gpa_credits, 2) if gpa_credits else None
    return GPAResult(gpa=gpa, gpa_credits=gpa_credits, earned_credits=earned)


def term_gpas(enrollments: Iterable[Enrollment], scale: GradeScale) -> list[TermGPA]:
    """학기별 평점. 그 학기에 받은 성적을 그대로 쓴다 (재수강 전 성적 포함)."""
    by_term: dict[tuple[int, int], list[Enrollment]] = defaultdict(list)
    for e in enrollments:
        if not is_in_progress(e):
            by_term[e.term_order].append(e)
    result = []
    for key in sorted(by_term):
        records = by_term[key]
        r = _compute(records, scale)
        result.append(TermGPA(r.gpa, r.gpa_credits, r.earned_credits, records[0].taken_year, records[0].term))
    return result


def cumulative_gpa(enrollments: Iterable[Enrollment], scale: GradeScale) -> GPAResult:
    """누적 평점. 재수강한 과목은 가장 최근 성적만 반영한다."""
    return _compute(latest_attempts(enrollments), scale)
