from restore_fabric.browser_runner import run_urls, RunConfig


class FakePage:
    def __init__(self):
        self.attempts = {}
        self.focused = False
        self.front = False

    def bring_to_front(self):
        self.front = True

    def goto(self, url, wait_until=None):
        c = self.attempts.get(url, 0)
        # Simulate transient error for 'retry-me' only once
        if 'retry-me' in url and c == 0:
            self.attempts[url] = c + 1
            raise Exception('net::ERR_FAILED')
        # Simulate permanent failure for 'fail-me'
        if 'fail-me' in url:
            self.attempts[url] = c + 1
            raise Exception('net::ERR_ABORTED')
        self.attempts[url] = c + 1
        return None

    def evaluate(self, script):
        self.focused = True

    def wait_for_timeout(self, ms):
        return None

    def wait_for_load_state(self, state, timeout=None):
        return None


class FakeContext:
    def __init__(self):
        self.page = FakePage()

    def new_page(self):
        return self.page


class SaveCounter:
    def __init__(self):
        self.count = 0

    def __call__(self):
        self.count += 1


def test_run_urls_retries_and_summary():
    ctx = FakeContext()
    urls = [
        'https://ok-1',
        'https://retry-me',
        'https://fail-me',
    ]
    save = SaveCounter()
    summary = run_urls(ctx, urls, save_cb=save, config=RunConfig(wait_ms=0, retries=1, backoff_ms=0, dom_timeout_ms=100))
    assert summary.total == 3
    assert summary.ok == 2
    assert summary.failed == 1
    assert save.count == 2


def test_run_urls_dry_run():
    ctx = FakeContext()
    urls = ['https://a', 'https://b']
    save = SaveCounter()
    summary = run_urls(ctx, urls, save_cb=save, config=RunConfig(dry_run=True))
    assert summary.total == 2
    assert summary.ok == 0
    assert summary.failed == 0
    assert save.count == 0
