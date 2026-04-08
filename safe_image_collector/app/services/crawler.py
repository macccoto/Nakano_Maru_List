from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from app.models import ImageRecord
from app.services.extractor import extract_image_candidates
from app.services.fetcher import SafeFetcher
from app.storage import Storage


class CrawlService:
    def __init__(self, storage: Storage, data_dir: Path) -> None:
        self.storage = storage
        self.data_dir = data_dir
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self, log: callable) -> int:
        self._stop_requested = False
        settings = self.storage.get_settings()
        fetcher = SafeFetcher(
            user_agent=settings.user_agent,
            interval_seconds=settings.request_interval_seconds,
        )
        total_saved = 0
        processed_pages = 0
        sources = [s for s in self.storage.list_sources() if s.enabled]

        for source in sources:
            if self._stop_requested:
                log("停止要求を受信したため処理を中断しました。")
                break
            if processed_pages >= settings.max_pages_per_run:
                log("max_pages_per_run に達したため停止します。")
                break

            page_url = source.url
            log(f"ページ処理開始: {page_url}")
            if not fetcher.allowed_by_robots(page_url):
                log(f"robots.txt で不許可のためスキップ: {page_url}")
                continue

            try:
                result = fetcher.get_html(page_url)
            except Exception as exc:
                log(f"ページ取得失敗: {page_url} ({exc})")
                continue

            if "text/html" not in result.content_type.lower():
                log(f"HTMLではないためスキップ: {page_url} ({result.content_type})")
                continue

            title, image_urls = extract_image_candidates(result.text, result.url)
            processed_pages += 1
            log(f"画像候補: {len(image_urls)} 件")

            for image_url in image_urls:
                if self._stop_requested:
                    break
                if total_saved >= settings.max_images_per_run:
                    log("max_images_per_run に達したため停止します。")
                    break
                if self.storage.has_image_url(image_url):
                    continue

                domain = urlparse(image_url).netloc.lower()
                mime_type, _ = fetcher.head_image(image_url)
                if mime_type and not mime_type.startswith("image/"):
                    continue

                local_path = None
                hash_value = None
                if domain in settings.allowed_download_domains:
                    domain_dir = self.data_dir / "downloads" / domain
                    local_path, hash_value = fetcher.download_image(image_url, domain_dir)
                    if hash_value and self.storage.has_image_hash(hash_value):
                        continue

                record = ImageRecord(
                    id=None,
                    page_url=result.url,
                    image_url=image_url,
                    page_title=title,
                    domain=domain,
                    fetched_at=datetime.now(timezone.utc),
                    mime_type=mime_type or None,
                    hash=hash_value,
                    local_path=local_path,
                    notes="",
                )
                self.storage.save_image_record(record)
                total_saved += 1

            if total_saved >= settings.max_images_per_run:
                break

        log(f"実行完了: 追加 {total_saved} 件")
        return total_saved
