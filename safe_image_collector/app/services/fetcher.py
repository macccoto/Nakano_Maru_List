from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests


@dataclass
class HttpResult:
    url: str
    status_code: int
    text: str
    content_type: str


class SafeFetcher:
    def __init__(
        self, user_agent: str, interval_seconds: float = 2.0, timeout_seconds: int = 12
    ) -> None:
        self.user_agent = user_agent
        self.interval_seconds = interval_seconds
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self._last_request_ts = 0.0
        self._robots_cache: dict[str, RobotFileParser] = {}

    def _wait_rate_limit(self) -> None:
        elapsed = time.time() - self._last_request_ts
        wait_sec = self.interval_seconds - elapsed
        if wait_sec > 0:
            time.sleep(wait_sec)
        self._last_request_ts = time.time()

    def allowed_by_robots(self, url: str) -> bool:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        parser = self._robots_cache.get(robots_url)
        if parser is None:
            parser = RobotFileParser()
            parser.set_url(robots_url)
            try:
                self._wait_rate_limit()
                parser.read()
            except Exception:
                # robots取得に失敗した場合は安全側で拒否する。
                return False
            self._robots_cache[robots_url] = parser
        return parser.can_fetch(self.user_agent, url)

    def get_html(self, url: str) -> HttpResult:
        self._wait_rate_limit()
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()
        return HttpResult(
            url=response.url,
            status_code=response.status_code,
            text=response.text,
            content_type=response.headers.get("Content-Type", ""),
        )

    def head_image(self, url: str) -> tuple[str, int | None]:
        self._wait_rate_limit()
        response = self.session.head(url, allow_redirects=True, timeout=self.timeout_seconds)
        if response.status_code >= 400:
            return "", None
        return response.headers.get("Content-Type", ""), int(
            response.headers.get("Content-Length", 0) or 0
        )

    def download_image(self, url: str, output_dir: Path) -> tuple[str | None, str | None]:
        try:
            self._wait_rate_limit()
            response = self.session.get(url, timeout=self.timeout_seconds)
            response.raise_for_status()
            mime_type = response.headers.get("Content-Type", "")
            ext = _guess_ext(mime_type)
            digest = hashlib.sha256(response.content).hexdigest()
            output_dir.mkdir(parents=True, exist_ok=True)
            file_path = output_dir / f"{digest}{ext}"
            if not file_path.exists():
                file_path.write_bytes(response.content)
            return str(file_path), digest
        except Exception:
            return None, None


def _guess_ext(mime_type: str) -> str:
    if "png" in mime_type:
        return ".png"
    if "webp" in mime_type:
        return ".webp"
    if "gif" in mime_type:
        return ".gif"
    return ".jpg"
