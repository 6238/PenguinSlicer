# The joined suite

The suite that runs the real front server and the real slice service together on one
machine, beside printer delivery's connector and simulated printer, and drives the real wizard
over them in a browser. It is a smoke run of twenty-three tests: each shows what no fast suite can, that
the real parts agree with each other, start, and survive a stop or a restart. Every other
behaviour is tested once, in the fast suite of the component that owns it. What the suite is
for is in the front server's details file,
[The joined suite](../front/README-details.md#running-phase-2-on-one-machine), and in the
architecture's [Keeping it true](../docs/architecture.md#keeping-it-true).

```
make -C together install     # once: this suite's environment, the servers', the wizard's tools and Chromium
make -C together test        # the joined suite, with the slice service's stand-in Orca (runs test-guard and builds the wizard first)
make -C together test-guard  # the Makefile's guard on TESTS, with no server
make -C together test-orca   # the three walks and the deploy command's walk with the real Orca, under the real-Orca lock
make -C together test TESTS=tests/test_browser_printer.py   # part of the suite, with the same limits and Chromium
make -C together test CONNECTOR=<the Rust connector's executable>   # every printer test with the Rust connector, the Prusa's and the executable's too
make -C together connector-dependencies   # the wheels of the connector's pinned dependencies again, after a pin changed (install runs it)
```

The eighteen tests took 85.6 s on an aarch64 Linux machine shared with other work (load about
2.5) on Mon 2026-12-21, after the user documentation; two other whole runs that day took
131.8 s and 201.3 s and failed the same two printer walks of `test_browser_printer.py`: a
plate's nozzle is chosen when the printer first appears in the printers list, and when the
printer's first report has not reached the relay by then the plate is sliced for the printer
type's first nozzle, 0.2 mm standard, against the simulated printer's 0.6 mm High Flow nozzle,
so Send stays off. It is a fault of the page a real user can meet, not of the suite, and waits
in [the plan's backlog](../docs/plans/penguin-slicer-plan.md#a-plates-nozzle-chosen-before-the-printers-first-report).
The seventeen tests before it took 37.85 s by pytest's own figure on an aarch64 Linux machine, no test
over its target (Sun 2026-12-20, after stage 3 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md#3j-joins-browser-and-look);
whether the machine was quiet, and the slowest test, were not recorded); the guard's run,
`10 passed`. Earlier figures, for comparison: the sixteen tests of stage 2 took 40.82 s on Thu
2026-12-17 on an aarch64 Linux machine of 8 processors; the fifteen tests of stage 1, the same day, took
35.15 s on a quiet machine, no test over its target of 10 s and the slowest 4.81 s, and the
walks with the real Orca, `make -C together test-orca`, 13.48 s for their four tests; the
eleven tests of Fri 2026-12-04 took 21 to 23 s,
the slowest the browser's two printer walks, about 4 s and 3.5 s; with the intervals of the run
before them (a second's printer step, a fifth of a second's holds and polls) the suite took
43.5 s, the slowest tests 13.7, 12.0 and 6.9 s; the suite of 96 tests before that took about
1,060 s.

## What the run holds

| Test | What only real processes show |
|---|---|
| `test_walk.py`, upload to download over HTTP | the front server's whole HTTP interface to the slice service agrees, once, on the routes the page reads since stage 1: the table of settings in format 2 (`format=2`), the configuration with `shape=new` (the built-in default merged, `revision` null) and the catalog's entries for it, asked with no Onshape group as the page asks them. It works G-Flex PETG · Standard out as the page does (`joined/plates.py`, `entries_request` and `resolved_profile`: Generic PETG's filament profile for the H2S's 0.6 mm High Flow nozzle, the Orca print settings the row of layers names, G-Flex's filament changes written for the flow) and slices it: the sliced file's summary names `filament_id` PMPE20 with the filament profile "Generic PETG", so the changes reached the slice service's own filament profile, and the front server's `slice_submitted` line names G-Flex PETG, Standard, `dgflex` and `dgflexstd` from the merged configuration |
| `test_restarts.py`, a slice cut off by a crash | a slice service killed mid-slice; the page submits again and slices |
| `test_restarts.py`, a stop drains | a slice service stopped as a deploy stops it ends the waiting slice, refuses new ones and finishes the running one before it exits |
| `test_restarts.py`, collected at start | a slice that ended while the front server was down is collected by the next one, its end time crossing the seam in a form the front server takes |
| `test_log.py`, the last lines at a stop | a stopping slice service exits only once the front server has gathered its last lines, each once |
| `test_browser_walk.py` | the wizard's build in Chromium over the real servers: parts, layout, slice, the layer preview of the stand-in's file, Download's bytes, and the page's report in the log. Since stage 1 it also holds what the page read through the real front server: the table of settings in format 2, with the Orca print settings' values from the catalog's entries passed through from the real slice service (format 2 holds none of its own), and the built-in default's three filaments by their ids. With no printer, the Send step shows its two lines of no printer |
| `test_browser_history.py` (stage 3) | the page's History against the real front server, with servers of its own: a save from a filament's section in the configuration area, its entry in the real history list, the entry's file downloaded under the name the History shows, and that file put back through the real preview and the save with `from_file`; the page and the real front server agree on those four shapes. It has its own servers because it saves the Onshape group's configuration, which the shared walks read as the built-in default (`revision` null): placed at the end of the shared browser walk, it broke `test_walk.py`. Put back by an entry, the filament values and the profile check are pass-throughs or shapes the front server's suite holds to the contract's examples, from which the page's stand-ins are made, so they are not repeated here |
| `test_browser_docs.py` (the user documentation) | on the shared servers, the built wizard's help link from the Parts step's help text (`/docs/parts-step?from=help`) opens a new tab on the real front server's documentation page: its answer carries the page policy; the browser fetches the stylesheet and both pictures under their hashed names, applies the stylesheet (its rules read, the column's `max-width` set) and draws every picture, with no console error; and the front server prints `docs_page` with `page` `parts-step` and `from` `help`. Only a real browser against the real front server shows the content security policy at work; shown failing by hand with `img-src 'none'` in the policy. It reads the printed line, since the shared front server writes its log folder only at its flush or its stop. About 0.3 s of call |
| `test_browser_sign_in.py` | an open page following a slice signs in again by the trip when the front server restarts with a new cookie key, and comes back to the same slice job |
| `test_browser_onshape_sign_in.py` (phase 3) | with the development identity off and the sign-in sent to a stand-in for Onshape on loopback (`joined/onshape.py`, standard library only): Chromium follows the real redirects across two origins, keeps the trip's own cookie by its real path and attributes, and the page opens signed in as the Onshape user; the page's Sign out lands on the signed-out page with nothing sent to Onshape; a refused trip ends on the front server's failed sign-in page, not the wizard's. It found the page's trip, started by a request answered not signed in while signing out, cutting the leaving short and signing the user straight back in (fixed in the wizard, Sat 2026-12-05) |
| `test_browser_onshape_panel.py` (phase 4) | the page in Onshape's panel: the wizard's build in Chromium inside the fake Onshape's page (`onshape/fake/`, served on another port: another origin, the same site), over the real front server signing in and calling Onshape's interface through the stand-in (`joined/onshape.py`, which also answers a pick's calls from the files of `contracts/examples/onshape-interface/`). The front server's Connect page runs the real small script; a real second window makes the trip and its last page tells a real opener; the page loads again as the wizard; a real message crosses from the fake Onshape's page into the frame and back; a click becomes a part on the Parts step with its name and units; then the front server's log folder holds the panel's story, read by the story command, with no token, code, cookie or secret in any line. Its first run found the stand-in's units: the example spacer is in millimetres, and read as inches it was refused as too large |
| `test_deploy_walk.py` (phase 3) | the deploy command's walk ([deploy/README.md](../deploy/README.md#the-walk)) whole against the shared servers: the test identity's cookie made by the front server's own code in a process of its own opens in the running front server, and every request the walk makes, written against a stand-in in `deploy/`'s suite, is accepted and answered as it expects, from who is signed in to the sliced file downloaded and signing out; about 0.2 s. It imports the walk from the checkout, the one module of another project the suite imports |
| `test_printer.py`, the connector's story | over HTTP, the printer connector paired with `POST /api/printer/connectors` and the simulated printer added with `POST /api/printer/printers`, its address with its two ports, then a send naming the printer: the real connector's telemetry reaches the real front server's log folder through the real relay, with the printer's messages, and no secret of any of them is written there, nor the printer's whole serial number (one field set aside, below); and the name the connector wrote on the printer travels back through the relay to the real printer library's delete, removing the printed file from the simulated printer. It plays the scenario `whole_print`, whose printer reports no nozzle: the relay refuses no send for a nozzle not known, which only the page does |
| `test_browser_printer.py`, the walk | from no printer to pairing a printer connector and adding the simulated printer in the Printers section of the configuration area, as a user does, then Send, the share sent, every stage of the print card and the icon, to the card of the last print, with the printer receiving the bytes of the sliced file the front server stored |
| `test_browser_printer.py`, a restart during a print | the relay answers the held syncs at the stop, is restored at the start, and the page's stream comes back with the card's figures kept |
| `test_browser_printer.py`, a second printer | a second simulated printer, started with a serial number of its own, added from the page to the same printer connector, and sent the plate while the first prints. It shows what no fast test can: that the real page, front server, relay and printer connector agree on which printer a send goes to across real processes, each send's line naming its printer; that the serial number typed in Chromium reaches the printer connector's settings file and no state bucket record or front server line; and that no access code is in any file of the log folder or on the printer connector's screen. Its first runs found a print followed on one printer holding Send off on every printer, fixed in the wizard. Each half's rules of several printers are held by the fast suites against fakes of the other, and their orderings by printer delivery's |
| `test_browser_printer.py`, a printer connector moved to Only me | paired and given its printer in the Onshape group's configuration, then moved on its own screen: the real page, front server, relay and printer connector agree on the move, the printer connector goes on by itself with the token for Only me, and a send made there reaches the simulated printer |
| `test_browser_printer_unreachable.py`, a printer whose access code changed | the real printer connector, logging in with the real printer library, meets the simulated printer started again with another access code (its `--access-code`), and its case reaches the real page through the real relay; the access code typed into the field of the printer's screen in the Printers section reaches the real printer connector through the front server and a held sync, is tried at the printer and taken, and the icon turns Free; no line of the front server's log folder, none of the connector's screen and none of its log file holds it. Its first run found the front server's log withholding every result of a change, the relay's lines naming each value by its name (`access_code`): the log now writes a result word there as it is. Its one real wait is the printer library's own first reconnection after the printer's restart, a second at most |
| `test_browser_camera.py`, the printer's camera | the browser decodes and draws the bytes the real printer connector took out of the simulated camera's video and sent through the real relay; the light goes on at the printer for the picture and off again; the front server's log folder holds no picture and no access code. No fast test runs both the camera's reader and a browser's decoder. Its one real wait is the second the printer connector gives the camera once the light is on. Then a warning about the build plate: a picture taken from the print card, **Ignore and continue** with its question, and the simulated printer goes on. No fast test has the real relay hold the page's answer to a picture the real printer connector took and to the pause it read itself |
| `test_browser_prusa.py`, a Prusa | a simulated PrusaLink beside the simulated H2S: the page adds the Prusa, a plate of PETG goes from the H2S to it, and it is sent, followed and stopped. Only here does the real connector take the G-code out of the file the real slice service stored, and do the page, the catalog and the relay name each model alike: once for an MK3S+ and once for an MK4S, which has PrusaLink in its firmware. It runs only with `CONNECTOR`, since the Python connector has no Prusa |
| `test_connector_file.py`, `connector.py` downloaded and run | the wheel the real front server packs from the checkout holds everything the connector needs to run, and the real `uv` takes the real front server's file and wheel route: `pair` asks nothing and shows a code, and `run` pairs through the page's request, from the fetched code; no printer is added (the fast tests run the connector from its source folder, and `uv` over a toy package) |
| `test_connector_executable.py`, the Rust connector's executable downloaded and run | the connector version that `pack.py` writes, the front server's loading and answers, and the executable's own download, check and change of place agree with each other, and the program so installed prints. Each is tested in its own suite against a stand-in for the others. It runs only when the run is given an executable (`CONNECTOR=`), and is skipped otherwise |

**An open finding.** The second printer's test failed once, run first in its session (seed
2657675428, Thu 2026-12-17): after the slice, its Send button read "Send to Bench H2S" and
stayed off for 60 s. It passed alone and in two later runs, one of them the whole suite. The
cause is not found: what keeps Send off is the printer choice's own refusal, the view being
built, a filament source to choose or a send in flight, and that failure's message showed
none of them. The wait before the press names the Send step's state in its message, so a next
failure says which. The test is not retried.

**The simulated printer's certificate names its serial number.** The simulated printer's
certificate is self-signed, so its issuer is its own serial number, which the printer
connector's certificate line carries into the log folder; the H2S's issuer is believed to be
Bambu Lab's own. The two tests that search the log folder for a serial number set that one
field aside. Until the simulated printer's issuer is made like the H2S's, or the printer
connector stops passing on an issuer equal to the serial number, a log folder of a simulated
printer holds its whole serial number in that line.

A test is added here only for something no faster test can show; name what it shows before
adding it. A behaviour already held by a fast test is not repeated here.

## No real waits

No test's length is set by a production timer. Every interval of the components' own that a
test would wait through is a setting, and the run sets it to a small fraction of a second;
production keeps its defaults. A short real wait here and there, as a process starts or a
line reaches a log, is fine in these few tests that run real processes, and a passing run
prints under a hundred lines.

| Interval | Default | In the run | Setting |
|---|---|---|---|
| The page's batches of lines in Onshape's panel | 2 s | 0.05 s | front server, `PENGUIN_PANEL_LINES_S`, written into the page it serves |
| The front server's gathering of the slice service's lines, which a stopping slice service waits for | 5 s | 0.05 s | front server, `PENGUIN_LOG_GATHER_S` |
| The relay's hold of an idle connector's sync | 55 s | 0.5 s | front server, `PENGUIN_RELAY_HELD_WAIT_S` |
| The page's asks of the printer's status | 10 s | 0.2 s | front server, `PENGUIN_PRINTER_POLL_S`, written into the page it serves |
| The page's first wait before it tries a failed request again or opens a closed progress stream again, as across a restart of the front server | 1 s, doubling | 0.05 s, doubling | front server, `PENGUIN_RETRY_FIRST_WAIT_S`, written into the page it serves |
| The page's loop guard's ceilings (not a wait: raised because the intervals above make the page ask far more often than a person's page does) | 300 requests of one path, 60 messages, 300 lines of one kind a minute | twenty times those | front server, `PENGUIN_LOOP_GUARD_TIMES`, written into the page it serves |
| The connector's offer of its pairing code | 6 s | 0.2 s | connector, `run --pairing-offer-seconds` |
| The connector's look at the printer and at the relay's answers (its loop's tick) | 1 s | 0.02 s | connector, `run --tick-seconds` |
| The connector's sync while it takes a delivery job | 1 s | 0.05 s | connector, `run --sync-taking-seconds` |
| The connector's look at the printer after the start command | 2 s | 0.02 s | connector, `run --start-poll-seconds` |
| The connector's sync while the printer prints | 10 s | 0.05 s | connector, `run --sync-printing-seconds` |
| The connector's longest wait after a relay that says it is stopping | 10 s | 0.05 s | connector, `run --restart-jitter-seconds` |
| The connector's first wait after a request that failed, as while the front server restarts | 5 s, doubling | 0.05 s, doubling | connector, `run --retry-seconds` |
| The simulated printer's step between two status documents of a print | 3 s | 0.1 s | simulated printer, `--step-seconds` |
| The simulated printer's reading of an upload, padded to 8 MB | as fast as it comes | 32 MB a second, about a quarter of a second | simulated printer, `--upload-bytes-per-second` |

The front server's are in `joined/servers.py` (`FRONT_INTERVALS`), the connector's in
`joined/printer.py` (`OFFER_S`, `CONNECTOR_INTERVALS`), the simulated printer's there too
(`STEP_S`) and in `tests/test_browser_printer.py` (`PACE`). Each setting is held to its default
and to the figure given by a fast test in its component. The connector's are settings for the
suites only: its help shows none of them, and every person's connector runs at the defaults
([the decision](../docs/plans/2026-12-04-printer-after-first-prints/decisions-while-building.md)). The simulated printer's step is several
of the connector's looks long, so that every stage of a print reaches the relay and the print
card.

The three that repeat for as long as a test runs (the relay's hold, the page's asks, the
offers) are not the shortest that would work: at 0.05 s each they kept the processors busy with
requests that carried nothing new, and the tests took more than twice the processor time. News
ends a hold at once, so no test waits a hold out.

At these rhythms a connector with a print going syncs about twenty times a second, a page asks
the printer's status five times and a connector offers its pairing code as often: past the relay's counts a minute (120
syncs, 120 asks of the status, ten offers from one address and 60 from all). Those counts are a floor that would
otherwise keep an interval long, so the run raises them instead, with the front server's
`PENGUIN_RELAY_RATE_LIMITS`; production keeps the relay's own.

**No limit of real time.** A component gives up on another after so many seconds: the printer
connector on a printer whose last report is 15 s old, the relay on a connector silent for 40 s, the
page on a request with no answer in 15 s. Beside a joined test those limits would measure the
machine. So each component runs through `joined/unhurried.py`, which takes its limits out of its
source as Python loads it, and the front server serves a copy of the wizard's build whose page has
none. The list of limits is there; `tests_guard/test_unhurried.py` holds that each is still where
the list says. Each limit's rule and figure is tested in its component, on a clock the test moves.
The downloaded `connector.py` (`tests/test_connector_file.py`) runs as a user's does but for the limit
on `uv`'s fetch of its code; the test only pairs it, which no other limit changes.

A stop sent to the front server the moment its start line is written, a failure the joined suite
once found, is held by the front server's fast suite with the real signal and no second process
(`front/tests/test_server.py`), not here.

**A target for each test, reported, never failed.** A test that takes longer than 10 s
(`slow_test_s`, `pyproject.toml`), its own servers' start-ups included, passes, and the run names it
at the end (`SLOW: …`). The start of the servers the run shares, and of Chromium, falls in
whichever test runs first. Confirm a finding on a quiet machine, with `make -C together test` and
nothing else running; if the test is over the target there too, it waits on something real: find
the wait and give its component a setting. The run also prints its ten slowest tests.

## How it runs

The tests that stop or restart no server and change no Onshape group's configuration (the walk
over HTTP and the walk in the browser) share one slice service and one front server, started
once for the run. Each other test starts its
own from their start commands, each on a port the system chooses and with fresh folders under
the test's own temporary folder, and stops them at its end. The suite reaches the components
only through their start commands, their HTTP interfaces, the folders it gave them and the
wizard's built page, never by importing their code.

- **The slice service** runs with the slice service's stand-in for Orca
  (`slice/tests/fake_orca.py`), through a small wrapper the suite writes and names in
  `PENGUIN_SLICE_ORCA`. The wrapper reads the stand-in's mode from a file at each slice, so
  a test says how the next slice goes (sliced, or held until the test lets it go) without
  starting the slice service again; the shared slice service's mode is set to sliced before
  each test. A test marked `keep_sliced`, and the shared slice service always, also has the
  wrapper keep a copy of each sliced file the stand-in writes, to compare with a download. A
  test can have the wrapper pad each sliced file to an exact size (`joined/pad_sliced.py`, one
  more member of the archive, stored), so that an upload to the simulated printer lasts long
  enough for its share sent to be seen. The stand-in's own alarm, which
  ends it 25 seconds after it starts, is off: a slice held for the test is held until the test
  lets it go.
  A restart starts a new slice service process on the same port.
- **The front server** runs with the development identity, a cookie key the suite makes (so
  a restart signs nobody out, unless a test changes the key), a relay key given the same way
  (so a restart keeps the connector's token), a state folder, a log folder, the run's
  intervals and a folder of page files: a one-line page for the HTTP tests, the wizard's build
  (`wizard/dist/`) for the browser tests and the shared front server.
- **The page** (`joined/page.py`) drives the front server's routes over HTTP as the wizard
  does: the trip that signs in, the current group, the page's version and the wizard's mark
  on each request, and the progress stream read as the browser reads it. It reads the
  configuration both ways: with `shape=new`, the table in format 2 and the catalog's entries,
  as the page of stage 1 reads them (`test_walk.py`), and in format 1, as a page of before
  reads it, for the tests whose point is elsewhere (the restarts, the log, the connector's
  story) and for the walk over HTTP with the real Orca, which slices the format 1
  configuration's first profile. The deploy command's walk reads the configuration in format 1
  with its own code. For the printer it pairs a printer connector with
  `POST /api/printer/connectors`, adds a printer with `POST /api/printer/printers` (an addition
  id of the page's form, `c` and sixteen hexadecimal digits) and sends naming the printer.
- **The wizard** (`joined/browser.py`) is the real one, in Chromium through Playwright for
  Python, headless, drawing in software. A test acts as a user does and reads the wizard's
  state only to know when a step has settled.
- **The simulated printer and the connector** (`joined/printer.py`) run from printer
  delivery's environment (`make -C delivery install`, which `install` runs): the simulated
  printer on two ports the system chooses, found by the line naming them, keeping each file
  it receives for the test to compare with the sliced file. Its `address`, typed as the IP
  address when it is added, is `127.0.0.1:<mqtt>,<ftps>`, the address with its two ports,
  which the printer connector takes only from a PenguinSlicer that is not hosted; its serial
  number and access code are read from the line it prints at its start.
  `SimulatedPrinter(serial=)` starts one with a serial number of its own (`--serial`), since
  two simulated printers of the default serial number cannot be added to one printer
  connector. A test plays the scenario its `scenario` mark names: the browser tests play
  `nozzle_new_form`, a whole print whose printer reports its 0.6 mm High Flow nozzle as the
  H2S does (a printer whose nozzle is not known keeps the page's Send off), and
  `test_printer.py` keeps `whole_print`, its send being checked by the relay alone. The
  connector's `pair` asks nothing and shows its code, its `run` stopped by Ctrl-C (`SIGINT`);
  a printer is added to it from the page, never by a command.
  A test marked `upload_rate` has the simulated printer read an upload at that many bytes a
  second (`--upload-bytes-per-second`), with the sliced file padded to 8 MB, larger than the
  kernel's buffers on loopback hold, so that the share sent is seen. A test that must
  see a stage of an upload or of a print holds it there before the send
  (`SimulatedPrinter.hold_upload`, `hold_print` and `hold_end`, the simulated printer's
  `--hold-upload-while` and `--hold-while`) and lets it go on the event it waits for
  (`let_upload`, `let_end`): the page is told only the latest report, so a stage that passes
  while the page or the connector is slow is never seen. The restart during a print lets it go
  once the new front server has the connector's sync of the print going and the page's
  stream, since the print's few steps are shorter than a restart. The connector's
  screen holds only what a person needs, with everything else in its log file; a joined test
  waits on the screen (`Connector.wait_for`) for a line the screen has, such as the pairing's,
  and reads no log file.
- **The printer connector's file** (`tests/test_connector_file.py`, `joined/printer.py`'s
  `FetchedConnector`). A front server that is not hosted writes into `connector.py` the
  address the file was downloaded at, so the test uses the suite's ordinary front server, on
  a port the system picks and told no address. The file is downloaded with no cookie and run with
  this machine's `uv` (0.8.14 or later), which fetches the connector's code from the front
  server. `uv` reaches nothing but loopback: `make -C together install` writes the wheels of
  the connector's five pinned dependencies and of theirs into `together/.connector-wheels/`
  (the target `connector-dependencies`, the one step that reaches the package index), and
  the test gives `uv` that folder in place of the index (`UV_NO_INDEX`, `UV_FIND_LINKS`), a
  cache of the test's own and the suite's interpreter. Run `make -C together
  connector-dependencies` again when a pin of the connector's changes.
- **The Rust connector** (`make -C together test CONNECTOR=<path>`, `joined/printer.py`'s
  `ProgramConnector`). `CONNECTOR` names the Rust connector's executable, built for this
  machine and this suite (`make -C delivery/connector-rust for-joined` writes `out/for-joined`):
  the released code with the feature `test-build`, which lets the suite take its limits of real time
  out (`PENGUIN_CONNECTOR_LIMITS=off`), as `joined/unhurried.py` does for the Python connector.
  The file that users get cannot be told so, and is refused. Every test that uses a
  printer connector then uses that one, from a copy, since the executable can replace its own
  file; `test_connector_file.py` always uses `connector.py`. Without `CONNECTOR` they use the
  Python connector. `tests/test_connector_executable.py` gives a front server a connector
  version made of that file by the build workflow's `pack.py`, and downloads it from there.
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
  pairing a printer connector and adding a printer are done in the Printers section of the
  configuration area as a user does them (`pair_and_add`, `add_in_the_printers_section`), and
  Send is pressed once the wait for it, whose message names the Send step's state, sees it on
  (`press_send`).

Every wait is on an event: a line a server writes when it listens or when something
happens, a report on a progress stream, a process ending, the page reaching a state it is
asked about on each animation frame. No wait has a limit of time. A test in which nothing can move
any more is ended by `test_support/slow_and_stuck.py`, which says what was waited for
(`joined/waits.py`). Each server's output is kept in `slice.log` and
`front.log` in the test's temporary folder, which pytest prints when a test fails.

**Limits.** Each server has an address-space limit of 4 GB that the suite gives it
(`JOINED_SERVER_AS_BYTES`); pytest itself has none, since Chromium cannot start under one. The
real-Orca run gives none, since the slice service sets Orca's own.

**A run cut off leaves nothing behind.** Each server is started in one place
(`joined/processes.py`, `Running`), which names it to the run's keeper (`joined/keeper.py`): one
small process that reads a pipe only the run holds open. When the run is gone, whatever ended it
(a kill, memory running out), the pipe ends and the keeper kills every server
still named, with all it started. `tests_guard/test_keeper.py` cuts a run off and sees nothing
left.

**The 3D views draw in one test,** the walk of `tests/test_browser_walk.py`, marked `draws`. In the
others WebGL's draw calls do nothing (`DRAWS_NOTHING`, `tests/conftest.py`), as in the wizard's
own browser tests, where what the views draw is tested: Chromium draws in software here, and
each page's first drawing takes about two seconds of a processor.

## Where the tests are

| Folder | What |
|---|---|
| `joined/` | The fixtures: the servers, the page, the wizard in the browser, the printer's processes, the plates |
| `tests/` | The joined suite, `make -C together test`: the HTTP tests, and the browser tests (`test_browser_*.py`) |
| `tests_guard/` | The fast tests of the suite's own guards (`make -C together test-guard`): that a run cut off leaves no server behind, and the Makefile's guard on `TESTS` (ten dry runs of `make -n`, under a second), which `make -C together test` runs before the joined run: no word of `TESTS` can make pytest collect `tests_orca/` and run the real Orca without its lock |
| `tests_orca/` | The three walks with the real Orca, `make -C together test-orca`: over HTTP, in the browser to a download, and in the browser from pairing to a finished print on the simulated printer; beside them the deploy command's walk ([deploy/README.md](../deploy/README.md#the-walk)) with the real Orca, which slices its tiny part in about 0.2 s; the browser walks are marked `keep_sliced`, the wrapper running the pinned Orca as its child and keeping a copy of the sliced file to compare with the download and with the file the printer received (`SliceService.sliced_files`, which leaves out the sliced file of the slice service's start-up slice). The printer walk (`test_real_orca_printer.py`) pairs a printer connector and adds the simulated printer through the Printers section with the joined suite's helper (`pair_and_add`), the printer playing `nozzle_new_form` |
| `look_printer_walk.py` | The walk from pairing to a finished print with a picture of each step, against the five processes run by hand ([its pictures](../docs/orchestration/printer/look/final/index.html)) |
