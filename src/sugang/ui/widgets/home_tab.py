"""홈 대시보드: 졸업요건(Track) · 학기 계획(Plan) · 다음 학기(Next) 카드."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from sugang.models import PlannedCourse, Term
from sugang.services.graduation import GraduationReport, Progress
from sugang.services.planner import PlanOutlook, term_label
from sugang.services.recommend import Recommendation


def _card(title: str) -> tuple[QGroupBox, QVBoxLayout]:
    box = QGroupBox(title)
    box.setStyleSheet("QGroupBox { font-weight: bold; font-size: 14px; }")
    layout = QVBoxLayout(box)
    return box, layout


def _big(text: str = "") -> QLabel:
    label = QLabel(text)
    label.setStyleSheet("font-size: 20px; font-weight: bold;")
    return label


class HomeTab(QWidget):
    open_tab = Signal(str)  # "graduation" | "planner" | "recommend" | "whatif"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.header = QLabel()
        self.header.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.sub = QLabel()
        self.sub.setStyleSheet("color: gray;")

        # Track
        track, tl = _card("① 졸업요건")
        self.track_status = _big()
        grid = QGridLayout()
        self._bars: dict[str, tuple[QLabel, QProgressBar]] = {}
        for row, key in enumerate(["total", "major", "general_required"]):
            name, bar = QLabel(), QProgressBar()
            grid.addWidget(name, row, 0)
            grid.addWidget(bar, row, 1)
            self._bars[key] = (name, bar)
        self.track_detail = QLabel()
        self.track_detail.setWordWrap(True)
        tl.addWidget(self.track_status)
        tl.addLayout(grid)
        tl.addWidget(self.track_detail)
        tl.addStretch()
        tl.addWidget(self._link("졸업요건 자세히 →", "graduation"))

        # Plan
        plan, pl = _card("② 졸업까지 계획")
        self.plan_big = _big()
        self.plan_detail = QLabel()
        self.plan_detail.setWordWrap(True)
        pl.addWidget(self.plan_big)
        pl.addWidget(self.plan_detail)
        pl.addStretch()
        pl.addWidget(self._link("학기 계획 열기 →", "planner"))
        pl.addWidget(self._link("What-If로 가정해 보기 →", "whatif"))

        # Next
        nxt, nl = _card("③ 다음 학기")
        self.next_title = _big()
        self.next_list = QListWidget()
        self.next_hint = QLabel()
        self.next_hint.setStyleSheet("color: gray;")
        self.next_hint.setWordWrap(True)
        nl.addWidget(self.next_title)
        nl.addWidget(self.next_list)
        nl.addWidget(self.next_hint)
        nl.addWidget(self._link("수강 추천 보기 →", "recommend"))

        cards = QHBoxLayout()
        for c in (track, plan, nxt):
            cards.addWidget(c, stretch=1)

        self.notes = QLabel()
        self.notes.setWordWrap(True)
        self.notes.setStyleSheet("color: gray;")

        layout = QVBoxLayout(self)
        layout.addWidget(self.header)
        layout.addWidget(self.sub)
        layout.addLayout(cards, stretch=1)
        layout.addWidget(self.notes)

    def _link(self, text: str, target: str) -> QPushButton:
        b = QPushButton(text)
        b.setFlat(True)
        b.setStyleSheet("text-align: left; color: #1a56db;")
        b.clicked.connect(lambda: self.open_tab.emit(target))
        return b

    def _set_bar(self, key: str, p: Progress) -> None:
        name, bar = self._bars[key]
        name.setText(f"{'✅' if p.satisfied else '⬜'} {p.label}")
        bar.setRange(0, int(p.required))
        bar.setValue(int(min(p.earned, p.required)))
        bar.setFormat(f"{p.earned:g}/{p.required:g}")

    def show_dashboard(
        self,
        label: str,
        entry_year: int | None,
        report: GraduationReport,
        plan: PlanOutlook,
        next_term: Term,
        next_grade: int,
        next_plans: list[PlannedCourse],
        recs: list[Recommendation],
    ) -> None:
        self.header.setText(label)
        self.sub.setText(f"{entry_year}학번 · 다음 학기 {next_grade}학년" if entry_year else "학번 미설정 — 메뉴 [설정 > 학과·학번 변경]")

        # Track
        self.track_status.setText("졸업요건 충족 🎓" if report.satisfied else f"남은 학점 {report.total.remaining:g}")
        self._set_bar("total", report.total)
        self._set_bar("major", report.major)
        self._set_bar("general_required", report.general_required)
        cert_done = sum(report.certification.values())
        lines = [f"미이수 전공필수 {len(report.missing_major_required)}과목"]
        if report.in_progress_major_required:
            lines.append(f"수강중 전공필수 {len(report.in_progress_major_required)}과목")
        lines.append(f"졸업인증제 {cert_done}/{len(report.certification)}")
        self.track_detail.setText(" · ".join(lines))

        # Plan
        if plan.already_met:
            self.plan_big.setText("수강중 과목까지 이수하면 충족")
            self.plan_detail.setText("졸업인증제만 확인하세요.")
        elif plan.graduation_term:
            left = plan.terms_left(next_term)
            self.plan_big.setText(f"예상 졸업 {term_label(plan.graduation_term)}")
            self.plan_detail.setText(
                f"남은 {left}학기 · 계획 {sum(len(ps) for _, ps in plan.terms)}과목 {plan.planned_credits:g}학점"
            )
        elif plan.terms:
            self.plan_big.setText("계획이 아직 부족합니다")
            self.plan_detail.setText("\n".join(plan.shortfalls[:4]))
        else:
            self.plan_big.setText("아직 계획이 없습니다")
            self.plan_detail.setText("학기 계획 탭에서 [자동 계획 생성]을 눌러 졸업까지의 계획을 만들어 보세요.")

        # Next
        self.next_title.setText(term_label(next_term))
        self.next_list.clear()
        if next_plans:
            for p in next_plans:
                self.next_list.addItem(f"{p.name} · {p.category} {p.credits:g}학점")
            self.next_hint.setText(f"계획한 {len(next_plans)}과목 · {sum(p.credits for p in next_plans):g}학점")
        else:
            for r in [r for r in recs if not r.blocked][:6]:
                self.next_list.addItem(f"{r.course.name} · {r.course.category} {r.course.credits:g}학점")
            self.next_hint.setText("이 학기 계획이 없어 추천 과목을 보여줍니다.")

        self.notes.setText("\n".join(f"※ {n}" for n in report.notes))
