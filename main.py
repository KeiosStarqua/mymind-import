# main.py — generic dispatcher for Fabric HTML and Raindrop CSV
# pip install playwright pytest-playwright
# python -m playwright install
# Examples:
#   python main.py                               -> default Fabric flow
#   python main.py path\to\Bookmarks.html        -> Fabric
#   python main.py file:///C:/.../Bookmarks.html -> Fabric
#   python main.py path\to\raindrop-export.csv   -> Raindrop
#   python main.py --source=raindrop              -> Raindrop (default CSV)
#   python main.py --source=raindrop path\to.csv -> Raindrop (specified CSV)

import sys
from urllib.parse import urlsplit


def _is_csv_target(arg: str) -> bool:
    try:
        s = arg.strip()
        if s.lower().startswith("file://"):
            p = urlsplit(s).path or ""
            return p.lower().endswith(".csv")
        return s.lower().endswith(".csv")
    except Exception:
        return False


def _dispatch():
    args = sys.argv[1:]
    # No args -> keep old behavior (Fabric default)
    if not args:
        from restore_fabric import main as fabric_main
        return fabric_main()

    # Extract optional flags we want to pass through (currently --directly) but
    # ignore them for source detection
    passthrough_flags: list[str] = []
    filtered_positionals: list[str] = []
    source = None

    for a in args:
        if a.startswith("--source="):
            source = a.split("=", 1)[1].strip().lower()
        elif a == "--directly":
            passthrough_flags.append(a)
        elif a.startswith("--"):
            # Unknown flag -> pass through to submodule unchanged
            passthrough_flags.append(a)
        else:
            filtered_positionals.append(a)

    path = filtered_positionals[0] if filtered_positionals else None
    if source is None:
        if path and _is_csv_target(path):
            source = "raindrop"
        else:
            source = "fabric"

    # We patch sys.argv so submodule mains can read their expected argv
    old_argv = sys.argv[:]
    try:
        if source == "raindrop":
            from restore_raindrop import main as raindrop_main
            # Pass through flags (e.g., --directly) and optional path
            new_argv = [old_argv[0]] + passthrough_flags + ([path] if path else [])
            sys.argv = new_argv
            return raindrop_main()
        else:
            from restore_fabric import main as fabric_main
            # Fabric doesn't currently recognize --directly; do not pass flags
            sys.argv = [old_argv[0]] + ([path] if path else [])
            return fabric_main()
    finally:
        sys.argv = old_argv


if __name__ == "__main__":
    _dispatch()
