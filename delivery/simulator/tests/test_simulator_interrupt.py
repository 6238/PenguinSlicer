"""Ctrl-C stops `python -m simulator` at whatever point it comes and however it was started: the
joined suite stops every simulated printer so."""

import io
import signal

import pytest

from simulator import __main__ as sim_main


class Swallows:
    """Python drops an exception raised while an object is taken down."""

    def __del__(self):
        signal.raise_signal(signal.SIGINT)


@pytest.mark.parametrize('told', ['starting', 'waiting', 'publishing', 'publishing, in code that swallows'])
def test_a_printer_told_to_stop_stops_wherever_it_is(monkeypatch, told):
    rounds, stopped = [], []

    def interrupt_at(point):
        if point == told:
            signal.raise_signal(signal.SIGINT)

    class Printer:
        steps, logins, files, commands, removals, published = [()], [], {}, [], [], []
        mqtt_port, ftps_port, serial, access_code = 1, 2, 's', 'c'

        def start(self, **_ports):
            interrupt_at('starting')

        def step(self):
            return False

        def publish(self, _document):
            interrupt_at('publishing')
            if told == 'publishing, in code that swallows':
                Swallows()

        def stop(self):
            stopped.append(True)

    def sleep(_seconds):
        rounds.append(True)
        assert len(rounds) < 5, 'told to stop, and it went on'
        interrupt_at('waiting')

    monkeypatch.setattr(sim_main, 'SimulatedPrinter', lambda *_a, **_k: Printer())
    monkeypatch.setattr(sim_main.Interrupt.__init__, '__defaults__', (sleep,))
    out = io.StringIO()
    monkeypatch.setitem(sim_main.run.__kwdefaults__, 'out', out)
    monkeypatch.setitem(sim_main.run.__kwdefaults__, 'clock', lambda: 0.0)
    before = signal.getsignal(signal.SIGINT)
    assert sim_main.main(['--step-seconds', '0']) == 0
    assert stopped == [True]
    assert out.getvalue().endswith('  stopped\n')
    assert signal.getsignal(signal.SIGINT) is before


def test_a_printer_started_where_ctrl_c_is_ignored_stops_too(monkeypatch):
    """As a shell without job control starts its background programs."""
    before = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        test_a_printer_told_to_stop_stops_wherever_it_is(monkeypatch, 'waiting')
    finally:
        signal.signal(signal.SIGINT, before)


def test_a_second_ctrl_c_interrupts_a_stop_that_hangs():
    stop = sim_main.Interrupt()
    stop(signal.SIGINT, None)
    assert stop.wait(1)
    with pytest.raises(KeyboardInterrupt):
        stop(signal.SIGINT, None)
