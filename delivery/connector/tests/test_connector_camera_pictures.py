"""The connector's camera pictures: the reader against the simulated camera over loopback, the
light's rules against a stand-in for a printer's link on a clock the test moves, and the asks,
answers and failures between them (contracts/connector-relay.md, "A camera picture")."""

import base64
import itertools
import json
import os
import selectors
import socket
import threading
from types import SimpleNamespace

import pytest

from connector_fakes import FakeClock
from penguin_delivery_connector import camera_pictures, camera_reader, chamber_light
from penguin_delivery_connector.camera_reader import NoPicture
from penguin_delivery_connector.printer import PrinterLink
from penguin_delivery_connector.relay_client import (RelayClient, RelayError, RelayUnreachable,
                                                     Removed)
from simulator import camera as simulated
from simulator.camera import SimulatedCamera
from test_connector_relay_client import FakeResponse, FakeSession
from test_connector_several_printers import P1, P2, SeveralCase

PRINTER, OTHER = 'p00000000000000a1', 'p00000000000000b2'
SERIAL, CODE = '0930SIM00000001', '73915820'
START = camera_reader.START
PICTURE = b''.join(START + unit for unit in (simulated.SPS, simulated.PPS, *simulated.SLICES))
EXAMPLES = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'contracts', 'examples',
                        'connector-relay')
WAIT_S = 30                             # on the test's clock, which only `step` moves


def ask(number=1, printer=PRINTER, **camera):
    return {'picture': f'i{number:016x}', 'printer': printer,
            'camera': {'form': 'rtsps', 'port': 322, 'path': '/streaming/live/1', **camera}}


# -- the reader --------------------------------------------------------------------------------

def read(camera, *, serial=SERIAL, code=CODE, wait_s=WAIT_S, clock=None, **options):
    return camera_reader.take('127.0.0.1', camera.port, '/streaming/live/1', serial=serial,
                              access_code=code, clock=clock or iter_clock(), wait_s=wait_s,
                              **options)


def iter_clock(step=0.0):
    """A clock that moves by `step` at each look."""
    now, looks = [100.0], itertools.count()

    def look():
        assert next(looks) < 1_000_000, 'the reading never ended'
        now[0] += step
        return now[0]
    return look


def camera_of(tmp_path, **settings):
    return SimulatedCamera(str(tmp_path), **{
        'serial': SERIAL, 'access_code': CODE, **settings})


@pytest.mark.parametrize('login', ['digest', 'basic'])
def test_the_first_whole_picture_comes_with_its_parameter_sets_and_the_moment_it_came(
        tmp_path, login):
    with camera_of(tmp_path, login=login) as camera:
        picture, came_at = read(camera, clock=iter_clock(0.001))
        assert picture == PICTURE
        assert 100 < came_at < 101
        # Nothing but the four requests of a reader, two of them sent again to log in.
        assert set(camera.asked) <= {'DESCRIBE', 'SETUP', 'PLAY', 'TEARDOWN'}


@pytest.mark.parametrize('settings, code, reason', [
    ({}, 'wrong-code', 'login_refused'),
    ({'listening': False}, CODE, 'camera_off'),
    ({'serial': '0930SIM00000002'}, CODE, 'other_serial'),
    ({'video': 'other_format'}, CODE, 'unknown_format'),
    ({'video': 'large'}, CODE, 'too_large')])
def test_each_way_a_picture_does_not_come_has_its_word(tmp_path, settings, code, reason):
    with camera_of(tmp_path, **settings) as camera, pytest.raises(NoPicture) as failed:
        read(camera, code=code)
    assert failed.value.reason == reason
    assert '127.0.0.1' not in str(failed.value) and code not in str(failed.value)
    if reason == 'other_serial':
        assert camera.asked == []           # not one request, so no login, went to it


@pytest.mark.parametrize('video', ['silent', 'changes', 'late', 'slow', 'endless'])
def test_a_camera_that_gives_no_whole_picture_in_time_ends_at_the_time_limit(tmp_path, video):
    """One limit for the whole picture, whatever the camera sends meanwhile: each arrival costs
    this clock a thousandth, and a late or slow picture needs more of them than the limit has.
    The clock starts to count at PLAY: half a second is then left, so a camera that sends nothing
    is waited for that long, and a slow machine may take what it needs to connect."""
    look = iter_clock(0.001)
    with camera_of(tmp_path, video=video) as camera, pytest.raises(NoPicture) as failed:
        read(camera, wait_s=1000, clock=lambda: look() + (999.5 if 'PLAY' in camera.asked else 0))
    assert failed.value.reason == 'no_picture'


@pytest.mark.parametrize('video', ['late', 'slow', 'described'])
def test_a_picture_late_slow_or_with_its_parameter_sets_in_the_description_is_whole(tmp_path, video):
    with camera_of(tmp_path, video=video) as camera:
        assert read(camera)[0] == PICTURE


def test_a_reading_in_hand_ends_when_the_connector_stops(tmp_path):
    with camera_of(tmp_path, video='silent') as camera, pytest.raises(NoPicture) as failed:
        read(camera, on_open=lambda cancel: cancel())
    assert failed.value.reason == 'stopped'


def test_a_stop_ends_a_secure_connection_that_does_not_come(tmp_path):
    """A camera that takes the connection and says nothing: `cancel` ends it at once, from
    another thread, with no wait for the picture's own limit."""
    cancels, ended = [], []

    def reading():
        with pytest.raises(NoPicture) as failed:
            read(silent, on_open=cancels.append, clock=iter_clock())
        ended.append(failed.value.reason)
    with socket.create_server(('127.0.0.1', 0)) as listener:
        silent = SimpleNamespace(port=listener.getsockname()[1])
        thread = threading.Thread(target=reading, daemon=True)
        thread.start()
        with listener.accept()[0] as conn:
            assert conn.recv(1)                     # the reader's side of the secure connection
            cancels[0]()
            thread.join()
            assert ended == ['stopped']


@pytest.mark.parametrize('stops, reason', [(True, 'stopped'), (False, 'not_reached')])
def test_a_connection_no_one_answers_ends_at_the_stop_or_the_limit(monkeypatch, stops, reason):
    """An address that answers nothing. The system's answer, that nothing has come yet, is the
    test's."""
    looks, cancels, now = [], [], [100.0]

    class NothingYet(selectors.DefaultSelector):
        def select(self, timeout=None):
            looks.append(timeout)
            now[0] += timeout
            if stops and len(looks) == 3:
                cancels[0]()
            assert len(looks) < 10, 'the wait to connect did not end'
            return []
    monkeypatch.setattr(camera_reader.selectors, 'DefaultSelector', NothingYet)
    with socket.create_server(('127.0.0.1', 0)) as listener, \
            pytest.raises(NoPicture) as failed:
        read(SimpleNamespace(port=listener.getsockname()[1]), on_open=cancels.append,
             clock=lambda: now[0], wait_s=1.0)
    assert failed.value.reason == reason
    assert max(looks) <= camera_reader.LOOK_S


def test_a_failure_s_words_hold_no_address():
    error = OSError(113, 'No route to host 192.168.1.40')
    assert camera_reader._words(error) == 'OSError 113'
    assert camera_reader._words(ValueError('192.168.1.40')) == 'ValueError'


def test_the_code_reads_no_camera_past_its_bounds():
    """Hostile bytes: what an RTP packet claims of itself never reads past it."""
    for packet in (b'', b'\x80' * 5, b'\xbf' * 14, b'\x9f\xff' + b'\xff' * 30,
                   b'\xa0' + b'\0' * 12 + b'\xff'):
        assert len(camera_reader._payload(packet)) <= len(packet)
    assert camera_reader._units_of(b'\x18\xff\xff\x01') == [b'\x01']


# -- the light ---------------------------------------------------------------------------------

class Lit:
    """A printer's link: two chamber lights that follow a command `after_s` later."""

    def __init__(self, clock, *, mode='off', obeys=True, after_s=0.5):
        self.clock, self.obeys, self.after_s = clock, obeys, after_s
        self.lights = {'chamber_light': mode, 'chamber_light2': mode}
        self.sent, self.coming, self.connected = [], [], True

    def current_report(self):
        if not self.connected:
            return {}
        for at, light, mode in [c for c in self.coming if c[0] <= self.clock()]:
            self.lights[light] = mode
            self.coming.remove((at, light, mode))
        return {'lights_report': [{'node': n, 'mode': m} for n, m in self.lights.items()]
                + [{'node': 'work_light', 'mode': 'flashing'}]}

    def switch_light(self, light, mode):
        if not self.connected:
            return False
        self.sent.append((light, mode))
        if self.obeys:
            self.coming.append((self.clock() + self.after_s, light, mode))
        return True


ON = [('chamber_light', 'on'), ('chamber_light2', 'on')]
OFF = [('chamber_light', 'off'), ('chamber_light2', 'off')]


@pytest.fixture
def clock():
    return FakeClock()


def light_of(link, tmp_path, clock):
    return chamber_light.ChamberLight(link, str(tmp_path), PRINTER, clock=clock,
                                      pause=clock.advance, wall=clock)


def test_a_light_that_is_off_is_turned_on_and_put_back(tmp_path, clock):
    link = Lit(clock)
    light = light_of(link, tmp_path, clock)
    assert light.turn_on() == 'turned_on'
    assert link.lights == {'chamber_light': 'on', 'chamber_light2': 'on'}
    assert chamber_light.owed_notes(tmp_path) == [PRINTER]
    assert light.put_back() is True
    assert link.lights == {'chamber_light': 'off', 'chamber_light2': 'off'}
    assert link.sent == ON + OFF
    assert chamber_light.owed_notes(tmp_path) == []


@pytest.mark.parametrize('mode', ['on', 'flashing', None])
def test_a_light_that_is_on_or_not_known_is_left_alone(tmp_path, clock, mode):
    link = Lit(clock, mode=mode)
    light = light_of(link, tmp_path, clock)
    assert light.turn_on() == 'as_it_was'
    assert light.put_back() is True
    assert link.sent == []


def test_a_light_that_does_not_turn_on_is_said_off_and_still_told_to_go_off(tmp_path, clock):
    link = Lit(clock, obeys=False)
    light = light_of(link, tmp_path, clock)
    assert light.turn_on() == 'off'
    assert light.put_back() is True                 # it reports off, after the command to be off
    assert link.sent[-2:] == OFF


def test_a_lost_connection_leaves_the_debt_for_later_and_the_next_start(tmp_path, clock):
    link = Lit(clock)
    light = light_of(link, tmp_path, clock)
    light.turn_on()
    link.connected = False
    assert light.put_back() is False
    assert chamber_light.owed_notes(tmp_path) == [PRINTER]
    link.connected = True
    again = light_of(link, tmp_path, clock)          # as a new start reads it
    assert again.put_back() is True
    assert link.lights['chamber_light'] == 'off'
    assert chamber_light.owed_notes(tmp_path) == []


def test_with_no_place_for_its_note_no_light_is_switched(tmp_path, clock):
    link = Lit(clock)
    light = light_of(link, tmp_path / 'not-a-folder', clock)
    assert light.turn_on() == 'off'
    assert link.sent == []


@pytest.mark.parametrize('text', ['', '[]', '{"turned_on": 3}', '{"turned_on": ["heater"]}'])
def test_a_note_that_cannot_be_read_owes_nothing(tmp_path, clock, text):
    (tmp_path / f'light-{PRINTER}.json').write_text(text)
    assert light_of(Lit(clock), tmp_path, clock).owed == []


def test_the_link_sends_the_lights_command_and_nothing_else(clock):
    class Paho:
        sent = []

        def publish(self, topic, payload, qos=0):
            self.sent.append((topic, json.loads(payload)))
            return self

        def wait_for_publish(self, timeout=None):
            pass

        def is_published(self):
            return True

    link = PrinterLink.__new__(PrinterLink)
    link._sequence = 7
    link._printer = printer = type('Printer', (), {})()
    printer.mqtt_client_connected = lambda: True
    printer.mqtt_client = type('Client', (), {'_client': Paho(), 'command_topic': 'topic'})()
    assert link.switch_light('chamber_light', 'on') is True
    assert Paho.sent == [('topic', {'system': {
        'sequence_id': '8', 'command': 'ledctrl', 'led_node': 'chamber_light', 'led_mode': 'on',
        'led_on_time': 500, 'led_off_time': 500, 'loop_times': 0, 'interval_time': 0}})]
    link._printer = None
    assert link.switch_light('chamber_light', 'on') is False


# -- the asks ----------------------------------------------------------------------------------

class Bench:
    def __init__(self, tmp_path):
        self.clock, self.notes, self.bodies = FakeClock(), [], []
        self.link, self.failures = Lit(self.clock), []
        self.held = {PRINTER: ('127.0.0.1', SERIAL, CODE, self.link)}
        self.read = lambda **_: (b'picture', self.clock())
        self.takes = []
        self.pictures = camera_pictures.CameraPictures(
            relay=self.client, token=lambda: 'signed', printer=self.held.get,
            note=lambda kind, text, **fields: self.notes.append((kind, text, fields)),
            home=str(tmp_path), clock=self.clock, wall=self.clock,
            pause=self.clock.advance, take=self.take)

    def client(self, token):
        assert token == 'signed'
        return self

    def picture(self, body, *, timeout):
        self.bodies.append((body, dict(self.link.lights), timeout))
        if self.failures:
            raise self.failures.pop(0)
        return True

    def take(self, address, port, path, *, serial, access_code, clock, on_open):
        self.takes.append((address, port, path, dict(self.link.current_report() and
                                                     self.link.lights)))
        return self.read(on_open=on_open)

    def settle(self):
        for thread in list(self.pictures._threads.values()):
            thread.join()
            assert not thread.is_alive()

    def asked(self, *asks):
        self.pictures.asked(asks)
        self.settle()
        return [body for body, _lights, _timeout in self.bodies]


@pytest.fixture
def bench(tmp_path):
    return Bench(tmp_path)


def test_an_ask_is_answered_once_with_the_picture_and_the_light_put_back(bench):
    body, = bench.asked(ask())
    assert body == {'picture': ask()['picture'], 'printer': PRINTER, 'light': 'turned_on',
                    'format': 'h264', 'data': base64.b64encode(b'picture').decode(),
                    'taken_s': body['taken_s']}
    # Counted from hearing the ask: the light's half second and its settling second.
    assert 1.5 <= body['taken_s'] < 3
    assert bench.takes == [('127.0.0.1', 322, '/streaming/live/1',
                            {'chamber_light': 'on', 'chamber_light2': 'on'})]
    assert bench.link.lights == {'chamber_light': 'off', 'chamber_light2': 'off'}
    assert len(bench.asked(ask())) == 1              # named again by the next sync
    assert [kind for kind, _text, _fields in bench.notes] == ['picture_taken']
    assert base64.b64encode(b'picture').decode() not in repr(bench.notes)
    with open(os.path.join(EXAMPLES, 'picture-taken.json'), encoding='utf-8') as handle:
        assert set(body) == set(json.load(handle))


@pytest.mark.parametrize('change, failed', [
    (dict(form='mjpeg'), 'unknown_format'), (dict(path='/../etc?x=1'), 'unknown_format')])
def test_a_camera_this_code_does_not_know_is_not_opened(bench, change, failed):
    body, = bench.asked(ask(**change))
    assert body['failed'] == failed
    assert bench.takes == [] and bench.link.sent == []


def test_a_printer_not_held_and_each_failure_is_answered(bench):
    assert bench.asked(ask(1, OTHER))[-1]['failed'] == 'not_held'

    def off(**_):
        raise NoPicture('camera_off', 'the printer refused the connection')
    bench.read = off
    assert bench.asked(ask(2))[-1] == {
        'picture': ask(2)['picture'], 'printer': PRINTER, 'light': 'turned_on',
        'failed': 'camera_off', 'detail': 'the printer refused the connection'}

    def broken(**_):
        raise KeyError('192.168.1.40')
    bench.read = broken
    body = bench.asked(ask(3))[-1]
    assert (body['failed'], body['detail']) == ('fault', 'KeyError')
    assert bench.link.lights['chamber_light'] == 'off'


def test_after_a_camera_that_drips_for_ever_the_light_is_back_and_the_next_ask_works(
        bench, tmp_path):
    with camera_of(tmp_path, video='endless') as bad, camera_of(tmp_path) as good:
        cameras = [(bad, 0.5), (good, WAIT_S)]

        def real(on_open):
            camera, wait_s = cameras.pop(0)
            return read(camera, wait_s=wait_s, clock=iter_clock(0.001), on_open=on_open)
        bench.read = real
        body = bench.asked(ask(1))[-1]
        assert (body['failed'], body['light']) == ('no_picture', 'turned_on')
        assert bench.link.lights == {'chamber_light': 'off', 'chamber_light2': 'off'}
        assert chamber_light.owed_notes(tmp_path) == []
        assert bench.asked(ask(2))[-1]['data'] == base64.b64encode(PICTURE).decode()
    assert bench.link.lights == {'chamber_light': 'off', 'chamber_light2': 'off'}


def test_two_asks_for_one_printer_are_taken_one_after_the_other(bench):
    reading, go_on = threading.Event(), threading.Event()

    def slow(**_):
        reading.set()
        assert go_on.wait()
        return b'picture', bench.clock()
    bench.read = slow
    bench.pictures.asked([ask(1)])                   # returns while the picture is being taken
    assert reading.wait()
    bench.pictures.asked([ask(1), ask(2)])
    assert len(bench.takes) == 1
    go_on.set()
    bench.settle()
    assert [body['picture'] for body, *_ in bench.bodies] == [ask(1)['picture'],
                                                              ask(2)['picture']]
    assert bench.link.lights['chamber_light'] == 'off'


def test_an_answer_that_did_not_get_through_is_sent_again_a_few_times(bench):
    bench.failures = [RelayUnreachable('no answer')]
    assert len(bench.asked(ask(1))) == 2
    bench.failures = [RelayError('no')] * 9
    bench.bodies.clear()
    assert len(bench.asked(ask(2))) == camera_pictures.SENDS
    assert bench.notes[-1][0] == 'picture_not_sent'
    bench.failures = [Removed('removed', 'x')]
    bench.bodies.clear()
    assert len(bench.asked(ask(3))) == 1             # the loop's own sync acts on it


def test_a_stop_ends_the_reading_and_puts_the_light_back(bench):
    reading, cancelled = threading.Event(), threading.Event()

    def until_cancelled(on_open):
        on_open(cancelled.set)
        reading.set()
        assert cancelled.wait()
        raise NoPicture('stopped', 'the reading was ended')
    bench.read = until_cancelled
    bench.pictures.asked([ask()])
    assert reading.wait()
    bench.pictures.stop()
    assert bench.link.lights['chamber_light'] == 'off'
    body, _lights, timeout = bench.bodies[0]
    assert body['failed'] == 'stopped'
    assert timeout == camera_pictures.SEND_TIMEOUT_STOPPING_S
    bench.pictures.asked([ask(2)])
    assert len(bench.bodies) == 1


def test_a_light_an_earlier_run_left_on_goes_off_when_the_printer_answers(tmp_path):
    (tmp_path / f'light-{PRINTER}.json').write_text('{"turned_on": ["chamber_light"], "at": 900}')
    bench = Bench(tmp_path)
    bench.link.lights = {'chamber_light': 'on', 'chamber_light2': 'on'}
    bench.link.connected = False
    bench.pictures.tick()
    assert bench.pictures._threads == {}
    bench.link.connected = True
    bench.pictures.tick()
    bench.settle()
    # Only the light the connector turned on: the other was on for someone else.
    assert bench.link.lights == {'chamber_light': 'off', 'chamber_light2': 'on'}
    assert chamber_light.owed_notes(tmp_path) == []
    bench.pictures.tick()
    assert bench.link.sent == [('chamber_light', 'off')]


@pytest.mark.parametrize('at', ['', ', "at": 600', ', "at": "x"', ', "at": 5000'])
def test_a_debt_older_than_a_few_minutes_is_dropped_with_one_line(tmp_path, at):
    """The bench's time of day is 1000: a note with no time, of 400 s ago, or of a clock since
    set back. The light may be on for someone else by now."""
    (tmp_path / f'light-{PRINTER}.json').write_text('{"turned_on": ["chamber_light"]%s}' % at)
    bench = Bench(tmp_path)
    bench.link.lights = {'chamber_light': 'on', 'chamber_light2': 'on'}
    for _ in range(3):
        bench.pictures.tick()
        bench.settle()
        bench.clock.advance(camera_pictures.PUT_BACK_AGAIN_S)
    assert bench.link.sent == []
    assert chamber_light.owed_notes(tmp_path) == []
    assert [kind for kind, *_ in bench.notes] == ['light_left_on']


def test_a_new_picture_does_not_renew_an_old_debt(tmp_path):
    (tmp_path / f'light-{PRINTER}.json').write_text('{"turned_on": ["chamber_light"], "at": 600}')
    bench = Bench(tmp_path)
    bench.link.lights['chamber_light'] = 'on'       # by someone else, long after
    bench.asked(ask())
    assert bench.link.lights == {'chamber_light': 'on', 'chamber_light2': 'off'}


def test_a_light_the_printer_never_reports_off_is_tried_a_few_times_only(bench):
    def stuck(**_):
        bench.link.obeys = False
        return b'picture', bench.clock()
    bench.read = stuck
    bench.asked(ask())
    for _ in range(40):
        bench.pictures.tick()
        bench.settle()
        bench.clock.advance(camera_pictures.PUT_BACK_AGAIN_S)
    kinds = [kind for kind, *_ in bench.notes]
    assert kinds.count('light_not_put_back') <= chamber_light.TRIES
    assert kinds[-1] == 'light_left_on' and kinds.count('light_left_on') == 1
    said = len(bench.link.sent)
    bench.pictures.tick()
    bench.settle()
    assert len(bench.link.sent) == said
    assert chamber_light.owed_notes(bench.pictures.home) == []


def test_the_tries_of_a_debt_have_a_ceiling_of_their_own(tmp_path, clock):
    link = Lit(clock)
    light = light_of(link, tmp_path, clock)
    light.wall = lambda: 1000.0                     # so its age alone never ends it
    light.turn_on()
    link.obeys = False
    tries = 0
    while not light.gave_up():
        assert light.put_back() is False
        tries += 1
    assert tries == chamber_light.TRIES
    assert light.owed == []


def test_a_printer_forgotten_takes_its_debt_with_it(tmp_path):
    (tmp_path / f'light-{PRINTER}.json').write_text('{"turned_on": ["chamber_light"]}')
    bench = Bench(tmp_path)
    bench.pictures.forget(PRINTER)
    assert chamber_light.owed_notes(tmp_path) == []
    bench.pictures.tick()
    assert bench.link.sent == []


# -- the relay client --------------------------------------------------------------------------

JSON = {'Content-Type': 'application/json'}


def test_only_asks_of_the_contracts_shape_are_read_from_a_sync_answer():
    good = ask()
    bad = [None, {}, dict(good, picture='i1'), dict(good, printer='x'), dict(good, camera=None),
           ask(port=0), ask(port=70000), ask(port=True), ask(port='322'), ask(path=None),
           ask(form=3)]
    for given, read_as in (([*bad, good], [good]), (None, []), ('x', []), ({}, [])):
        client = RelayClient('https://relay.test', token='t', session=FakeSession(
            FakeResponse(200, {'jobs': [], 'pictures_asked': given}, headers=JSON)))
        assert client.sync_answer({})['pictures_asked'] == read_as


@pytest.mark.parametrize('status, body, taken', [
    (204, None, True), (404, {'error': 'unknown picture'}, False),
    (400, {'error': 'bad'}, False), (413, {'error': 'too large'}, False)])
def test_what_the_relay_says_of_a_picture_is_final(status, body, taken):
    session = FakeSession(FakeResponse(status, body, headers=JSON))
    client = RelayClient('https://relay.test', token='t', session=session)
    assert client.picture({'picture': 'x'}, timeout=None) is taken


def test_any_other_answer_to_a_picture_is_a_failure_to_send():
    for response in (FakeResponse(502, None, headers=JSON),
                     FakeResponse(404, {'error': 'no such page'}, headers=JSON)):
        client = RelayClient('https://relay.test', token='t', session=FakeSession(response))
        with pytest.raises(RelayError):
            client.picture({'picture': 'x'}, timeout=None)


# -- the run ------------------------------------------------------------------------------------

class Handed:
    def __init__(self):
        self.heard = []

    def asked(self, asks):
        self.heard += asks

    def tick(self):
        pass

    def forget(self, printer):
        self.heard.append(('forget', printer))


class TestTheLoop(SeveralCase):
    def test_it_hands_over_the_asks_and_each_printer_forgotten(self):
        loop = self.make()
        loop.pictures = pictures = Handed()
        self.relay.answers.append({'pictures_asked': [ask(printer=P1)], 'forget': [P2]})
        loop.tick()
        assert pictures.heard == [('forget', P2), ask(printer=P1)]
