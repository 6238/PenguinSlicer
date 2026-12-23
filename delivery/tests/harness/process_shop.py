"""`ProcessShop`: link_faults.py's `Shop` whose connector is a process on the wire (wire.py).

The relay, the link with its faults, the stand-in printer, the page's calls and the clocks
are `Shop`'s own. What differs is what a connector is: a process, started from the settings
folder `tmp_path`, that is killed when it dies and leaves only its files behind. The printer
is always heard as messages (`ShopLibrary`), and the connector makes its own picture of them.

`second_connector()` starts another process with the same pairing beside the first.

`at_point(point, action)` runs `action` once, at the next kill point of that name, one of
the `points` the shop was made with; an action that raises `ConnectorDied` ends the process
there."""

import shutil

from penguin_delivery_connector import start_record
from penguin_delivery_connector.config import ConnectorConfig, save_config

import connector_fakes
from harness import wire
from harness.connector import Connector, Messages, SettingsFile
from link_faults import BASE, JOB_SLEEP_LIMIT_SECONDS, Shop
from service_fakes import CONNECTOR

#: The start rules' figures (README-details.md, "How a start is decided"), as every connector
#: has them unless `seconds` says otherwise. test_harness.py holds the Python connector to them.
START_SLOW_SECONDS = 60.0
START_SETTLE_SECONDS = 300.0
#: Other figures the tests count from, the Python connector's held to them the same way: how
#: often it syncs, at first and while the printer prints; and the age a report may have for a
#: start, and for a warning answer.
SYNC_INTERVAL = 5.0
SYNC_PRINTING_SECONDS = 10.0
FRESH_REPORT_SECONDS = 15.0
WARNING_REPORT_SECONDS = 3
#: How long a connector waits between two looks at a printer that is not free.
PRINTER_POLL_SECONDS = 5.0


class ProcessShop(Shop):
    """`seconds` are the settings of time of `open`, `rand` its numbers, `start` how a
    connector's process is started (wire.py) or the class that is one instead
    (in_process.py), `connector_clock_offset` how far both clocks of
    the connector's computer are off."""

    def __init__(self, tmp_path, *, rand=(0.5,), whole_after=0, seconds=None, start=None,
                 points=(), new_codes=(), record=None, guard_s=wire.GUARD_SECONDS,
                 connector_clock_offset=0.0):
        self.seconds = dict(seconds or {})
        self.start_slow_seconds = self.seconds.get('start_slow_seconds', START_SLOW_SECONDS)
        self.start_settle_seconds = self.seconds.get('start_settle_seconds',
                                                     START_SETTLE_SECONDS)
        self._start = start or wire.chosen_connector()
        self._new_codes = list(new_codes)
        self._record = record
        self._guard_s = guard_s
        self._points = dict.fromkeys(points)
        self._clock_offset = connector_clock_offset
        self.printer_id = None
        self.process = None
        #: The connector's part about its printer in its last sync; None before the first.
        self.synced = None
        #: Every process this shop started, the running one last.
        self.processes = []
        path = str(tmp_path / 'config.toml')
        save_config(ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR, path=path))
        super().__init__(tmp_path, rand=list(rand), whole_after=whole_after,
                         connector_clock_offset=connector_clock_offset)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.process.end()
        return False

    def computer_sleeps(self, seconds):
        """The connector's computer slept for so long: its wall clock went on, and the clock the
        connector waits by stood still (Linux, macOS). Below zero, somebody put the clock back."""
        self._clock_offset += seconds

    # -- the connector ---------------------------------------------------------------------

    def new_connector(self, instance=None):
        assert instance is None, 'a process makes its own instance name'
        if self.process is not None:
            self.process.end()
        self.config = SettingsFile(str(self.tmp_path / 'config.toml'))
        self.heard = Messages(self, self.printer, self.whole_after)
        self.process = self._process(self.heard, self.tmp_path, list(self._points))
        return self.process

    def second_connector(self):
        """Another connector with this one's pairing, as a copy of its settings folder on a
        second computer makes: a process beside the first, with a connection of its own to
        the printer."""
        home = self.tmp_path / 'second'
        home.mkdir()
        shutil.copy(self.tmp_path / 'config.toml', home)
        second = self._process(Messages(self, self.printer, self.whole_after), home, [])
        self.loops.append(second)
        return second

    def _process(self, heard, home, points):
        sleep = connector_fakes.SleepBound(self.job_sleep, 'the shop connector',
                                           seconds=JOB_SLEEP_LIMIT_SECONDS)
        process = (self._start if isinstance(self._start, type) else Connector)(
            home, self.link, now=self.mono, wall=lambda: self() + self._clock_offset,
            sleep=lambda seconds: sleep(seconds), printers=[heard], new_codes=self._new_codes,
            rand=self.rand, seconds=self.seconds, points=points, at_point=self._point,
            said=self.logged.append, sends=self._sends, start=self._start,
            guard_s=self._guard_s, record=self._record)
        self.processes.append(process)
        return process

    @property
    def start_record_path(self):
        """The note of a start of the shop's printer."""
        return str(self.tmp_path / f'start-{self.printer_id}.json')

    def save_note(self, *, job_id, remote_name, phase=start_record.SENT):
        """Put a note of a start in the connector's settings folder, as an earlier process of
        it would have left one."""
        start_record.save(self.start_record_path, job_id=job_id, remote_name=remote_name,
                          printer=self.config.printer_serial, phase=phase, wall=self)

    def at_point(self, point, action):
        """Run `action` once, at the next kill point `point`; when it returns `fail`, the
        note cannot be written there."""
        assert point in self._points, point
        self._points[point] = action

    # -- what it asks ----------------------------------------------------------------------

    def _sends(self, path, body):
        if path == '/printer/connector/sync' and body.get('printers'):
            self.synced = body['printers'][0]

    def _point(self, point, file):
        assert file == self.start_record_path, file
        action, self._points[point] = self._points[point], None
        return action() if action is not None else None
