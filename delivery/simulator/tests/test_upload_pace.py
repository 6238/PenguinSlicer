"""The simulated printer's paced upload (`--upload-bytes-per-second`): an upload over loopback
read no faster than the figure, so that the joined suite and a person trying it by hand see a
plate's share sent while it is on its way. No socket and no clock: the data connection is a
list of chunks, and the clock is moved by the waits the printer asks for."""

import pytest

from simulator.__main__ import main as simulator_main
from simulator.printer import SimulatedPrinter


class Chunks:
    """The data connection of an upload: `recv` gives each chunk in turn, then b''."""

    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.asked = []

    def recv(self, size):
        self.asked.append(size)
        return self.chunks.pop(0)[:size] if self.chunks else b''

    def unwrap(self):
        return self

    def close(self):
        pass


class Pace:
    def __init__(self):
        self.now = 100.0
        self.waits = []

    def clock(self):
        return self.now

    def wait(self, seconds):
        self.waits.append(round(seconds, 6))
        self.now += seconds


def test_a_paced_upload_is_read_at_the_rate_given():
    pace = Pace()
    printer = SimulatedPrinter('whole_print', upload_bytes_per_second=1000, clock=pace.clock,
                               wait=pace.wait)
    data = Chunks([b'a' * 500, b'b' * 1500, b'c' * 1000])
    assert printer._receive(data, {}) == b'a' * 500 + b'b' * 1500 + b'c' * 1000
    # 500 bytes due at 0.5 s, 2000 at 2 s, 3000 at 3 s: the whole upload took 3 s.
    assert pace.waits == [0.5, 1.5, 1.0]
    assert pace.now == pytest.approx(103.0)
    assert max(data.asked) <= 16384


def test_an_upload_not_paced_is_read_whole_with_no_wait():
    pace = Pace()
    printer = SimulatedPrinter('whole_print', clock=pace.clock, wait=pace.wait)
    data = Chunks([b'a' * 70000])
    assert printer._receive(data, {}) == b'a' * 65536 + b''
    assert pace.waits == []


def test_a_stopped_printer_stops_waiting_at_once():
    pace = Pace()
    printer = SimulatedPrinter('whole_print', upload_bytes_per_second=1, clock=pace.clock,
                               wait=pace.wait)
    printer._stopping.set()
    assert printer._receive(Chunks([b'x' * 10]), {}) == b'x' * 10
    assert pace.waits == []


@pytest.mark.parametrize('bad', ['0', '-5', 'fast', '1.5'])
def test_the_command_refuses_a_rate_that_is_not_a_whole_positive_number(bad, capsys):
    with pytest.raises(SystemExit):
        simulator_main(['--upload-bytes-per-second', bad])
