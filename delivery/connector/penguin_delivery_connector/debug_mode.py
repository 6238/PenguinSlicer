"""TEMPORARY: the debug mode, for the calibration of the printer's camera
(docs/specs/2026-12-22-printer-camera-design.md, "The debug mode"). It is taken out when the
calibration ends, with debug_child.py, debug_signature.py, the relay's debug_mode.py and the front
server's connector_debug.py, and it is not carried into another connector.

`run --debug-mode`, and only that, makes a DebugMode. A connector started without the option
makes none: it never asks PenguinSlicer for a test script and holds nothing that would run
one, whatever an answer says. The option is not kept: the next start is a normal one. The mode
ends by itself after LASTS_S, by whichever of the computer's two clocks gets there first, and
when the printer connector stops.

It works on a thread of its own with requests of its own (`POST /printer/connector/debug`),
apart from the sync, the printers' job threads and their stops. Each script runs in a child
process (debug_child.py), one at a time, with a time limit and a limit on its output, and
never begins while a print is on its way to a printer.

**Who may send a script.** Each script is signed (Ed25519) by a key that comes from a
production credential of PenguinSlicer's; the relay names the key's public half, which this
process keeps from the first time it hears it. The signature covers this connector's id, this
process's own random session, the run's id, the printer, the time limit and the script, so a
script signed for another connector, or sent a second time, does not run. A fault in the
relay's rules for who may send therefore runs nothing here.

**What leaves this computer** is the script's output and its files, with the access code, the
serial number and the address replaced; a file holding any of them is not sent. A copy of each
script stays in `debug-scripts` in the settings folder; its files are removed once sent.
"""

import base64
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time

from penguin_delivery_connector import debug_signature
from penguin_delivery_connector.relay_client import RelayError

#: How long the mode lasts after a start with the option.
LASTS_S = 24 * 60 * 60.0
#: How often PenguinSlicer is asked for a script.
ASK_EVERY_S = 5.0
#: A script's limits: its own size, its time, its output, and its files together and by count.
MAX_SCRIPT_CHARS = 60_000
MAX_TIME_S = 300
MAX_OUTPUT_BYTES = 100_000
#: How often a script that runs is looked at, how long its process has to end once its output is
#: closed, and how long its last output has to arrive once it is over.
LOOK_S = 0.05
EXIT_S = 1.0
ENDING_S = 5.0
MAX_FILES_BYTES = 4_000_000
MAX_FILES = 20
#: The ports a Bambu Lab printer's camera answers on: 322 (seen in the H2S's own report), 6000 (believed, P1 and
#: A1).
CAMERA_PORTS = (322, 6000)
#: The one command a script can have sent, and what it may switch. The message's form and
#: both nodes' names were seen at the H2S on Wed 2026-12-23.
LIGHT_NODES = ('chamber_light', 'chamber_light2')
LIGHT_MODES = ('on', 'off')
#: The most seconds the printer is given to show a light back as it was, and between looks.
LIGHT_BACK_S = 60.0
LIGHT_LOOK_S = 0.5
#: What a script may read of the printer's report.
STATE_KEYS = ('lights_report', 'ipcam', 'gcode_state', 'stg_cur', 'mc_percent', 'layer_num')
SCRIPTS_FOLDER, WORK_FOLDER = 'debug-scripts', 'debug-work'
RUN_RE = re.compile(r'r[0-9a-f]{16}')
NAME_RE = re.compile(r'[a-z0-9][a-z0-9-]{0,39}')
#: What of this program's environment a script's process is given.
KEPT_ENVIRONMENT = ('PATH', 'SYSTEMROOT', 'WINDIR', 'LANG', 'LC_ALL')

ON = ('Debug mode is on until {until}. Until then PenguinSlicer can send test scripts for the '
      "printer's camera to run on this computer. Each one is shown here when it runs, and a "
      'copy is kept in {folder}. To end it sooner, stop the printer connector and start it '
      'again without --debug-mode.')
OVER = 'Debug mode is over. The printer connector goes on as usual.'
RUNNING = 'Debug mode: running the test script {name} ({run}).'
ENDED = 'Debug mode: the test script {name} ended after {seconds:.0f} s ({outcome}).'
LIGHT_LEFT = ("Debug mode: the printer did not confirm that its light is back as it was. Check "
              'the light at the printer.')


def light_message(node, mode, sequence):
    """The chamber light's command, seen at the H2S on Wed 2026-12-23."""
    return {'system': {'sequence_id': str(sequence), 'command': 'ledctrl', 'led_node': node,
                       'led_mode': mode, 'led_on_time': 500, 'led_off_time': 500,
                       'loop_times': 0, 'interval_time': 0}}


def hidden(data, printer):
    """`data` (bytes) with the access code, the serial number and the address replaced, and
    whether it held any of them: as they are, and the access code in the forms a login gives
    it."""
    code, serial, address = (str(printer.get(k) or '').encode()
                             for k in ('access_code', 'serial', 'address'))
    forms = [(serial, b'<serial>'), (address, b'<address>'), (code, b'<access code>')]
    if code:
        forms += [(base64.b64encode(b'bblp:' + code), b'<access code>'),
                  (code.hex().encode(), b'<access code>')]
        # Inside a longer text in base64: the part of its form that no neighbour changes.
        for before in range(3):
            whole = base64.b64encode(b'\0' * before + code)
            forms.append((whole[(before * 8 + 5) // 6:len(code + b'\0' * before) * 8 // 6],
                          b'<access code>'))
    held = False
    for form, mark in sorted(forms, key=lambda pair: -len(pair[0])):
        if len(form) < 4:
            continue
        data, count = re.subn(re.escape(form), mark, data, flags=re.IGNORECASE)
        held = held or bool(count)
    return data, held


def report_of(link):
    """The printer's report as the link has merged it."""
    merged = getattr(link, '_merged', None)
    return dict(merged.print) if merged is not None else dict(link.raw_report() or {})


class Lights:
    """The chamber lights of one printer during one script: switched for it, and put back as
    they were when it ends."""

    def __init__(self, link):
        self.link = link
        self.before = {}
        self.wanted = {}
        self._sequence = secrets.randbelow(10 ** 8) + 10 ** 8

    def reported(self):
        report = report_of(self.link).get('lights_report')
        return {light.get('node'): light.get('mode') for light in report
                if isinstance(light, dict)} if isinstance(report, list) else {}

    def switch(self, node, mode):
        """Raises ValueError for a light it does not switch."""
        if node not in LIGHT_NODES or mode not in LIGHT_MODES:
            raise ValueError(f'only {", ".join(LIGHT_NODES)} may be switched, on or off')
        now = self.wanted.get(node) or self.reported().get(node)
        if now not in LIGHT_MODES:
            raise ValueError(f'the printer does not say that {node} is on or off, so it could '
                             'not be put back')
        self.before.setdefault(node, now)
        self.wanted[node] = mode
        return {'before': self.before[node], 'sent': self._send(node, mode)}

    def _send(self, node, mode):
        try:
            client = self.link._require_printer().mqtt_client
            self._sequence += 1
            info = client._client.publish(
                client.command_topic, json.dumps(light_message(node, mode, self._sequence)), qos=0)
            info.wait_for_publish(timeout=5.0)
            return bool(info.is_published())
        except Exception:                   # noqa: BLE001  (not connected: said as not sent)
            return False

    def put_back(self, clock, pause):
        """Send each light back as it was and wait until the printer's report says so, sending
        again while it does not. True when it does (or none was switched)."""
        began, sent = clock(), False
        while self.before:
            left = {n: m for n, m in self.before.items()
                    if not sent or self.reported().get(n) != m}
            if not left:
                return True
            if clock() - began > LIGHT_BACK_S:
                return False
            for node, mode in left.items():
                sent = self._send(node, mode) or sent
            pause(LIGHT_LOOK_S if not sent else 2 * LIGHT_LOOK_S)
        return True


class DebugMode:
    """`relay` is a relay client of its own (its token taken from `token()` at each request);
    `printer(id)` gives `(values, link)` of a printer held, or None; `busy()` whether a print is
    on its way to a printer; `say` writes a line in the window and `note(kind, text, **fields)`
    one in the log file."""

    def __init__(self, *, relay, token, connector, printer, printers, busy, say, note, home,
                 clock=time.monotonic, wall=time.time, pause=None, lasts_s=LASTS_S,
                 every_s=ASK_EVERY_S, camera_ports=CAMERA_PORTS,
                 passed=lambda: LOOK_S, own_end=lambda limit_s: limit_s + 10):
        self.relay, self.token, self.connector = relay, token, connector
        self.printer, self.printers, self.busy = printer, printers, busy
        self.say, self.note, self.home = say, note, home
        self.clock, self.wall = clock, wall
        # A pause of its own, not `stopping`'s: the light is put back while stopping too.
        self.pause = pause or (lambda seconds: threading.Event().wait(seconds))
        self.ends, self.ends_wall = clock() + lasts_s, wall() + lasts_s
        self.every_s, self.camera_ports = every_s, tuple(camera_ports)
        # What each look at a script adds to its time, and when the script's process ends itself
        # should this program not end it: a test gives its own, so that no real time counts.
        self.passed, self.own_end = passed, own_end
        #: This process's own: a script signed for another start does not run.
        self.session = secrets.token_hex(16)
        self.key = None
        self.seen = set()
        self.stopping, self.running = threading.Event(), False
        self._thread = threading.Thread(target=self._work, name='debug-mode', daemon=True)

    @property
    def scripts(self):
        return os.path.join(self.home, SCRIPTS_FOLDER)

    @property
    def work(self):
        return os.path.join(self.home, WORK_FOLDER)

    def start(self):
        until = time.strftime('%a %Y-%m-%d %H:%M', time.localtime(self.ends_wall))
        self.say(ON.format(until=until, folder=self.scripts))
        self._thread.start()

    def stop(self):
        """The printer connector stops: a script running is ended and its light put back."""
        self.stopping.set()
        if self._thread.is_alive():
            # With no script running there is nothing to put back, and nothing to wait for.
            self._thread.join(LIGHT_BACK_S / 4 if self.running else 0.5)

    def over(self):
        return self.clock() >= self.ends or self.wall() >= self.ends_wall

    # -- the exchange ------------------------------------------------------------------------

    def _work(self):
        shutil.rmtree(self.work, ignore_errors=True)
        while not self.stopping.is_set() and not self.over():
            try:
                self.step()
            except Exception as error:      # noqa: BLE001  (never past its own thread)
                self.note('debug_failed', f'debug mode: {type(error).__name__}')
            self.stopping.wait(self.every_s)
        shutil.rmtree(self.work, ignore_errors=True)
        if not self.stopping.is_set():
            self.say(OVER)

    def step(self):
        """Ask for a script once, and run the one given."""
        token = self.token()
        if not token or self.over():
            return
        answer = self._ask({'ends_in_s': int(max(0, min(self.ends - self.clock(),
                                                        self.ends_wall - self.wall()))),
                            'printers': self.printers()}, token)
        run = answer.get('run')
        if self.key is None and isinstance(answer.get('key'), str):
            self.key = answer['key']
        if not isinstance(run, dict) or run.get('run') in self.seen or self.busy():
            return
        why = self.refusal(run)
        if why is not None:
            if not isinstance(run.get('run'), str) or not RUN_RE.fullmatch(run['run']):
                return
            self.seen.add(run['run'])
            self.note('debug_script_refused', f"debug mode: a test script was refused: {why}",
                      run=run['run'], why=why)
            result = {'outcome': 'refused', 'output': why}
        else:
            self.seen.add(run['run'])
            result = self.run(run)
        result['run'] = run['run']
        self._give(result)

    def _ask(self, more, token):
        try:
            response = self.relay._request('POST', '/printer/connector/debug', token=token,
                                           json={'session': self.session, **more})
            answer = response.json() if response.status_code == 200 else None
        except (RelayError, ValueError):
            answer = None
        return answer if isinstance(answer, dict) else {}

    def _give(self, result):
        """The result, tried a few times; what cannot be given is lost."""
        for _attempt in range(3):
            if 'taken' in self._ask({'result': result}, self.token()):
                return True
            if self.stopping.wait(self.every_s):
                break
        return False

    def refusal(self, run):
        """Why this script does not run, or None. The signature is looked at before anything
        else of it is believed."""
        try:
            key, signature = bytes.fromhex(self.key or ''), bytes.fromhex(run.get('signature'))
        except (TypeError, ValueError):
            return 'its signature cannot be read'
        try:
            good = debug_signature.verify(key, signature,
                                          debug_signature.signed_text(self.connector, self.session, run))
        except (TypeError, ValueError):
            good = False
        if not good:
            return 'its signature is not for this printer connector, this start and this script'
        limit = run.get('time_limit_s')
        if not (isinstance(run.get('run'), str) and RUN_RE.fullmatch(run['run'])
                and isinstance(run.get('name'), str) and NAME_RE.fullmatch(run['name'])
                and isinstance(run.get('script'), str)
                and len(run['script']) <= MAX_SCRIPT_CHARS
                and isinstance(limit, (int, float)) and not isinstance(limit, bool)
                and 0 < limit <= MAX_TIME_S):
            return 'it is not of the form the debug mode takes'
        if self.printer(run.get('printer')) is None:
            return 'it names a printer this printer connector does not hold'
        return None

    # -- one script --------------------------------------------------------------------------

    def run(self, run):
        """Run a script and give its result."""
        printer, link = self.printer(run['printer'])
        self.running = True
        self.say(RUNNING.format(name=run['name'], run=run['run']))
        began, folder = self.clock(), os.path.join(self.work, run['run'])
        lights = Lights(link)
        try:
            os.makedirs(self.scripts, mode=0o700, exist_ok=True)
            os.makedirs(folder, mode=0o700)
            stamp = time.strftime('%Y%m%d-%H%M%S', time.localtime(self.wall()))
            with open(os.path.join(self.scripts, f"{stamp}-{run['name']}-{run['run']}.py"), 'w',
                      encoding='utf-8') as fh:
                fh.write(run['script'])
            result = self._child(run, printer, folder, lights, link)
            result['files'], result['left_out'] = self._files(folder, printer)
        except OSError as error:
            result = {'outcome': 'not_run', 'output': type(error).__name__}
        finally:
            back = lights.put_back(self.clock, self.pause)
            shutil.rmtree(folder, ignore_errors=True)
            self.running = False
        if not back:
            self.say(LIGHT_LEFT)
        result.update(seconds=round(self.clock() - began, 1), lights_back=back,
                      lights_before=lights.before)
        self.say(ENDED.format(name=run['name'], seconds=result['seconds'],
                              outcome=result['outcome'].replace('_', ' ')))
        self.note('debug_script_ended', f"debug mode: {run['name']} {run['run']} ended: "
                  f"{result['outcome']}", run=run['run'], outcome=result['outcome'],
                  lights_back=back)
        return result

    def _child(self, run, printer, folder, lights, link):
        environment = {k: os.environ[k] for k in KEPT_ENVIRONMENT if k in os.environ}
        environment.update(TMPDIR=folder, TEMP=folder, TMP=folder)
        child = subprocess.Popen(
            [sys.executable, '-I', '-B', '-u', '-X', 'utf8',
             os.path.join(os.path.dirname(os.path.abspath(__file__)), 'debug_child.py')],
            cwd=folder, env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, start_new_session=os.name == 'posix')
        mark = secrets.token_hex(16).encode()
        output, ended, too_much = bytearray(), threading.Event(), threading.Event()

        def send(value):
            child.stdin.write(json.dumps(value).encode() + b'\n')
            child.stdin.flush()

        def answer(asked):
            """The script's question to the printer connector."""
            if asked.get('ask') == 'state':
                report = report_of(link)
                return {'value': {key: report[key] for key in STATE_KEYS if key in report}}
            if asked.get('ask') == 'light':
                if ended.is_set():
                    return {'refused': 'the script is over'}
                try:
                    return {'value': lights.switch(asked.get('node'), asked.get('mode'))}
                except ValueError as error:
                    return {'refused': str(error)}
            return {'refused': 'not a question the printer connector answers'}

        def read():
            try:
                while True:
                    line = child.stdout.readline(65_536)
                    if not line:
                        return
                    if line.startswith(mark):
                        send(answer(json.loads(line[len(mark):])))
                    else:
                        output.extend(line)
                    if len(output) > MAX_OUTPUT_BYTES:
                        too_much.set()
                        child.kill()
                        return
            except (OSError, ValueError):
                return
            finally:
                ended.set()

        reader = threading.Thread(target=read, name='debug-script', daemon=True)
        try:
            send({'script': run['script'], 'mark': mark.decode(),
                  'own_end_s': self.own_end(run['time_limit_s']), 'camera_ports': self.camera_ports,
                  **{key: printer[key] for key in ('address', 'serial', 'access_code')}})
            reader.start()
            outcome = self._wait(child, ended, run['time_limit_s'])
        except OSError:
            outcome = 'not_run'
        finally:
            ended.set()
            child.kill()
            child.wait()
            if reader.ident is not None:
                reader.join(ENDING_S)
            for pipe in (child.stdin, child.stdout):
                try:
                    pipe.close()
                except OSError:
                    pass
        if too_much.is_set():
            outcome = 'too_much_output'
            # The cut may have gone through the middle of a value that is to be hidden.
            del output[MAX_OUTPUT_BYTES - 200:]
        text = hidden(bytes(output), printer)[0].decode('utf-8', 'replace')
        return {'outcome': outcome, 'status': child.returncode, 'output': text}

    def _wait(self, child, ended, limit_s):
        """Until the script ends, its time is up, the mode is over or the connector stops."""
        waited = 0.0
        while not ended.wait(LOOK_S):
            waited += self.passed()
            if self.stopping.is_set():
                return 'stopped'
            if self.over():
                return 'debug_mode_over'
            if waited >= limit_s:
                return 'time_limit'
        try:
            child.wait(EXIT_S)
        except subprocess.TimeoutExpired:
            return 'time_limit'
        return 'ended'

    def _files(self, folder, printer):
        """The files the script left, and the names of those not sent, with why."""
        files, left_out, total = [], [], 0
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            shown = hidden(name.encode('utf-8', 'replace'), printer)[0].decode('utf-8', 'replace')[:100]
            if os.path.islink(path) or not os.path.isfile(path):
                left_out.append([shown, 'not a file'])
                continue
            total += os.path.getsize(path)
            if total > MAX_FILES_BYTES or len(files) >= MAX_FILES:
                left_out.append([shown, 'too much'])
                continue
            with open(path, 'rb') as fh:
                data = fh.read()
            if hidden(data, printer)[1]:
                left_out.append([shown, "it held one of the printer's values"])
                continue
            files.append({'name': shown, 'data': base64.b64encode(data).decode()})
        return files, left_out
