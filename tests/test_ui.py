"""화면 생성·연동 스모크 테스트 (창을 띄우지 않는 offscreen 모드)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from sugang.models import PlannedCourse  # noqa: E402
from sugang.repository import discover_catalogs  # noqa: E402
from sugang.services import EnrollmentService  # noqa: E402
from sugang.ui.dialogs.enrollment_dialog import EnrollmentDialog  # noqa: E402
from sugang.ui.dialogs.onboarding_dialog import OnboardingDialog  # noqa: E402
from sugang.ui.dialogs.plan_dialog import PlanDialog  # noqa: E402
from sugang.ui.main_window import MainWindow, next_semester  # noqa: E402
from tests.conftest import make  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def window(app, catalog, store):
    store.set_setting("entry_year", "2026")
    return MainWindow(catalog, store)


def test_dialog_fills_from_catalog(app, catalog):
    d = EnrollmentDialog(catalog)
    d.course_combo.setCurrentIndex(d.course_combo.findData("104135"))
    e = d.enrollment()
    assert (e.code, e.name, e.credits, e.category) == ("104135", "알고리즘", 3.0, "전공선택")
    assert e.grade is None  # 기본값: 수강중


def test_dialog_edit_roundtrip(app, catalog):
    original = make("참삶의길I", 2, category="교양필수", ge_area="chamsam1", grade="B0")
    original.id = 7
    e = EnrollmentDialog(catalog, original).enrollment()
    assert (e.id, e.name, e.category, e.ge_area, e.grade) == (7, "참삶의길I", "교양필수", "chamsam1", "B0")


def test_plan_dialog_keeps_term_and_marks_manual(app, catalog):
    d = PlanDialog(catalog, default_term=(2027, "2"))
    d.course_combo.setCurrentIndex(d.course_combo.findData("106369"))  # 운영체제: 2학기 개설
    p = d.plan()
    assert (p.plan_year, p.term, p.code, p.auto) == (2027, "2", "106369", False)
    assert not d.grade_combo.isVisibleTo(d)


def test_onboarding_picks_catalog_for_entry_year(app):
    d = OnboardingDialog(discover_catalogs())
    d.year_spin.setValue(2023)
    ref, entry = d.selected()
    assert ref.year == "2023" and entry == 2023
    assert "✔" in d.notice.text()
    d.year_spin.setValue(2019)  # 데이터 없는 학번 → 가장 오래된 교육과정 + 경고
    ref, entry = d.selected()
    assert ref.year == "2020" and "2020" in d.notice.text() and "⚠" in d.notice.text()


def test_main_window_reflects_store(window, catalog, store):
    EnrollmentService(store, catalog).add(make("알고리즘", 3, code="104135", grade="A0"))
    window.refresh()
    assert window.enrollment_tab.table.rowCount() == 1
    assert "3/130" in window.statusBar().currentMessage()
    assert window.recommend_tab.table.rowCount() > 0
    assert window.tabs.count() == 7


def test_generate_plan_and_dashboard(window, store):
    window.generate_plan(18)
    plans = store.list_plans()
    assert plans and all(p.auto for p in plans)
    assert "예상 졸업" in window.planner_tab.summary.text()
    assert "예상 졸업" in window.home_tab.plan_big.text()
    assert window.home_tab.next_list.count() > 0
    # 다시 생성해도 직접 넣은 계획은 남는다
    store.add_plan(PlannedCourse("알고리즘", 3, "전공선택", 2027, "1", code="104135"))
    window.generate_plan(18)
    assert any(not p.auto and p.code == "104135" for p in store.list_plans())


def test_complete_plan_moves_to_enrollments(window, store):
    p = store.add_plan(PlannedCourse("자료구조", 3, "전공선택", 2026, "1", code="128323"))
    window.complete_plan(p)
    assert store.list_plans() == []
    assert [(e.code, e.grade) for e in store.list()] == [("128323", None)]


def test_whatif_tab_updates(window, catalog, store):
    svc = EnrollmentService(store, catalog)
    svc.add(make("A", 3, grade="A0"))
    svc.add(make("알고리즘", 3, code="104135", grade=None))
    window.refresh()
    combo = next(iter(window.whatif_tab._grade_combos.values()))
    combo.setCurrentText("F")
    texts = [window.whatif_tab.result.item(0, c).text() for c in (1, 2)]
    assert texts == ["3 / 130", "3 / 130"]
    combo.setCurrentText("A+")
    assert window.whatif_tab.result.item(0, 2).text() == "6 / 130"


def test_next_semester():
    assert next_semester([]) == (1, "1")
    assert next_semester([make("a", year=2025, term="1")]) == (1, "2")
    assert next_semester([make("a", year=2025, term="1"), make("b", year=2025, term="2")]) == (2, "1")


def test_recommend_by_entry_year_and_grade(window, catalog, store):
    tab = window.recommend_tab
    assert tab.entry_year == 2026  # 내 학번으로 시작
    tab.year_spin.setValue(3)
    tab.term_combo.setCurrentText("1")
    assert "2026학번 3학년 1학기 = 2028-1학기" in tab.info.text()
    names = {tab.table.item(r, 2).text() for r in range(tab.table.rowCount())}
    assert "데이터베이스" in names  # 3학년 1학기 과목

    tab.entry_spin.setValue(2023)  # 다른 학번 → 그 학번 교육과정
    assert "2023 교육과정 기준" in tab.info.text()
    tab.entry_spin.setValue(2019)  # 데이터 없는 학번 → 가장 가까운 교육과정 + 경고
    assert "2019학번 교육과정 데이터가 없어 2020" in tab.info.text()
    assert "다른 학번 기준" in tab.info.text()


def test_recommend_without_history(window, catalog, store):
    EnrollmentService(store, catalog).add(make("이산수학", 2, code="111373", category="전공필수", grade="A0"))
    window.refresh()
    tab = window.recommend_tab
    tab.year_spin.setValue(1)
    tab.term_combo.setCurrentText("1")

    def codes():
        return {tab.table.item(r, 1).text() for r in range(tab.table.rowCount())}

    assert "111373" not in codes()  # 이수한 과목 제외
    tab.history_check.setChecked(False)
    assert "111373" in codes()  # 교육과정 그대로
