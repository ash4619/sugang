"""학기 계획 과목 추가/수정 — 수강 과목 대화상자에서 성적 칸만 뺀 형태."""

from __future__ import annotations

from sugang.models import Catalog, PlannedCourse, Term

from .enrollment_dialog import EnrollmentDialog


class PlanDialog(EnrollmentDialog):
    def __init__(self, catalog: Catalog, plan: PlannedCourse | None = None, default_term: Term | None = None, parent=None):
        super().__init__(catalog, plan.as_enrollment(grade=None) if plan else None, parent)
        self._plan = plan
        self.setWindowTitle("계획 수정" if plan else "계획에 과목 추가")
        self.form.setRowVisible(self.grade_combo, False)
        self.form.labelForField(self.year_spin).setText("계획 연도")
        if plan is None and default_term:
            self.year_spin.setValue(default_term[0])
            self.term_combo.setCurrentText(default_term[1])

    def _on_course_selected(self, index: int) -> None:
        term = self.term_combo.currentText()
        super()._on_course_selected(index)
        # 계획에서는 사용자가 고른 학기를 유지하되, 개설 학기가 아니면 개설 학기로 맞춘다
        code = self.course_combo.itemData(index)
        if code and term in self.catalog.by_code()[code].semesters:
            self.term_combo.setCurrentText(term)

    def plan(self) -> PlannedCourse:
        e = self.enrollment()
        return PlannedCourse(
            name=e.name,
            credits=e.credits,
            category=e.category,
            plan_year=e.taken_year,
            term=e.term,
            code=e.code,
            ge_area=e.ge_area,
            auto=False,  # 직접 만들거나 고친 항목은 자동 재생성 때 지우지 않음
            id=self._plan.id if self._plan else None,
        )
