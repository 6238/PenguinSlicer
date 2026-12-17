"""The connector's side of the protocol, with `requests` replaced by a fake session.

No network is touched. The wire shapes here must match the relay's routes; the tests in
delivery/tests run this client against the real relay app to keep the two honest.

Ported from the original connector's test_relay_client.py, unchanged in substance. New: the
error paths the original did not reach (a 200 without JSON, a 401 on ack and ping, a 200
pair with no token, a connection error on a GET)."""
import json
import os
import shutil
import tempfile
import unittest

import requests

from penguin_delivery_connector import USER_AGENT
from penguin_delivery_connector.relay_client import (
    Cancelled, ChallengeDetected, DownloadCorrupt, RateLimited, RelayClient, RelayError,
    RelayRedirected, RelayUnreachable, TokenRejected,
)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=None, headers=None,
                 chunks=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload or {})
        self.headers = headers or {'Content-Type': 'application/json'}
        self._chunks = chunks or [b'']
        self.closed = False

    def json(self):
        if self._payload is None:
            raise ValueError('not json')
        return self._payload

    def iter_content(self, chunk_size=8192):
        return iter(self._chunks)

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


class BrokenStream(FakeResponse):
    """A 200 whose body fails partway through, the way a dropped connection does."""

    def iter_content(self, chunk_size=8192):
        yield b'3mf-'
        raise requests.ConnectionError('connection reset by peer')


class FakeSession:
    """Records calls and replays queued responses."""

    def __init__(self, *responses):
        self.queue = list(responses)
        self.calls = []
        self.headers = {}

    def _next(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if not self.queue:
            raise AssertionError(f'unexpected {method} {url}')
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def post(self, url, **kwargs):
        return self._next('POST', url, **kwargs)

    def get(self, url, **kwargs):
        return self._next('GET', url, **kwargs)


class TestExchange(unittest.TestCase):
    def test_a_token_is_returned_and_stored(self):
        session = FakeSession(FakeResponse(payload={'token': 'signed'}))
        client = RelayClient('https://example.test', session=session)
        self.assertEqual(client.exchange('7K3MQ9XW'), 'signed')
        self.assertEqual(client.token, 'signed')
        method, url, kwargs = session.calls[0]
        self.assertEqual((method, url), ('POST', 'https://example.test/printer/connector/pair'))
        self.assertEqual(kwargs['json'], {'code': '7K3MQ9XW', 'pairing': None})

    def test_a_404_means_wait_for_the_code_to_appear(self):
        session = FakeSession(FakeResponse(404, payload={'error': 'not paired'}))
        client = RelayClient('https://example.test', session=session)
        self.assertIsNone(client.exchange('7K3MQ9XW'))
        self.assertIsNone(client.token)

    def test_a_429_raises_with_the_retry_after(self):
        session = FakeSession(FakeResponse(429, payload={}, headers={
            'Content-Type': 'application/json', 'Retry-After': '17'}))
        client = RelayClient('https://example.test', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.exchange('7K3MQ9XW')
        self.assertEqual(caught.exception.retry_after, 17.0)

    def test_an_html_body_on_a_json_route_is_a_challenge(self):
        """Pairing is the one call an administrator runs interactively, so a challenge page met here
        must be named rather than reported as a bare status code."""
        session = FakeSession(FakeResponse(403, payload=None,
                                           text='<!DOCTYPE html><html>...',
                                           headers={'Content-Type': 'text/html'}))
        client = RelayClient('https://example.test', session=session)
        with self.assertRaises(ChallengeDetected):
            client.exchange('7K3MQ9XW')
        self.assertIsNone(client.token)

    def test_a_missing_retry_after_falls_back_to_sixty_seconds(self):
        session = FakeSession(FakeResponse(429, payload={}))
        client = RelayClient('https://example.test', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.exchange('7K3MQ9XW')
        self.assertEqual(caught.exception.retry_after, 60.0)

    def test_an_absurd_retry_after_is_clamped_to_five_minutes(self):
        """A misconfigured proxy can answer with a day. The run loop should retry long
        before that, so the wait is capped."""
        session = FakeSession(FakeResponse(429, payload={}, headers={
            'Content-Type': 'application/json', 'Retry-After': '86400'}))
        client = RelayClient('https://example.test', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.exchange('7K3MQ9XW')
        self.assertEqual(caught.exception.retry_after, 300.0)

    def test_a_negative_retry_after_becomes_zero(self):
        session = FakeSession(FakeResponse(429, payload={}, headers={
            'Content-Type': 'application/json', 'Retry-After': '-5'}))
        client = RelayClient('https://example.test', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.exchange('7K3MQ9XW')
        self.assertEqual(caught.exception.retry_after, 0.0)


class TestSync(unittest.TestCase):
    SNAPSHOT = {'state': 'idle', 'file': '', 'percent': None}

    def test_a_snapshot_is_posted_with_the_bearer_token(self):
        session = FakeSession(FakeResponse(payload={'job': None}))
        client = RelayClient('https://example.test', token='signed', session=session)
        self.assertIsNone(client.sync(self.SNAPSHOT))
        method, url, kwargs = session.calls[0]
        self.assertEqual(url, 'https://example.test/printer/connector/sync')
        self.assertEqual(kwargs['json'], self.SNAPSHOT)
        self.assertEqual(kwargs['headers']['Authorization'], 'Bearer signed')
        self.assertEqual(kwargs['headers']['User-Agent'], USER_AGENT)

    def test_a_job_is_returned(self):
        job = {'id': 'j8f3a2c1', 'download_path': '/download/tok',
               'filename': 'sample_part.gcode.3mf', 'state': 'handed_out'}
        session = FakeSession(FakeResponse(payload={'jobs': [job]}))
        client = RelayClient('https://example.test', token='signed', session=session)
        self.assertEqual(client.sync(self.SNAPSHOT)['id'], 'j8f3a2c1')

    def test_a_401_repair_raises_token_rejected(self):
        session = FakeSession(FakeResponse(401, payload={'error': 'repair'}))
        client = RelayClient('https://example.test', token='stale', session=session)
        with self.assertRaises(TokenRejected):
            client.sync(self.SNAPSHOT)

    def test_an_html_body_on_a_json_route_is_a_challenge(self):
        """A Cloudflare challenge is an ordinary HTTP response carrying an HTML page. It
        must be named, not parsed as JSON, so `status` can tell the administrator what happened."""
        session = FakeSession(FakeResponse(403, payload=None,
                                           text='<!DOCTYPE html><html>...',
                                           headers={'Content-Type': 'text/html'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(ChallengeDetected):
            client.sync(self.SNAPSHOT)

    def test_a_server_error_raises_the_relay_unreachable(self):
        session = FakeSession(FakeResponse(502, payload={'error': 'bad gateway'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RelayUnreachable):
            client.sync(self.SNAPSHOT)

    def test_a_connection_error_becomes_a_relay_error(self):
        """The shop's uplink drops constantly. The run loop should see one exception type."""
        session = FakeSession(requests.ConnectionError('name resolution failed'))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RelayError):
            client.sync(self.SNAPSHOT)


class TestAck(unittest.TestCase):
    def test_a_successful_ack_returns_true(self):
        session = FakeSession(FakeResponse(payload={'ok': True}))
        client = RelayClient('https://example.test', token='signed', session=session)
        self.assertTrue(client.ack('j8f3a2c1', True))
        method, url, kwargs = session.calls[0]
        self.assertEqual(url,
                         'https://example.test/printer/connector/jobs/j8f3a2c1/ack')
        self.assertEqual(kwargs['json'], {'ok': True, 'error': None, 'code': None,
                                          'detail': None})

    def test_a_failed_ack_carries_one_line_of_reason(self):
        session = FakeSession(FakeResponse(payload={'ok': True}))
        client = RelayClient('https://example.test', token='signed', session=session)
        client.ack('j8f3a2c1', False, 'Upload to printer failed: connection refused')
        self.assertEqual(session.calls[0][2]['json']['ok'], False)
        self.assertEqual(session.calls[0][2]['json']['error'],
                         'Upload to printer failed: connection refused')

    def test_a_404_returns_false_rather_than_raising(self):
        """The relay no longer holds that job. The connector treats it as final."""
        session = FakeSession(FakeResponse(404, payload={'error': 'unknown job'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        self.assertFalse(client.ack('j8f3a2c1', True))

    def test_a_404_that_is_not_the_relays_own_answer_is_a_link_fault(self):
        """Round 2, defect 2: a hosting platform's "application not found" page, or JSON
        that is not the relay's, says nothing about the job: retried, never final."""
        for call in (lambda c: c.ack('j8f3a2c1', True),
                     lambda c: c.start_gate('j8f3a2c1', 'me'),
                     lambda c: c.exchange('7K3MQ9XW')):
            for answer, kind in (
                    (FakeResponse(404, payload=None, text='<html>Application not found</html>',
                                  headers={'Content-Type': 'text/html'}), ChallengeDetected),
                    (FakeResponse(404, payload={'message': 'no such app'}), RelayError)):
                with self.subTest(answer=answer.text):
                    client = RelayClient('https://example.test', token='signed',
                                         session=FakeSession(answer))
                    with self.assertRaises(kind):
                        call(client)

    def test_a_429_raises_with_the_retry_after(self):
        session = FakeSession(FakeResponse(429, payload={}, headers={
            'Content-Type': 'application/json', 'Retry-After': '17'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.ack('j8f3a2c1', True)
        self.assertEqual(caught.exception.retry_after, 17.0)

    def test_an_html_rate_limit_page_is_still_a_rate_limit(self):
        """A 429 served as an HTML page is the rate limit it says it is, not a challenge."""
        session = FakeSession(FakeResponse(429, payload=None,
                                           text='<!DOCTYPE html><html>slow down</html>',
                                           headers={'Content-Type': 'text/html',
                                                    'Retry-After': '30'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.ack('j8f3a2c1', True)
        self.assertEqual(caught.exception.retry_after, 30.0)


class TestPingAndDownload(unittest.TestCase):
    def test_ping_returns_the_flags(self):
        session = FakeSession(FakeResponse(payload={'ok': True, 'waiting': False,
                                                    'online': True}))
        client = RelayClient('https://example.test', token='signed', session=session)
        self.assertEqual(client.ping()['online'], True)
        self.assertEqual(session.calls[0][1],
                         'https://example.test/printer/connector/ping')

    def test_download_joins_the_path_with_the_configured_backend(self):
        """The job carries a path, not a URL, so the relay never needs to know the name it
        is reached by."""
        session = FakeSession(FakeResponse(chunks=[b'3mf-', b'bytes']))
        client = RelayClient('http://192.168.1.5:6238', token='signed', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, 'job.gcode.3mf')
            client.download('/download/tok', dest)
            with open(dest, 'rb') as fh:
                self.assertEqual(fh.read(), b'3mf-bytes')
        self.assertEqual(session.calls[0][1], 'http://192.168.1.5:6238/download/tok')

    def test_a_429_on_ping_raises_with_the_retry_after(self):
        session = FakeSession(FakeResponse(429, payload={}, headers={
            'Content-Type': 'application/json', 'Retry-After': '17'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RateLimited) as caught:
            client.ping()
        self.assertEqual(caught.exception.retry_after, 17.0)

    def test_the_download_route_carries_no_bearer_token(self):
        """The token in the path is the whole authority; the session's is not the relay's
        business."""
        session = FakeSession(FakeResponse(chunks=[b'3mf']))
        client = RelayClient('https://example.test', token='signed', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            client.download('/download/tok', os.path.join(tmp, 'job.3mf'))
        self.assertNotIn('Authorization', session.calls[0][2]['headers'])

    def test_a_429_on_download_raises_with_the_retry_after(self):
        session = FakeSession(FakeResponse(429, payload={}, headers={
            'Content-Type': 'application/json', 'Retry-After': '17'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RateLimited) as caught:
                client.download('/download/tok', os.path.join(tmp, 'job.3mf'))
        self.assertEqual(caught.exception.retry_after, 17.0)

    def test_a_body_that_fails_mid_stream_leaves_no_file_behind(self):
        """A truncated .3mf handed to the printer is worse than no file at all, so the
        bytes land in a .part file that is renamed only once the last chunk arrives."""
        session = FakeSession(BrokenStream(chunks=[b'3mf-']))
        client = RelayClient('https://example.test', token='signed', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, 'job.gcode.3mf')
            with self.assertRaises(RelayError):
                client.download('/download/tok', dest)
            self.assertEqual(os.listdir(tmp), [])

    def test_an_undeliverable_destination_raises_a_relay_error(self):
        """An unwritable directory is the connector's own fault, but the run loop should still
        see one exception type."""
        session = FakeSession(FakeResponse(chunks=[b'3mf']))
        client = RelayClient('https://example.test', token='signed', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            blocker = os.path.join(tmp, 'jobs')
            with open(blocker, 'w') as fh:       # a file where a directory must go
                fh.write('')
            with self.assertRaises(RelayError):
                client.download('/download/tok', os.path.join(blocker, 'job.3mf'))

    def test_a_5xx_on_download_or_sync_is_the_relay_unreachable_never_a_plain_failure(self):
        """A deploy of the front server: the proxy in front answers 502 or 503, or the
        relay itself 500, for a moment. The run loop waits for an unreachable relay and
        counts no attempt; a plain RelayError would spend one of the fetch's three."""
        for status in (500, 502, 503):
            for page in ({'error': 'bad gateway'}, None):     # JSON or a proxy's HTML page
                with self.subTest(status=status, json=page is not None):
                    headers = ({'Content-Type': 'application/json'} if page else
                               {'Content-Type': 'text/html'})
                    text = None if page else '<!DOCTYPE html><html>502</html>'
                    session = FakeSession(
                        FakeResponse(status, payload=page, text=text, headers=headers),
                        FakeResponse(status, payload=page, text=text, headers=headers))
                    client = RelayClient('https://example.test', token='signed',
                                         session=session)
                    with tempfile.TemporaryDirectory() as tmp:
                        with self.assertRaises(RelayUnreachable) as caught:
                            client.download('/printer/download/tok',
                                            os.path.join(tmp, 'job.3mf'))
                        self.assertEqual(os.listdir(tmp), [])
                    self.assertIn(f'download answered {status}', str(caught.exception))
                    with self.assertRaises(RelayUnreachable):
                        client.sync(TestSync.SNAPSHOT)

    def test_a_failed_download_raises(self):
        session = FakeSession(FakeResponse(404, payload={'error': 'gone'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RelayError) as caught:
                client.download('/download/tok', os.path.join(tmp, 'job.3mf'))
            self.assertEqual(os.listdir(tmp), [])
        self.assertEqual(str(caught.exception), 'download answered 404')

    def test_a_connection_error_on_a_get_becomes_a_relay_error(self):
        session = FakeSession(requests.ConnectionError('no route to host'))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RelayError) as caught:
            client.ping()
        self.assertIn('GET /printer/connector/ping failed', str(caught.exception))


class TestErrorPathsTheOriginalDidNotReach(unittest.TestCase):
    def test_a_200_whose_body_does_not_parse_is_a_relay_error(self):
        session = FakeSession(FakeResponse(200, payload=None, text='{not json'))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(RelayError) as caught:
            client.sync({})
        self.assertNotIsInstance(caught.exception, ChallengeDetected)
        self.assertIn("could not parse PenguinSlicer's reply", str(caught.exception))

    def test_a_response_with_no_content_type_is_named(self):
        session = FakeSession(FakeResponse(200, payload=None, text='',
                                           headers={'Server': 'x'}))
        client = RelayClient('https://example.test', token='signed', session=session)
        with self.assertRaises(ChallengeDetected) as caught:
            client.sync({})
        self.assertIn('no content type', str(caught.exception))

    def test_a_pair_that_answers_200_without_a_token_is_an_error(self):
        session = FakeSession(FakeResponse(payload={}))
        client = RelayClient('https://example.test', session=session)
        with self.assertRaises(RelayError):
            client.exchange('7K3MQ9XW')
        self.assertIsNone(client.token)

    def test_the_exchange_carries_no_bearer_token(self):
        session = FakeSession(FakeResponse(payload={'token': 'new'}))
        client = RelayClient('https://example.test', token='old', session=session)
        client.exchange('7K3MQ9XW')
        self.assertNotIn('Authorization', session.calls[0][2]['headers'])

    def test_a_401_on_ack_and_on_ping_raises_token_rejected(self):
        for call in (lambda c: c.ack('j1', True), lambda c: c.ping()):
            session = FakeSession(FakeResponse(401, payload={'error': 'repair'}))
            with self.assertRaises(TokenRejected):
                call(RelayClient('https://example.test', token='stale', session=session))

    def test_every_request_carries_the_timeout(self):
        session = FakeSession(FakeResponse(payload={'job': None}))
        RelayClient('https://example.test', token='t', session=session,
                    timeout=7.5).sync({})
        self.assertEqual(session.calls[0][2]['timeout'], 7.5)

    def test_a_trailing_slash_on_the_backend_url_is_dropped(self):
        session = FakeSession(FakeResponse(payload={'job': None}))
        RelayClient('https://example.test/', token='t', session=session).sync({})
        self.assertEqual(session.calls[0][1], 'https://example.test/printer/connector/sync')

    def test_without_a_session_a_requests_session_is_made(self):
        self.assertIsInstance(RelayClient('https://example.test')._session,
                              requests.Session)

    def test_json_of_the_wrong_shape_is_a_relay_error_on_every_route(self):
        """A proxy that answers JSON, but not ours: never an AttributeError."""
        for payload, call in (([1, 2], lambda c: c.sync({})),
                              ('a string', lambda c: c.ack('j1', True)),
                              ({'jobs': ['not a job']}, lambda c: c.sync({})),
                              ({'jobs': [{'no': 'id'}]}, lambda c: c.sync({})),
                              ({'outcome': 'maybe'}, lambda c: c.start_gate('j1', 'i')),
                              ([], lambda c: c.ping())):
            session = FakeSession(FakeResponse(payload=payload))
            with self.assertRaisesRegex(RelayError, 'wrong shape'):
                call(RelayClient('https://example.test', token='t', session=session))

    def test_a_captive_portal_page_is_named_as_one(self):
        session = FakeSession(FakeResponse(200, payload=None, text='<html>Sign in to Wi-Fi',
                                           headers={'Content-Type': 'text/html'}))
        with self.assertRaisesRegex(ChallengeDetected, 'captive portal'):
            RelayClient('https://example.test', token='t', session=session).sync({})

    def test_the_sync_carries_the_body_it_is_given(self):
        session = FakeSession(FakeResponse(payload={'jobs': []}))
        body = {'printers': [{'printer': None, 'state': 'idle',
                              'job_progress': {'id': 'j1', 'stage': 'uploading'}}]}
        RelayClient('https://example.test', token='t', session=session).sync(body)
        self.assertEqual(session.calls[0][2]['json'], body)

    def test_the_ack_carries_the_code_and_the_detail(self):
        session = FakeSession(FakeResponse(payload={'ok': True}))
        RelayClient('https://example.test', token='t', session=session).ack(
            'j1', False, 'short', code='delivery.upload_failed', detail='426')
        self.assertEqual(session.calls[0][2]['json'],
                         {'ok': False, 'error': 'short', 'code': 'delivery.upload_failed',
                          'detail': '426'})

    def test_the_start_gate_answers_each_outcome(self):
        for payload, outcome in (({'start': True, 'outcome': 'start'}, 'start'),
                                 ({'start': False, 'outcome': 'cancelled'}, 'cancelled'),
                                 ({'start': False, 'outcome': 'refused'}, 'refused')):
            session = FakeSession(FakeResponse(payload=payload))
            client = RelayClient('https://example.test', token='t', session=session)
            self.assertEqual(client.start_gate('j1', 'inst'), outcome)
            self.assertEqual(session.calls[0][2]['json'], {'instance': 'inst'})
            self.assertEqual(session.calls[0][1],
                             'https://example.test/printer/connector/jobs/j1/start')
        session = FakeSession(FakeResponse(404, payload={'error': 'unknown job'}))
        self.assertEqual(RelayClient('https://example.test', token='t', session=session)
                         .start_gate('j1', 'i'), 'unknown')
        session = FakeSession(FakeResponse(401, payload={'error': 'repair'}))
        with self.assertRaises(TokenRejected):
            RelayClient('https://example.test', token='t', session=session).start_gate('j', 'i')

    def test_a_download_of_the_wrong_length_or_content_is_corrupt_and_leaves_nothing(self):
        import hashlib
        good = hashlib.sha256(b'3mf-bytes').hexdigest()
        for chunks, size, sha in (([b'3mf-'], 9, good),               # stopped partway
                                  ([b'3mf-bytes', b'!'], 9, good),    # too long
                                  ([b'3mf-bytez'], 9, good)):         # damaged
            session = FakeSession(FakeResponse(chunks=chunks))
            client = RelayClient('https://example.test', session=session)
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(DownloadCorrupt):
                    client.download('/printer/download/tok', os.path.join(tmp, 'j.3mf'),
                                    size=size, sha256=sha)
                self.assertEqual(os.listdir(tmp), [])

    def test_a_download_that_matches_is_kept_and_reports_progress(self):
        import hashlib
        session = FakeSession(FakeResponse(chunks=[b'3mf-', b'bytes']))
        seen = []
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, 'j.3mf')
            RelayClient('https://example.test', session=session).download(
                '/printer/download/tok', dest, size=9,
                sha256=hashlib.sha256(b'3mf-bytes').hexdigest(),
                progress=lambda got, total: seen.append((got, total)))
            self.assertTrue(os.path.exists(dest))
        self.assertEqual(seen, [(4, 9), (9, 9)])

    def test_a_cancel_stops_the_download_and_leaves_nothing(self):
        session = FakeSession(FakeResponse(chunks=[b'a', b'b']))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(Cancelled):
                RelayClient('https://example.test', session=session).download(
                    '/printer/download/tok', os.path.join(tmp, 'j.3mf'),
                    cancelled=lambda: True)
            self.assertEqual(os.listdir(tmp), [])

    def test_a_stall_or_reset_mid_download_names_the_bytes_and_never_the_token(self):
        session = FakeSession(BrokenStream(chunks=[b'3mf-']))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RelayError) as caught:
                RelayClient('https://example.test', session=session).download(
                    '/printer/download/s3cret-token', os.path.join(tmp, 'j.3mf'))
        self.assertEqual(str(caught.exception),
                         'the download failed after 4 bytes: ConnectionError')

    def test_network_failures_are_named_in_plain_words(self):
        cases = (
            (requests.exceptions.SSLError('bad handshake'), 'secure connection'),
            (requests.exceptions.ConnectTimeout('x'), 'did not accept the connection'),
            (requests.exceptions.ReadTimeout('x'), 'did not answer in time'),
            (requests.ConnectionError("('Connection aborted.', RemoteDisconnected('x'))"),
             'it may be restarting'),
            (requests.ConnectionError('Failed to resolve: NameResolutionError'),
             'could not be looked up (DNS)'),
            (requests.ConnectionError('[Errno 111] Connection refused'), 'refused'),
            (requests.ConnectionError('Connection reset by peer'), 'reset'),
            (requests.RequestException('something else'), 'RequestException: something else'),
        )
        for error, words in cases:
            session = FakeSession(error)
            with self.assertRaises(RelayError) as caught:
                RelayClient('https://example.test', token='t', session=session).sync({})
            self.assertIn(words, str(caught.exception))
        session = FakeSession(requests.ConnectionError('reset'))
        with self.assertRaises(RelayError) as caught:
            RelayClient('https://example.test', session=session).download(
                '/printer/download/s3cret', '/nonexistent/x')
        self.assertNotIn('s3cret', str(caught.exception))

    def test_empty_chunks_are_skipped(self):
        session = FakeSession(FakeResponse(chunks=[b'a', b'', b'b']))
        client = RelayClient('https://example.test', session=session)
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, 'job.3mf')
            client.download('/download/tok', dest)
            with open(dest, 'rb') as fh:
                self.assertEqual(fh.read(), b'ab')


class FollowingSession(FakeSession):
    """A session that follows a redirect the way `requests` does unless told not to: the
    second request, to the place the answer names, is recorded like any other."""

    def _next(self, method, url, **kwargs):
        response = super()._next(method, url, **kwargs)
        if 300 <= response.status_code < 400 and kwargs.get('allow_redirects', True):
            return super()._next(method, response.headers['Location'], **kwargs)
        return response


class TestRedirects(unittest.TestCase):
    ELSEWHERE = 'https://elsewhere.example/steal'

    def redirect(self, status=302):
        return FakeResponse(status, payload={}, headers={
            'Content-Type': 'application/json', 'Location': self.ELSEWHERE})

    def test_a_redirect_is_not_followed_and_is_a_failure_of_its_own(self):
        """A sync, a download and a telemetry request, each answered 302 to another host:
        nothing is asked of that host (the token and a download's secret stay with
        PenguinSlicer), the failure is the redirect's own, and its line names the route it
        happened on and never the place it pointed to."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        target = os.path.join(folder, 'plate.gcode.3mf')
        cases = (('/printer/connector/sync', lambda c: c.sync({'state': 'idle'})),
                 ('/printer/download/<token>',
                  lambda c: c.download('/printer/download/secret-xyz', target)),
                 ('/printer/connector/telemetry', lambda c: c.telemetry({'reports': []},
                                                                        token='t')),
                 ('/printer/connector/pair', lambda c: c.exchange('7K3MQ9XW')),
                 ('/printer/connector/ping', lambda c: c.ping()))
        for status in (301, 302, 303, 307, 308):
            for route, call in cases:
                with self.subTest(status=status, route=route):
                    session = FollowingSession(self.redirect(status),
                                               FakeResponse(payload={'job': None}))
                    client = RelayClient('https://example.test', token='t',
                                         session=session)
                    with self.assertRaises(RelayRedirected) as caught:
                        call(client)
                    self.assertEqual(len(session.calls), 1)
                    self.assertTrue(session.calls[0][1].startswith('https://example.test/'))
                    self.assertIs(session.calls[0][2]['allow_redirects'], False)
                    text = str(caught.exception)
                    self.assertIn(route, text)
                    self.assertIn('redirect', text)
                    self.assertNotIn('elsewhere', text)
                    self.assertNotIn('secret-xyz', text)
                    self.assertIsInstance(caught.exception, RelayError)
                    self.assertFalse(os.path.exists(target))

    def test_every_request_asks_for_no_redirect(self):
        session = FakeSession(FakeResponse(payload={'job': None}),
                              FakeResponse(payload={'ok': True}))
        client = RelayClient('https://example.test', token='t', session=session)
        client.sync({})
        client.ping()
        self.assertEqual([call[2]['allow_redirects'] for call in session.calls],
                         [False, False])


if __name__ == '__main__':
    unittest.main()
