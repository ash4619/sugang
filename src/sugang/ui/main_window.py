"""메인 창: 홈 · 수강내역 · 졸업요건 · 학기 계획 · What-If · 성적 · 수강 추천."""

from __future__ import annotations

from datetime import date

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QTabWidget

from sugang.models import Catalog, Enrollment, PlannedCourse
from sugang.repository import DEFAULT_CATALOG, Store, catalog_for_entry_year, discover_catalogs, load_catalog_ref
from sugang.services import (
    EnrollmentService,
    auto_plan,
    check_graduation,
    cumulative_gpa,
    outlook,
    planning_start,
    recommend,
    term_gpas,
    what_if,
)
from sugang.services.enrollment import validate
from sugang.services.graduation import CERT_KEYS
from sugang.services.recommend import curriculum_for
from sugang.services.planner import calendar_term, student_grade, term_label
from sugang.services.whatif import current as current_scenario
from sugang.ui.dialogs.onboarding_dialog import OnboardingDialog
from sugang.ui.dialogs.plan_dialog import PlanDialog
from sugang.ui.widgets.enrollment_tab import EnrollmentTab
from sugang.ui.widgets.gpa_tab import GPATab
from sugang.ui.widgets.graduation_tab import GraduationTab
from sugang.ui.widgets.home_tab import HomeTab
from sugang.ui.widgets.planner_tab import PlannerTab
from sugang.ui.widgets.recommend_tab import RecommendTab
from sugang.ui.widgets.whatif_tab import WhatIfTab

SETTING_CATALOG = "catalog"
SETTING_ENTRY_YEAR = "entry_year"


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
    TABS = ["home", "enrollments", "graduation", "planner", "whatif", "gpa", "recommend"]

    def __init__(self, catalog: Catalog, store: Store, catalog_path: str = DEFAULT_CATALOG):
        super().__init__()
        self.store = store
        self.catalog = catalog
        self.catalog_path = catalog_path
        self.service = EnrollmentService(store, catalog)
        self.resize(1180, 760)

        self.home_tab = HomeTab()
        self.enrollment_tab = EnrollmentTab(self.service)
        self.graduation_tab = GraduationTab()
        self.planner_tab = PlannerTab()
        self.whatif_tab = WhatIfTab()
        self.gpa_tab = GPATab(catalog.grade_scale.max_point)
        self.recommend_tab = RecommendTab()

        self.tabs = QTabWidget()
        for widget, title in [
            (self.home_tab, "홈"),
            (self.enrollment_tab, "수강내역"),
            (self.graduation_tab, "졸업요건"),
            (self.planner_tab, "학기 계획"),
            (self.whatif_tab, "What-If"),
            (self.gpa_tab, "성적"),
            (self.recommend_tab, "수강 추천"),
        ]:
            self.tabs.addTab(widget, title)
        self.setCentralWidget(self.tabs)
        self.catalog_label = QLabel()
        self.statusBar().addPermanentWidget(self.catalog_label)

        menu = self.menuBar().addMenu("설정")
        change = QAction("학과·학번 변경…", self)
        change.triggered.connect(self.change_catalog)
        menu.addAction(change)

        # 연결
        self.enrollment_tab.changed.connect(self.refresh)
        self.graduation_tab.certification_changed.connect(self._on_cert_changed)
        self.recommend_tab.options_changed.connect(self._refresh_recommendations)
        self.home_tab.open_tab.connect(lambda name: self.tabs.setCurrentIndex(self.TABS.index(name)))
        self.planner_tab.generate_requested.connect(self.generate_plan)
        self.planner_tab.clear_auto_requested.connect(self._clear_auto)
        self.planner_tab.add_requested.connect(self.add_plan)
        self.planner_tab.edit_requested.connect(self.edit_plan)
        self.planner_tab.delete_requested.connect(self.delete_plan)
        self.planner_tab.complete_requested.connect(self.complete_plan)
        self.whatif_tab.changed.connect(self._refresh_whatif)

        self._auto_target = True
        self.recommend_tab.year_spin.valueChanged.connect(self._stop_auto_target)
        self.recommend_tab.term_combo.currentTextChanged.connect(self._stop_auto_target)
        self.recommend_tab.entry_spin.valueChanged.connect(self._stop_auto_target)
        self._catalog_cache: dict[str, Catalog] = {}
        self._apply_catalog()

    # --- 설정 ---
    @property
    def entry_year(self) -> int | None:
        v = self.store.get_setting(SETTING_ENTRY_YEAR)
        return int(v) if v.isdigit() else None

    def _apply_catalog(self) -> None:
        self.service.catalog = self.catalog
        self.gpa_tab.max_point = self.catalog.grade_scale.max_point
        self.setWindowTitle(f"수강계획 도우미 — {self.catalog.label}")
        self.catalog_label.setText(f"기준: {self.catalog.label}")
        self.whatif_tab.set_catalogs(discover_catalogs(), self.catalog_path)
        self.refresh()

    def change_catalog(self) -> None:
        refs = discover_catalogs()
        dlg = OnboardingDialog(refs, self.catalog_path, self.entry_year, self)
        if not dlg.exec():
            return
        ref, entry = dlg.selected()
        if ref is None:
            return
        self.store.set_setting(SETTING_CATALOG, ref.path)
        self.store.set_setting(SETTING_ENTRY_YEAR, str(entry))
        self.catalog_path = ref.path
        self.catalog = load_catalog_ref(ref.path)
        self._auto_target = True
        self._catalog_cache.clear()
        self._apply_catalog()

    def _certification(self) -> dict[str, bool]:
        return {k: self.store.get_setting(f"cert.{k}") == "1" for k in CERT_KEYS}

    def _on_cert_changed(self, key: str, checked: bool) -> None:
        self.store.set_setting(f"cert.{key}", "1" if checked else "0")
        self.refresh()

    def _stop_auto_target(self) -> None:
        self._auto_target = False

    # --- 화면 갱신 ---
    def _start(self, enrollments):
        return planning_start(enrollments, self.entry_year, date.today().year)

    def refresh(self) -> None:
        self.enrollment_tab.refresh()
        enrollments = self.service.list()
        plans = self.store.list_plans()
        scale = self.catalog.grade_scale
        report = check_graduation(self.catalog, enrollments, self._certification())
        start = self._start(enrollments)
        plan_outlook = outlook(self.catalog, enrollments, plans)

        self.graduation_tab.show_report(report)
        self.gpa_tab.show_gpa(cumulative_gpa(enrollments, scale), term_gpas(enrollments, scale))
        self.planner_tab.show_plan(plan_outlook, start)

        if self._auto_target:
            if self.entry_year:
                self.recommend_tab.set_target(student_grade(start, self.entry_year), start[1], self.entry_year)
            else:
                grade_, term_ = next_semester(enrollments)
                self.recommend_tab.set_target(grade_, term_, start[0] - grade_ + 1)
        self._refresh_recommendations()

        grade = student_grade(start, self.entry_year, fallback=next_semester(enrollments)[0])
        self.home_tab.show_dashboard(
            self.catalog.label,
            self.entry_year,
            report,
            plan_outlook,
            start,
            grade,
            [p for p in plans if p.term_key == start],
            recommend(self.catalog, enrollments, grade, start[1]),
        )

        self.whatif_tab.set_in_progress(enrollments, list(scale.points) + sorted(scale.non_gpa))
        self._refresh_whatif()

        gpa = cumulative_gpa(enrollments, scale).gpa
        self.statusBar().showMessage(
            f"취득 {report.total.earned:g}/{report.total.required:g}학점 · 전공 {report.major.earned:g}/"
            f"{report.major.required:g} · 평점 {'-' if gpa is None else f'{gpa:.2f}'}"
        )

    def _catalog_at(self, path: str) -> Catalog:
        if path == self.catalog_path:
            return self.catalog
        if path not in self._catalog_cache:
            self._catalog_cache[path] = load_catalog_ref(path)
        return self._catalog_cache[path]

    def _refresh_recommendations(self) -> None:
        tab = self.recommend_tab
        grade, term, teaching = tab.target
        entry = tab.entry_year
        dept = self.catalog_path.rsplit("/", 1)[0]
        ref = catalog_for_entry_year(discover_catalogs(), dept, entry)
        catalog = self._catalog_at(ref.path) if ref else self.catalog
        if tab.use_history:
            recs = recommend(catalog, self.service.list(), grade, term, include_teaching=teaching)
        else:
            recs = curriculum_for(catalog, grade, term, include_teaching=teaching)
        tab.show_recommendations(recs)

        when = term_label(calendar_term(entry, grade, term))
        basis = "내 수강내역 반영" if tab.use_history else "교육과정 배정 과목만 (수강내역 무시)"
        text = f"{entry}학번 {grade}학년 {term}학기 = {when} · {catalog.label} 기준 · {basis}"
        mismatch = ref is not None and int(ref.year) != entry
        if mismatch:
            text += f"\n⚠ {entry}학번 교육과정 데이터가 없어 {ref.year} 교육과정으로 추천합니다. 학교 편람과 대조하세요."
        if self.entry_year and entry != self.entry_year:
            text += f"\n(내 학번은 {self.entry_year}학번 — 다른 학번 기준으로 보는 중)"
        tab.set_info(text, warning=mismatch)

    def _refresh_whatif(self) -> None:
        enrollments = self.service.list()
        cert = self._certification()
        path = self.whatif_tab.catalog_path
        target = self.catalog if not path or path == self.catalog_path else load_catalog_ref(path)
        grades, excluded = self.whatif_tab.overrides()
        kept = [e for e in enrollments if e.id not in excluded]
        then = what_if(
            target, kept, self.store.list_plans(), grade_overrides=grades,
            include_in_progress=True, include_plans=self.whatif_tab.include_plans.isChecked(), certification=cert,
        )
        self.whatif_tab.show_result(current_scenario(self.catalog, enrollments, cert), then)

    # --- 학기 계획 ---
    def generate_plan(self, max_credits: float) -> None:
        enrollments = self.service.list()
        self.store.clear_auto_plans()
        manual = self.store.list_plans()
        new = auto_plan(self.catalog, enrollments, manual, self._start(enrollments), self.entry_year, max_credits)
        self.store.add_plans(new)
        self.refresh()
        if not new:
            QMessageBox.information(self, "자동 계획", "더 채울 졸업요건이 없습니다 (현재 수강내역과 직접 넣은 계획 기준).")

    def _clear_auto(self) -> None:
        self.store.clear_auto_plans()
        self.refresh()

    def add_plan(self, default_term) -> None:
        dlg = PlanDialog(self.catalog, default_term=default_term or self._start(self.service.list()), parent=self)
        if dlg.exec():
            self.store.add_plan(dlg.plan())
            self.refresh()

    def edit_plan(self, p: PlannedCourse) -> None:
        dlg = PlanDialog(self.catalog, p, parent=self)
        if dlg.exec():
            self.store.update_plan(dlg.plan())
            self.refresh()

    def delete_plan(self, p: PlannedCourse) -> None:
        if QMessageBox.question(self, "계획 삭제", f"'{p.name}'을(를) 계획에서 뺄까요?") == QMessageBox.StandardButton.Yes:
            self.store.delete_plan(p.id)
            self.refresh()

    def complete_plan(self, p: PlannedCourse) -> None:
        e = p.as_enrollment(grade=None)
        errors = validate(e, self.catalog.grade_scale)
        if errors:
            QMessageBox.warning(self, "수강내역으로 옮기기", "먼저 [수정]으로 과목 정보를 채워 주세요.\n" + "\n".join(errors))
            return
        self.service.add(e)
        self.store.delete_plan(p.id)
        self.refresh()
