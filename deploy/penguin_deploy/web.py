"""One JSON request over HTTPS (`send`), or one whose answer is any bytes (`fetch`), on Python's standard library, naming itself: Cloudflare refuses
Python's default user agent (SEEN, docs/orchestration/phase-3/trials/railway.md, D)."""

import http.client
import json
import time
import urllib.error
import urllib.request

USER_AGENT = "penguinslicer-deploy/1"
TIMEOUT_S = 60
#: How long `fetch` waits for an answer, or for its next bytes, and for the whole of it
#: (*proposed*).
FETCH_TIMEOUT_S = 10
FETCH_WHOLE_S = 300


class WebError(Exception):
    """A request that failed: `status` (None when nothing answered) and the answer's text,
    which never holds a secret the commands sent (they send secrets only in bodies)."""

    def __init__(self, status, text):
        self.status, self.text = status, text
        super().__init__(f"answered {status}: {text[:300]}" if status else text)


def send(method, url, *, headers=None, body=None, opener=urllib.request.urlopen,
         on_headers=None, timeout=TIMEOUT_S):
    """The answer's JSON; `on_headers(headers)` is given the answer's headers first.
    `opener` is replaced in tests."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, method=method, headers={
        "User-Agent": USER_AGENT, "Content-Type": "application/json", **(headers or {})})
    try:
        with opener(request, timeout=timeout) as answer:
            if on_headers is not None:
                on_headers(getattr(answer, "headers", None) or {})
            return json.loads(answer.read() or b"null")
    except urllib.error.HTTPError as exc:
        raise WebError(exc.code, exc.read().decode("utf-8", "replace")) from None
    except (urllib.error.URLError, OSError) as exc:
        raise WebError(None, f"{method} {url.split('?')[0]}: {exc}") from None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is an answer to read, never followed: Python's own following would send the
    request's `Authorization` on to the other host."""

    def redirect_request(self, *_given):
        return None


_open = urllib.request.build_opener(_NoRedirect).open


def fetch(method, url, *, limit, headers=None, body=None, opener=_open, clock=time.monotonic):
    """`(status, headers, bytes)` of any answer, a refusal or a redirect among them. `WebError`
    when nothing answered, or when the answer is larger than `limit` or too slow."""
    where = f"{method} {url.split('?')[0]}"
    end = clock() + FETCH_WHOLE_S
    request = urllib.request.Request(
        url, data=None if body is None else json.dumps(body).encode(), method=method,
        headers={"User-Agent": USER_AGENT,
                 **({} if body is None else {"Content-Type": "application/json"}),
                 **(headers or {})})
    try:
        try:
            answer = opener(request, timeout=FETCH_TIMEOUT_S)
            status = answer.status
        except urllib.error.HTTPError as refused:
            answer, status = refused, refused.code
        with answer:
            data = bytearray()
            while piece := answer.read1(1 << 16):
                data += piece
                if len(data) > limit:
                    raise WebError(None, f"{where}: the answer is larger than {limit} bytes")
                if clock() > end:
                    raise WebError(None, f"{where}: the answer took too long")
            return status, answer.headers, bytes(data)
    except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
        raise WebError(None, f"{where}: {exc}") from None
