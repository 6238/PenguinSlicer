# The joined suite

The suite that runs the real front server and the real slice service together on one
machine, and drives the real wizard over them in a browser, outside the components' fast
suites. What it is for and what it must cover are in the front server's details file,
[The joined suite](../front/README-details.md#running-phase-2-on-one-machine), and in the
architecture's [Keeping it true](../docs/architecture.md#keeping-it-true).

```
make -C together install     # once: this suite's environment, the two servers', the wizard's tools and Chromium
make -C together test        # the joined suite, with the slice service's stand-in Orca (builds the wizard first)
make -C together test-orca   # the three walks with the real Orca, under the real-Orca lock
make -C together test TESTS=tests/test_browser_printer.py   # part of the suite, with the same limits and Chromium
make -C together test-connector-file   # connector.py from the real front server, run with this machine's uv (needs the package index)
```

From phase 5 it also runs printer delivery's two processes beside them: the front server
running printer delivery's real relay, the real connector and the simulated printer, over HTTP
(`tests/test_printer.py`) and with the real wizard in Chromium (`tests/test_browser_printer.py`,
from pairing in the printer details to a finished print and the common cases around it), and one
walk with the real Orca (`tests_orca/test_real_orca_printer.py`). It is built against the
simulated printer and unproven at the H2S
([The printer on one machine](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)).

## How it runs

Each test starts a slice service and a front server of its own from their start commands,
each on a port the system chooses and with fresh folders under the test's own temporary
folder, and stops them at its end. It reaches the two only through their start commands,
their HTTP interfaces, the folders it gave them and the wizard's built page, never by
importing their code.

- **The slice service** runs with the slice service's stand-in for Orca
  (`slice/tests/fake_orca.py`), through a small wrapper the suite writes and names in
  `PENGUIN_SLICE_ORCA`. The wrapper reads the stand-in's mode from a file at each slice, so
  a test says how the next slice goes (sliced, refused by Orca, held until the test lets it
  go) without starting the slice service again; a test marked `keep_sliced` also has the
  wrapper keep a copy of each sliced file the stand-in writes, to compare with a download.
  The stand-in writes each instance's name and place into the G-code, so the sliced files of
  two plates differ by their bytes: the tests of a plate changed during or after its slice
  check that the download is the changed plate's sliced file, never the out-of-date one.
  A test can also have the wrapper pad each sliced file to an exact size
  (`joined/pad_sliced.py`, one more member of the archive, stored), so that the limit on a
  sliced file is tried across the seam: a file of exactly 52,428,800 bytes is done and
  stored, one byte more is the slice service's own failure (`tests/test_limits.py`).
  The stand-in ends itself 25 seconds after it starts whatever it was asked to do, so a slice
  held for the test is let go by then at the latest: that slice then fails as an Orca that
  died, and the test sees a failed slice, not a held one. No test holds a slice longer than
  about 16 seconds. A restart starts a new slice service process on the same port; should
  another process take that port in the moment between the two, the new slice service exits
  saying it cannot listen there, and the test fails at once with that line.
- **The front server** runs with the development identity, a cookie key the suite makes (so
  a restart signs nobody out, unless a test changes the key), a state folder, a log folder and
  a folder of page files: a one-line page for the HTTP tests, the wizard's build
  (`wizard/dist/`) for the browser tests.
- **The page** (`joined/page.py`) drives the front server's routes over HTTP as the wizard
  does: the trip that signs in, the current group, the page's version and the wizard's mark
  on each request, and the progress stream read as the browser reads it.
- **The wizard** (`joined/browser.py`) is the real one, in Chromium through Playwright for
  Python, headless, drawing in software. A test acts as a user does (the file chooser, the
  buttons, advanced settings' fields, the layer bar, Download) and reads the wizard's state only
  to know when a step has settled. The page runs on its own clock, since the servers are real
  processes with no fake clock.

- **The simulated printer and the connector** (`joined/printer.py`) run from printer
  delivery's environment (`make -C delivery install`, which `install` runs): the simulated
  printer on two ports the system chooses, found by the line naming them, keeping each file
  it receives for the test to compare with the sliced file; the connector's `pair` answered on
  its standard input as an administrator answers it, its `run` stopped by Ctrl-C (`SIGINT`)
  and started again from the same home. The front server is given a relay key, as it is
  given its cookie key, so a restart keeps the connector's token. A second user of the
  development group is a cookie the front server's own code seals with the suite's cookie
  key (`joined/seal_cookie.py`, run with the front server's Python). Three timers of the
  connector's are real and are waited for as events: its offer of the pairing code, every 6 s
  with no option (`joined/printer.py`'s `OFFER_S`), the test of a code typed across a restart
  holding the connector up across it; its sync every 10 s while a print runs; and its telemetry every 10 s and at
  its stop. A test marked `upload_rate` has the simulated printer read an upload at that many
  bytes a second (`--upload-bytes-per-second`), with the sliced file padded to 8 MB, so that the
  share of a plate sent is seen rising. One timer of the relay's is waited through: a print goes
  quiet 40 s after the connector's last word.
- **The connector's screen and its log file** (`tests/test_printer.py`). The connector's
  screen holds only what a person needs; a test waits on a screen line with
  `Connector.wait_for`, and on any other line in its log file (`logs/connector.log` in its
  home) with `Connector.wait_for_logged`, woken by each change of the file (inotify, in
  `joined/file_changes.py`), never polled. Covered: every line of a real run's screen dated,
  naming no route, delivery job or file; one line for the front server's silence and one for
  its end across a restart; and a `pair` refused at the login (a wrong access code), read
  back from the log folder as the connection check's six `connection_checked` reports.
- **The printer connector's file** (`tests/test_connector_file.py`). A front server not told
  its address refuses `/connector.py` with its sentence (in `test`). The rest, marked
  `connector_file` and run only by `make -C together test-connector-file`: a front server
  told its address (`FrontServer(with_its_address=True)`: started on a port the system picks,
  stopped, started again on that port with `PENGUIN_BASE_URL`) and handing out a scratch copy
  of `delivery/connector/`; `connector.py` downloaded with no cookie and run with this
  machine's `uv` (`joined/printer.py`'s `FetchedConnector`), which pairs and prints, picks up
  the changed code after the front server restarts, and runs its copy with a dated line when
  the front server is stopped. It needs `uv` 0.8.14 or later and the public package index, or
  `uv`'s cache, for the connector's five pins. First run, Fri 2026-12-04, `uv` 0.8.14 on an
  aarch64 Linux machine with the index reached and the cache warm: 3 passed in 17 s.
- **The connector's story in the log** (`tests/test_printer.py`): every event of connector
  telemetry's first set that the four processes can produce arrives in the front server's log
  folder, named in the test with the test that makes it (`ACROSS`): starting, pairing and
  connecting to the printer; every stage of a delivery job, each with its id; the printer lost,
  each try failing and the printer found again; the relay out of reach across a restart; a
  failed fetch (the sliced file removed before the connector fetches it); a failed upload (the
  scenario `upload_refused`); an exception raised in the connector on purpose (a folder where its
  note of a start command is written, so the write raises and no start is sent); the connector
  running late (stopped with `SIGSTOP` in the wait between two passes of its loop while the
  simulated printer sends four status documents 2.5 s apart, `Connector.hold_up`); the
  connector unpaired; the connection check's reports; and the connector's `note` reports of
  each smaller step of a delivery job. The two it cannot (`computer_slept`, `reports_dropped`) are named with the
  reason (`NOT_ACROSS`), and a test holds the two lists to printer
  delivery's own list of the first set (`delivery/relay/tests/fixtures/telemetry/events.json`,
  read as data). No secret, and no folder of the connector's computer, is in any line.
- **No connector of the previous version.** The joined test of a connector of the previous
  version against the real front server was retired with the connector's rename, since the
  names on the wire changed with no old form kept and no version had been released. Old and
  new together are tested again with abilities, in printer delivery's suite and through the
  front server; a joined test against the real front server is not built
  ([the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
  "Old and new together").
- **The printer in the browser** (`joined/wizard_printer.py`): the icon's word and the print
  card's model are kept by the page itself as they change (`watch`, `seen`), so that a test can
  say they followed a delivery job through every stage without having looked at each moment;
  pairing is done in the printer details as a user does it. Across a restart of the front
  server during a print, every Printing card the page draws, from the percent shown before
  the stop to the end of the print, has a percent: the card keeps its last figures until the
  connector's next sync brings new ones.

- **The queue, sizes, the last lines at a stop, nested parts and the Send step's link:** one slice running and four
  waiting, the fifth told the slicer is busy, unchanged by the front server
  (`tests/test_failures.py`); a part refused by the front server from 7,864,321 bytes with the
  slice service's own report, "7.5 MB" counted in megabytes of 1,048,576 bytes, and the largest
  part's size let through to the slice service; a stopping slice service that exits only once
  the front server has gathered its last lines, every one of them then in the front server's
  log folder, each once (`tests/test_log.py`); the shared plates of nested parts answered by the
  real slice service as the contract expects, and three corners nested by hand that the
  wizard shows green and the slice service slices, then one moved too close that the wizard
  holds back and the slice service refuses for the same pair (`tests/test_nesting.py`); and,
  in the walk, a slicing card with no time left and no word of an expected time, and the Send
  step's one-line message with its link to the pairing instructions when no printer is paired
  (`tests/test_browser_walk.py`).

Every wait is on an event: a line a server writes when it listens or when something
happens, a report on a progress stream, a process ending, the page reaching a state it is
asked about on each animation frame. Behind each is a backstop (`joined/waits.py`, 60 s) that
fails the test, naming what it waited for. Each server's output is kept in `slice.log` and
`front.log` in the test's temporary folder, which pytest prints when a test fails.

**Bounds.** The run has a time limit on pytest's own process, and each server an
address-space limit of 4 GB that the suite gives it (`JOINED_SERVER_AS_BYTES`); pytest itself
has none, since Chromium cannot start under one. The real-Orca run gives none, since the
slice service sets Orca's own.

## Where the tests are

| Folder | What |
|---|---|
| `joined/` | The fixtures: the two servers, the page, the wizard in the browser, the plates |
| `tests/` | The joined suite, `make -C together test`: the HTTP tests, and the browser tests (`test_browser_*.py`) |
| `tests_orca/` | The three walks with the real Orca, `make -C together test-orca`: over HTTP, in the browser to a download, and in the browser from pairing to a finished print on the simulated printer; the browser walks are marked `keep_sliced`, the wrapper running the pinned Orca as its child and keeping a copy of the sliced file to compare with the download and with the file the printer received |
| `look_printer_walk.py` | The walk from pairing to a finished print with a picture of each step, against the five processes run by hand ([its pictures](../docs/orchestration/printer/look/final/index.html)) |
