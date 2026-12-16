"""SQLite storage for the student's own enrollments and settings (kept in user_data/)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from sugang.models import Enrollment, PlannedCourse

from .catalog import PROJECT_ROOT

DEFAULT_DB = PROJECT_ROOT / "user_data" / "sugang.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    credits REAL NOT NULL,
    category TEXT NOT NULL,
    taken_year INTEGER NOT NULL,
    term TEXT NOT NULL,
    grade TEXT,
    ge_area TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    credits REAL NOT NULL,
    category TEXT NOT NULL,
    plan_year INTEGER NOT NULL,
    term TEXT NOT NULL,
    ge_area TEXT NOT NULL DEFAULT '',
    auto INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

_COLS = "code, name, credits, category, taken_year, term, grade, ge_area"


class Store:
    def __init__(self, path: Path | str = DEFAULT_DB):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path))
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)

    def close(self) -> None:
        self._db.close()

    # --- enrollments ---
    def list(self) -> list[Enrollment]:
        rows = self._db.execute(f"SELECT id, {_COLS} FROM enrollments ORDER BY taken_year, term, name")
        return [Enrollment(**dict(r)) for r in rows]

    def get(self, enrollment_id: int) -> Enrollment | None:
        r = self._db.execute(f"SELECT id, {_COLS} FROM enrollments WHERE id = ?", (enrollment_id,)).fetchone()
        return Enrollment(**dict(r)) if r else None

    def add(self, e: Enrollment) -> Enrollment:
        cur = self._db.execute(
            f"INSERT INTO enrollments ({_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", self._values(e)
        )
        self._db.commit()
        e.id = cur.lastrowid
        return e

    def update(self, e: Enrollment) -> None:
        if e.id is None:
            raise ValueError("id가 없는 수강 기록은 수정할 수 없습니다")
        self._db.execute(
            "UPDATE enrollments SET code=?, name=?, credits=?, category=?, taken_year=?, term=?, grade=?, ge_area=? "
            "WHERE id=?",
            (*self._values(e), e.id),
        )
        self._db.commit()

    def delete(self, enrollment_id: int) -> None:
        self._db.execute("DELETE FROM enrollments WHERE id = ?", (enrollment_id,))
        self._db.commit()

    @staticmethod
    def _values(e: Enrollment) -> tuple:
        return (e.code, e.name, e.credits, e.category, e.taken_year, e.term, e.grade, e.ge_area)

    # --- plans ---
    _PLAN_COLS = "code, name, credits, category, plan_year, term, ge_area, auto"

    def list_plans(self) -> list[PlannedCourse]:
        rows = self._db.execute(f"SELECT id, {self._PLAN_COLS} FROM plans ORDER BY plan_year, term, auto, name")
        return [PlannedCourse(**{**dict(r), "auto": bool(r["auto"])}) for r in rows]

    def add_plan(self, p: PlannedCourse) -> PlannedCourse:
        cur = self._db.execute(
            f"INSERT INTO plans ({self._PLAN_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", self._plan_values(p)
        )
        self._db.commit()
        p.id = cur.lastrowid
        return p

    def add_plans(self, plans: list[PlannedCourse]) -> None:
        for p in plans:
            cur = self._db.execute(
                f"INSERT INTO plans ({self._PLAN_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", self._plan_values(p)
            )
            p.id = cur.lastrowid
        self._db.commit()

    def update_plan(self, p: PlannedCourse) -> None:
        if p.id is None:
            raise ValueError("id가 없는 계획은 수정할 수 없습니다")
        self._db.execute(
            "UPDATE plans SET code=?, name=?, credits=?, category=?, plan_year=?, term=?, ge_area=?, auto=? WHERE id=?",
            (*self._plan_values(p), p.id),
        )
        self._db.commit()

    def delete_plan(self, plan_id: int) -> None:
        self._db.execute("DELETE FROM plans WHERE id = ?", (plan_id,))
        self._db.commit()

    def clear_auto_plans(self) -> None:
        self._db.execute("DELETE FROM plans WHERE auto = 1")
        self._db.commit()

    @staticmethod
    def _plan_values(p: PlannedCourse) -> tuple:
        return (p.code, p.name, p.credits, p.category, p.plan_year, p.term, p.ge_area, int(p.auto))

    # --- settings ---
    def get_setting(self, key: str, default: str = "") -> str:
        r = self._db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return r["value"] if r else default

    def set_setting(self, key: str, value: str) -> None:
        self._db.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._db.commit()
