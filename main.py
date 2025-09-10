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
import logging
import builtins
from pathlib import Path
from urllib.parse import urlsplit

from restore_fabric.os_utils import load_env_from_project_root


def _setup_logging_once() -> None:
    """Initialize file logging and wrap builtins.print to also log.

    This is idempotent and safe to run on import. It appends to .log in the
    project root, with timestamps. Console output remains unchanged.
    """
    if getattr(_setup_logging_once, "_done", False):
        return

    log_path = Path(__file__).resolve().parent / ".log"

    logger = logging.getLogger("restore_fabric_app")
    logger.setLevel(logging.INFO)
    logger.propagate = False  # avoid duplicate logs to root

    # Add a single FileHandler pointing to .log if not already present
    need_fh = True
    for h in list(logger.handlers):
        if isinstance(h, logging.FileHandler):
            # If handler already targets the same file, reuse it
            try:
                if getattr(h, "baseFilename", None) and Path(getattr(h, "baseFilename")).resolve() == log_path.resolve():
                    need_fh = False
                    break
            except Exception:
                pass
    if need_fh:
        fh = logging.FileHandler(log_path, mode="a", encoding="utf-8")
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    # Wrap builtins.print so messages are also logged at INFO level
    if not hasattr(builtins, "_orig_print"):
        builtins._orig_print = builtins.print  # type: ignore[attr-defined]

    orig_print = builtins._orig_print  # type: ignore[attr-defined]

    def print_wrapper(*args, sep: str = " ", end: str = "\n", file=None, flush: bool = False):
        try:
            msg = sep.join(str(a) for a in args)
            # Log without trailing end to keep one line per print call
            logger.info(msg)
        except Exception:
            # Never block printing due to logging error
            pass
        return orig_print(*args, sep=sep, end=end, file=file, flush=flush)

    if builtins.print is not print_wrapper:
        builtins.print = print_wrapper  # type: ignore[assignment]

    _setup_logging_once._done = True  # type: ignore[attr-defined]
    try:
        logger.info("Logging initialized")
    except Exception:
        pass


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


# Initialize logging and load .env as soon as module is imported
_setup_logging_once()
try:
    load_env_from_project_root()
except Exception:
    pass

if __name__ == "__main__":
    _dispatch()
