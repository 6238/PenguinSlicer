"""`ProcessShop`: link_faults.py's `Shop` whose connector is a process on the wire (wire.py).

The relay, the link with its faults, the stand-in printer, the page's calls and the clocks
are `Shop`'s own. What differs is what a connector is: a process, started from the settings
folder `tmp_path`, that is killed when it dies and leaves only its files behind. The printer
is always heard as messages (`ShopLibrary`), and the connector makes its own picture of them.

`at_point(point, action)` runs `action` once, at the next kill point of that name, one of
the `points` the shop was made with; an action that raises `ConnectorDied` ends the process
there."""

import base64
import json
import os

import requests

from penguin_delivery_connector import start_record
from penguin_delivery_connector.config import ConnectorConfig, load_config, save_config
from penguin_delivery_connector.printer import UploadFailed

import connector_fakes
import joined_steps
from harness import wire
from link_faults import BASE, JOB_SLEEP_LIMIT_SECONDS, Shop, ShopLibrary
from secret_guard import GUARD
from service_fakes import CODE, CONNECTOR

#: The start rules' figures (README-details.md, "How a start is decided"), as every connector
#: has them unless `seconds` says otherwise. test_harness.py holds the Python connector to them.
START_SLOW_SECONDS = 60.0
START_SETTLE_SECONDS = 300.0

#: The H2S's answer to the model question, as `_ShopMqtt` of link_faults.py gives it.
MODEL_ANSWER = {'info': {'command': 'get_version', 'sequence_id': '0',
                         'module': [{'name': 'ota', 'product_name': 'Bambu Lab H2S'}]}}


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
    return 'reset'


class SettingsFile:
    """The connector's settings as its file has them now, for `Shop.online` to read."""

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
    process, none before it connected. One for each process, which connects anew."""

    def __init__(self, shop, printer, whole_after):
        super().__init__(shop, printer, whole_after)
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
        self._events += [{'connected': True}, {'message': MODEL_ANSWER}]

    def _on_message(self, _client, _userdata, message):
        self._events.append({'message': json.loads(message.payload)})

    def events(self):
        if not self._listened_to:
            return []
        self.hear()
        if self._told_connected and not self.connected:
            self._told_connected = False
            self._replies = []
            self._events.append({'connected': False})
        while self._replies and self._replies[0][0] < self.shop():
            self._events.append(self._replies.pop(0)[1])
        events, self._events = self._events, []
        return [{'printer': joined_steps.STAND_IN_VALUES['serial'], **event}
                for event in events]


class ConnectorProcess(wire.Process):
    def tick(self):
        self.do('tick')


class ProcessShop(Shop):
    """`seconds` are the settings of time of `open`, `rand` its numbers, `start` how a
    connector's process is started (wire.py)."""

    def __init__(self, tmp_path, *, rand=(0.5,), whole_after=0, seconds=None, start=None,
                 points=(), new_codes=(), record=None, guard_s=wire.GUARD_SECONDS):
        self.seconds = dict(seconds or {})
        self.start_slow_seconds = self.seconds.get('start_slow_seconds', START_SLOW_SECONDS)
        self.start_settle_seconds = self.seconds.get('start_settle_seconds',
                                                     START_SETTLE_SECONDS)
        self._start = start or wire.chosen_connector()
        self._new_codes = list(new_codes)
        self._record = record
        self._guard_s = guard_s
        self._points = dict.fromkeys(points)
        self.printer_id = None
        self.process = None
        #: Every process this shop started, the running one last.
        self.processes = []
        path = str(tmp_path / 'config.toml')
        save_config(ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR, path=path))
        super().__init__(tmp_path, rand=list(rand), linked=True, whole_after=whole_after)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.process.end()
        return False

    # -- the connector ---------------------------------------------------------------------

    def new_connector(self, instance=None):
        assert instance is None, 'a process makes its own instance name'
        if self.process is not None:
            self.process.end()
        self.config = SettingsFile(str(self.tmp_path / 'config.toml'))
        self.heard = Messages(self, self.printer, self.whole_after)
        self._sleep = connector_fakes.SleepBound(self.job_sleep, 'the shop connector',
                                                 seconds=JOB_SLEEP_LIMIT_SECONDS)
        self.process = ConnectorProcess(
            self._start, clock=lambda: (self.mono(), self()), told=self._told,
            events=self.heard.events, guard_s=self._guard_s, record=self._record,
            answers={'http': self._http, 'sleep': self._slept, 'connect': self._connect,
                     'ask_report': self._ask_report, 'upload': self._upload,
                     'delete': self._delete, 'start': self._start_command,
                     'stop': self._stop, 'answer_warning': self._answer_warning,
                     'check_addition': self._check_addition,
                     'point': self._point})
        self.processes.append(self.process)
        self.process.do('open', wire=wire.WIRE, home=str(self.tmp_path), code=CODE,
                        new_codes=self._new_codes, rand=self.rand, seconds=self.seconds,
                        additions='at_once', points=list(self._points))
        return self.process

    @property
    def start_record_path(self):
        """The note of a start of the shop's printer."""
        return str(self.tmp_path / f'start-{self.printer_id}.json')

    def save_note(self, *, job_id, remote_name, phase=start_record.SENT):
        """Put a note of a start in the connector's settings folder, as an earlier process of
        it would have left one."""
        start_record.save(self.start_record_path, job_id=job_id, remote_name=remote_name,
                          printer=self.config.printer_serial, phase=phase, wall=self)

    def at_point(self, point, action):
        """Run `action` once, at the next kill point `point`; when it returns `fail`, the
        note cannot be written there."""
        assert point in self._points, point
        self._points[point] = action

    # -- its questions ---------------------------------------------------------------------

    def _http(self, method, path, headers, body, timeout):
        try:
            answer = self.link._send(method, BASE + path, headers=headers, json=body,
                                     timeout=timeout)
        except requests.RequestException as error:
            return {'failed': failure_word(error)}
        given = {'status': answer.status_code, 'headers': dict(answer.headers), 'chunks': []}
        try:
            for chunk in answer.iter_content(64 * 1024):
                given['chunks'].append(base64.b64encode(chunk).decode())
        except requests.RequestException as error:
            given['broken'] = failure_word(error)
        return given

    def _slept(self, seconds):
        self._sleep(seconds)

    def _is_ours(self, printer):
        assert printer == joined_steps.STAND_IN_VALUES['serial'], printer

    def _connect(self, printer):
        self._is_ours(printer)
        self.heard.begin()

    def _ask_report(self, printer):
        self._is_ours(printer)
        self.heard.asked.append(self())

    def _upload(self, printer, name, file, size):
        self._is_ours(printer)
        assert os.path.getsize(file) == size
        try:
            self.printer.upload(file, name)
        except UploadFailed as error:
            return {'failed': str(error)}
        return {'ok': True}

    def _delete(self, printer, name):
        self._is_ours(printer)
        outcome, said = self.printer.delete(name)
        return {'outcome': outcome, 'said': said}

    def _start_command(self, printer, name, source):
        self._is_ours(printer)
        try:
            # A start naming no source reaches the stand-in with one argument, for the tests
            # that wrap its start.
            accepted = (self.printer.start(name) if source is None
                        else self.printer.start(name, source))
        except OSError as error:
            return {'failed': str(error)}
        return {'accepted': accepted}

    def _stop(self, printer, sequence_id):
        self._is_ours(printer)
        accepted = self.printer.stop()
        if accepted and self.printer.reply:
            self.heard.reply('stop', self.printer.reply, sequence_id)
        return {'accepted': accepted}

    def _answer_warning(self, printer, command, print_error, job_id, sequence_id):
        self._is_ours(printer)
        accepted = self.printer.answer_warning(command, print_error, job_id)
        if accepted and self.printer.reply:
            self.heard.reply(command, self.printer.reply, sequence_id)
        return {'accepted': accepted}

    def _check_addition(self, address, ports, serial):
        return {'result': joined_steps.APPLIED_CHECK(address, ports, serial, None)}

    def _point(self, point, file):
        assert file == self.start_record_path, file
        action, self._points[point] = self._points[point], None
        said = action() if action is not None else None
        return {'fail': True} if said == 'fail' else {'go': True}

    # -- what it tells ---------------------------------------------------------------------

    def _told(self, message):
        if message['tell'] == 'read':
            self._is_ours(message['printer'])
            picture = {key: message[key] for key in ('state', 'whole', 'report_age_s',
                                                     'job_name', 'file')}
            self.printer.last_read = picture
            self.printer.reads.append((self(), picture))
        elif message['tell'] == 'disconnect':
            self._is_ours(message['printer'])
            self.heard.stop()
        elif message['tell'] == 'line':
            # The suite's checks of every line a connector writes (conftest.py).
            if message['screen']:
                GUARD.note_screen(message['text'])
            GUARD.note_log_file(message['text'])
            self.logged.append(message['text'])
        else:
            raise wire.WireFault(f'the process tells what no one knows: {message}')
