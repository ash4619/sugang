"""What-If 탭: 성적·계획·교육과정을 가정해 현재와 비교."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sugang.models import CatalogRef, Enrollment
from sugang.services.whatif import Scenario

UNDECIDED = "이수 (성적 미정)"
NOT_COUNTED = "결과 반영 안 함"


class WhatIfTab(QWidget):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._grade_combos: dict[int, QComboBox] = {}

        self.catalog_combo = QComboBox()
        self.include_plans = QCheckBox("학기 계획 과목을 모두 이수했다고 가정")
        self.catalog_combo.currentIndexChanged.connect(self.changed)
        self.include_plans.toggled.connect(self.changed)

        cond = QGroupBox("가정 조건")
        form = QFormLayout(cond)
        form.addRow("교육과정", self.catalog_combo)
        form.addRow("", self.include_plans)

        grades_box = QGroupBox("수강중 과목의 가정 성적")
        self.grades = QTableWidget(0, 3)
        self.grades.setHorizontalHeaderLabels(["과목", "학점", "가정 성적"])
        self.grades.verticalHeader().setVisible(False)
        self.grades.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.grades.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.no_current = QLabel("수강중인 과목이 없습니다.")
        self.no_current.setStyleSheet("color: gray;")
        gl = QVBoxLayout(grades_box)
        gl.addWidget(self.grades)
        gl.addWidget(self.no_current)

        result_box = QGroupBox("결과 비교")
        self.result = QTableWidget(0, 3)
        self.result.setHorizontalHeaderLabels(["항목", "현재", "가정"])
        self.result.verticalHeader().setVisible(False)
        self.result.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.result.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.verdict = QLabel()
        self.verdict.setStyleSheet("font-size: 15px; font-weight: bold;")
        self.verdict.setWordWrap(True)
        rl = QVBoxLayout(result_box)
        rl.addWidget(self.result)
        rl.addWidget(self.verdict)

        left = QVBoxLayout()
        left.addWidget(cond)
        left.addWidget(grades_box, stretch=1)
        body = QHBoxLayout()
        body.addLayout(left, stretch=1)
        body.addWidget(result_box, stretch=1)

        hint = QLabel(
            "예: '이번 학기 자료구조가 F라면?', '계획대로 다 들으면 졸업요건이 채워질까?', "
            "'다른 학번 교육과정이었다면?' — 실제 수강내역은 바뀌지 않습니다."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addLayout(body)

    # --- 입력 ---
    def set_catalogs(self, refs: list[CatalogRef], current_path: str) -> None:
        self.catalog_combo.blockSignals(True)
        self.catalog_combo.clear()
        for r in refs:
            self.catalog_combo.addItem(r.label + ("  (현재)" if r.path == current_path else ""), r.path)
        self.catalog_combo.setCurrentIndex(max(0, self.catalog_combo.findData(current_path)))
        self.catalog_combo.blockSignals(False)

    def set_in_progress(self, enrollments: list[Enrollment], grades: list[str]) -> None:
        current = [e for e in enrollments if not e.grade]
        if [e.id for e in current] == list(self._grade_combos):
            # 같은 과목들이면 위젯을 그대로 두고 (가정 성적 유지) 이름만 갱신
            for r, e in enumerate(current):
                self.grades.item(r, 0).setText(f"{e.name} ({e.taken_year}-{e.term})")
                self.grades.item(r, 1).setText(f"{e.credits:g}")
            return
        previous = {eid: c.currentText() for eid, c in self._grade_combos.items()}
        self._grade_combos = {}
        self.grades.setRowCount(0)
        self.grades.setRowCount(len(current))
        for r, e in enumerate(current):
            self.grades.setItem(r, 0, QTableWidgetItem(f"{e.name} ({e.taken_year}-{e.term})"))
            self.grades.setItem(r, 1, QTableWidgetItem(f"{e.credits:g}"))
            combo = QComboBox()
            combo.addItems([UNDECIDED, *grades, NOT_COUNTED])
            if e.id in previous:
                combo.setCurrentText(previous[e.id])
            combo.currentIndexChanged.connect(self.changed)
            self.grades.setCellWidget(r, 2, combo)
            self._grade_combos[e.id] = combo
        self.no_current.setVisible(not current)
        self.grades.setVisible(bool(current))

    @property
    def catalog_path(self) -> str:
        return self.catalog_combo.currentData() or ""

    def overrides(self) -> tuple[dict[int, str | None], set[int]]:
        """(가정 성적, 결과에서 뺄 수강중 과목 id)."""
        grades, excluded = {}, set()
        for eid, combo in self._grade_combos.items():
            text = combo.currentText()
            if text == NOT_COUNTED:
                excluded.add(eid)
            else:
                grades[eid] = None if text == UNDECIDED else text
        return grades, excluded

    # --- 결과 ---
    def show_result(self, now: Scenario, then: Scenario) -> None:
        def prog(p):
            return f"{p.earned:g} / {p.required:g}"

        def gpa(s):
            return "-" if s.gpa.gpa is None else f"{s.gpa.gpa:.2f}"

        rows = [
            ("졸업학점", prog(now.report.total), prog(then.report.total)),
            ("전공학점", prog(now.report.major), prog(then.report.major)),
            ("교양필수", prog(now.report.general_required), prog(then.report.general_required)),
            ("미이수 전공필수", f"{len(now.report.missing_major_required)}과목", f"{len(then.report.missing_major_required)}과목"),
            ("누적 평점", gpa(now), gpa(then)),
            ("학점·과목 요건", "충족" if now.met else "미충족", "충족" if then.met else "미충족"),
        ]
        self.result.setRowCount(len(rows))
        for r, (name, a, b) in enumerate(rows):
            items = [QTableWidgetItem(name), QTableWidgetItem(a), QTableWidgetItem(b)]
            if a != b:
                items[2].setForeground(QColor("#1a56db"))
            for c, it in enumerate(items):
                self.result.setItem(r, c, it)

        if then.met:
            self.verdict.setText("✅ 이 가정대로라면 학점·과목 요건을 모두 채웁니다 (졸업인증제 별도).")
        else:
            missing = []
            for p in (then.report.total, then.report.major, then.report.general_required):
                if not p.satisfied:
                    missing.append(f"{p.label} {p.remaining:g}학점")
            if then.report.missing_major_required:
                missing.append(f"전공필수 {len(then.report.missing_major_required)}과목")
            self.verdict.setText("❌ 아직 부족: " + ", ".join(missing))
