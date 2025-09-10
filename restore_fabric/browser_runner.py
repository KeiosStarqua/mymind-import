from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional

from typing import TYPE_CHECKING, Any

from .bookmarks import wait_ready

if TYPE_CHECKING:
    from playwright.sync_api import BrowserContext  # pragma: no cover
else:
    BrowserContext = Any  # type: ignore


@dataclass
class RunConfig:
    wait_ms: int = 5000
    retries: int = 0
    backoff_ms: int = 800
    dom_timeout_ms: int = 30000
    post_focus_ms: int = 0  # extra wait after focusing body (in addition to wait_ready)
    verbose: bool = True
    dry_run: bool = False


class RunSummary:
    def __init__(self, total: int, ok: int, failed: int) -> None:
        self.total = total
        self.ok = ok
        self.failed = failed

    def __repr__(self) -> str:
        return f"RunSummary(total={self.total}, ok={self.ok}, failed={self.failed})"


def _focus_body(page) -> None:
    try:
        page.evaluate("document.body && document.body.focus && document.body.focus()")
    except Exception:
        # Ignore focus errors
        pass


def run_urls(
    context: BrowserContext,
    urls: Iterable[str],
    save_cb: Callable[[], None],
    config: Optional[RunConfig] = None,
) -> RunSummary:
    """
    Iterate provided URLs using a single page in the given persistent context, and
    trigger a save callback (e.g., MyMind OS-level hotkey) per page.

    Returns a RunSummary with counts for CI-friendly usage.
    """
    cfg = config or RunConfig()

    # Dry run just prints URLs and returns
    items = list(urls)
    if cfg.dry_run:
        if cfg.verbose:
            for i, u in enumerate(items, 1):
                print(f"[DRY] {i:03} -> {u}")
        return RunSummary(total=len(items), ok=0, failed=0)

    page = context.new_page()
    page.bring_to_front()

    ok = 0
    failed = 0

    for idx, u in enumerate(items, 1):
        attempt = 0
        while True:
            try:
                page.goto(u, wait_until="domcontentloaded")
                wait_ready(page, cfg.dom_timeout_ms)
                _focus_body(page)
                if cfg.post_focus_ms > 0:
                    page.wait_for_timeout(cfg.post_focus_ms)
                save_cb()
                page.wait_for_timeout(cfg.wait_ms)
                ok += 1
                if cfg.verbose:
                    print(f"[{idx:03}] Hotkey OK -> {u}")
                break
            except Exception as e:
                attempt += 1
                if attempt <= cfg.retries:
                    if cfg.verbose:
                        print(f"[WARN] URL #{idx} retry {attempt}/{cfg.retries}: {u} -> {e}")
                    page.wait_for_timeout(cfg.backoff_ms * attempt)
                    continue
                failed += 1
                if cfg.verbose:
                    print(f"[WARN] URL #{idx} FAILED: {u} -> {e}")
                break

    if cfg.verbose:
        print(f"[i] Finished. Total={len(items)}, OK={ok}, Failed={failed}")

    return RunSummary(total=len(items), ok=ok, failed=failed)


__all__ = ["RunConfig", "RunSummary", "run_urls"]
