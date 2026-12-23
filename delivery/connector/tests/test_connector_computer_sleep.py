"""The computer sleeps while the connector runs (real_time.py): the yes of the start gate, the
printer's report, a print stop and what is known of a start are as old as they really are,
whichever of the computer's clocks went on in the sleep. Each test moves the clocks itself."""

import os
import shutil
import tempfile
import types

import pytest

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import real_time
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.real_time import RealTime

from connector_fakes import (
    IDLE, JOB, SUFFIXED, FakeBambuPrinter, FakeClock, FakePrinter, running,
)
from test_connector_print_stop import StoppingRelay

HOURS = 3 * 3600.0
#: Which clocks go on in a sleep: the connector's own, the system's that counts sleep, the wall.
SLEEPS = {
    'Linux and macOS': (False, True, True),
    'Windows': (True, True, True),
    'only the wall clock tells': (False, False, True),
    'the wall clock was put back meanwhile': (False, True, False),
}


class Computer:
    """A computer's three clocks. `clock` is the connector's own, moved as every FakeClock is;
    the other two go with it and further by what a sleep or a correction adds."""

    def __init__(self):
        self.clock = FakeClock()
        self.counting_ahead = 0.0
        self.wall_ahead = 1_789_300_000.0
        self.real_time = RealTime(self.clock, lambda: self.clock() + self.wall_ahead,
                                  lambda: self.clock() + self.counting_ahead)

    def sleeps(self, seconds, how):
        own, counting, wall = SLEEPS[how]
        if own:
            self.clock.advance(seconds)
            return
        self.counting_ahead += seconds if counting else 0.0
        self.wall_ahead += seconds if wall else -seconds


class Printer(FakePrinter):
    """A printer whose last report was heard at `heard`, and is as old as the link says."""

    def __init__(self, computer):
        super().__init__(starts_running=True)
        self.computer = computer
        self.after_look = None
        self.speaks()

    def speaks(self, snapshot=None):
        if snapshot is not None:
            self.set(snapshot)
        self.heard = self.computer.real_time.now()

    def snapshot(self):
        age = int(self.computer.real_time.since(self.heard))
        seen = dict(super().snapshot(), report_age_s=age)
        if self.after_look is not None:
            self.after_look()
        return seen


class World:
    def __init__(self, folder):
        self.computer = Computer()
        self.relay = StoppingRelay()
        self.printer = Printer(self.computer)
        self.logged = []
        self.asleep = None                  # called at each of the connector's waits
        config = ConnectorConfig(backend_url='https://example.test', printer_ip='10.0.0.42',
                                 printer_serial='01P00A', access_code='12345678',
                                 pairing_code='', token='signed',
                                 path=os.path.join(folder, 'config.toml'))
        self.loop = rl.RunLoop(
            config, self.relay, self.printer, clock=self.computer.clock, sleep=self.wait,
            log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
            executor=rl.InlineExecutor(), download_dir=folder, rand=lambda: 0.0,
            instance='connector-test', save_token=lambda token, path: None,
            start_record_path=os.path.join(folder, 'start.json'),
            real_time=self.computer.real_time)
        self.run = self.loop.runs[0]

    def wait(self, seconds):
        self.computer.clock.sleep(seconds)
        if self.asleep is not None:
            self.asleep()

    def at_the_gate(self, happens):
        """`happens` once the gate has said yes, before the connector goes on."""
        ask = self.relay.start_gate

        def gate(job_id, instance):
            answer = ask(job_id, instance)
            happens()
            return answer

        self.relay.start_gate = gate

    def send(self, job=JOB):
        self.run.handle_job(dict(job))


@pytest.fixture
def world():
    folder = tempfile.mkdtemp()
    yield World(folder)
    shutil.rmtree(folder, ignore_errors=True)


def not_started(world):
    assert world.printer.starts == []
    assert world.relay.ack_codes == ['delivery.printer_unreachable_at_start']
    assert world.printer.deleted == [SUFFIXED]
    assert world.run.hold is None
    assert not os.path.exists(world.run.start_record_path)


@pytest.mark.parametrize('how', SLEEPS)
def test_a_sleep_with_the_gates_yes_in_hand_starts_nothing(world, how):
    world.at_the_gate(lambda: world.computer.sleeps(HOURS, how))
    world.send()
    not_started(world)


@pytest.mark.parametrize('how', SLEEPS)
def test_an_old_yes_starts_nothing_on_a_new_report(world, how):
    def slept():
        world.computer.sleeps(HOURS, how)
        world.printer.speaks()

    world.at_the_gate(slept)
    world.send()
    not_started(world)


@pytest.mark.parametrize('how', SLEEPS)
def test_a_sleep_between_the_look_and_the_command_starts_nothing(world, how):
    def after_look():
        world.printer.after_look = None
        world.computer.sleeps(30.0, how)            # the yes is still good, the report is not

    world.at_the_gate(lambda: setattr(world.printer, 'after_look', after_look))
    world.send()
    not_started(world)


@pytest.mark.parametrize('step', [4.0, -4.0, -HOURS])
def test_a_wall_clock_corrected_or_put_back_ends_no_healthy_job(world, step):
    def corrected():
        world.computer.clock.advance(12.0)          # the report is nearly too old
        world.computer.wall_ahead += step

    world.at_the_gate(corrected)
    world.send()
    assert world.printer.starts == [SUFFIXED]
    assert world.relay.acks[0][1] is True


@pytest.mark.parametrize('when', ['in the command', 'in the wait'])
@pytest.mark.parametrize('how', SLEEPS)
def test_a_print_that_ended_while_the_computer_slept_is_found(world, how, when):
    """The printer showed an earlier print finished before the start, and ours finished after
    the sleep: its main state never changed for the connector."""
    world.printer.starts_running = False
    world.printer.speaks(dict(IDLE, state=pr.FINISHED, file='an_earlier_print'))

    def sleeps():
        world.computer.sleeps(HOURS, how)
        world.printer.speaks(dict(IDLE, state=pr.FINISHED, file=SUFFIXED))

    def wait():
        if when == 'in the wait' and world.printer._snapshot['file'] != SUFFIXED:
            sleeps()
        world.printer.speaks()

    start = world.printer.start
    if when == 'in the command':
        world.printer.start = lambda name: (start(name), sleeps())[0]
    world.asleep = wait
    world.send()
    assert world.printer.starts == [SUFFIXED]
    assert 'delivery.start_timeout' not in world.relay.ack_codes
    assert world.run.hold is None


@pytest.mark.parametrize('how', SLEEPS)
def test_a_print_stop_answered_before_a_sleep_stops_nothing_after_it(world, how):
    world.printer.speaks(running(SUFFIXED))
    world.loop.tick()
    stop = {'id': 's' + '4' * 16, 'watch': world.run.sighting.current.id, 'job': JOB['id']}
    world.computer.sleeps(HOURS, how)
    world.run._on_print_stop(stop)                  # before the loop looked again
    world.printer.speaks()                          # a print of that name goes: which one?
    world.loop.tick()
    world.run._on_print_stop(stop)
    assert world.printer.stops == 0


def test_a_print_stop_is_sent_over_a_corrected_wall_clock(world):
    world.printer.speaks(running(SUFFIXED))
    world.loop.tick()
    stop = {'id': 's' + '4' * 16, 'watch': world.run.sighting.current.id, 'job': JOB['id']}
    world.computer.wall_ahead -= HOURS
    world.run._on_print_stop(stop)
    assert world.printer.stops == 1


@pytest.mark.parametrize('how', SLEEPS)
def test_the_links_report_is_as_old_as_the_sleep(how):
    computer = Computer()
    link = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=FakeBambuPrinter,
                          clock=computer.clock, sleep=computer.clock.sleep,
                          real_time=computer.real_time)
    link.connect()
    link._printer.report = {'gcode_state': 'IDLE'}
    link.snapshot()
    computer.sleeps(HOURS, how)
    assert link.snapshot()['report_age_s'] == HOURS


@pytest.mark.parametrize('fault', ['note', 'telling'])
def test_a_fault_after_the_command_leaves_the_printer_held(world, monkeypatch, fault):
    """The command went and the connector failed on something else before it held the
    printer: the next delivery job must not start over that print."""
    def fails(*args, **kwargs):
        raise ValueError('not an error of the disk')

    if fault == 'note':
        save = rl.start_record.save
        monkeypatch.setattr(rl.start_record, 'save',
                            lambda path, **kw: (fails() if kw['phase'] == rl.start_record.SENT
                                                else save(path, **kw)))
    else:
        world.printer.start_error = RuntimeError('the message did not leave')
        monkeypatch.setattr(world.run.telling, 'note_error', fails)
    try:
        world.send()
    except ValueError:
        pass                                # the planted fault, again while it is reported
    assert world.printer.starts == [SUFFIXED]
    assert world.run.hold is not None and world.run.hold.job_id == JOB['id']


def test_the_clock_that_counts_a_sleep_is_the_systems_own(monkeypatch):
    clocks = types.SimpleNamespace(CLOCK_MONOTONIC='monotonic', CLOCK_BOOTTIME='boottime',
                                   clock_gettime=lambda which: which)
    monkeypatch.setattr(real_time, 'time', clocks)
    read = {}
    for system in ('linux', 'darwin', 'win32'):
        monkeypatch.setattr(real_time, 'sys', types.SimpleNamespace(platform=system))
        clock = real_time.counts_sleep()
        read[system] = clock and clock()
    assert read == {'linux': 'boottime', 'darwin': 'monotonic', 'win32': None}
