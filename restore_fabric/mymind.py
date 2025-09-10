"""
Utilities dedicated to interacting with the MyMind extension.
This module centralizes the logic for triggering the MyMind "save" action
which is bound to the Ctrl/Cmd+Shift+X shortcut.
"""
from .os_utils import is_macos
from .hotkeys import press_browser_shortcut_os_level


def trigger_mymind_save_os(browser_app_name: str | None = None) -> None:
    """
    Trigger the MyMind save command at the OS level so the browser extension
    (chrome.commands) can receive it. This will bring the browser window to
    the front (when supported) and send the platform-appropriate shortcut.

    - Windows/Linux: Ctrl+Shift+X
    - macOS:        Meta(Command)+Shift+X
    """
    combo = "Meta+Shift+X" if is_macos() else "Ctrl+Shift+X"
    press_browser_shortcut_os_level(combo=combo, browser_app_name=browser_app_name)


# Optional helper if Playwright page-level key events are needed somewhere else
# (currently not used in core.py, but provided for clarity/completeness)

def trigger_mymind_save_in_page(page) -> None:
    """Press the MyMind shortcut within a Playwright-controlled page."""
    combo = "Meta+Shift+X" if is_macos() else "Control+Shift+X"
    page.keyboard.press(combo)
