import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

from .os_utils import resolve_edge_profile_dir, to_file_url
from .bookmarks import extract_urls_in_dt, normalize_filter, wait_ready
from mymind_save import trigger_mymind_save_os
from .browser_runner import run_urls, RunConfig


DEFAULT_FILE_URL = r"file:///C:/Users/taqua/Downloads/Fabric%20Export%201757337198203/Bookmarks.html"


def main():
    # Args: [target_or_file_url] [--wait-ms=5000] [--retries=0] [--backoff-ms=800] [--dry-run]
    args = sys.argv[1:]
    target = None
    wait_ms = 5000
    retries = 0
    backoff_ms = 800
    dom_timeout_ms = 30000
    dry_run = False

    for a in args:
        al = a.lower()
        if al.startswith("--wait-ms="):
            try:
                wait_ms = int(a.split("=", 1)[1])
            except Exception:
                pass
        elif al.startswith("--retries="):
            try:
                retries = int(a.split("=", 1)[1])
            except Exception:
                pass
        elif al.startswith("--backoff-ms="):
            try:
                backoff_ms = int(a.split("=", 1)[1])
            except Exception:
                pass
        elif al == "--dry-run":
            dry_run = True
        elif not a.startswith("--") and target is None:
            target = a

    # Lấy URL file bookmarks (file://... hoặc path cục bộ)
    target = target or DEFAULT_FILE_URL
    if target.lower().startswith("file://"):
        bookmarks_url = target
    else:
        bookmarks_url = to_file_url(target)

    user_data_dir = resolve_edge_profile_dir()
    if not user_data_dir.exists():
        raise RuntimeError(
            f"Không tìm thấy Edge profile dir: {user_data_dir}\n"
            "Hãy set EDGE_PROFILE_DIR trỏ đúng thư mục profile của bạn."
        )

    print(f"[i] Dùng Edge profile: {user_data_dir}")
    print(f"[i] Mở file bookmarks: {bookmarks_url}")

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
            page = context.new_page()
            page.bring_to_front()
            page.goto(bookmarks_url, wait_until="domcontentloaded")
            wait_ready(page)

            urls = extract_urls_in_dt(page)
            urls = normalize_filter(urls)
            if not urls:
                print("[!] Không tìm thấy URL nào trong <dt>.")
                return

            print(f"[i] Tìm thấy {len(urls)} URL trong <dt>.")
            # Chạy theo runner dùng chung (retry/backoff, cấu hình chờ)
            summary = run_urls(
                context=context,
                urls=urls,
                save_cb=trigger_mymind_save_os,
                config=RunConfig(wait_ms=wait_ms, retries=retries, backoff_ms=backoff_ms, dom_timeout_ms=dom_timeout_ms, dry_run=dry_run),
            )
            if summary.failed == 0:
                print("[✓] Xong.")
            else:
                print(f"[i] Hoàn tất với lỗi: {summary.failed}")
        finally:
            context.close()
