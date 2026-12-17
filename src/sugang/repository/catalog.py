"""Load curriculum data (courses.csv, prerequisites.csv, graduation_rules.yaml, grade_scale.yaml)."""

from __future__ import annotations

import csv
from pathlib import Path

import yaml

from sugang.models import (
    Catalog,
    CatalogRef,
    Course,
    GECourse,
    GERequirement,
    GEStep,
    GradeScale,
    GraduationRules,
    Prerequisite,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_ROOT = PROJECT_ROOT / "data"
DEFAULT_DATA_DIR = DATA_ROOT / "dcu" / "computer_engineering"
DEFAULT_YEAR = "2026"
DEFAULT_CATALOG = "dcu/computer_engineering/2026"


def _semesters(raw: str) -> tuple[str, ...]:
    parts = [p.strip() for p in raw.replace(",", "/").split("/") if p.strip()]
    return tuple(parts) or ("1", "2")


def load_courses(path: Path) -> list[Course]:
    with path.open(encoding="utf-8") as f:
        return [
            Course(
                code=row["code"],
                name=row["name"],
                name_en=row.get("name_en", ""),
                category=row["category"],
                credits=float(row["credits"]),
                year=int(row["year"]),
                semesters=_semesters(row["semester"]),
                scope=row.get("scope") or "major",
                capstone=row.get("capstone") == "Y",
            )
            for row in csv.DictReader(f)
        ]


def load_prerequisites(path: Path) -> list[Prerequisite]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [
            Prerequisite(
                course_code=row["course_code"],
                prereq_code=row["prereq_code"],
                required=row["type"] == "required",
                inferred=row.get("source") == "inferred",
            )
            for row in csv.DictReader(f)
        ]


def load_rules(path: Path) -> GraduationRules:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    c = data["credits"]
    return GraduationRules(
        total_min=float(c["total_min"]),
        major_min=float(c["major_min"]),
        general_required_total=float(c.get("general_required_total", 0)),
        cross_listing_max=float(c.get("cross_listing_max", 0)),
        ge_required=tuple(
            GERequirement(
                id=r["id"],
                area=r["area"],
                name=r["name"],
                credits=float(r["credits"]),
                courses=tuple(r.get("courses") or ())
                + tuple(o["name"] for o in r.get("offered") or ()),
                offered=tuple(
                    GECourse(str(o["code"]), o["name"], float(o["credits"]), str(o.get("term", "")))
                    for o in r.get("offered") or ()
                ),
                steps=tuple(
                    GEStep(str(s["term"]), float(s["credits"]), s["name"]) for s in r.get("steps") or ()
                ),
            )
            for r in data.get("general_education_required") or []
        ),
        certification=data.get("certification") or {},
        notes=tuple(data.get("notes") or ()),
    )


def load_grade_scale(path: Path) -> GradeScale:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return GradeScale(
        points={str(k): float(v) for k, v in data["grades"].items()},
        non_gpa=frozenset(data.get("non_gpa") or ()),
        no_credit=frozenset(data.get("fail_no_credit") or ()),
        max_point=float(data.get("max_point", 4.5)),
        verified=bool(data.get("verified", False)),
    )


def discover_catalogs(root: Path = DATA_ROOT) -> list[CatalogRef]:
    """data/<학교>/<학과>/<연도>/ 중 졸업요건(graduation_rules.yaml)과 교과목이 모두 있는 것."""
    refs = []
    for rules in sorted(root.glob("*/*/*/graduation_rules.yaml")):
        year_dir = rules.parent
        if not (year_dir / "courses.csv").exists() or not (year_dir.parent / "grade_scale.yaml").exists():
            continue
        meta = (yaml.safe_load(rules.read_text(encoding="utf-8")) or {}).get("meta", {})
        refs.append(
            CatalogRef(
                path=year_dir.relative_to(root).as_posix(),
                university=str(meta.get("university", year_dir.parts[-3])),
                major=str(meta.get("major", year_dir.parts[-2])),
                year=year_dir.name,
            )
        )
    return refs


def catalog_for_entry_year(refs: list[CatalogRef], dept_path: str, entry_year: int) -> CatalogRef | None:
    """학번에 맞는 교육과정. 정확히 없으면 학번 이하 중 가장 최근, 그것도 없으면 가장 오래된 것."""
    same = sorted((r for r in refs if r.dept_path == dept_path), key=lambda r: int(r.year))
    if not same:
        return None
    older = [r for r in same if int(r.year) <= entry_year]
    return older[-1] if older else same[0]


def load_catalog_ref(path: str, root: Path = DATA_ROOT) -> Catalog:
    year_dir = root / path
    return load_catalog(year_dir.parent, year_dir.name)


def load_catalog(data_dir: Path = DEFAULT_DATA_DIR, year: str = DEFAULT_YEAR) -> Catalog:
    year_dir = data_dir / year
    rules_path = year_dir / "graduation_rules.yaml"
    meta = yaml.safe_load(rules_path.read_text(encoding="utf-8")).get("meta", {})
    return Catalog(
        courses=load_courses(year_dir / "courses.csv"),
        prerequisites=load_prerequisites(year_dir / "prerequisites.csv"),
        rules=load_rules(rules_path),
        grade_scale=load_grade_scale(data_dir / "grade_scale.yaml"),
        label=f"{meta.get('university', '')} {meta.get('major', '')} {year} 교육과정".strip(),
    )
