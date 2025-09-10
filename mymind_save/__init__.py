"""
Public API for triggering MyMind "save" action.
This package centralizes the logic of pressing the MyMind shortcut so that
other packages (restore_fabric, restore_raindrop, etc.) only need to provide URLs.
"""
from typing import Optional

# We reuse existing utilities in the repository to keep implementation minimal
from restore_fabric.os_utils import is_macos  # type: ignore
from restore_fabric.hotkeys import press_browser_shortcut_os_level  # type: ignore


def trigger_mymind_save_os(browser_app_name: Optional[str] = None) -> None:
    """
    Trigger the MyMind save command at the OS level so the browser extension
    (chrome.commands) can receive it. This will bring the browser window to
    the front (when supported) and send the platform-appropriate shortcut.

    - Windows/Linux: Ctrl+Shift+X
    - macOS:        Meta(Command)+Shift+X
    """
    combo = "Meta+Shift+X" if is_macos() else "Ctrl+Shift+X"
    press_browser_shortcut_os_level(combo=combo, browser_app_name=browser_app_name)


def trigger_mymind_save_in_page(page) -> None:
    """Press the MyMind shortcut within a Playwright-controlled page."""
    combo = "Meta+Shift+X" if is_macos() else "Control+Shift+X"
    page.keyboard.press(combo)
