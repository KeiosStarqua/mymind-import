from typing import List


def extract_urls_in_dt(page) -> List[str]:
    """
    Trích href của mọi thẻ <a> nằm trong <dt>.
    """
    return page.evaluate(
        """
() => {
  const out = [];
  document.querySelectorAll('dt a[href]').forEach(a => {
    const href = a.getAttribute('href');
    if (href) out.push(href);
  });
  return out;
}
"""
    )


def normalize_filter(urls: List[str]) -> List[str]:
    seen = set()
    out = []
    for u in urls:
        if not u:
            continue
        s = u.strip()
        if not s or s.startswith("#") or s.lower().startswith("javascript:"):
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def wait_ready(page, timeout_ms: int = 10000):
    page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
    page.wait_for_timeout(350)
