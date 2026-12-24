"""TEMPORARY: the connector's half of the debug mode (debug_mode.py), with a stand-in for the
relay that signs with a key of the test's own. The scripts run in real child processes, since
what is shown is what such a process can and cannot do; nothing leaves loopback."""

import base64
import json
import os
import threading

import pytest

from connector_fakes import IDLE, JOB, FakeClock, FakePrinter, FakeRelay
from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import debug_mode, debug_signature
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig
from simulator.camera import SimulatedCamera
from test_connector_cli import RunTestCase

CONNECTOR, PRINTER, RUN = 'd3f8a61c09b27e450', 'p00000000000000a1', 'r00000000000000a1'
SERIAL, CODE = '0930SIM00000001', '73915820'
SECRET = 0x5b1f << 200 | 0x40
CAMERA = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'camera')


def _pressed(point):
    x, y, z, _t = point
    inverse = pow(z, debug_signature.P - 2, debug_signature.P)
    x, y = x * inverse % debug_signature.P, y * inverse % debug_signature.P
    return (y | (x & 1) << 255).to_bytes(32, 'little')


PUBLIC = _pressed(debug_signature._times(SECRET, debug_signature._BASE))


def signature_of(message):
    """The signing the connector itself does not have."""
    h, order = debug_signature.hashlib.sha512, debug_signature.L
    r = int.from_bytes(h(b'nonce' + message).digest(), 'little') % order
    point = _pressed(debug_signature._times(r, debug_signature._BASE))
    k = int.from_bytes(h(point + PUBLIC + message).digest(), 'little') % order
    return point + ((r + k * SECRET) % order).to_bytes(32, 'little')


class Answer:
    status_code = 200

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


class DebugRelay:
    """The relay's debug route: gives `run` at each ask, keeps each result."""

    def __init__(self):
        self.run, self.key, self.asks, self.results = None, PUBLIC.hex(), [], []

    def _request(self, method, path, *, token, json):
        assert (method, path) == ('POST', '/printer/connector/debug')
        if 'result' in json:
            self.results.append(json['result'])
            return Answer({'taken': True})
        self.asks.append(json)
        return Answer({'key': self.key, 'run': self.run})


class LitPrinter:
    """A printer link whose printer has two chamber lights and takes their command."""

    _merged = None

    def __init__(self, lit='on', obeys=True):
        self.report = {'gcode_state': 'IDLE', 'secret_field': 1,
                       'lights_report': [{'node': 'chamber_light', 'mode': lit},
                                         {'node': 'chamber_light2', 'mode': lit},
                                         {'node': 'work_light', 'mode': 'flashing'}]}
        self.sent, self.obeys = [], obeys
        self.command_topic = 'device/x/request'
        self.mqtt_client = self._client = self

    def _require_printer(self):
        return self

    def raw_report(self):
        return self.report

    def publish(self, _topic, payload, qos=0):
        order = json.loads(payload)['system']
        self.sent.append((order['command'], order['led_node'], order['led_mode']))
        if self.obeys:
            for light in self.report['lights_report']:
                if light['node'] == order['led_node']:
                    light['mode'] = order['led_mode']
        return self

    def wait_for_publish(self, timeout=None):
        pass

    def is_published(self):
        return True


class Bench:
    def __init__(self, tmp_path, *, link=None, port=9, **options):
        self.relay, self.link, self.clock = DebugRelay(), link or LitPrinter(), FakeClock()
        self.said, self.notes, self.busy, self.wall = [], [], False, FakeClock(1.79e9)
        self.values = {'address': '127.0.0.1', 'serial': SERIAL, 'access_code': CODE}
        self.home = str(tmp_path)
        self.debug = debug_mode.DebugMode(
            relay=self.relay, token=lambda: 'signed', connector=CONNECTOR,
            printer=lambda i: (self.values, self.link) if i == PRINTER else None,
            printers=lambda: [PRINTER], busy=lambda: self.busy, say=self.said.append,
            note=lambda kind, text, **fields: self.notes.append((kind, text, fields)),
            home=self.home, clock=self.clock, wall=self.wall, pause=self.clock.advance,
            every_s=0.001, camera_ports=(port,), own_end=lambda _limit: None,
            passed=lambda: 1.0 if self.hangs and self.link.sent else 0.0, **options)
        self.hangs = False

    def signed(self, script, *, run=RUN, limit=20, connector=CONNECTOR, session=None, **over):
        order = {'run': run, 'printer': PRINTER, 'name': 'a-test', 'time_limit_s': limit,
                 'script': script, **over}
        order['signature'] = signature_of(debug_signature.signed_text(
            connector, session or self.debug.session, order)).hex()
        return order

    def result(self, script, *, hangs=False, **options):
        """Runs the script. Its time limit comes only for one that `hangs`, and only once it
        has switched a light: never by the real time a busy machine needs to start it."""
        self.hangs = hangs
        self.relay.run = self.signed(script, **options)
        self.debug.step()
        return self.relay.results[-1]


@pytest.fixture
def bench(tmp_path):
    return Bench(tmp_path)


def test_a_signed_script_runs_and_its_output_and_files_come_back(bench):
    result = bench.result("print('hello', printer.state()['gcode_state'], 'secret_field' in "
                          "printer.state())\nopen('a.bin', 'wb').write(b'\\0\\1')")
    assert (result['outcome'], result['status']) == ('ended', 0), result
    assert result['output'].strip() == 'hello IDLE False'
    assert result['files'] == [{'name': 'a.bin', 'data': base64.b64encode(b'\0\1').decode()}]
    [kept] = os.listdir(bench.debug.scripts)
    assert kept.endswith(f'-a-test-{RUN}.py') and not os.listdir(bench.debug.work)
    assert 'running the test script a-test' in bench.said[0] and 'ended after' in bench.said[1]


def test_a_script_changed_forged_or_meant_for_another_does_not_run(bench):
    good = bench.signed("print('ran')")
    for number, changed in enumerate((
            {**good, 'script': "print('other')"}, {**good, 'time_limit_s': 200},
            {**good, 'signature': '00' * 64}, {**good, 'signature': None},
            bench.signed("print('ran')", connector='another'),
            bench.signed("print('ran')", session='f' * 32),
            bench.signed("print('ran')", printer='p00000000000000ff'),
            bench.signed("print('ran')", limit=10_000), bench.signed("print('ran')", name='../x'))):
        bench.debug.seen.clear()
        bench.relay.run = changed
        bench.debug.step()
        assert bench.relay.results[number]['outcome'] == 'refused', changed
    assert not os.path.exists(bench.debug.scripts) and not bench.said


def test_the_key_first_heard_is_kept(bench):
    bench.debug.step()
    bench.relay.key = '11' * 32
    assert bench.result("print('ran')")['outcome'] == 'ended'
    assert bench.debug.key == PUBLIC.hex()


def test_a_script_given_twice_runs_once(bench):
    bench.result("print('ran')")
    bench.debug.step()
    assert len(bench.relay.results) == 1


@pytest.mark.parametrize('clock', ['clock', 'wall'])
def test_once_the_period_is_over_by_either_clock_nothing_is_asked_or_run(bench, clock):
    bench.debug.step()
    getattr(bench, clock).advance(debug_mode.LASTS_S)
    bench.relay.run = bench.signed("print('ran')")
    bench.debug.start()
    bench.debug._thread.join()
    assert not bench.debug._thread.is_alive() and bench.said[-1] == debug_mode.OVER
    assert len(bench.relay.asks) == 1 and not bench.relay.results


def test_a_script_that_hangs_is_ended_at_its_limit(bench):
    result = bench.result("print('began')\nprinter.light('chamber_light', 'off')\n"
                          "import threading\nthreading.Event().wait()", limit=1, hangs=True)
    assert result['outcome'] == 'time_limit' and 'began' in result['output']


@pytest.mark.parametrize('script', ["while True: print('x' * 1000)",
                                    "import sys\nwhile True: sys.stdout.write('x' * 1000)"])
def test_a_script_that_prints_too_much_is_ended_and_cut(bench, script):
    result = bench.result(script)
    assert result['outcome'] == 'too_much_output'
    assert len(result['output']) <= debug_mode.MAX_OUTPUT_BYTES


def test_too_many_bytes_of_files_are_not_sent(bench):
    result = bench.result(f"open('a', 'wb').write(b'x' * {debug_mode.MAX_FILES_BYTES + 1})\n"
                          "import os; os.mkdir('b')")
    assert result['files'] == []
    assert result['left_out'] == [['a', 'too much'], ['b', 'not a file']]


def test_the_printers_values_never_come_back(bench):
    result = bench.result(
        "import base64\ncode = printer.access_code\n"
        "print(code, printer.serial, printer.address, code.encode().hex(), printer)\n"
        "print(base64.b64encode(('bblp:' + code).encode()).decode())\n"
        "for n in range(3): print(base64.b64encode(b'z' * n + code.encode() + b'zz').decode())\n"
        "open('login.txt', 'w').write('x' + code)\nopen(code + '.txt', 'w').write('x')\n"
        "raise ValueError(code)")
    sent = json.dumps(result)
    assert result['status'] == 1 and 'ValueError' in result['output']
    for part in (CODE, SERIAL, '127.0.0.1', CODE.encode().hex(), base64.b64encode(
            b'bblp:' + CODE.encode()).decode(), 'NzM5MTU4M', 'czOTE1ODIw', '3MzkxNTgyM'):
        assert part not in sent
    assert result['left_out'] == [['login.txt', "it held one of the printer's values"]]
    assert CODE not in repr(bench.said) + repr(bench.notes)


@pytest.mark.parametrize('script', [
    "open('/etc/hostname').read()", "import os; os.listdir('/')", "open('../x', 'w')",
    "import subprocess; subprocess.run(['true'])", "import os; os.system('true')",
    "import socket; socket.create_connection(('127.0.0.1', 1), 1)",
    "import socket; socket.create_connection(('192.0.2.1', printer.camera_ports[0]), 1)",
    "import socket; socket.getaddrinfo('example.test', 80)",
    "import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b'', ('127.0.0.1', 9))",
    "printer.light('work_light', 'off')", "printer.light('chamber_light', 'flashing')",
    "printer._ask({'ask': 'stop'})"])
def test_the_fence_refuses_what_the_calibration_does_not_need(bench, script):
    result = bench.result(script)
    assert result['status'] == 1 and 'Refused' in result['output'], result['output']
    assert bench.link.sent == []


def test_the_child_is_given_nothing_of_this_programs_environment(bench, monkeypatch):
    monkeypatch.setenv('SOME_TOKEN', 'planted')
    assert 'planted' not in bench.result("import os; print(dict(os.environ))")['output']


@pytest.mark.parametrize('end', ['', "\nraise SystemExit(3)", '\nimport threading\nthreading.Event().wait()'])
def test_a_light_switched_is_put_back_however_the_script_ends(bench, end):
    result = bench.result("printer.light('chamber_light', 'off')" + end, limit=1,
                          hangs='wait' in end)
    assert bench.link.sent == [('ledctrl', 'chamber_light', 'off'), ('ledctrl', 'chamber_light', 'on')]
    assert result['lights_back'] is True and result['lights_before'] == {'chamber_light': 'on'}


def test_a_light_the_printer_does_not_put_back_is_said(tmp_path):
    bench = Bench(tmp_path, link=LitPrinter(obeys=False))
    bench.link.report['lights_report'][0]['mode'] = 'off'
    bench.link.publish = lambda *a, **k: (bench.link.report['lights_report'][0].update(mode='on'),
                                          bench.link)[1]
    assert bench.result("printer.light('chamber_light', 'on')")['lights_back'] is False
    assert debug_mode.LIGHT_LEFT in bench.said


def test_a_script_waits_while_a_print_is_on_its_way(bench):
    bench.busy = True
    bench.relay.run = bench.signed("print('ran')")
    bench.debug.step()
    assert not bench.relay.results
    bench.busy = False
    bench.debug.step()
    assert bench.relay.results[0]['outcome'] == 'ended'


def test_a_print_and_a_stop_go_on_while_a_script_hangs(bench, tmp_path):
    """The run loop delivers a print whole while a script runs, and stopping ends the script."""
    began = threading.Event()
    say = bench.debug.say
    bench.debug.say = lambda text: (say(text), began.set() if 'running the' in text else None)
    bench.relay.run = bench.signed("import threading\nprinter.light('chamber_light', 'off')\n"
                                   "threading.Event().wait()", limit=300)
    bench.debug.start()
    assert began.wait()
    relay, printer, clock = FakeRelay(token='signed'), FakePrinter(IDLE, starts_running=True), FakeClock()
    loop = rl.RunLoop(ConnectorConfig(backend_url='https://example.test', printer_ip='10.0.0.42',
                                      printer_serial='01P00A', access_code='12345678',
                                      token='signed', path=str(tmp_path / 'config.toml')),
                      relay, printer, clock=clock, sleep=clock.sleep, log=lambda *a: None,
                      executor=rl.InlineExecutor(), download_dir=str(tmp_path), rand=lambda: 0.0,
                      instance='connector-test', save_token=lambda *a: None)
    relay.sync_job = dict(JOB)
    loop.tick()
    assert relay.acks == [('j8f3a2c1', True, None)] and not bench.relay.results
    bench.debug.stop()
    assert not bench.debug._thread.is_alive()
    assert bench.relay.results[0]['outcome'] == 'stopped'
    assert bench.link.report['lights_report'][0]['mode'] == 'on'


def series():
    """The calibration's own scripts, the measuring made short (only figures no test reads
    depend on it) and the limits on what comes taken out."""
    text = '\n'.join(open(os.path.join(CAMERA, name), encoding='utf-8').read()
                     for name in ('camera_reader.py', 'camera_series.py'))
    assert text.count('MEASURE_S = 12.0') == 1 and len(text) < debug_mode.MAX_SCRIPT_CHARS
    for limit in ('PICTURE_WAIT_S = 15.0', 'LIGHT_WAIT_S = 15.0'):
        assert text.count(limit) == 1
        text = text.replace(limit, limit.replace('15.0', '10.0 ** 6'))
    return text.replace('MEASURE_S = 12.0', 'MEASURE_S = 0.2')


def steps(result):
    assert (result['outcome'], result['status']) == ('ended', 0), result
    return {step.pop('step'): step for step in map(json.loads, filter(None, result['output'].split('\n')))}


def test_the_calibrations_series_against_the_simulated_camera(tmp_path):
    (tmp_path / 'c').mkdir()
    with SimulatedCamera(str(tmp_path / 'c'), serial=SERIAL, access_code=CODE) as camera:
        bench = Bench(tmp_path, port=camera.port)
        result = bench.result(series(), limit=60)
        said = steps(result)
        assert set(camera.asked) == {'DESCRIBE', 'SETUP', 'PLAY', 'TEARDOWN'}
    assert len(result['files']) == 8 and not [s for s in said.values() if 'failed' in s], said
    first = said['as it is']
    assert first['picture_size'] == '1680 x 1080' and first['login'] == 'Digest'
    assert first['certificate_names'] == "the printer's serial number"
    assert said['lights off']['reported'] == {'chamber_light': 'off', 'chamber_light2': 'off'}
    assert result['lights_back'] is True


def test_the_series_leaves_the_light_alone_while_the_printer_prints(tmp_path):
    (tmp_path / 'c').mkdir()
    with SimulatedCamera(str(tmp_path / 'c'), serial=SERIAL, access_code=CODE) as camera:
        bench = Bench(tmp_path, port=camera.port)
        bench.link.report['gcode_state'] = 'RUNNING'
        said = steps(bench.result(series(), limit=60))
    assert 'during a print' in said and 'light off' not in said and bench.link.sent == []


@pytest.mark.parametrize('camera, code, words', [
    ({'listening': False}, CODE, 'port closed'), ({}, '00000000', 'login refused'),
    ({'login': 'basic', 'serial': 'ANOTHER'}, CODE, 'stopped')])
def test_a_camera_that_gives_no_picture_is_a_figure(tmp_path, camera, code, words):
    (tmp_path / 'c').mkdir()
    with SimulatedCamera(str(tmp_path / 'c'), **{'serial': SERIAL, 'access_code': CODE,
                                                 **camera}) as played:
        bench = Bench(tmp_path, port=played.port)
        bench.values['access_code'] = code
        result = bench.result(series(), limit=60)
    assert words in steps(result)['as it is']['failed'] and result['files'] == []


class TestTheOption(RunTestCase):
    def started(self, *extra):
        made = []

        class Seen(debug_mode.DebugMode):
            def __init__(self, **given):
                super().__init__(**given)
                made.append(self)

            def start(self):
                self.printer_held = self.printer(self.printers()[0]) if self.printers() else None

        before = main_mod.debug_mode_module.DebugMode
        main_mod.debug_mode_module.DebugMode = Seen
        try:
            self.write_config()
            self.run_run(extra=extra)
        finally:
            main_mod.debug_mode_module.DebugMode = before
        return made

    def test_without_the_option_there_is_no_debug_mode_and_with_it_one(self):
        self.assertEqual(self.started(), [])
        self.assertEqual(len(self.started('--debug-mode')), 1)
        # Not remembered: the next start is a normal one.
        self.assertEqual(self.started(), [])

    def test_the_option_is_in_no_help(self):
        parser = main_mod.build_parser()
        run = parser._subparsers._group_actions[0].choices['run']
        self.assertNotIn('debug', parser.format_help() + run.format_help())
