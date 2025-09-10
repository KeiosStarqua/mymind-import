import os
import platform
from pathlib import Path
from urllib.parse import quote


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


# ---- Simple .env loader (no third-party deps) ----

def load_env_file(path: Path, override: bool = False) -> None:
    """Load KEY=VALUE lines from a .env-like file.

    - Lines starting with '#' or blank lines are ignored.
    - Does not override existing environment variables unless override=True.
    - Quotes around values are stripped if present.
    """
    try:
        if not path.exists():
            return
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            # strip optional quotes
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            if not override and key in os.environ:
                continue
            os.environ[key] = val
    except Exception:
        # Never crash app due to .env parsing issues
        pass


def load_env_from_project_root(override: bool = False) -> None:
    """Load .env from the repository root (parent of this file's parent)."""
    try:
        root = Path(__file__).resolve().parents[1]
        load_env_file(root / ".env", override=override)
    except Exception:
        pass
