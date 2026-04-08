from app.services.extractor import extract_image_candidates


def test_extract_image_candidates_basic() -> None:
    html = """
    <html>
      <head>
        <title>Sample</title>
        <meta property="og:image" content="/ogp.jpg">
        <script type="application/ld+json">
          {"image": ["https://cdn.example.com/1.jpg", "/ld2.png"]}
        </script>
      </head>
      <body>
        <img src="/a.jpg" srcset="/b.jpg 1x, /c.jpg 2x">
      </body>
    </html>
    """
    title, urls = extract_image_candidates(html, "https://example.com/base/page")
    assert title == "Sample"
    assert "https://example.com/a.jpg" in urls
    assert "https://example.com/b.jpg" in urls
    assert "https://example.com/c.jpg" in urls
    assert "https://example.com/ogp.jpg" in urls
    assert "https://cdn.example.com/1.jpg" in urls
    assert "https://example.com/ld2.png" in urls
