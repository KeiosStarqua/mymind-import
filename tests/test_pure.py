from main import _is_csv_target
from restore_fabric.bookmarks import normalize_filter
from restore_fabric.os_utils import to_file_url
import os
from urllib.parse import urlsplit


def test_is_csv_target():
    assert _is_csv_target("raindrop-export.csv")
    assert _is_csv_target("file:///C:/tmp/data.csv")
    assert not _is_csv_target("notes.txt")


def test_normalize_filter():
    inp = [
        " https://example.com ",
        "javascript:alert(1)",
        "#anchor",
        "https://example.com",
        "",
        None,
        "https://example.org",
    ]
    out = normalize_filter(inp)  # type: ignore
    assert out == ["https://example.com", "https://example.org"]


def test_to_file_url():
    path = os.path.join(os.getcwd(), "raindrop-export.csv")
    assert os.path.exists(path)
    url = to_file_url(path)
    assert url.lower().startswith("file://")
    assert "raindrop-export.csv" in url
    assert urlsplit(url).scheme == "file"
