"""The R2 form's own tests (penguin_front/r2.py; README-details.md, "The bucket interface"):
its signing held to AWS's published examples, and each failure of R2 it must tell apart. The
interface's tests, which both forms pass, are in `test_buckets.py`."""

import httpx
import pytest

from front_fakes import LoopbackServer
from penguin_front.buckets import BucketUnavailable, ConditionFailed, NotFound
from penguin_front.r2 import (EMPTY_SHA256, R2Bucket, _marker, canonical_query, key_path,
                              sign)
from r2_fake import FakeR2

KEY_ID, SECRET = "test-key-id", "test-secret-made-up"
ENDPOINT = "https://account.r2.example"


@pytest.fixture
def fake(clock):
    return FakeR2(clock, {KEY_ID: SECRET})


def r2(clock, transport, **kwargs):
    return R2Bucket(ENDPOINT, "state", KEY_ID, SECRET, clock, transport=transport, **kwargs)


@pytest.fixture
def bucket(fake, clock):
    return r2(clock, fake.transport(), chunk_bytes=64)


# Signing, held to AWS's own examples.

def test_the_signature_is_awss_own_for_its_test_suites_plain_get():
    # AWS Signature Version 4 test suite, "get-vanilla".
    assert sign("GET", "/", {}, {"Host": "example.amazonaws.com",
                                 "X-Amz-Date": "20150830T123600Z"}, EMPTY_SHA256,
                access_key_id="AKIDEXAMPLE",
                secret_access_key="wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY",
                moment="20150830T123600Z", region="us-east-1", service="service") == (
        "AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/20150830/us-east-1/service/aws4_request, "
        "SignedHeaders=host;x-amz-date, "
        "Signature=5fa00fa31553b73ebf1942676e86291e8372ff2a2260956d9b8aae1d763fbf31")


def test_the_signature_is_s3s_own_for_its_documented_get_object():
    # Amazon S3's documentation of Signature Version 4 in a header: GET /test.txt with Range.
    assert sign("GET", "/test.txt", {}, {
        "Host": "examplebucket.s3.amazonaws.com", "Range": "bytes=0-9",
        "x-amz-content-sha256": EMPTY_SHA256, "x-amz-date": "20130524T000000Z"},
        EMPTY_SHA256, access_key_id="AKIAIOSFODNN7EXAMPLE",
        secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        moment="20130524T000000Z", region="us-east-1", service="s3").endswith(
        "SignedHeaders=host;range;x-amz-content-sha256;x-amz-date, "
        "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41")


def test_a_query_and_a_key_are_encoded_as_the_signature_reads_them():
    assert canonical_query({"prefix": "a b/é", "list-type": "2", "max-keys": "1000"}) == \
        "list-type=2&max-keys=1000&prefix=a%20b%2F%C3%A9"
    assert key_path("state", "a b/c+d~e.json") == "/state/a%20b/c%2Bd~e.json"


def test_a_marker_is_the_etag_without_its_quotes():
    assert _marker('"F97C5D29941BFB1B2FDAB0874906AB82"') == "f97c5d29941bfb1b2fdab0874906ab82"
    assert _marker('W/"abc-3"') == "abc-3"
    with pytest.raises(ValueError):
        _marker('"not hex"')


def test_every_request_is_signed_with_the_credential_and_dated_by_the_clock(bucket, fake,
                                                                            clock):
    bucket.put("a", b"x")
    method, path, _query, headers = fake.requests[-1]
    assert (method, path) == ("PUT", "/state/a")
    assert headers["authorization"].startswith(f"AWS4-HMAC-SHA256 Credential={KEY_ID}/")
    assert SECRET not in headers["authorization"]
    # A user agent of its own: Cloudflare refuses a script's default one.
    assert headers["user-agent"] == "penguinslicer-front/1"
    assert headers["x-amz-date"] == "20261127T221405Z" and clock.now() == 1_795_817_645.0


# What R2 answers, and what the form makes of it.

def test_a_wrong_secret_is_refused_by_r2_and_the_store_is_unavailable(fake, clock):
    wrong = R2Bucket(ENDPOINT, "state", KEY_ID, "another-secret", clock,
                     transport=fake.transport())
    with pytest.raises(BucketUnavailable) as refused:
        wrong.put("a", b"x")
    assert "403 SignatureDoesNotMatch" in str(refused.value)
    assert "another-secret" not in str(refused.value) and "another-secret" not in repr(wrong)
    unknown = R2Bucket(ENDPOINT, "state", "nobody", SECRET, clock, transport=fake.transport())
    with pytest.raises(BucketUnavailable, match="InvalidAccessKeyId"):
        unknown.list("")


@pytest.mark.parametrize("status, code", [(500, "InternalError"), (503, "SlowDown"),
                                          (429, "TooManyRequests"), (403, "AccessDenied")])
def test_each_operation_answered_with_a_failure_is_unavailable(bucket, fake, status, code):
    bucket.put("a", b"x")
    for attempt in (lambda: bucket.put("a", b"y"), lambda: bucket.get("a"),
                    lambda: bucket.list(""), lambda: bucket.delete("a"),
                    lambda: bucket.copy_onto_itself("a")):
        fake.fail_next(status, code)
        with pytest.raises(BucketUnavailable, match=f"{status} {code}"):
            attempt()
    assert bucket.get("a")[0] == b"x"


def test_a_failure_whose_body_is_not_r2s_error_still_names_its_status(clock):
    bucket = r2(clock, httpx.MockTransport(lambda request: httpx.Response(502, text="<html")))
    with pytest.raises(BucketUnavailable, match="R2 answered 502$"):
        bucket.delete("a")


def test_r2_not_answering_is_unavailable(clock):
    def refuse(request):
        raise httpx.ConnectError("connection refused", request=request)

    bucket = r2(clock, httpx.MockTransport(refuse))
    for attempt in (lambda: bucket.put("a", b"x"), lambda: bucket.get("a"),
                    lambda: bucket.list(""), lambda: bucket.delete("a"),
                    lambda: bucket.copy_onto_itself("a")):
        with pytest.raises(BucketUnavailable, match="R2 did not answer: ConnectError"):
            attempt()


def test_a_conditional_write_racing_another_is_a_condition_failed(bucket, fake):
    marker = bucket.put("config/g.json", b"v1")
    fake.conflict_next()
    with pytest.raises(ConditionFailed, match="409"):
        bucket.put("config/g.json", b"v2", if_marker=marker)
    fake.conflict_next()
    with pytest.raises(ConditionFailed):
        bucket.put("config/new.json", b"v1", if_absent=True)
    assert bucket.get("config/g.json")[0] == b"v1"


def test_the_conditions_are_sent_as_r2_reads_them(bucket, fake):
    marker = bucket.put("config/g.json", b"v1")
    bucket.put("config/g.json", b"v2", if_marker=marker)
    assert fake.requests[-1][3]["if-match"] == f'"{marker}"'
    bucket.put("config/h.json", b"v1", if_absent=True)
    assert fake.requests[-1][3]["if-none-match"] == "*"


def test_a_listing_is_read_across_r2s_answers(bucket, fake):
    fake.page = 2
    for n in range(5):
        bucket.put(f"sliced/u/j{n}.json", b"x")
    assert [e.name for e in bucket.list("sliced/")] == [f"sliced/u/j{n}.json" for n in range(5)]
    tokens = [query.get("continuation-token") for method, _p, query, _h in fake.requests
              if method == "GET"]
    assert tokens == [None, "sliced/u/j1.json", "sliced/u/j3.json"]


def test_a_listing_cut_short_without_a_token_is_unavailable(clock):
    body = ('<ListBucketResult><IsTruncated>true</IsTruncated><Contents><Key>a</Key>'
            '<Size>1</Size><LastModified>2026-12-05T17:03:00.000Z</LastModified></Contents>'
            '</ListBucketResult>')
    bucket = r2(clock, httpx.MockTransport(lambda request: httpx.Response(200, text=body)))
    with pytest.raises(BucketUnavailable, match="cut short without a token"):
        bucket.list("")


@pytest.mark.parametrize("body", ["not xml", "<ListBucketResult><Contents><Key>a</Key>"
                                  "<Size>many</Size></Contents></ListBucketResult>",
                                  "<ListBucketResult><Contents><Key>a</Key><Size>1</Size>"
                                  "</Contents></ListBucketResult>"])
def test_a_listing_r2_answered_unreadably_is_unavailable(clock, body):
    bucket = r2(clock, httpx.MockTransport(lambda request: httpx.Response(200, text=body)))
    with pytest.raises(BucketUnavailable, match="listing was not readable"):
        bucket.list("")


@pytest.mark.parametrize("body", ["not xml", "<CopyObjectResult/>",
                                  "<CopyObjectResult><LastModified>yesterday</LastModified>"
                                  "</CopyObjectResult>"])
def test_a_copy_r2_answered_unreadably_is_unavailable(clock, body):
    bucket = r2(clock, httpx.MockTransport(lambda request: httpx.Response(200, text=body)))
    with pytest.raises(BucketUnavailable, match="copy was not readable"):
        bucket.copy_onto_itself("a")


@pytest.mark.parametrize("headers", [{}, {"etag": '"abc"', "content-length": "1"},
                                     {"etag": "nonsense", "content-length": "1",
                                      "last-modified": "Sat, 05 Dec 2026 17:03:00 GMT"},
                                     {"etag": '"abc"', "content-length": "1",
                                      "last-modified": "not a date"}])
def test_a_read_whose_answer_lacks_its_etag_length_or_time_is_unavailable(clock, headers):
    bucket = r2(clock, httpx.MockTransport(
        lambda request: httpx.Response(200, headers=headers, content=b"x")))
    with pytest.raises(BucketUnavailable, match="lacked its ETag, length or time"):
        bucket.get("a")


def test_a_write_whose_answer_lacks_its_etag_is_unavailable(clock):
    bucket = r2(clock, httpx.MockTransport(lambda request: httpx.Response(200)))
    with pytest.raises(BucketUnavailable, match="lacked the ETag"):
        bucket.put("a", b"x")


def test_a_read_cut_short_partway_is_unavailable(clock):
    class Cut(httpx.SyncByteStream):
        def __iter__(self):
            yield b"first piece"
            raise httpx.ReadError("the connection was cut")

    headers = {"etag": '"abc"', "content-length": "100",
               "last-modified": "Sat, 05 Dec 2026 17:03:00 GMT"}
    bucket = r2(clock, httpx.MockTransport(
        lambda request: httpx.Response(200, headers=headers, stream=Cut())))
    with bucket.open("a") as stored:
        assert stored.size == 100 and stored.marker == "abc"
        with pytest.raises(BucketUnavailable, match="cut short"):
            stored.read()


def test_removing_abandoned_writes_asks_nothing_of_r2(bucket, fake):
    assert bucket.remove_abandoned(10 ** 10) == [] and fake.requests == []


def test_a_write_holds_no_more_than_one_piece_in_memory(bucket, fake, monkeypatch):
    # The write is gathered on the disk past one piece, so a sliced file is never held whole.
    import tempfile

    sizes = []
    real = tempfile.SpooledTemporaryFile

    def spool(*args, **kwargs):
        sizes.append(kwargs.get("max_size"))
        return real(*args, **kwargs)

    monkeypatch.setattr(tempfile, "SpooledTemporaryFile", spool)
    bucket.put("big", iter([b"x" * 64] * 10))
    assert sizes == [64] and bucket.get("big")[0] == b"x" * 640


def test_the_r2_form_over_a_real_connection_streams_and_encodes_names(fake, clock):
    # Over HTTP, as hosted: the fake behind a real socket reads each name as sent on the wire.
    served = LoopbackServer(fake)
    url = served.start()
    try:
        bucket = R2Bucket(url, "log", KEY_ID, SECRET, clock, chunk_bytes=1024)
        name = "2026/12/05/170300-0a1b2c3d a+b é.jsonl"
        marker = bucket.put(name, iter([b"x" * 1024] * 3), if_absent=True)
        with bucket.open(name) as stored:
            assert stored.marker == marker and stored.size == 3072
            assert [len(piece) for piece in stored.chunks()] == [1024] * 3
        assert [e.name for e in bucket.list("2026/12/")] == [name]
        with pytest.raises(NotFound):
            bucket.get("2026/12/05/none")
        bucket.close()
    finally:
        served.stop()
