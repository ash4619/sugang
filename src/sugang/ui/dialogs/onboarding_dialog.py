"""첫 실행: 학과(전공)와 학번 선택."""

from __future__ import annotations

from datetime import date

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
)

from sugang.models import CatalogRef
from sugang.repository import catalog_for_entry_year


class OnboardingDialog(QDialog):
    def __init__(self, refs: list[CatalogRef], current_path: str = "", entry_year: int | None = None, parent=None):
        super().__init__(parent)
        self.refs = refs
        self.setWindowTitle("학과 · 학번 선택")
        self.setMinimumWidth(440)

        title = QLabel("수강계획 도우미를 시작합니다")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        intro = QLabel("본인 학과와 학번(입학년도)을 고르면 그 교육과정 기준으로 졸업요건을 계산합니다.")
        intro.setWordWrap(True)

        self.dept_combo = QComboBox()
        seen = {}
        for r in refs:
            seen.setdefault(r.dept_path, f"{r.university} {r.major}")
        for path, label in seen.items():
            self.dept_combo.addItem(label, path)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2000, date.today().year + 1)
        self.year_spin.setValue(entry_year or date.today().year)
        self.year_spin.setSuffix("학번")
        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.setStyleSheet("color: #b35c00;")
        more = QLabel("목록에 학과가 없나요? data/ 폴더에 학과 데이터를 추가하면 여기에 나타납니다.")
        more.setStyleSheet("color: gray;")
        more.setWordWrap(True)

        if current_path:
            idx = self.dept_combo.findData(current_path.rsplit("/", 1)[0])
            self.dept_combo.setCurrentIndex(max(idx, 0))
        self.dept_combo.currentIndexChanged.connect(self._update_notice)
        self.year_spin.valueChanged.connect(self._update_notice)

        form = QFormLayout()
        form.addRow("학과(전공)", self.dept_combo)
        form.addRow("입학년도", self.year_spin)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(intro)
        layout.addLayout(form)
        layout.addWidget(self.notice)
        layout.addWidget(more)
        layout.addWidget(buttons)
        self._update_notice()

    def selected(self) -> tuple[CatalogRef | None, int]:
        entry = self.year_spin.value()
        return catalog_for_entry_year(self.refs, self.dept_combo.currentData(), entry), entry

    def _update_notice(self) -> None:
        ref, entry = self.selected()
        if ref is None:
            self.notice.setText("선택할 수 있는 교육과정 데이터가 없습니다.")
        elif int(ref.year) != entry:
            self.notice.setText(
                f"⚠ {entry}학번 교육과정 데이터가 아직 없어 {ref.year}학번 기준으로 계산합니다. "
                "학번마다 졸업요건이 다를 수 있으니 학교 편람과 꼭 대조하세요."
            )
        else:
            self.notice.setText(f"✔ {ref.label} 교육과정을 사용합니다.")
