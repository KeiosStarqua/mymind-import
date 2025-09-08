# main.py
# pip install playwright pytest-playwright
# python -m playwright install
# Chạy: python main.py "file:///C:/Users/taqua/Downloads/Fabric%20Export%201757337198203/Bookmarks.html"
# Hoặc: EDGE_PROFILE_DIR="C:\\Users\\you\\AppData\\Local\\Microsoft\\Edge\\User Data" python main.py

import os
import sys
import platform
import subprocess
import shutil
from pathlib import Path
from urllib.parse import urlparse, quote
from playwright.sync_api import sync_playwright

DEFAULT_FILE_URL = r"file:///C:/Users/taqua/Downloads/Fabric%20Export%201757337198203/Bookmarks.html"


def is_windows():
    return platform.system().lower().startswith("win")


def is_macos():
    return platform.system().lower() == "darwin"


def resolve_edge_profile_dir() -> Path:
    """
    Trả về thư mục profile Edge (user-data-dir) để dùng extension đã cài.
    Có thể override bằng biến môi trường EDGE_PROFILE_DIR.
    """
    env = os.environ.get("EDGE_PROFILE_DIR")
    if env:
        return Path(env).expanduser()

    if is_windows():
        base = os.environ.get("LOCALAPPDATA", "")
        return Path(base) / "Microsoft" / "Edge" / "User Data"
    elif is_macos():
        return Path.home() / "Library" / "Application Support" / "Microsoft Edge"
    else:
        return Path.home() / ".config" / "microsoft-edge"


def to_file_url(s: str) -> str:
    """
    Nhận vào đường dẫn file hoặc sẵn file://, trả về URL file:// hợp lệ.
    """
    if s.lower().startswith("file://"):
        return s
    p = Path(s)
    if not p.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {s}")
    # Windows cần dạng /C:/path...
    if is_windows():
        drive = p.drive.rstrip(":").upper()
        rest = str(p).replace("\\", "/").split(":", 1)[-1]
        return f"file:///{drive}:{quote(rest)}"
    else:
        return f"file://{quote(str(p))}"


def extract_urls_in_dt(page) -> list[str]:
    """
    Trích href của mọi thẻ <a> nằm trong <dt>.
    """
    return page.evaluate(
        """
() => {
  const out = [];
  document.querySelectorAll('dt a[href]').forEach(a => {
    const href = a.getAttribute('href');
    if (href) out.push(href);
  });
  return out;
}
"""
    )


def normalize_filter(urls: list[str]) -> list[str]:
    seen = set()
    out = []
    for u in urls:
        if not u:
            continue
        s = u.strip()
        if not s or s.startswith("#") or s.lower().startswith("javascript:"):
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _parse_combo_for_os(combo: str) -> tuple[str, str]:
    """
    Chuyển combo dạng 'Ctrl+Shift+X' hoặc 'Meta+Shift+X' thành:
      - Windows/Linux: ('ctrl+shift+x', '^+x' cho SendKeys)
      - macOS: ('x', 'command,shift' cho AppleScript)
    Hạn chế: hỗ trợ phím chữ/số 1 ký tự. Cần mở rộng nếu bạn dùng phím đặc biệt.
    """
    parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
    key = parts[-1]
    mods = set(parts[:-1])
    # Windows SendKeys mapping
    sendkeys = ""
    if "ctrl" in mods:
        sendkeys += "^"
    if "alt" in mods:
        sendkeys += "%"
    if "shift" in mods:
        sendkeys += "+"
    sendkeys += key
    # mac modifiers
    mac_mods = []
    if "meta" in mods or "cmd" in mods or "command" in mods:
        mac_mods.append("command down")
    if "shift" in mods:
        mac_mods.append("shift down")
    if "alt" in mods or "option" in mods:
        mac_mods.append("option down")
    if "ctrl" in mods or "control" in mods:
        mac_mods.append("control down")
    return key, sendkeys if not is_macos() else ", ".join(mac_mods)


def press_browser_shortcut_os_level(combo: str = "Ctrl+Shift+X", browser_app_name: str | None = None):
    """
    Gửi phím tắt ở cấp hệ điều hành để kích hoạt chrome.commands của extension.
    - combo: ví dụ 'Ctrl+Shift+X' (Windows/Linux) hoặc sẽ tự dùng 'Meta+Shift+X' trên macOS nếu bạn truyền vậy.
    - browser_app_name: tên app/cửa sổ để kích hoạt (mặc định: 'Microsoft Edge').
    """
    if browser_app_name is None:
        browser_app_name = "Microsoft Edge"

    if is_windows():
        # Dùng PowerShell: AppActivate cửa sổ rồi SendKeys
        _, sendkeys_or_mods = _parse_combo_for_os(combo)
        ps_script = rf"""
$ws = New-Object -ComObject WScript.Shell
$null = $ws.AppActivate('{browser_app_name}')
Start-Sleep -Milliseconds 150
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SendKeys]::SendWait('{sendkeys_or_mods}')
"""
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return

    if is_macos():
        key, mac_mods = _parse_combo_for_os(combo)
        # Nếu combo dùng Meta/Cmd thì nên truyền 'Meta+...' khi gọi hàm.
        osa = f'''
 tell application "{browser_app_name}" to activate
 delay 0.15
 tell application "System Events" to keystroke "{key}" using {{{mac_mods}}}
 '''
        subprocess.run(
            ["osascript", "-e", osa],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return

    # Linux (X11) với xdotool (nếu có)
    if shutil.which("xdotool"):
        key_lower, _ = _parse_combo_for_os(combo)
        seq = combo.lower().replace("meta", "super").replace("cmd", "super").replace("command", "super")
        seq = seq.replace("+", "+")
        try:
            # Thử kích hoạt cửa sổ theo tên
            subprocess.run(
                ["xdotool", "search", "--onlyvisible", "--name", browser_app_name, "windowactivate", "--sync"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass
        subprocess.run(
            ["xdotool", "key", seq],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    else:
        print("[WARN] Không tìm thấy xdotool trên Linux; không thể gửi OS-level shortcut.")



def press_hotkey(page):
    combo = "Control+Shift+X"
    if is_macos():
        combo = "Meta+Shift+X"  # ⌘ + Shift + X
    page.keyboard.press(combo)


def wait_ready(page, timeout_ms=10000):
    page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
    page.wait_for_timeout(350)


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


if __name__ == "__main__":
    main()
