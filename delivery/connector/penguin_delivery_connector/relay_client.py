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
import re

import requests

from penguin_delivery_connector import USER_AGENT, abilities, print_stop, warning_answer

#: The most entries of a sync answer's `remove` that are read (the relay names at most 20 for
#: each printer, and a connector holds at most ten).
MAX_REMOVE = 200
#: The most entries of each other list of a sync answer that are read: no honest relay sends
#: more for ten printers.
MAX_LISTED = 50
_PRINTER_ID = re.compile(r'p[0-9a-f]{16}')
_ASK_ID = re.compile(r'v[0-9a-f]{16}')
_PICTURE_ID = re.compile(r'i[0-9a-f]{16}')
#: A serial number's first three characters, and a model's short form, as `model_marks` holds
#: them.
_MARK = re.compile(r'[0-9A-Za-z]{1,8}')
MAX_MODEL_CHARS = 64


def is_printer_id(value):
    return isinstance(value, str) and _PRINTER_ID.fullmatch(value) is not None


def _printer_of(item):
    """The printer an item of a sync answer names: its id, or None for an item that names
    none (which the run loop gives to the connector's only printer)."""
    value = item.get('printer')
    return value if is_printer_id(value) else None


def read_remove(value):
    """The sync answer's `remove`: its first MAX_REMOVE entries `{"printer", "file"}` whose
    file is a text; anything else is none. Each name is checked by the run loop
    (file_removal.py), never here."""
    if not isinstance(value, list):
        return []
    return [{'printer': _printer_of(item), 'file': item['file']}
            for item in value[:MAX_REMOVE]
            if isinstance(item, dict) and isinstance(item.get('file'), str)]


def _read_print_stops(value):
    """`print_stops`: each checked against the contract's form (print_stop.read), with its
    printer; (the stops, how many were of another form)."""
    if not isinstance(value, list):
        return [], 0 if value is None else 1
    stops, dropped = [], 0
    for item in value[:MAX_LISTED]:
        if not isinstance(item, dict):
            dropped += 1
            continue
        stop, bad = print_stop.read({k: v for k, v in item.items() if k != 'printer'})
        if stop is None:
            dropped += int(bad)
            continue
        stops.append(dict(stop, printer=_printer_of(item)))
    return stops, dropped


def _read_warning_answers(value):
    """`warning_answers`: each checked against the contract's form (warning_answer.read), with its
    printer; (the answers, how many were of another form)."""
    items = value[:MAX_LISTED] if isinstance(value, list) else []
    read = [warning_answer.read({k: v for k, v in item.items() if k != 'printer'})
            if isinstance(item, dict) else None for item in items]
    return ([dict(answer, printer=_printer_of(item)) for answer, item in zip(read, items)
             if answer is not None],
            read.count(None) + int(value is not None and not isinstance(value, list)))


def _read_printers(value):
    """`printers`: `{"printer", "name", "printer_family"}` for each printer of the connector
    the relay knows, for its screen and the link's reading of its family; never a list to
    forget by."""
    if not isinstance(value, list):
        return []
    read = []
    for item in value[:MAX_LISTED]:
        if not isinstance(item, dict) or not is_printer_id(item.get('printer')):
            continue
        name = item.get('name')
        family = item.get('printer_family')
        read.append({'printer': item['printer'],
                     'name': name.strip()[:MAX_MODEL_CHARS] if isinstance(name, str) else '',
                     'printer_family': family if isinstance(family, dict) else None})
    return read


def _read_marks(value):
    if not isinstance(value, dict):
        return {}
    return {key: model for key, model in list(value.items())[:MAX_LISTED]
            if isinstance(key, str) and _MARK.fullmatch(key) and isinstance(model, str)
            and 0 < len(model) <= MAX_MODEL_CHARS}


def _read_asks(value):
    if not isinstance(value, list):
        return []
    return [{'ask': item['ask'], 'printer': item['printer']} for item in value[:MAX_LISTED]
            if isinstance(item, dict) and isinstance(item.get('ask'), str)
            and _ASK_ID.fullmatch(item['ask']) and is_printer_id(item.get('printer'))]


def _read_pictures(value):
    """The asks for a camera picture, each `{"picture", "printer", "camera"}`; one of another
    shape is dropped. The camera's form and path are judged where they are used, which can
    answer (camera_pictures.py)."""
    read = []
    for item in value[:MAX_LISTED] if isinstance(value, list) else ():
        camera = item.get('camera') if isinstance(item, dict) else None
        if not isinstance(camera, dict) or not isinstance(item.get('picture'), str) \
                or not _PICTURE_ID.fullmatch(item['picture']) \
                or not is_printer_id(item.get('printer')):
            continue
        form, port, path = camera.get('form'), camera.get('port'), camera.get('path')
        if isinstance(form, str) and isinstance(path, str) and type(port) is int \
                and 0 < port < 65536:
            read.append({'picture': item['picture'], 'printer': item['printer'],
                         'camera': {'form': form, 'port': port, 'path': path}})
    return read


def _read_jobs(value):
    if value is None:
        return []
    if not isinstance(value, list):
        raise RelayError(f"sync answered jobs of the wrong shape ({value!r:.120})")
    for job in value:
        if not (isinstance(job, dict) and isinstance(job.get('id'), str) and job.get('id')):
            raise RelayError(f"sync answered a job of the wrong shape ({job!r:.120})")
    return list(value[:MAX_LISTED])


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
    """The relay answered a bare 403 {"error": "unpaired"}: no record names the pairing of the
    token (a lost or restored record, a front server of before during a deploy's overlap).
    Rule 8: the connector keeps its token and every printer, says once that PenguinSlicer did
    not recognise its pairing, and tries again by the one retry policy. `sent_token` is the
    token the request carried."""

    def __init__(self, message, sent_token=None):
        super().__init__(message)
        self.sent_token = sent_token


class Removed(Unpaired):
    """The relay answered 403 {"error": "unpaired", "removed": true, "pairing": <paired_at>}:
    a user removed the printer connector, and the token is of the pairing removed. Acted on
    only when `pairing` is the connector's own and `sent_token` the token it holds now (rule
    8): then it forgets that pairing's printers and its token and shows a new pairing code."""

    def __init__(self, message, pairing, sent_token=None):
        super().__init__(message, sent_token)
        self.pairing = pairing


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
        #: What the answer that last gave a token said of the printers (`exchange`).
        self.last_paired: dict | None = None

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

    def _refused(self, response, what, sent_token=None):
        """The refusals of a route with a token: 401 `repair` (the token does not verify), the
        403 of a removed pairing (`Removed`, naming its `paired_at`) and the bare 403
        `unpaired` (`Unpaired`), each read only from the relay's own JSON body (rule 8).
        `sent_token` is the token the request carried. Any other 403 (a relay that asks for
        HTTPS, a proxy's page) is left to `_check`, a plain failure."""
        if response.status_code == 401:
            raise TokenRejected("PenguinSlicer rejected the token")
        if response.status_code == 403:
            content_type = (response.headers.get('Content-Type') or '').lower()
            if 'json' not in content_type:
                return
            try:
                payload = response.json()
            except ValueError:
                return
            if not isinstance(payload, dict) or payload.get('error') != 'unpaired':
                return
            pairing = payload.get('pairing')
            if payload.get('removed') is True and isinstance(pairing, str) and pairing:
                raise Removed(f"{what} answered 403: this printer connector was removed in "
                              "PenguinSlicer", pairing, sent_token)
            raise Unpaired(f"{what} answered 403: PenguinSlicer did not recognise this "
                           "printer connector's pairing", sent_token)

    def exchange(self, pairing_code, *, connector=None, pairing=None):
        """Offer the pairing code with the connector id and the earlier pairing the connector
        holds (`{"group", "paired_at"}`, or None), and take the token once a user has typed
        the code. None means "not yet": nobody has typed this code, or it is no longer on
        offer. The offer carries no token.

        `last_paired` is then what the answer that gave the token says of the printers:
        `{"connector_name", "kept", "earlier_removed", "said"}`, `said` true only when the
        answer holds `kept` as a list (an answer of before says nothing, and the connector
        then keeps every printer); None until a token is given."""
        body = {'code': pairing_code}
        if connector:
            body['connector'] = connector
        body['pairing'] = ({'group': pairing.get('group') or '',
                            'paired_at': pairing.get('paired_at') or ''}
                           if isinstance(pairing, dict) and pairing.get('paired_at') else None)
        response = self._request('POST', '/printer/connector/pair', authorized=False,
                                 json=body)
        self._check(response, 'pair', handled=(404,))
        if self._relays_404(response, 'pair', 'not paired'):
            return None
        payload = self._payload(response)
        token = payload.get('token')
        if not token or not isinstance(token, str):
            raise RelayError("pair answered 200 with no token")
        kept = payload.get('kept')
        name = payload.get('connector_name')
        self.last_paired = {
            'connector_name': name.strip()[:MAX_MODEL_CHARS] or None
            if isinstance(name, str) else None,
            'kept': [p for p in kept[:MAX_LISTED] if is_printer_id(p)]
            if isinstance(kept, list) else [],
            'earlier_removed': payload.get('earlier_removed') is True,
            'said': isinstance(kept, list)}
        self.token = token
        return token

    def sync(self, body):
        """Post a sync body; return the first job of the answer, or None (the shorthand of a
        connector with one printer)."""
        jobs = self.sync_answer(body)['jobs']
        return jobs[0] if jobs else None

    #: A held sync's time limit: the relay holds it up to 55 s, so the connector waits that
    #: and twenty seconds more for its answer before it counts the sync as failed.
    HELD_SYNC_TIMEOUT = 75.0

    def sync_answer(self, body, job_progress=None, *, hold=False):
        """Post the sync body (contracts/connector-relay.md, To be built: `boot`, `os`,
        `connection_changes`, `checking`, `printers`) and read its whole answer, each list
        checked item by item: {"jobs", "print_stops", "print_stops_dropped",
        "warning_answers", "warning_answers_dropped", "remove",
        "connection_changes", "printers", "forget", "assign", "connector_name",
        "model_marks", "values_asked", "pictures_asked", "holds", "stopping", "printer_messages",
        "printer_messages_filter", "token"}. With `hold`, the sync asks to be held (`"hold":
        true`) and waits up to HELD_SYNC_TIMEOUT for its answer. `token` is a new token when
        the relay hands one, else None. `holds` is true when the relay says it holds an idle
        sync, `stopping` when it is stopping for a deploy; anything but `true` is false.
        `job_progress`, when given, goes at the top level (a stand-in's form)."""
        body = dict(body)
        if job_progress is not None:
            body['job_progress'] = job_progress
        timeout = self.timeout
        if hold:
            body['hold'] = True
            timeout = max(self.timeout, self.HELD_SYNC_TIMEOUT)
        sent = self.token
        response = self._request('POST', '/printer/connector/sync', json=body, timeout=timeout)
        self._refused(response, 'sync', sent)
        self._check(response, 'sync')
        payload = self._payload(response)
        jobs = _read_jobs(payload.get('jobs'))
        # `token`: a new token the relay hands a connector whose token was signed with its
        # previous secret key. The client does not switch to it: the run loop does, once it
        # has saved it.
        token = payload.get('token')
        # `print_stops`: each checked against the contract's form; one of another shape is
        # dropped (counted in `print_stops_dropped`), never acted on.
        stops, dropped = _read_print_stops(payload.get('print_stops'))
        warned, warned_dropped = _read_warning_answers(payload.get('warning_answers'))
        changes = payload.get('connection_changes')
        assign = payload.get('assign')
        name = payload.get('connector_name')
        # `printer_messages`: whether to send the printer's messages; left out is no.
        # `printer_messages_filter`: as sent; the store reads it (printer_messages.py).
        # `remove`: the files to remove from each printer; the run loop checks each name
        # for itself (file_removal.py). `connection_changes`: as sent, each read by
        # connection_change.read or the additions' reader.
        return {'jobs': jobs, 'holds': payload.get('holds') is True,
                'stopping': payload.get('stopping') is True,
                'printer_messages': payload.get('printer_messages') is True,
                'printer_messages_filter': payload.get('printer_messages_filter'),
                'print_stops': stops, 'print_stops_dropped': dropped,
                'warning_answers': warned, 'warning_answers_dropped': warned_dropped,
                'remove': read_remove(payload.get('remove')),
                'connection_changes': [c for c in changes[:MAX_LISTED] if isinstance(c, dict)]
                if isinstance(changes, list) else [],
                'printers': _read_printers(payload.get('printers')),
                'forget': [p for p in payload.get('forget')[:MAX_LISTED] if is_printer_id(p)]
                if isinstance(payload.get('forget'), list) else [],
                'assign': {'printer': assign['printer']}
                if isinstance(assign, dict) and is_printer_id(assign.get('printer')) else None,
                'connector_name': name.strip()[:MAX_MODEL_CHARS] or None
                if isinstance(name, str) else None,
                'model_marks': _read_marks(payload.get('model_marks')),
                'values_asked': _read_asks(payload.get('values_asked')),
                'pictures_asked': _read_pictures(payload.get('pictures_asked')),
                'token': token if isinstance(token, str) and token else None}

    #: The most bytes of the answer for a printer's three values (the contract's figure).
    MAX_VALUES_BYTES = 1024

    def printer_values(self, ask, printer, *, values=None, missing=False):
        """Answer an ask for a printer's three values, once: `values` (`{"serial", "address",
        "access_code"}`, read from the settings file) or `missing` for a printer this
        connector does not hold. True when the relay took it (`204`); False when it holds no
        such ask (`404 unknown ask`), which is never sent again. No error names a value."""
        body = {'ask': ask, 'printer': printer}
        if missing or values is None:
            body['missing'] = True
        else:
            body['values'] = {'serial': values.get('serial') or '',
                              'address': values.get('address') or '',
                              'access_code': values.get('access_code') or ''}
        sent = self.token
        response = self._request('POST', '/printer/connector/printer-values', json=body)
        self._refused(response, 'printer-values', sent)
        if response.status_code in (200, 204):
            return True
        self._check(response, 'printer-values', handled=(404,))
        if self._relays_404(response, 'printer-values', 'unknown ask'):
            return False
        return True

    def picture(self, body, *, timeout):
        """Hand over a camera picture, or why there is none (camera_pictures.py). True when the
        relay took it; False when it will never take it (`404 unknown picture`, or a body it
        refuses), so it is not sent again."""
        sent = self.token
        response = self._request('POST', '/printer/connector/picture', json=body,
                                 timeout=timeout)
        self._refused(response, 'picture', sent)
        if response.status_code in (200, 204):
            return True
        if response.status_code in (400, 413):
            return False
        self._check(response, 'picture', handled=(404,))
        return not self._relays_404(response, 'picture', 'unknown picture')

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
        sent = self.token
        response = self._request('POST', f'/printer/connector/jobs/{job_id}/ack', json=body)
        self._refused(response, 'ack', sent)
        self._check(response, 'ack', handled=(404,))
        if self._relays_404(response, 'ack', 'unknown job'):
            return False
        self._payload(response)
        return True

    def start_gate(self, job_id, instance):
        """Ask the relay whether this connector process may start the job's file now. One of
        'start', 'cancelled', 'refused' (another connector process holds the start) or
        'unknown' (the relay no longer holds the job)."""
        sent = self.token
        response = self._request('POST', f'/printer/connector/jobs/{job_id}/start',
                                 json={'instance': instance})
        self._refused(response, 'start', sent)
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
        for a 401, ('removed', None) for the 403 of a removed pairing, ('unpaired', None) for a
        bare 403 `unpaired`, ('refused', None)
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
            # The 403 of a removed pairing, told from a bare one (rule 8).
            return ('removed' if payload.get('removed') is True else 'unpaired'), None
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
        sent = self.token
        response = self._request('GET', '/printer/connector/ping')
        self._refused(response, 'ping', sent)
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
