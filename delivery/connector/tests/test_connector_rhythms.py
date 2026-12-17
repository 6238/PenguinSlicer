"""Phase 5's item 7 on the connector's side: the rhythms of the sync with a relay that holds.

- idle: one held sync at a time, on a runner of its own, and the next one at once when it
  is answered;
- a change of the printer's state during a held sync: a further sync at once, unheld;
- taking a delivery job: a sync each second, so a cancel reaches the job within one;
- printing: a sync every ten seconds;
- a relay stopping for a deploy: a random wait of up to ten seconds before the next sync;
- a relay that does not say it holds (the older relay): the rhythm as built.

The held sync's runner is a stand-in that keeps what it was given until the test answers
it, so every order of events is written down on one thread with the fake clock."""

import random
import threading

import pytest

from penguin_delivery_connector import printer as printer_module
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient, RelayError, TokenRejected
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop

from connector_fakes import FakeClock, FakePrinter, FakeRelay, StepExecutor, running


class HoldingRelay(FakeRelay):
    """A relay that says it holds: `sync_answer` gives `holds` true. A held sync is posted
    on the loop's runner, so the relay's side of it is simply its answer; `answers` queues
    the answer of each sync (a job, `stopping`), in order."""

    def __init__(self, token='signed'):
        super().__init__(token=token)
        self.holds = []                 # one per sync: whether it asked to be held
        self.answers = []
        self.cancel_job = None
        self.says_holds = True          # False: answers like the older relay, with no `holds`

    def sync_answer(self, body, job_progress=None, *, hold=False):
        """The sync body's one printer is what `syncs` records; a job queued as `job` is
        answered in `jobs` (contracts/connector-relay.md, To be built)."""
        self.holds.append(hold)
        entry = (body.get('printers') or [{}])[0]
        job = self.sync(entry, entry.get('job_progress'))
        answer = {'job': job, 'stopping': False}
        if self.says_holds:
            answer['holds'] = True
        if self.answers:
            answer.update(self.answers.pop(0))
        if self.cancel_job is not None and answer['job'] is None:
            answer['job'] = dict(self.cancel_job, cancel=True)
        job = answer.pop('job')
        answer['jobs'] = [job] if job else []
        return answer


class HeldRunner:
    """The held sync's runner: keeps each held sync until the test answers it."""

    def __init__(self):
        self.pending = []

    def submit(self, fn):
        self.pending.append(fn)

    def answer(self):
        self.pending.pop(0)()


JOB = {'id': 'j00000001', 'download_path': '/printer/download/j00000001/' + 'a' * 32,
       'filename': 'Bracket.gcode.3mf', 'created_at': 0, 'size': 9, 'sha256': None}


def make_loop(tmp_path, relay, printer=None, *, runner=None, executor=None, rand=None,
              **settings):
    clock = FakeClock()
    loop = RunLoop(ConnectorConfig(backend_url='https://relay.test', token='signed'), relay,
                   printer or FakePrinter(), clock=clock, sleep=clock.sleep,
                   log=lambda *a: None, executor=executor or InlineExecutor(),
                   download_dir=str(tmp_path), rand=rand or (lambda: 0.0),
                   held_executor=runner, **settings)
    return loop, clock


def ticks(loop, clock, seconds):
    for _ in range(int(seconds)):
        clock.advance(1)
        loop.tick()


@pytest.fixture
def relay():
    return HoldingRelay()


@pytest.fixture
def runner():
    return HeldRunner()


# -- idle: the held sync --------------------------------------------------------------------

def test_an_idle_connector_holds_one_sync_at_a_time_and_the_next_at_once(tmp_path, relay, runner):
    loop, clock = make_loop(tmp_path, relay, runner=runner)
    loop.tick()                                   # the first sync: the relay says it holds
    assert relay.holds == [False]
    loop.tick()
    assert len(runner.pending) == 1               # the held sync, on its runner
    ticks(loop, clock, 54)                        # held: nothing more is posted
    assert len(runner.pending) == 1 and relay.holds == [False]
    runner.answer()                               # answered after its 55 s, with nothing
    assert relay.holds == [False, True]
    loop.tick()                                   # and again at once
    assert len(runner.pending) == 1
    runner.answer()
    assert relay.holds == [False, True, True]


def test_a_held_sync_answered_with_a_job_starts_it(tmp_path, relay, runner):
    jobs = StepExecutor()
    loop, clock = make_loop(tmp_path, relay, runner=runner, executor=jobs)
    loop.tick()
    loop.tick()
    relay.sync_job = dict(JOB)                    # a send during the held sync
    runner.answer()
    assert loop.running_job_id == JOB['id'] and len(jobs.pending) == 1


def test_a_state_change_during_a_held_sync_posts_a_further_sync_at_once(tmp_path, relay,
                                                                        runner):
    printer = FakePrinter()
    loop, clock = make_loop(tmp_path, relay, printer, runner=runner)
    loop.tick()
    loop.tick()
    assert len(runner.pending) == 1
    printer.set(running('Bracket.gcode.3mf'))     # started at the printer's screen
    clock.advance(1)
    loop.tick()
    assert relay.holds == [False, False]          # a further sync, not held
    assert relay.syncs[-1]['state'] == printer_module.RUNNING
    assert len(runner.pending) == 1               # the held one is still out


@pytest.mark.parametrize('state', [printer_module.UNREACHABLE, printer_module.ERROR,
                                   printer_module.FINISHED])
def test_a_change_that_is_not_a_print_during_a_held_sync_is_posted_at_once(
        tmp_path, relay, runner, state):
    """Idle to unreachable, error or finished is reported at once, whatever else is going
    on, though a held sync is out and the new state is not a print."""
    printer = FakePrinter()
    loop, clock = make_loop(tmp_path, relay, printer, runner=runner)
    loop.tick()
    loop.tick()
    assert len(runner.pending) == 1
    printer.set(dict(printer.snapshot(), state=state))
    clock.advance(1)
    loop.tick()
    assert relay.holds == [False, False]          # a further sync, not held
    assert relay.syncs[-1]['state'] == state
    assert len(runner.pending) == 1
    ticks(loop, clock, 30)                        # and only once: the state holds still
    assert relay.holds == [False, False]


def test_a_token_rejected_on_both_threads_makes_one_new_code(tmp_path, relay, runner):
    """The loop's own sync and the held sync, both posted with the old token, are both
    refused: only the first makes a new pairing code, and the code it showed stays."""
    printer = FakePrinter()
    loop, clock = make_loop(tmp_path, relay, printer, runner=runner)
    codes = iter(['NEWC0DE1', 'NEWC0DE2'])
    loop.new_code = lambda: next(codes)
    loop.save_token = lambda token, path: None    # no config file in this test
    loop.tick()
    loop.tick()
    assert len(runner.pending) == 1               # the held sync, sent with the old token
    relay.sync_error = TokenRejected('repair')
    printer.set(dict(printer.snapshot(), state=printer_module.UNREACHABLE))
    clock.advance(1)
    loop.tick()                                   # the loop's own sync is refused
    assert loop.config.pairing_code == 'NEWC0DE1' and not relay.token
    relay.sync_error = TokenRejected('repair')
    runner.answer()                               # and then the held one
    assert loop.config.pairing_code == 'NEWC0DE1'


def test_a_refused_token_has_its_new_code_before_the_token_is_blanked(tmp_path, relay):
    """The loop on another thread never finds no token and no code: when the blank token
    is saved, the new code is already the one offered."""
    loop, clock = make_loop(tmp_path, relay)
    loop.new_code = lambda: 'NEWC0DE1'
    code_when_blanked = []
    loop.save_token = lambda token, path: code_when_blanked.append(loop.config.pairing_code)
    relay.sync_error = TokenRejected('repair')
    loop.tick()
    assert code_when_blanked == ['NEWC0DE1'] and not relay.token


class RepairedDuringTheWait(HoldingRelay):
    """A held sync posted with the old token is refused only after the user has paired
    again: the new token arrived while the refusal was on its way."""

    def sync_answer(self, snapshot, job_progress=None, *, hold=False):
        if hold:
            self.token = 'fresh'                  # the new pairing's token, collected meanwhile
            raise TokenRejected('repair')
        return super().sync_answer(snapshot, job_progress, hold=hold)


def test_a_refusal_of_the_old_token_keeps_the_new_one(tmp_path, runner):
    relay = RepairedDuringTheWait()
    loop, clock = make_loop(tmp_path, relay, runner=runner)
    loop.new_code = lambda: 'NEWC0DE1'
    loop.save_token = lambda token, path: None
    loop.tick()
    loop.tick()
    assert len(runner.pending) == 1               # the held sync, sent with the old token
    runner.answer()                               # refused, after the new token arrived
    assert relay.token == 'fresh'
    assert loop.config.pairing_code != 'NEWC0DE1'


def test_without_a_runner_an_idle_connector_syncs_every_five_seconds(tmp_path, relay):
    loop, clock = make_loop(tmp_path, relay)
    loop.tick()
    ticks(loop, clock, 20)
    assert relay.holds == [False] * 5
    assert len(relay.syncs) == 5


def test_a_relay_that_does_not_say_it_holds_gets_the_rhythm_as_built(tmp_path, runner):
    relay = FakeRelay(token='signed')             # no `sync_answer`: the older relay
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('a.gcode.3mf')),
                            runner=runner)
    loop.tick()
    ticks(loop, clock, 20)
    assert runner.pending == []
    assert len(relay.syncs) == 5                  # every 5 s, printing or not


def test_a_relay_that_stops_saying_it_holds_gets_the_rhythm_as_built_again(tmp_path, relay,
                                                                          runner):
    """A relay that held is replaced by one that does not (a deploy rolled back): from its
    first answer without `holds`, the connector syncs every 5 s and never asks to be held."""
    loop, clock = make_loop(tmp_path, relay, runner=runner)
    loop.tick()                                   # the relay says it holds
    loop.tick()
    assert len(runner.pending) == 1               # so the next sync is held
    relay.says_holds = False                      # the older relay answers it
    runner.answer()
    assert relay.holds == [False, True]
    before = len(relay.syncs)
    ticks(loop, clock, 20)
    assert runner.pending == []                   # no held sync any more
    assert relay.holds[2:] == [False] * 4         # every 5 s, none asking to be held
    assert len(relay.syncs) - before == 4


# -- taking a delivery job and printing ---------------------------------------------------

def test_while_taking_a_delivery_job_the_connector_syncs_each_second(tmp_path, relay, runner):
    jobs = StepExecutor()                         # the job thread still running
    loop, clock = make_loop(tmp_path, relay, runner=runner, executor=jobs)
    relay.sync_job = dict(JOB)
    loop.tick()
    assert loop.running_job_id == JOB['id']
    before = len(relay.syncs)
    ticks(loop, clock, 10)
    assert len(relay.syncs) - before == 10
    assert not any(relay.holds[1:])
    assert runner.pending == []


def test_a_cancel_reaches_a_job_being_taken_within_a_second(tmp_path, relay, runner):
    jobs = StepExecutor()
    loop, clock = make_loop(tmp_path, relay, runner=runner, executor=jobs)
    relay.sync_job = dict(JOB)
    loop.tick()
    relay.cancel_job = JOB                        # the user cancels: every answer says so
    ticks(loop, clock, 1)
    assert JOB['id'] in loop.cancel_requested


def test_taking_a_delivery_job_outranks_printing_while_another_print_runs(tmp_path, relay,
                                                                          runner):
    """A delivery job waiting for a free printer while someone else's print runs (or held
    after its start, waiting for evidence) sees a printer that reads `running`: the
    connector still syncs each second, not every ten, so a cancel reaches it within one."""
    jobs = StepExecutor()                         # the job thread waits for a free printer
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('Other.gcode.3mf')),
                            runner=runner, executor=jobs)
    relay.sync_job = dict(JOB)
    loop.tick()
    assert loop.running_job_id == JOB['id']
    before = len(relay.syncs)
    ticks(loop, clock, 10)
    assert len(relay.syncs) - before == 10        # each second, though the printer prints
    assert runner.pending == []
    relay.cancel_job = JOB                        # the user cancels
    ticks(loop, clock, 1)
    assert JOB['id'] in loop.cancel_requested


def test_while_printing_the_connector_syncs_every_ten_seconds(tmp_path, relay, runner):
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('a.gcode.3mf')),
                            runner=runner)
    loop.tick()
    ticks(loop, clock, 9)
    assert len(relay.syncs) == 1                  # not at 9 s
    ticks(loop, clock, 1)
    assert len(relay.syncs) == 2                  # at 10 s
    ticks(loop, clock, 50)
    assert len(relay.syncs) == 7                  # six a minute
    assert runner.pending == [] and not any(relay.holds)


def test_the_printing_rhythm_given_to_the_loop_replaces_the_ten_seconds(tmp_path, relay, runner):
    # `run --sync-printing-seconds`: a setting for the joined suite, 10 s by default.
    assert rl.SYNC_PRINTING_SECONDS == 10.0
    assert make_loop(tmp_path, relay)[0].sync_printing_seconds == 10.0
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('a.gcode.3mf')),
                            runner=runner, sync_printing_seconds=2.0)
    loop.tick()
    ticks(loop, clock, 1)
    assert len(relay.syncs) == 1
    ticks(loop, clock, 1)
    assert len(relay.syncs) == 2


def test_the_taking_rhythm_given_to_the_loop_replaces_the_second(tmp_path, relay, runner):
    # `run --sync-taking-seconds`: a setting for the joined suite, 1 s by default.
    assert rl.SYNC_TAKING_SECONDS == 1.0
    assert make_loop(tmp_path, relay)[0].sync_taking_seconds == 1.0
    jobs = StepExecutor()                         # the job thread waits for a free printer
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('Other.gcode.3mf')),
                            runner=runner, executor=jobs, sync_taking_seconds=0.25)
    relay.sync_job = dict(JOB)
    loop.tick()
    assert loop.running_job_id == JOB['id']
    before = len(relay.syncs)
    clock.advance(0.2)
    loop.tick()
    assert len(relay.syncs) == before             # not before its quarter of a second
    clock.advance(0.05)
    loop.tick()
    assert len(relay.syncs) == before + 1


def test_the_tick_given_to_the_loop_is_its_sleep_between_two_looks(tmp_path, relay):
    # `run --tick-seconds`: a setting for the joined suite, 1 s by default. The loop sleeps
    # it between two ticks, and a job's wait is cut into pieces no longer than it.
    assert rl.TICK_SECONDS == 1.0
    assert make_loop(tmp_path, relay)[0].tick_seconds == 1.0
    loop, clock = make_loop(tmp_path, relay, tick_seconds=0.05)
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 2:
            loop.stop()

    loop.sleep = sleep
    loop.tick = lambda: None
    loop.run_forever()
    assert slept == [0.05, 0.05]
    slept.clear()
    loop.stopping.clear()
    loop.sleep = lambda seconds: (slept.append(seconds), clock.advance(seconds))
    assert loop._wait(JOB['id'], 0.12) is False
    assert slept == pytest.approx([0.05, 0.05, 0.02])


def test_a_paused_print_is_synced_every_ten_seconds_too(tmp_path, relay, runner):
    snapshot = dict(running('a.gcode.3mf'), state=printer_module.PAUSED)
    loop, clock = make_loop(tmp_path, relay, FakePrinter(snapshot), runner=runner)
    loop.tick()
    ticks(loop, clock, 30)
    assert len(relay.syncs) == 4 and runner.pending == []


# -- after a restart of the front server ----------------------------------------------------

def test_a_relay_stopping_makes_the_connector_wait_a_random_time_before_its_next_sync(
        tmp_path, relay, runner):
    loop, clock = make_loop(tmp_path, relay, runner=runner, rand=lambda: 0.5)
    loop.tick()
    loop.tick()
    relay.answers.append({'stopping': True})      # the held sync closed by a deploy
    runner.answer()
    count = len(relay.syncs)
    ticks(loop, clock, 4)
    assert len(relay.syncs) == count and runner.pending == []
    ticks(loop, clock, 1)                         # 0.5 of the 10 s
    assert len(runner.pending) == 1


def test_a_state_change_during_the_random_wait_is_synced_at_once(tmp_path, relay, runner):
    """The table's rule: a change of the printer's state is synced at once, whatever else
    is going on, the random wait after a deploy included. The wait then ends."""
    printer = FakePrinter()
    loop, clock = make_loop(tmp_path, relay, printer, runner=runner, rand=lambda: 0.9)
    loop.tick()
    relay.answers.append({'stopping': True})
    loop.tick()
    runner.answer()
    count = len(relay.syncs)
    ticks(loop, clock, 2)
    assert len(relay.syncs) == count            # nothing changed: the wait holds
    printer.set(running('a.gcode.3mf'))
    loop.tick()                                 # 2 s into a wait of 9 s
    assert len(relay.syncs) == count + 1
    assert relay.syncs[-1]['state'] == printer_module.RUNNING
    assert loop.quiet_until is None


def test_the_end_of_the_random_wait_posts_a_sync_at_once_whatever_the_rhythm(
        tmp_path, relay, runner):
    """A printing connector told the relay is stopping syncs when its random wait ends (2 s
    here), not 10 s after the sync that was answered `stopping`."""
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('a.gcode.3mf')),
                            runner=runner, rand=lambda: 0.2)
    relay.answers.append({'stopping': True})
    loop.tick()
    ticks(loop, clock, 1)
    assert len(relay.syncs) == 1
    ticks(loop, clock, 1)
    assert len(relay.syncs) == 2


@pytest.mark.parametrize('value, quiet', [(7.5, 10), (-3.0, 0)])
def test_the_random_wait_is_kept_within_ten_seconds_whatever_the_source_gives(
        tmp_path, relay, runner, value, quiet):
    """The random source is injected: a value outside [0, 1) is clamped, so the wait is
    never longer than 10 s and never negative."""
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('a.gcode.3mf')),
                            runner=runner, rand=lambda: value)
    relay.answers.append({'stopping': True})
    loop.tick()
    assert loop.quiet_until == clock() + quiet


def test_the_longest_random_wait_given_to_the_loop_replaces_the_ten_seconds(tmp_path, relay,
                                                                            runner):
    # `run --restart-jitter-seconds`: a setting for the joined suite, 10 s by default.
    assert rl.RESTART_JITTER_SECONDS == 10.0
    assert make_loop(tmp_path, relay)[0].restart_jitter_seconds == 10.0
    loop, clock = make_loop(tmp_path, relay, FakePrinter(running('a.gcode.3mf')),
                            runner=runner, rand=lambda: 0.5, restart_jitter_seconds=0.2)
    relay.answers.append({'stopping': True})
    loop.tick()
    assert loop.quiet_until == clock() + 0.1


def test_many_connectors_whose_held_syncs_close_together_do_not_all_sync_at_once(tmp_path):
    source = random.Random(6238)
    first_sync_after = []
    for number in range(20):
        relay, runner = HoldingRelay(), HeldRunner()
        loop, clock = make_loop(tmp_path / str(number), relay, runner=runner,
                                rand=source.random)
        loop.tick()
        loop.tick()
        relay.answers.append({'stopping': True})
        runner.answer()
        closed_at = clock()
        while not runner.pending:
            clock.advance(0.25)
            loop.tick()
        first_sync_after.append(clock() - closed_at)
    assert all(0 <= after <= rl.RESTART_JITTER_SECONDS + 0.25 for after in first_sync_after)
    assert len(set(first_sync_after)) >= 15       # spread over the ten seconds
    assert max(first_sync_after) - min(first_sync_after) >= 5


# -- what it costs --------------------------------------------------------------------------

def test_an_idle_connector_makes_about_one_request_a_minute_over_an_hour(tmp_path, relay, runner):
    loop, clock = make_loop(tmp_path, relay, runner=runner)
    loop.tick()
    held_since = None
    for _ in range(3600):
        clock.advance(1)
        loop.tick()
        if runner.pending and held_since is None:
            held_since = clock()
        if runner.pending and clock() - held_since >= 55:
            runner.answer()                       # the relay's 55 s are over
            held_since = None
    assert 60 <= len(relay.syncs) <= 70


def test_a_held_sync_that_fails_backs_off_like_any_sync(tmp_path, relay, runner):
    loop, clock = make_loop(tmp_path, relay, runner=runner)
    loop.tick()
    loop.tick()
    relay.sync_error = RelayError('the relay closed the connection before answering')
    runner.answer()
    assert loop.last_error_kind == 'network'
    count = len(relay.syncs)
    clock.advance(0.89)
    loop.tick()
    assert len(relay.syncs) == count and runner.pending == []
    clock.advance(0.01)                           # the first wait, 1 s, a tenth off at rand 0
    loop.tick()
    assert len(runner.pending) == 1


def test_the_held_thread_runs_each_held_sync_on_a_background_thread_of_its_own():
    ran, done = [], threading.Event()

    def held():
        thread = threading.current_thread()
        ran.append((thread.name, thread.daemon, thread is threading.main_thread()))
        done.set()

    rl.HeldThread().submit(held)
    assert done.wait(10), 'the held thread never ran'
    assert ran == [('held-sync', True, False)]


# -- the client -------------------------------------------------------------------------------

class Session:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return Response(self.payload)


class Response:
    status_code = 200
    headers = {'Content-Type': 'application/json'}

    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


def test_the_client_asks_to_be_held_and_waits_past_the_relays_55_seconds():
    session = Session({'jobs': [], 'holds': True, 'stopping': False})
    client = RelayClient('https://relay.test', token='t', session=session)
    answer = client.sync_answer({'state': 'idle'}, hold=True)
    assert (answer['jobs'], answer['holds'], answer['stopping']) == ([], True, False)
    _url, kwargs = session.calls[0]
    assert kwargs['json'] == {'state': 'idle', 'hold': True}
    assert kwargs['timeout'] >= 55 + 15
    client.sync_answer({'state': 'idle'})
    _url, kwargs = session.calls[1]
    assert 'hold' not in kwargs['json'] and kwargs['timeout'] == client.timeout


@pytest.mark.parametrize('payload, holds, stopping', [
    ({'job': None}, False, False),                # the older relay says neither
    ({'job': None, 'holds': 'yes', 'stopping': 1}, False, False),
    ({'job': None, 'holds': True, 'stopping': True}, True, True),
])
def test_the_client_reads_holds_and_stopping_only_when_true(payload, holds, stopping):
    client = RelayClient('https://relay.test', token='t', session=Session(payload))
    answer = client.sync_answer({'state': 'idle'})
    assert (answer['holds'], answer['stopping']) == (holds, stopping)
    assert client.sync({'state': 'idle'}) is None
