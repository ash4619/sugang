"""수강내역 CRUD와 재수강 처리 규칙."""

from __future__ import annotations

from collections.abc import Iterable

from sugang.models import (
    CATEGORIES,
    GE_REQUIRED,
    TERMS,
    Catalog,
    Enrollment,
    GradeScale,
)
from sugang.repository import Store


def is_in_progress(e: Enrollment) -> bool:
    return e.grade is None or e.grade == ""


def is_passed(e: Enrollment, scale: GradeScale) -> bool:
    return not is_in_progress(e) and e.grade not in scale.no_credit


def latest_attempts(enrollments: Iterable[Enrollment]) -> list[Enrollment]:
    """같은 과목(재수강)은 성적이 나온 가장 최근 기록만 남긴다. 수강중 기록은 제외."""
    latest: dict[str, Enrollment] = {}
    for e in enrollments:
        if is_in_progress(e):
            continue
        cur = latest.get(e.course_key)
        if cur is None or e.term_order >= cur.term_order:
            latest[e.course_key] = e
    return list(latest.values())


def passed_keys(enrollments: Iterable[Enrollment], scale: GradeScale) -> set[str]:
    """이수 완료한 과목의 코드와 (공백 제거한) 과목명 집합."""
    keys: set[str] = set()
    for e in latest_attempts(enrollments):
        if is_passed(e, scale):
            keys.add(e.course_key)
            keys.add(e.name.replace(" ", ""))
    return keys


def validate(e: Enrollment, scale: GradeScale) -> list[str]:
    errors = []
    if not e.name.strip():
        errors.append("과목명을 입력하세요.")
    if e.credits <= 0:
        errors.append("학점은 0보다 커야 합니다.")
    if e.category not in CATEGORIES:
        errors.append(f"알 수 없는 이수구분: {e.category}")
    if e.term not in TERMS:
        errors.append(f"알 수 없는 학기: {e.term}")
    if e.grade and e.grade not in scale.grades:
        errors.append(f"알 수 없는 성적: {e.grade}")
    if e.category == GE_REQUIRED and not e.ge_area:
        errors.append("교양필수 과목은 해당하는 교양필수 항목을 선택하세요.")
    return errors


class EnrollmentService:
    def __init__(self, store: Store, catalog: Catalog):
        self.store = store
        self.catalog = catalog

    def list(self) -> list[Enrollment]:
        return self.store.list()

    def add(self, e: Enrollment) -> Enrollment:
        self._check(e)
        return self.store.add(e)

    def update(self, e: Enrollment) -> None:
        self._check(e)
        self.store.update(e)

    def delete(self, enrollment_id: int) -> None:
        self.store.delete(enrollment_id)

    def from_catalog(self, code: str, taken_year: int, term: str, grade: str | None = None) -> Enrollment:
        """교육과정 과목코드로 수강 기록을 만든다 (과목명·학점·이수구분 자동 입력)."""
        course = self.catalog.by_code()[code]
        return Enrollment(
            code=course.code,
            name=course.name,
            credits=course.credits,
            category=course.category,
            taken_year=taken_year,
            term=term,
            grade=grade,
        )

    def _check(self, e: Enrollment) -> None:
        if e.grade == "":
            e.grade = None
        errors = validate(e, self.catalog.grade_scale)
        if errors:
            raise ValueError("\n".join(errors))
