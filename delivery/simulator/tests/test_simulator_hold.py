"""`python -m simulator --hold-end-while FILE`: the scenario's last step (a print's end) waits
while FILE exists, so that a joined test decides by an event when the print may end."""

import io

from simulator import __main__ as sim_main
from simulator.__main__ import end_held

STEP = ('document', {'print': {}}, None)


def test_the_last_step_waits_while_the_file_exists(tmp_path):
    hold = tmp_path / 'hold'
    hold.write_text('')
    assert end_held([STEP], str(hold))
    hold.unlink()
    assert not end_held([STEP], str(hold))


def test_only_the_last_step_waits(tmp_path):
    hold = tmp_path / 'hold'
    hold.write_text('')
    assert not end_held([STEP, STEP], str(hold))
    assert not end_held([], str(hold))


def test_without_the_setting_nothing_waits():
    assert not end_held([STEP], None)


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
                 hold_end_while=None if hold is None else str(hold))
    return done


def test_a_print_whose_end_waits_goes_on_reporting_until_it_may_end(tmp_path, monkeypatch):
    """A printer silent past the connector's FRESH_REPORT_SECONDS is one lost sight of: so was a
    print held through a slow restart of the front server."""
    hold = tmp_path / 'hold'
    hold.write_text('')
    assert played(monkeypatch, hold) == [('report', {})] * 2 + [('end', STEP)]


def test_a_print_paused_on_a_warning_goes_on_reporting(monkeypatch):
    assert played(monkeypatch, step=lambda: False, rounds=10) == [('report', {})] * 3
