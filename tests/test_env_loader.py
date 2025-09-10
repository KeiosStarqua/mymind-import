from pathlib import Path
import os
from restore_fabric.os_utils import load_env_file


def test_load_env_file_sets_vars(tmp_path: Path, monkeypatch):
    envfile = tmp_path / ".env"
    envfile.write_text("""
# comment
FOO=bar
BAZ = qux
QUOTED1="hello world"
QUOTED2='bye world'

    """.strip(), encoding="utf-8")

    # Ensure clean
    for k in ["FOO", "BAZ", "QUOTED1", "QUOTED2"]:
        monkeypatch.delenv(k, raising=False)

    load_env_file(envfile)

    assert os.environ.get("FOO") == "bar"
    assert os.environ.get("BAZ") == "qux"
    assert os.environ.get("QUOTED1") == "hello world"
    assert os.environ.get("QUOTED2") == "bye world"


def test_load_env_file_no_override(tmp_path: Path, monkeypatch):
    envfile = tmp_path / ".env"
    envfile.write_text("EXISTING=new\n", encoding="utf-8")

    monkeypatch.setenv("EXISTING", "old")
    load_env_file(envfile, override=False)
    # Should not override existing
    assert os.environ.get("EXISTING") == "old"


def test_load_env_file_override(tmp_path: Path, monkeypatch):
    envfile = tmp_path / ".env"
    envfile.write_text("EXISTING=new\n", encoding="utf-8")

    monkeypatch.setenv("EXISTING", "old")
    load_env_file(envfile, override=True)
    assert os.environ.get("EXISTING") == "new"