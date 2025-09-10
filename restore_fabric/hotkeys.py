import shutil
import subprocess
from .os_utils import is_windows, is_macos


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
    from .os_utils import is_macos
    combo = "Control+Shift+X"
    if is_macos():
        combo = "Meta+Shift+X"  # ⌘ + Shift + X
    page.keyboard.press(combo)
