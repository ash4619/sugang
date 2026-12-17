"""다음 학기 수강 추천: 교육과정 배치 + 선수과목 + 미이수 전공필수 기준."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from sugang.models import MAJOR_REQUIRED, TEACHING, Catalog, Course, Enrollment

from .enrollment import is_in_progress, passed_keys


@dataclass
class Recommendation:
    course: Course
    priority: int  # 작을수록 우선
    reasons: list[str] = field(default_factory=list)
    missing_prereqs: list[Course] = field(default_factory=list)
    blocked: bool = False  # 필수 선수과목 미이수


def _offered(course: Course, term: str) -> bool:
    return term not in ("1", "2") or term in course.semesters


def recommend(
    catalog: Catalog,
    enrollments: Iterable[Enrollment],
    target_year: int,
    target_term: str,
    include_teaching: bool = False,
    include_blocked: bool = True,
) -> list[Recommendation]:
    """target_year학년 target_term학기에 들을 만한 과목을 우선순위대로 돌려준다."""
    enrollments = list(enrollments)
    done = passed_keys(enrollments, catalog.grade_scale)
    taking = {e.course_key for e in enrollments if is_in_progress(e)}
    by_code = catalog.by_code()

    prereqs: dict[str, list] = {}
    for p in catalog.prerequisites:
        prereqs.setdefault(p.course_code, []).append(p)

    result = []
    for c in catalog.courses:
        if c.code in done or c.name.replace(" ", "") in done or c.code in taking:
            continue
        if c.category == TEACHING and not include_teaching:
            continue
        if c.scope == "cross_listed":
            continue  # 다른 학과 개설(크로스리스팅) 과목은 직접 골라 넣는다
        if not _offered(c, target_term):
            continue

        reasons: list[str] = []
        required = c.category == MAJOR_REQUIRED
        if required and c.year < target_year:
            priority, reasons = 0, [f"미이수 전공필수 ({c.year}학년 배정 과목)"]
        elif required and c.year == target_year:
            priority, reasons = 1, ["이번 학년 전공필수"]
        elif c.year == target_year:
            priority, reasons = 2, ["이번 학년 교육과정 배정 과목"]
        elif c.year < target_year:
            priority, reasons = 3, [f"{c.year}학년 과목 (아직 미이수)"]
        elif c.year == target_year + 1:
            priority, reasons = 4, [f"{c.year}학년 과목 (선이수 가능)"]
        else:
            continue  # 2개 학년 이상 앞선 과목은 추천하지 않음
        if c.capstone:
            reasons.append("캡스톤디자인 (졸업인증제 학과영역 2 관련)")

        missing, blocked = [], False
        for p in prereqs.get(c.code, []):
            if p.prereq_code in done:
                continue
            pc = by_code.get(p.prereq_code)
            if pc is None:
                continue
            missing.append(pc)
            blocked |= p.required
        if missing:
            kind = "필수" if blocked else "권장"
            reasons.append(f"선수과목({kind}) 미이수: " + ", ".join(m.name for m in missing))
        if blocked and not include_blocked:
            continue

        result.append(Recommendation(c, priority, reasons, missing, blocked))

    result.sort(key=lambda r: (r.blocked, r.priority, bool(r.missing_prereqs), r.course.year, r.course.name))
    return result


def curriculum_for(catalog: Catalog, year: int, term: str, include_teaching: bool = False) -> list[Recommendation]:
    """수강내역과 상관없이 교육과정에서 year학년 term학기에 배정된 과목 (전공필수 먼저)."""
    result = []
    for c in catalog.courses:
        if c.year != year or not _offered(c, term):
            continue
        if c.category == TEACHING and not include_teaching:
            continue
        if c.scope == "cross_listed":
            continue
        required = c.category == MAJOR_REQUIRED
        reasons = [f"{year}학년 {term}학기 교육과정" + (" 전공필수" if required else "")]
        if c.capstone:
            reasons.append("캡스톤디자인")
        result.append(Recommendation(c, 1 if required else 2, reasons))
    result.sort(key=lambda r: (r.priority, r.course.name))
    return result
