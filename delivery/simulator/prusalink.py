"""A simulated Prusa behind PrusaLink, for the printer connector to talk to over loopback HTTP.

    python -m simulator.prusalink --scenario whole_print --port 18080
    python -m simulator.prusalink --model MK4S --port 18081

`SimulatedPrusaLink` is an MK3S+ with the PrusaLink of a Raspberry Pi. `BuiltInPrusaLink` is a later Prusa
with the one in its own firmware; its docstring has what differs.

It answers as PrusaLink 0.8.1 does, by the answers in `tests/fixtures/prusalink-answers.json`, which
the printer connector's and the relay's readings are held to as well. Each behaviour is marked: *read*
in PrusaLink's source, *believed* (a guess), or *seen* from a printer. None is seen.

| Behaviour | Mark |
|---|---|
| One request a connection; every path but the `503` below asks for Digest (`MD5-sess`, `qop` `auth`) | read |
| A challenge holds for the `User-Agent` it was given to, for 60 s; after that a `401` with `stale` | read |
| No printer yet (`starting`): `503` to every request, before the sign-in | read |
| `PUT` needs `Content-Length` and `Content-Type` `text/x.gcode`; `409` for a name that is there, but with `Overwrite: ?1`; `400` for a forbidden letter, for a short body and for a last block of one byte | read |
| A file just sent is not found by `POST` and `DELETE` for a second | read, the second believed |
| `POST` starts it: `204`; `409` while printing, in ATTENTION, in ERROR, and for 11 s after an ending | read |
| FINISHED and STOPPED are held for 11 s with no job, then IDLE | read |
| `DELETE` of the job: `404` for another's id, `409` unless PRINTING or PAUSED | read |
| `DELETE` of a file: `409` while it prints | read |
| Unplugged: ERROR, the job gone; plugged in again: IDLE | read, the way back believed |
| No serial number and no known model before the printer was read (`serial = ''`) | read |
| Another model's `original` is `PrusaLink I3MK3` (`original`) | read |

What goes wrong is planted by setting it: `username` and `password` (other ones are refused), `stale()`,
`answer_next(method, name)` (an answer of the fixture's, such as `fault`), `silent`, `cut_upload_at`,
`not_prusalink`, `original`, `serial`, `takes_files`, `starting`, `unplug()`.

A print is a scenario of `prusalink_scenarios/`: `print` is a list of steps, each with the name of a state
of the fixture and what differs in its job, played one at a time by `step()`, the first at the start.
Time goes by `clock` alone, so a test moves the 11 s, the second and the 60 s.
"""

import argparse
import copy
import hashlib
import http.server
import json
import re
import secrets
import signal
import socket
import sys
import threading
import time
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
SCENARIOS = HERE / 'prusalink_scenarios'
ANSWERS = json.loads((HERE.parent / 'tests/fixtures/prusalink-answers.json').read_text(encoding='utf-8'))
STATES = {state['name']: state for state in ANSWERS['states']}
REPLIES = {answer['name']: answer for answer in ANSWERS['answers']}

FILES, JOB = '/api/v1/files/local/', '/api/v1/job'
ENDING_S, FOUND_AFTER_S, CHALLENGE_S = 11, 1, 60
FORBIDDEN = set('\\?"%¯°#ˇ')
MOST_NAME_BYTES = 248
BLOCK = 65365
#: The made-up username and password.
LOGIN = ('maker', 'made-up-words')


#: `printer` of the built-in PrusaLink's `/api/version`, by the model as PenguinSlicer names it (read,
#: include/common/printer_model_data.hpp).
MODELS = {'MK3.5': '1.3.5', 'MK4': '1.4.0', 'MK4S': '1.4.1', 'MINI+': '2.1.0', 'XL': '3.1.0',
          'CORE One': '7.1.0', 'CORE One L': '8.1.0'}


def scenario_names():
    return sorted(path.stem for path in SCENARIOS.glob('*.json'))


def load_scenario(name):
    return json.loads((SCENARIOS / f'{name}.json').read_text(encoding='utf-8'))


def md5(text):
    return hashlib.md5(text.encode('utf-8')).hexdigest()


class SimulatedPrusaLink:
    #: What a start is taken in, what a stop is, how long an ending is shown and until a file is found.
    files_at = FILES
    starts_in = ('idle', 'ready', 'busy')
    stops_in = ('PRINTING', 'PAUSED')
    ending_s, found_after_s = ENDING_S, FOUND_AFTER_S

    def __init__(self, scenario='whole_print', *, username=LOGIN[0], password=LOGIN[1],
                 serial=ANSWERS['info']['serial'], clock=time.monotonic):
        self.scenario = load_scenario(scenario)
        self.username, self.password, self.serial, self.clock = username, password, serial, clock
        self.original = ANSWERS['version']['original']
        self.takes_files, self.starting, self.not_prusalink, self.silent = True, False, False, False
        self.cut_upload_at = None
        #: What was asked, as (method, path, status); each file's bytes by its name; the names started.
        self.asked, self.files, self.started = [], {}, []
        #: The job ids stopped and the names removed.
        self.stopped, self.removed = [], []
        self.steps = []
        self._state, self._job, self._ends_at = 'idle', None, None
        self._next_id = STATES['printing']['job']['id']
        self._found_at, self._challenges, self._planted = {}, {}, []
        self._changed = threading.Condition(threading.RLock())
        self._server = None

    # -- its life -----------------------------------------------------------------------------

    def start(self, port=0):
        self._server = _Server(('127.0.0.1', port), _Handler)
        self._server.prusalink = self
        threading.Thread(target=self._accept, args=(self._server,), daemon=True).start()
        return self

    @staticmethod
    def _accept(server):
        while True:
            try:
                request, address = server.get_request()
            except OSError:
                return
            server.process_request(request, address)

    @property
    def port(self):
        return self._server.server_address[1]

    def stop(self):
        with self._changed:
            server, self._server = self._server, None
            self._changed.notify_all()
        if server:
            try:
                server.socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass  # some systems refuse it for a socket that listens; the close ends it
            server.server_close()

    def __enter__(self):
        return self.start()

    def __exit__(self, *_):
        self.stop()

    def wait_for(self, test):
        """Until `test()` is true, looked at after each request and each change made here."""
        with self._changed:
            self._changed.wait_for(test)

    # -- the printer --------------------------------------------------------------------------

    def state(self):
        """The name of the fixture's state it is in now."""
        with self._changed:
            if self._ends_at is not None and self.clock() >= self._ends_at:
                self._state, self._ends_at = 'idle', None
            return self._state

    def set_state(self, name, **job):
        """Into that state, with what differs in its job. One without a job ends the print."""
        with self._changed:
            ends = name in ('finished', 'stopped')
            self._state, self._ends_at = name, self.clock() + self.ending_s if ends else None
            if STATES[name]['job'] is None:
                self._job, self.steps = None, []
            else:
                if self._job is None:
                    self._begin('a print of its own.gcode')
                self._job.update(job)
            self._changed.notify_all()

    def step(self):
        """Play the next step of the print. False when there is none."""
        with self._changed:
            if not self.steps:
                return False
            step = dict(self.steps.pop(0))
            left = self.steps
            self.set_state(step.pop('state'), **step)
            self.steps = left
            return True

    def start_at_printer(self, name):
        """Someone starts that file from the printer's own screen."""
        with self._changed:
            self._begin(name)
            self.steps = copy.deepcopy(self.scenario['print'])
            self.step()

    def _begin(self, name):
        self._job = {'id': self._next_id, 'name': name}
        self._next_id += 1

    def unplug(self):
        self.set_state('unplugged')

    def plug(self):
        self.set_state('idle')

    # -- the faults -----------------------------------------------------------------------------

    def stale(self):
        """Every challenge given so far has run out."""
        with self._changed:
            self._challenges = dict.fromkeys(self._challenges, float('-inf'))

    def answer_next(self, method, name):
        """The next signed request with that method is answered so, and does nothing."""
        with self._changed:
            self._planted.append((method, name))

    def _planted_for(self, method):
        for planted in self._planted:
            if planted[0] == method:
                self._planted.remove(planted)
                return planted[1]
        return None

    # -- the answers ------------------------------------------------------------------------------

    def _status(self):
        state = STATES[self.state()]
        status = copy.deepcopy(state['status'])
        if self._job and 'job' in status:
            told = self._job_told(state)
            status['job'].update({name: told[name] for name in status['job']})
        return status

    def _job_told(self, state):
        told, job = copy.deepcopy(state['job']), dict(self._job)
        name = job.pop('name')
        file, before = told['file'], told['file']['name']
        for key in ('name', 'display_name', 'path', 'display_path'):
            file[key] = file[key].replace(before, name)
        file['refs']['download'] = file['refs']['download'].replace(before, name)
        file['size'] = len(self.files.get(name, b''))
        told.update(job)
        return told

    def _version(self):
        version = copy.deepcopy(ANSWERS['version'])
        version['original'] = self.original if self.serial else 'Unknown printer type'
        if not self.takes_files:
            del version['capabilities']
        return version

    def _info(self):
        read = bool(self.serial)
        return {**ANSWERS['info'], 'serial': self.serial or None,
                'nozzle_diameter': ANSWERS['info']['nozzle_diameter'] if read else None}

    def answer(self, method, path, headers, body):
        """(the status, the body as an object or None) to a signed request."""
        planted = self._planted_for(method)
        if planted:
            return self._reply(planted)
        if method == 'GET':
            found = {'/api/version': self._version, '/api/v1/info': self._info,
                     '/api/v1/status': self._status}.get(path)
            if found:
                return 200, found()
            if path == JOB:
                self.state()
                return (200, self._job_told(STATES[self._state])) if self._job else (204, None)
            if path == '/api/v1/storage':
                return 200, self._storage()
        elif path.startswith(self.files_at):
            name = unquote(path[len(self.files_at):])
            return getattr(self, f'_{method.lower()}_file')(name, headers, body)
        elif method == 'DELETE' and path.startswith(JOB + '/'):
            return self._reply(self._stop_job(path[len(JOB) + 1:]))
        return self._reply('start_not_found')

    def _storage(self):
        return {'storage_list': [{'name': 'PrusaLink gcodes', 'type': 'LOCAL', 'path': '/local',
                                  'available': True, 'read_only': False}]}

    @staticmethod
    def _reply(name):
        return REPLIES[name]['status'], REPLIES[name]['body']

    def _put_file(self, name, headers, body):
        size = headers.get('Content-Length')
        if FORBIDDEN & set(name) or len(name.encode()) > MOST_NAME_BYTES:
            return 400, {'title': 'Forbidden Characters', 'message': 'Forbidden characters in file name.'}
        if not (headers.get('Content-Type') or '').startswith('text/x.gcode'):
            return 415, {'title': 'Unsupported Media Type', 'message': 'File is not supported.'}
        if size is None:
            return 411, {'title': 'Length Required', 'message': 'Missing Content-Length.'}
        if name in self.files and headers.get('Overwrite') != '?1':
            return self._reply('upload_file_there')
        if len(body) < int(size) or len(body) % BLOCK == 1:
            return self._reply('upload_failed')
        self.files[name], self._found_at[name] = body, self.clock() + self.found_after_s
        return self._reply('uploaded')

    def _found(self, name):
        return name in self.files and self.clock() >= self._found_at.get(name, 0)

    def _post_file(self, name, _headers, _body):
        if not self._found(name):
            return self._reply('start_not_found')
        if self.state() not in self.starts_in:
            return self._reply('start_refused')
        self.started.append(name)
        self.start_at_printer(name)
        return self._reply('started')

    def _delete_file(self, name, _headers, _body):
        if not self._found(name):
            return self._reply('remove_not_found')
        if self._job and self._job['name'] == name:
            return self._reply('remove_while_printing')
        del self.files[name]
        self.removed.append(name)
        return self._reply('removed')

    def _stop_job(self, number):
        if not self._job or str(self._job['id']) != number:
            return 'stop_another_job'
        if STATES[self._state]['status']['printer']['state'] not in self.stops_in:
            return 'stop_refused'
        self.stopped.append(self._job['id'])
        self.set_state('stopped')
        return 'stopped'

    # -- the sign-in --------------------------------------------------------------------------------

    def _challenge(self, agent, stale):
        nonce = secrets.token_hex(16)
        self._challenges[nonce, agent] = self.clock() + CHALLENGE_S
        return ('Digest realm="Administrator",qop="auth",algorithm="MD5-sess",'
                f'nonce="{nonce}",opaque="{md5(nonce)}"' + (',stale=true' if stale else ''))

    def signed(self, method, path, headers):
        """(whether the request is signed, whether only its challenge has run out)."""
        kind, _, rest = (headers.get('Authorization') or '').partition(' ')
        given = {name: quoted or bare
                 for name, quoted, bare in re.findall(r'(\w+)=(?:"([^"]*)"|([^\s,]+))', rest)}
        nonce, cnonce = given.get('nonce', ''), given.get('cnonce', '')
        who = md5(f'{md5(f"{self.username}:Administrator:{self.password}")}:{nonce}:{cnonce}')
        right = md5(f'{who}:{nonce}:{given.get("nc")}:{cnonce}:auth:{md5(f"{method}:{path}")}')
        if (kind, given.get('username'), given.get('uri')) != ('Digest', self.username, path) \
                or not secrets.compare_digest(given.get('response', '').encode(), right.encode()):
            return False, False
        ends_at = self._challenges.get((nonce, headers.get('User-Agent')))
        return ends_at is not None and self.clock() < ends_at, True


class BuiltInPrusaLink(SimulatedPrusaLink):
    """The PrusaLink in the firmware of an MK3.5 and every later model.

    Read, all of it, in Prusa-Firmware-Buddy 9.2.0 below `lib/WUI/`, and none seen:

    | Behaviour | Where |
    |---|---|
    | Digest with no `qop`, `algorithm` or `opaque`; a challenge holds 300 s, for any `User-Agent` | `nhttp/req_parser.cpp` |
    | The username is always `maker` | `wui_api.h` |
    | `/api/version` has no `original`; `printer` names the model, but not in older firmware (`tells_model`) | `link_content/basic_gets.cpp` |
    | Files are on `usb`; `403` for `local` | `link_content/prusa_api_helpers.cpp` |
    | A job's `file.name` is the short name of the USB drive | `nhttp/status_renderer.cpp` |
    | No `status_printer`; FINISHED and STOPPED until someone leaves that screen (`leave_screen()`) | `src/state/printer_state.cpp` |
    | A start is taken in FINISHED and STOPPED too, a stop in ATTENTION too; BUSY refuses a start | `wui_api.cpp`, `link_content/prusa_link_api_v1.cpp` |
    | A file is found at once; `507` in plain text without a USB drive (`drive`); `414` for a long path | `nhttp/gcode_upload.cpp` |
    """

    files_at = '/api/v1/files/usb/'
    starts_in = ('idle', 'ready', 'finished', 'stopped')
    stops_in = ('PRINTING', 'PAUSED', 'ATTENTION')
    ending_s, found_after_s = float('inf'), 0
    MOST_NAME, MOST_PATH, CHALLENGE_S = 98, 168, 300

    def __init__(self, scenario='whole_print', *, model='MK4S', **more):
        super().__init__(scenario, **more)
        self.model, self.tells_model, self.drive = model, True, True

    def leave_screen(self):
        self.set_state('idle')

    def _version(self):
        version = {**ANSWERS['built_in_version'], 'printer': MODELS[self.model]}
        if not self.tells_model:
            del version['printer'], version['firmware']
        if not self.takes_files:
            del version['capabilities']
        return version

    def _status(self):
        status = super()._status()
        for name in ('status_printer', 'status_connect'):
            status['printer'].pop(name, None)
        status['storage'] = {'path': '/usb/', 'name': 'usb', 'read_only': False}
        return status

    def _job_told(self, state):
        told = super()._job_told(state)
        name = told['file']['name']
        told['file'].update(name=name[:6].upper().replace('-', '_') + '~1.GCO', path='/usb')
        return told

    def _storage(self):
        return {'storage_list': [{'name': 'usb', 'type': 'USB', 'path': '/usb/',
                                  'available': self.drive, 'read_only': False}]}

    def answer(self, method, path, headers, body):
        if path.startswith(FILES):
            return 403, None
        if len(path) > self.MOST_PATH:
            return 414, None
        return super().answer(method, path, headers, body)

    def _put_file(self, name, headers, body):
        size = headers.get('Content-Length')
        if len(name.encode()) > self.MOST_NAME:
            return 414, None
        if size is None:
            return 411, None
        if not self.drive:
            return 507, '507: Insufficient Storage\n\nFailed to create file\n'
        if name in self.files and headers.get('Overwrite') != '?1':
            return 409, '409: Conflict\n\nFile already exists\n'
        self.files[name] = body
        return self._reply('uploaded')

    def _delete_file(self, name, headers, body):
        answer = super()._delete_file(name, headers, body)
        if answer[0] == 204 and self._state in ('finished', 'stopped'):
            self.leave_screen()
        return answer

    def _challenge(self, _agent, stale):
        nonce = secrets.token_hex(8)
        self._challenges[nonce] = self.clock() + self.CHALLENGE_S
        return f'Digest realm="Printer API", nonce="{nonce}", stale={"true" if stale else "false"}'

    def signed(self, method, path, headers):
        kind, _, rest = (headers.get('Authorization') or '').partition(' ')
        given = dict(re.findall(r'(\w+)="([^"]*)"', rest))
        nonce = given.get('nonce', '')
        who = md5(f'maker:Printer API:{self.password}')
        right = md5(f'{who}:{nonce}:{md5(f"{method}:{path}")}')
        if (kind, given.get('username'), given.get('uri')) != ('Digest', 'maker', path) \
                or not secrets.compare_digest(given.get('response', '').encode(), right.encode()):
            return False, False
        ends_at = self._challenges.get(nonce)
        return ends_at is not None and self.clock() < ends_at, True


class _Server(http.server.ThreadingHTTPServer):
    block_on_close = False

    def handle_error(self, request, client_address):
        """A connector that goes away in the middle is what several tests do."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class _Handler(http.server.BaseHTTPRequestHandler):
    def _serve(self):
        link, method, path = self.server.prusalink, self.command, self.path
        with link._changed:
            link._changed.wait_for(lambda: not link.silent or link._server is None)
            if link._server is None:
                return
            if link.not_prusalink:
                return self._send(200, b'<html><title>A router</title></html>', 'text/html')
            if link.starting:
                return self._tell(*link._reply('not_ready'))
            fresh, known = link.signed(method, path, self.headers)
            if not fresh:
                challenge = link._challenge(self.headers.get('User-Agent'), known)
                return self._send(401, b'<html>Unauthorized</html>', 'text/html',
                                  **{'WWW-Authenticate': challenge})
        # Read without the lock, so that a slow upload holds nobody up.
        body = b''
        if method == 'PUT' and self.headers.get('Content-Length'):
            size = int(self.headers['Content-Length'])
            cut = link.cut_upload_at
            body = self.rfile.read(size if cut is None else min(size, cut))
            if cut is not None:
                link.cut_upload_at = None
                self.connection.shutdown(socket.SHUT_RDWR)
                return
        with link._changed:
            self._tell(*link.answer(method, path, self.headers, body))

    do_GET = do_PUT = do_POST = do_DELETE = _serve

    def _tell(self, status, body):
        if isinstance(body, str):
            return self._send(status, body.encode(), 'text/plain')
        data = b'' if body is None else json.dumps(body).encode()
        self._send(status, data, 'application/json')

    def _send(self, status, data, kind, **headers):
        link = self.server.prusalink
        link.asked.append((self.command, self.path, status))
        link._changed.notify_all()
        self.send_response(status)
        for name, value in {'Content-Type': kind, 'Content-Length': str(len(data)), **headers}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main(argv=None):
    from simulator.__main__ import ROUND_SECONDS, Interrupt, print_held

    reader = argparse.ArgumentParser(prog='python -m simulator.prusalink', description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    reader.add_argument('--scenario', default='whole_print', choices=scenario_names())
    reader.add_argument('--model', default='MK3S+', choices=['MK3S+', *MODELS],
                        help='MK3S+ has the PrusaLink of a Raspberry Pi, each other one its own')
    reader.add_argument('--port', type=int, default=18080, help='on 127.0.0.1; 0 lets the system pick')
    reader.add_argument('--step-seconds', type=float, default=3.0,
                        help='seconds between the steps of the print (default 3)')
    reader.add_argument('--username', default=LOGIN[0])
    reader.add_argument('--password', default=LOGIN[1])
    reader.add_argument('--serial', default=ANSWERS['info']['serial'])
    reader.add_argument('--keep-files', type=Path, metavar='DIR',
                        help='also write each file it receives into DIR')
    reader.add_argument('--hold-while', metavar='FILE',
                        help='while FILE exists, do not play the step at which as many are left as FILE '
                             'says (1 when it is empty)')
    asked = reader.parse_args(argv)
    stop = Interrupt()
    before = signal.signal(signal.SIGINT, stop)
    given = dict(username=asked.username, password=asked.password, serial=asked.serial)
    if asked.model == 'MK3S+':
        link = SimulatedPrusaLink(asked.scenario, **given)
    else:
        link = BuiltInPrusaLink(asked.scenario, model=asked.model, **given)
    link.start(asked.port)

    def say(text):
        print(text, flush=True)

    say(f'simulated PrusaLink of a Prusa {asked.model}, scenario {asked.scenario}, on 127.0.0.1:{link.port}')
    say(f'username {asked.username}, password {asked.password} (test values)')
    told, state, stepped_at = 0, None, time.monotonic()
    try:
        while not stop.wait(ROUND_SECONDS):
            for method, path, status in link.asked[told:]:
                told += 1
                if method == 'GET':
                    continue
                say(f'{method} {path}: {status}')
                if asked.keep_files and (method, status) == ('PUT', 201):
                    asked.keep_files.mkdir(parents=True, exist_ok=True)
                    name = unquote(path[len(link.files_at):])
                    (asked.keep_files / Path(name).name).write_bytes(link.files[name])
            if link.state() != state:
                state, stepped_at = link.state(), time.monotonic()
                say(f'state: {state}')
            if link.steps and time.monotonic() - stepped_at >= asked.step_seconds:
                stepped_at = time.monotonic()
                if not print_held(link.steps, asked.hold_while):
                    link.step()
    finally:
        signal.signal(signal.SIGINT, before)
        link.stop()
        say('stopped')
    return 0


if __name__ == '__main__':
    sys.exit(main())
