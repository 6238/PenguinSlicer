"""The slice service's client across a deploy of the slice service
(docs/specs/2026-12-05-phase-3-hosting-design.md, "The slice service at Railway";
README-details.md, "The slice service's requests").

At Railway an open connection still reaches the old slice service process after the name has
moved to the new one (SEEN, docs/orchestration/phase-3/trials/railway.md, A: "the old one
still answers anyone who reaches its address directly (an open connection ...)"). So a
connection that fails, or a stopping answer, makes the client give up its connections and,
for a request its caller marks safe to make twice, try once more on a new one; only the second
answer is passed on. Which caller marks which request is held in test_slices.py. Here the
network is httpx's `MockTransport`, which answers each request in the order the test sets."""

import json

import httpx
import pytest

from penguin_front.slice_client import Raw, SliceClient, SliceUnreachable, is_stopping

STOPPING = json.dumps({"code": "slice.stopping", "message": "The slicer is restarting.",
                       "where": {"stage": "queued"}, "remedy": "Your plate will be sliced as "
                       "soon as the slicer is back.", "retryable": True,
                       "detail": "asked to stop"}).encode()
ACCEPTED = b'{"job": "j1"}'


def scripted(*answers):
    """A transport answering each request with the next of `answers`: a status and body, or
    an exception to raise as the network would. Gives (transport, the requests seen)."""
    seen, left = [], list(answers)

    def handle(request):
        seen.append(request)
        answer = left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        status, body = answer
        return httpx.Response(status, stream=httpx.ByteStream(body))

    return httpx.MockTransport(handle), seen


def client(transport):
    return SliceClient("http://slice.invalid", transport=transport)


def test_a_stopping_answer_is_tried_once_more_on_a_new_connection():
    transport, seen = scripted((503, STOPPING), (202, ACCEPTED))
    slice_client = client(transport)
    first = slice_client._current
    raw = slice_client.send("POST", "/slices", again=True, content=b"{}")
    assert (raw.status, raw.body) == (202, ACCEPTED)
    assert [r.content for r in seen] == [b"{}", b"{}"]
    assert slice_client.renewals == 1
    assert slice_client._current is not first and first.client.is_closed


def test_a_second_stopping_answer_is_passed_on():
    transport, seen = scripted((503, STOPPING), (503, STOPPING))
    raw = client(transport).send("POST", "/slices", again=True, content=b"{}")
    assert raw.status == 503 and is_stopping(raw) and len(seen) == 2


def test_a_failed_connection_is_tried_once_more():
    transport, seen = scripted(httpx.ConnectError("refused"), (200, b"[]"))
    slice_client = client(transport)
    assert slice_client.send("GET", "/slices", again=True).body == b"[]"
    assert len(seen) == 2 and slice_client.renewals == 1


def test_two_failed_connections_are_unreachable():
    transport, seen = scripted(httpx.ReadError("cut"), httpx.ConnectError("refused"))
    with pytest.raises(SliceUnreachable, match="ConnectError"):
        client(transport).send("GET", "/slices", again=True)
    assert len(seen) == 2


def test_a_request_its_caller_marks_unsafe_twice_is_sent_once_but_renews_the_connections():
    """The delete of a sliced file: made again on a new connection it would reach the new
    slice service process. It is answered as it came, and the caller's next request goes out
    on new connections."""
    transport, seen = scripted((503, STOPPING))
    slice_client = client(transport)
    first = slice_client._current
    raw = slice_client.send("DELETE", "/slices/j1/file", again=False)
    assert is_stopping(raw) and len(seen) == 1
    assert slice_client.renewals == 1 and slice_client._current is not first
    transport, seen = scripted(httpx.ConnectError("refused"))
    slice_client = client(transport)
    with pytest.raises(SliceUnreachable):
        slice_client.send("DELETE", "/slices/j1/file", again=False)
    assert len(seen) == 1 and slice_client.renewals == 1


def test_an_upload_passed_on_as_it_comes_is_never_sent_twice():
    transport, seen = scripted((503, STOPPING))
    raw = client(transport).send("POST", "/parts", again=True, content=iter([b"ab", b"cd"]),
                                 headers={"Content-Length": "4"})
    assert is_stopping(raw) and len(seen) == 1
    transport, seen = scripted(httpx.ConnectError("refused"))
    with pytest.raises(SliceUnreachable):
        client(transport).send("POST", "/parts", again=True, content=iter([b"ab"]),
                               headers={"Content-Length": "2"})
    assert len(seen) == 1


def test_every_request_must_say_whether_it_may_be_made_twice():
    transport, seen = scripted()
    slice_client = client(transport)
    with pytest.raises(TypeError):
        slice_client.send("GET", "/slices")              # pylint: disable=missing-kwoa
    for again in (None, 1, "yes"):
        with pytest.raises(TypeError, match="again"):
            slice_client.send("GET", "/slices", again=again)
        with pytest.raises(TypeError, match="again"), \
                slice_client.stream("/slices/j1/events", again=again):
            pass                                                   # pragma: no cover
    assert seen == []


def test_another_refusal_is_not_tried_again():
    busy = json.dumps({"code": "slice.busy"}).encode()
    for answer in [(503, busy), (503, b"not json"), (500, STOPPING)]:
        transport, seen = scripted(answer)
        slice_client = client(transport)
        assert slice_client.send("POST", "/slices", again=True,
                                 content=b"{}").status == answer[0]
        assert len(seen) == 1 and slice_client.renewals == 0


def test_a_stream_that_cannot_connect_is_tried_once_more():
    transport, seen = scripted(httpx.ConnectError("refused"), (200, b"data: x\n\n"))
    slice_client = client(transport)
    with slice_client.stream("/slices/j1/events", again=True) as answer:
        assert answer.read() == b"data: x\n\n"
    assert len(seen) == 2
    transport, seen = scripted(httpx.ConnectError("a"), httpx.ConnectError("b"))
    with pytest.raises(SliceUnreachable), \
            client(transport).stream("/slices/j1/events", again=True):
        pass                                                   # pragma: no cover
    assert len(seen) == 2


def test_a_stream_its_caller_marks_unsafe_twice_is_tried_once():
    transport, seen = scripted(httpx.ConnectError("refused"))
    slice_client = client(transport)
    with pytest.raises(SliceUnreachable), slice_client.stream("/x", again=False):
        pass                                                   # pragma: no cover
    assert len(seen) == 1 and slice_client.renewals == 1


def test_a_stream_open_on_the_connections_given_up_is_not_cut():
    """A progress stream of a slice job the old slice service process is still finishing
    stays open when another request renews the connections; the old set closes when the
    stream ends."""
    transport, _seen = scripted((200, b"data: x\n\n"), (503, STOPPING), (202, ACCEPTED))
    slice_client = client(transport)
    old = slice_client._current
    with slice_client.stream("/slices/j1/events", again=True) as answer:
        assert slice_client.send("POST", "/slices", again=True, content=b"{}").status == 202
        assert old.given_up and not old.client.is_closed
        assert answer.read() == b"data: x\n\n"
    assert old.client.is_closed and not slice_client._current.client.is_closed


def test_a_failure_on_connections_already_given_up_renews_nothing_more():
    transport, _seen = scripted((200, b"x"), httpx.ReadError("cut"), (200, b"[]"))
    slice_client = client(transport)
    old = slice_client._take()                  # a request in flight on the first set
    slice_client._renew(old)
    assert slice_client.renewals == 1
    slice_client._renew(old)                    # a second failure on the same old set
    assert slice_client.renewals == 1 and not old.client.is_closed
    slice_client._let_go(old)
    assert old.client.is_closed


def test_close_closes_the_current_connections():
    transport, _seen = scripted()
    slice_client = client(transport)
    slice_client.close()
    assert slice_client._current.client.is_closed


def test_a_compressed_answer_is_not_read_as_stopping():
    assert not is_stopping(Raw(503, httpx.Headers({"Content-Encoding": "gzip"}), STOPPING))
    assert is_stopping(Raw(503, httpx.Headers(), STOPPING))
