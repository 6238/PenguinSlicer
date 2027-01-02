"""The simulated printer itself: what it plays, answers and refuses.

Most tests drive it in-process, with no socket, reading its own record of what it was sent
and what it published. The few over loopback sockets, with the small client below, show what
only its ports do: who hears a message, a login, a port that refuses. That the printer
connector and the simulated printer agree is connector-rust/tests/'s to show."""
import io
import json
import os
import socket
import ssl
import struct
import tempfile
import threading

import pytest

from fake_clocks import ThreadClock
from simulator import __main__ as sim_main
from simulator import printer as sp
from simulator.printer import SimulatedPrinter, load_scenario, scenario_names

NAME = 'bracket.gcode.3mf'
PUSHALL = {'pushing': {'command': 'pushall'}}


def received(sim, name=NAME, content=b'3mf'):
    """A file the printer holds, as an upload leaves it."""
    sim.files[name] = content
    sim.received(name)
    return name


def tell(sim, message, qos=0):
    """A message on the printer's request topic; returns what it published in answer."""
    before = len(sim.published)
    sim._command(json.dumps(message).encode(), qos)
    return sim.published[before:]


def start_of(name, address='ftp:///', **fields):
    """The start command as the printer connector sends it, in the fields the printer reads."""
    return {'print': {'command': 'project_file', 'param': 'Metadata/plate_1.gcode', 'file': name,
                      'url': address + name, 'sequence_id': '10000000', 'use_ams': False,
                      'ams_mapping': [0], **fields}}


def started(scenario):
    """A simulated printer told to print a file it holds."""
    sim = SimulatedPrinter(scenario)
    tell(sim, start_of(received(sim)))
    return sim


def play_out(sim, *keys):
    """The values of `keys` in the printer's status now and after each step to the end."""
    seen = [tuple(sim.status.get(key) for key in keys)]
    while sim.step():
        seen.append(tuple(sim.status.get(key) for key in keys))
    return seen


# --- A start and the print it plays -------------------------------------------------------

def test_a_start_plays_the_scenarios_print_to_its_end_under_the_files_name():
    sim = started('whole_print')
    assert (sim.commands, sim.started) == ([start_of(NAME)['print']], [NAME])
    assert sim.status['subtask_name'] == 'bracket'
    assert play_out(sim, 'gcode_state', 'stg_cur') == [
        ('PREPARE', -1), *(('RUNNING', stage) for stage in (-1, 29, 13, 14, 1, 0, 0, 0)),
        ('FINISH', -1)]
    assert not sim.step()


def test_a_start_of_a_file_the_printer_does_not_hold_starts_nothing():
    sim = SimulatedPrinter('whole_print')
    assert tell(sim, start_of(NAME)) == [] and sim.started == []


def test_a_start_ignored_is_recorded_and_nothing_else():
    sim = started('start_ignored')
    assert (len(sim.commands), sim.started, sim.published) == (1, [], [])


@pytest.mark.parametrize('scenario, shown', [
    ('other_file', {'gcode_state': 'RUNNING', 'subtask_name': 'someone_elses_part'}),
    ('slow_start', {'gcode_state': 'IDLE', 'subtask_name': ''}),
    ('left_over_finish', {'gcode_state': 'FINISH', 'subtask_name': 'bracket',
                          'layer_num': 40, 'total_layer_num': 40}),
    ('left_over_figures', {'gcode_state': 'RUNNING', 'subtask_name': 'bracket', 'stg_cur': -1,
                           'layer_num': 59, 'total_layer_num': 59, 'mc_remaining_time': 0}),
])
def test_what_the_printer_first_shows_after_a_start(scenario, shown):
    sim = started(scenario)
    assert {key: sim.status[key] for key in shown} == shown


@pytest.mark.parametrize('scenario', ['slow_start', 'left_over_finish'])
def test_a_print_shown_late_goes_on_to_its_own_end(scenario):
    _first, *later = play_out(started(scenario), 'gcode_state', 'subtask_name')
    assert later == [(state, 'bracket') for state in ('PREPARE', 'RUNNING', 'FINISH')]


@pytest.mark.parametrize('scenario, states', [
    ('stopped_at_printer', [
        ('RUNNING', 0), ('PAUSE', 0), ('RUNNING', 0), ('FAILED', 0), ('FAILED', 0),
        ('FAILED', 0x0300400C)]),
    # Two of its steps are the printer's answers to its own screen, which change no status.
    ('paused_while_preparing', [
        ('RUNNING', 0), *[('PAUSE', 0x05008086)] * 3, ('RUNNING', 0),
        *[('PAUSE', 0x0500808C)] * 3, ('FAILED', 0), ('FAILED', 0), ('FAILED', 0x0300400C)]),
    ('error_mid_print', [*[('RUNNING', 0)] * 3, ('FAILED', 0x07008011)]),
])
def test_a_print_ended_early_shows_its_state_and_error_at_each_step(scenario, states):
    sim = started(scenario)
    assert play_out(sim, 'gcode_state', 'print_error') == states
    assert 'result' not in sim.status


def test_a_print_lost_partway_comes_back_idle_naming_no_file():
    assert play_out(started('lost_mid_print'), 'gcode_state', 'mc_percent', 'subtask_name') == [
        ('RUNNING', 10, 'bracket'), ('RUNNING', 24, 'bracket'), ('IDLE', 0, '')]


def test_a_print_started_at_the_screen_plays_the_scenarios_print_under_its_name():
    """No command arrives and no file is sent: someone chose the file on the printer."""
    sim = SimulatedPrinter('whole_print')
    sim.start_at_screen(NAME)
    assert (sim.commands, sim.started) == ([], [NAME])
    first = sim.published[-1]['print']
    assert (first['gcode_state'], first['subtask_name']) == ('PREPARE', 'bracket')
    assert sim.step() and sim.published[-1]['print']['gcode_state'] == 'RUNNING'


def test_the_same_file_started_again_at_the_screen_is_a_new_print_from_its_beginning():
    sim = SimulatedPrinter('whole_print')
    sim.start_at_screen(NAME)
    while sim.step():
        pass
    assert sim.status['gcode_state'] == 'FINISH'
    sim.start_at_screen(NAME)
    assert sim.started == [NAME] * 2
    assert sim.status['gcode_state'] == 'PREPARE'


# --- Its messages -------------------------------------------------------------------------

def test_by_default_every_message_is_the_whole_status():
    sim = SimulatedPrinter('whole_print')
    sim.publish({'stg_cur': 7})
    assert sim.published == [{'print': {**sim.scenario['idle'], 'stg_cur': 7}}]


def test_a_request_for_the_whole_status_is_counted_and_answered_unless_told_not_to():
    sim = SimulatedPrinter('whole_print')
    assert tell(sim, PUSHALL) == [{'print': sim.scenario['idle']}]
    sim.answer_pushall = False
    assert tell(sim, PUSHALL) == [] and sim.pushalls == 2


def test_a_printer_with_no_main_state_gives_none_even_when_asked_for_the_whole_status():
    sim = SimulatedPrinter('no_main_state')
    [answer] = tell(sim, PUSHALL)
    assert 'gcode_state' not in answer['print'] and answer['print']['mc_percent'] == 43


def test_a_scenario_with_an_unknown_way_of_reporting_is_refused():
    with pytest.raises(ValueError, match="'reports'.*'sometimes'"):
        SimulatedPrinter({'idle': {}, 'reports': 'sometimes'})


def test_every_scenario_loads_and_says_what_is_invented():
    for name in scenario_names():
        scenario = load_scenario(name)
        assert 'idle' in scenario, name
        assert ('print' in scenario) != ('messages_after_start' in scenario), name
        assert scenario['description'], name
        SimulatedPrinter(scenario)               # its keys are ones the printer takes


def test_every_scenario_says_whether_it_is_invented_or_from_the_log():
    """In its own file, not through its `base`: a fault made up on top of a sequence from
    the log is invented."""
    for name in scenario_names():
        with open(os.path.join(sp.SCENARIOS, f'{name}.json'), encoding='utf-8') as fh:
            own = json.load(fh)
        assert own.get('source') in ('invented', 'from the log'), name


# --- `python -m simulator` ----------------------------------------------------------------

class OnItsOwn:
    """`python -m simulator` on a thread, its rounds on a fake clock: each `round` waits for
    the simulator to reach its wait, moves the clock, and waits until that round is done."""

    def __init__(self, scenario, **settings):
        self.out = io.StringIO()
        self.clock = ThreadClock()
        self.stop = self.clock.event()
        self._ready = threading.Event()
        self._thread = threading.Thread(
            target=sim_main.run, args=(scenario,), daemon=True,
            kwargs={'mqtt_port': 0, 'ftps_port': 0, 'out': self.out, 'stop': self.stop,
                    'ready': self._is_ready, 'clock': self.clock, **settings})

    def _is_ready(self, printer):
        self.sim = printer
        self._ready.set()

    def __enter__(self):
        self._thread.start()
        self._ready.wait()
        return self

    def __exit__(self, *_exc):
        self.stop.set()
        self._thread.join()

    def round(self, seconds):
        self.clock.wait_for_waiters(1)
        self.clock.advance(seconds)
        self.clock.wait_for_waiters(1)
        return len(self.sim.published)


def test_the_simulated_printer_runs_on_its_own_and_plays_a_print(tmp_path):
    """It says where it listens and what to type on the page, and a start plays the
    scenario's print one document a step."""
    with OnItsOwn('whole_print', step_seconds=3.0, keep_files=str(tmp_path / 'kept')) as run:
        sim = run.sim
        tell(sim, start_of(received(sim, content=b'the whole file')))
        rounds = 0
        while sim.status['gcode_state'] != 'FINISH':
            rounds += 1
            assert rounds <= len(sim.scenario['print']) + 3, 'the print never finished'
            before = len(sim.published)
            assert run.round(3.0) - before <= 1
        run.round(3.0)
    text = run.out.getvalue()
    assert f'MQTT {sim.mqtt_port}, FTPS {sim.ftps_port}' in text
    assert 'access code 12345678' in text
    # The address to type on the page carries its ports (the simulated printer's form,
    # taken by a printer connector of a PenguinSlicer that is not hosted).
    assert f'IP address 127.0.0.1:{sim.mqtt_port},{sim.ftps_port}' in text
    assert '--printer-ports' not in text
    assert f'received {NAME}' in text and '"gcode_state": "FINISH"' in text
    assert text.rstrip().endswith('stopped')
    # --keep-files: the file the printer received, whole, for the joined suite to compare.
    assert (tmp_path / 'kept' / NAME).read_bytes() == b'the whole file'


def test_the_simulator_prints_each_message_as_json():
    """`python -m simulator` prints each message it sends as the JSON it sent, whole, with
    every top-level key; bytes that are not JSON as they were sent."""
    out = io.StringIO()
    stop = threading.Event()
    message = {'print': {'gcode_state': 'RUNNING', 'stg_cur': 14},
               'info': {'command': 'get_version', 'module': []}}

    def on_ready(printer):
        printer.publish_message(message)
        printer.publish_message(b'not json at all')
        stop.set()                           # the run ends at its first round

    assert sim_main.run('whole_print', mqtt_port=0, ftps_port=0, step_seconds=3.0, out=out,
                        stop=stop, ready=on_ready) == 0
    lines = [line.split('  ', 1)[1] for line in out.getvalue().splitlines()
             if line.split('  ', 1)[1].startswith('message: ')]
    assert lines == ['message: ' + json.dumps(message), 'message: not json at all']
    assert json.loads(lines[0][len('message: '):]) == message


def test_a_file_received_again_under_the_same_name_is_told_and_kept_again():
    """A retry after a short upload sends the same name again: the kept copy is the last
    file received, not the first."""
    seen = {}
    first, second = b'short', b'whole file'
    assert sim_main.newly_received({'a.3mf': first}, seen) == ['a.3mf']
    assert sim_main.newly_received({'a.3mf': first}, seen) == []
    assert sim_main.newly_received({'a.3mf': second, 'b.3mf': first}, seen) == ['a.3mf', 'b.3mf']
    assert seen == {'a.3mf': second, 'b.3mf': first}


# --- Its two ports ------------------------------------------------------------------------

def _client_tls():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE           # the printer's certificate is its own
    return context


class _MqttClient:
    """Just enough of an MQTT client to see, packet by packet, what the simulated printer
    sends one connection: every read is of a packet the test knows is coming."""

    def __init__(self, sim, access_code=None):
        raw = socket.create_connection(('127.0.0.1', sim.mqtt_port), timeout=None)
        self.conn = _client_tls().wrap_socket(raw)
        body = (sp._encode_string('MQTT') + bytes([4, 0xC2]) + struct.pack('!H', 60)
                + sp._encode_string('test') + sp._encode_string('bblp')
                + sp._encode_string(access_code or sim.access_code))
        self.conn.sendall(sp._packet(1, 0, body))
        kind, _flags, answer = sp._read_packet(self.conn)
        assert kind == 2
        self.return_code = answer[1]

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.conn.close()

    def subscribe(self, topic):
        self.conn.sendall(sp._packet(8, 2, b'\x00\x01' + sp._encode_string(topic) + b'\x00'))
        kind, _flags, _body = sp._read_packet(self.conn)
        assert kind == 9                          # SUBACK

    def publish(self, topic, document):
        self.conn.sendall(sp._packet(3, 0, sp._encode_string(topic)
                                     + json.dumps(document).encode()))

    def next_packet(self):
        kind, _flags, body = sp._read_packet(self.conn)
        return kind, body

    def heard_nothing(self):
        """The printer answers a connection's packets in order and sends a message to every
        subscriber before `publish_message` returns: when the answer to a ping is the next
        thing heard, nothing came before it."""
        self.conn.sendall(sp._packet(12, 0, b''))
        return self.next_packet() == (13, b'')


def _payload_of(packet):
    kind, body = packet
    assert kind == 3
    _topic, offset = sp._string(body, 0)
    return body[offset:]


def _report_of(packet):
    return json.loads(_payload_of(packet))


def _ftps_login(sim, access_code):
    """Log in on the file port; the reply to PASS."""
    raw = socket.create_connection(('127.0.0.1', sim.ftps_port), timeout=None)
    conn = _client_tls().wrap_socket(raw)
    reader = conn.makefile('rb')
    try:
        assert reader.readline().startswith(b'220')
        conn.sendall(b'USER bblp\r\n')
        assert reader.readline().startswith(b'331')
        conn.sendall(f'PASS {access_code}\r\n'.encode())
        return reader.readline().decode().strip()
    finally:
        reader.close()
        conn.close()


def _subscribed(sim, client):
    client.subscribe(f'device/{sim.serial}/report')
    sim.wait_for(lambda: sim.subscriptions)


def test_the_default_serial_begins_as_an_h2s_does():
    """The fault tables are chosen by the first three characters of the serial (`093`)."""
    assert SimulatedPrinter({'idle': {}, 'print': []}).serial == '0930SIM00000001'


def test_a_connector_subscribed_under_another_serial_hears_nothing():
    with SimulatedPrinter('whole_print') as sim, _MqttClient(sim) as right, \
            _MqttClient(sim) as wrong:
        right.subscribe(f'device/{sim.serial}/report')
        wrong.subscribe('device/0930SIM99999999/report')
        sim.wait_for(lambda: len(sim.subscriptions) == 2)
        # Asked for the whole status under another serial, the printer says nothing.
        wrong.publish('device/0930SIM99999999/request', PUSHALL)
        sim.publish_message({'print': {'gcode_state': 'IDLE', 'mc_percent': 0}})
        kind, body = right.next_packet()
        assert kind == 3
        topic, offset = sp._string(body, 0)
        assert topic == f'device/{sim.serial}/report'
        assert json.loads(body[offset:]) == {'print': {'gcode_state': 'IDLE', 'mc_percent': 0}}
        assert wrong.heard_nothing()
        assert sim.pushalls == 0


def test_a_message_is_sent_as_given_and_its_print_part_kept_for_the_next_request():
    with SimulatedPrinter('whole_print') as sim, _MqttClient(sim) as client:
        _subscribed(sim, client)
        message = {'print': {'mc_percent': 33, 'command': 'push_status'},
                   'info': {'command': 'get_version', 'module': [{'name': 'ota'}]},
                   'system': {'command': 'ledctrl', 'led_node': 'chamber_light'}}
        sim.publish_message(message)
        sim.publish(raw=b'\xff not json')
        assert _payload_of(client.next_packet()) == json.dumps(message).encode()
        assert _payload_of(client.next_packet()) == b'\xff not json'
        assert sim.status['mc_percent'] == 33
        assert sim.published == [message, b'\xff not json']


def test_a_silent_printer_sends_nothing_and_then_answers_with_what_it_had_come_to():
    """`quiet_while_busy`: someone starts a print at the printer while its reports are quiet."""
    with SimulatedPrinter('quiet_while_busy') as sim, _MqttClient(sim) as client:
        _subscribed(sim, client)
        sim.silent = True
        sim.publish(dict(sim.scenario['walk_up']))
        assert client.heard_nothing()
        sim.silent = False
        client.publish(f'device/{sim.serial}/request', PUSHALL)
        status = _report_of(client.next_packet())['print']
        assert (status['gcode_state'], status['subtask_name']) == (
            'RUNNING', 'walk_up_part-j00000001')


@pytest.mark.parametrize('scenario, listening, closed', [
    ('listen_status_only', 'mqtt', 'ftps'),
    ('listen_files_only', 'ftps', 'mqtt'),
])
def test_one_port_only_listens(scenario, listening, closed):
    with SimulatedPrinter(scenario) as sim:
        assert set(sim.ports) == {'mqtt', 'ftps'} and sim.ports[closed]  # a port, refused
        with pytest.raises(ConnectionRefusedError):
            socket.create_connection(('127.0.0.1', sim.ports[closed]), timeout=None).close()
        if listening == 'mqtt':
            with _MqttClient(sim) as client:
                assert client.return_code == 0
        else:
            assert _ftps_login(sim, sim.access_code).startswith('230')


def test_a_started_printer_leaves_nothing_in_the_temporary_folder(tmp_path, monkeypatch):
    """Its certificate's files are gone once it listens, so a printer that is killed and
    never stopped (`python -m simulator` ended by a signal) leaves nothing behind."""
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    with SimulatedPrinter('whole_print') as sim:
        assert list(tmp_path.iterdir()) == []
        assert _ftps_login(sim, sim.access_code).startswith('230')


def test_both_ports_listen_by_default_and_refuse_a_wrong_access_code():
    with SimulatedPrinter('whole_print') as sim:
        for code, answer, reply in ((sim.access_code, 0, '230'), ('00000000', 5, '530')):
            with _MqttClient(sim, code) as client:
                assert client.return_code == answer
            assert _ftps_login(sim, code).startswith(reply)


@pytest.mark.parametrize('port', ['mqtt', 'ftps'])
def test_a_failed_handshake_is_a_tls_failure_to_the_client(port):
    """The port answers, and the secure connection fails with a reason: neither refused nor
    a silence."""
    with SimulatedPrinter('tls_fail') as sim:
        raw = socket.create_connection(('127.0.0.1', sim.ports[port]), timeout=None)
        try:
            with pytest.raises(ssl.SSLError, match='(?i)handshake'):
                _client_tls().wrap_socket(raw)
        finally:
            raw.close()
        assert sim.logins == []


def test_the_file_port_refuses_a_login_the_status_port_takes():
    with SimulatedPrinter('file_login_refused') as sim:
        with _MqttClient(sim) as client:
            assert client.return_code == 0
        assert _ftps_login(sim, sim.access_code).startswith('530')
        sim.wait_for(lambda: len(sim.logins) == 2)
        assert sorted(sim.logins) == [('ftps', False), ('mqtt', True)]


@pytest.mark.parametrize('key, value', [('listen', 'neither'), ('tls', '1.1'),
                                        ('file_login', 'sometimes')])
def test_a_scenario_with_an_unknown_way_to_fail_is_refused(key, value):
    with pytest.raises(ValueError, match=f"'{key}'.*'{value}'"):
        SimulatedPrinter({'idle': {}, 'print': [], key: value})


# --- Its stop -----------------------------------------------------------------------------

@pytest.fixture
def held_printer():
    """A simulated printer, its stop's ceiling 0, with as many threads as asked for held on an
    event; they are let go at the end, when its stop succeeds."""
    held = threading.Event()
    sim = SimulatedPrinter({'idle': {}})
    sim.stop_ceiling = 0

    def hold(threads):
        for _ in range(threads):
            thread = threading.Thread(target=held.wait)
            thread.start()
            sim._threads.append(thread)
        return sim

    yield hold
    held.set()
    for thread in sim._threads:
        thread.join()
    sim.stop()


@pytest.mark.parametrize('threads, says', [
    (1, '1 thread of the simulated printer did not stop within 0 s'),
    (2, '2 threads of the simulated printer did not stop within 0 s')])
def test_a_stop_whose_threads_do_not_end_fails_and_counts_them(held_printer, threads, says):
    """It waits for its threads up to a ceiling, and never returns as if they had stopped."""
    with pytest.raises(RuntimeError, match=says):
        held_printer(threads).stop()


def test_a_failing_stop_does_not_hide_the_exception_of_the_body(held_printer):
    """Leaving `with SimulatedPrinter(...)` on an exception, a stop that fails too adds its
    message to that exception as a note rather than replacing it."""
    body = ValueError('the body failed')
    assert held_printer(1).__exit__(ValueError, body, None) is False
    assert body.__notes__ == ['and then: 1 thread of the simulated printer did not stop '
                              'within 0 s of being asked to']


def test_a_failing_stop_after_a_body_that_passed_fails(held_printer):
    with pytest.raises(RuntimeError, match='1 thread of the simulated printer'):
        held_printer(1).__exit__(None, None, None)


# --- Scenarios made of whole messages -----------------------------------------------------

WHOLE_MESSAGES = {
    'description': 'A test scenario of whole messages.',
    'source': 'from the log',
    'idle': {'gcode_state': 'IDLE', 'mc_percent': 0, 'subtask_name': ''},
    'other_subtask': 'someone_elses_part',
    'messages_before_start': [
        {'after_s': 0, 'message': {'print': {'command': 'push_status', 'gcode_state': 'FINISH',
                                             'subtask_name': '{other}', 'sn': '{serial}'}}},
        {'after_s': 1.5, 'message': {'info': {'command': 'get_version',
                                              'module': [{'sn': '{serial}'}]}}},
    ],
    'messages_after_start': [
        {'after_s': 0.4, 'message': {'print': {'command': 'push_status', 'gcode_state': 'PREPARE',
                                               'subtask_name': '{subtask}',
                                               'gcode_file': '{file}'}}},
        {'after_s': 2, 'message': {'print': {'command': 'push_status', 'gcode_state': 'RUNNING',
                                             'mc_percent': 1}},
         },
        {'after_s': 7, 'message': {'print': {'command': 'push_status', 'gcode_state': 'FINISH',
                                             'mc_percent': 100}}},
    ],
}


def test_a_scenario_of_whole_messages_plays_them_in_order_as_written():
    sim = SimulatedPrinter(WHOLE_MESSAGES)
    waits = [sim.next_after_s()]
    while sim.step():                        # before a start: the first list, then none
        waits.append(sim.next_after_s())
    assert waits == [0, 1.5, None]
    assert sim.published == [
        {'print': {'command': 'push_status', 'gcode_state': 'FINISH',
                   'subtask_name': 'someone_elses_part', 'sn': sim.serial}},
        {'info': {'command': 'get_version', 'module': [{'sn': sim.serial}]}}]
    # The printer answers a start at once, with the second list's first message.
    assert tell(sim, start_of(received(sim))) == [
        {'print': {'command': 'push_status', 'gcode_state': 'PREPARE',
                   'subtask_name': 'bracket', 'gcode_file': NAME}}]
    while sim.step():
        pass
    assert sim.published[3:] == [entry['message']
                                 for entry in WHOLE_MESSAGES['messages_after_start'][1:]]
    # A print part is merged into the whole status a request for it is answered with.
    assert (sim.status['gcode_state'], sim.status['mc_percent']) == ('FINISH', 100)


def test_the_first_real_print_at_the_h2s_plays_to_its_end():
    """The first real print at the H2S (Sat 2026-12-05), cut from the log, played whole by
    the simulated printer's own player, never started and with no real wait: a moment of
    PREPARE, RUNNING through the preparing stages and the layers, then FINISH."""
    scenario = load_scenario('first_print_at_the_h2s')
    sim = SimulatedPrinter(scenario)
    while sim.step():
        pass
    sim.start_at_screen('part.gcode.3mf')
    while sim.step():
        pass
    after = sim.published[len(scenario['messages_before_start']):]
    assert len(after) == len(scenario['messages_after_start'])
    states = [m['print']['gcode_state'] for m in after if 'gcode_state' in m.get('print', {})]
    assert [state for i, state in enumerate(states) if state not in states[:i]] == \
        ['PREPARE', 'RUNNING', 'FINISH']
    assert states[-1] == 'FINISH'
    assert (sim.status['gcode_state'], sim.status['mc_percent'], sim.status['subtask_name']) \
        == ('FINISH', 100, 'part')


def test_a_value_with_a_brace_survives():
    sim = SimulatedPrinter({
        'source': 'from the log', 'idle': {},
        'messages_before_start': [{'after_s': 0, 'message': {
            'print': {'note': 'a {{literal}} brace', 'twice': '{{serial}} is {serial}',
                      'json': '{{"a": [1, 2]}}', '{key}': 'keys are as written'}}}],
        'messages_after_start': []})
    assert sim.step()
    assert sim.published[-1] == {'print': {'note': 'a {literal} brace',
                                           'twice': f'{{serial}} is {sim.serial}',
                                           'json': '{"a": [1, 2]}',
                                           '{key}': 'keys are as written'}}


def test_before_a_start_the_names_are_those_of_the_last_file_received():
    sim = SimulatedPrinter({
        'source': 'from the log', 'idle': {},
        'messages_before_start': [
            {'after_s': 0, 'message': {'print': {'subtask_name': '{subtask}', 'f': '{file}'}}},
            {'after_s': 0, 'message': {'print': {'subtask_name': '{subtask}', 'f': '{file}'}}}],
        'messages_after_start': []})
    assert sim.step()
    assert sim.published[-1] == {'print': {'subtask_name': '', 'f': ''}}
    sim.received('part.gcode.3mf')
    assert sim.step()
    assert sim.published[-1] == {'print': {'subtask_name': 'part', 'f': 'part.gcode.3mf'}}


@pytest.mark.parametrize('scenario, says', [
    ({'idle': {}, 'print': [], 'messages_after_start': []}, "'print' or"),
    ({'idle': {}, 'source': 'remembered', 'print': []}, "'source'.*'remembered'"),
    ({'idle': {}, 'messages_after_start': [{'message': {}}]}, "'after_s'"),
    ({'idle': {}, 'messages_after_start': [{'after_s': -1, 'message': {}}]}, "'after_s'"),
    ({'idle': {}, 'messages_after_start': [{'after_s': True, 'message': {}}]}, "'after_s'"),
    ({'idle': {}, 'messages_before_start': [{'after_s': 0, 'message': 'text'}],
      'print': []}, "'message'"),
    ({'idle': {}, 'print': [], 'stop': 'sometimes'}, "'stop'.*'refuse'.*'sometimes'"),
    ({'idle': {}, 'print': [], 'stopped': [{'message': {}}]}, "stopped.*'after_s'"),
    ({'idle': {}, 'print': [], 'stopped': [{'after_s': 0, 'message': 'x'}]}, "'message'"),
])
def test_a_scenario_of_messages_or_a_stop_in_another_form_is_refused(scenario, says):
    with pytest.raises(ValueError, match=says):
        SimulatedPrinter(scenario)


def test_as_recorded_the_simulator_waits_each_messages_after_s():
    """`python -m simulator --as-recorded`: each message after its `after_s`, measured on
    the run's clock."""
    with OnItsOwn(WHOLE_MESSAGES, step_seconds=100.0, as_recorded=True) as run:
        assert run.round(sim_main.ROUND_SECONDS) == 1         # after_s 0: at once
        assert run.round(1.0) == 1                            # 1.5 s not yet passed
        assert run.round(0.6) == 2                            # now it has
        assert run.round(50.0) == 2                           # nothing until a start
    assert '"get_version"' in run.out.getvalue()


# --- A print stop -------------------------------------------------------------------------

#: The two forms of the stop: the plain one, which the H2S refused on Sat 2026-12-05, and
#: Orca's, which the printer connector sends, at QoS 1.
STOP_PLAIN = {'print': {'command': 'stop'}}
STOP_ORCA = {'print': {'command': 'stop', 'param': '', 'sequence_id': '20001'}}


def going(scenario):
    """A print going, past its first status document."""
    sim = started(scenario)
    assert sim.step() and sim.status['gcode_state'] == 'RUNNING'
    return sim


@pytest.mark.parametrize('scenario, stop, answer', [
    ('stop_obeyed', STOP_PLAIN, [{'print': sp.STOP_REFUSED}]),
    ('stop_refused', STOP_ORCA, [{'print': sp.STOP_REFUSED}]),
    ('stop_ignored', STOP_ORCA, []),
])
def test_a_stop_not_taken_is_recorded_and_the_print_plays_on_to_its_finish(scenario, stop, answer):
    sim = going(scenario)
    assert tell(sim, stop) == answer
    assert sim.stops == [(stop['print'], 0, False)]
    assert play_out(sim, 'gcode_state')[-1] == ('FINISH',)


def test_a_stop_taken_is_echoed_and_the_print_ends_as_a_stop_at_the_screen_was_seen_to():
    """`plate_not_in_place` says nothing of `stop` or `stopped`: FAILED with no code, the
    stage -1, then 0x0300400C, which Orca's table for the H2S words "The task was
    canceled.". A print waiting for a person is stopped too."""
    scenario = load_scenario('plate_not_in_place')
    assert 'stopped' not in scenario and 'stop' not in scenario
    for sim, state in ((going('stop_obeyed'), 'RUNNING'), (started(scenario), 'PAUSE')):
        while sim.status['gcode_state'] != state:
            sim.step()
        assert tell(sim, STOP_ORCA, qos=1)[0] == {'print': sp.stop_taken('20001')}
        assert sim.stops == [(STOP_ORCA['print'], 1, True)]
        ended = play_out(sim, 'gcode_state', 'print_error')
        assert ended == [('FAILED', 0), ('FAILED', 0), ('FAILED', 0x0300400C)]
        assert sim.status['stg_cur'] == -1


def test_a_stop_with_nothing_printing_is_recorded_and_changes_nothing():
    sim = SimulatedPrinter('stop_obeyed')
    tell(sim, STOP_ORCA)
    assert sim.stops == [(STOP_ORCA['print'], 0, False)]
    assert sim.status == sim.scenario['idle']


def test_a_qos_1_command_is_acknowledged_with_its_packet_id_before_it_is_acted_on():
    with SimulatedPrinter('stop_obeyed') as sim, _MqttClient(sim) as client:
        _subscribed(sim, client)
        sim.start_at_screen(NAME)
        assert _report_of(client.next_packet())['print']['gcode_state'] == 'PREPARE'
        client.conn.sendall(sp._packet(3, 0x02, sp._encode_string(
            f'device/{sim.serial}/request') + b'\x12\x34' + json.dumps(STOP_ORCA).encode()))
        assert client.next_packet() == (4, b'\x12\x34')          # PUBACK, its id
        assert _report_of(client.next_packet()) == {'print': sp.stop_taken('20001')}
        assert _report_of(client.next_packet()) == sp.STOPPED_SEEN[0]['message']


# --- An answer to a warning ---------------------------------------------------------------

def answered(sim, command, error):
    """A warning's answer given: the printer's word, and the pause's mark after it."""
    reply, *_ = tell(sim, {'print': {'command': command, 'err': str(error),
                                     'sequence_id': '30001'}})
    assert (reply['print']['command'], reply['print']['sequence_id']) == (command, '30001')
    return reply['print']['result'], sim.status['err']


def test_resume_brings_a_warning_back_and_ignore_passes_it():
    sim = started('warning_answered')
    assert sim.step() and sim.status['err'] == '405008072'
    assert not sim.step()                                   # it stands until answered
    assert answered(sim, 'resume', 0x05008072) == ('SUCCESS', '505008072')
    assert answered(sim, 'ignore', 0x0500806E) == ('FAIL', '505008072')   # another warning's
    assert answered(sim, 'ignore', 0x05008072) == ('SUCCESS', '0')
    assert [qos for _command, qos in sim.warnings_answered] == [0, 0, 0]
    assert sim.step() and sim.status['err'] == '80500806E'


def test_resume_goes_on_with_a_print_the_printer_thinks_is_failing():
    sim = started('failing_print_answered')
    assert sim.step() and sim.status['err'] == '403008003'
    assert answered(sim, 'resume', 0x03008003) == ('SUCCESS', '0')
    assert sim.step() and sim.status['gcode_state'] == 'RUNNING'
