"""`python -m simulator --hold-while FILE` and `--hold-upload-while FILE`: the print waits at the
step FILE names, and an upload once it received the bytes FILE names, while FILE exists, so that a
joined test decides by an event when each goes on."""

import io

import pytest

from simulator import __main__ as sim_main
from simulator.__main__ import HeldUploads, print_held

STEP = ('document', {'print': {}}, None)


@pytest.mark.parametrize('said, held', [('', [1]), ('1', [1]), ('3', [3])])
def test_the_print_waits_at_the_step_the_file_names_while_it_exists(tmp_path, said, held):
    hold = tmp_path / 'hold'
    hold.write_text(said)
    assert [left for left in range(5) if print_held([STEP] * left, str(hold))] == held
    hold.unlink()
    assert not [left for left in range(5) if print_held([STEP] * left, str(hold))]


def test_without_the_setting_nothing_waits():
    assert not print_held([STEP], None)


def test_an_upload_waits_once_it_received_the_bytes_the_file_names(tmp_path):
    hold, now = tmp_path / 'hold', [100.0]
    clock = HeldUploads(str(hold), 10, clock=lambda: now[0])
    hold.write_text('50')
    assert clock() == 100.0
    now[0] = 103.0
    assert clock() == 103.0                 # 30 bytes received
    now[0] = 900.0
    assert clock() == 105.0                 # 50 bytes, and no more
    hold.unlink()
    assert clock() == 900.0
    hold.write_text('50')                   # held again: the next upload, from its own start
    now[0] = 950.0
    assert clock() == 950.0
    now[0] = 990.0
    assert clock() == 955.0


def played(monkeypatch, hold=None, step=lambda: True, rounds=20):
    """What a simulated printer with one step left did in `rounds` seconds of the clock, a
    status document due every three; `hold`, a file, is removed after ten."""
    done, now = [], [0.0]

    class Printer:
        steps, logins, files, commands, removals, published = [STEP], [], {}, [], [], []
        mqtt_port, ftps_port, serial, access_code = 1, 2, 's', 'c'

        def start(self, **_ports):
            pass

        def stop(self):
            pass

        def publish(self, document):
            done.append(('report', document))

        def step(self):
            if not step():
                return False
            done.append(('end', self.steps.pop()))
            return True

    class Rounds:
        def wait(self, _seconds):
            now[0] += 1.0
            if now[0] == 10.0 and hold is not None:
                hold.unlink()
            return now[0] > rounds

    monkeypatch.setattr(sim_main, 'SimulatedPrinter', lambda *_a, **_k: Printer())
    monkeypatch.setattr(Printer, 'steps', [STEP])
    sim_main.run('whole_print', mqtt_port=0, ftps_port=0, step_seconds=3.0, out=io.StringIO(),
                 stop=Rounds(), clock=lambda: now[0],
                 hold_while=None if hold is None else str(hold))
    return done


def test_a_print_whose_end_waits_goes_on_reporting_until_it_may_end(tmp_path, monkeypatch):
    """A printer silent past the connector's FRESH_REPORT_SECONDS is one lost sight of: so was a
    print held through a slow restart of the front server."""
    hold = tmp_path / 'hold'
    hold.write_text('')
    assert played(monkeypatch, hold) == [('report', {})] * 2 + [('end', STEP)]


def test_the_first_step_waits_too_which_the_printer_plays_at_the_start_command(tmp_path):
    hold = tmp_path / 'hold'
    hold.write_text('10')
    started = []

    class Rounds:
        def wait(self, _seconds):
            [printer] = started
            if len(printer.started) == 0:
                printer.start_at_screen('a.gcode.3mf')
                assert len(printer.steps) == 10 and printer.status['gcode_state'] == 'IDLE'
                hold.write_text('9')
                return False
            return len(printer.steps) == 9

    sim_main.run('whole_print', mqtt_port=0, ftps_port=0, step_seconds=0.0, out=io.StringIO(),
                 stop=Rounds(), clock=lambda: 0.0, ready=started.append, hold_while=str(hold))
    assert started[0].status['gcode_state'] == 'PREPARE'


def test_a_print_paused_on_a_warning_goes_on_reporting(monkeypatch):
    assert played(monkeypatch, step=lambda: False, rounds=10) == [('report', {})] * 3
