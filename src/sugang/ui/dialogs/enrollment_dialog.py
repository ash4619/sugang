"""수강 과목 추가/수정 대화상자."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QVBoxLayout,
)

from sugang.models import CATEGORIES, GE_ELECTIVE, GE_REQUIRED, TERMS, Catalog, Enrollment
from sugang.services.enrollment import validate

IN_PROGRESS = "(수강중)"


class EnrollmentDialog(QDialog):
    def __init__(self, catalog: Catalog, enrollment: Enrollment | None = None, parent=None):
        super().__init__(parent)
        self.catalog = catalog
        self._editing = enrollment
        self.setWindowTitle("과목 수정" if enrollment else "과목 추가")
        self.setMinimumWidth(420)

        self.course_combo = QComboBox()
        self.course_combo.setEditable(True)
        self.course_combo.addItem("직접 입력 (교양·타과 과목 등)", "")
        for c in sorted(catalog.courses, key=lambda c: (c.year, c.name)):
            self.course_combo.addItem(f"[{c.code}] {c.name} · {c.category} {c.credits:g}학점 · {c.year}학년", c.code)
        self._ge_courses = {}
        for r in catalog.rules.ge_required:
            for o in r.offered:
                self._ge_courses[o.code] = (o, r.id)
                when = f" · {o.term}학기" if o.term else ""
                self.course_combo.addItem(f"[{o.code}] {o.name} · {GE_REQUIRED} {o.credits:g}학점{when}", o.code)
        completer = self.course_combo.completer()
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.course_combo.currentIndexChanged.connect(self._on_course_selected)

        self.code_edit = QLineEdit()
        self.name_edit = QLineEdit()
        self.credits_spin = QDoubleSpinBox()
        self.credits_spin.setRange(0.5, 30)
        self.credits_spin.setSingleStep(1)
        self.credits_spin.setDecimals(1)
        self.credits_spin.setValue(3)
        self.category_combo = QComboBox()
        self.category_combo.addItems(CATEGORIES)
        self.category_combo.currentTextChanged.connect(self._on_category_changed)
        self.ge_combo = QComboBox()
        self.ge_combo.addItem("—", "")
        for r in catalog.rules.ge_required:
            self.ge_combo.addItem(f"{r.area} · {r.name} ({r.credits:g}학점)", r.id)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2000, 2100)
        self.year_spin.setValue(date.today().year)
        self.term_combo = QComboBox()
        self.term_combo.addItems(TERMS)
        self.grade_combo = QComboBox()
        self.grade_combo.addItem(IN_PROGRESS, None)
        for g in catalog.grade_scale.grades:
            self.grade_combo.addItem(g, g)

        form = self.form = QFormLayout()
        form.addRow("교육과정 과목", self.course_combo)
        form.addRow("과목코드", self.code_edit)
        form.addRow("과목명 *", self.name_edit)
        form.addRow("학점", self.credits_spin)
        form.addRow("이수구분", self.category_combo)
        form.addRow("교양필수 항목", self.ge_combo)
        self.ge_combo.setToolTip("교양선택 과목이 균형교양처럼 필수 영역을 채우면 해당 항목을 고르세요")
        form.addRow("수강 연도", self.year_spin)
        form.addRow("학기", self.term_combo)
        form.addRow("성적", self.grade_combo)

        hint = QLabel("교육과정 과목을 고르면 과목명·학점·이수구분이 자동으로 채워집니다.")
        hint.setStyleSheet("color: gray;")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addWidget(buttons)

        if enrollment:
            self._load(enrollment)
        self._on_category_changed(self.category_combo.currentText())

    def _load(self, e: Enrollment) -> None:
        idx = self.course_combo.findData(e.code) if e.code else 0
        self.course_combo.blockSignals(True)
        self.course_combo.setCurrentIndex(max(idx, 0))
        self.course_combo.blockSignals(False)
        self.code_edit.setText(e.code)
        self.name_edit.setText(e.name)
        self.credits_spin.setValue(e.credits)
        self.category_combo.setCurrentText(e.category)
        self.ge_combo.setCurrentIndex(max(self.ge_combo.findData(e.ge_area), 0))
        self.year_spin.setValue(e.taken_year)
        self.term_combo.setCurrentText(e.term)
        self.grade_combo.setCurrentIndex(max(self.grade_combo.findData(e.grade), 0))

    def _on_course_selected(self, index: int) -> None:
        code = self.course_combo.itemData(index)
        if not code:
            return
        if code in self._ge_courses:
            o, ge_id = self._ge_courses[code]
            self.code_edit.setText(o.code)
            self.name_edit.setText(o.name)
            self.credits_spin.setValue(o.credits)
            self.category_combo.setCurrentText(GE_REQUIRED)
            self.ge_combo.setCurrentIndex(max(self.ge_combo.findData(ge_id), 0))
            if o.term in TERMS:
                self.term_combo.setCurrentText(o.term)
            return
        c = self.catalog.by_code()[code]
        self.code_edit.setText(c.code)
        self.name_edit.setText(c.name)
        self.credits_spin.setValue(c.credits)
        self.category_combo.setCurrentText(c.category)
        if c.semesters and c.semesters[0] in TERMS:
            self.term_combo.setCurrentText(c.semesters[0])

    def _on_category_changed(self, category: str) -> None:
        # 교양필수는 항목 필수, 교양선택(균형교양 등)은 해당하면 선택
        self.ge_combo.setEnabled(category in (GE_REQUIRED, GE_ELECTIVE))
        if category not in (GE_REQUIRED, GE_ELECTIVE):
            self.ge_combo.setCurrentIndex(0)

    def enrollment(self) -> Enrollment:
        e = Enrollment(
            code=self.code_edit.text().strip(),
            name=self.name_edit.text().strip(),
            credits=self.credits_spin.value(),
            category=self.category_combo.currentText(),
            taken_year=self.year_spin.value(),
            term=self.term_combo.currentText(),
            grade=self.grade_combo.currentData(),
            ge_area=self.ge_combo.currentData() or "",
        )
        if self._editing:
            e.id = self._editing.id
        return e

    def _accept(self) -> None:
        errors = validate(self.enrollment(), self.catalog.grade_scale)
        if errors:
            QMessageBox.warning(self, "입력 확인", "\n".join(errors))
            return
        self.accept()
