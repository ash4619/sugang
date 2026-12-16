"""수강내역 탭: 과목 목록 + 추가/수정/삭제."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from sugang.models import Enrollment
from sugang.services import EnrollmentService
from sugang.ui.dialogs.enrollment_dialog import EnrollmentDialog

COLUMNS = ["연도", "학기", "과목코드", "과목명", "이수구분", "학점", "성적"]


class EnrollmentTab(QWidget):
    changed = Signal()

    def __init__(self, service: EnrollmentService, parent=None):
        super().__init__(parent)
        self.service = service
        self._rows: list[Enrollment] = []

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setSortingEnabled(True)
        self.table.doubleClicked.connect(self.edit_selected)

        add_btn = QPushButton("추가")
        edit_btn = QPushButton("수정")
        del_btn = QPushButton("삭제")
        add_btn.clicked.connect(self.add)
        edit_btn.clicked.connect(self.edit_selected)
        del_btn.clicked.connect(self.delete_selected)
        self.summary = QLabel()

        buttons = QHBoxLayout()
        buttons.addWidget(add_btn)
        buttons.addWidget(edit_btn)
        buttons.addWidget(del_btn)
        buttons.addStretch()
        buttons.addWidget(self.summary)

        layout = QVBoxLayout(self)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

    def refresh(self) -> None:
        self._rows = self.service.list()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(self._rows))
        for r, e in enumerate(self._rows):
            values = [e.taken_year, e.term, e.code, e.name, e.category, e.credits, e.grade or "수강중"]
            for c, v in enumerate(values):
                item = QTableWidgetItem()
                if isinstance(v, (int, float)):
                    item.setData(Qt.ItemDataRole.DisplayRole, v if isinstance(v, int) else float(f"{v:g}"))
                else:
                    item.setText(str(v))
                item.setData(Qt.ItemDataRole.UserRole, e.id)
                self.table.setItem(r, c, item)
        self.table.setSortingEnabled(True)
        self.summary.setText(f"총 {len(self._rows)}건")

    def _selected(self) -> Enrollment | None:
        items = self.table.selectedItems()
        if not items:
            return None
        eid = items[0].data(Qt.ItemDataRole.UserRole)
        return next((e for e in self._rows if e.id == eid), None)

    def add(self) -> None:
        dlg = EnrollmentDialog(self.service.catalog, parent=self)
        if dlg.exec():
            self._save(dlg.enrollment(), self.service.add)

    def edit_selected(self) -> None:
        e = self._selected()
        if e is None:
            QMessageBox.information(self, "수정", "수정할 과목을 선택하세요.")
            return
        dlg = EnrollmentDialog(self.service.catalog, e, parent=self)
        if dlg.exec():
            self._save(dlg.enrollment(), self.service.update)

    def delete_selected(self) -> None:
        e = self._selected()
        if e is None:
            QMessageBox.information(self, "삭제", "삭제할 과목을 선택하세요.")
            return
        answer = QMessageBox.question(self, "삭제", f"'{e.name}' ({e.taken_year}-{e.term}) 기록을 삭제할까요?")
        if answer == QMessageBox.StandardButton.Yes:
            self.service.delete(e.id)
            self.changed.emit()

    def _save(self, e: Enrollment, action) -> None:
        try:
            action(e)
        except ValueError as err:
            QMessageBox.warning(self, "저장 실패", str(err))
            return
        self.changed.emit()
