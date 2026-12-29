"""A user moves from the Python connector to the Rust connector and back, with one settings
folder: each starts where the other stopped, on its token and its printer, and a start whose
outcome was not known at the change is decided by the other, never sent twice.

Only the two test builds in one folder show it: the files each writes are held to the other's
one by one in the Rust project's tests, not a run on them. It needs the Rust test build in
`PENGUIN_TEST_CONNECTOR`; the build workflow runs it on Mac and Linux."""

import itertools

import pytest

from harness import ProcessShop, program, python_connector, wire
from link_faults import ConnectorDied
from test_start_decided import KILL_POINTS, PrinterModel, drive_with_deaths

pytestmark = pytest.mark.skipif(
    wire.named_program() is None, reason='PENGUIN_TEST_CONNECTOR names no Rust test build')

PYTHON, RUST = 'python', 'rust'


class MovingShop(ProcessShop):
    """Each new process is the other connector's."""

    def __init__(self, tmp_path, first):
        self._kinds = itertools.cycle([first, RUST if first == PYTHON else PYTHON])
        self.ran = []
        super().__init__(tmp_path, points=KILL_POINTS)

    def new_connector(self, instance=None):
        self.ran.append(next(self._kinds))
        self._start = (python_connector() if self.ran[-1] == PYTHON
                       else program(wire.named_program()))
        return super().new_connector(instance)

    def finished(self, job_id):
        """The job's last report, once it has ended and the printer is free again."""
        assert drive_with_deaths(self, 3600, lambda: self.final(job_id)), self.logged[-30:]
        assert drive_with_deaths(self, 1800, lambda: self.printer._snapshot['state']
                                 not in ('running', 'paused')
                                 and self.status()['state'] == 'free'), self.status()
        return self.report(job_id)


def die():
    raise ConnectorDied()


@pytest.mark.parametrize('point', [None, *KILL_POINTS])
@pytest.mark.parametrize('first', [PYTHON, RUST])
def test_a_change_of_connector_and_back_goes_on_with_the_pairing_the_printer_and_the_start(
        tmp_path, first, point):
    """`point`: where the start stood when the connector ended; None, at rest."""
    shop = MovingShop(tmp_path, first)
    with shop:
        model = PrinterModel(shop, print_seconds=60)
        shop.online()
        token, delivered = shop.config.token, len(shop.link.delivered)
        for change in (1, 2):
            assert shop.finished(shop.send())['state'] == 'done'
            if point is None:
                shop.process.close()
                shop.restart_connector()
            else:
                # The printer shows the print only once the other connector runs.
                model.show_after = 200
                commands = len(shop.printer.commanded)
                shop.at_point(point, die)
                job = shop.send()
                report = shop.finished(job)
                model.show_after = 0
                # The other connector read the note of the start and took it up.
                assert (point == 'gate') != any(
                    line.startswith('an earlier run of this connector') and job in line
                    for line in shop.logged)
                if point in ('sent', 'marked'):
                    assert report['state'] == 'done', report
                    assert len(shop.printer.commanded) == commands + 1
                else:
                    assert report['error']['code'] == 'delivery.start_timeout', report
                    assert len(shop.printer.commanded) == commands
            assert len(shop.ran) == change + 1
        assert shop.finished(shop.send())['state'] == 'done'
        assert model.overlaps == []
        assert len(set(shop.printer.commanded)) == len(shop.printer.commanded)
        # Nobody paired it again.
        assert shop.config.token == token
        assert not [path for _, path in shop.link.delivered[delivered:]
                    if path == '/printer/connector/pair']
