"""A print started, and how it ended (print_sighting.py): what the main loop sees of a print
on the printer, said on the screen for a print this connector sent."""

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import print_sighting as ps
from penguin_delivery_connector import telling as tl

from connector_fakes import IDLE, SUFFIXED, FakeClock, running

OURS = SUFFIXED
NOT_OURS = 'bracket_from_the_printers_screen.gcode.3mf'


class LogFile:
    def __init__(self):
        self.lines = []

    def write(self, text):
        self.lines.append(text)


def sighting():
    screen, log_file, clock = [], LogFile(), FakeClock()
    telling = tl.Telling(screen.append, log_file, None, lambda: 1796417467.0 + clock())
    seen = ps.PrintSighting(telling, clock)
    return seen, screen, log_file, clock


def said(screen):
    return [line[20:] for line in screen]


def ended(state, name):
    return dict(IDLE, state=state, file=name)


def test_a_print_of_ours_shown_then_finished_is_two_lines():
    seen, screen, log_file, clock = sighting()
    seen.sees(dict(IDLE), whole=True, fresh=True)
    seen.sees(running(OURS), whole=True, fresh=True)
    assert seen.current == ps.Watch(OURS, clock(), True)
    for _ in range(10):
        clock.advance(60)
        seen.sees(running(OURS), whole=True, fresh=True)
    seen.sees(ended(pr.FINISHED, OURS), whole=True, fresh=True)
    seen.sees(ended(pr.FINISHED, OURS), whole=True, fresh=True)
    assert said(screen) == ['The print started.', 'The print finished.']
    assert seen.current is None
    # The watch's two notes, and the two screen lines, which the log file holds too.
    assert len(log_file.lines) == 4


def test_a_print_of_ours_that_failed_ended_at_the_printer():
    seen, screen, _log, _clock = sighting()
    seen.sees(running(OURS), whole=True, fresh=True)
    seen.sees(ended(pr.ERROR, OURS), whole=True, fresh=True)
    assert said(screen) == ['The print started.', 'The print ended at the printer.']


def test_a_print_not_ours_is_no_line_on_the_screen():
    seen, screen, log_file, _clock = sighting()
    seen.sees(running(NOT_OURS), whole=True, fresh=True)
    seen.sees(ended(pr.FINISHED, NOT_OURS), whole=True, fresh=True)
    assert screen == []
    assert seen.current is None
    assert len(log_file.lines) == 2           # in the log file all the same


def test_a_break_while_going_says_lost_sight_once():
    seen, screen, _log, _clock = sighting()
    seen.sees(running(OURS), whole=True, fresh=True)
    seen.sees(running(OURS), whole=True, fresh=False)
    seen.sees(dict(IDLE, state=pr.UNREACHABLE), whole=False, fresh=False)
    seen.sees(running(OURS), whole=False, fresh=True)
    assert said(screen) == ['The print started.',
                            'The printer connector lost sight of the print.']
    assert seen.current is None


def test_each_break_of_a_watch_ends_it():
    for snapshot, whole, fresh in ((running(OURS), False, True),
                                   (running(OURS), True, False),
                                   (dict(IDLE), True, True),
                                   (running('another-j0a1b2c3d.gcode.3mf'), True, True)):
        seen, screen, _log, _clock = sighting()
        seen.sees(running(OURS), whole=True, fresh=True)
        seen.sees(snapshot, whole=whole, fresh=fresh)
        assert said(screen)[1] == 'The printer connector lost sight of the print.'


def test_another_name_is_a_new_watch_and_a_print_waiting_for_a_person_is_watched():
    seen, screen, _log, _clock = sighting()
    seen.sees(dict(running(OURS), state=pr.PAUSED), whole=True, fresh=True)
    other = 'another-j0a1b2c3d.gcode.3mf'
    seen.sees(running(other), whole=True, fresh=True)
    assert seen.current.name == other and seen.current.ours
    assert said(screen) == ['The print started.',
                            'The printer connector lost sight of the print.',
                            'The print started.']


def test_the_same_name_seen_again_after_an_end_is_a_new_watch():
    seen, screen, _log, clock = sighting()
    seen.sees(running(OURS), whole=True, fresh=True)
    first = seen.current
    seen.sees(ended(pr.FINISHED, OURS), whole=True, fresh=True)
    clock.advance(30)
    seen.sees(running(OURS), whole=True, fresh=True)
    assert seen.current is not first and seen.current.began == clock()
    assert said(screen) == ['The print started.', 'The print finished.',
                            'The print started.']


def test_watching_ours_is_true_only_while_a_print_of_ours_is_watched():
    seen, _screen, _log, _clock = sighting()
    assert not seen.watching_ours()
    seen.sees(running(NOT_OURS), whole=True, fresh=True)
    assert not seen.watching_ours()
    seen.sees(running(OURS), whole=True, fresh=True)
    assert seen.watching_ours()
