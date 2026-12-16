"""성적 탭: 누적 평점 + 학기별 평점."""

from __future__ import annotations

from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from sugang.services.gpa import GPAResult, TermGPA


def _fmt(gpa: float | None) -> str:
    return "-" if gpa is None else f"{gpa:.2f}"


class GPATab(QWidget):
    def __init__(self, max_point: float, parent=None):
        super().__init__(parent)
        self.max_point = max_point
        self.cumulative = QLabel()
        self.cumulative.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["학기", "평점", "평점 반영 학점", "취득 학점"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        note = QLabel("누적 평점은 재수강 과목의 최근 성적만 반영합니다. P 과목은 학점만 인정되고 평점에서 제외됩니다.")
        note.setStyleSheet("color: gray;")
        note.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(self.cumulative)
        layout.addWidget(self.table)
        layout.addWidget(note)

    def show_gpa(self, cumulative: GPAResult, terms: list[TermGPA]) -> None:
        self.cumulative.setText(
            f"누적 평점 {_fmt(cumulative.gpa)} / {self.max_point:g}   ·   취득 {cumulative.earned_credits:g}학점"
        )
        self.table.setRowCount(len(terms))
        for r, t in enumerate(terms):
            term = f"{t.taken_year}-{t.term}학기" if t.term in ("1", "2") else f"{t.taken_year} {t.term}계절"
            for c, v in enumerate([term, _fmt(t.gpa), f"{t.gpa_credits:g}", f"{t.earned_credits:g}"]):
                self.table.setItem(r, c, QTableWidgetItem(v))
