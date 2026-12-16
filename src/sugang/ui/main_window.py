"""메인 창: 수강내역 · 졸업요건 · 성적 · 추천 탭."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QMainWindow, QTabWidget

from sugang.models import Catalog, Enrollment
from sugang.repository import Store
from sugang.services import EnrollmentService, check_graduation, cumulative_gpa, recommend, term_gpas
from sugang.services.graduation import CERT_KEYS
from sugang.ui.widgets.enrollment_tab import EnrollmentTab
from sugang.ui.widgets.gpa_tab import GPATab
from sugang.ui.widgets.graduation_tab import GraduationTab
from sugang.ui.widgets.recommend_tab import RecommendTab


def next_semester(enrollments: list[Enrollment]) -> tuple[int, str]:
    """수강내역으로 다음 정규학기의 (학년, 학기)를 추정한다. 휴학은 고려하지 않음."""
    regular = [e for e in enrollments if e.term in ("1", "2")]
    if not regular:
        return 1, "1"
    first_year = min(e.taken_year for e in regular)
    last = max(regular, key=lambda e: e.term_order)
    year, term = (last.taken_year, "2") if last.term == "1" else (last.taken_year + 1, "1")
    return year - first_year + 1, term


class MainWindow(QMainWindow):
    def __init__(self, catalog: Catalog, store: Store):
        super().__init__()
        self.catalog = catalog
        self.store = store
        self.service = EnrollmentService(store, catalog)
        self.setWindowTitle(f"수강과목 관리 — {catalog.label}")
        self.resize(1100, 720)

        self.enrollment_tab = EnrollmentTab(self.service)
        self.graduation_tab = GraduationTab()
        self.gpa_tab = GPATab(catalog.grade_scale.max_point)
        self.recommend_tab = RecommendTab()

        tabs = QTabWidget()
        tabs.addTab(self.enrollment_tab, "수강내역")
        tabs.addTab(self.graduation_tab, "졸업요건")
        tabs.addTab(self.gpa_tab, "성적")
        tabs.addTab(self.recommend_tab, "수강 추천")
        self.setCentralWidget(tabs)
        self.statusBar().addPermanentWidget(QLabel(f"기준: {catalog.label}"))

        self.enrollment_tab.changed.connect(self.refresh)
        self.graduation_tab.certification_changed.connect(self._on_cert_changed)
        self.recommend_tab.options_changed.connect(self._refresh_recommendations)

        self._auto_target = True
        self.recommend_tab.year_spin.valueChanged.connect(self._stop_auto_target)
        self.recommend_tab.term_combo.currentTextChanged.connect(self._stop_auto_target)
        self.refresh()

    def _certification(self) -> dict[str, bool]:
        return {k: self.store.get_setting(f"cert.{k}") == "1" for k in CERT_KEYS}

    def _on_cert_changed(self, key: str, checked: bool) -> None:
        self.store.set_setting(f"cert.{key}", "1" if checked else "0")
        self.refresh()

    def _stop_auto_target(self) -> None:
        self._auto_target = False

    def refresh(self) -> None:
        self.enrollment_tab.refresh()
        enrollments = self.service.list()
        scale = self.catalog.grade_scale
        report = check_graduation(self.catalog, enrollments, self._certification())
        self.graduation_tab.show_report(report)
        self.gpa_tab.show_gpa(cumulative_gpa(enrollments, scale), term_gpas(enrollments, scale))
        if self._auto_target:
            self.recommend_tab.set_target(*next_semester(enrollments))
        self._refresh_recommendations()

        gpa = cumulative_gpa(enrollments, scale).gpa
        self.statusBar().showMessage(
            f"취득 {report.total.earned:g}/{report.total.required:g}학점 · 전공 {report.major.earned:g}/"
            f"{report.major.required:g} · 평점 {'-' if gpa is None else f'{gpa:.2f}'}"
        )

    def _refresh_recommendations(self) -> None:
        year, term, teaching = self.recommend_tab.target
        recs = recommend(self.catalog, self.service.list(), year, term, include_teaching=teaching)
        self.recommend_tab.show_recommendations(recs)
