"""One JSON request over HTTPS, on Python's standard library, naming itself: Cloudflare refuses
Python's default user agent (SEEN, docs/orchestration/phase-3/trials/railway.md, D)."""

import json
import urllib.error
import urllib.request

USER_AGENT = "penguinslicer-deploy/1"
TIMEOUT_S = 60


class WebError(Exception):
    """A request that failed: `status` (None when nothing answered) and the answer's text,
    which never holds a secret the commands sent (they send secrets only in bodies)."""

    def __init__(self, status, text):
        self.status, self.text = status, text
        super().__init__(f"answered {status}: {text[:300]}" if status else text)


def send(method, url, *, headers=None, body=None, opener=urllib.request.urlopen,
         on_headers=None):
    """The answer's JSON; `on_headers(headers)` is given the answer's headers first.
    `opener` is replaced in tests."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, method=method, headers={
        "User-Agent": USER_AGENT, "Content-Type": "application/json", **(headers or {})})
    try:
        with opener(request, timeout=TIMEOUT_S) as answer:
            if on_headers is not None:
                on_headers(getattr(answer, "headers", None) or {})
            return json.loads(answer.read() or b"null")
    except urllib.error.HTTPError as exc:
        raise WebError(exc.code, exc.read().decode("utf-8", "replace")) from None
    except (urllib.error.URLError, OSError) as exc:
        raise WebError(None, f"{method} {url.split('?')[0]}: {exc}") from None
