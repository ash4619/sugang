"""추천 탭: 다음 학기 수강 추천."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sugang.services.recommend import Recommendation

PRIORITY_LABEL = {0: "최우선", 1: "높음", 2: "보통", 3: "보통", 4: "낮음"}


class RecommendTab(QWidget):
    options_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(1, 4)
        self.year_spin.setSuffix("학년")
        self.term_combo = QComboBox()
        self.term_combo.addItems(["1", "2"])
        self.teaching_check = QCheckBox("교직 과목 포함")
        for w in (self.year_spin, self.term_combo):
            (w.valueChanged if isinstance(w, QSpinBox) else w.currentTextChanged).connect(self.options_changed)
        self.teaching_check.toggled.connect(self.options_changed)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("다음 학기:"))
        controls.addWidget(self.year_spin)
        controls.addWidget(self.term_combo)
        controls.addWidget(QLabel("학기"))
        controls.addWidget(self.teaching_check)
        controls.addStretch()

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["우선순위", "과목코드", "과목명", "이수구분", "학점", "추천 이유"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.total = QLabel()
        note = QLabel("선수과목은 공식 자료가 없어 교육과정 순서로 추정한 값입니다 (data/.../prerequisites.csv에서 수정 가능).")
        note.setStyleSheet("color: gray;")
        note.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addLayout(controls)
        layout.addWidget(self.table)
        layout.addWidget(self.total)
        layout.addWidget(note)

    @property
    def target(self) -> tuple[int, str, bool]:
        return self.year_spin.value(), self.term_combo.currentText(), self.teaching_check.isChecked()

    def set_target(self, year: int, term: str) -> None:
        for w in (self.year_spin, self.term_combo):
            w.blockSignals(True)
        self.year_spin.setValue(max(1, min(4, year)))
        self.term_combo.setCurrentText(term)
        for w in (self.year_spin, self.term_combo):
            w.blockSignals(False)

    def show_recommendations(self, recs: list[Recommendation]) -> None:
        self.table.setRowCount(len(recs))
        gray = QColor("gray")
        for r, rec in enumerate(recs):
            c = rec.course
            prio = "선수과목 필요" if rec.blocked else PRIORITY_LABEL.get(rec.priority, "")
            values = [prio, c.code, c.name, c.category, f"{c.credits:g}", " · ".join(rec.reasons)]
            for col, v in enumerate(values):
                item = QTableWidgetItem(v)
                if rec.blocked:
                    item.setForeground(gray)
                self.table.setItem(r, col, item)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        unblocked = [x for x in recs if not x.blocked]
        self.total.setText(f"추천 {len(unblocked)}과목 · 상위 6과목 합계 {sum(x.course.credits for x in unblocked[:6]):g}학점")
