"""학기 계획 탭: 졸업까지 학기별 계획 + 예상 졸업 학기."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sugang.models import PlannedCourse, Term
from sugang.services.planner import PlanOutlook, term_label

ID_ROLE = Qt.ItemDataRole.UserRole


class PlannerTab(QWidget):
    generate_requested = Signal(float)  # 학기당 최대 학점
    clear_auto_requested = Signal()
    add_requested = Signal(object)  # 기본 학기 (Term | None)
    edit_requested = Signal(object)  # PlannedCourse
    delete_requested = Signal(object)  # PlannedCourse
    complete_requested = Signal(object)  # PlannedCourse → 수강내역으로

    def __init__(self, parent=None):
        super().__init__(parent)
        self._plans: dict[int, PlannedCourse] = {}

        self.summary = QLabel()
        self.summary.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.detail = QLabel()
        self.detail.setWordWrap(True)

        self.max_spin = QSpinBox()
        self.max_spin.setRange(9, 22)
        self.max_spin.setValue(18)
        self.max_spin.setSuffix("학점")
        gen = QPushButton("자동 계획 생성")
        gen.setToolTip("직접 넣은 계획은 두고, 남은 졸업요건을 학기별로 채웁니다 (기존 자동 항목은 다시 만듭니다)")
        gen.clicked.connect(lambda: self.generate_requested.emit(float(self.max_spin.value())))
        clear = QPushButton("자동 항목 지우기")
        clear.clicked.connect(self.clear_auto_requested)
        add = QPushButton("과목 추가")
        add.clicked.connect(lambda: self.add_requested.emit(self._selected_term()))
        edit = QPushButton("수정")
        edit.clicked.connect(self._edit)
        delete = QPushButton("삭제")
        delete.clicked.connect(self._delete)
        done = QPushButton("수강내역으로 옮기기")
        done.setToolTip("이번 학기에 실제로 수강하게 된 과목을 수강내역(수강중)으로 옮깁니다")
        done.clicked.connect(self._complete)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("학기당 최대"))
        controls.addWidget(self.max_spin)
        controls.addWidget(gen)
        controls.addWidget(clear)
        controls.addStretch()
        for b in (add, edit, delete, done):
            controls.addWidget(b)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(["학기 / 과목", "과목코드", "이수구분", "학점", "구분"])
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.itemDoubleClicked.connect(lambda *_: self._edit())

        note = QLabel(
            "자동 계획은 교육과정의 학년·개설학기와 (추정) 선수과목을 따릅니다. '자유선택'은 교양선택·일반선택 등 "
            "아무 과목으로 채울 자리입니다. 직접 추가·수정한 항목은 자동 계획을 다시 만들어도 유지됩니다."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: gray;")

        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(self.detail)
        layout.addLayout(controls)
        layout.addWidget(self.tree)
        layout.addWidget(note)

    def show_plan(self, o: PlanOutlook, start: Term) -> None:
        self._plans = {p.id: p for _, ps in o.terms for p in ps}
        if o.already_met:
            self.summary.setText("수강중 과목까지 이수하면 학점·과목 요건을 모두 채웁니다 🎓")
            self.detail.setText("졸업인증제만 확인하세요.")
        elif o.graduation_term:
            self.summary.setText(f"예상 졸업: {term_label(o.graduation_term)}  (남은 {o.terms_left(start)}학기)")
            self.detail.setText(f"계획 {len(self._plans)}과목 · {o.planned_credits:g}학점 · 학점은 계획대로 모두 이수했을 때 기준")
        else:
            self.summary.setText("이 계획으로는 졸업요건을 다 채우지 못합니다" if o.terms else "아직 계획이 없습니다")
            self.detail.setText(" / ".join(o.shortfalls) if o.terms else "[자동 계획 생성]으로 시작해 보세요.")

        bold = QFont()
        bold.setBold(True)
        self.tree.clear()
        for t, ps in o.terms:
            head = QTreeWidgetItem([f"{term_label(t)}", "", "", f"{sum(p.credits for p in ps):g}", ""])
            head.setFont(0, bold)
            head.setData(0, ID_ROLE, ("term", t))
            if t == o.graduation_term:
                head.setText(4, "🎓 예상 졸업")
            for p in ps:
                child = QTreeWidgetItem([p.name, p.code, p.category, f"{p.credits:g}", "자동" if p.auto else "직접"])
                child.setData(0, ID_ROLE, ("plan", p.id))
                if p.auto and not p.code:
                    for col in range(5):
                        child.setForeground(col, QColor("gray"))
                head.addChild(child)
            self.tree.addTopLevelItem(head)
        self.tree.expandAll()
        for col in range(1, 5):
            self.tree.resizeColumnToContents(col)

    def _selected(self) -> PlannedCourse | None:
        item = self.tree.currentItem()
        data = item.data(0, ID_ROLE) if item else None
        return self._plans.get(data[1]) if data and data[0] == "plan" else None

    def _selected_term(self) -> Term | None:
        item = self.tree.currentItem()
        data = item.data(0, ID_ROLE) if item else None
        if not data:
            return None
        if data[0] == "term":
            return data[1]
        p = self._plans.get(data[1])
        return p.term_key if p else None

    def _need(self) -> PlannedCourse | None:
        p = self._selected()
        if p is None:
            QMessageBox.information(self, "학기 계획", "과목을 선택하세요.")
        return p

    def _edit(self) -> None:
        if p := self._need():
            self.edit_requested.emit(p)

    def _delete(self) -> None:
        if p := self._need():
            self.delete_requested.emit(p)

    def _complete(self) -> None:
        if p := self._need():
            self.complete_requested.emit(p)
