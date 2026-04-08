from __future__ import annotations

import json
from typing import Iterable
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def _normalize(url: str, base_url: str) -> str:
    return urljoin(base_url, url.strip())


def _srcset_to_urls(srcset_value: str, base_url: str) -> Iterable[str]:
    for part in srcset_value.split(","):
        cleaned = part.strip()
        if not cleaned:
            continue
        url = cleaned.split(" ")[0]
        if url:
            yield _normalize(url, base_url)


def extract_image_candidates(html: str, base_url: str) -> tuple[str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    candidates: set[str] = set()

    for img in soup.find_all("img"):
        src = img.get("src")
        if src:
            candidates.add(_normalize(src, base_url))
        srcset = img.get("srcset")
        if srcset:
            candidates.update(_srcset_to_urls(srcset, base_url))

    for tag in soup.find_all("meta"):
        prop = tag.get("property", "")
        name = tag.get("name", "")
        content = tag.get("content")
        if not content:
            continue
        if prop == "og:image" or name == "og:image":
            candidates.add(_normalize(content, base_url))

    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or ""
        if not raw.strip():
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        _collect_jsonld_images(payload, base_url, candidates)

    filtered = [url for url in sorted(candidates) if url.startswith(("http://", "https://"))]
    return title, filtered


def _collect_jsonld_images(payload: object, base_url: str, output: set[str]) -> None:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key == "image":
                if isinstance(value, str):
                    output.add(_normalize(value, base_url))
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, str):
                            output.add(_normalize(item, base_url))
            _collect_jsonld_images(value, base_url, output)
    elif isinstance(payload, list):
        for item in payload:
            _collect_jsonld_images(item, base_url, output)
