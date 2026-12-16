"""수강계획 도우미 (대구가톨릭대학교)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    from sugang.repository import DEFAULT_DB, Store, discover_catalogs, load_catalog_ref

    parser = argparse.ArgumentParser(prog="sugang", description="수강계획 도우미")
    parser.add_argument("--catalog", help="교육과정 데이터 (data/ 기준 경로), 예: dcu/computer_engineering/2026")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="수강내역 저장 파일 (SQLite)")
    args = parser.parse_args(argv)

    from PySide6.QtWidgets import QApplication, QMessageBox

    from sugang.ui.dialogs.onboarding_dialog import OnboardingDialog
    from sugang.ui.main_window import SETTING_CATALOG, SETTING_ENTRY_YEAR, MainWindow

    app = QApplication.instance() or QApplication(sys.argv[:1])
    store = Store(args.db)
    refs = discover_catalogs()
    if not refs:
        QMessageBox.critical(None, "수강계획 도우미", "data/ 폴더에 교육과정 데이터가 없습니다.")
        return 1

    path = args.catalog or store.get_setting(SETTING_CATALOG)
    if not path or path not in {r.path for r in refs}:
        dlg = OnboardingDialog(refs)
        if not dlg.exec():
            return 0
        ref, entry = dlg.selected()
        if ref is None:
            return 1
        path = ref.path
        store.set_setting(SETTING_CATALOG, path)
        store.set_setting(SETTING_ENTRY_YEAR, str(entry))

    window = MainWindow(load_catalog_ref(path), store, path)
    window.show()
    code = app.exec()
    store.close()
    return code
