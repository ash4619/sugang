"""졸업요건 탭: 학점 진행률, 교양필수, 미이수 전공필수, 졸업인증제."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from sugang.services.graduation import CERT_KEYS, GraduationReport, Progress

OK, NO, ING = "✅", "❌", "⏳"


class GraduationTab(QWidget):
    certification_changed = Signal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.status = QLabel()
        self.status.setStyleSheet("font-size: 16px; font-weight: bold;")

        credits_box = QGroupBox("학점")
        self.credit_grid = QGridLayout(credits_box)
        self._bars: dict[str, tuple[QProgressBar, QLabel, QLabel]] = {}
        for row, key in enumerate(["total", "major", "general_required"]):
            name = QLabel()
            bar = QProgressBar()
            detail = QLabel()
            self.credit_grid.addWidget(name, row, 0)
            self.credit_grid.addWidget(bar, row, 1)
            self.credit_grid.addWidget(detail, row, 2)
            self._bars[key] = (bar, detail, name)

        ge_box = QGroupBox("교양필수 항목")
        self.ge_list = QListWidget()
        QVBoxLayout(ge_box).addWidget(self.ge_list)

        major_box = QGroupBox("전공필수 미이수 과목")
        self.major_list = QListWidget()
        QVBoxLayout(major_box).addWidget(self.major_list)

        cert_box = QGroupBox("졸업인증제 (직접 체크)")
        cert_layout = QVBoxLayout(cert_box)
        self.cert_checks: dict[str, QCheckBox] = {}
        for key, label in CERT_KEYS.items():
            cb = QCheckBox(label)
            cb.toggled.connect(lambda checked, k=key: self.certification_changed.emit(k, checked))
            cert_layout.addWidget(cb)
            self.cert_checks[key] = cb

        self.notes = QLabel()
        self.notes.setWordWrap(True)
        self.notes.setStyleSheet("color: gray;")

        lists = QHBoxLayout()
        lists.addWidget(ge_box)
        lists.addWidget(major_box)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.addWidget(self.status)
        layout.addWidget(credits_box)
        layout.addLayout(lists, stretch=1)
        layout.addWidget(cert_box)
        layout.addWidget(self.notes)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        QVBoxLayout(self).addWidget(scroll)

    def _set_progress(self, key: str, p: Progress) -> None:
        bar, detail, name = self._bars[key]
        name.setText(f"{OK if p.satisfied else NO} {p.label}")
        bar.setRange(0, int(p.required))
        bar.setValue(int(min(p.earned, p.required)))
        bar.setFormat(f"{p.earned:g} / {p.required:g}")
        extra = f" · 수강중 {p.in_progress:g}" if p.in_progress else ""
        detail.setText(f"남은 학점 {p.remaining:g}{extra}")

    def show_report(self, r: GraduationReport) -> None:
        self.status.setText("🎓 졸업요건을 모두 충족했습니다" if r.satisfied else "졸업요건 미충족 항목이 있습니다")
        self._set_progress("total", r.total)
        self._set_progress("major", r.major)
        self._set_progress("general_required", r.general_required)

        self.ge_list.clear()
        for i in r.ge_items:
            mark = OK if i.satisfied else (ING if i.in_progress else NO)
            req = i.requirement
            self.ge_list.addItem(f"{mark} {req.area} · {req.name}  ({i.earned:g}/{req.credits:g})")

        self.major_list.clear()
        for c in r.in_progress_major_required:
            self.major_list.addItem(f"{ING} [{c.code}] {c.name} ({c.year}학년, 수강중)")
        for c in r.missing_major_required:
            self.major_list.addItem(f"{NO} [{c.code}] {c.name} ({c.year}학년 {'/'.join(c.semesters)}학기)")
        if not r.missing_major_required and not r.in_progress_major_required:
            self.major_list.addItem(f"{OK} 전공필수를 모두 이수했습니다")

        for key, cb in self.cert_checks.items():
            cb.blockSignals(True)
            cb.setChecked(r.certification.get(key, False))
            cb.blockSignals(False)

        self.notes.setText("\n".join(f"※ {n}" for n in r.notes))
