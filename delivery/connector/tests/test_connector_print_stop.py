"""The print stop, the connector's side (print_stop.py, print_sighting.py, run_loop.py): the
one stop message, sent once, only for the print the connector itself watches, and named to
the relay in every sync while the relay still gives that print stop.

Why this is the connector's and not the relay's: only the connector sees whether its watch of
the printer broke, so the rule that a stop never reaches a print it was not meant for must
hold from what the connector itself sees (the spec's three rules kept in the connector)."""

import os
import shutil
import tempfile
import threading
import unittest

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from penguin_delivery_connector import print_sighting as ps
from penguin_delivery_connector import print_stop
from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayError

from connector_fakes import IDLE, FakeClock, FakePrinter, FakeRelay, running

JOB_ID = 'j8f3a2c1'
OURS = f'sample_part-{JOB_ID}.gcode.3mf'
STOP_ID = 's' + '4' * 16
OTHER_STOP = 's' + '5' * 16


class StoppingRelay(FakeRelay):
    """A relay that lists `print_stop` and gives the print stop a test sets (`give`) in every
    sync answer; `fail_next` makes the next sync fail after its body was sent."""

    def __init__(self):
        super().__init__(token='signed')
        self.give = None
        self.fail_next = False
        self.bodies = []
        self.relays_abilities = frozenset({'print_stop', 'printer_messages', 'fault_codes'})

    def relay_can(self, ability):
        return ability in self.relays_abilities

    def sync_answer(self, body, progress=None, *, hold=False):
        """`bodies` keeps the one printer's entry of each sync body; the print stop given is
        answered in `print_stops`, naming no printer (the connector's only one)."""
        self.bodies.append(dict((body.get('printers') or [{}])[0]))
        if self.fail_next:
            self.fail_next = False
            raise RelayError('the network dropped the answer')
        stop, dropped = print_stop.read(self.give)
        return {'jobs': [], 'holds': False, 'stopping': False, 'printer_messages': False,
                'print_stops': [dict(stop, printer=None)] if stop else [],
                'print_stops_dropped': int(dropped), 'token': None}


class PrintStopCase(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.logged = []
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.relay = StoppingRelay()
        self.printer = FakePrinter()
        self.printer.stop_outcome = 'ignored'          # the print goes on unless a test says
        self.loop = self.make()

    def make(self):
        config = ConnectorConfig(backend_url='https://example.test', printer_ip='10.0.0.42',
                                 printer_serial='01P00A', access_code='12345678',
                                 pairing_code='', token='signed',
                                 path=os.path.join(self.tmp, 'config.toml'))
        return rl.RunLoop(config, self.relay, self.printer, clock=self.clock,
                          sleep=self.clock.sleep,
                          log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                          executor=rl.InlineExecutor(), download_dir=self.tmp,
                          rand=lambda: 0.0, instance='connector-test',
                          save_token=lambda token, path: None)

    def sync(self, snapshot=None):
        """One picture of the printer and the sync it makes."""
        if snapshot is not None:
            self.printer.set(snapshot)
        self.clock.advance(rl.SYNC_INTERVAL)
        self.loop.tick()

    def watch(self):
        return self.loop.sighting.current

    def give(self, watch=None, job=None, stop_id=STOP_ID):
        self.relay.give = {'id': stop_id, 'watch': watch, 'job': job}

    def held(self, why):
        return [line for line in self.logged if 'print_stop_held' in line and why in line]


class TestTheRule(PrintStopCase):
    def test_a_print_stop_for_the_watched_print_is_sent_once_however_often_it_is_given(self):
        self.sync(running(OURS))
        watch = self.watch()
        assert watch is not None and print_stop.WATCH_ID_RE.fullmatch(watch.id)
        assert watch.job == JOB_ID
        self.give(watch=watch.id, job=JOB_ID)
        for _ in range(4):
            self.sync()
        assert self.printer.stops == 1
        assert [line for line in self.logged if 'print_stop_sent' in line]

    def test_a_restarted_connector_sends_nothing(self):
        self.sync(running(OURS))
        before = self.watch().id
        self.loop = self.make()                     # the connector started again
        self.sync()
        assert self.watch().id != before
        assert self.loop.sighting.started_by_us == {}
        self.give(watch=before, job=JOB_ID)         # named the earlier process's watch
        self.sync()
        self.give(watch=None, job=JOB_ID)           # or named no watch at all
        self.sync()
        assert self.printer.stops == 0
        assert self.relay.bodies[-1]['print_stops_sent'] == []

    def test_a_second_print_of_the_same_file_is_not_stopped(self):
        self.sync(running(OURS))
        first = self.watch().id
        self.sync(dict(running(OURS), state=pr.FINISHED))
        self.sync(running(OURS))                    # the same file printed again
        assert self.watch().id != first
        self.give(watch=first, job=JOB_ID)
        self.sync()
        assert self.printer.stops == 0
        assert self.held('another_watch')

    def test_a_print_stop_pressed_before_the_printer_shows_the_print_is_held_then_sent(self):
        self.loop.sighting.started(JOB_ID)          # this process sent the start command
        self.sync(dict(IDLE))
        self.give(watch=None, job=JOB_ID)
        self.sync()
        assert self.printer.stops == 0 and self.held('no_print')
        self.sync(running(OURS))
        assert self.loop.sighting.started_by_us == {JOB_ID: self.watch().id}
        self.sync()
        assert self.printer.stops == 1

    def test_nothing_is_sent_when_what_is_known_is_not_whole_or_not_fresh(self):
        self.sync(running(OURS))
        watch = self.watch().id
        self.give(watch=watch, job=JOB_ID)
        self.printer.set(dict(running(OURS), whole=False))
        self.clock.advance(rl.SYNC_INTERVAL)
        self.loop.tick()
        self.sync(dict(running(OURS), report_age_s=rl.FRESH_REPORT_SECONDS + 1))
        assert self.printer.stops == 0
        assert self.held('not_known')
        # Nothing whole and fresh: no print is named as watched either.
        assert self.relay.bodies[-1]['watching'] is None

    def test_nothing_is_sent_for_a_print_that_has_ended(self):
        self.sync(running(OURS))
        watch = self.watch().id
        self.sync(dict(running(OURS), state=pr.ERROR))
        self.give(watch=watch, job=JOB_ID)
        self.sync()
        assert self.printer.stops == 0

    def test_a_sent_print_stop_is_named_in_every_sync_while_the_relay_still_gives_it_and_the_message_goes_once(self):
        self.sync(running(OURS))
        self.give(watch=self.watch().id, job=JOB_ID)
        self.sync()                                  # the answer gives it: the message goes
        assert self.printer.stops == 1
        self.relay.fail_next = True
        self.sync()                                  # this sync is lost
        self.sync()
        self.sync()
        assert self.printer.stops == 1
        assert [body['print_stops_sent'] for body in self.relay.bodies[-3:]] == [[STOP_ID]] * 3
        self.relay.give = None                       # the relay no longer gives it
        self.sync()
        self.sync()
        assert self.relay.bodies[-1]['print_stops_sent'] == []

    def test_a_stop_that_was_not_published_is_never_named_as_sent(self):
        self.printer.stop_outcome = 'not_connected'
        self.sync(running(OURS))
        self.give(watch=self.watch().id, job=JOB_ID)
        self.sync()
        self.sync()
        self.sync()
        assert self.printer.stops == 0
        assert all(body['print_stops_sent'] == [] for body in self.relay.bodies)
        sent = [line for line in self.logged if 'print_stop_sent' in line]
        assert len(sent) == 1 and 'published False' in sent[0]

    def test_a_stop_that_raises_is_an_error_report_and_is_never_named_as_sent(self):
        self.printer.stop_outcome = RuntimeError('the stand-in broke')
        self.sync(running(OURS))
        self.give(watch=self.watch().id, job=JOB_ID)
        self.sync()
        self.sync()
        assert self.relay.bodies[-1]['print_stops_sent'] == []
        assert [line for line in self.logged if 'the stand-in broke' in line]

    def test_two_answers_carrying_one_print_stop_at_once_send_one_stop_message(self):
        # The held sync's answer and the loop's own sync answer run _post_sync on two threads,
        # and the relay gives each the same print stop: the claim must be one step.
        self.sync(running(OURS))
        stop = {'id': STOP_ID, 'watch': self.watch().id, 'job': JOB_ID}
        answer = stop                       # the printer's print stop of each answer
        entered, release = threading.Event(), threading.Event()
        plain_stop = self.printer.stop

        def blocking_stop():
            entered.set()
            assert release.wait(5)
            return plain_stop()

        self.printer.stop = blocking_stop
        first = threading.Thread(target=self.loop._on_print_stop, args=(answer,))
        first.start()
        assert entered.wait(5)
        # The first is inside the publish; the second answer is handled meanwhile.
        self.loop._on_print_stop(answer)
        release.set()
        first.join(5)
        assert not first.is_alive()
        assert self.printer.stops == 1
        assert len([line for line in self.logged if 'print_stop_sent' in line]) == 1
        assert self.loop.print_stops.sent_ids() == [STOP_ID]

    def test_a_print_stop_of_another_shape_is_dropped(self):
        self.sync(running(OURS))
        watch = self.watch().id
        self.relay.give = {'id': STOP_ID, 'watch': watch, 'job': JOB_ID, 'all': True}
        self.sync()
        self.relay.give = {'id': 'S' + '4' * 16, 'watch': watch, 'job': JOB_ID}
        self.sync()
        assert self.printer.stops == 0
        assert len([line for line in self.logged if 'a print stop of a shape' in line]) == 2

    def test_a_relay_that_does_not_list_print_stop_is_sent_neither_key(self):
        self.relay.relays_abilities = frozenset({'printer_messages'})
        self.sync(running(OURS))
        assert 'watching' not in self.relay.bodies[-1]
        assert 'print_stops_sent' not in self.relay.bodies[-1]
        assert 'print_stop_answers' not in self.relay.bodies[-1]

    def test_the_printers_answer_is_passed_on_as_heard_at_every_sync_while_the_relay_gives_it(self):
        self.sync(running(OURS))
        assert self.relay.bodies[-1]['print_stop_answers'] is None
        self.give(watch=self.watch().id, job=JOB_ID)
        self.printer.stop_outcome = 'refused'
        self.sync()                                  # the message goes; the printer answers
        assert self.printer.stops == 1
        self.sync()
        self.sync()
        expected = {'id': STOP_ID, 'sequence_id': '101', 'answers': [
            {'result': 'FAIL', 'reason': 'ERROR COMMAND', 'is_from_mqtt': True}]}
        assert [b['print_stop_answers'] for b in self.relay.bodies[-2:]] == [expected] * 2
        self.relay.give = None                       # the relay no longer gives it
        self.sync()
        self.sync()
        assert self.relay.bodies[-1]['print_stop_answers'] is None

    def test_an_answer_is_synced_at_once_not_at_the_syncs_rhythm(self):
        self.sync(running(OURS))
        self.give(watch=self.watch().id, job=JOB_ID)
        self.sync()                                  # the stop message goes
        syncs = len(self.relay.bodies)
        self.loop.tick()                             # no time passed: no sync is due
        assert len(self.relay.bodies) == syncs
        self.printer.answer_stop({'result': 'FAIL', 'reason': 'ERROR COMMAND'})
        self.loop.tick()
        assert len(self.relay.bodies) == syncs + 1
        assert self.relay.bodies[-1]['print_stop_answers']['answers'] == [
            {'result': 'FAIL', 'reason': 'ERROR COMMAND'}]
        self.loop.tick()                             # synced: due no more
        assert len(self.relay.bodies) == syncs + 1

    def test_the_answers_of_an_earlier_stop_are_never_passed_on_for_a_print_stop_held_back(self):
        self.sync(running(OURS))
        self.give(watch=self.watch().id, job=JOB_ID)
        self.printer.stop_outcome = 'refused'
        self.sync()                                  # sent and refused
        assert self.relay.bodies[-1]['print_stop_answers'] is None   # sent after this body
        self.sync()
        assert self.relay.bodies[-1]['print_stop_answers']['id'] == STOP_ID
        # A new print stop for another watch: held back, so the earlier answers are not its.
        self.give(watch='w' + '9' * 16, job=JOB_ID, stop_id=OTHER_STOP)
        self.sync()
        self.sync()
        assert self.printer.stops == 1
        assert self.relay.bodies[-1]['print_stop_answers'] is None

    def test_an_answer_is_synced_during_the_quiet_wait_after_a_deploy(self):
        self.sync(running(OURS))
        self.give(watch=self.watch().id, job=JOB_ID)
        self.sync()
        syncs = len(self.relay.bodies)
        self.loop.quiet_until = self.clock() + 60
        self.loop.tick()
        assert len(self.relay.bodies) == syncs       # quiet: nothing due
        self.printer.answer_stop({'result': 'FAIL', 'reason': 'ERROR COMMAND'})
        self.loop.tick()
        assert len(self.relay.bodies) == syncs + 1

    def test_the_watch_is_named_in_the_sync_body(self):
        self.sync(running(OURS))
        assert self.relay.bodies[-1]['watching'] == {'id': self.watch().id, 'job': JOB_ID}
        self.sync(running('bracket_from_the_screen.gcode.3mf'))
        assert self.relay.bodies[-1]['watching']['job'] is None


class TestReading:
    @pytest.mark.parametrize('value', [
        {'id': STOP_ID, 'watch': None, 'job': None, 'more': 1},
        {'id': STOP_ID, 'watch': None},
        {'id': 'x', 'watch': None, 'job': None},
        {'id': STOP_ID, 'watch': 'w123', 'job': None},
        {'id': STOP_ID, 'watch': None, 'job': 'jZZZZZZZZ'},
        {'id': STOP_ID, 'watch': 7, 'job': None},
        [STOP_ID], 'stop', 1,
    ])
    def test_anything_but_the_contracts_form_is_dropped(self, value):
        assert print_stop.read(value) == (None, True)

    def test_null_is_no_print_stop(self):
        assert print_stop.read(None) == (None, False)

    def test_the_contracts_example_is_read(self):
        stop = {'id': 's4e0b9c27d1f6a385', 'watch': 'w91c3e07a5b2d84f6', 'job': 'j5b20e7c4'}
        assert print_stop.read(stop) == (stop, False)

    def test_acted_keeps_the_last_fifty(self):
        acted = print_stop.Acted()
        for n in range(print_stop.ACTED_KEPT + 1):
            acted.add(f's{n:016x}', True)
        assert f's{0:016x}' not in acted and f's{1:016x}' in acted


class TestWatchIds:
    def make(self):
        clock = FakeClock()
        notes = []

        class Telling:
            def note(self, *args, **fields):
                notes.append(args)

            def say(self, text):
                notes.append(text)

        return ps.PrintSighting(Telling(), clock)

    @pytest.mark.parametrize('broken', [
        dict(running(OURS), whole=False), dict(IDLE),
        running('another_file.gcode.3mf'), dict(running(OURS), state=pr.FINISHED)])
    def test_a_new_id_after_a_break_of_each_kind(self, broken):
        seen = self.make()
        seen.sees(running(OURS), True, True)
        first = seen.current.id
        seen.sees(broken, broken.get('whole') is not False, True)
        seen.sees(running(OURS), True, True)
        assert seen.current.id != first

    def test_watching_is_null_when_what_is_known_is_not_whole_and_fresh(self):
        seen = self.make()
        seen.sees(running(OURS), True, True)
        assert seen.watching() is not None
        seen.sees(running(OURS), True, False)
        assert seen.watching() is None


# -- the property: never a stop for a watch other than the one named or started for ----------

STEPS = st.lists(st.one_of(
    st.sampled_from(['ours', 'other', 'idle', 'not_whole', 'stale', 'finished', 'restart']),
    st.tuples(st.just('stop'), st.sampled_from(['current', 'earlier', 'job']))),
    min_size=1, max_size=30)


@pytest.mark.properties
@settings(max_examples=200, deadline=None)
@given(steps=STEPS)
def test_a_stop_is_never_sent_while_the_current_watch_differs_from_the_one_named(steps):
    case = PrintStopCase()
    case.setUp()
    try:
        sent = []
        case.printer.stop = lambda: sent.append(case.loop.sighting.state()) or True
        earlier = None
        number = 0
        for step in steps:
            if isinstance(step, tuple):
                watch = case.watch()
                which = step[1]
                number += 1
                stop_id = f's{number:016x}'
                if which == 'current':
                    case.give(watch=watch.id if watch else None, job=JOB_ID, stop_id=stop_id)
                elif which == 'earlier':
                    case.give(watch=earlier, job=JOB_ID, stop_id=stop_id)
                else:
                    case.give(watch=None, job=JOB_ID, stop_id=stop_id)
                named = case.relay.give['watch']
                before = len(sent)
                case.sync()
                if len(sent) > before:
                    watch_then, _whole, _fresh, started = sent[-1]
                    assert watch_then is not None
                    if named is not None:
                        assert named == watch_then.id
                    else:
                        assert started.get(JOB_ID) == watch_then.id
                continue
            if case.watch() is not None:
                earlier = case.watch().id
            if step == 'restart':
                case.loop = case.make()
                case.sync()
            elif step == 'ours':
                case.loop.sighting.started(JOB_ID)
                case.sync(running(OURS))
            elif step == 'other':
                case.sync(running('someone_elses.gcode.3mf'))
            elif step == 'idle':
                case.sync(dict(IDLE))
            elif step == 'not_whole':
                case.sync(dict(running(OURS), whole=False))
            elif step == 'stale':
                case.sync(dict(running(OURS), report_age_s=rl.FRESH_REPORT_SECONDS + 1))
            else:
                case.sync(dict(running(OURS), state=pr.FINISHED))
            case.relay.give = None
    finally:
        case.doCleanups()
