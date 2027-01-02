# The printer connector as one executable

This Rust project builds PenguinSlicer's printer connector as one file a person downloads and
starts, with nothing to install. [Its design](../../docs/specs/2026-12-22-rust-connector-design.md)
says why and what it is to be, and [its plan](../../docs/plans/2026-12-23-rust-connector-plan.md)
in which steps.

It brings itself up to date, pairs, prints, stops, answers a warning, takes a picture, says what is in the way of
a printer that does not answer, and says how it stands (`status`). It serves Bambu Lab's printers, and Prusa's by
[PrusaLink](#a-prusa-printer).
[Set up a printer](../../docs/user/pages/set-up-a-printer.md#run-the-printer-connector-the-first-time)
tells a person how to install it.

## Commands

| Command | What it does |
|---|---|
| `make install` | Fetches the libraries of `Cargo.lock` once. It is the only one of these that reaches the network, but for `make build` |
| `make test` | The fast suite, in random order, in about ten seconds once built. `SEED=<n>` runs one order again |
| `scripts/harness.sh` | Printer delivery's tests of the relay and the connector together, run with the test build. Needs `uv` and its packages |
| `make for-joined`, then `make -C ../../together test CONNECTOR=$PWD/out/for-joined` | The joined suite with this connector, without its limits of real time |
| `WRITE_RECORDED=1 make test` | Writes the [records](#the-records) again from what the connector now says |
| `make lint` | The formatter's and the linter's check, a warning being a fault |
| `make build` | This computer's file in `out/here`, built as the released files are |

The compiler's version is in `rust-toolchain.toml` and is taken by `rustup` when it is missing.
In a place several agents share, set `RUSTUP_HOME`, `CARGO_HOME` and `CARGO_TARGET_DIR` to folders
outside the home folder and the checkout, and `CARGO_BUILD_JOBS` to a small number.

## What the parts are

| File | What it holds |
|---|---|
| `src/commands.rs`, `src/typed.rs` | The commands and their options, the order of a start, and how a sentence names the program as it was typed |
| `src/joined.rs` | `run`: every part made and joined, the held sync and the looking each with a runner of its own, and the order of the end: the run loop, the pictures, the links, the last reports |
| `src/pair.rs`, `src/status.rs` | The other two commands |
| `src/version.rs` | The code id and the build time, in one stamp that the build puts into the file |
| `src/settings.rs` | Reading `config.toml` in every form a connector version wrote it |
| `src/settings_writer.rs`, `src/paths.rs`, `src/pairing.rs`, `src/last_connection.rs` | Writing the settings folder's files, in the same bytes as every connector version. The settings file has one writer |
| `src/relay_client.rs`, `src/relay_client/over_https.rs` | Everything asked of and sent to PenguinSlicer, over an interface, and that interface over HTTPS |
| `src/printer_link.rs`, `src/printer_report.rs`, `src/print_names.rs` | The picture of one printer, merged from its messages, and the commands sent to it |
| `src/starting.rs` | What a run makes for each printer, its link and its looking, and what it reports of its own start and stop. The test build makes them with the same code |
| `src/telling.rs`, `src/screen.rs`, `src/log_file.rs`, `src/dates.rs` | What the connector says: the screen, the log file, and a report of each note |
| `src/telemetry.rs`, `src/watches.rs`, `src/computer.rs` | The reports to PenguinSlicer, what becomes one only over time, and what they say of the computer |
| `src/printer_messages.rs` | The printer's messages, held until PenguinSlicer has them |
| `src/secrets.rs` | Every secret seen, and lines, reports and messages cleaned of them |
| `src/retrying.rs` | The waits between tries |
| `src/abilities.rs` | What this connector says it can do |
| `src/run_lock.rs` | The lock on `run.lock`, which allows one run in a settings folder |
| `src/update.rs`, `src/swap.rs` | The update: asking, downloading, checking and trying the new file, then putting it in the place of the one that runs |
| `src/trial.rs` | What a new program does and says before it is put in place, and how the old one reads it |
| `src/update_when_idle.rs` | The update of a connector that runs: hearing of a newer program, when to take it, and what a failure does. `RunLoop::busy` says what a restart would cut |
| `src/interrupt.rs` | Ctrl-C and the system's word to end, before the connector runs and while it does |
| `src/ports.rs`, `src/fakes.rs` | What the run loop needs from outside itself, as interfaces, and a fake of each for the tests. [The plan for the port](../../docs/plans/2026-12-23-rust-connector-port-plan.md#the-interfaces-fixed-first) says who implements which |
| `src/printer_values.rs` | What is known or believed of a printer: every message whole, limits, waits and names, each marked seen, believed or a choice. `tests/fixtures/printer-values.json` holds the same values, and the tests hold the two together |
| `src/limits.rs` | The limits on real waits, for the network, a printer and another program, and how the tests take them away |
| `src/timing.rs` | The connector's own intervals, with the options of `run` the help does not show |
| `src/faults.rs` | A panic on a thread of its own, told or handed to the thread that waits |
| `src/system.rs` | The computer's clock, threads and chance, and where a panic happened |
| `src/connections/` | The connections to a printer. `secure.rs` is the only file that names the TLS library, and gives a connection only once the certificate has named the printer's serial number (`certificate.rs`), so the access code goes to no other device. `status_port.rs` is a small MQTT client that never sends a command twice, `file_port.rs` the visits to the file port, `port.rs` the two as one interface, and `announcements.rs` hears a printer announce itself |
| `src/connections/prusalink.rs`, `src/connections/prusalink_http.rs`, `src/prusalink_report.rs` | A Prusa's PrusaLink as the same interface as `port.rs`: what is asked and sent, the HTTP under it with its digest signing, and a report made of PrusaLink's answers in the form of the other printers' |
| `src/sliced_file.rs` | The G-code taken out of a sliced file, which is what PrusaLink prints |
| `src/connection_check.rs` | The six steps of the connection check with their sentences, and the check of a printer to be added |
| `src/camera_reader.rs`, `src/chamber_light.rs`, `src/camera_pictures.rs` | A picture from the printer's camera, the light turned on for it and put back, and the asks PenguinSlicer makes |
| `src/looking.rs` | What is done while a printer does not answer: the probe, the search, following the printer to another address once its certificate names the serial number, a changed address or access code, and the file of the last connection. One `Looking` for each printer, and one `Searcher` for them all |
| `src/outage.rs` | An outage, and which of the eight cases it is |
| `src/observe.rs`, `src/system_check.rs` | What the computer sees of its network, by each system's own tools. No shell takes part. On Windows no tool is in the connector's window, where one that just ended would take a Ctrl-C with it (`swap::spawn_apart`). What a tool did not say, or said in words that are not known, is said to be not read. `observe/this_computer.rs` is the one place that reaches the network, and its test reads this system's own tools |
| `src/connection_change.rs` | A changed address or access code, tried before it is kept |
| `src/python_json.rs` | JSON as Python's `json` writes it: a space after each comma and colon, and ASCII only. A printer is sent the bytes an H2S was seen to take |
| `src/wire.rs`, `src/bin/connector-test-build.rs` | The test build, which speaks the plan's [wire](../../docs/plans/2026-12-23-rust-connector-plan.md#the-wire) with the harness. It is behind the feature `test-build`, and no released file holds it |
| `scripts/build.sh`, `scripts/pack.py`, `scripts/identity.py` | One system's file, the joining of the three into a connector version, and which code a checkout is |
| `scripts/shipped.py` | Holds every built file to having nothing of the feature `test-build`, the variable `PENGUIN_CONNECTOR_LIMITS` included |
| `tests/` | The programs run whole against a server on loopback, on Python's standard library, and the test build started by the harness of printer delivery's tests. `test_connections.py` drives the connections, through `programs/connections.rs`, against printer delivery's simulated printer and camera, whose certificates `openssl` makes, `test_network.py` a printer that goes away and is found again, through `programs/looks_at_a_network.rs`. `test_prusalink.py` drives a Prusa's connection against printer delivery's simulated PrusaLink. `test_pictures.py`, `test_outages.py` and `test_reports.py` hold what the connector says to [the records](#the-records) |

## A Prusa printer

- **It has a settings file of its own,** `prusa-printers.toml`, one `[[printers]]` for each with `printer`, `pairing`,
  `name`, `address`, `username`, `password`, `serial` and `model`. An earlier printer connector
  reads `config.toml`, writes it whole and knows of no other file, so it leaves the Prusas where they are. An entry of
  another pairing than `config.toml`'s is not served, and is dropped at the first sync PenguinSlicer answers.
- **Which PrusaLink it is** is told from its answer to `GET /api/version`, never from the model: with `original` the
  Raspberry Pi's of an MK3S+, without it a printer's own. The storage's name (`local` or `usb`), and how BUSY, FINISHED
  and STOPPED read, follow from it
  ([the design](../../docs/specs/2026-12-29-prusa-filaments-and-models-models.md#how-built-in-prusalink-differs)).
- **Every answer PrusaLink gives is passed on** as a printer's message, with the text of a refusal, an upload's length
  and time, and the storage asked after a refused upload.
- **Nothing of a Prusa is sent to a PenguinSlicer that does not list the ability `prusa_link`.** The printer and its
  results are kept, and named once it does.
- **PrusaLink's answers are written once,** in `../tests/fixtures/prusalink-answers.json`, which the simulated PrusaLink
  serves and the tests of the report read. Each is marked as read in PrusaLink's source or believed.
- **The password goes only into the digest's hash.** Neither it nor an `Authorization` header is in a line, a
  report or a message; `tests/test_whole.py` looks through all of them.

## The update while it runs

PenguinSlicer names the program it serves in every answer
([the contract](../../contracts/connector-relay.md#the-update-of-a-connector-that-runs)), so the connector asks
nothing more to hear of a newer one. It takes it after a wait drawn from 0 to 10 minutes, in the steps of the update at a
start: the signature, download, check, try, rename, start. On a Mac and on Linux the new program takes over the process; on Windows the
old one starts it in the same window and waits for it to end.

**It is idle** when it is paired, PenguinSlicer answers, no sync is on its way, nothing is untold, and none of these
holds, each noted as `update_put_off` with its `why`:

| `why` | What goes on |
|---|---|
| `delivery` | A delivery job waits, runs or is being cancelled, or its result is not yet with PenguinSlicer |
| `start` | The printer has not yet shown whether it took a start |
| `warning_answer` | An answer to a warning or a stop waits, or its result is not yet with PenguinSlicer |
| `printing` | The printer's last word was neither idle, finished nor failed, also when it has been silent since, or how a print ended is untold |
| `connection` | The connector looks for a printer on the network, or tries a changed address or access code |
| `addition` | A printer is being added or checked |
| `picture` | A picture is being taken, or the light put back |
| `settings_not_saved` | The settings could not be written, so a restart would lose them |

A file is removed from a printer on the main loop's own thread, which is also the one that updates, so none is ever cut.

**The trial** (`src/trial.rs`), the same at a start: before the new program is put in place, the old one starts it once,
beside itself. With its own code the new one reads the settings, writing nothing and taking no lock, and has one
answer from PenguinSlicer, whose signature it accepts. Only one that did both is put in place. When it had no answer, the old one asks PenguinSlicer
itself: without an answer either, PenguinSlicer is away, and the update is tried again later. With one, the new program is
tried once more, and then it fails by itself.

**When it fails,** the connector goes on as it is, and says so once for each newer program:

| What failed | What follows |
|---|---|
| The signature, the download, PenguinSlicer's answer, the disk, or a new program that did not answer in time | Tried again after an hour, then after twice as long each time, up to a day |
| The new program by itself: in its trial, or when it does not start in the place of this one | Not tried again until the connector is restarted |
| PenguinSlicer does not serve the program it named, as while a deploy has two front servers | Nothing is said, and it is asked for again after 10 minutes. The second time it is a failure as in the first row |

A program that was fetched and waits for an idle moment is dropped when PenguinSlicer names another. One that
starts and then ends by itself is not put back: the connector stays stopped, as after the update at a start.

The log has `update_noticed`, `update_put_off`, `update_taken` and `update_failed`, with the codes and the reason.

## The signature of an update

The printer connector installs an update only when the owner has signed it
([the contract](../../contracts/connector-relay.md#a-connector-version)). `src/signed.rs` checks the
signature with the library `minisign-verify`; the code here holds no cryptography of its own. What decides is
the signed statement alone: its code id, its build time, and the size and SHA-256 of this system's file. The
file is held to them before it is started for its trial.

**`public-keys.txt` is the one place for the public keys,** one a line, and any one of them suffices. The
program is built with them, and the front server and the deploy command read the same file. A key is the second
line of minisign's `.pub` file, made with `minisign -G -E`, and begins `RW`. `scripts/shipped.py` refuses a
released file while there is no key in `public-keys.txt`, or when the file does not hold each of them, or when it
knows the setting by which the tests give a made-up key. So no release can be built without a key.

**To change the key,** add the new public key beside the old one and release. Sign that connector
version with the old key. Take the old key out only once a connector version signed with the new one is offered:
the front server and the deploy command hold what is offered to the keys of `public-keys.txt`. A printer
connector that was off meanwhile knows the old key alone; whoever runs it downloads the program again.

## Rules the code keeps

- **The update is the one part a later connector version cannot mend** in a program that is already
  on somebody's computer, with reading the settings and taking the lock, which come before it.
  They stay small, and a change to them needs a test of each way it can fail.
- **No secret leaves in a line, a report or a printer's message.** Each is known to `Secrets` before it is
  used: `RelayClient` adds what passes through it, `Teller` what the settings hold, and `Tell::add_secret`
  a new access code. A new pairing code is added before it is said. Only the screen shows it.
- **A failed update never stops the connector.** It says why in one line and goes on as it is.
- **An answer never keeps the connector from starting.** Ten seconds of silence, two minutes for
  all of an update's questions and downloads, or one byte more than the size named end it.
- **One start makes at most one update.** The new program is started with
  `PENGUIN_CONNECTOR_FROM_UPDATE` set, and asks nothing. While it runs it takes only a program of another code that
  says itself it was built later ([the update while it runs](#the-update-while-it-runs)), so no chain of updates comes back to where it was.
- **These never change their form,** since programs already downloaded read them: what `version` and
  [the trial](../../contracts/connector-relay.md#a-connector-version) print; the answer of
  `/connector/current`; and the download addresses. Each file has one name there, in the statement and in the build
  (`signed.rs`, `FILE`); the front server alone keeps the former one of `windows.exe`, for the programs that
  [ask for it](../../contracts/wizard-front-server.md#the-former-name-of-windowsexe). That answer names a system
  whose program could not be built this time under `earlier`, with the code of its own that it is of, and the update takes it from there.
- **A file is never written over.** The old program is renamed aside, and removed at the start
  after.
- **Every form of the settings a connector version wrote stays readable.** `tests/fixtures/settings/` holds each
  form with the reading expected of it, and `tests/fixtures/settings-written/` what is written back.
- **A settings folder that another connector changed has lost nothing.** `tests/fixtures/handed-on/` holds one as it
  was written, as another program then changed it, and as it is written after that.
- **No lock is held while an interface of `src/ports.rs` is called,** but for the few it names. The
  harness runs a whole pass of the main loop inside one such call.
- **What a command to a printer rests on is aged by `Clock::since`,** never by `now` alone, which stands
  still while a Linux computer or a Mac sleeps
  ([How a start is decided](../README-details.md#how-a-start-is-decided)).
- **The run loop runs on real threads in `src/run_loop/tests/threads.rs`,** put in order by signals. A
  lock held too long, or not at all, shows only there.
- **A fault nobody foresaw ends no more than what it was in.** A panic is caught where the work was given, told as the
  report `error` with its module and line, and the connector goes on. A thread that no runner started tells its own
  (`src/faults.rs`): one of a printer's connection ends that connection, which is then made anew. The screen says
  once a run that something went wrong, and its words are cleaned of secrets.
- **Every request to PenguinSlicer has an end,** also when its answer comes a byte at a time (`Request::whole_s`):

  | Request | In all | Why |
  |---|---|---|
  | An ordinary one | 20 s, and a second for each 16 KB sent | The run loop and Ctrl-C wait for one at most |
  | The reports | 10 s, and the same for what is sent | One with the printer's messages may be of 1 MB, so up to 74 s on a slow line |
  | The held sync | 75 s, and the same | PenguinSlicer holds it on purpose. It has a thread of its own, which nothing waits for at the end |
  | A sliced file | No end, 20 s for each piece | A large file on a slow line takes long. A cancel and a stop end it at the next piece, and it ends at the size the job names |
- **A window that Windows opened for this program alone stays open** when the program ends with a
  fault, until Enter is pressed. After Ctrl-C it closes.
- **An interval is an option the help does not show.**
- **No test passes or fails by how long it took,** however slow the computer. Every limit on a real wait goes through
  `src/limits.rs`, and in the tests one of a second or more is none: always in the modules' own tests, and in a
  program of the feature `test-build` with `PENGUIN_CONNECTOR_LIMITS=off` in its environment, as `tests/programs.py`
  and the joined suite give it. The most that a report's age may be is such a limit too. The file that users get does not know that variable (`scripts/shipped.py`). A test of a
  limit gives a short one, of that wait alone, for something that never comes, and expects what is the same
  whenever it passes. A rule about time is tested on `FakeClock`, or by a function that is given the moment. A
  test's own wait is for an event and has no limit. `tests/run.py` names a test that took over 5 s, which passes, and on
  Linux ends one in which nothing could run for a minute; it ends what that test started too. On Mac and
  Windows it ends none, and the log says where a test stood once it had run for a minute. Each run begins with its
  order's number.

## The records

`tests/fixtures/recorded/` holds what the connector said in three groups of tests, and each test holds it to that:

| Folder | What is played |
|---|---|
| `pictures/` | Every scenario of the simulated printer, and messages no printer sends: the picture made of each message |
| `outages/` | A night of outages on a network of each system, and outages drawn by chance: what is found, told, written and said in a sync |
| `reports/` | Each event once, events drawn by chance, and a long silence: the reports, the screen and the log file |

A record's first line names the steps it is of, and each line after it gives a step's number and only what that
step changed. A long text or list is cut to its beginning, its length and a digest. `tests/recorded.py` writes and reads
them. A change meant to change what the connector says writes them again with `WRITE_RECORDED=1 make test`, and the
difference git then shows is part of what is reviewed.

## Which code a file is of

`scripts/pack.py` writes into `version.json` the code id and `abilities`, the names in `src/abilities.rs`, by which
PenguinSlicer knows what a connector version can do before any runs.

The code id is the first twelve digits of git's hash of this folder at a commit:
`git rev-parse <commit>:delivery/connector-rust`. Any change in this folder, this page included,
gives a new one, and so a new connector version. The build time is the time of the last commit
on the first-parent line that changed the folder. Neither depends on the computer that builds.

[The build workflow](../../.github/workflows/connector.yml) calls `scripts/build.sh <system>
--release` on a computer of each system and then `scripts/pack.py`. A job beside them runs `scripts/harness.sh` on a Mac and on Linux; it installs
Python packages, so it makes no released file. The workflow starts for a change to any file the tests here read,
which `tests/test_workflow.py` holds. A run builds the commit it runs at and no other. For a build of `main`, one more job has GitHub attest `version.json`
(`gh attestation verify`), which the owner's script checks before it signs. The files themselves are signed with
nobody's name; `scripts/build.sh` has the place for it.

## Seen and believed

**Seen** on GitHub's computers on Wed 2026-12-23
([the run](https://github.com/6238/PenguinSlicer/actions/runs/51291028035), of a pull request): the
whole fast suite passes on macOS 15 (Apple's own processor), Windows Server 2022 and Ubuntu 24.04, and
each released file starts there and says its code id. Two tests of folder modes are left out on
Windows, which has none, and one of Ctrl-C in a program that waits runs on Windows alone.

| System | What was seen |
|---|---|
| Each | The update: the new program takes the old one's place and runs with what was typed; every failed update leaves the old one. A program that holds the lock keeps the connector out, and the reverse |
| Windows | A running program can be renamed. It cannot be deleted, so the one set aside goes at the next start. A server that is not there takes two seconds to be refused, so that start waits four |
| Mac | A program with its stamp changed runs again once signed with nobody's name. A file that begins as a Mac program and is none was handed to `/bin/sh` by Rust's usual way of starting a program, and ended with the shell's status 126. The connector now has the system start it, which refuses it (`swap::never_by_a_shell`) |

**Seen** there on Fri 2027-01-01, on all three systems: a paired connector that runs takes a newer program, and that
one the next, with its printer; one that does not start leaves the connector running. On Windows each such update leaves one waiting
process, and the file set aside, until the connector is next stopped and started.

A Mac program, one for both kinds of processor, is 3.4 MB (1.9 MB in its zip), the Windows one 2.0 MB
and the Linux one 2.2 MB.

**Seen** at the H2S on Mon 2026-12-28, with the Windows program on Windows 11, on a settings folder another
connector had written: it connected without a new pairing; the status port took TLS 1.3
(`TLS_AES_256_GCM_SHA384`) and the file port TLS 1.2 (`ECDHE-RSA-AES256-GCM-SHA384`); three camera pictures
arrived, none needing the light; a print was sent, paused twice on a warning, was resumed twice, and finished.

**Not yet seen** at a printer: a stop, Try again and Ignore and continue from PenguinSlicer, the light turned on
for a picture, and any printer but the H2S. No Prusa printer
was seen: all of PrusaLink is read in its source or believed. What else is believed is marked in
`src/printer_values.rs` and `src/camera_reader.rs`.

**Believed** of the program:

- that the update while it runs works in a connector started at a sign-in, with no window;
- that the trial has its answer over HTTPS: the tests' PenguinSlicer is on loopback, without it;
- that the Mac file runs on Apple's Intel computers and on macOS 11, and the Windows file on Windows 10;
- what a browser, Gatekeeper, SmartScreen or a virus scanner does with the file, and that any look they take
  at a new program is shorter than the 30 seconds it is given;
- that `CLOCK_BOOTTIME` on Linux and `CLOCK_MONOTONIC` on a Mac go on in a sleep, and Windows' own
  monotonic clock too, as their documentation says. The wall clock stands in if one does not;
- that a Mac keeps no quarantine on a file the connector downloaded itself;
- that the window opened by a double-click on Windows stays open after a fault: no test can open one;
- that a double-click starts it on a Mac and on Windows, and that a shortcut in Windows' Startup folder and a
  Mac's login item do at a sign-in, as the documentation says.
