"""`Connector`: a connector's process started from its settings folder, beside whatever a test
gives it: the session its requests go through, the printers' side of its connections, the
clocks, and what it is started with. `ProcessShop` (process_shop.py) and the other joined
tests' worlds each start theirs with it."""

import base64
import json
import os

import requests

from penguin_delivery_connector.config import load_config
from penguin_delivery_connector.printer import UploadFailed

import joined_steps
from harness import wire
from link_faults import BASE, ShopLibrary
from secret_guard import GUARD
from service_fakes import CODE


#: Sentences of the connector's screen and log file that the tests look for, the same in every
#: connector. test_harness.py holds the Python connector to them.
CONNECTOR_REMOVED = ('Someone removed this printer connector in PenguinSlicer. It no longer '
                     'keeps the access codes of the printers it served there.')
NOT_RECOGNISED = ("PenguinSlicer did not recognise this printer connector's pairing. It keeps "
                  "trying. If this goes on, run {pair} on this computer to pair it again.")
PAIRED_AS = 'The printer connector is paired with PenguinSlicer as {name}.'
TOKEN_REFUSED = ("PenguinSlicer no longer accepts this printer connector's pairing. Type the "
                 "new pairing code into PenguinSlicer to pair it again. Its printers stay.")


def model_answer(model):
    """A printer's answer to the model question, in the form the H2S answered it (the hosted
    log, Sun 2026-12-13)."""
    return {'info': {'command': 'get_version', 'sequence_id': '0',
                     'module': [{'name': 'ota', 'product_name': f'Bambu Lab {model}'}]}}


def failure_word(error):
    """The wire's word for how a request failed."""
    said = str(error)
    if isinstance(error, requests.exceptions.SSLError):
        return 'not_secure'
    if isinstance(error, requests.exceptions.ConnectTimeout):
        return 'connect_timeout'
    if isinstance(error, requests.exceptions.ReadTimeout) or 'Read timed out' in said:
        return 'read_timeout'
    if 'NameResolutionError' in said:
        return 'no_name'
    if 'refused' in said:
        return 'no_connection'
    return 'closed' if 'RemoteDisconnected' in said else 'reset'


class SettingsFile:
    """The connector's settings as its file has them now, as a test reads them."""

    def __init__(self, path):
        self.path = path
        self._seen = self._read = None

    def __getattr__(self, name):
        about = os.stat(self.path)
        seen = (about.st_ino, about.st_mtime_ns, about.st_size)
        if seen != self._seen:
            self._seen, self._read = seen, load_config(self.path)
        return getattr(self._read, name)


class Messages(ShopLibrary):
    """The printer's side of the connection: the events since the last line to the connector's
    process, none before it connected. One for each process, which connects anew. `shop()` is
    the time, `printer` a `CountingPrinter`. An event put in `more` goes with the next line,
    after what the printer says by itself; with `silent` it says nothing by itself."""

    def __init__(self, shop, printer, whole_after=0,
                 serial=joined_steps.STAND_IN_VALUES['serial']):
        super().__init__(shop, printer, whole_after)
        self.serial = serial
        self.more = []
        self.silent = False
        self._events = []
        self._listened_to = self._told_connected = False
        self._replies = []
        #: When the connector asked for a whole report.
        self.asked = []
        self.mqtt_client.on_connect_handler = self._on_connect
        self.mqtt_client.on_message_handler = self._on_message

    def begin(self):
        """The connector connects to the printer, for the first time or again."""
        self.stop()
        self._listened_to = True

    def stop(self):
        self._listened_to = self._told_connected = self.connected = False
        self._events = []
        self._replies = []

    def reply(self, command, result, sequence_id):
        """The printer replies to a command, a moment later: with a line after the clock
        moved on. The form is the H2S's answer to a stop and to `ignore` as seen
        (docs/orchestration/printer/h2s-messages.md); that it answers `ignore` and `resume`
        from the network the same way is believed."""
        self._replies.append((self.shop(), {'message': {'print': {
            'command': command, 'err_code': 0, 'is_from_mqtt': True, 'param': '',
            'reason': result, 'result': result, 'sequence_id': sequence_id}}}))

    def _on_connect(self, *_args):
        if self._told_connected:
            self._events.append({'connected': False})   # a drop between two looks
        self._told_connected = True
        self._events.append({'connected': True})
        if self.inner.model is not None:
            self._events.append({'message': model_answer(self.inner.model)})

    def _on_message(self, _client, _userdata, message):
        self._events.append({'message': json.loads(message.payload)})

    def events(self):
        if not self._listened_to:
            return []
        if not self.silent:
            self.hear()
        if self._told_connected and not self.connected:
            self._told_connected = False
            self._replies = []
            self._events.append({'connected': False})
        while self._replies and self._replies[0][0] < self.shop():
            self._events.append(self._replies.pop(0)[1])
        events, self._events = self._events + self.more, []
        self.more = []
        return [{'printer': self.serial, **event} for event in events]


class Connector(wire.Process):
    """One connector, started from the settings folder `home` and opened.

    - `session` takes its requests, as `requests` does (`FaultyLink`, `InProcessSession`).
    - `now` and `wall` are its clocks; `sleep(seconds)` moves them.
    - `printers` are the printers' sides (`Messages`), found by their serial numbers.
    - `check(address, ports, serial)` is the check of an added printer.
    - `at_point(point)` is what the harness does at a kill point.
    - `said(line)` is called with each line it writes, `sends(path, body)` with each request.
    - `new_answer(path, answer)`, set by a test, gives the JSON answer the connector gets in
      place of the one the relay gave.
    - `opened` are the other keys of `open`."""

    def __init__(self, home, session, *, now, wall, sleep, printers, code=CODE, new_codes=(),
                 rand=(0.5,), seconds=None, additions='at_once', points=(), at_point=None,
                 check=lambda address, ports, serial: 'applied', said=lambda line: None,
                 sends=lambda path, body: None, start=None, guard_s=wire.GUARD_SECONDS,
                 record=None, answers=None, **opened):
        self.home = str(home)
        self.settings = SettingsFile(os.path.join(self.home, 'config.toml'))
        self.session = session
        self.printers = {heard.serial: heard for heard in printers}
        self.new_answer = None
        #: The body of its last sync, and the answers that reached it (`answer`).
        self.synced = None
        self._answers = {}
        self._said, self._sends, self._check, self._at_point = said, sends, check, at_point
        super().__init__(
            start or wire.chosen_connector(), clock=lambda: (now(), wall()), told=self._told,
            events=self._events, guard_s=guard_s, record=record,
            answers={'http': self._http, 'sleep': lambda seconds: sleep(seconds),
                     'connect': self._connect, 'ask_report': self._ask_report,
                     'upload': self._upload, 'delete': self._delete,
                     'start': self._start_command, 'stop': self._stop,
                     'answer_warning': self._answer_warning,
                     'check_addition': self._check_addition, 'point': self._point,
                     **(answers or {})})
        self.do('open', wire=wire.WIRE, home=self.home, code=code, new_codes=list(new_codes),
                rand=list(rand), seconds=dict(seconds or {}), additions=additions,
                points=list(points), **opened)

    def tick(self):
        self.do('tick')

    @property
    def busy(self):
        """Is it inside a command, its question not answered yet?"""
        return bool(self._open)

    def answer(self, route):
        """The last answer to a `sync` or an offer (`pair`) taken that reached it, or None."""
        return json.loads(self._answers[route]) if route in self._answers else None

    def _events(self):
        return [event for heard in self.printers.values() for event in heard.events()]

    # -- its questions ---------------------------------------------------------------------

    def _http(self, method, path, headers, body, timeout):
        self._sends(path, body)
        route = path.rsplit('/', 1)[-1]
        if route == 'sync':
            self.synced = body
        elif route == 'telemetry':
            self._look_in_the_reports(body)
        try:
            answer = self.session._send(method, BASE + path, headers=headers, json=body,
                                        timeout=timeout)
        except requests.RequestException as error:
            return {'failed': failure_word(error)}
        given = {'status': answer.status_code, 'headers': dict(answer.headers), 'chunks': []}
        chunks = []
        try:
            chunks.extend(answer.iter_content(64 * 1024))
        except requests.RequestException as error:
            given['broken'] = failure_word(error)
        if self.new_answer is not None and route in ('sync', 'pair'):
            chunks = [json.dumps(self.new_answer(path, answer.json())).encode()]
        if answer.status_code == 200 and route in ('sync', 'pair') and 'broken' not in given:
            self._answers[route] = b''.join(chunks)
        given['chunks'] = [base64.b64encode(chunk).decode() for chunk in chunks]
        return given

    def _look_in_the_reports(self, body):
        """The suite's checks of every report and every printer's message a connector sends
        (conftest.py)."""
        for report in body.get('reports') or ():
            GUARD.note_report(report, (self.home,))
        for message in body.get('printer_messages') or ():
            GUARD.note_printer_message(message)

    def _connect(self, printer):
        self.printers[printer].begin()

    def _ask_report(self, printer):
        self.printers[printer].asked.append(self.printers[printer].shop())

    def _upload(self, printer, name, file, size):
        assert os.path.getsize(file) == size
        try:
            self.printers[printer].inner.upload(file, name)
        except UploadFailed as error:
            return {'failed': str(error)}
        return {'ok': True}

    def _delete(self, printer, name):
        outcome, said = self.printers[printer].inner.delete(name)
        return {'outcome': outcome, 'said': said}

    def _start_command(self, printer, name, source):
        truth = self.printers[printer].inner
        try:
            # A start naming no source reaches the stand-in with one argument, for the tests
            # that wrap its start.
            accepted = truth.start(name) if source is None else truth.start(name, source)
        except OSError as error:
            return {'failed': str(error)}
        return {'accepted': accepted}

    def _stop(self, printer, sequence_id):
        heard = self.printers[printer]
        accepted = heard.inner.stop()
        if accepted and heard.inner.reply:
            heard.reply('stop', heard.inner.reply, sequence_id)
        return {'accepted': accepted}

    def _answer_warning(self, printer, command, print_error, job_id, sequence_id):
        heard = self.printers[printer]
        accepted = heard.inner.answer_warning(command, print_error, job_id)
        if accepted and heard.inner.reply:
            heard.reply(command, heard.inner.reply, sequence_id)
        return {'accepted': accepted}

    def _check_addition(self, address, ports, serial):
        return {'result': self._check(address, ports, serial)}

    def _point(self, point, file):
        said = self._at_point(point, file)
        return {'fail': True} if said == 'fail' else {'go': True}

    # -- what it tells ---------------------------------------------------------------------

    def _told(self, message):
        if message['tell'] == 'read':
            truth = self.printers[message['printer']].inner
            picture = {key: message[key] for key in ('state', 'whole', 'report_age_s',
                                                     'job_name', 'file')}
            truth.last_read = picture
            truth.reads.append((self.printers[message['printer']].shop(), picture))
        elif message['tell'] == 'disconnect':
            self.printers[message['printer']].stop()
        elif message['tell'] == 'line':
            # The suite's checks of every line a connector writes (conftest.py).
            if message['screen']:
                GUARD.note_screen(message['text'])
            GUARD.note_log_file(message['text'])
            self._said(message['text'])
        else:
            raise wire.WireFault(f'the process tells what no one knows: {message}')
