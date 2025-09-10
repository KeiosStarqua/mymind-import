import os
from restore_raindrop import _parse_args, _build_note_payload, _mymind_api_headers


def test_parse_args_call_api_flag():
    directly, call_api, path = _parse_args(["--call-api", "C:/x.csv"])  # type: ignore[name-defined]
    assert directly is False
    assert call_api is True
    assert path == "C:/x.csv"


def test_build_note_payload_structure():
    url = "https://example.com/"
    payload = _build_note_payload(url)  # type: ignore[name-defined]
    assert payload["type"] == "Note"
    assert payload["title"] == ""
    prose = payload["prose"]
    assert prose["type"] == "doc"
    para = prose["content"][0]
    text = para["content"][0]
    assert text["text"] == url
    marks = text["marks"][0]
    assert marks["type"] == "link"
    assert marks["attrs"]["href"] == url


def test_headers_prefer_cookies(monkeypatch):
    monkeypatch.setenv("MYMIND_COOKIES", "_cid=abc; _jwt=xyz")
    monkeypatch.delenv("MYMIND_JWT", raising=False)
    h = _mymind_api_headers(os.environ.get("MYMIND_JWT"), os.environ.get("MYMIND_COOKIES"))  # type: ignore[name-defined]
    assert h["Cookie"] == "_cid=abc; _jwt=xyz"


essential_jwt = "header.payload.sig"


def test_headers_cookie_from_jwt(monkeypatch):
    monkeypatch.delenv("MYMIND_COOKIES", raising=False)
    monkeypatch.setenv("MYMIND_JWT", essential_jwt)
    h = _mymind_api_headers(os.environ.get("MYMIND_JWT"), os.environ.get("MYMIND_COOKIES"))  # type: ignore[name-defined]
    assert h["Cookie"] == f"_jwt={essential_jwt}"
