"""웹 API. 서버는 학생 데이터를 저장하지 않는다: 수강내역·계획은 매 요청마다 브라우저가 보낸다."""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sugang.models import Catalog, Enrollment, PlannedCourse
from sugang.repository import catalog_for_entry_year, discover_catalogs, load_catalog_ref
from sugang.services import auto_plan, check_graduation, cumulative_gpa, outlook, planning_start, recommend, term_gpas
from sugang.services.enrollment import validate
from sugang.services.planner import calendar_term, student_grade, term_label
from sugang.services.recommend import curriculum_for
from sugang.services.whatif import current, what_if

from . import serialize as S

STATIC = Path(__file__).parent / "static"


# --- 요청 모델 ---
class EnrollmentIn(BaseModel):
    id: int
    name: str
    credits: float
    category: str
    taken_year: int
    term: str
    grade: str | None = None
    code: str = ""
    ge_area: str = ""

    def model(self) -> Enrollment:
        return Enrollment(
            self.name, self.credits, self.category, self.taken_year, self.term,
            self.grade or None, self.code, self.ge_area, self.id,
        )


class PlanIn(BaseModel):
    id: int
    name: str
    credits: float
    category: str
    plan_year: int
    term: str
    code: str = ""
    ge_area: str = ""
    auto: bool = False

    def model(self) -> PlannedCourse:
        return PlannedCourse(
            self.name, self.credits, self.category, self.plan_year, self.term,
            self.code, self.ge_area, self.auto, self.id,
        )


class StudentIn(BaseModel):
    catalog: str
    entry_year: int | None = None
    enrollments: list[EnrollmentIn] = Field(default_factory=list)
    plans: list[PlanIn] = Field(default_factory=list)
    certification: dict[str, bool] = Field(default_factory=dict)

    def es(self) -> list[Enrollment]:
        return [e.model() for e in self.enrollments]

    def ps(self) -> list[PlannedCourse]:
        return [p.model() for p in self.plans]


class AutoPlanIn(StudentIn):
    max_credits: float = Field(18, ge=9, le=24)


class RecommendIn(StudentIn):
    rec_entry_year: int
    grade: int = Field(ge=1, le=4)
    term: str
    teaching: bool = False
    use_history: bool = True


class WhatIfIn(StudentIn):
    alt_catalog: str = ""
    overrides: dict[int, str | None] = Field(default_factory=dict)
    excluded: list[int] = Field(default_factory=list)
    include_plans: bool = False


# --- 헬퍼 ---
@lru_cache(maxsize=32)
def _catalog(path: str) -> Catalog:
    if path not in {r.path for r in _refs()}:
        raise HTTPException(404, f"교육과정 데이터가 없습니다: {path}")
    return load_catalog_ref(path)


@lru_cache(maxsize=1)
def _refs():
    return tuple(discover_catalogs())


def _start(s: StudentIn, es: list[Enrollment]):
    return planning_start(es, s.entry_year, date.today().year)


def create_app() -> FastAPI:
    app = FastAPI(title="수강계획 도우미", docs_url="/api/docs", redoc_url=None)

    @app.get("/api/catalogs")
    def catalogs():
        return [S.ref(r) for r in _refs()]

    @app.get("/api/catalog/{path:path}")
    def catalog(path: str):
        return S.catalog(_catalog(path))

    @app.post("/api/catalog-for")
    def catalog_for(body: dict):
        r = catalog_for_entry_year(list(_refs()), body.get("dept", ""), int(body.get("entry_year", 0)))
        return None if r is None else S.ref(r)

    @app.post("/api/validate")
    def validate_enrollment(body: StudentIn):
        cat = _catalog(body.catalog)
        return {e.id: validate(e.model(), cat.grade_scale) for e in body.enrollments}

    @app.post("/api/analyze")
    def analyze(body: StudentIn):
        cat = _catalog(body.catalog)
        es, ps = body.es(), body.ps()
        start = _start(body, es)
        grade = student_grade(start, body.entry_year, fallback=1)
        report = check_graduation(cat, es, body.certification)
        o = outlook(cat, es, ps)
        next_plans = [p for p in ps if p.term_key == start]
        recs = [] if next_plans else [r for r in recommend(cat, es, grade, start[1]) if not r.blocked][:6]
        return {
            "report": S.report(report),
            "gpa": S.gpa(cumulative_gpa(es, cat.grade_scale)),
            "term_gpas": [S.gpa(t) for t in term_gpas(es, cat.grade_scale)],
            "start": S.term(start),
            "grade": grade,
            "outlook": S.outlook(o, start),
            "next_plans": [S.plan(p) for p in next_plans],
            "next_recs": [S.rec(r) for r in recs],
        }

    @app.post("/api/auto-plan")
    def make_plan(body: AutoPlanIn):
        cat = _catalog(body.catalog)
        es = body.es()
        manual = [p for p in body.ps() if not p.auto]
        new = auto_plan(cat, es, manual, _start(body, es), body.entry_year, body.max_credits)
        return [S.plan(p) for p in new]

    @app.post("/api/recommend")
    def recommend_(body: RecommendIn):
        dept = body.catalog.rsplit("/", 1)[0]
        r = catalog_for_entry_year(list(_refs()), dept, body.rec_entry_year)
        cat = _catalog(r.path if r else body.catalog)
        if body.use_history:
            recs = recommend(cat, body.es(), body.grade, body.term, include_teaching=body.teaching)
        else:
            recs = curriculum_for(cat, body.grade, body.term, include_teaching=body.teaching)
        return {
            "catalog": cat.label,
            "when": term_label(calendar_term(body.rec_entry_year, body.grade, body.term)),
            "mismatch_year": r.year if r and int(r.year) != body.rec_entry_year else None,
            "recs": [S.rec(x) for x in recs],
        }

    @app.post("/api/whatif")
    def whatif(body: WhatIfIn):
        cat = _catalog(body.catalog)
        target = _catalog(body.alt_catalog) if body.alt_catalog else cat
        es = body.es()
        kept = [e for e in es if e.id not in set(body.excluded)]
        then = what_if(
            target, kept, body.ps(), grade_overrides=body.overrides,
            include_in_progress=True, include_plans=body.include_plans, certification=body.certification,
        )
        return {"now": S.scenario(current(cat, es, body.certification)), "then": S.scenario(then)}

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    return app


app = create_app()
