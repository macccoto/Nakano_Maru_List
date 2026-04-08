from datetime import datetime, timezone
from pathlib import Path

from app.models import ImageRecord, Source
from app.storage import Storage


def test_storage_round_trip(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    storage = Storage(db_path)

    storage.add_source(
        Source(id=None, name="test", url="https://example.com", source_type="public_page")
    )
    sources = storage.list_sources()
    assert len(sources) == 1
    assert sources[0].url == "https://example.com"

    record = ImageRecord(
        id=None,
        page_url="https://example.com",
        image_url="https://example.com/a.jpg",
        page_title="example",
        domain="example.com",
        fetched_at=datetime.now(timezone.utc),
        mime_type="image/jpeg",
        hash="abc",
    )
    storage.save_image_record(record)
    images = storage.list_images()
    assert len(images) == 1
    assert images[0].image_url == record.image_url
    assert storage.has_image_url(record.image_url) is True
    assert storage.has_image_hash("abc") is True
