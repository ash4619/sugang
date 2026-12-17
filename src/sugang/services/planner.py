"""학기별 수강 계획: 자동 계획 생성, 예상 졸업 학기 계산."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from sugang.models import (
    GE_REQUIRED,
    GERequirement,
    GENERAL_ELECTIVE,
    MAJOR_ELECTIVE,
    MAJOR_REQUIRED,
    PLAN_GRADE,
    TERMS,
    Catalog,
    Enrollment,
    PlannedCourse,
    Term,
)

from .enrollment import is_in_progress, passed_keys
from .graduation import GraduationReport, check_graduation
from .recommend import recommend

REGULAR_TERMS_TO_GRADUATE = 8
FREE_ELECTIVE_NAME = "자유선택"


# --- 학기 계산 ---
def term_order(t: Term) -> tuple[int, int]:
    return (t[0], TERMS.index(t[1]) if t[1] in TERMS else 0)


def next_regular_term(t: Term) -> Term:
    year, term = t
    return (year, "2") if term in ("1", "여름") else (year + 1, "1")


def term_label(t: Term) -> str:
    year, term = t
    return f"{year}-{term}학기" if term in ("1", "2") else f"{year} {term}계절"


def planning_start(enrollments: Iterable[Enrollment], entry_year: int | None, today_year: int) -> Term:
    """수강내역의 마지막 학기 다음 정규학기. 기록이 없으면 입학년도 1학기."""
    terms = [(e.taken_year, e.term) for e in enrollments]
    if not terms:
        return (entry_year or today_year, "1")
    return next_regular_term(max(terms, key=term_order))


def calendar_term(entry_year: int, grade: int, term: str) -> Term:
    """학번·학년·학기 → 실제 연도 학기 (휴학 없이 진급한다고 가정). 예: 2025학번 3학년 1학기 → (2027, "1")."""
    return (entry_year + grade - 1, term)


def student_grade(t: Term, entry_year: int | None, fallback: int = 1) -> int:
    """그 학기의 학년 (1~4로 제한). 입학년도를 모르면 fallback."""
    if entry_year is None:
        return fallback
    return max(1, min(4, t[0] - entry_year + 1))


# --- 투영(이수했다고 가정) ---
def project(
    enrollments: Iterable[Enrollment],
    plans: Iterable[PlannedCourse] = (),
    include_in_progress: bool = True,
    grade_overrides: dict[int, str | None] | None = None,
) -> list[Enrollment]:
    """수강중 과목과 계획 과목을 '이수'로 바꾼 가상의 수강내역.

    grade_overrides: 수강중 기록 id → 가정 성적 (None이면 성적 미정으로 이수 처리).
    """
    overrides = grade_overrides or {}
    out = []
    for e in enrollments:
        if not is_in_progress(e):
            out.append(e)
            continue
        if e.id in overrides:
            out.append(_with_grade(e, overrides[e.id] or PLAN_GRADE))
        elif include_in_progress:
            out.append(_with_grade(e, PLAN_GRADE))
    out.extend(p.as_enrollment() for p in plans)
    return out


def _with_grade(e: Enrollment, grade: str) -> Enrollment:
    return Enrollment(e.name, e.credits, e.category, e.taken_year, e.term, grade, e.code, e.ge_area, e.id)


def requirements_met(r: GraduationReport) -> bool:
    """졸업인증제를 뺀 학점·과목 요건 충족 여부."""
    return (
        r.total.satisfied
        and r.major.satisfied
        and all(i.satisfied for i in r.ge_items)
        and not r.missing_major_required
        and not r.in_progress_major_required
    )


# --- 예상 졸업 학기 ---
@dataclass
class PlanOutlook:
    terms: list[tuple[Term, list[PlannedCourse]]]
    graduation_term: Term | None  # 학점·과목 요건이 처음 채워지는 학기
    already_met: bool  # 수강중 과목까지 이수하면 이미 충족
    final_report: GraduationReport  # 계획을 전부 이수했다고 가정한 결과
    shortfalls: list[str] = field(default_factory=list)

    @property
    def planned_credits(self) -> float:
        return sum(p.credits for _, ps in self.terms for p in ps)

    def terms_left(self, start: Term) -> int | None:
        if self.graduation_term is None:
            return None
        n, t = 1, start
        while term_order(t) < term_order(self.graduation_term):
            t, n = next_regular_term(t), n + 1
        return n


def group_by_term(plans: Iterable[PlannedCourse]) -> list[tuple[Term, list[PlannedCourse]]]:
    groups: dict[Term, list[PlannedCourse]] = defaultdict(list)
    for p in plans:
        groups[p.term_key].append(p)
    return [(t, groups[t]) for t in sorted(groups, key=term_order)]


def outlook(catalog: Catalog, enrollments: list[Enrollment], plans: list[PlannedCourse]) -> PlanOutlook:
    base = project(enrollments)
    already = requirements_met(check_graduation(catalog, base))
    grouped = group_by_term(plans)
    graduation = None
    if not already:
        so_far: list[PlannedCourse] = []
        for t, ps in grouped:
            so_far.extend(ps)
            if requirements_met(check_graduation(catalog, base + [p.as_enrollment() for p in so_far])):
                graduation = t
                break
    final = check_graduation(catalog, base + [p.as_enrollment() for p in plans])
    return PlanOutlook(grouped, graduation, already, final, _shortfalls(final))


def _shortfalls(r: GraduationReport) -> list[str]:
    out = []
    for p in (r.total, r.major):
        if not p.satisfied:
            out.append(f"{p.label} {p.remaining:g}학점 부족")
    for i in r.ge_items:
        if not i.satisfied:
            out.append(f"교양필수 '{i.requirement.name}' 미계획")
    if r.missing_major_required:
        out.append("전공필수 미계획: " + ", ".join(c.name for c in r.missing_major_required))
    return out


def _next_ge_chunk(req: GERequirement, earned: float, term: str) -> tuple[str, float]:
    """이번 학기에 계획할 교양필수 (이름, 학점). 학기 순서(steps)가 있으면 다음 단계가 이번 학기일 때만."""
    need = req.credits - earned
    if need <= 0:
        return req.name, 0.0
    if not req.steps:
        return req.name, need
    done = 0.0
    for step in req.steps:
        done += step.credits
        if earned < done:  # 아직 덜 들은 첫 단계
            if step.term != term:
                return step.name, 0.0  # 그 단계 학기까지 기다림
            return step.name, min(done - earned, need)
    return req.name, need


# --- 자동 계획 ---
def auto_plan(
    catalog: Catalog,
    enrollments: list[Enrollment],
    manual_plans: list[PlannedCourse],
    start: Term,
    entry_year: int | None,
    max_credits: float = 18,
    max_ge_per_term: float = 6,
    max_terms: int = 12,
) -> list[PlannedCourse]:
    """남은 졸업요건을 학기별로 채우는 계획을 만든다 (직접 넣은 계획은 그대로 두고 빈 곳만 채움).

    순서: 전공필수 → 교양필수 → 전공선택(전공학점 부족분) → 자유선택(총학점 부족분).
    전공과목은 교육과정 개설 학기·학년과 선수과목을 지킨다.
    """
    base = project(enrollments, manual_plans)
    taken_terms = len({(e.taken_year, e.term) for e in enrollments if e.term in ("1", "2")})
    new: list[PlannedCourse] = []
    free_count = 0
    t = start

    for i in range(max_terms):
        projected = base + [p.as_enrollment() for p in new]
        report = check_graduation(catalog, projected)
        if requirements_met(report):
            break

        used = sum(p.credits for p in manual_plans + new if p.term_key == t)
        cap = max_credits - used
        grade = student_grade(t, entry_year, fallback=min(4, 1 + (taken_terms + i) // 2))
        # 이수했거나(재수강이면 최근 성적 기준) 수강중·계획된 과목. F 받은 과목은 다시 계획 대상.
        planned_keys = passed_keys(projected, catalog.grade_scale)
        before = [e for e in projected if term_order((e.taken_year, e.term)) < term_order(t)]

        def add(name, credits, category, code="", ge_area=""):
            nonlocal cap
            new.append(PlannedCourse(name, credits, category, t[0], t[1], code, ge_area, auto=True))
            cap -= credits

        terms_left = max(1, REGULAR_TERMS_TO_GRADUATE - taken_terms - i)
        # 지금 학년까지 배정된 과목만 (선이수는 직접 계획에 넣도록)
        recs = [
            r.course
            for r in recommend(catalog, before, grade, t[1], include_blocked=False)
            if r.course.code not in planned_keys and r.course.year <= grade
        ]
        major_gap = report.major.remaining

        def take(c):
            nonlocal major_gap
            add(c.name, c.credits, c.category, c.code)
            planned_keys.add(c.code)
            major_gap -= c.credits

        # 1) 전공필수
        for c in recs:
            if c.category == MAJOR_REQUIRED and c.credits <= cap:
                take(c)

        # 2) 교양필수 (학기당 max_ge_per_term까지, 이른 학기부터)
        ge_budget = max_ge_per_term
        # 학기가 정해진 항목(예: 외국어 I→II)은 기회가 적으니 먼저 배정
        for item in sorted(report.ge_items, key=lambda x: not x.requirement.steps):
            name, need = _next_ge_chunk(item.requirement, item.earned, t[1])
            if need <= 0 or need > cap or need > ge_budget:
                continue
            add(name, need, GE_REQUIRED, ge_area=item.requirement.id)
            ge_budget -= need

        # 3) 전공선택: 남은 전공학점을 남은 학기에 고르게
        elective_budget = math.ceil(max(0.0, major_gap) / terms_left)
        for c in recs:
            if elective_budget <= 0 or major_gap <= 0:
                break
            if c.category == MAJOR_ELECTIVE and c.code not in planned_keys and c.credits <= cap:
                take(c)
                elective_budget -= c.credits

        # 4) 자유선택: 총학점 부족분 중 전공·교양필수로 채워지지 않을 몫을 남은 학기에 고르게
        ge_left = sum(max(0.0, x.requirement.credits - x.earned) for x in report.ge_items)
        added_now = sum(p.credits for p in new if p.term_key == t)
        ge_added = max_ge_per_term - ge_budget
        free_needed = report.total.remaining - added_now - max(0.0, major_gap) - max(0.0, ge_left - ge_added)
        per_term = math.ceil(max(0.0, free_needed) / terms_left)
        free = min(per_term, max(0.0, free_needed), cap)
        while free >= 1:
            chunk = min(3.0, free)
            free_count += 1
            add(f"{FREE_ELECTIVE_NAME} {free_count}", chunk, GENERAL_ELECTIVE)
            free -= chunk

        t = next_regular_term(t)

    return new
