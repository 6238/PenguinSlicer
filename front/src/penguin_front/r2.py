"""The R2 form of the bucket interface (README-details.md, "The bucket interface"): the same
operations as the folder form (`buckets.FolderBucket`), over Cloudflare R2's S3-compatible
interface, for the state bucket and the log bucket when hosted.

Every request is signed with AWS Signature Version 4 (`sign`), written here on the standard
library's `hmac` and `hashlib` and sent with `httpx`, which the front server already uses:
the S3 interface needs only five calls (PutObject, GetObject, DeleteObject, CopyObject and
ListObjectsV2), so a client library of hundreds of calls, and its own HTTP stack, would be
the larger risk. The signing is held to AWS's own published examples (tests/test_r2.py).

- **The marker** is the object's ETag without its quotes (for a single-part object, the MD5
  of its contents in hexadecimal; seen on R2, Sat 2026-12-05). A conditional write sends it
  back quoted in `If-Match`; a create-only write sends `If-None-Match: *`; R2's `412` is
  `ConditionFailed` and nothing is written (seen). A marker of another form can match no
  object, so such a write is `ConditionFailed` without a request.
- **A write** is gathered first into a temporary file (in memory up to one piece, then on
  the disk), its SHA-256 signed, and sent whole as one PutObject with its length: so a
  source that fails halfway sends nothing and leaves the stored file as it was, a sliced
  file is never held whole in memory, and no multipart upload is ever begun. A single
  PutObject takes up to 5 GiB; the largest file written is a sliced file of 50 MB.
- **The store time** is R2's: `Last-Modified` of the listing (to the millisecond) and of a
  read (to the second). A copy onto itself is a new store and moves it (seen).
- **Abandoned writes:** since no multipart upload is begun, a write cut short leaves nothing
  in the bucket; `remove_abandoned` has nothing to remove and makes no request. Its
  temporary file is removed when the write ends, however it ends; one left by a process
  killed mid-write is in the container's own temporary folder, which a deploy replaces.
- **Failures:** no answer, an answer of `5xx`, `429` (R2 allows one write a second to one
  key), `403` (a credential refused) or anything else unexpected is `BucketUnavailable`,
  naming the call and the status, never the credential.
"""

import hashlib
import hmac
import re
import tempfile
import xml.etree.ElementTree as ElementTree
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx

from .requests_timing import untimed
from .buckets import (CHUNK_BYTES, BucketUnavailable, ConditionFailed, Entry, NotFound,
                      Stored, check_name, noting_writes, _next_piece, _pieces, _SourceFailed)

#: R2's region for the signature: R2 takes `auto` (`us-east-1` is read as the same).
REGION = "auto"
SERVICE = "s3"
#: How long a request waits to connect, or for the next bytes of an answer (*proposed*):
#: a bound against a hang, far above an honest answer from R2.
TIMEOUT_S = 60
#: The most keys one listing answer holds, S3's own figure.
LIST_PAGE = 1000
#: A marker as R2 gives it: hexadecimal digits, and for a multipart object `-<parts>`.
MARKER_FORM = re.compile(r"[0-9a-fA-F]{1,64}(-[0-9]{1,5})?")
#: The user agent of every request: a name of its own, since Cloudflare refuses a script's
#: default one (Python's `Python-urllib/x` was refused 403, error 1010, in the trial of
#: Sat 2026-12-05, docs/orchestration/phase-3/trials/railway.md, D).
USER_AGENT = "penguinslicer-front/1"
#: The SHA-256 of nothing, the payload hash of a request without a body.
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


def _hmac(key, text):
    return hmac.new(key, text.encode(), hashlib.sha256).digest()


def amz_date(moment):
    """The signature's form of a moment (seconds since the epoch): `20261205T170300Z`."""
    return datetime.fromtimestamp(moment, timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def canonical_query(query):
    """The query as the signature reads it: each name and value encoded but for the
    unreserved characters, sorted by name."""
    return "&".join(f"{quote(name, safe='-_.~')}={quote(value, safe='-_.~')}"
                    for name, value in sorted(query.items()))


def sign(method, path, query, headers, payload_sha256, *, access_key_id, secret_access_key,
         moment, region=REGION, service=SERVICE):
    """The `Authorization` header of a request signed with AWS Signature Version 4.

    `path` is the request's path as sent (already encoded); `query` a mapping of names to
    values; `headers` every header to sign, `host` and `x-amz-date` among them, by name in any
    case; `payload_sha256` the hexadecimal SHA-256 of the body; `moment` the `x-amz-date`'s
    moment in that form."""
    signed = {name.lower(): " ".join(str(value).split()) for name, value in headers.items()}
    names = ";".join(sorted(signed))
    canonical = "\n".join([method, path, canonical_query(query),
                           "".join(f"{name}:{signed[name]}\n" for name in sorted(signed)),
                           names, payload_sha256])
    day = moment[:8]
    scope = f"{day}/{region}/{service}/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", moment, scope,
                         hashlib.sha256(canonical.encode()).hexdigest()])
    key = _hmac(_hmac(_hmac(_hmac(f"AWS4{secret_access_key}".encode(), day), region),
                      service), "aws4_request")
    signature = hmac.new(key, to_sign.encode(), hashlib.sha256).hexdigest()
    return (f"AWS4-HMAC-SHA256 Credential={access_key_id}/{scope}, SignedHeaders={names}, "
            f"Signature={signature}")


def key_path(bucket, name):
    """The path of an object: the bucket, then the name encoded but for `/` and the
    unreserved characters, as the signature reads it."""
    return f"/{bucket}/{quote(name, safe='/-_.~')}"


def _local(tag):
    """An element's name without its namespace."""
    return tag.rsplit("}", 1)[-1]


def _children(element, name):
    return [child for child in element if _local(child.tag) == name]


def _text(element, name, default=None):
    found = _children(element, name)
    return (found[0].text or "") if found else default


def _iso_moment(text):
    """Seconds since the epoch of an ISO 8601 time in UTC, as R2 lists it
    (`2026-12-05T17:03:00.123Z`)."""
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


class R2Bucket:
    """One R2 bucket through its S3-compatible interface, with the operations of
    `buckets.FolderBucket` (README-details.md, "The bucket interface").

    `endpoint` is the account's address (`https://<account>.r2.cloudflarestorage.com`);
    `clock` the front server's, which dates each signature; `transport` an `httpx`
    transport, which the tests give to reach the fake of R2 without a socket."""

    #: The last write's outcome and the last write answered (`buckets.noting_writes`).
    last_write = last_answered_write = None
    #: Times each request, around it (requests_timing.Timing.out, set by the application):
    #: a record's as a call, a file written (a sliced file, a log file) as a store; none by
    #: default.
    timer = None

    def __init__(self, endpoint, bucket, access_key_id, secret_access_key, clock, *,
                 chunk_bytes=CHUNK_BYTES, transport=None, timeout_s=TIMEOUT_S):
        self.endpoint = endpoint.rstrip("/")
        self.bucket = bucket
        self.clock = clock
        self.chunk_bytes = chunk_bytes
        self._access_key_id = access_key_id
        self._secret_access_key = secret_access_key
        self._host = httpx.URL(self.endpoint).netloc.decode()
        self._client = httpx.Client(transport=transport, timeout=timeout_s,
                                    headers={"User-Agent": USER_AGENT})

    def __repr__(self):
        return f"R2Bucket({self.endpoint!r}, {self.bucket!r})"

    def close(self):
        self._client.close()

    # Sending one signed request.

    def _request(self, method, name=None, *, query=None, headers=None, body=b"",
                 payload_sha256=None, length=None, stream=False, what):
        path = key_path(self.bucket, name) if name is not None else f"/{self.bucket}"
        query = query or {}
        payload_sha256 = payload_sha256 or (hashlib.sha256(body).hexdigest()
                                            if isinstance(body, bytes) else EMPTY_SHA256)
        moment = amz_date(self.clock.now())
        signed = {"host": self._host, "x-amz-date": moment,
                  "x-amz-content-sha256": payload_sha256, **(headers or {})}
        if length is not None:
            signed["content-length"] = str(length)
        sent = dict(signed, authorization=sign(
            method, path, query, signed, payload_sha256, access_key_id=self._access_key_id,
            secret_access_key=self._secret_access_key, moment=moment))
        sent.pop("host")
        target = self.endpoint + path + (f"?{canonical_query(query)}" if query else "")
        kind, route = _operation(method, name, headers)
        with (self.timer or untimed)(kind, route, method) as timed:
            timed.bytes = length
            try:
                request = self._client.build_request(method, target, headers=sent,
                                                     content=body)
                answer = self._client.send(request, stream=stream)
            except httpx.HTTPError as exc:
                raise BucketUnavailable(f"{what}: R2 did not answer: {type(exc).__name__}: "
                                        f"{exc}") from None
            timed.status = answer.status_code
            return answer

    def _unavailable(self, answer, what):
        code = ""
        try:
            code = _text(ElementTree.fromstring(answer.read()), "Code", "") or ""
        except (ElementTree.ParseError, httpx.HTTPError):
            pass
        answer.close()
        return BucketUnavailable(f"{what}: R2 answered {answer.status_code}"
                                 + (f" {code}" if code else ""))

    # The operations.

    def open(self, name):
        check_name(name)
        what = f"reading {name}"
        answer = self._request("GET", name, stream=True, what=what)
        if answer.status_code == 404:
            answer.close()
            raise NotFound(name)
        if answer.status_code != 200:
            raise self._unavailable(answer, what)
        try:
            marker = _marker(answer.headers["etag"])
            size = int(answer.headers["content-length"])
            stored_at = parsedate_to_datetime(answer.headers["last-modified"]).timestamp()
        except (KeyError, ValueError, TypeError):
            answer.close()
            raise BucketUnavailable(f"{what}: R2's answer lacked its ETag, length or time")
        return Stored(_AnswerReader(answer, what), marker, size, stored_at, self.chunk_bytes)

    def get(self, name):
        with self.open(name) as stored:
            return stored.read(), stored.marker

    @noting_writes
    def put(self, name, data, *, if_marker=None, if_absent=False):
        check_name(name)
        what = f"writing {name}"
        headers = {}
        if if_marker is not None:
            if not isinstance(if_marker, str) or not MARKER_FORM.fullmatch(if_marker):
                raise ConditionFailed(f"{name}: no file has the marker given")
            headers["if-match"] = f'"{if_marker}"'
        if if_absent:
            headers["if-none-match"] = "*"
        with tempfile.SpooledTemporaryFile(max_size=self.chunk_bytes) as spool:
            digest, size = hashlib.sha256(), 0
            source = iter(_pieces(data, self.chunk_bytes))
            try:
                while (piece := _next_piece(source)) is not None:
                    digest.update(piece)
                    spool.write(piece)
                    size += len(piece)
            except _SourceFailed as exc:
                raise exc.__cause__ from None
            spool.seek(0)
            answer = self._request("PUT", name, headers=headers, body=_read_pieces(
                spool, self.chunk_bytes), payload_sha256=digest.hexdigest(), length=size,
                what=what)
        if answer.status_code in (409, 412):
            # 412: a condition that does not hold (seen). 409: S3's answer to a conditional
            # write racing another on the same key (believed of R2): the other is the winner.
            answer.close()
            raise ConditionFailed(f"{name}: the condition of the write did not hold "
                                  f"({answer.status_code})")
        if answer.status_code != 200:
            raise self._unavailable(answer, what)
        try:
            return _marker(answer.headers["etag"])
        except (KeyError, ValueError):
            raise BucketUnavailable(f"{what}: R2's answer lacked the ETag") from None
        finally:
            answer.close()

    def delete(self, name):
        check_name(name)
        what = f"deleting {name}"
        answer = self._request("DELETE", name, what=what)
        if answer.status_code not in (200, 204, 404):
            raise self._unavailable(answer, what)
        answer.close()

    def copy_onto_itself(self, name):
        check_name(name)
        what = f"refreshing {name}"
        answer = self._request("PUT", name, what=what, headers={
            "x-amz-copy-source": key_path(self.bucket, name),
            "x-amz-metadata-directive": "REPLACE"})
        if answer.status_code == 404:
            answer.close()
            raise NotFound(name)
        if answer.status_code != 200:
            raise self._unavailable(answer, what)
        try:
            result = ElementTree.fromstring(answer.read())
            return _iso_moment(_text(result, "LastModified"))
        except (ElementTree.ParseError, AttributeError, ValueError, TypeError):
            raise BucketUnavailable(f"{what}: R2's answer to the copy was not readable") \
                from None
        finally:
            answer.close()

    def list(self, prefix):
        what = f"listing {prefix!r}"
        entries, token = [], None
        while True:
            query = {"list-type": "2", "prefix": prefix, "max-keys": str(LIST_PAGE)}
            if token is not None:
                query["continuation-token"] = token
            answer = self._request("GET", query=query, what=what)
            if answer.status_code != 200:
                raise self._unavailable(answer, what)
            try:
                page = ElementTree.fromstring(answer.read())
                for item in _children(page, "Contents"):
                    entries.append(Entry(_text(item, "Key"), int(_text(item, "Size")),
                                         _iso_moment(_text(item, "LastModified"))))
                truncated = _text(page, "IsTruncated", "false") == "true"
                token = _text(page, "NextContinuationToken")
            except (ElementTree.ParseError, AttributeError, ValueError, TypeError):
                raise BucketUnavailable(f"{what}: R2's listing was not readable") from None
            finally:
                answer.close()
            if not truncated:
                return sorted(entries, key=lambda e: e.name)
            if not token:
                raise BucketUnavailable(f"{what}: R2's listing was cut short without a token")

    def remove_abandoned(self, before):
        """Nothing to remove: the R2 form begins no multipart upload, so a write cut short
        leaves nothing in the bucket (see the module's text)."""
        return []


def _operation(method, name, headers):
    """(the request type, `r2:<operation>`) of one request to R2, never naming the bucket,
    the host or the object."""
    if name is None:
        return "call", "r2:list"
    record = name.endswith(".json")
    if method == "PUT" and "x-amz-copy-source" in (headers or {}):
        return "call", "r2:copy"
    if method == "PUT":
        return ("call", "r2:put_record") if record else ("store", "r2:put_file")
    if method == "DELETE":
        return "call", "r2:delete"
    return "call", "r2:get_record" if record else "r2:get_file"


def _marker(etag):
    """The marker of an ETag: its value without the quotes R2 puts around it."""
    value = etag.strip()
    if value.startswith("W/"):
        value = value[2:]
    value = value.strip('"')
    if not MARKER_FORM.fullmatch(value):
        raise ValueError(f"an ETag of another form: {etag!r}")
    return value.lower()


def _read_pieces(handle, chunk_bytes):
    while piece := handle.read(chunk_bytes):
        yield piece


class _AnswerReader:
    """An answer's body read in pieces, as a `Stored` reads a file's: a failure of the
    connection partway is `BucketUnavailable`."""

    def __init__(self, answer, what):
        self._answer = answer
        self._what = what
        self._pieces = None

    def read(self, size):
        if self._pieces is None:
            self._pieces = self._answer.iter_bytes(size)
        try:
            return next(self._pieces, b"")
        except httpx.HTTPError as exc:
            raise BucketUnavailable(f"{self._what}: the answer was cut short: {exc}") from None

    def close(self):
        self._answer.close()
