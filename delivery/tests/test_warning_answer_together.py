"""The warning answer across the two halves: the real connector's run loop and the real relay on the
shop's fake clock, the printer the stand-in at the PrinterLink seam.

Each half's own rules are tested in its suite (connector/tests/test_connector_warning_answer.py,
relay/tests/test_relay_warning_answers.py). These hold what neither shows alone: that the
two agree on what a pause is, from one printer's report, and that a restart of either half never
sends an answer twice."""

import pytest

from penguin_delivery_connector import printer as printer_module

from link_faults import Shop
from service_fakes import ALEX

ERROR = 0x05008072


class Warned:
    """A shop whose printer is paused on the camera warning, and answers `ignore` by going on and
    `resume` by pausing again."""

    def __init__(self, tmp_path):
        self.shop = shop = Shop(tmp_path)
        shop.printer.print_seconds = 100 * 3600
        shop.printer.answer_warning = self.takes
        shop.printer.warning_replies = lambda: (None, [])
        self.taken, self.pauses = [], 3
        shop.online()
        self.job = shop.send()
        assert shop.drive(300, lambda: self.report().get('stage') == 'printing')
        self.pause()
        assert shop.drive(60, lambda: self.warning() is not None)

    def report(self):
        return self.shop.report(self.job) or {}

    def pause(self):
        self.pauses += 1
        self.set('paused', gcode_state='PAUSE', print_error=ERROR,
                 err=f'{self.pauses:X}{ERROR:08X}', hms=[])

    def set(self, state, **report):
        self.shop.printer._snapshot = printer_module.map_status(
            dict(report, subtask_name=self.shop.printer._snapshot['file']),
            printer=self.shop.printer._snapshot['printer'])
        assert self.shop.printer._snapshot['state'] == state

    def takes(self, command, print_error, job_id):
        self.taken.append(command)
        if command == 'ignore':
            self.set('running', gcode_state='RUNNING', print_error=0, err='0')
        else:
            self.pause()
        return True

    def warning(self):
        return (self.shop.status()['current'] or {}).get('pause_warning')

    def press(self, kind):
        answer = self.shop.relay.answer_warning(ALEX, self.job, self.warning()['id'], kind)
        assert answer.status == 202, answer.body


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
    assert warned.taken == ['resume', 'ignore']
    assert warned.report()['state'] == 'running'


def test_the_relay_restarted_after_the_press_and_after_the_sending(warned):
    warned.press('ignore')
    warned.shop.restart_relay()
    assert warned.shop.drive(30, lambda: warned.taken == ['ignore'])
    warned.shop.restart_relay()
    warned.shop.drive(90)
    assert warned.taken == ['ignore'] and warned.warning() is None


def test_a_connector_restarted_after_the_press_sends_nothing(warned):
    warned.press('ignore')
    warned.shop.restart_connector()
    warned.shop.drive(90)
    assert warned.taken == []
    assert warned.warning()['answers'] == ['try_again', 'ignore']      # a new question


def test_a_warning_that_comes_back_before_the_answer_is_not_answered(warned):
    warned.press('ignore')
    warned.pause()                               # answered at the screen, and raised again
    warned.shop.drive(90)
    assert warned.taken == []
