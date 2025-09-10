# restore-fabric.so-to-mymind

A small tool to re-save links from your bookmark exports into MyMind using your existing browser profile and the MyMind extension.

It supports two sources:
- Fabric export (HTML Bookmarks.html) — default flow.
- Raindrop.io export (CSV) — via the `restore_raindrop` module.

The tool opens each URL in Microsoft Edge (with your real profile so extensions are available), then triggers the MyMind "Save" shortcut for every page.


## 1) Requirements
- Windows, macOS, or Linux (Windows is the primary target; instructions below use PowerShell paths).
- Python 3.12+
- Playwright runtime installed for Chromium/Edge
- Microsoft Edge with the MyMind extension installed and configured
- MyMind extension shortcut bound to:
  - Windows/Linux: Ctrl+Shift+X
  - macOS: Cmd+Shift+X (Meta+Shift+X)

Note: The tool sends an OS-level hotkey so the extension’s chrome.commands can receive it. Ensure the shortcut is enabled and not intercepted by other software.


## 2) Install
- Option A: System Python
  - pip install -r (pyproject managed)
  - In this repo root run:
    - pip install playwright pytest-playwright
    - python -m playwright install
- Option B: Virtual environment
  - python -m venv .venv
  - .venv\\Scripts\\Activate.ps1
  - pip install -r from pyproject (or just):
    - pip install playwright pytest-playwright
    - python -m playwright install


## 3) Configure Edge profile (optional but recommended)
By default the tool will use your Edge user data directory (so your installed extensions load). You can override by setting the environment variable EDGE_PROFILE_DIR to the correct folder.

Typical locations:
- Windows: %LOCALAPPDATA%\\Microsoft\\Edge\\User Data
- macOS:   ~/Library/Application Support/Microsoft Edge
- Linux:   ~/.config/microsoft-edge

Example (PowerShell):
- $env:EDGE_PROFILE_DIR = "C:\\Users\\you\\AppData\\Local\\Microsoft\\Edge\\User Data"


## 4) Prepare your export files
- Fabric export (HTML): Export Bookmarks from Fabric as an HTML file, e.g. Bookmarks.html.
- Raindrop.io export (CSV): Export your collection to CSV; the file should contain a column named url (fallback: link).
  - You may place raindrop-export.csv in the project root (a default path is used by the Raindrop flow if no argument is given).


## 5) Usage (PowerShell examples)
General notes:
- You can provide a regular file path like C:\\path\\to\\Bookmarks.html, or a file URL like file:///C:/path/Bookmarks.html.
- Without arguments, the default Fabric flow runs.

Examples:
- Fabric HTML (explicit path):
  - python main.py C:\\path\\to\\Bookmarks.html
- Fabric HTML (file URL):
  - python main.py "file:///C:/path/to/Bookmarks.html"
- Raindrop CSV (auto-detect by .csv):
  - python main.py C:\\path\\to\\raindrop-export.csv
- Raindrop CSV (explicit source flag):
  - Use default CSV at project root: python main.py --source=raindrop
  - Use a specific CSV: python main.py --source=raindrop C:\\path\\to\\your.csv

Behavior:
- The app launches Edge with your profile, opens each URL, focuses the page, then sends the MyMind shortcut so your extension can save the page.
- It waits ~5 seconds after each trigger; adjust your extension’s behavior if needed.


## 6) Troubleshooting
- Error: "Không tìm thấy Edge profile dir" (Edge profile dir not found)
  - Set EDGE_PROFILE_DIR to your actual profile directory (see section 3).
- Pages open but nothing gets saved in MyMind
  - Ensure the MyMind extension is installed and enabled for your Edge profile.
  - Verify the extension shortcut is active and matches the keys the tool sends:
    - Windows/Linux: Ctrl+Shift+X
    - macOS: Cmd+Shift+X
  - Make sure no other app intercepts the shortcut.
  - Keep Edge window focused (the tool attempts to activate it, but OS focus policies vary).
- Playwright not installed / browsers missing
  - Run: pip install playwright pytest-playwright
  - Then: python -m playwright install
- Raindrop CSV column not found
  - The tool expects a column url (fallback link). Check your export format.
- File not found
  - If using a path, ensure the file exists. If using a file:// URL on Windows, the URL must look like file:///C:/... (three slashes).


## 7) Notes and limitations
- OS-level hotkey sending is best-effort and depends on OS capabilities:
  - Windows: PowerShell + SendKeys via WScript.Shell
  - macOS: osascript + System Events
  - Linux: xdotool (if available)
- The key combo parser currently supports simple single-character keys for the last key in the combo (X in our default). If you change the shortcut to special keys, you may need to extend restore_fabric/hotkeys.py.
- The script reuses a single tab for performance.
- It filters and de-duplicates URLs; javascript: and in-page anchors (#) are ignored.


## 8) Developer reference (where things happen)
- Entry point: main.py — dispatches to Fabric or Raindrop flows.
- Fabric flow: restore_fabric/core.py
  - Reads Bookmarks.html, extracts <dt> <a href> URLs, normalizes, iterates, triggers MyMind.
- Raindrop flow: restore_raindrop/__init__.py
  - Reads CSV (url/link column), normalizes, iterates, triggers MyMind.
- Hotkey/OS helpers: restore_fabric/hotkeys.py, restore_fabric/mymind.py, restore_fabric/os_utils.py


## 9) Quick start (Windows)
1) pip install playwright pytest-playwright
2) python -m playwright install
3) Install/enable MyMind extension in Edge; set shortcut to Ctrl+Shift+X.
4) (Optional) $env:EDGE_PROFILE_DIR = "C:\\Users\\you\\AppData\\Local\\Microsoft\\Edge\\User Data"
5) Fabric: python main.py C:\\path\\to\\Bookmarks.html
   Raindrop: python main.py --source=raindrop C:\\path\\to\\raindrop-export.csv

If you see "[✓] Xong.", the run finished.


## 10) API mode (Raindrop) — --call-api
If you prefer to send items directly to the MyMind API (without launching Edge), you can enable API mode for the Raindrop source.

Auth (choose one):
- Set environment variable MYMIND_COOKIES to your cookie string that includes _jwt (and optionally _cid), e.g.:
  - PowerShell: $env:MYMIND_COOKIES = "_cid=...; _jwt=eyJhbGciOi..."
- Or set MYMIND_JWT to your JWT token only; the tool will send it as a cookie: _jwt=<token>
  - PowerShell: $env:MYMIND_JWT = "eyJhbGciOi..."

Usage examples (PowerShell):
- Default CSV in project root:
  - python main.py --source=raindrop --call-api
- Specific CSV path (path or file:// URL):
  - python main.py --source=raindrop --call-api C:\\path\\to\\raindrop-export.csv

Notes:
- For each URL, the tool POSTs to https://access.mymind.com/objects a Note payload containing a link to the URL (similar to your browser request).
- Retries are minimal; check console output for [WARN] lines if any URL fails.
- This mode skips launching a browser and extensions.



## 11) .env convenience
You can place a .env file in the project root to set environment variables automatically.
This repository auto-loads .env at startup, without extra dependencies.

Common keys:
- MYMIND_COOKIES: Full cookie string from your browser, e.g. _cid=...; _jwt=...
- MYMIND_JWT: JWT token alone; the app will send it as Cookie: _jwt=<token>

Notes:
- .env is already git-ignored in this repo; keep your credentials private.
- Variables already present in the environment are not overridden by .env unless explicitly coded otherwise.
