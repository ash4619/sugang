"""수강과목 관리 프로그램 (대구가톨릭대학교 컴퓨터공학전공 기준)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    from sugang.repository import DEFAULT_DATA_DIR, DEFAULT_DB, DEFAULT_YEAR, Store, load_catalog

    parser = argparse.ArgumentParser(prog="sugang", description="수강과목 관리 프로그램")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="학과 데이터 폴더")
    parser.add_argument("--year", default=DEFAULT_YEAR, help="교육과정 연도 (학번), 예: 2026")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="수강내역 저장 파일 (SQLite)")
    args = parser.parse_args(argv)

    from PySide6.QtWidgets import QApplication

    from sugang.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv[:1])
    store = Store(args.db)
    window = MainWindow(load_catalog(args.data_dir, args.year), store)
    window.show()
    code = app.exec()
    store.close()
    return code
