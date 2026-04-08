from __future__ import annotations

import csv
import json
import threading
from dataclasses import asdict
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.models import Source
from app.services.crawler import CrawlService
from app.storage import Storage


class AddSourceDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("URL追加")
        self.name_edit = QLineEdit()
        self.url_edit = QLineEdit()
        self.type_edit = QLineEdit("public_page")
        layout = QFormLayout()
        layout.addRow("名前", self.name_edit)
        layout.addRow("URL", self.url_edit)
        layout.addRow("種別", self.type_edit)
        ok_button = QPushButton("追加")
        ok_button.clicked.connect(self.accept)
        layout.addRow(ok_button)
        self.setLayout(layout)


class MainWindow(QMainWindow):
    log_signal = Signal(str)
    refresh_signal = Signal()

    def __init__(self, storage: Storage, crawl_service: CrawlService, data_dir: Path) -> None:
        super().__init__()
        self.storage = storage
        self.crawl_service = crawl_service
        self.data_dir = data_dir
        self.worker_thread: threading.Thread | None = None
        self.setWindowTitle("Nakanoまる 安全画像コレクタ (MVP)")
        self.resize(1250, 760)
        self.log_signal.connect(self._append_log)
        self.refresh_signal.connect(self.refresh_all)
        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout()
        buttons = QHBoxLayout()

        add_source_btn = QPushButton("URL追加")
        add_source_btn.clicked.connect(self.add_source)
        run_btn = QPushButton("実行")
        run_btn.clicked.connect(self.start_crawl)
        stop_btn = QPushButton("停止")
        stop_btn.clicked.connect(self.stop_crawl)
        export_csv_btn = QPushButton("CSVエクスポート")
        export_csv_btn.clicked.connect(lambda: self.export_records("csv"))
        export_json_btn = QPushButton("JSONエクスポート")
        export_json_btn.clicked.connect(lambda: self.export_records("json"))
        buttons.addWidget(add_source_btn)
        buttons.addWidget(run_btn)
        buttons.addWidget(stop_btn)
        buttons.addWidget(export_csv_btn)
        buttons.addWidget(export_json_btn)
        buttons.addStretch(1)

        settings_row = QHBoxLayout()
        self.allowed_domains_edit = QLineEdit()
        self.allowed_domains_edit.setPlaceholderText("example.com, images.example.org")
        save_domains_btn = QPushButton("ドメイン許可を保存")
        save_domains_btn.clicked.connect(self.save_allowed_domains)
        settings_row.addWidget(QLabel("画像保存を許可するドメイン"))
        settings_row.addWidget(self.allowed_domains_edit, 1)
        settings_row.addWidget(save_domains_btn)

        body = QGridLayout()
        self.source_table = QTableWidget(0, 4)
        self.source_table.setHorizontalHeaderLabels(["ID", "名前", "URL", "種別"])
        self.source_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.image_table = QTableWidget(0, 6)
        self.image_table.setHorizontalHeaderLabels(
            ["ID", "ページタイトル", "画像URL", "ドメイン", "取得日時", "保存パス"]
        )
        self.image_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.image_table.itemSelectionChanged.connect(self.show_preview)

        self.preview_label = QLabel("プレビューなし")
        self.preview_label.setMinimumSize(360, 220)
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("border: 1px solid #bbb;")
        self.source_info_label = QLabel("出典: -")
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)

        body.addWidget(QLabel("ソース一覧"), 0, 0)
        body.addWidget(QLabel("画像一覧"), 0, 1)
        body.addWidget(self.source_table, 1, 0)
        body.addWidget(self.image_table, 1, 1)
        body.addWidget(self.preview_label, 2, 0)
        body.addWidget(self.source_info_label, 3, 0)
        body.addWidget(QLabel("ログ"), 2, 1)
        body.addWidget(self.log_area, 3, 1)

        root.addLayout(buttons)
        root.addLayout(settings_row)
        root.addLayout(body)
        central.setLayout(root)
        self.setCentralWidget(central)

    def add_source(self) -> None:
        dialog = AddSourceDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        name = dialog.name_edit.text().strip()
        url = dialog.url_edit.text().strip()
        source_type = dialog.type_edit.text().strip() or "public_page"
        if not name or not url:
            QMessageBox.warning(self, "入力不足", "名前とURLを入力してください。")
            return
        if not url.lower().startswith(("http://", "https://")):
            QMessageBox.warning(self, "URLエラー", "http(s) URLを入力してください。")
            return
        self.storage.add_source(
            Source(id=None, name=name, url=url, source_type=source_type, enabled=True)
        )
        self.refresh_sources()
        self._append_log(f"ソース追加: {name} / {url}")

    def refresh_sources(self) -> None:
        rows = self.storage.list_sources()
        self.source_table.setRowCount(len(rows))
        for idx, row in enumerate(rows):
            self.source_table.setItem(idx, 0, QTableWidgetItem(str(row.id)))
            self.source_table.setItem(idx, 1, QTableWidgetItem(row.name))
            self.source_table.setItem(idx, 2, QTableWidgetItem(row.url))
            self.source_table.setItem(idx, 3, QTableWidgetItem(row.source_type))

    def refresh_images(self) -> None:
        rows = self.storage.list_images()
        self.image_table.setRowCount(len(rows))
        for idx, row in enumerate(rows):
            self.image_table.setItem(idx, 0, QTableWidgetItem(str(row.id)))
            self.image_table.setItem(idx, 1, QTableWidgetItem(row.page_title))
            self.image_table.setItem(idx, 2, QTableWidgetItem(row.image_url))
            self.image_table.setItem(idx, 3, QTableWidgetItem(row.domain))
            self.image_table.setItem(idx, 4, QTableWidgetItem(row.fetched_at.isoformat()))
            self.image_table.setItem(idx, 5, QTableWidgetItem(row.local_path or ""))

    def refresh_all(self) -> None:
        self.refresh_sources()
        self.refresh_images()
        settings = self.storage.get_settings()
        self.allowed_domains_edit.setText(", ".join(settings.allowed_download_domains))

    def start_crawl(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            self._append_log("すでに実行中です。")
            return

        def worker() -> None:
            self.crawl_service.run(log=self.log_signal.emit)
            self.refresh_signal.emit()

        self.worker_thread = threading.Thread(target=worker, daemon=True)
        self.worker_thread.start()
        self._append_log("クロール開始")

    def stop_crawl(self) -> None:
        self.crawl_service.stop()
        self._append_log("停止要求を送信")

    def save_allowed_domains(self) -> None:
        raw = self.allowed_domains_edit.text().strip()
        settings = self.storage.get_settings()
        domains = [d.strip().lower() for d in raw.split(",") if d.strip()]
        settings.allowed_download_domains = sorted(set(domains))
        self.storage.save_settings(settings)
        self._append_log("ドメイン許可設定を保存")

    def show_preview(self) -> None:
        selected = self.image_table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        image_url = self.image_table.item(row, 2).text()
        local_path = self.image_table.item(row, 5).text()
        page_title = self.image_table.item(row, 1).text()
        domain = self.image_table.item(row, 3).text()
        self.source_info_label.setText(f"出典: {page_title} | {domain} | {image_url}")
        if local_path and Path(local_path).exists():
            pix = QPixmap(local_path)
            if not pix.isNull():
                self.preview_label.setPixmap(
                    pix.scaled(
                        self.preview_label.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return
        self.preview_label.setText("ローカル保存画像なし（URLのみ収集）")

    def export_records(self, fmt: str) -> None:
        records = self.storage.list_images()
        if not records:
            QMessageBox.information(self, "情報", "エクスポート対象データがありません。")
            return
        if fmt == "csv":
            file_path, _ = QFileDialog.getSaveFileName(self, "CSV保存", "", "CSV Files (*.csv)")
            if not file_path:
                return
            with open(file_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(asdict(records[0]).keys()))
                writer.writeheader()
                for r in records:
                    writer.writerow(asdict(r))
        else:
            file_path, _ = QFileDialog.getSaveFileName(self, "JSON保存", "", "JSON Files (*.json)")
            if not file_path:
                return
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(
                    [asdict(r) for r in records], f, ensure_ascii=False, indent=2, default=str
                )
        self._append_log(f"{fmt.upper()} エクスポート完了")

    def _append_log(self, message: str) -> None:
        self.log_area.append(message)
