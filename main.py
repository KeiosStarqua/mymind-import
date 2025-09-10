# main.py — thin wrapper around restore_fabric module
# pip install playwright pytest-playwright
# python -m playwright install
# Chạy: python main.py "file:///C:/Users/taqua/Downloads/Fabric%20Export%201757337198203/Bookmarks.html"
# Hoặc: EDGE_PROFILE_DIR="C:\\Users\\you\\AppData\\Local\\Microsoft\\Edge\\User Data" python main.py

from restore_fabric import main as _main

if __name__ == "__main__":
    _main()
