"""A fake of Cloudflare R2's S3-compatible interface, for the R2 form of the bucket interface
(penguin_front/r2.py): the five calls the front server makes, on any number of buckets held
in memory, as a WSGI application. The fast suite reaches it in process (`transport()`, no
socket); the check of the front server's image serves it on a port (`python r2_fake.py`).

Each behaviour is marked by where it comes from. SEEN: what the real R2 did in the trial of
Sat 2026-12-05 (docs/orchestration/phase-3/trials/r2.md). DOCUMENTED: what Cloudflare's
documentation says (docs/orchestration/phase-3/research/cloudflare-docs-brief.md). BELIEVED:
neither; S3's documented behaviour taken to be R2's, the first suspect when R2 disagrees. The
calibration run (`make -C front test-r2`) runs the bucket interface's tests against a real
bucket to show where it does.

- PutObject with `If-None-Match: *` on a key that exists: 412, nothing written. SEEN.
- PutObject with `If-Match: <ETag>`: written when it is the current ETag; 412 when it is
  not, or when the key does not exist; nothing written on a 412. SEEN.
- The conditional check and the write are one step (`_lock`). DOCUMENTED ("evaluated
  atomically").
- A conditional write racing another on the same key: S3 may answer 409; not played unless a
  test asks (`conflict_next`). BELIEVED.
- The ETag: the MD5 of the contents in hexadecimal, quoted. SEEN (single-part).
- A listing (ListObjectsV2) shows a key written the moment before. SEEN. Its keys are in
  byte order, at most `max-keys` an answer, with `IsTruncated` and `NextContinuationToken`.
  BELIEVED.
- CopyObject of a key onto itself: 200, with or without `x-amz-metadata-directive:
  REPLACE`, and the stored time moves to the copy's moment. SEEN. Its answer's XML
  (`CopyObjectResult` with `LastModified`, `ETag`): BELIEVED. A copy of a key that is not
  there: 404 `NoSuchKey`. BELIEVED.
- GetObject: 200 with `ETag`, `Content-Length` and `Last-Modified` (an HTTP date, to the
  second); 404 `NoSuchKey` for a key not there. BELIEVED.
- DeleteObject: 204, whether or not the key was there. BELIEVED.
- The listing's `LastModified`: ISO 8601 in UTC to the millisecond. BELIEVED.
- A request whose signature does not verify: 403 `SignatureDoesNotMatch`; an unknown key id
  403 `InvalidAccessKeyId`; a body whose SHA-256 is not the one signed 400
  `XAmzContentSHA256Mismatch`. BELIEVED (S3's codes); that R2 checks the signature at all is
  DOCUMENTED.
- A credential limited to named buckets, and to reading only: DOCUMENTED (the owner makes
  them so). A request past its limit answered 403 `AccessDenied`: BELIEVED (S3's code);
  played when a test gives `scopes`.
- One write a second to one key, past which 429: DOCUMENTED; played only when a test asks
  (`fail_next`), since the fake's writes take no real time.
"""

import hashlib
import hmac
import sys
import threading
from datetime import datetime, timezone
from email.utils import formatdate
from pathlib import Path
from urllib.parse import parse_qsl, quote, unquote
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from penguin_front.r2 import sign  # noqa: E402

NS = "http://s3.amazonaws.com/doc/2006-03-01/"


class _Object:
    def __init__(self, body, moment):
        self.body = body
        self.etag = hashlib.md5(body).hexdigest()
        self.moment = moment


def _iso(moment):
    return datetime.fromtimestamp(moment, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + \
        f"{int(round(moment * 1000)) % 1000:03d}Z"


class FakeR2:
    """Buckets of objects in memory, served as R2's S3 interface signs and answers them.

    `clock` dates each store (the test's fake clock, or a real one); `credentials` maps each
    access key id the fake accepts to its secret."""

    def __init__(self, clock, credentials, *, buckets=("state", "log"), scopes=None):
        self.clock = clock
        self.credentials = dict(credentials)
        #: {access key id: (the buckets it may reach, whether it may write)}; a key id not
        #: named reaches every bucket and writes. DOCUMENTED: an R2 credential is limited to
        #: named buckets and to "Object Read only" or "Object Read & Write"
        #: (research/cloudflare-docs-brief.md). BELIEVED: a request past it is 403
        #: `AccessDenied`, as S3 answers.
        self.scopes = dict(scopes or {})
        self.buckets = {name: {} for name in buckets}
        self.requests = []
        self._lock = threading.Lock()
        self._faults = []
        self._conflicts = 0
        #: The most keys one listing answer holds (S3's is 1,000); a test lowers it to see
        #: the listing read across answers.
        self.page = 1000

    # What a test can make the fake do.

    def fail_next(self, status, code="InternalError", count=1):
        """The next `count` requests are answered `status` with `code`, and do nothing."""
        self._faults.extend([(status, code)] * count)

    def conflict_next(self):
        """The next conditional write is answered 409, as S3 answers one racing another."""
        self._conflicts += 1

    def transport(self):
        """An `httpx` transport that reaches this fake in process."""
        import httpx

        return httpx.WSGITransport(app=self)

    def keys(self, bucket):
        with self._lock:
            return sorted(self.buckets[bucket])

    # The interface.

    def __call__(self, environ, start_response):
        status, headers, body = self._answer(environ)
        start_response(status, headers)
        return [body]

    def _answer(self, environ):
        method = environ["REQUEST_METHOD"]
        raw = environ.get("REQUEST_URI") or environ.get("RAW_URI")
        path = raw.split("?", 1)[0] if raw else quote(environ.get("PATH_INFO", ""),
                                                       safe="/-_.~")
        query = dict(parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True))
        headers = {key[5:].replace("_", "-").lower(): value
                   for key, value in environ.items() if key.startswith("HTTP_")}
        for key in ("CONTENT_LENGTH", "CONTENT_TYPE"):
            if environ.get(key):
                headers[key.replace("_", "-").lower()] = environ[key]
        length = int(environ.get("CONTENT_LENGTH") or 0)
        body = environ["wsgi.input"].read(length) if length else b""
        self.requests.append((method, path, query, headers))
        if self._faults:
            status, code = self._faults.pop(0)
            return self._error(status, code)
        refused = self._refused(method, path, query, headers, body)
        if refused is not None:
            return refused
        parts = unquote(path).lstrip("/").split("/", 1)
        bucket = parts[0]
        key_id = headers.get("authorization", "").split("Credential=", 1)[-1].split("/", 1)[0]
        if key_id in self.scopes:
            reach, writes = self.scopes[key_id]
            if bucket not in reach or (method in ("PUT", "DELETE") and not writes):
                return self._error(403, "AccessDenied")
        if bucket not in self.buckets:
            return self._error(404, "NoSuchBucket")
        if len(parts) == 1 or parts[1] == "":
            if method == "GET" and query.get("list-type") == "2":
                return self._list(bucket, query)
            return self._error(400, "InvalidRequest")
        key = parts[1]
        if method == "PUT" and "x-amz-copy-source" in headers:
            return self._copy(bucket, key, headers["x-amz-copy-source"])
        if method == "PUT":
            return self._put(bucket, key, headers, body)
        if method in ("GET", "HEAD"):
            return self._get(bucket, key, method)
        if method == "DELETE":
            with self._lock:
                self.buckets[bucket].pop(key, None)
            return "204 No Content", [], b""
        return self._error(405, "MethodNotAllowed")

    def _refused(self, method, path, query, headers, body):
        """The signature checked as R2 checks it (believed: S3's), or None when it holds."""
        auth = headers.get("authorization", "")
        try:
            algorithm, rest = auth.split(" ", 1)
            fields = dict(part.strip().split("=", 1) for part in rest.split(","))
            key_id, day, region, service, _end = fields["Credential"].split("/")
            names = fields["SignedHeaders"].split(";")
        except (ValueError, KeyError):
            return self._error(403, "AccessDenied")
        if algorithm != "AWS4-HMAC-SHA256" or key_id not in self.credentials:
            return self._error(403, "InvalidAccessKeyId")
        payload = headers.get("x-amz-content-sha256", "")
        if payload != hashlib.sha256(body).hexdigest():
            return self._error(400, "XAmzContentSHA256Mismatch")
        try:
            signed = {name: headers[name] for name in names}
        except KeyError:
            return self._error(403, "SignatureDoesNotMatch")
        expected = sign(method, path, query, signed, payload, access_key_id=key_id,
                        secret_access_key=self.credentials[key_id],
                        moment=headers.get("x-amz-date", ""), region=region, service=service)
        if not hmac.compare_digest(expected, auth) or not headers.get(
                "x-amz-date", "").startswith(day):
            return self._error(403, "SignatureDoesNotMatch")
        return None

    def _put(self, bucket, key, headers, body):
        condition = ("if-match" in headers) or ("if-none-match" in headers)
        with self._lock:
            if condition and self._conflicts:
                self._conflicts -= 1
                return self._error(409, "ConditionalRequestConflict")
            current = self.buckets[bucket].get(key)
            if headers.get("if-none-match") == "*" and current is not None:
                return self._error(412, "PreconditionFailed")
            if "if-match" in headers and (current is None or headers["if-match"].strip()
                                          != f'"{current.etag}"'):
                return self._error(412, "PreconditionFailed")
            stored = _Object(body, self.clock.now())
            self.buckets[bucket][key] = stored
        return "200 OK", [("ETag", f'"{stored.etag}"')], b""

    def _copy(self, bucket, key, source):
        source_bucket, _, source_key = unquote(source).lstrip("/").partition("/")
        with self._lock:
            found = self.buckets.get(source_bucket, {}).get(source_key)
            if found is None:
                return self._error(404, "NoSuchKey")
            stored = _Object(found.body, self.clock.now())
            self.buckets[bucket][key] = stored
        body = (f'<?xml version="1.0" encoding="UTF-8"?><CopyObjectResult xmlns="{NS}">'
                f"<LastModified>{_iso(stored.moment)}</LastModified>"
                f"<ETag>&quot;{stored.etag}&quot;</ETag></CopyObjectResult>").encode()
        return "200 OK", [("Content-Type", "application/xml")], body

    def _get(self, bucket, key, method):
        with self._lock:
            found = self.buckets[bucket].get(key)
        if found is None:
            return self._error(404, "NoSuchKey")
        headers = [("ETag", f'"{found.etag}"'), ("Content-Length", str(len(found.body))),
                   ("Last-Modified", formatdate(found.moment, usegmt=True))]
        return "200 OK", headers, found.body if method == "GET" else b""

    def _list(self, bucket, query):
        prefix = query.get("prefix", "")
        page = min(int(query.get("max-keys", "1000")), self.page)
        after = query.get("continuation-token", "")
        with self._lock:
            names = sorted((k for k in self.buckets[bucket] if k.startswith(prefix)),
                           key=lambda k: k.encode())
            names = [k for k in names if k.encode() > after.encode()] if after else names
            shown = names[:page]
            items = [(k, self.buckets[bucket][k]) for k in shown]
        truncated = len(names) > page
        contents = "".join(
            f"<Contents><Key>{escape(k)}</Key><LastModified>{_iso(o.moment)}</LastModified>"
            f"<ETag>&quot;{o.etag}&quot;</ETag><Size>{len(o.body)}</Size>"
            "<StorageClass>STANDARD</StorageClass></Contents>" for k, o in items)
        token = f"<NextContinuationToken>{escape(shown[-1])}</NextContinuationToken>" \
            if truncated else ""
        body = (f'<?xml version="1.0" encoding="UTF-8"?><ListBucketResult xmlns="{NS}">'
                f"<Name>{bucket}</Name><Prefix>{escape(prefix)}</Prefix>"
                f"<KeyCount>{len(items)}</KeyCount><MaxKeys>{page}</MaxKeys>"
                f"<IsTruncated>{'true' if truncated else 'false'}</IsTruncated>{token}"
                f"{contents}</ListBucketResult>").encode()
        return "200 OK", [("Content-Type", "application/xml")], body

    @staticmethod
    def _error(status, code):
        reasons = {400: "Bad Request", 403: "Forbidden", 404: "Not Found",
                   405: "Method Not Allowed", 409: "Conflict", 412: "Precondition Failed",
                   429: "Too Many Requests", 500: "Internal Server Error",
                   503: "Service Unavailable"}
        body = (f'<?xml version="1.0" encoding="UTF-8"?><Error><Code>{code}</Code>'
                f"<Message>{code}</Message></Error>").encode()
        return f"{status} {reasons.get(status, 'Error')}", \
            [("Content-Type", "application/xml")], body


def main(argv):  # pragma: no cover - the image's check runs it as a server
    """Serve the fake on 127.0.0.1 (or `--host`) at `--port` (0: one the system chooses),
    with the buckets `state` and `log` and one credential, on the real clock; print the port
    on a line of its own once listening."""
    import argparse
    import time

    from werkzeug.serving import make_server

    parser = argparse.ArgumentParser(description=main.__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--access-key-id", default="fake-r2-key-id")
    parser.add_argument("--secret-access-key", default="fake-r2-secret")
    args = parser.parse_args(argv)

    class Clock:
        @staticmethod
        def now():
            return time.time()

    fake = FakeR2(Clock(), {args.access_key_id: args.secret_access_key})
    server = make_server(args.host, args.port, fake, threaded=True)
    print(server.server_port, flush=True)
    server.serve_forever()


if __name__ == "__main__":  # pragma: no cover
    main(sys.argv[1:])
