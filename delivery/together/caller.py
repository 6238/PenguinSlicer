"""The stand-in caller: the front server's part of printer delivery, for one machine, on the
contract's `Relay` (contracts/relay-caller.md).

    caller = StandInCaller(store_root=..., sliced_path=..., clock=..., log=...)
    caller.start()
    caller.app          # a WSGI application: the page's printer requests and /printer/
    caller.stop()

It is what the front server is to the relay, cut down to one machine and one person: one
user of one group (`USER`), signed in on every request; one sliced file, the slice
`sample` (`SLICE`), read from a file on disk; the store a folder (`FolderStore`); the log a
function the caller is given. Its application answers the page's printer requests under
`/api/printer` as the front server answers a signed-in user's, by the relay's calls, and
hands every path under `/printer/` to `relay.connector_app` unchanged, as the front server
does. A progress stream is server-sent events, as the page's contract says.

Development only: everyone who reaches it is `USER`. It serves the relay in development
mode (the connector's requests over plain HTTP), and must never be given a network address.
"""

import hashlib
import json
import os
import queue
import secrets
import threading
from datetime import datetime, timezone

from flask import Flask, Response, jsonify, request

from penguin_delivery_relay import (Asker, FolderStore, PlateNeeds, Relay, RelaySettings,
                                    SecretKeys, SlicedFile, SlicedFileGone, StoreUnavailable,
                                    UnknownDelivery)

#: The one user, of the one group, every request is signed in as.
USER = Asker('0a1b2c3d4e5f60718293a4b5', 'Person at this computer', 'one-machine')
#: The one slice job's id, which names the sliced file.
SLICE = 'sample'
#: How long a sliced file is kept after its slice and after its last print: the front
#: server's two hours.
KEEP_S = 7200
#: A comment line on a quiet progress stream at least this often, in seconds.
HEARTBEAT_S = 15.0
#: The most bytes of a sliced file the reader hands the relay at once.
CHUNK_BYTES = 1024 * 1024


def _report(code, message, remedy, detail, retryable=False):
    return {'code': code, 'message': message, 'remedy': remedy, 'retryable': retryable,
            'detail': detail}


def bad_request(detail):
    return _report('front.bad_request', 'The server could not read this request.',
                   'Reload the page and try again; if it happens again, PenguinSlicer '
                   'needs fixing.', detail)


def slice_unknown(slice_id):
    return _report('front.slice_unknown', 'PenguinSlicer has no record of this slice.',
                   'Slice the plate again.',
                   f'no sliced file of slice {slice_id!r:.80} for this user in group '
                   f'{USER.group}')


def delivery_unknown(delivery):
    return _report('front.delivery_unknown', 'PenguinSlicer has no record of this print.',
                   "Look at the printer's status at the top of the panel.",
                   f'no delivery job {delivery!r:.80} sent by this user in group '
                   f'{USER.group}')


def store_unreachable(error):
    return _report('front.state_bucket_unreachable',
                   'The server could not reach the store where it keeps configurations '
                   'and sliced files.', 'Your work is kept; try again in a moment.',
                   f'the relay: {error.__class__.__name__}: {error}'[:1000], retryable=True)


class FileReader:
    """A sliced file read from disk in pieces, never held whole."""

    def __init__(self, path):
        self._handle = open(path, 'rb')
        self.size_bytes = os.fstat(self._handle.fileno()).st_size

    def chunks(self):
        while True:
            piece = self._handle.read(CHUNK_BYTES)
            if not piece:
                return
            yield piece

    def close(self):
        self._handle.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class OneSlicedFile:
    """The caller's sliced files: the one file at `path`, the slice `SLICE` of `USER`,
    sliced when the caller was made; kept two hours after the later of that and its last
    print's end, never while a print of it is live."""

    def __init__(self, path, clock):
        self.path = path
        self.clock = clock
        self.sliced_at = clock.now()
        with open(path, 'rb') as handle:
            data = handle.read()
        self.size_bytes = len(data)
        self.sha256 = hashlib.sha256(data).hexdigest()

    #: What the sample plate needs: the summary a slice of the default profiles writes
    #: (contracts/sliced-file.md, "Summary").
    needs = PlateNeeds(material='PETG', nozzle_diameter_mm=0.6, nozzle_flow='high_flow')

    def sliced_file(self):
        name = os.path.basename(self.path)
        return SlicedFile(slice=SLICE, user_key=USER.user_key, file=name,
                          size_bytes=self.size_bytes, sha256=self.sha256,
                          description=f'1 instance of {name.split(".")[0]}', needs=self.needs)

    def open(self, user_key, slice_id):
        if user_key != USER.user_key or slice_id != SLICE or not os.path.exists(self.path):
            raise SlicedFileGone(slice_id)
        return FileReader(self.path)

    def expiry(self, user_key, slice_id, *, print_live, last_print_ended_at):
        if print_live:
            return {'slice': slice_id, 'expires_at': None, 'expires_in_s': None}
        due = max(self.sliced_at, last_print_ended_at or 0) + KEEP_S
        now = self.clock.now()
        if due <= now:
            return None
        stamp = datetime.fromtimestamp(int(due), tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        return {'slice': slice_id, 'expires_at': stamp, 'expires_in_s': int(due - now)}


class RealClock:
    """The front server's clock on one machine: the time of day, and waits on the event."""

    def __init__(self, now):
        self._now = now

    def now(self):
        return self._now()

    def sleep(self, seconds, stop):
        return stop.wait(seconds)

    def wake(self):
        pass


class StandInCaller:
    """The relay, its store, its sliced file, and the application that is its caller.
    `clock` is the front server's clock (now, sleep, wake); `log(component, event,
    fields)` gets every line of the relay's, as the front server's log does."""

    def __init__(self, *, store_root, sliced_path, clock, log, settings=None, keys=None):
        self.clock = clock
        self.sliced = OneSlicedFile(sliced_path, clock)
        self.store = FolderStore(store_root)
        self.relay = Relay(store=self.store, sliced_files=self.sliced, clock=clock, log=log,
                           secret_keys=keys or SecretKeys(current=secrets.token_bytes(32)),
                           settings=settings or RelaySettings())
        self.page = self._page_app()

    def start(self):
        self.relay.start()
        return self

    def stop(self):
        self.relay.stop()

    def app(self, environ, start_response):
        """Every path under /printer/ to the relay, unchanged; the rest is the page's."""
        if environ.get('PATH_INFO', '').startswith('/printer/'):
            return self.relay.connector_app(environ, start_response)
        return self.page(environ, start_response)

    # -- the page's printer requests ----------------------------------------------------

    def _page_app(self):
        page = Flask(__name__)
        relay = self.relay

        def answer(made):
            response = jsonify(made.body)
            response.status_code = made.status
            for name, value in (made.headers or {}).items():
                response.headers[name] = value
            response.headers['Cache-Control'] = 'no-store'
            return response

        def body_field(name):
            body = request.get_json(silent=True)
            if not isinstance(body, dict) or not isinstance(body.get(name), str):
                return None
            return body[name]

        @page.errorhandler(UnknownDelivery)
        def unknown(_error):
            return jsonify(delivery_unknown((request.view_args or {}).get('delivery'))), 404

        @page.errorhandler(StoreUnavailable)
        def unreachable(error):
            return jsonify(store_unreachable(error)), 503

        @page.get('/api/printer')
        def printer():
            if request.args.get('slice') == SLICE:
                return answer(relay.printer(USER, plate=self.sliced.needs))
            return answer(relay.printer(USER))

        @page.get('/api/printers')
        def printers():
            if request.args.get('slice') == SLICE:
                return answer(relay.printers(USER, plate=self.sliced.needs))
            return answer(relay.printers(USER))

        @page.post('/api/printer/connectors')
        def connector_pair():
            code, name = body_field('code'), body_field('name')
            if code is None or name is None:
                return jsonify(bad_request("the body's 'code' or 'name' is missing or not a "
                                           "string")), 400
            return answer(relay.pair_connector(USER, code, name))

        @page.delete('/api/printer/connectors/<connector>')
        def connector_remove(connector):
            return answer(relay.remove_connector(USER, connector,
                                                 request.args.get('pairing', '')))

        @page.post('/api/printer/printers')
        def printer_add():
            body = request.get_json(silent=True)
            fields = ('connector', 'name', 'addition')
            if (not isinstance(body, dict) or not all(isinstance(body.get(f), str)
                                                      for f in fields)
                    or not isinstance(body.get('values'), dict)):
                return jsonify(bad_request("the body is not an addition of a printer")), 400
            return answer(relay.add_printer(USER, body['connector'], body['name'],
                                            body['values'], body['addition']))

        @page.delete('/api/printer/printers/<printer>')
        def printer_remove(printer):
            return answer(relay.remove_printer(USER, printer))

        @page.route('/api/printer/pairing', methods=['POST', 'DELETE'])
        def pairing_retired():
            # Retired with several printers, as the front server retires it.
            return jsonify(_report(
                'front.no_such_request', 'Something went wrong inside PenguinSlicer.',
                'Tell PenguinSlicer developers what you were doing when it happened.',
                f'The server does not offer this request. {request.method} '
                '/api/printer/pairing was retired with several printers; a page of before '
                'reloads for the new version')), 404

        @page.post('/api/printer/deliveries')
        def send():
            slice_id = body_field('slice')
            if slice_id is None:
                return jsonify(bad_request("the body's 'slice' is missing or not a string")), 400
            if slice_id != SLICE:
                return jsonify(slice_unknown(slice_id)), 404
            # The front server's own check of `print_from` is the front server's; here a
            # place of either form passes and anything else is sent as none.
            body = request.get_json(silent=True)
            place = body.get('print_from') if isinstance(body, dict) else None
            return answer(relay.send(USER, self.sliced.sliced_file(),
                                     place if isinstance(place, dict) else None))

        @page.get('/api/printer/deliveries/<delivery>')
        def delivery(delivery):
            return answer(relay.delivery(USER, delivery))

        @page.post('/api/printer/deliveries/<delivery>/cancel')
        def cancel(delivery):
            return answer(relay.cancel(USER, delivery))

        @page.post('/api/printer/deliveries/<delivery>/stop-following')
        def stop_following(delivery):
            return answer(relay.stop_following(USER, delivery))

        @page.post('/api/printer/print-stop')
        def print_stop():
            print_id = body_field('print')
            if print_id is None:
                return jsonify(bad_request("the body's 'print' is missing or not a string")), 400
            return answer(relay.stop_print(USER, print_id))

        @page.get('/api/printer/mine')
        def mine():
            return answer(relay.mine(USER))

        @page.get('/api/printer/deliveries/<delivery>/events')
        def events(delivery):
            reports = queue.Queue()
            subscription = relay.subscribe(USER, delivery, reports.put)
            return Response(stream(subscription, reports), mimetype='text/event-stream',
                            headers={'Cache-Control': 'no-store'})

        def stream(subscription, reports):
            """The contract's events: `version`, the first report at once, each new one,
            a comment line when fifteen seconds pass with nothing, and the end after a
            final report or when the relay says it has stopped (`None`); a stream the page
            closes closes its subscription. A stand-in for one machine, it leaves out two
            things of the front server's stream: the limit of four streams for one user,
            and the refusal of a report whose sequence does not rise (the relay's own
            subscription gives only rising ones)."""
            try:
                yield 'event: version\ndata: {"version": "stand-in"}\n\n'
                report = subscription.first
                while True:
                    yield (f'event: progress\nid: {report["sequence"]}\n'
                           f'data: {json.dumps(report)}\n\n')
                    if report['state'] in ('done', 'failed', 'cancelled'):
                        return
                    report = None
                    while report is None:
                        try:
                            report = reports.get(timeout=HEARTBEAT_S)
                        except queue.Empty:
                            yield ': keep-alive\n\n'
                            continue
                        if report is None:
                            return                  # the relay stopped: the page reopens
            finally:
                subscription.close()

        return page


def by_hand_log(out):
    """A log for a person at a terminal: one line for each of the relay's lines, its
    component, event and fields, in the order the relay gave them."""
    lock = threading.Lock()

    def log(component, event, fields):
        text = ' '.join(f'{name}={value}' for name, value in fields.items()
                        if value is not None)
        with lock:
            print(f'{component} {event} {text}'.rstrip(), file=out, flush=True)
    return log
