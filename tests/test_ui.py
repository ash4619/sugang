"""화면 생성·연동 스모크 테스트 (창을 띄우지 않는 offscreen 모드)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from sugang.services import EnrollmentService  # noqa: E402
from sugang.ui.dialogs.enrollment_dialog import EnrollmentDialog  # noqa: E402
from sugang.ui.main_window import MainWindow, next_semester  # noqa: E402
from tests.conftest import make  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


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


def test_main_window_reflects_store(app, catalog, store):
    EnrollmentService(store, catalog).add(make("알고리즘", 3, code="104135", grade="A0"))
    w = MainWindow(catalog, store)
    assert w.enrollment_tab.table.rowCount() == 1
    assert "3/130" in w.statusBar().currentMessage()
    assert w.recommend_tab.table.rowCount() > 0


def test_next_semester():
    assert next_semester([]) == (1, "1")
    assert next_semester([make("a", year=2025, term="1")]) == (1, "2")
    assert next_semester([make("a", year=2025, term="1"), make("b", year=2025, term="2")]) == (2, "1")
