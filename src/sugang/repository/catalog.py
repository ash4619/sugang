"""Load curriculum data (courses.csv, prerequisites.csv, graduation_rules.yaml, grade_scale.yaml)."""

from __future__ import annotations

import csv
from pathlib import Path

import yaml

from sugang.models import (
    Catalog,
    Course,
    GERequirement,
    GradeScale,
    GraduationRules,
    Prerequisite,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "dcu" / "computer_engineering"
DEFAULT_YEAR = "2026"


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
                courses=tuple(r.get("courses") or ()),
            )
            for r in data.get("general_education_required") or []
        ),
        certification=data.get("certification") or {},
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


def load_catalog(data_dir: Path = DEFAULT_DATA_DIR, year: str = DEFAULT_YEAR) -> Catalog:
    year_dir = data_dir / year
    rules_path = year_dir / "graduation_rules.yaml"
    meta = yaml.safe_load(rules_path.read_text(encoding="utf-8")).get("meta", {})
    return Catalog(
        courses=load_courses(year_dir / "courses.csv"),
        prerequisites=load_prerequisites(year_dir / "prerequisites.csv"),
        rules=load_rules(rules_path),
        grade_scale=load_grade_scale(data_dir / "grade_scale.yaml"),
        label=f"{meta.get('university', '')} {meta.get('major', '')} {year}학번".strip(),
    )
