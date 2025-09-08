import json
from pathlib import Path

HTML_FILE = Path(__file__).parent / "sample_bookmarks.html"

# Bạn có thể dùng DATA_HTML nếu không muốn tạo file .html.
# Khi dùng file, nhớ copy toàn bộ HTML bạn gửi vào sample_bookmarks.html
DATA_HTML = r"""
<!doctype html>
<meta charset="utf-8">
<!-- RÚT GỌN: Bạn có thể paste nguyên khối HTML bookmarks vào file sample_bookmarks.html thay vì dùng DATA_HTML -->
<body>
{YOUR_LONG_BOOKMARKS_HTML_HERE}
</body>
"""

def _load_html():
    if HTML_FILE.exists():
        return HTML_FILE.read_text(encoding="utf-8", errors="ignore")
    # fallback: dùng DATA_HTML nếu bạn không tạo file
    return DATA_HTML

def _extract_urls_in_dt(page):
    # JS chạy trong browser để lấy href của <a> nằm trong <dt>
    return page.evaluate(
        """
() => {
  const urls = [];
  // Chọn mọi <dt> rồi tìm <a> bên trong
  document.querySelectorAll('dt a[href]').forEach(a => {
    const href = a.getAttribute('href');
    if (href) urls.push(href);
  });
  return urls;
}
"""
    )

def test_collect_urls_from_dt(page, tmp_path):
    html = _load_html()
    # Cách 1: nạp trực tiếp nội dung (không cần web server)
    page.set_content(html, wait_until="domcontentloaded")

    urls = _extract_urls_in_dt(page)

    # Lưu ra file JSON để bạn dùng tiếp
    out = tmp_path / "urls.json"
    out.write_text(json.dumps(urls, ensure_ascii=False, indent=2), encoding="utf-8")

    # In ra console cho tiện xem nhanh
    print("\n== Extracted URLs ==")
    for u in urls:
        print(u)

    # Kiểm tra cơ bản: phải thu được ít nhất 1 URL
    assert len(urls) > 0
