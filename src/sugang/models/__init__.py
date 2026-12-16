"""Domain models: catalog data (read-only) and the student's enrollments."""

from __future__ import annotations

from dataclasses import dataclass, field

# 이수구분
MAJOR_REQUIRED = "전공필수"
MAJOR_ELECTIVE = "전공선택"
TEACHING = "교직"
GE_REQUIRED = "교양필수"
GE_ELECTIVE = "교양선택"
GENERAL_ELECTIVE = "일반선택"
CATEGORIES = [MAJOR_REQUIRED, MAJOR_ELECTIVE, GE_REQUIRED, GE_ELECTIVE, TEACHING, GENERAL_ELECTIVE]
MAJOR_CATEGORIES = {MAJOR_REQUIRED, MAJOR_ELECTIVE}

# 학기 (정렬 순서: 1학기 < 여름 < 2학기 < 겨울)
TERMS = ["1", "여름", "2", "겨울"]


@dataclass(frozen=True)
class Course:
    """교육과정 교과목 (courses.csv 한 행)."""

    code: str
    name: str
    category: str
    credits: float
    year: int
    semesters: tuple[str, ...]  # ("1",), ("2",), ("1", "2")
    name_en: str = ""
    scope: str = "major"  # major | school_common | cross_listed | unknown
    capstone: bool = False


@dataclass(frozen=True)
class Prerequisite:
    course_code: str
    prereq_code: str
    required: bool  # True = 필수, False = 권장
    inferred: bool  # True = 공식 자료가 아닌 추정


@dataclass(frozen=True)
class GERequirement:
    """교양필수 항목 하나 (예: 참삶의길I 2학점)."""

    id: str
    area: str
    name: str
    credits: float
    courses: tuple[str, ...] = ()


@dataclass(frozen=True)
class GraduationRules:
    total_min: float
    major_min: float
    general_required_total: float
    cross_listing_max: float
    ge_required: tuple[GERequirement, ...]
    certification: dict = field(default_factory=dict, hash=False, compare=False)


@dataclass(frozen=True)
class GradeScale:
    points: dict[str, float]
    non_gpa: frozenset[str]  # 학점 인정, 평점 제외 (P)
    no_credit: frozenset[str]  # 학점 불인정 (F, NP)
    max_point: float = 4.5
    verified: bool = False

    @property
    def grades(self) -> list[str]:
        return [*self.points, *sorted(self.non_gpa), *sorted(g for g in self.no_credit if g not in self.points)]


@dataclass
class Enrollment:
    """학생의 수강 기록 한 건. grade가 None이면 수강중."""

    name: str
    credits: float
    category: str
    taken_year: int
    term: str
    grade: str | None = None
    code: str = ""
    ge_area: str = ""  # 교양필수일 때 GERequirement.id
    id: int | None = None

    @property
    def course_key(self) -> str:
        """재수강 판단용 키: 과목코드가 있으면 코드, 없으면 과목명."""
        return self.code or self.name.replace(" ", "")

    @property
    def term_order(self) -> tuple[int, int]:
        return (self.taken_year, TERMS.index(self.term) if self.term in TERMS else 0)


@dataclass
class Catalog:
    """한 학과·교육과정 연도의 데이터 묶음."""

    courses: list[Course]
    prerequisites: list[Prerequisite]
    rules: GraduationRules
    grade_scale: GradeScale
    label: str = ""

    def by_code(self) -> dict[str, Course]:
        return {c.code: c for c in self.courses}
