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
class GECourse:
    """교양필수 항목을 채우는 과목 하나 (예: 실용영어 I(말하기)초급, 1학기 1학점)."""

    code: str
    name: str
    credits: float
    term: str = ""  # 개설 학기 ("1", "2", "" = 제한 없음)


@dataclass(frozen=True)
class GEStep:
    """순서대로 들어야 하는 교양필수의 한 단계 (예: 외국어 I → 1학기 2학점)."""

    term: str
    credits: float
    name: str


@dataclass(frozen=True)
class GERequirement:
    """교양필수 항목 하나 (예: 참삶의길I 2학점)."""

    id: str
    area: str
    name: str
    credits: float
    courses: tuple[str, ...] = ()  # 이 이름의 과목은 자동으로 이 항목에 반영
    offered: tuple[GECourse, ...] = ()  # 과목 검색에 보여줄 과목 (코드·학기 포함)
    steps: tuple[GEStep, ...] = ()  # 학기 순서가 정해진 경우 (자동 계획이 따름)


@dataclass(frozen=True)
class GraduationRules:
    total_min: float
    major_min: float
    general_required_total: float
    cross_listing_max: float
    ge_required: tuple[GERequirement, ...]
    certification: dict = field(default_factory=dict, hash=False, compare=False)
    notes: tuple[str, ...] = ()  # 이 교육과정에 대한 안내 (화면에 표시)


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


PLAN_GRADE = "PLAN"  # 계획·가정 과목: 이수한 것으로 보고 평점에는 넣지 않음

Term = tuple[int, str]  # (연도, 학기) 예: (2027, "1")


@dataclass
class PlannedCourse:
    """학기 계획에 넣은 과목. code가 없으면 '자유선택'처럼 자리만 잡아 둔 항목."""

    name: str
    credits: float
    category: str
    plan_year: int
    term: str
    code: str = ""
    ge_area: str = ""
    auto: bool = False  # 자동 계획으로 생성됨
    id: int | None = None

    @property
    def term_key(self) -> Term:
        return (self.plan_year, self.term)

    @property
    def term_order(self) -> tuple[int, int]:
        return (self.plan_year, TERMS.index(self.term) if self.term in TERMS else 0)

    def as_enrollment(self, grade: str | None = PLAN_GRADE) -> Enrollment:
        return Enrollment(
            name=self.name,
            credits=self.credits,
            category=self.category,
            taken_year=self.plan_year,
            term=self.term,
            grade=grade,
            code=self.code,
            ge_area=self.ge_area,
        )


@dataclass(frozen=True)
class CatalogRef:
    """data/ 아래에서 찾은 학과·교육과정 하나."""

    path: str  # data/ 기준 상대경로, 예: dcu/computer_engineering/2026
    university: str
    major: str
    year: str

    @property
    def label(self) -> str:
        return f"{self.university} {self.major} {self.year} 교육과정"

    @property
    def dept_path(self) -> str:
        return self.path.rsplit("/", 1)[0]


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
