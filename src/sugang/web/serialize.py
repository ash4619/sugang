"""서비스 결과(dataclass) → JSON용 dict."""

from __future__ import annotations

from sugang.models import CATEGORIES, TERMS, Catalog, CatalogRef, Course, PlannedCourse
from sugang.services.gpa import GPAResult, TermGPA
from sugang.services.graduation import CERT_KEYS, GraduationReport, Progress
from sugang.services.planner import PlanOutlook, term_label
from sugang.services.recommend import Recommendation
from sugang.services.whatif import Scenario


def ref(r: CatalogRef) -> dict:
    return {"path": r.path, "university": r.university, "major": r.major, "year": r.year, "label": r.label, "dept": r.dept_path}


def course(c: Course) -> dict:
    return {
        "code": c.code,
        "name": c.name,
        "category": c.category,
        "credits": c.credits,
        "year": c.year,
        "semesters": list(c.semesters),
        "capstone": c.capstone,
        "scope": c.scope,
    }


def catalog(cat: Catalog) -> dict:
    s = cat.grade_scale
    return {
        "label": cat.label,
        "courses": [course(c) for c in cat.courses],
        "ge_required": [
            {
                "id": g.id, "area": g.area, "name": g.name, "credits": g.credits, "courses": list(g.courses),
                "offered": [{"code": o.code, "name": o.name, "credits": o.credits, "term": o.term} for o in g.offered],
                "steps": [{"term": s.term, "credits": s.credits, "name": s.name} for s in g.steps],
            }
            for g in cat.rules.ge_required
        ],
        "grades": list(s.points) + sorted(s.non_gpa) + sorted(g for g in s.no_credit if g not in s.points),
        "grade_points": s.points,
        "scale_verified": s.verified,
        "max_point": s.max_point,
        "cert_keys": CERT_KEYS,
        "categories": list(CATEGORIES),
        "terms": list(TERMS),
    }


def progress(p: Progress) -> dict:
    return {
        "label": p.label,
        "earned": p.earned,
        "required": p.required,
        "in_progress": p.in_progress,
        "satisfied": p.satisfied,
        "remaining": p.remaining,
    }


def report(r: GraduationReport) -> dict:
    return {
        "total": progress(r.total),
        "major": progress(r.major),
        "general_required": progress(r.general_required),
        "ge_items": [
            {
                "id": i.requirement.id,
                "name": i.requirement.name,
                "area": i.requirement.area,
                "credits": i.requirement.credits,
                "earned": i.earned,
                "in_progress": i.in_progress,
                "satisfied": i.satisfied,
            }
            for i in r.ge_items
        ],
        "missing_major_required": [course(c) for c in r.missing_major_required],
        "in_progress_major_required": [course(c) for c in r.in_progress_major_required],
        "certification": r.certification,
        "notes": r.notes,
        "satisfied": r.satisfied,
    }


def gpa(g: GPAResult) -> dict:
    out = {"gpa": g.gpa, "gpa_credits": g.gpa_credits, "earned_credits": g.earned_credits}
    if isinstance(g, TermGPA):
        out |= {"year": g.taken_year, "term": g.term}
    return out


def plan(p: PlannedCourse) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "credits": p.credits,
        "category": p.category,
        "plan_year": p.plan_year,
        "term": p.term,
        "code": p.code,
        "ge_area": p.ge_area,
        "auto": p.auto,
    }


def term(t) -> dict | None:
    return None if t is None else {"year": t[0], "term": t[1], "label": term_label(t)}


def outlook(o: PlanOutlook, start) -> dict:
    return {
        "terms": [
            {**term(t), "credits": sum(p.credits for p in ps), "plan_ids": [p.id for p in ps]} for t, ps in o.terms
        ],
        "graduation_term": term(o.graduation_term),
        "already_met": o.already_met,
        "planned_credits": o.planned_credits,
        "terms_left": o.terms_left(start),
        "shortfalls": o.shortfalls,
    }


def rec(r: Recommendation) -> dict:
    return {
        "course": course(r.course),
        "priority": r.priority,
        "reasons": r.reasons,
        "missing_prereqs": [c.name for c in r.missing_prereqs],
        "blocked": r.blocked,
    }


def scenario(s: Scenario) -> dict:
    return {"report": report(s.report), "gpa": gpa(s.gpa), "met": s.met}
