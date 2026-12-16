"""추천 탭: 다음 학기 수강 추천."""

from __future__ import annotations

from datetime import date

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
        self.entry_spin = QSpinBox()
        self.entry_spin.setRange(2000, date.today().year + 1)
        self.entry_spin.setValue(date.today().year)
        self.entry_spin.setSuffix("학번")
        self.entry_spin.setToolTip("학번(입학년도)에 맞는 교육과정으로 추천합니다")
        self.entry_spin.valueChanged.connect(self.options_changed)
        self.history_check = QCheckBox("내 수강내역 반영")
        self.history_check.setChecked(True)
        self.history_check.setToolTip("끄면 이수 여부와 상관없이 그 학번 교육과정의 해당 학년·학기 과목만 보여줍니다")
        self.history_check.toggled.connect(self.options_changed)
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
        controls.addWidget(QLabel("추천 기준:"))
        controls.addWidget(self.entry_spin)
        controls.addWidget(self.year_spin)
        controls.addWidget(self.term_combo)
        controls.addWidget(QLabel("학기"))
        controls.addWidget(self.teaching_check)
        controls.addWidget(self.history_check)
        controls.addStretch()
        self.info = QLabel()
        self.info.setWordWrap(True)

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
        layout.addWidget(self.info)
        layout.addWidget(self.table)
        layout.addWidget(self.total)
        layout.addWidget(note)

    @property
    def target(self) -> tuple[int, str, bool]:
        return self.year_spin.value(), self.term_combo.currentText(), self.teaching_check.isChecked()

    @property
    def entry_year(self) -> int:
        return self.entry_spin.value()

    @property
    def use_history(self) -> bool:
        return self.history_check.isChecked()

    def set_target(self, year: int, term: str, entry_year: int | None = None) -> None:
        widgets = (self.year_spin, self.term_combo, self.entry_spin)
        for w in widgets:
            w.blockSignals(True)
        self.year_spin.setValue(max(1, min(4, year)))
        self.term_combo.setCurrentText(term)
        if entry_year:
            self.entry_spin.setValue(entry_year)
        for w in widgets:
            w.blockSignals(False)

    def set_info(self, text: str, warning: bool = False) -> None:
        self.info.setText(text)
        self.info.setStyleSheet("color: #b35c00;" if warning else "color: gray;")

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
