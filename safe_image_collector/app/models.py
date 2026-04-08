from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Source:
    id: Optional[int]
    name: str
    url: str
    source_type: str
    enabled: bool = True


@dataclass
class ImageRecord:
    id: Optional[int]
    page_url: str
    image_url: str
    page_title: str
    domain: str
    fetched_at: datetime
    mime_type: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    hash: Optional[str] = None
    local_path: Optional[str] = None
    notes: str = ""


@dataclass
class Settings:
    request_interval_seconds: float = 2.0
    max_pages_per_run: int = 20
    max_images_per_run: int = 200
    allowed_download_domains: list[str] = field(default_factory=list)
    user_agent: str = (
        "NakanoMaruImageCollector/1.0 (+personal-use; " "safe-crawl; contact-local-user)"
    )
