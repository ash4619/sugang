"""졸업요건 충족 여부 검사."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from sugang.models import (
    MAJOR_CATEGORIES,
    MAJOR_REQUIRED,
    Catalog,
    Course,
    Enrollment,
    GERequirement,
)

from .enrollment import is_in_progress, is_passed, latest_attempts, passed_keys

CERT_KEYS = {
    "social_service": "사회봉사 (사랑나눔봉사단 12시간 · 총 32시간)",
    "department_area_1": "학과영역 1 (어학 · 자격증 · TOPCIT 250 · 취업 · 대학원 중 1개)",
    "department_area_2": "학과영역 2 (캡스톤 프로젝트 전시 + TOPCIT 2회 응시)",
}


@dataclass(frozen=True)
class Progress:
    label: str
    earned: float
    required: float
    in_progress: float = 0.0

    @property
    def satisfied(self) -> bool:
        return self.earned >= self.required

    @property
    def remaining(self) -> float:
        return max(0.0, self.required - self.earned)


@dataclass(frozen=True)
class GEItemStatus:
    requirement: GERequirement
    earned: float
    in_progress: bool

    @property
    def satisfied(self) -> bool:
        return self.earned >= self.requirement.credits


@dataclass
class GraduationReport:
    total: Progress
    major: Progress
    general_required: Progress
    ge_items: list[GEItemStatus]
    missing_major_required: list[Course]
    in_progress_major_required: list[Course]
    certification: dict[str, bool]
    cross_listed_excess: float = 0.0
    notes: list[str] = field(default_factory=list)

    @property
    def satisfied(self) -> bool:
        return (
            self.total.satisfied
            and self.major.satisfied
            and all(i.satisfied for i in self.ge_items)
            and not self.missing_major_required
            and all(self.certification.values())
        )


def _norm(name: str) -> str:
    return name.replace(" ", "")


def _matches_ge(e: Enrollment, req: GERequirement) -> bool:
    if e.ge_area:
        return e.ge_area == req.id
    return _norm(e.name) in {_norm(c) for c in req.courses}


def check_graduation(
    catalog: Catalog,
    enrollments: Iterable[Enrollment],
    certification: dict[str, bool] | None = None,
) -> GraduationReport:
    enrollments = list(enrollments)
    scale = catalog.grade_scale
    rules = catalog.rules
    by_code = catalog.by_code()

    passed = [e for e in latest_attempts(enrollments) if is_passed(e, scale)]
    passed_keys_set = passed_keys(enrollments, scale)
    current = [e for e in enrollments if is_in_progress(e) and e.course_key not in passed_keys_set]

    # 총 학점
    total = Progress("졸업학점", sum(e.credits for e in passed), rules.total_min, sum(e.credits for e in current))

    # 전공 학점 (크로스리스팅 상한 적용)
    def is_cross(e: Enrollment) -> bool:
        c = by_code.get(e.code)
        return c is not None and c.scope == "cross_listed"

    major_records = [e for e in passed if e.category in MAJOR_CATEGORIES]
    cross = sum(e.credits for e in major_records if is_cross(e))
    cap = rules.cross_listing_max or float("inf")
    excess = max(0.0, cross - cap)
    major_earned = sum(e.credits for e in major_records) - excess
    major_current = sum(e.credits for e in current if e.category in MAJOR_CATEGORIES)
    major = Progress("전공학점", major_earned, rules.major_min, major_current)

    # 교양필수
    ge_items = [
        GEItemStatus(
            requirement=req,
            earned=sum(e.credits for e in passed if _matches_ge(e, req)),
            in_progress=any(_matches_ge(e, req) for e in current),
        )
        for req in rules.ge_required
    ]
    ge_earned = sum(min(i.earned, i.requirement.credits) for i in ge_items)
    general_required = Progress("교양필수", ge_earned, rules.general_required_total)

    # 전공필수 미이수
    current_keys = {e.course_key for e in current} | {_norm(e.name) for e in current}
    missing, taking = [], []
    for c in catalog.courses:
        if c.category != MAJOR_REQUIRED or c.code in passed_keys_set or _norm(c.name) in passed_keys_set:
            continue
        (taking if c.code in current_keys or _norm(c.name) in current_keys else missing).append(c)

    cert = {k: bool((certification or {}).get(k, False)) for k in CERT_KEYS}

    notes = list(rules.notes)
    if excess:
        notes.append(f"크로스리스팅 과목 {excess:g}학점은 전공 인정 상한({cap:g}학점)을 넘어 전공학점에서 제외했습니다.")
    if not scale.verified:
        notes.append("성적 환산표는 4.5 만점 가정값입니다 (학교 규정 미확인).")

    return GraduationReport(
        total=total,
        major=major,
        general_required=general_required,
        ge_items=ge_items,
        missing_major_required=missing,
        in_progress_major_required=taking,
        certification=cert,
        cross_listed_excess=excess,
        notes=notes,
    )
