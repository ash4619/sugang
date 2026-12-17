"""웹 API 테스트 (서버를 띄우지 않고 TestClient로)."""

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from sugang.web.app import app  # noqa: E402

CAT = "dcu/computer_engineering/2026"
client = TestClient(app)


def body(**kw):
    return {"catalog": CAT, "entry_year": 2025, "enrollments": [], "plans": [], "certification": {}} | kw


def enr(i, name, credits, category="전공선택", grade="A0", code="", year=2025, term="1", ge_area=""):
    return {"id": i, "name": name, "credits": credits, "category": category, "taken_year": year, "term": term,
            "grade": grade, "code": code, "ge_area": ge_area}


def test_index_and_static():
    assert "수강계획 도우미" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200


def test_catalogs_and_catalog():
    refs = client.get("/api/catalogs").json()
    assert any(r["path"] == CAT for r in refs)
    cat = client.get(f"/api/catalog/{CAT}").json()
    assert len(cat["courses"]) == 50 and "A+" in cat["grades"] and "교양필수" in cat["categories"]
    assert client.get("/api/catalog/nope/nope/2000").status_code == 404


def test_catalog_for_entry_year():
    r = client.post("/api/catalog-for", json={"dept": "dcu/computer_engineering", "entry_year": 2023}).json()
    assert r["year"] == "2023"


def test_analyze():
    es = [enr(1, "이산수학", 2, "전공필수", "A+", "111373"), enr(2, "알고리즘", 3, grade=None, code="104135", year=2025, term="2")]
    res = client.post("/api/analyze", json=body(enrollments=es)).json()
    assert res["report"]["total"]["earned"] == 2
    assert res["gpa"]["gpa"] == 4.5
    assert res["start"] == {"year": 2026, "term": "1", "label": "2026-1학기"}
    assert res["grade"] == 2
    assert res["next_recs"]


def test_auto_plan_then_outlook():
    plans = client.post("/api/auto-plan", json=body(entry_year=2026, max_credits=18)).json()
    assert plans and all(p["auto"] for p in plans)
    for i, p in enumerate(plans, 100):
        p["id"] = i
    res = client.post("/api/analyze", json=body(entry_year=2026, plans=plans)).json()
    assert res["outlook"]["graduation_term"]["label"] == "2029-2학기"


def test_validate():
    bad = enr(5, "", 0, "없는구분")
    errs = client.post("/api/validate", json=body(enrollments=[bad])).json()["5"]
    assert len(errs) >= 3


def test_recommend_by_entry_year():
    res = client.post("/api/recommend", json=body(rec_entry_year=2023, grade=4, term="1", use_history=False)).json()
    assert res["when"] == "2026-1학기" and res["mismatch_year"] is None and "2023" in res["catalog"]
    res = client.post("/api/recommend", json=body(rec_entry_year=2019, grade=4, term="1", use_history=False)).json()
    assert res["mismatch_year"] == "2020"
    assert all(r["course"]["year"] == 4 for r in res["recs"])


def test_whatif_f():
    es = [enr(1, "A", 3, grade="A0"), enr(2, "알고리즘", 3, grade=None, code="104135")]
    res = client.post("/api/whatif", json=body(enrollments=es, overrides={"2": "F"})).json()
    assert res["now"]["report"]["total"]["earned"] == 3
    assert res["then"]["report"]["total"]["earned"] == 3 and res["then"]["gpa"]["gpa"] == 2.0
    res = client.post("/api/whatif", json=body(enrollments=es, excluded=[2])).json()
    assert res["then"]["gpa"]["gpa"] == 4.0


def test_catalog_exposes_ge_courses():
    g = next(x for x in client.get(f"/api/catalog/{CAT}").json()["ge_required"] if x["id"] == "foreign_lang")
    assert len(g["offered"]) == 22 and g["steps"][0]["term"] == "1"
