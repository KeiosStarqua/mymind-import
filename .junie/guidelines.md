Project: restore-fabric.so-to-mymind
Last updated: 2025-09-10

Scope
- This document records project-specific build/configuration steps, testing workflow (with a validated example), and development tips useful for future contributions.
- Target audience: experienced developers familiar with Python, Playwright, and Windows/macOS/Linux automation.

1) Build / Configuration
- Python: requires >= 3.12 (see pyproject.toml).
- Dependencies (runtime/dev):
  - playwright
  - pytest-playwright (brings pytest)
- Install (PowerShell examples):
  - System environment
    - pip install playwright pytest-playwright
    - python -m playwright install
  - Virtualenv
    - python -m venv .venv
    - .venv\Scripts\Activate.ps1
    - pip install playwright pytest-playwright
    - python -m playwright install
  - Optional: uv
    - If you prefer uv, uv pip install -r <generated requirements> is fine, but the repo uses a simple pyproject.toml without lock-based dependency management beyond uv.lock.

- Edge profile / extensions
  - The automation runs Edge with your real user data dir so existing extensions (MyMind) are available.
  - You can override the profile dir with EDGE_PROFILE_DIR.
    - Windows: %LOCALAPPDATA%\Microsoft\Edge\User Data (default)
    - macOS:   ~/Library/Application Support/Microsoft Edge
    - Linux:   ~/.config/microsoft-edge
  - Example (PowerShell):
    - $env:EDGE_PROFILE_DIR = "C:\\Users\\you\\AppData\\Local\\Microsoft\\Edge\\User Data"

- MyMind extension shortcut
  - Make sure your MyMind extension has a keyboard shortcut bound to Save:
    - Windows/Linux: Ctrl+Shift+X
    - macOS: Cmd/Meta+Shift+X
  - The tool sends an OS-level hotkey so the extension (chrome.commands) can react.

- Running the tool (PowerShell)
  - Default (Fabric flow):
    - python main.py
  - Fabric HTML path:
    - python main.py C:\\path\\to\\Bookmarks.html
    - python main.py "file:///C:/path/to/Bookmarks.html"
  - Raindrop CSV:
    - python main.py C:\\path\\to\\raindrop-export.csv
    - python main.py --source=raindrop
    - python main.py --source=raindrop C:\\path\\to\\your.csv

2) Testing
- Framework
  - We use pytest (via pytest-playwright) for tests. Unit tests should avoid launching browsers unless you are writing explicit E2E/IT tests.

- Quick test run
  - python -m pytest -q
  - Notes: No browser install is required for pure unit tests. For Playwright-based tests, ensure python -m playwright install ran beforehand.

- Where to test
  - Prefer testing pure helpers:
    - main._is_csv_target (CSV detection from path or file:// URL)
    - restore_fabric.bookmarks.normalize_filter (URL cleanup/deduplication)
    - restore_fabric.os_utils.to_file_url (Windows-safe file:// URL generation)
  - Avoid sending OS-level hotkeys in tests; mock or isolate those paths.

- Example minimal unit test (validated during authoring)
  - We temporarily created tests/test_pure.py and verified the following tests pass locally:

    ```python
    from main import _is_csv_target
    from restore_fabric.bookmarks import normalize_filter
    from restore_fabric.os_utils import to_file_url
    import os
    from urllib.parse import urlsplit

    def test_is_csv_target():
        assert _is_csv_target("raindrop-export.csv")
        assert _is_csv_target("file:///C:/tmp/data.csv")
        assert not _is_csv_target("notes.txt")

    def test_normalize_filter():
        inp = [
            " https://example.com ",
            "javascript:alert(1)",
            "#anchor",
            "https://example.com",
            "",
            None,
            "https://example.org",
        ]
        out = normalize_filter(inp)  # type: ignore
        assert out == ["https://example.com", "https://example.org"]

    def test_to_file_url():
        path = os.path.join(os.getcwd(), "raindrop-export.csv")
        assert os.path.exists(path)
        url = to_file_url(path)
        assert url.lower().startswith("file://")
        assert "raindrop-export.csv" in url
        assert urlsplit(url).scheme == "file"
    ```

  - Command:
    - python -m pytest -q
  - Result:
    - 3 passed in ~0.1s (no browser launched)

- Adding new tests
  - Place unit tests under tests/ with filenames test_*.py.
  - Keep unit tests pure. Avoid using playwright.sync_api unless the test is specifically an E2E/integration scenario.
  - For E2E tests (optional):
    - Use pytest markers, e.g. @pytest.mark.e2e. Gate execution via an environment variable, e.g. pytest -m e2e -q.
    - If using pytest-playwright fixtures (page, browser), remember our app launches a persistent Edge context itself in restore_fabric/core.py. For E2E, either:
      - Test individual helpers and skip core browser orchestration,
      - Or refactor orchestration behind an interface that can be invoked with a temporary user-data-dir and test-specific flags.

3) Additional Development Information
- Code map
  - Entry: main.py — dispatches to Fabric or Raindrop flows. Decides source by CLI flag or file extension.
  - Fabric flow: restore_fabric/core.py
    - Reads Bookmarks.html via file:// URL, extracts <dt> <a href>, normalizes URLs, opens each page in a single Edge context tab, focuses, and triggers MyMind hotkey.
  - Raindrop flow: restore_raindrop/__init__.py
    - Reads CSV column url (fallback link), normalizes, iterates similarly.
  - Hotkeys/OS helpers: restore_fabric/hotkeys.py, restore_fabric/mymind.py, restore_fabric/os_utils.py.

- Windows file:// details
  - to_file_url accounts for Windows drive letters and ensures the form file:///C:/... with URL-encoded path segments. If you see FileNotFoundError, ensure the path exists and you didn’t pass a non-existent path.

- URL normalization assumptions
  - normalize_filter removes empty values, javascript: links, and anchors, deduplicates preserving first occurrence.
  - If you need more aggressive normalization (e.g., stripping UTM parameters), implement a new helper and unit test it.

- OS-level shortcuts
  - press_browser_shortcut_os_level uses platform-specific mechanisms (PowerShell WScript + SendKeys on Windows, osascript on macOS, xdotool on Linux if available). Avoid invoking this in unit tests. When necessary, monkeypatch the function to a no-op.

- Playwright orchestration
  - We use sync_playwright with a persistent context (channel="msedge", ignore_default_args=["--disable-extensions"]). This ensures extensions load. If you add new automation around pages, keep the focus/bring_to_front and wait_ready behaviors to avoid flakiness.

- Error handling and messages
  - core raises if Edge profile directory cannot be found; messages may include Vietnamese strings. Keep messages concise and bilingual if you change them.

- Style guidance
  - Favor small, testable helpers.
  - Keep public functions annotated; prefer explicit return types.
  - Avoid global state; pass parameters explicitly, especially paths and timeouts.

- Debugging tips
  - Use print diagnostics sparingly (existing code prints progress and warnings).
  - Increase waits only as needed; consider instrumenting wait_ready/page.focus if flakiness occurs.
  - For CSV issues, ensure the file has a column named url (fallback link). For HTML, make sure <dt><a href> structure exists.

4) Reproducing the validated test locally
- Steps used during authoring:
  - Created tests/test_pure.py with the example above.
  - Ran: python -m pytest -q
  - Observed: 3 passed
  - Cleanup: removed tests/ directory, since this file is only for documentation; you can recreate it following the example above.

Notes
- Keep this document updated when changing CLI, environment variables, or helper behaviors.
