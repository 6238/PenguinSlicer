"""The warning answer, the connector's side (warning_answer.py, run_loop.py, printer.py): one message
to the printer, sent once, and only while its report shows the very pause the answer is for.

Why this is the connector's and not the relay's: only the connector sees a pause that came after
its last sync."""

import json
import unittest

import pytest

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import warning_answer as wa
from penguin_delivery_connector.print_sighting import Watch
from penguin_delivery_connector.real_time import RealTime
from penguin_delivery_connector.relay_client import _read_warning_answers

from connector_fakes import FakeBambuPrinter, FakeClock, FakeMqtt, running
from test_connector_print_stop import JOB_ID, OURS, PrintStopCase

ANSWER_ID, OTHER = 'a' + '4' * 16, 'a' + '5' * 16
ERROR = 0x05008072


def paused(mark='4', error=ERROR, **report):
    return dict(running(OURS), state=pr.PAUSED, report_age_s=0, printer_report=dict(
        {'gcode_state': 'PAUSE', 'print_error': error, 'err': f'{mark}{error:08X}',
         'job_id': '0'}, **report))


class WarningAnswerCase(PrintStopCase):
    def setUp(self):
        super().setUp()
        self.relay.relays_abilities |= {'warning_answers'}
        self.warned = None
        plain = self.relay.sync_answer

        def sync_answer(body, progress=None, *, hold=False):
            answers = [dict(self.warned, printer=None)] if self.warned else []
            return dict(plain(body, progress, hold=hold), warning_answers=answers)

        self.relay.sync_answer = sync_answer
        self.sync(paused())

    def warn(self, answer='ignore', mark='4', watch=None, answer_id=ANSWER_ID):
        self.warned = {'id': answer_id, 'watch': watch or self.watch().id, 'answer': answer,
                       'print_error': ERROR, 'mark': f'{mark}{ERROR:08X}'}

    @property
    def answered(self):
        return getattr(self.printer, 'warnings_answered', [])

    @property
    def told_held(self):
        return self.relay.bodies[-1]['warning_answers_held']

    def held_answer(self, why):
        return [line for line in self.logged if 'warning_answer_held' in line and why in line]


class TestSentOnceForThatPauseAlone(WarningAnswerCase):
    def test_sent_once_however_often_it_is_given_and_named_to_the_relay(self):
        self.warn()
        for _ in range(4):
            self.sync()
        assert self.answered == [('ignore', ERROR, '0')]
        assert self.relay.bodies[-1]['warning_answers_sent'] == [ANSWER_ID]
        assert self.relay.bodies[-1]['warning_answer_replies'] is None

    def test_try_again_is_the_command_resume_with_the_reports_job(self):
        self.sync(paused(job_id='77'))
        self.warn('try_again')
        self.sync()
        assert self.answered == [('resume', ERROR, '77')]

    def test_the_same_warning_in_a_later_pause_is_never_answered_by_it(self):
        self.warn()
        self.printer.set(paused(mark='5'))      # after the last look of the loop, too
        self.sync()
        assert self.answered == []
        assert self.relay.bodies[-1]['warning_answers_sent'] == []
        assert len(self.held_answer('another_pause')) == 1

    def test_a_pause_that_changes_between_the_sync_and_its_answer_is_seen(self):
        self.warn()
        plain = self.relay.sync_answer

        def changes_meanwhile(*args, **kwargs):
            self.printer.set(paused(mark='5'))
            return plain(*args, **kwargs)

        self.relay.sync_answer = changes_meanwhile
        self.sync()
        assert self.answered == []

    def test_a_restarted_connector_sends_nothing(self):
        self.warn()
        self.loop = self.make()
        self.sync()
        assert self.answered == [] and self.held_answer('another_watch')

    def test_a_print_going_on_is_not_answered(self):
        self.warn()
        self.sync(dict(paused(gcode_state='RUNNING'), state=pr.RUNNING))
        assert self.answered == [] and self.held_answer('not_paused')

    def test_an_old_report_is_not_answered(self):
        self.warn()
        watch = self.watch()
        self.printer.set(dict(paused(), report_age_s=10_000))
        self.loop.sighting.current = watch
        self.loop._take_answer({'warning_answers': [dict(self.warned, printer=None)]},
                               {'changes': [], 'additions': None}, None)
        assert self.answered == []

    def test_a_report_of_three_seconds_is_not_acted_on_until_the_printer_speaks_again(self):
        asked = []
        self.printer.whole_report = lambda: asked.append(1)
        self.warn()
        self.sync(dict(paused(), report_age_s=3))
        assert self.answered == [] and asked == [1]
        self.printer.set(dict(paused(), report_age_s=2))
        self.clock.advance(1)
        self.loop.tick()
        assert self.answered == [('ignore', ERROR, '0')]

    def test_a_pause_the_awaited_report_no_longer_shows_is_not_answered(self):
        self.warn()
        self.sync(dict(paused(), report_age_s=9))
        self.printer.set(paused(mark='5'))
        self.clock.advance(1)
        self.loop.tick()
        assert self.answered == [] and self.held_answer('another_pause')

    def test_with_no_report_in_time_it_ends_held_and_never_goes_later(self):
        self.warn()
        self.sync(dict(paused(), report_age_s=9))
        assert self.told_held == []
        syncs = len(self.relay.bodies)
        self.clock.advance(rl.WARNING_REPORT_WAIT_SECONDS)
        self.printer.set(paused())                  # too late, by a moment
        self.loop.tick()
        assert self.answered == [] and self.held_answer('not_known')
        assert len(self.relay.bodies) == syncs + 1      # said at once
        assert self.told_held == [{'id': ANSWER_ID, 'why': 'not_known'}]
        self.sync()                                 # given again: it stays held
        assert self.answered == []

    def test_one_the_relay_no_longer_gives_does_not_go(self):
        self.warn()
        self.sync(dict(paused(), report_age_s=9))
        self.warned = None
        self.loop._take_answer({}, {'changes': [], 'additions': None}, None)
        self.printer.set(paused())
        self.loop.tick()
        assert self.answered == [] and self.held_answer('withdrawn')

    def test_one_that_waited_through_a_sleep_of_the_computer_does_not_go(self):
        """The waiting stands still on the connector's own clock (real_time.py)."""
        wall = [0.0]
        ages = RealTime(self.clock, lambda: self.clock() + wall[0])
        self.loop.real_time = self.loop.sighting.real_time = ages
        self.warn()
        self.sync(dict(paused(), report_age_s=9))
        wall[0] += 60                               # shorter than breaks the watch
        self.printer.set(paused())
        self.loop.tick()
        assert self.answered == [] and self.held_answer('not_known')

    def test_a_look_from_before_the_pause_does_not_forget_that_it_was_answered(self):
        """The main loop took its picture, then the printer paused and the held sync's thread
        answered that pause, then the main loop went on with its picture."""
        plain = self.printer.snapshot

        def answered_meanwhile():
            self.printer.snapshot = plain
            self.warn()
            given = {'warning_answers': [dict(self.warned, printer=None)]}
            self.loop._take_answer(given, {'changes': [], 'additions': None}, None)
            return dict(running(OURS), printer_report={'gcode_state': 'RUNNING'})

        self.printer.snapshot = answered_meanwhile
        self.loop.runs[0].look()
        assert len(self.answered) == 1
        self.warn('try_again', answer_id=OTHER)
        self.sync()
        assert len(self.answered) == 1
        assert self.held_answer('already_answered')

    def test_one_pause_is_sent_one_message_whatever_the_relay_gives(self):
        self.warn('try_again')
        self.sync()
        self.warn('ignore', answer_id=OTHER)            # a second press
        self.sync()
        self.sync()
        assert self.told_held == [{'id': OTHER, 'why': 'already_answered'}]
        # A look with no watch: the same pause under another watch.
        before = self.watch().id
        self.sync(dict(paused(), report_age_s=20))
        self.warned = None
        self.sync(paused())
        assert self.watch().id != before
        self.warn('ignore', answer_id='a' + '6' * 16)
        self.sync()
        assert self.answered == [('resume', ERROR, '0')]

    def test_a_pause_seen_left_may_come_back_with_the_same_mark(self):
        self.warn('try_again')
        self.sync()
        self.warned = None
        self.sync(dict(paused(gcode_state='RUNNING'), state=pr.RUNNING))
        self.sync(paused())
        self.warn('ignore', answer_id=OTHER)
        self.sync()
        assert [command for command, *_ in self.answered] == ['resume', 'ignore']

    def test_a_stop_sent_holds_every_later_answer_of_that_print(self):
        self.give(watch=self.watch().id, job=JOB_ID)
        self.warn()
        self.sync()
        self.sync()
        assert self.printer.stops == 1
        assert self.answered == [] and self.held_answer('stop_sent')

    def test_one_that_could_not_be_handed_over_is_not_tried_again(self):
        self.printer.warning_published = False
        self.warn()
        self.sync()
        self.sync()
        assert len(self.answered) == 1
        assert self.relay.bodies[-1]['warning_answers_sent'] == []
        assert self.told_held == [{'id': ANSWER_ID, 'why': 'not_handed_over'}]

    def test_the_printers_reply_is_synced_at_once(self):
        self.warn()
        self.sync()
        syncs = len(self.relay.bodies)
        self.printer.reply_to_warning({'result': 'FAIL', 'sequence_id': '900'})
        self.loop.tick()
        assert len(self.relay.bodies) == syncs + 1
        assert self.relay.bodies[-1]['warning_answer_replies'] == {
            'id': ANSWER_ID, 'sequence_id': '900',
            'answers': [{'result': 'FAIL', 'sequence_id': '900'}]}
        self.warn(answer_id=OTHER, mark='5')    # held back: the earlier replies are not its
        self.sync()
        self.sync()
        assert self.relay.bodies[-1]['warning_answer_replies'] is None

    def test_a_relay_that_does_not_list_the_ability_is_sent_neither_key(self):
        self.relay.relays_abilities -= {'warning_answers'}
        self.sync()
        assert not [key for key in self.relay.bodies[-1] if key.startswith('warning')]


GOOD = {'id': ANSWER_ID, 'watch': 'w' + '1' * 16, 'answer': 'ignore', 'print_error': ERROR,
        'mark': '405008072'}


@pytest.mark.parametrize('change', [
    {'id': 'a4'}, {'watch': None}, {'answer': 'stop'}, {'answer': ['ignore']},
    {'print_error': 0}, {'print_error': True}, {'print_error': '1'}, {'mark': '0'}, {'more': 1}])
def test_an_answer_of_another_form_is_dropped(change):
    assert wa.read(GOOD) == GOOD
    assert _read_warning_answers([dict(GOOD, printer=None), dict(GOOD, **change), 'x']) == (
        [dict(GOOD, printer=None)], 2)


def test_no_answers_and_a_list_of_another_form():
    assert _read_warning_answers(None) == ([], 0)
    assert _read_warning_answers({}) == ([], 1)


@pytest.mark.parametrize('report', [
    {'gcode_state': 'PAUSE'}, {'gcode_state': 'PAUSE', 'print_error': ERROR},
    {'gcode_state': 'PAUSE', 'print_error': ERROR + 1, 'err': '405008072'},
    {'gcode_state': 'PAUSE', 'print_error': 'x', 'err': '405008072'}])
def test_a_report_that_does_not_show_the_pause_holds_it(report):
    watch = Watch('x', 0.0, True, GOOD['watch'])
    assert wa.why_held(GOOD, watch, True, report, None) == 'another_pause'


def test_the_job_id_carried_back():
    assert [wa.job_id({'job_id': v}) for v in ('0', '123', 7, 'x', None)] == [
        '0', '123', '0', '0', '0']


class TestTheMessage(unittest.TestCase):
    def link(self, connected=True):
        mqtt = FakeMqtt()

        def factory(ip, access_code, serial):
            printer = FakeBambuPrinter(ip, access_code, serial)
            printer.mqtt_client, printer.connected = mqtt, connected
            return printer

        link = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=factory,
                              clock=FakeClock())
        link.connect()
        return link, mqtt

    def test_the_message_goes_once_at_qos_0_in_the_form_bambu_studio_sends(self):
        link, mqtt = self.link()
        self.assertIs(link.answer_warning('ignore', ERROR, '0'), True)
        (topic, text, qos), = mqtt._client.published
        self.assertEqual((topic, qos), ('device/SERIAL0001/request', 0))
        self.assertEqual(json.loads(text), {'print': {
            'command': 'ignore', 'err': '83918962', 'param': 'reserve', 'job_id': '0',
            'sequence_id': link.last_warning_sequence}})

    def test_one_that_may_still_go_counts_as_sent(self):
        link, mqtt = self.link()
        mqtt._client.publish_outcome = 'never'
        self.assertIs(link.answer_warning('ignore', ERROR, '0'), True)

    def test_not_connected_or_not_taken_is_not_sent(self):
        link, mqtt = self.link(connected=False)
        self.assertIs(link.answer_warning('ignore', ERROR, '0'), False)
        self.assertEqual(mqtt._client.published, [])
        link, mqtt = self.link()
        mqtt._client.publish_outcome = RuntimeError('the client is gone')
        self.assertIs(link.answer_warning('ignore', ERROR, '0'), False)

    def test_the_printers_replies_are_kept_from_the_message_on_and_noted_whole(self):
        link, mqtt = self.link()
        notes = []
        link.on_note = lambda kind, text, **fields: notes.append((kind, fields))
        reply = {'command': 'ignore', 'err_code': 0, 'reason': 'SUCCESS', 'result': 'SUCCESS',
                 'sequence_id': '14109', 'more': [1]}
        mqtt.delivers(json.dumps({'print': reply}).encode())       # before any: not ours
        self.assertEqual((link.warning_replies(), notes), ((None, []), []))
        link.answer_warning('ignore', ERROR, '0')
        mqtt.delivers(b'{"print": {"command": "stop", "result": "SUCCESS"}}')
        mqtt.delivers(b'{"print": {"command": "ignore"}}')
        mqtt.delivers(json.dumps({'print': reply}).encode())
        sequence, replies = link.warning_replies()
        self.assertEqual((sequence, link.warning_replies_heard), (link.last_warning_sequence, 1))
        self.assertEqual(replies, [{'result': 'SUCCESS', 'reason': 'SUCCESS', 'err_code': 0,
                                    'sequence_id': '14109'}])
        self.assertEqual([(kind, json.loads(fields['message'])) for kind, fields in notes],
                         [('warning_answer_reply', reply)])
