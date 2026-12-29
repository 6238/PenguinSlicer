"""The warning answer across the two halves: the real relay on the shop's fake clock, a connector
that is a process of its own (harness/), and the stand-in printer.

Each half's own rules are tested in its suite (connector/tests/test_connector_warning_answer.py,
relay/tests/test_relay_warning_answers.py). These hold what neither shows alone: that the
two agree on what a pause is, from one printer's report; that a restart of either half never
sends an answer twice; and that the connector, which alone sees the printer after the last sync, sends
nothing for a pause the printer has left. They run against any connector that speaks the wire."""

import pytest

from harness import SYNC_PRINTING_SECONDS, WARNING_REPORT_SECONDS, ProcessShop
from link_faults import die
from service_fakes import ALEX

ERROR = 0x05008072


class Warned:
    """A shop whose printer is paused on the camera warning, and answers `ignore` by going on and
    `resume` by pausing again; with `obeys` False, it takes an answer and stays as it is."""

    def __init__(self, tmp_path, **settings):
        self.shop = shop = ProcessShop(tmp_path, **settings)
        shop.printer.print_seconds = 100 * 3600
        self._answer_warning = shop.printer.answer_warning
        shop.printer.answer_warning = self.takes
        self.obeys, self.pauses = True, 3
        #: Run once, as an answer has reached the printer and before the connector knows it.
        self.on_taking = None
        shop.online()
        self.job = shop.send()
        assert shop.drive(300, lambda: self.report().get('stage') == 'printing')
        self.pause()
        assert shop.drive(60, lambda: self.warning() is not None)

    @property
    def taken(self):
        return [command for command, _error, _job in self.shop.printer.warnings_answered]

    def report(self):
        return self.shop.report(self.job) or {}

    def pause(self):
        """The printer pauses on the warning, which gives this pause another mark."""
        self.pauses += 1
        self.set(state='paused', error=f'PRINT_ERROR_{ERROR:08X}',
                 mark=f'{self.pauses:X}{ERROR:08X}')

    def go_on(self):
        self.set(state='running', error=None, mark='0')

    def set(self, state, error, mark):
        printer = self.shop.printer
        printer._snapshot = dict(printer._snapshot, state=state, error=error)
        printer.report_extra = {'err': mark, 'job_id': '77'}

    def takes(self, command, print_error, job_id):
        accepted = self._answer_warning(command, print_error, job_id)
        if accepted and self.obeys:
            self.go_on() if command == 'ignore' else self.pause()
        if self.on_taking is not None:
            hook, self.on_taking = self.on_taking, None
            hook()
        return accepted

    def warning(self):
        return (self.shop.status()['current'] or {}).get('pause_warning')

    def answer_state(self):
        return ((self.warning() or {}).get('answer') or {}).get('state')

    def press(self, kind='ignore'):
        answer = self.shop.relay.answer_warning(ALEX, self.job, self.warning()['id'], kind)
        assert answer.status == 202, answer.body

    def press_while_the_printer_is_silent(self):
        """The printer's reports stop, and the connector is given an answer as soon as its last
        one is too old to act on: it waits for another. The silence begins that long before a
        sync, so that the next sync comes while the last report still tells of the pause."""
        self.a_sync()
        self.shop.drive(SYNC_PRINTING_SECONDS - WARNING_REPORT_SECONDS - 1)
        self.shop.printer.quiet(self.shop, 0, 10 ** 6)
        self.shop.drive(WARNING_REPORT_SECONDS)
        self.press()
        assert self.shop.drive(2, lambda: self.answer_state() == 'given')
        assert self.taken == []

    def a_sync(self):
        """Until the connector's next sync."""
        before = len(self.shop.link.delivered)
        assert self.shop.drive(SYNC_PRINTING_SECONDS + 1,
                               lambda: self.shop.synced_since(before))

    def speak_again(self):
        self.shop.printer.quiet_spells = 0

    def forget_the_answer(self):
        """The relay no longer knows of any answer to this pause."""
        assert self.shop.relay.change_printer(
            (ALEX.group, self.shop.printer_id),
            lambda record: dict(record, warning_answer=None), 'forgotten')


@pytest.fixture
def warned(tmp_path):
    return Warned(tmp_path)


def test_try_again_brings_the_warning_back_and_ignore_lets_the_print_go_on(warned):
    warned.press('try_again')
    assert warned.shop.drive(30, lambda: (warned.warning() or {}).get('again') is True)
    assert warned.warning()['answers'] == ['try_again', 'ignore']
    warned.press('ignore')
    assert warned.shop.drive(30, lambda: warned.warning() is None)
    warned.shop.drive(60)
    assert warned.shop.printer.warnings_answered == [('resume', ERROR, '77'),
                                                     ('ignore', ERROR, '77')]
    assert warned.report()['state'] == 'running'


def test_the_relay_restarted_after_the_press_and_after_the_sending(warned):
    warned.press()
    warned.shop.restart_relay()
    assert warned.shop.drive(30, lambda: warned.taken == ['ignore'])
    warned.shop.restart_relay()
    warned.shop.drive(90)
    assert warned.taken == ['ignore'] and warned.warning() is None


def test_an_answer_given_at_sync_after_sync_is_sent_once(warned):
    """The printer takes the answer and stays paused, so the relay gives it until it calls that no
    effect; the sync that should say it was sent is lost, too."""
    warned.obeys = False
    warned.press()
    assert warned.shop.drive(30, lambda: warned.taken == ['ignore'])
    warned.shop.link.inject('sync', 'timeout')
    assert warned.shop.drive(60, lambda: warned.answer_state() == 'no_effect')
    warned.shop.drive(30)
    assert warned.taken == ['ignore'] and warned.warning()['answers'] == []


def test_a_printer_that_refuses_is_heard_at_once(warned):
    """Its reply is not left to the next sync's time."""
    warned.obeys, warned.shop.printer.reply = False, 'FAIL'
    warned.press()
    assert warned.shop.drive(30, lambda: warned.taken == ['ignore'])
    assert warned.shop.drive(SYNC_PRINTING_SECONDS / 2,
                             lambda: warned.answer_state() == 'refused')
    warned.shop.drive(30)
    assert warned.taken == ['ignore']


# --- restarts ------------------------------------------------------------------------------

def test_a_connector_restarted_after_the_press_sends_nothing(warned):
    warned.press()
    warned.shop.restart_connector()
    warned.shop.drive(90)
    assert warned.taken == []
    assert warned.warning()['answers'] == ['try_again', 'ignore']      # a new question


def test_a_connector_killed_as_an_answer_was_sent_sends_no_second_one(warned):
    """The message reached the printer, which stays paused, and nobody was told: the connector that
    starts again sees the same pause, and the relay still has the answer to give."""
    warned.obeys = False
    warned.press()
    warned.on_taking = die
    assert warned.shop.drive(30, lambda: len(warned.shop.processes) == 2)
    assert warned.taken == ['ignore'] and warned.answer_state() == 'given'
    warned.shop.drive(90)
    assert warned.taken == ['ignore']
    assert (warned.answer_state(), warned.warning()['answers']) == ('closed', [])


# --- another pause --------------------------------------------------------------------------

def test_a_warning_that_comes_back_before_the_answer_is_not_answered(warned):
    warned.press()
    warned.pause()                               # answered at the screen, and raised again
    warned.shop.drive(90)
    assert warned.taken == []


def test_a_warning_that_comes_back_while_the_sync_is_answered_is_not_answered(warned):
    """The sync says the pause the answer is for, and the printer is in the next one by the time
    the answer comes: only the connector can see it."""
    def answered_at_the_screen_and_raised_again():
        warned.shop.advance(1)
        warned.pause()

    warned.press()
    warned.shop.link.before['sync'] = answered_at_the_screen_and_raised_again
    warned.shop.drive(90)
    assert warned.taken == []
    assert warned.warning()['answers'] == ['try_again', 'ignore']      # a new question


# --- an answer that waits for a report ------------------------------------------------------

def test_an_answer_that_waited_is_sent_once_the_printer_shows_the_same_pause(warned):
    asked = len(warned.shop.heard.asked)
    warned.press_while_the_printer_is_silent()
    assert len(warned.shop.heard.asked) == asked + 1     # for a whole report
    warned.speak_again()
    assert warned.shop.drive(2, lambda: warned.taken == ['ignore'])
    warned.shop.drive(60)
    assert warned.taken == ['ignore'] and warned.warning() is None


def test_an_answer_that_waited_is_not_sent_once_another_warning_shows(warned):
    warned.press_while_the_printer_is_silent()
    warned.pause()
    warned.speak_again()
    warned.shop.drive(90)
    assert warned.taken == []
    assert warned.warning()['answers'] == ['try_again', 'ignore']      # a new question


def test_an_answer_that_waited_in_vain_is_never_sent_later(warned):
    """The relay is told at once that it is held, before the next sync's time."""
    warned.press_while_the_printer_is_silent()
    assert warned.shop.drive(SYNC_PRINTING_SECONDS - 3,
                             lambda: warned.answer_state() == 'lapsed')
    warned.speak_again()
    warned.shop.drive(90)
    assert warned.taken == []
    assert warned.warning()['answers'] == ['try_again', 'ignore']


def test_an_answer_the_relay_no_longer_gives_is_not_sent_after_its_wait(tmp_path):
    warned = Warned(tmp_path, seconds={'warning_report_wait_seconds': 60})
    warned.press_while_the_printer_is_silent()
    warned.forget_the_answer()
    warned.a_sync()
    watch = warned.shop.synced['watching']
    assert watch is not None
    warned.speak_again()
    warned.shop.drive(60)
    assert warned.taken == []
    assert warned.shop.synced['watching'] == watch      # the same pause of the same watch


# --- the connector's own last word ----------------------------------------------------------

def test_one_pause_takes_one_message_whatever_the_relay_gives(warned):
    """A relay that forgot its answer offers another for the same pause; then the printer is out of
    sight for a while, so that the pause has another watch as well."""
    warned.obeys = False
    warned.press()
    assert warned.shop.drive(30, lambda: warned.taken == ['ignore'])
    warned.forget_the_answer()
    warned.press('try_again')
    assert warned.shop.drive(30, lambda: warned.answer_state() == 'closed')
    watch = warned.shop.synced['watching']['id']
    warned.shop.printer.outage(warned.shop, 0, 20)
    warned.shop.drive(40)
    assert warned.shop.synced['watching']['id'] != watch
    warned.forget_the_answer()
    warned.press('try_again')
    assert warned.shop.drive(30, lambda: warned.answer_state() == 'closed')
    assert warned.taken == ['ignore']


def test_no_answer_goes_to_a_print_a_stop_was_sent_to(warned):
    """The printer did not act on the stop, and the user answers the warning after all: it might act
    on the stop yet, and the connector sends that print nothing more."""
    shop = warned.shop
    shop.printer.stop_obeyed, shop.printer.reply = False, None
    assert shop.relay.stop_print(ALEX, warned.job).status == 202
    assert shop.drive(60, lambda: (shop.status()['current'].get('print_stop') or {})
                      .get('state') == 'not_stopped')
    warned.press()
    assert shop.drive(30, lambda: warned.answer_state() == 'closed')
    assert warned.taken == [] and shop.printer.stops == 1
