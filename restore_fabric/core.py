import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

from .os_utils import resolve_edge_profile_dir, to_file_url, is_macos
from .bookmarks import extract_urls_in_dt, normalize_filter, wait_ready
from .hotkeys import press_browser_shortcut_os_level


DEFAULT_FILE_URL = r"file:///C:/Users/taqua/Downloads/Fabric%20Export%201757337198203/Bookmarks.html"


def main():
    # Lấy URL file bookmarks (file://... hoặc path cục bộ)
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE_URL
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
            # Dùng lại 1 tab để nhanh & để extension của bạn bắt phím trên từng trang
            for i, u in enumerate(urls, 1):
                try:
                    page.goto(u, wait_until="domcontentloaded")
                    wait_ready(page)
                    page.evaluate("document.body && document.body.focus && document.body.focus()")
                    # Gửi phím tắt cấp hệ điều hành để kích hoạt chrome.commands của extension
                    combo = "Ctrl+Shift+X" if not is_macos() else "Meta+Shift+X"
                    press_browser_shortcut_os_level(combo)
                    page.wait_for_timeout(5000)
                    print(f"[{i:03}] Hotkey OK -> {u}")
                except Exception as e:
                    print(f"[WARN] Lỗi URL #{i}: {u} -> {e}")

            print("[✓] Xong.")
        finally:
            context.close()
