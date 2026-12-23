"""The relay and the connector together: a connector's process (harness/) talking to the
contract's Relay behind the stand-in caller (together/caller.py) through an in-process
session, the page's requests made to the same application, the printer played by the
stand-in, and both clocks fake. No socket, no thread, no real waiting -- each step of a
delivery job is driven by hand, so every state the page can see is checked as it happens.

The tests marked threads run the together run itself on real threads, on a fake clock that
moves in turns; `make test` leaves them out and `make test-together` runs them."""
import io
import os

import pytest
from werkzeug.test import Client
from werkzeug.wrappers import Response

from penguin_delivery_connector import __main__ as connector_main
from penguin_delivery_connector import printer as connector_printer
from penguin_delivery_connector import pairing
from penguin_delivery_connector.config import ConnectorConfig, load_config, save_config
from penguin_delivery_relay import relay as relay_module

import connector_fakes
import joined_steps
import relay_fakes
from harness import Connector, Messages
from harness.connector import model_answer
from link_faults import CountingPrinter
from service_fakes import Clock, Log
from together import __main__ as together_main
from together.caller import SLICE, StandInCaller
from together.stand_in import StandInPrinter
from together.transport import InProcessResponse, InProcessSession

BASE = 'https://relay.test'
CONTENT = b'sliced bytes for the stand-in printer'
CODE = 'B6MQDN77'
CONNECTOR = 'd0123456789abcdef'


class ConnectorDied(BaseException):
    """Stands in for the connector process being killed: no `except Exception` catches it."""


class JsonResponse(Response):
    def get_json(self):
        import json
        return json.loads(self.get_data(as_text=True))


class Bench:
    """The stand-in caller with its relay, one connector, one stand-in printer, and the two
    fake clocks moved together: the front server's and the connector's monotonic one."""

    def __init__(self, tmp_path, printer=CountingPrinter):
        self.tmp_path = tmp_path
        self.wall = Clock()
        self.mono = connector_fakes.FakeClock()
        self.sliced_path = str(tmp_path / 'sample_part.gcode.3mf')
        with open(self.sliced_path, 'wb') as handle:
            handle.write(CONTENT)
        self.log = Log()
        self.caller = StandInCaller(store_root=str(tmp_path / 'state'),
                                    sliced_path=self.sliced_path, clock=self.wall,
                                    log=self.log)
        self.caller.relay._started_at = self.wall.now()   # its start, without its thread
        self.session = InProcessSession(self.caller.app)
        self.pages = Client(self.caller.app, JsonResponse)
        #: Its prints go on until the test ends them.
        self.printer = printer(self.wall.now, print_seconds=float('inf'))
        self.logged = []
        self.config_path = str(tmp_path / 'config.toml')
        save_config(ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR),
                    path=self.config_path)
        #: Called with the path of each request, before it goes.
        self.before_request = lambda path: None
        self.loop = self.new_connector()

    def advance(self, seconds):
        self.wall.advance(seconds)
        self.mono.advance(seconds)

    def new_connector(self, home=None):
        """A connector's process starting from its settings folder: its token, its connector id
        and the printers it holds."""
        self.heard = Messages(self.wall.now, self.printer)
        return Connector(home or self.tmp_path, self.session, now=self.mono, wall=self.wall.now,
                         sleep=self.advance, printers=[self.heard], code=CODE,
                         said=self.logged.append,
                         sends=lambda path, body: self.before_request(path))

    def printer_object(self):
        return self.pages.get('/api/printer').get_json()['printer']

    def send(self):
        return self.pages.post('/api/printer/deliveries', json={'slice': SLICE})

    def progress(self, delivery):
        return self.pages.get(f'/api/printer/deliveries/{delivery}').get_json()['progress']

    def online(self):
        """The code offered, typed on the page, the token collected, the first sync; then the
        printer added on the page, collected and checked by the connector, and listed."""
        assert self.printer_object()['state'] == 'no_printer'
        self.loop.tick()                         # the offer: not typed yet
        assert self.pages.post('/api/printer/connectors', json={
            'code': 'b6mq-dn77', 'name': joined_steps.CONNECTOR_NAME}).status_code == 201
        self.advance(30)
        self.loop.tick()                         # the offer again: the token
        assert load_config(self.config_path).token
        self.loop.tick()                         # the first sync
        assert self.pages.post('/api/printer/printers', json={
            'connector': CONNECTOR, 'name': joined_steps.PRINTER_NAME,
            'values': dict(joined_steps.STAND_IN_VALUES),
            'addition': joined_steps.ADDITION}).status_code == 202
        for _ in range(10):                      # handed out, collected, checked, listed
            self.advance(1)
            self.loop.tick()
            if self.printer_object()['state'] == 'free':
                return
        raise AssertionError(('the printer was never added', self.printer_object()))

    def sync(self):
        self.advance(5)
        self.caller.relay.tick()
        self.loop.tick()


@pytest.fixture
def bench(tmp_path):
    return Bench(tmp_path)


def test_a_delivery_job_goes_through_every_state_the_page_can_see(tmp_path):
    b = Bench(tmp_path)
    b.online()
    sent = b.send()
    assert sent.status_code == 202
    delivery = sent.get_json()['delivery']['id']
    report = b.progress(delivery)
    assert (report['state'], report['stage']) == ('queued', 'waiting_for_connector')

    at_the_fetch = []

    def before(path):
        if path.startswith('/printer/download/'):
            at_the_fetch.append((b.progress(delivery)['state'], dict(b.printer.received)))

    b.before_request = before
    b.sync()                                     # the sync hands the delivery job out:
    assert at_the_fetch == [('running', {})]     # download, upload, start, acknowledge
    remote = f'sample_part-{delivery}.gcode.3mf'
    assert b.printer.received == {remote: CONTENT}
    assert b.printer.started == [remote]

    b.sync()                                     # the printer's report reaches the relay
    report = b.progress(delivery)
    assert (report['state'], report['stage']) == ('running', 'printing')
    current = b.printer_object()['current']
    assert current['delivery'] == delivery and current['sender']['you'] is True
    b.printer.finish()
    b.sync()
    report = b.progress(delivery)
    assert report['state'] == 'done'
    assert report['sliced_file_kept']['slice'] == SLICE


def test_the_downloaded_copy_is_gone_from_the_connector_after_the_job(bench):
    bench.online()
    bench.send()
    bench.sync()
    assert os.listdir(bench.tmp_path / 'downloads') == []


def test_a_sliced_file_that_vanished_before_the_fetch_reaches_the_page(bench):
    bench.online()
    delivery = bench.send().get_json()['delivery']['id']
    os.unlink(bench.sliced_path)                 # the front server removed it too early
    bench.sync()
    report = bench.progress(delivery)
    assert report['state'] == 'failed'
    assert report['error']['code'] == 'delivery.download_failed'
    assert bench.printer.received == {}


def test_a_printer_that_refuses_the_start_reaches_the_page(tmp_path):
    class Refusing(CountingPrinter):
        def start(self, remote_name):
            return False

    b = Bench(tmp_path, printer=Refusing)
    b.online()
    delivery = b.send().get_json()['delivery']['id']
    b.sync()
    assert b.progress(delivery)['error']['code'] == 'delivery.start_refused'


def test_a_job_no_connector_collects_expires_and_reaches_the_page(bench):
    bench.online()
    delivery = bench.send().get_json()['delivery']['id']
    bench.advance(3 * 60 + 1)                    # the connector is silent all this time
    bench.caller.relay.tick()
    report = bench.progress(delivery)
    assert report['error']['code'] == 'delivery.job_not_picked_up'


def test_a_connector_that_died_before_the_upload_is_replaced_and_finishes_the_job(tmp_path):
    b = Bench(tmp_path)
    b.online()
    delivery = b.send().get_json()['delivery']['id']

    def before(path):
        if path.startswith('/printer/download/'):
            raise ConnectorDied

    b.before_request = before
    with pytest.raises(ConnectorDied):
        b.sync()                                 # handed out to the first process, which
    b.loop.end()                                 # dies before doing anything
    assert b.printer.received == {}
    b.before_request = lambda path: None
    b.loop = b.new_connector()
    b.sync()                                     # the relay offers the job again
    assert b.printer.started == [f'sample_part-{delivery}.gcode.3mf']
    b.sync()
    assert b.progress(delivery)['stage'] == 'printing'


def test_a_connector_that_died_after_the_start_does_not_print_twice(tmp_path):
    class DiesAfterStart(CountingPrinter):
        armed = True

        def start(self, remote_name):
            accepted = super().start(remote_name)
            if self.armed:
                self.armed = False
                raise ConnectorDied()
            return accepted

    b = Bench(tmp_path, printer=DiesAfterStart)
    b.online()
    delivery = b.send().get_json()['delivery']['id']
    with pytest.raises(ConnectorDied):
        b.sync()
    assert b.progress(delivery)['state'] == 'running'     # no acknowledgement yet
    b.loop.end()
    b.loop = b.new_connector()
    b.sync()
    b.sync()
    assert len(b.printer.started) == 1
    assert b.progress(delivery)['stage'] == 'printing'
    assert any('already has' in line for line in b.logged)


@pytest.mark.parametrize('connector', ['d00000000000000a1', CONNECTOR])
def test_a_second_connector_offering_the_used_code_gets_no_token(bench, connector):
    bench.online()
    home = bench.tmp_path / 'second'
    home.mkdir()
    save_config(ConnectorConfig(backend_url=BASE, connector_id=connector),
                path=str(home / 'config.toml'))
    pairing.save_code(str(home / 'pairing-code.json'), CODE)
    second = bench.new_connector(home)
    made = len(bench.session.calls)
    for _ in range(3):
        bench.advance(30)
        second.tick()
    offers = bench.session.calls[made:]
    assert offers == [('POST', '/printer/connector/pair')] * 3
    assert second.answer('pair') is None
    assert not load_config(str(home / 'config.toml')).token


def test_a_real_h2s_report_is_recognised_as_our_running_print(tmp_path):
    """Known fault 1, fixed: the whole path with the report the H2S really sends
    (`subtask_name` without the extension, `gcode_file` the path inside the archive). The part
    prints and the page is told so."""
    b = Bench(tmp_path)

    def says(report):
        b.heard.more.append({'message': {'print': report}})

    class AsTheH2SReports(CountingPrinter):
        def start(self, remote_name):
            assert super().start(remote_name)
            says(dict(connector_fakes.H2S['running_as_reported_by_h2s'],
                      subtask_name=remote_name[:-len('.gcode.3mf')]))
            return True

    b.printer = AsTheH2SReports(b.wall.now, print_seconds=float('inf'))
    b.loop.end()
    b.loop = b.new_connector()
    b.heard.silent = True
    b.heard.more = [{'connected': True}, {'message': model_answer('H2S')}]
    says(connector_fakes.H2S['idle'])
    b.online()
    says(connector_fakes.H2S['idle'])
    delivery = b.send().get_json()['delivery']['id']
    b.sync()
    b.sync()
    report = b.progress(delivery)
    # The connector passes on the printer's report and the relay reads its stage there:
    # stg_cur 14 is the relay's `cleaning_nozzle` (printer_reading.STAGES), of the class
    # preparing, so the delivery job is preparing and the printer object says so.
    assert (report['state'], report['stage']) == ('running', 'preparing')
    assert report['printer_stage'] == 'cleaning_nozzle'
    assert report['printer_stages_seen'] == ['cleaning_nozzle']
    # A stage of the preparation is the print file's own start instructions running, so the
    # figures are this print's: 0 percent and layer 0 of 50 are given, 0 included.
    assert (report['percent'], report['layer'], report['total_layers']) == (0, 0, 50)
    assert b.printer_object()['state'] == 'preparing'
    assert b.printer.started == [f'sample_part-{delivery}.gcode.3mf']


# --- the two halves agree where they cannot import each other --------------------------

def test_the_pairing_code_alphabet_is_the_same_on_both_sides():
    assert connector_main.ALPHABET == relay_module.ALPHABET
    assert connector_main.CODE_LENGTH == relay_module.CODE_LENGTH


def test_a_code_the_connector_mints_is_one_the_relay_accepts_unchanged():
    for _ in range(200):
        code = connector_main.generate_pairing_code()
        assert relay_module.normalize_code(code) == code
        assert relay_module.normalize_code(connector_main.format_pairing_code(code)) == code


def test_a_job_id_the_relay_mints_is_one_the_connector_strips_again():
    for _ in range(200):
        job_id = relay_module.new_job_id()
        name = connector_printer.suffixed_name('sample_part.gcode.3mf', job_id)
        assert connector_printer.strip_job_suffix(name) == 'sample_part.gcode.3mf'
        assert relay_module.strip_job_suffix(name) == 'sample_part.gcode.3mf'


def test_the_connectors_snapshot_is_what_the_relay_reads():
    snapshot = connector_printer.map_status(connector_fakes.H2S['paused'])
    relay = relay_module.PrinterRelay(clock=relay_fakes.FakeClock(), key=str)
    relay.note_connector(CONNECTOR)
    relay.store_status(CONNECTOR, snapshot)
    ok, reason, _ = relay.claim_job(CONNECTOR, job_id='j1', download_path='/d',
                                    filename='f', group_number=None)
    # A print this relay did not send: the printer's own name for it is not shown.
    assert (ok, reason) == (False, 'Paused')


# --- the pieces of the together run ------------------------------------------------------

def test_the_in_process_response_reads_like_a_requests_response(tmp_path, bench):
    response = bench.session.get(f'{BASE}/printer/no-such-route?x=1', headers={})
    assert bench.session.calls[-1] == ('GET', '/printer/no-such-route?x=1')
    assert response.json() == {'error': 'not found'}
    with response as same:
        assert same is response
    assert response.closed is True


def test_the_in_process_response_chunks_and_refuses_non_json(tmp_path):
    class Raw:
        status_code = 200
        headers = {}

        def get_data(self):
            return b'abcde'

        def close(self):
            pass

    response = InProcessResponse(Raw())
    assert list(response.iter_content(chunk_size=2)) == [b'ab', b'cd', b'e']
    with pytest.raises(ValueError):
        response.json()


def test_the_stand_in_refuses_to_start_a_file_it_was_not_sent():
    printer = StandInPrinter()
    assert printer.start('missing.gcode.3mf') is False
    assert printer.snapshot()['state'] == 'idle'


def test_the_stand_in_answers_a_delete_with_the_connectors_outcomes():
    printer = StandInPrinter()
    assert printer.delete('missing.gcode.3mf') == (connector_printer.NOT_ON_PRINTER,
                                                   '550 No such file.')
    printer.received['p.gcode.3mf'] = b'x'
    assert printer.delete('p.gcode.3mf') == (connector_printer.REMOVED, '250 Deleted.')
    assert printer.deleted == ['missing.gcode.3mf', 'p.gcode.3mf']


def test_describe_names_each_part_of_an_answer():
    describe = together_main.describe
    assert describe({'code': 'delivery.rate_limited'}) == \
        'delivery refused: delivery.rate_limited'
    assert describe({'progress': {'job': 'j1', 'state': 'failed', 'stage': 'uploading',
                                  'error': {'code': 'delivery.upload_failed'}}}) == \
        'delivery j1 failed, uploading [delivery.upload_failed]'
    assert describe({'progress': {'job': 'j1', 'state': 'running', 'stage': 'printing',
                                  'percent': 38}}) == 'delivery j1 running, printing 38%'
    printer = together_main.describe_printer
    assert printer({'code': 'delivery.rate_limited'}) == \
        'printer refused: delivery.rate_limited'
    assert printer({'printer': {'state': 'no_printer', 'name': None, 'current': None}}) == \
        'printer no_printer'
    assert printer({'printer': {'state': 'printing', 'name': 'Shop H2S',
                                'current': {'delivery': 'j1', 'percent': 38}}}) == \
        'printer printing, Shop H2S, delivery j1 at 38%'


def test_the_runs_clock_is_the_front_servers_and_never_sleeps():
    clock = together_main.RunClock(lambda: 12.5)
    assert clock.now() == together_main.EPOCH + 12.5
    clock.wake()
    with pytest.raises(RuntimeError, match='nothing of the relay'):
        clock.sleep(1, None)


def test_the_runs_log_leaves_out_the_pages_own_asking():
    said = []
    log = together_main.relay_log(lambda who, text: said.append((who, text)))
    log('relay', 'printer', {'status': 200, 'state': 'free'})
    log('relay', 'printer', {'status': 429, 'state': None})
    log('connector', 'computer_slept', {'slept_s': 40})
    assert said == [('relay', 'printer status=429'), ('connector', 'computer_slept slept_s=40')]


def in_turns():
    """The together run's threads on one fake clock that moves only when every one of them
    waits on it (connector_fakes.ThreadClock): no wall-clock time passes in the run."""
    return connector_fakes.ThreadClock(now=0.0, in_turns=True)


@pytest.mark.threads
def test_the_together_run_in_process():
    out = io.StringIO()
    clock = in_turns()
    assert together_main.run(in_process=True, out=out, clock=clock) == 0, out.getvalue()
    assert 'PASS' in out.getvalue() and 'ended done' in out.getvalue()
    assert clock() > 6                           # the second offer, 6 s on, took fake time
    assert clock.waiting() == 0                  # ... and every thread has left it


@pytest.mark.threads
def test_the_together_run_over_loopback_on_an_ephemeral_port():
    out = io.StringIO()
    assert together_main.run(in_process=False, out=out, clock=in_turns()) == 0, out.getvalue()
    text = out.getvalue()
    assert 'listening at http://127.0.0.1:' in text
    assert '/printer/download/' not in text      # no download secret in the output


@pytest.mark.threads
def test_the_together_run_says_so_when_no_end_comes_in_time():
    """A printer that takes the start and never shows the print: the connector holds the
    printer for its settle time, so no end comes; the run gives up at its deadline, on
    the fake clock, and exits 1."""
    class NeverShows(StandInPrinter):
        def start(self, remote_name):
            self.started.append(remote_name)
            return True

    out = io.StringIO()
    clock = in_turns()
    status = together_main.run(in_process=True, out=out, clock=clock, timeout=3,
                               printer=NeverShows())
    assert status == 1, out.getvalue()
    assert 'no end within 3s' in out.getvalue()
    assert clock() >= 3 * 20                     # the deadline: 3 s at twenty times speed


@pytest.mark.threads
def test_a_job_thread_busy_on_the_printer_holds_the_run_still():
    """In turns, the page, the connector's loop and its job thread each take part in the
    clock. While the job thread is busy in an upload (here: held on an event the test
    controls), the page and the connector's loop both wait on the clock and it must not move;
    a party that did not take part would let it jump to the run's deadline. When the run
    ends, every party has left."""
    import threading

    entered, release = threading.Event(), threading.Event()

    class HeldUpload(StandInPrinter):
        def upload(self, *args, **kwargs):
            entered.set()
            assert release.wait(connector_fakes.THREAD_CLOCK_CEILING), 'never released'  # ceiling
            return super().upload(*args, **kwargs)

    clock = in_turns()
    out = io.StringIO()
    result = {}

    def runs():
        result['status'] = together_main.run(in_process=True, out=out, clock=clock,
                                             printer=HeldUpload())

    runner = threading.Thread(target=runs, daemon=True)
    runner.start()
    try:
        assert entered.wait(connector_fakes.THREAD_CLOCK_CEILING), out.getvalue()   # ceiling
        held_at = clock()
        clock.wait_for_waiters(2)                # the page and the connector's loop wait ...
        assert clock.taking_part() == 3, out.getvalue()
        assert clock() == held_at, out.getvalue()     # ... and time stands still
        assert 'no end within' not in out.getvalue()
    finally:
        release.set()
        runner.join(connector_fakes.THREAD_CLOCK_CEILING)                           # ceiling
    assert not runner.is_alive()
    assert result['status'] == 0, out.getvalue()
    assert clock.taking_part() == 0              # every party left when it ended


@pytest.mark.threads
def test_the_loopback_server_stops_at_once_when_woken():
    """`Serving.stop()` wakes the server's wait for a connection with one of its own; were
    it not woken, the stop would reach its ceiling and fail."""
    from werkzeug.serving import make_server

    def app(environ, start_response):
        start_response('204 No Content', [])
        return [b'']

    server = make_server('127.0.0.1', 0, app)
    try:
        serving = together_main.Serving(server)
        serving.stop()
        assert not serving._thread.is_alive()
    finally:
        server.server_close()


def test_a_server_that_does_not_stop_fails_the_stop_at_its_ceiling():
    """No socket: a server held in `handle_request`, and a stop whose wake reaches nothing.
    The stop fails at its ceiling, never returns as if the server had stopped."""
    import threading

    held = threading.Event()

    class Held:
        server_address = ('127.0.0.1', 0)

        def handle_request(self):
            held.wait(connector_fakes.THREAD_CLOCK_CEILING)                # a ceiling

    class NoWake(together_main.Serving):
        def _wake(self):
            pass

    serving = NoWake(Held(), ceiling=0)
    try:
        with pytest.raises(RuntimeError, match='the relay server did not stop within 0 s'):
            serving.stop()
    finally:
        held.set()
        serving._thread.join(connector_fakes.THREAD_CLOCK_CEILING)        # a ceiling
    assert not serving._thread.is_alive()


def test_a_thread_of_the_run_that_does_not_stop_fails_at_its_ceiling():
    import threading

    held = threading.Event()
    thread = threading.Thread(target=held.wait, args=(connector_fakes.THREAD_CLOCK_CEILING,))
    thread.start()
    try:
        with pytest.raises(RuntimeError, match="the connector's loop did not stop within 0 s"):
            together_main.joined(thread, "the connector's loop", ceiling=0)
    finally:
        held.set()
        thread.join(connector_fakes.THREAD_CLOCK_CEILING)                 # a ceiling
    together_main.joined(thread, 'an ended thread', ceiling=0)          # ended: no failure


class RecordingEvent:
    def __init__(self):
        self.waited = []
        self.flag = False

    def wait(self, seconds=None):
        self.waited.append(seconds)
        return self.flag

    def set(self):
        self.flag = True

    def is_set(self):
        return self.flag


def test_real_time_runs_the_connectors_clock_faster_than_the_wall_clock():
    """`make together` by hand, the one clock of the run that is not fake: checked here
    against stand-ins of the wall clock and of its events, never waited on."""
    seconds = iter([10.0, 10.5])
    made = []
    clock = together_main.RealTime(speed=20, monotonic=lambda: next(seconds),
                                   make_event=lambda: made.append(RecordingEvent()) or made[-1])
    assert (clock(), clock()) == (200.0, 210.0)
    stop = clock.event()
    assert stop.wait(5) is False
    assert stop.wait(None) is False
    stop.set()
    assert stop.is_set() and stop.wait(1) is True
    clock.sleep(2)
    assert [m.waited for m in made] == [[0.25, None, 0.05], [0.1]]   # at speed 20
    clock.join()                                 # nothing to take part in by hand
    clock.leave()
