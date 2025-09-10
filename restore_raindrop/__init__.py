import sys
import csv
import os
import json
import time
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib import request as urlrequest, error as urlerror
from playwright.sync_api import sync_playwright

from restore_fabric.os_utils import resolve_edge_profile_dir, is_macos, load_env_from_project_root
from restore_fabric.bookmarks import normalize_filter, wait_ready
from mymind_save import trigger_mymind_save_os
from restore_fabric.browser_runner import run_urls, RunConfig, RunSummary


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


def _parse_args(args: list[str]) -> tuple[bool, bool, str | None]:
    """Trả về (directly, call_api, path)."""
    directly = False
    call_api = False
    path: str | None = None
    for a in args:
        if a == "--directly":
            directly = True
        elif a == "--call-api":
            call_api = True
        elif a.startswith("--"):
            # bỏ qua flag khác
            continue
        else:
            path = a
    return directly, call_api, path


def run_urls_directly(context, urls: list[str], config: RunConfig | None = None) -> RunSummary:
    cfg = config or RunConfig()
    items = list(urls)
    if cfg.dry_run:
        if cfg.verbose:
            for i, u in enumerate(items, 1):
                print(f"[DRY] {i:03} (direct) -> {u}")
        return RunSummary(total=len(items), ok=0, failed=0)

    page = context.new_page()
    page.bring_to_front()
    try:
        page.goto("https://access.mymind.com/everything", wait_until="domcontentloaded")
        wait_ready(page, cfg.dom_timeout_ms)
    except Exception:
        # vẫn tiếp tục thử, có thể yêu cầu đăng nhập thủ công
        pass

    ok = 0
    failed = 0

    for idx, u in enumerate(items, 1):
        attempt = 0
        while True:
            try:
                # Đảm bảo cửa sổ ở trước và có focus vào body
                page.bring_to_front()
                try:
                    page.evaluate("document.body && document.body.focus && document.body.focus()")
                except Exception:
                    pass
                if cfg.post_focus_ms > 0:
                    page.wait_for_timeout(cfg.post_focus_ms)

                # Step 2: Press N (open new capture)
                page.keyboard.press("KeyN")
                page.wait_for_timeout(150)

                # Step 3: paste URL as plain text
                page.keyboard.insert_text(u)
                page.wait_for_timeout(100)

                # Step 4: submit with Ctrl/Cmd+Enter
                combo = "Meta+Enter" if is_macos() else "Control+Enter"
                page.keyboard.press(combo)

                page.wait_for_timeout(cfg.wait_ms)
                ok += 1
                if cfg.verbose:
                    print(f"[{idx:03}] Direct Save OK -> {u}")
                break
            except Exception as e:
                attempt += 1
                if attempt <= cfg.retries:
                    if cfg.verbose:
                        print(f"[WARN] Direct URL #{idx} retry {attempt}/{cfg.retries}: {u} -> {e}")
                    page.wait_for_timeout(cfg.backoff_ms * attempt)
                    continue
                failed += 1
                if cfg.verbose:
                    print(f"[WARN] Direct URL #{idx} FAILED: {u} -> {e}")
                break

    if cfg.verbose:
        print(f"[i] Direct finished. Total={len(items)}, OK={ok}, Failed={failed}")

    return RunSummary(total=len(items), ok=ok, failed=failed)


def _build_note_payload(url: str) -> dict:
    return {
        "title": "",
        "prose": {
            "type": "doc",
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "marks": [
                                {
                                    "type": "link",
                                    "attrs": {
                                        "href": url,
                                        "target": "_blank",
                                        "rel": "noopener noreferrer nofollow",
                                        "class": None,
                                    },
                                }
                            ],
                            "text": url,
                        }
                    ],
                }
            ],
        },
        "type": "Note",
    }


def _mymind_api_headers(jwt: str | None, cookies: str | None) -> dict:
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "origin": "https://access.mymind.com",
        "user-agent": "restore-fabric/0.1 (+https://github.com/)",
    }
    if cookies:
        headers["Cookie"] = cookies
    elif jwt:
        # Use cookie-based auth like the browser does
        headers["Cookie"] = f"_jwt={jwt}"
    else:
        raise RuntimeError("Thiếu thông tin xác thực MyMind. Set MYMIND_JWT hoặc MYMIND_COOKIES.")
    return headers


def send_to_mymind_api(urls: list[str], config: RunConfig | None = None) -> RunSummary:
    cfg = config or RunConfig()
    items = list(urls)
    if cfg.dry_run:
        if cfg.verbose:
            for i, u in enumerate(items, 1):
                print(f"[DRY] {i:03} (api) -> {u}")
        return RunSummary(total=len(items), ok=0, failed=0)

    endpoint = "https://access.mymind.com/objects"
    # Ensure .env is loaded if present
    try:
        load_env_from_project_root()
    except Exception:
        pass
    jwt = os.environ.get("MYMIND_JWT")
    cookies = os.environ.get("MYMIND_COOKIES")
    headers = _mymind_api_headers(jwt, cookies)

    ok = 0
    failed = 0
    for idx, u in enumerate(items, 1):
        attempt = 0
        while True:
            try:
                payload = _build_note_payload(u)
                data = json.dumps(payload).encode("utf-8")
                req = urlrequest.Request(endpoint, data=data, headers=headers, method="POST")
                with urlrequest.urlopen(req, timeout=30) as resp:
                    # Accept 200 or 201; read minimal body
                    status = getattr(resp, "status", resp.getcode())
                    if status not in (200, 201):
                        raise RuntimeError(f"HTTP {status}")
                    # Optionally consume
                    _ = resp.read()
                ok += 1
                if cfg.verbose:
                    print(f"[{idx:03}] API Save OK -> {u}")
                if cfg.wait_ms > 0:
                    time.sleep(cfg.wait_ms / 1000.0)
                break
            except Exception as e:
                attempt += 1
                if attempt <= cfg.retries:
                    if cfg.verbose:
                        print(f"[WARN] API URL #{idx} retry {attempt}/{cfg.retries}: {u} -> {e}")
                    time.sleep((cfg.backoff_ms * attempt) / 1000.0)
                    continue
                failed += 1
                if cfg.verbose:
                    print(f"[WARN] API URL #{idx} FAILED: {u} -> {e}")
                break

    if cfg.verbose:
        print(f"[i] API finished. Total={len(items)}, OK={ok}, Failed={failed}")
    return RunSummary(total=len(items), ok=ok, failed=failed)



def main():
    # Nhận đường dẫn CSV (file:// hoặc path cục bộ)
    directly, call_api, target = _parse_args(sys.argv[1:])
    csv_path = _resolve_csv_path(target)

    urls = get_urls_from_csv(csv_path)
    if not urls:
        print("[!] Không tìm thấy URL nào trong CSV.")
        return

    print(f"[i] Tìm thấy {len(urls)} URL trong CSV.")

    if call_api:
        summary = send_to_mymind_api(
            urls=urls,
            config=RunConfig(wait_ms=500, retries=1, backoff_ms=800, dom_timeout_ms=30000),
        )
        if summary.failed == 0:
            print("[✓] Xong.")
        else:
            print(f"[i] Hoàn tất với lỗi: {summary.failed}")
        return

    user_data_dir = resolve_edge_profile_dir()
    if not user_data_dir.exists():
        raise RuntimeError(
            f"Không tìm thấy Edge profile dir: {user_data_dir}\n"
            "Hãy set EDGE_PROFILE_DIR trỏ đúng thư mục profile của bạn."
        )

    print(f"[i] Dùng Edge profile: {user_data_dir}")
    print(f"[i] Đọc CSV: {csv_path}")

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
            if directly:
                summary = run_urls_directly(
                    context=context,
                    urls=urls,
                    config=RunConfig(wait_ms=5000, retries=0, backoff_ms=800, dom_timeout_ms=30000),
                )
            else:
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
