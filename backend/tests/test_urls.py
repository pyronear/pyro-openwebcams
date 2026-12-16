import pytest

from app.urls import normalize_webcam_url, url_variants


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://www.skaping.com/a/b", "https://www.skaping.com/a/b"),
        ("https://www.skaping.com/a/b/", "https://www.skaping.com/a/b"),
        ("HTTPS://WWW.Skaping.com/a/B", "https://www.skaping.com/a/B"),
        ("https://example.org:443/cam", "https://example.org/cam"),
        ("http://example.org:8080/cam/", "http://example.org:8080/cam"),
        ("https://example.org/", "https://example.org"),
        ("  https://example.org/cam  ", "https://example.org/cam"),
        ("http://m.webcam-hd.com/cam", "http://m.webcam-hd.com/cam"),
        ("https://example.org/cam/?id=3#view", "https://example.org/cam?id=3#view"),
    ],
)
def test_normalize_webcam_url(raw, expected):
    assert normalize_webcam_url(raw) == expected


def test_url_variants_cover_scheme_and_trailing_slash():
    assert set(url_variants("https://example.org/cam")) == {
        "http://example.org/cam",
        "http://example.org/cam/",
        "https://example.org/cam",
        "https://example.org/cam/",
    }
