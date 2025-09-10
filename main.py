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

    first = args[0]
    # Optional explicit source flag
    if first.startswith("--source="):
        source = first.split("=", 1)[1].strip().lower()
        path = args[1] if len(args) > 1 else None
    else:
        path = first
        source = "raindrop" if _is_csv_target(path) else "fabric"

    # We patch sys.argv so submodule mains can read their expected argv[1]
    old_argv = sys.argv[:]
    try:
        if source == "raindrop":
            from restore_raindrop import main as raindrop_main
            sys.argv = [old_argv[0]] + ([path] if path else [])
            return raindrop_main()
        else:
            from restore_fabric import main as fabric_main
            sys.argv = [old_argv[0]] + ([path] if path else [])
            return fabric_main()
    finally:
        sys.argv = old_argv


if __name__ == "__main__":
    _dispatch()
