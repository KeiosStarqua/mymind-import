import csv
from pathlib import Path
from restore_raindrop import get_urls_from_csv


def test_get_urls_from_csv_prefers_url_column(tmp_path: Path):
    p = tmp_path / "sample.csv"
    rows = [
        {"url": " https://a.example ", "title": "A"},
        {"url": "", "title": "Empty"},
        {"url": "https://a.example", "title": "Dup"},
        {"url": "#anchor", "title": "Bad"},
        {"url": "javascript:alert(1)", "title": "Bad2"},
        {"url": "https://b.example", "title": "B"},
    ]
    with p.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "title"])
        writer.writeheader()
        writer.writerows(rows)

    out = get_urls_from_csv(p)
    assert out == ["https://a.example", "https://b.example"]


def test_get_urls_from_csv_fallback_to_link(tmp_path: Path):
    p = tmp_path / "sample2.csv"
    rows = [
        {"link": " https://x.example ", "title": "X"},
        {"link": "", "title": "Empty"},
        {"link": "https://x.example", "title": "Dup"},
        {"link": "https://y.example", "title": "Y"},
    ]
    with p.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["link", "title"])
        writer.writeheader()
        writer.writerows(rows)

    out = get_urls_from_csv(p)
    assert out == ["https://x.example", "https://y.example"]
