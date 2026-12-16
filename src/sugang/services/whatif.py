"""What-If: 성적·계획·교육과정을 바꿨을 때 졸업요건과 평점이 어떻게 달라지는지."""

from __future__ import annotations

from dataclasses import dataclass

from sugang.models import Catalog, Enrollment, PlannedCourse

from .gpa import GPAResult, cumulative_gpa
from .graduation import GraduationReport, check_graduation
from .planner import project, requirements_met


@dataclass
class Scenario:
    report: GraduationReport
    gpa: GPAResult

    @property
    def met(self) -> bool:
        return requirements_met(self.report)


def current(catalog: Catalog, enrollments: list[Enrollment], certification: dict | None = None) -> Scenario:
    return Scenario(check_graduation(catalog, enrollments, certification), cumulative_gpa(enrollments, catalog.grade_scale))


def what_if(
    catalog: Catalog,
    enrollments: list[Enrollment],
    plans: list[PlannedCourse],
    grade_overrides: dict[int, str | None] | None = None,
    include_in_progress: bool = True,
    include_plans: bool = False,
    certification: dict | None = None,
) -> Scenario:
    """가정 시나리오.

    - grade_overrides: 수강중 과목 id → 가정 성적 (F면 미이수, None이면 성적 미정 이수)
    - include_in_progress: 가정 성적이 없는 수강중 과목도 이수로 볼지
    - include_plans: 학기 계획 과목을 모두 이수했다고 볼지
    - catalog: 다른 교육과정을 넣으면 '이 교육과정이었다면?'
    """
    projected = project(enrollments, plans if include_plans else (), include_in_progress, grade_overrides)
    return Scenario(
        check_graduation(catalog, projected, certification),
        cumulative_gpa(projected, catalog.grade_scale),
    )
