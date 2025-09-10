import sys
import csv
from pathlib import Path
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright

from restore_fabric.os_utils import resolve_edge_profile_dir
from restore_fabric.bookmarks import normalize_filter
from mymind_save import trigger_mymind_save_os
from restore_fabric.browser_runner import run_urls, RunConfig


# Mặc định dùng file CSV nằm ở project root
DEFAULT_CSV_PATH = Path(__file__).resolve().parents[1] / "raindrop-export.csv"


def _file_url_to_path(file_url: str) -> Path:
    """Chuyển file:// URL thành Path cục bộ (hỗ trợ Windows/macOS/Linux)."""
    parts = urlsplit(file_url)
    # parts.path ví dụ "/C:/Users/..." trên Windows
    path = unquote(parts.path)
    if sys.platform.startswith("win"):
        # Bỏ dấu '/' đầu để được dạng C:/...
        if path.startswith("/") and len(path) > 3 and path[2] == ":":
            path = path.lstrip("/")
    return Path(path)


def _resolve_csv_path(arg: str | None) -> Path:
    if not arg:
        return DEFAULT_CSV_PATH
    if arg.lower().startswith("file://"):
        return _file_url_to_path(arg)
    return Path(arg)


def get_urls_from_csv(csv_path: Path) -> list[str]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Không tìm thấy CSV: {csv_path}")
    urls: list[str] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        # Cột phổ biến: 'url'. Fallback: 'link'
        col = None
        fieldnames = [fn.strip().lower() for fn in (reader.fieldnames or [])]
        if "url" in fieldnames:
            col = "url"
        elif "link" in fieldnames:
            col = "link"
        else:
            raise ValueError(
                f"CSV không có cột 'url' hay 'link'. Các cột: {reader.fieldnames}"
            )
        for row in reader:
            raw = row.get(col) or ""
            s = raw.strip()
            if s:
                urls.append(s)
    return normalize_filter(urls)


def main():
    # Nhận đường dẫn CSV (file:// hoặc path cục bộ)
    target = sys.argv[1] if len(sys.argv) > 1 else None
    csv_path = _resolve_csv_path(target)

    user_data_dir = resolve_edge_profile_dir()
    if not user_data_dir.exists():
        raise RuntimeError(
            f"Không tìm thấy Edge profile dir: {user_data_dir}\n"
            "Hãy set EDGE_PROFILE_DIR trỏ đúng thư mục profile của bạn."
        )

    print(f"[i] Dùng Edge profile: {user_data_dir}")
    print(f"[i] Đọc CSV: {csv_path}")

    urls = get_urls_from_csv(csv_path)
    if not urls:
        print("[!] Không tìm thấy URL nào trong CSV.")
        return

    print(f"[i] Tìm thấy {len(urls)} URL trong CSV.")

    with sync_playwright() as p:
        browser = p.chromium
        context = browser.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            channel="msedge",
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--disable-extensions"],
        )
        try:
            summary = run_urls(
                context=context,
                urls=urls,
                save_cb=trigger_mymind_save_os,
                config=RunConfig(wait_ms=5000, retries=0, backoff_ms=800, dom_timeout_ms=30000),
            )
            if summary.failed == 0:
                print("[✓] Xong.")
            else:
                print(f"[i] Hoàn tất với lỗi: {summary.failed}")
        finally:
            context.close()


__all__ = ["main", "get_urls_from_csv"]
