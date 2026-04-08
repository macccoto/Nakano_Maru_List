from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.services.crawler import CrawlService
from app.storage import Storage
from app.ui import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    root_dir = Path(__file__).resolve().parents[1]
    data_dir = root_dir / "data"
    storage = Storage(data_dir / "collector.db")
    crawler = CrawlService(storage=storage, data_dir=data_dir)
    win = MainWindow(storage=storage, crawl_service=crawler, data_dir=data_dir)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
