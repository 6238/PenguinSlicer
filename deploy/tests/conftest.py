"""The guard that keeps this suite from real Sentry (the plan, decision 24).

The shells the suite runs in hold `SENTRY_AUTH_TOKEN`, which reaches the organisation the
statbotics mirror shares. So for every test: the token and every `PENGUIN_SENTRY_*` variable
are removed from the process's environment, and the default opener of every request
(`urllib.request.urlopen`, which `web.send` and `sentry.SentryApi` use unless given another)
raises before anything leaves the process, as does `web.fetch`'s own (GitHub and the download
addresses). Every Sentry client in a test is given FakeSentry
as its opener, its host and its DSN (tests/fakes.py). `BLOCKED` records each request the
guard stopped, for `tests/test_no_real_sentry.py`.
"""

import os
import urllib.request

import pytest

from penguin_deploy import web

BLOCKED = []


class RealNetworkRefused(OSError):
    """A test asked the real network: the guard stopped it. An `OSError`, as a network that
    does not answer raises, so the command under test meets it where it meets an outage."""


def _refuse(request, *args, **kwargs):
    url = getattr(request, "full_url", request)
    BLOCKED.append(url)
    raise RealNetworkRefused(f"the suite reaches nothing outside this process: {url!r}")


@pytest.fixture(autouse=True)
def no_real_sentry(monkeypatch):
    for name in list(os.environ):
        if name in ("GH_TOKEN", "SENTRY_AUTH_TOKEN", "SENTRY_ORG", "SENTRY_HOST") \
                or name.startswith("PENGUIN_SENTRY_"):
            monkeypatch.delenv(name)
    monkeypatch.setattr(urllib.request, "urlopen", _refuse)
    monkeypatch.setitem(web.send.__kwdefaults__, "opener", _refuse)
    monkeypatch.setitem(web.fetch.__kwdefaults__, "opener", _refuse)
    yield
