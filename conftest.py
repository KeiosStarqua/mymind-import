from pathlib import Path
import os
import sys
import pytest
from playwright.sync_api import sync_playwright

def _default_edge_profile_dir() -> Path:
    """
    Trả về user-data-dir mặc định của Edge tùy hệ điều hành.
    - Windows: %LOCALAPPDATA%/Microsoft/Edge/User Data
    - Linux:   ~/.config/microsoft-edge
    - macOS:   ~/Library/Application Support/Microsoft Edge
    Có thể override bằng biến môi trường EDGE_PROFILE_DIR.
    """
    env_override = os.environ.get("EDGE_PROFILE_DIR")
    if env_override:
        return Path(env_override).expanduser()

    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA", "")
        return Path(base) / "Microsoft" / "Edge" / "User Data"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Microsoft Edge"
    else:
        # Linux
        return Path.home() / ".config" / "microsoft-edge"

@pytest.fixture(scope="session")
def edge_context():
    """
    Mở Edge (channel='msedge') với persistent context trỏ vào profile thật (user-data-dir).
    Nhờ đó các extension đã cài trong profile này sẽ sẵn sàng.
    Lưu ý: Playwright KHÔNG attach vào instance Edge đang chạy,
    mà mở một tiến trình mới dùng cùng profile (an toàn và ổn định hơn).
    """
    user_data_dir = _default_edge_profile_dir()
    if not user_data_dir.exists():
        raise RuntimeError(
            f"Không tìm thấy Edge profile dir: {user_data_dir}\n"
            "Hãy set biến môi trường EDGE_PROFILE_DIR trỏ đúng thư mục profile bạn muốn dùng."
        )

    with sync_playwright() as p:
        browser = p.chromium
        # Dùng channel=msedge để chạy đúng Microsoft Edge
        context = browser.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            channel="msedge",
            headless=False,                # để bạn thấy trình duyệt mở
            args=[
                # Cho phép extension trong automation
                "--disable-blink-features=AutomationControlled",
            ],
        )
        try:
            yield context
        finally:
            context.close()

@pytest.fixture()
def page(edge_context):
    page = edge_context.new_page()
    yield page
    page.close()
