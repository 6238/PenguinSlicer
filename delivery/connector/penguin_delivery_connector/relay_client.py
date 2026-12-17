"""The connector's side of the relay protocol. Outbound HTTPS only; no ports are opened on the
connector's computer and nothing on its network has to be reachable from outside.

Every method translates an HTTP answer into one of five outcomes the run loop knows how to
handle: a value, TokenRejected (pair again with a new code), Unpaired (say so and wait for
`pair`), RateLimited (honour Retry-After), or a plain RelayError (log, back off, try again).
Every answer is checked for its shape before it is used: a web page instead of JSON (a
captive portal or a proxy), truncated JSON, or JSON of the wrong shape is a RelayError
naming what arrived, never an AttributeError deep in the run loop.
"""

import hashlib
import os

import requests

from penguin_delivery_connector import USER_AGENT, abilities, print_stop

#: The most names of a sync answer's `remove` that are read (the relay names at most 20).
MAX_REMOVE = 20


def read_remove(value):
    """The sync answer's `remove`: its first MAX_REMOVE texts; anything but a list is none.
    Each name is checked by the run loop (file_removal.py), never here."""
    if not isinstance(value, list):
        return []
    return [name for name in value[:MAX_REMOVE] if isinstance(name, str)]


class RelayError(Exception):
    """Any failure talking to the backend. The run loop logs it and backs off."""


class RelayUnreachable(RelayError):
    """No answer from the relay itself: the connection failed or timed out before an
    answer, or the relay or a proxy in front of it answered 5xx. Most often the front server
    being deployed; the connector waits and asks again."""


class RelayRedirected(RelayError):
    """The server answered a redirect (300 to 399). The connector follows none: a redirect
    would carry its token, or a download's secret, to wherever the answer pointed. The line
    names the route and never the place, which anyone on a plain connection could choose."""


class DownloadCorrupt(RelayError):
    """The sliced file arrived, but not as the relay described it: the wrong length or the
    wrong checksum. Retrying may help; starting it would not."""


class Cancelled(Exception):
    """The delivery job was cancelled while its file was downloading."""


class TokenRejected(RelayError):
    """The relay answered 401 with {"error": "repair"}: the token verifies under none of
    its secret keys. The connector blanks it and shows a new pairing code at once.

    Happens after the relay's secret key was replaced while the connector was off for more than
    a week, or on one machine after a restart that made a new key.
    """


class Unpaired(RelayError):
    """The relay answered 403 with {"error": "unpaired"}: the token verifies, but the group
    has unpaired this connector. Final: the connector blanks its token, says so on its screen and
    sends nothing more until `pair` is run again."""


class RateLimited(RelayError):
    def __init__(self, retry_after):
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after


class ChallengeDetected(RelayError):
    """An HTML body arrived on a JSON route -- almost always a Cloudflare challenge page.

    Named rather than parsed, so the status command can tell an administrator what is
    actually happening instead of reporting a JSON parse error."""


def _reason(error):
    """A network failure in plain words, so the connector's log reads as what happened (the
    relay restarted, the name did not resolve) rather than as a traceback-like repr."""
    text = str(error)
    if isinstance(error, requests.exceptions.SSLError):
        return 'the secure connection to PenguinSlicer failed (TLS)'
    if isinstance(error, requests.exceptions.ConnectTimeout):
        return 'PenguinSlicer did not accept the connection in time'
    if isinstance(error, requests.exceptions.ReadTimeout):
        return 'PenguinSlicer did not answer in time'
    if 'RemoteDisconnected' in text or 'Connection aborted' in text:
        return 'PenguinSlicer closed the connection before answering (it may be restarting)'
    if 'NameResolution' in text or 'Name or service not known' in text or \
            'getaddrinfo' in text:
        return "PenguinSlicer's name could not be looked up (DNS)"
    if 'Connection refused' in text:
        return 'PenguinSlicer refused the connection'
    if 'reset' in text.lower():
        return 'the connection to PenguinSlicer was reset'
    return f'{error.__class__.__name__}: {text.splitlines()[0][:160] if text else ""}'


class RelayClient:
    """One long-lived HTTP session to the backend.

    `backend_url` comes from the connector's config file, and the connector joins it with the path
    a job carries, so a development server reached as localhost by the browser and by a LAN
    address from the connector's computer works with no extra configuration."""

    def __init__(self, backend_url, token=None, *, session=None, timeout=20.0):
        self.backend_url = (backend_url or '').rstrip('/')
        self.token = token or None
        self.timeout = timeout
        self._session = session if session is not None else requests.Session()
        #: The abilities the relay listed on its last answer (`abilities.HEADER`), each answer
        #: replacing the last; none until an answer has been read.
        self.relays_abilities: frozenset[str] = frozenset()
        #: The `printer_messages_through` of the last telemetry answer (`telemetry`).
        self.printer_messages_through: int | None = None

    def relay_can(self, ability):
        """Did the relay's last answer list this ability? The connector uses a new thing only
        when it did."""
        return ability in self.relays_abilities

    # -- plumbing ----------------------------------------------------------------------

    def _url(self, path):
        return f"{self.backend_url}{path}"

    def _headers(self, *, authorized=True):
        headers = {'User-Agent': USER_AGENT, abilities.HEADER: abilities.write(abilities.OURS)}
        if authorized and self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        return headers

    #: A rate limit longer than this is a configuration accident, not a wait worth
    #: honouring: the run loop sleeps and retries rather than stalling for hours.
    MAX_RETRY_AFTER = 300.0

    @classmethod
    def _retry_after(cls, response):
        """Seconds to wait before retrying, clamped to something a run loop can sleep on."""
        try:
            value = float(response.headers.get('Retry-After', ''))
        except (TypeError, ValueError):
            return 60.0
        return max(0.0, min(value, cls.MAX_RETRY_AFTER))

    def _payload(self, response):
        """The JSON body, or an exception naming what arrived instead."""
        content_type = (response.headers.get('Content-Type') or '').lower()
        if 'json' not in content_type:
            body = (response.text or '').lstrip()[:200]
            raise ChallengeDetected(
                f"expected JSON from PenguinSlicer, got {content_type or 'no content type'} "
                f"({body!r}). A web page here is usually a captive portal, a proxy or a "
                f"bot challenge between the connector's computer and PenguinSlicer.")
        try:
            payload = response.json()
        except ValueError as e:
            raise RelayError(f"could not parse PenguinSlicer's reply: {e}") from e
        if not isinstance(payload, dict):
            raise RelayError(f"PenguinSlicer's reply was JSON of the wrong shape "
                             f"({type(payload).__name__}, not an object)")
        return payload

    def _check(self, response, what, *, handled=(), parse_body=True):
        """Everything all five calls answer alike, in one place: a rate limit, a challenge
        page, and the generic failure. Returns the status code, so a caller can act on the
        one or two answers it handles itself (`handled`, alongside 200).

        429 is translated before the body is inspected, so a rate-limit page served as HTML
        is reported as the rate limit it is and not as a challenge. `parse_body` is off for
        the download route, whose successful body is a file and never JSON."""
        status = response.status_code
        if status == 429:
            raise RateLimited(self._retry_after(response))
        if status == 200 or status in handled:
            return status
        if status >= 500:
            # A failing relay or the proxy in front of it; whatever page it sent, that is
            # what happened, not a challenge.
            raise RelayUnreachable(f"{what} answered {status} (PenguinSlicer or a proxy in "
                                   "front of it failed)")
        if parse_body:
            self._payload(response)             # names a challenge page before the rest
        raise RelayError(f"{what} answered {status}")

    def _relays_404(self, response, what, error):
        """Is this 404 the relay's own answer ({"error": <error>} as JSON)? Only then is it
        final. A 404 from anything else (a hosting platform's "application not found"
        page, a proxy's page) says nothing about the job: it is a link fault, raised as a
        RelayError (ChallengeDetected for a web page) and retried with backoff."""
        if response.status_code != 404:
            return False
        payload = self._payload(response)       # a web page raises ChallengeDetected
        if payload.get('error') != error:
            raise RelayError(f"{what} answered 404 with JSON that is not PenguinSlicer's "
                             f"({payload!r:.120})")
        return True

    def _request(self, method, path, *, authorized=True, timeout=None, token=None, **kwargs):
        # A download path carries its token: the message names the route, not the path.
        shown = '/printer/download/<token>' if path.startswith('/printer/download/') else path
        headers = self._headers(authorized=authorized and token is None)
        if token is not None:
            headers['Authorization'] = f'Bearer {token}'
        try:
            fn = self._session.post if method == 'POST' else self._session.get
            response = fn(self._url(path), headers=headers, allow_redirects=False,
                          timeout=self.timeout if timeout is None else timeout, **kwargs)
        except requests.RequestException as e:
            raise RelayUnreachable(f"{method} {shown} failed: {_reason(e)}") from e
        if 300 <= response.status_code < 400:
            response.close()
            raise RelayRedirected(
                f"{method} {shown} answered {response.status_code}, a redirect: the printer "
                "connector follows none; check PenguinSlicer's address")
        # Every answer, whatever its status, says what the relay can do now; no header is none.
        self.relays_abilities = abilities.parse(response.headers.get(abilities.HEADER))
        return response

    # -- protocol ----------------------------------------------------------------------

    def _refused(self, response, what):
        """The two refusals of a route with a token: 401 `repair` (the token does not
        verify) and 403 `unpaired` (the group unpaired this connector). Any other 403 (a relay
        that asks for HTTPS, a proxy's page) is left to `_check`, a plain failure."""
        if response.status_code == 401:
            raise TokenRejected("PenguinSlicer rejected the token")
        if response.status_code == 403:
            try:
                payload = response.json()
            except ValueError:
                return
            if isinstance(payload, dict) and payload.get('error') == 'unpaired':
                raise Unpaired(f"{what} answered 403: this connector has been unpaired")

    def exchange(self, pairing_code, *, connector=None, printer_name=None, printer_model=None,
                 former_token=None):
        """Offer the pairing code, with the connector id and the printer's name and model when
        known, and take the token once a user has typed the code. None means "not yet":
        nobody has typed this code, or it is no longer on offer. `former_token`, the token
        of the pairing `pair --fresh` started over from, goes as the offer's bearer: the
        relay's proof that the connector id offered is this connector's own."""
        body = {'code': pairing_code}
        for key, value in (('connector', connector), ('printer_name', printer_name),
                           ('printer_model', printer_model)):
            if value:
                body[key] = value
        response = self._request('POST', '/printer/connector/pair', authorized=False,
                                 token=former_token or None, json=body)
        self._check(response, 'pair', handled=(404,))
        if self._relays_404(response, 'pair', 'not paired'):
            return None
        token = self._payload(response).get('token')
        if not token:
            raise RelayError("pair answered 200 with no token")
        self.token = token
        return token

    def sync(self, snapshot, job_progress=None):
        """Post the status snapshot (and the connector's word on the job it holds); return the
        job to act on, or None."""
        return self.sync_answer(snapshot, job_progress)['job']

    #: A held sync's time limit: the relay holds it up to 55 s, so the connector waits that
    #: and twenty seconds more for its answer before it counts the sync as failed.
    HELD_SYNC_TIMEOUT = 75.0

    def sync_answer(self, snapshot, job_progress=None, *, hold=False):
        """The sync's whole answer: {"job", "holds", "stopping", "printer_messages",
        "printer_messages_filter", "print_stop", "print_stop_dropped", "remove", "token"}. With `hold`, the
        sync asks to be held (`"hold": true`) and waits up to HELD_SYNC_TIMEOUT for its
        answer. `token` is a new token when the relay hands one, else None.
        `holds` is true when the relay says it holds an idle sync (the older relay says
        nothing, which is false), `stopping` when it is stopping for a deploy; anything but
        `true` is false."""
        body = dict(snapshot)
        if job_progress is not None:
            body['job_progress'] = job_progress
        timeout = self.timeout
        if hold:
            body['hold'] = True
            timeout = max(self.timeout, self.HELD_SYNC_TIMEOUT)
        response = self._request('POST', '/printer/connector/sync', json=body, timeout=timeout)
        self._refused(response, 'sync')
        self._check(response, 'sync')
        payload = self._payload(response)
        job = payload.get('job')
        if job is not None and not (isinstance(job, dict) and isinstance(job.get('id'), str)
                                    and job.get('id')):
            raise RelayError(f"sync answered a job of the wrong shape ({job!r:.120})")
        # `token`: a new token the relay hands a connector whose token was signed with its
        # previous secret key. The client does not switch to it: the run loop does, once it
        # has saved it.
        token = payload.get('token')
        # `print_stop`: a print stop to act on, checked against the contract's form; one of
        # another shape is dropped (`print_stop_dropped`), never acted on.
        stop, dropped = print_stop.read(payload.get('print_stop'))
        # `printer_messages`: whether to send the printer's messages; left out is no.
        # `printer_messages_filter`: as sent; the store reads it (printer_messages.py).
        # `remove`: the files to remove from the printer, its first texts; the run loop
        # checks each for itself (file_removal.py).
        return {'job': job, 'holds': payload.get('holds') is True,
                'stopping': payload.get('stopping') is True,
                'printer_messages': payload.get('printer_messages') is True,
                'printer_messages_filter': payload.get('printer_messages_filter'),
                'print_stop': stop, 'print_stop_dropped': dropped,
                'remove': read_remove(payload.get('remove')),
                # `connection_change`: as sent; connection_change.read checks its shape.
                'connection_change': payload.get('connection_change'),
                'token': token if isinstance(token, str) and token else None}

    def ack(self, job_id, ok, error=None, *, code=None, detail=None, fields=None,
            printer_file=None, start_answer=None):
        """Report a job's outcome, with the failure's code, evidence and the figures that
        fill its sentence, `printer_file`, the name the file was written under on the
        printer, once it was uploaded, and `start_answer`, the printer's answer to the start
        when one was heard. False means the relay no longer holds it: final."""
        body = {'ok': bool(ok), 'error': error, 'code': code, 'detail': detail}
        if fields:
            body['fields'] = fields
        if printer_file:
            body['printer_file'] = printer_file
        if start_answer is not None:
            body['start_answer'] = start_answer
        response = self._request('POST', f'/printer/connector/jobs/{job_id}/ack', json=body)
        self._refused(response, 'ack')
        self._check(response, 'ack', handled=(404,))
        if self._relays_404(response, 'ack', 'unknown job'):
            return False
        self._payload(response)
        return True

    def start_gate(self, job_id, instance):
        """Ask the relay whether this connector process may start the job's file now. One of
        'start', 'cancelled', 'refused' (another connector process holds the start) or
        'unknown' (the relay no longer holds the job)."""
        response = self._request('POST', f'/printer/connector/jobs/{job_id}/start',
                                 json={'instance': instance})
        self._refused(response, 'start')
        self._check(response, 'start', handled=(404,))
        if self._relays_404(response, 'start', 'unknown job'):
            return 'unknown'
        outcome = self._payload(response).get('outcome')
        if outcome not in ('start', 'cancelled', 'refused'):
            raise RelayError(f"start answered an outcome of the wrong shape ({outcome!r:.60})")
        return outcome

    #: Telemetry's request waits at most this long for its answer.
    TELEMETRY_TIMEOUT = 10.0

    def telemetry(self, body, *, token=None):
        """Connector telemetry's request (telemetry.py), with `token` when the connector has one it
        may use. Returns (outcome, value): ('accepted', accepted_through), ('repair', None)
        for a 401, ('unpaired', None) for the 403 of an unpaired connector, ('refused', None)
        for a 400, ('rate_limited', Retry-After seconds) for a 429. Raises RelayUnreachable
        for no answer or a 5xx, and RelayError for anything else.

        `printer_messages_through` is then the highest printer message `seq` an accepted
        answer says the relay took, or None (any other outcome, or an answer without it),
        the way `relays_abilities` is the last answer's abilities."""
        self.printer_messages_through = None
        response = self._request('POST', '/printer/connector/telemetry', authorized=False,
                                 token=token, json=body,
                                 timeout=min(self.timeout, self.TELEMETRY_TIMEOUT))
        status = response.status_code
        if status == 429:
            return 'rate_limited', self._retry_after(response)
        if status >= 500:
            raise RelayUnreachable(f"telemetry answered {status} (PenguinSlicer or a proxy in "
                                   "front of it failed)")
        if status == 400:
            return 'refused', None
        payload = self._payload(response)
        if status == 401 and payload.get('error') == 'repair':
            return 'repair', None
        if status == 403 and payload.get('error') == 'unpaired':
            return 'unpaired', None
        through = payload.get('accepted_through')
        if status == 200 and isinstance(through, int) and not isinstance(through, bool):
            marked = payload.get('printer_messages_through')
            if isinstance(marked, int) and not isinstance(marked, bool):
                self.printer_messages_through = marked
            return 'accepted', through
        raise RelayError(f"telemetry answered {status}")

    def ping(self):
        """Read-only health check for the status command. Stores nothing on the
        relay, so it cannot disturb the running service."""
        response = self._request('GET', '/printer/connector/ping')
        self._refused(response, 'ping')
        self._check(response, 'ping')
        return self._payload(response)

    def download(self, download_path, dest_path, *, size=None, sha256=None, progress=None,
                 cancelled=None):
        """Fetch the sliced file to `dest_path`. The token in the path is the whole
        authority, so no bearer header is sent. The token is never put in an error message.

        The bytes land in a sibling `.part` file that is renamed only after the last chunk
        arrives and the file matches the `size` and `sha256` the relay gave with the job:
        a connection dropped mid-stream, or a proxy that hands back the wrong bytes, leaves
        no truncated or damaged .3mf for the printer to choke on. A stall raises after the
        session's timeout with no byte. `progress(received, size)` is called per chunk;
        `cancelled()` is asked per chunk and stops the download with Cancelled."""
        response = self._request('GET', download_path, authorized=False, stream=True)
        with response:
            self._check(response, 'download', parse_body=False)
            part_path = f"{dest_path}.part"
            digest, received = hashlib.sha256(), 0
            try:
                directory = os.path.dirname(dest_path)
                if directory:
                    os.makedirs(directory, exist_ok=True)
                with open(part_path, 'wb') as fh:
                    for chunk in response.iter_content(chunk_size=64 * 1024):
                        if cancelled is not None and cancelled():
                            raise Cancelled('the delivery job was cancelled during the '
                                            'download')
                        if chunk:
                            fh.write(chunk)
                            digest.update(chunk)
                            received += len(chunk)
                            if progress is not None:
                                progress(received, size)
                if isinstance(size, int) and received != size:
                    raise DownloadCorrupt(f"the download gave {received} bytes; "
                                          f"PenguinSlicer said {size}")
                if isinstance(sha256, str) and sha256 and digest.hexdigest() != sha256:
                    raise DownloadCorrupt("the download's checksum does not match "
                                          "PenguinSlicer's")
                os.replace(part_path, dest_path)
            except (DownloadCorrupt, Cancelled):
                self._discard(part_path)
                raise
            except (requests.RequestException, OSError) as e:
                self._discard(part_path)
                raise RelayError(f"the download failed after {received} bytes: "
                                 f"{e.__class__.__name__}") from e

    @staticmethod
    def _discard(path):
        """Remove a half-written part file, and never mask the failure that caused it.
        (A method, not a function, so the class carries everything it uses.)"""
        try:
            os.unlink(path)
        except OSError:
            pass
