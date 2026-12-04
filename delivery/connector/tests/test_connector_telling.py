"""One function for everything the connector says (telling.py): a dated line on the screen
and in the log file, or a line in the log file and its telemetry report; and a condition
that lasts, said once when it begins and once when it ends."""

import re
import time

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector import telling as tl

from connector_fakes import FakeClock, FakeRelay

#: 2026-12-04 20:51:07 UTC, the wall clock of these tests' connector.
WALL = 1796417467.0
DATED = re.compile(r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ')


class Wall:
    def __init__(self, at=WALL):
        self.at = at

    def __call__(self):
        return self.at

    def advance(self, seconds):
        self.at += seconds


class LogFile:
    """A log file's stand-in: the lines as written, before the file dates them."""

    def __init__(self):
        self.lines = []

    def write(self, text):
        self.lines.append(text)


class Told:
    """A Telling with a screen, a log file and connector telemetry, each a list to read."""

    def __init__(self, *, telemetry=True):
        self.wall = Wall()
        self.clock = FakeClock()
        self.screen = []
        self.log_file = LogFile()
        self.config = cfg.ConnectorConfig(backend_url='https://relay.test', token='signed-0123',
                                          connector_id='d3f8a61c09b27e450')
        self.telemetry = tm.Telemetry(
            FakeRelay(token='signed-0123'), self.config, version='1.1.0', clock=self.clock,
            wall=self.wall, boot='b71c0e2a', platform={},
            homes=('/home/alex',)) if telemetry else None
        self.telling = tl.Telling(self.screen.append, self.log_file, self.telemetry, self.wall)

    def reports(self):
        return [(r['event'], r['fields']) for r in self.telemetry.pending()]


def screen_stamp(seconds):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(seconds))


# -- each line dated from the injected clock ---------------------------------------------------

def test_a_screen_line_is_dated_from_the_injected_clock_and_written_to_the_log_file():
    told = Told()
    told.telling.say('The printer connector is paired with PenguinSlicer.')
    told.wall.advance(61)
    told.telling.say('A print arrived from PenguinSlicer.')
    assert told.screen == [
        f'{screen_stamp(WALL)} The printer connector is paired with PenguinSlicer.',
        f'{screen_stamp(WALL + 61)} A print arrived from PenguinSlicer.']
    assert all(DATED.match(line) for line in told.screen)
    # The log file dates each line itself, with the same clock.
    assert told.log_file.lines == ['The printer connector is paired with PenguinSlicer.',
                                   'A print arrived from PenguinSlicer.']
    assert told.reports() == []


def test_the_screens_date_has_the_form_of_the_design():
    assert re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d', tl.stamp(WALL))
    assert tl.stamp(WALL) == screen_stamp(WALL)


# -- a condition that lasts ----------------------------------------------------------------------

@pytest.mark.parametrize('tries', [1, 2, 500])
def test_a_lasting_condition_says_one_line_at_its_start_and_one_at_its_end(tries):
    told = Told()
    silence = told.telling.lasting('relay', 'PenguinSlicer has not answered since {since}.',
                                   lambda s: f'PenguinSlicer is answering again, {tl.after(s)}.')
    began = [silence.begin() for _ in range(tries)]
    told.wall.advance(12 * 60)
    assert silence.end() == 12 * 60
    assert silence.end() is None
    assert began == [True] + [False] * (tries - 1)
    assert told.screen == [
        f'{screen_stamp(WALL)} PenguinSlicer has not answered since '
        f'{tl.time_of_day(WALL)}.',
        f'{screen_stamp(WALL + 720)} PenguinSlicer is answering again, after 12 minutes.']


def test_the_same_key_is_the_same_condition_and_an_end_with_no_start_says_nothing():
    told = Told()
    first = told.telling.lasting('printer', 'away since {since}', lambda s: 'back')
    assert told.telling.lasting('printer', 'other words', lambda s: 'other') is first
    assert first.end() is None
    assert told.screen == []
    first.begin()
    told.telling.lasting('printer', 'other words', lambda s: 'other').begin()
    assert len(told.screen) == 1 and first.active


@pytest.mark.parametrize('seconds, words', [
    (40, 'after 40 seconds'), (1, 'after 1 second'), (0, 'after 0 seconds'),
    (12 * 60, 'after 12 minutes'), (12 * 60 + 59, 'after 12 minutes'),
    (60, 'after 1 minute'), (3600, 'after 1 hour'), (2 * 3600 + 5 * 60, 'after 2 hours 5 minutes'),
])
def test_how_long_a_condition_lasted_in_words(seconds, words):
    assert tl.after(seconds) == words


@pytest.mark.parametrize('hour, minute, words', [
    (20, 51, '8:51 pm'), (0, 5, '12:05 am'), (12, 0, '12:00 pm'), (9, 30, '9:30 am')])
def test_the_time_of_day_a_condition_began_in_words(hour, minute, words):
    moment = time.mktime((2026, 12, 4, hour, minute, 7, 0, 0, -1))
    assert tl.time_of_day(moment) == words


# -- a note: the log file and the server -----------------------------------------------------

def test_a_note_whose_kind_is_not_an_event_goes_to_the_server_as_the_event_note():
    told = Told()
    told.telling.note('relay_failed', 'network: no answer from /home/alex/x; retrying in 5s',
                      reason='timeout', wait_s=5.0, home={'not': 'kept'})
    assert told.screen == []
    assert told.log_file.lines == ['network: no answer from /home/alex/x; retrying in 5s']
    assert told.reports() == [('note', {'kind': 'relay_failed', 'reason': 'timeout',
                                        'wait_s': 5.0})]


def test_a_note_whose_kind_is_an_event_is_that_events_report():
    told = Told()
    told.telling.note('computer_slept', 'the computer slept for 40 s', slept_s=40)
    assert told.log_file.lines == ['the computer slept for 40 s']
    assert told.reports() == [('computer_slept', {'slept_s': 40})]


def test_a_notes_kind_that_is_not_a_word_travels_as_other():
    told = Told()
    told.telling.note('Not A Word', 'x')
    assert told.reports() == [('note', {'kind': 'other'})]


def test_a_notes_own_fields_are_eight_at_most_each_a_text_a_number_or_a_yes_or_no():
    told = Told()
    told.telling.note('many', 'x', **{f'f{n}': n for n in range(1, 11)}, said='signed-0123')
    [(_event, fields)] = told.reports()
    assert list(fields) == ['kind'] + [f'f{n}' for n in range(1, 9)]


def test_a_note_cleans_its_texts_as_every_report_does():
    told = Told()
    told.telling.note('saved', 'x', said='refused signed-0123 in /home/alex/settings')
    assert told.reports() == [('note', {'kind': 'saved',
                                        'said': 'refused <secret> in <home>/settings'})]


def test_a_traceback_goes_to_the_log_file_and_the_server_has_the_error_report():
    told = Told()
    try:
        raise OSError(28, 'No space left on device')
    except OSError as error:
        told.telling.note_error('uploading', error, delivery='j8f3a2c1')
    [line] = told.log_file.lines
    assert line.startswith('uploading: Traceback (most recent call last):')
    assert 'No space left on device' in line
    assert told.screen == []
    [(event, fields)] = told.reports()
    assert event == 'error' and fields['doing'] == 'uploading'
    assert fields['kind'] == 'OSError' and fields['delivery'] == 'j8f3a2c1'
    assert 'Traceback' not in str(fields)


def test_with_no_telemetry_a_note_is_a_line_of_the_log_file_only():
    told = Told(telemetry=False)
    told.telling.note('relay_failed', 'no answer')
    assert told.log_file.lines == ['no answer'] and told.screen == []


def test_a_screen_or_a_log_file_that_raises_stops_nothing():
    def broken(_line):
        raise OSError('the window closed')

    class BrokenFile:
        def write(self, _text):
            raise OSError('the disk is full')

    telling = tl.Telling(broken, BrokenFile(), None, Wall())
    telling.say('still going')
    telling.note('relay_failed', 'still going')


# -- the scan: every note of the log file reaches telemetry ----------------------------------

def test_every_note_of_the_log_file_reaches_telemetry(no_secret_in_a_line):
    """The guard (tests/secret_guard.py) watches every note the whole suite makes: a note
    made while connector telemetry is there and kept no report fails the test that made it.
    Here one is planted, found, and cleared."""
    told = Told()
    told.telling.note('relay_failed', 'kept')
    assert no_secret_in_a_line.unreported() == []
    told.telemetry.note = lambda *a, **k: None          # a note that reaches no report
    told.telling.note('relay_failed', 'lost')
    assert no_secret_in_a_line.unreported() == [('relay_failed', 'lost')]
    no_secret_in_a_line.reset()
