# The Rust connector: the plan for the parts built now

This plan builds the parts of
[the Rust connector's design](../specs/2026-12-22-rust-connector-design.md) that do not depend on
the camera's and the warnings' changes to the Python connector, written Wed 2026-12-23. It cuts them
into two units that two agents build at the same time, and fixes the interface between them first.
The port of the run loop and the rest is planned once those changes have merged.

The design's terms hold. In addition:

- The **harness** is the test code that runs a connector as a process and plays the clock, the
  relay's transport and the printer to it.
- The **wire** is the exchange of lines between the harness and that process, fixed
  [below](#the-wire).
- The **test build** is a connector that speaks the wire: for Python a module of the harness, for
  Rust a second program of the Rust project that is never released.

| Unit | Delivers | Branch |
|---|---|---|
| A, the harness | The harness, the Python test build, and `test_start_decided.py` passing through them | `build/rust-harness` |
| B, the program and its way to a user | The Rust project, the build workflow, the deploy command's part, the download addresses | `build/rust-program` |

Both branch from `feature/rust-connector`. Each works in a worktree of its own.

## The wire

Each side writes one JSON object a line, in UTF-8. The harness writes to the process's standard
input and reads its standard output, which carries nothing else. Standard error is free text,
shown when a test fails. An unknown key is ignored; an unknown `do` or `ask` ends the process with
status 70, so a mistake is seen at once.

There are four kinds of line:

| Key | From | Meaning |
|---|---|---|
| `do` | harness | A command. Answered by one `done` |
| `done` | process | The command of that `n` is finished |
| `ask` | process | A question. The process goes no further on that path until its `answer` |
| `answer` | harness | The answer to the question of that `n` |

A fifth, `tell`, from the process, needs no answer. `n` counts up from 1 on each side, apart.

**The stack rule.** While a question is unanswered, the harness may send a command. The process
carries it out whole, with questions of its own, and answers `done` before the first question is
answered. This is how the main loop goes on while a job waits: the job asks `sleep`, the harness
moves the clock and sends `tick` inside it. At most four commands are open at once. A process must
therefore hold no lock of its state while it asks. Both test builds
do all of this on the one thread that reads the wire.

Three questions are asked by a connector that may hold the lock of its sync answers: `stop`,
`answer_warning` and `ask_report`. The harness sends no command before their answer, and fails the
test that makes it. Nor does it send one inside the six questions about the network.

**The clock.** Every `do` and every `answer` carries `now` (seconds, monotonic, a float) and `wall`
(seconds since 1970). Between two of them time stands still, and the process reads no other clock.
`wall` moved further than `now` is a sleep of the computer (`ProcessShop.computer_sleeps`).

**The printer's events.** Every `do` and every `answer` also carries `events`, what the connected
printers did since the last line, in order; the key is left out when there is nothing. An event is
`{"printer": <serial number>, …}` with `"connected": true`, `"connected": false` or
`"message": {…}`, the last a whole message of the printer's report topic as the printer sends it.

Four more say what a connection goes through and how a message came. A test that does not ask for
them never sends them:

| Event | What it says |
|---|---|
| `"connecting": true` | A try to connect begins |
| `"failed": <reason>`, with `detail` and `next_try_s` | The try failed, the reason one of `refused`, `timeout`, `no_route` and `access_code`. The next begins with another `connecting` |
| `"connected": false` with `why` | The connection was lost, in the words of the connection's own end. `"connected": true` may carry `tls_version` |
| `"raw": <base64>` | A message as its bytes, for one that is not a JSON object, or whose bytes the test compares |

- **When they are read:** as soon as the process reads the line, once it has taken the line's
  clock, and before it begins the command or goes on from the answer. An event that comes with a
  line while another is still being read is read after that one. So both connectors make their
  picture of the printer from the same messages at the same moments, and the code that reads
  messages is under test too. A message's age counts from the line that brought it.
- **Whose they are:** a printer's events begin with the answer to `connect` for it, and end when the
  process tells `disconnect`. An event of any other printer is a mistake.
- **When the harness gathers them:** as it sends the line, after whatever an answer did.

### Commands

| `do` | Carries | What the process does |
|---|---|---|
| `open` | `wire` (1), `home`, `code`, `new_codes`, `rand`, `seconds`, `additions`, `points`, and what a test turns on: `held_sync`, `reports`, `network` | Starts a connector from the settings folder `home`, as `run` does. Sent once, first |
| `tick` | | One pass of the main loop |
| `addition` | | Runs the next check of an added printer that is held; `done` carries `ran`, true or false |
| `held` | | Carries out the held sync that waits to be asked; `done` carries `ran`, true or false |
| `close` | | Stops as Ctrl-C does, then ends with status 0 |

- `code` is the pairing code offered first and `new_codes` the ones after it, so a test knows them.
- `rand` is a list of numbers from 0 to 1, given out in turn and begun again at its end.
- `seconds` replaces settings of time by the run loop's names in lower case: `start_slow_seconds`,
  `start_settle_seconds`, `leftover_end_seconds`, `printer_wait_seconds`,
  `warning_report_wait_seconds`. A name left out keeps its value.
- `additions` is `at_once` or `held`.
- `points` lists the kill points to ask about. None is asked about by default.
- `held_sync` true turns the held sync on, as `run` has it. A pass of the main loop that begins one
  only sets it aside, and the command `held` sends it: its question is an `http` whose body has
  `hold`. While that is unanswered the harness sends the passes that `run`'s main loop goes on making.
  Left out, or false, an idle connector syncs at its rhythm.
- `reports` turns the reports on, with the printers' messages that go with them: `{"boot": …,
  "platform": {"os": …, "os_version": …, "machine": …, "runtime": …}}`, what the reports and the syncs say of
  this start and its computer. They go as `run` sends them, as an `http` of
  `/printer/connector/telemetry`. The first is `connector_started`, with how the earlier start ended from
  the file `running` in `home`; `close` sends the last. Their waits draw from `rand` too.
- `network` turns the looking at the network on, with the changes of a printer's address and access code:
  `{"os": <the system's name>}`, whose tools the connector then asks for. Every look is one of the questions
  below, on the thread that reads the wire, and moves the clock by what it takes. The connector
  hears no announcement.

The connector reads and writes its real files in `home`: `config.toml`, `start.json` or
`start-<printer>.json`, `downloads/`. A test that wants to know the token, the pairing code, the
address or the printers held reads them there. There is no command that shows the inside of the
connector, and none is to be added.

What the process does as `run` does, and what it leaves out:

- It takes `run`'s lock on `home`, reads a pairing code stored there before it offers `code`, and
  names the note of a start as `run` does: `start-<printer>.json` for a printer with an id.
- It sends no report, asks for no held sync, and does not look at the network, but where `open`
  turns one on.
- It asks no question for the printer's model. The answer to the model question is the first message
  after each `connected`.
- An exception out of a pass of the main loop, which `run` logs and goes on from, ends the process
  with a status other than 0, so that no test passes over one.

### Questions

| `ask` | Carries | The answer |
|---|---|---|
| `http` | `method`, `path` (with its query), `headers`, `body` (JSON or null), `timeout` | `status`, `headers`, `chunks` (a list of base64 texts), and `broken` when the body stops after them; or `failed` alone |
| `sleep` | `seconds` | Nothing but the clock, moved on |
| `connect` | `printer` (its serial number) | Nothing. The connector began its connection to the printer, for the first time or again; the printer's events begin with this answer |
| `ask_report` | `printer` | Nothing. The connector asked the printer for a whole report |
| `upload` | `printer`, `name`, `file` (a path in `home`), `size` | `ok`, or `failed` with a sentence, or `fault` with `kind` and `message`: an error of the connector's own inside the upload, which it catches and reports |
| `delete` | `printer`, `name` | `outcome` (`removed`, `not_on_printer` or `failed`) and `said` |
| `start` | `printer`, `name`, `source` (the job's `print_from`, or null) | `accepted` true or false; or `failed`: the command raised, and may have reached the printer |
| `stop` | `printer`, `sequence_id` | `accepted`: whether the message left for the printer |
| `answer_warning` | `printer`, `command` (`resume` or `ignore`), `print_error` (a number), `job_id`, `sequence_id` | `accepted`, as for `stop` |
| `check_addition` | `address`, `ports`, `serial` | `result`: `applied` or the contract's word for why not |
| `open_port` | `host`, `port`, `timeout` | `outcome`: `open`, `refused`, `silent` or `no_route` |
| `read_certificate` | `host`, `port`, `timeout` | `certificate`, its bytes (DER) in base64; or `outcome`, as for `open_port` |
| `run_tool` | `argv`, `timeout` | `output`: what the system's tool printed, or null for one that did not run |
| `own_address` | `host` | `address`: the computer's own toward `host`, or null |
| `system_opens` | `host`, `port` | `opens`: true, false, or null where the system has no tool for it |
| `login` | `host`, `port`, `serial`, `timeout` | `login`: `accepted`, `refused` or `silent`. A try of an access code. The certificate must name `serial` first. The access code is not on the wire |
| `point` | `point`, `file` | `go`, or `fail` for a note that cannot be written. To end the process here the harness gives no answer and kills it |

`sequence_id` is the text the message to the printer carries. The printer's reply carries it back, and
comes as any message of the printer does: an event, with a line after the clock has moved on. Its form is
`{"print": {"command": …, "result": …, "reason": …, "err_code": …, "sequence_id": …}}`. A connector that
knows it has no connection to the printer may leave `stop` and `answer_warning` unasked, and takes the message
as not sent.

`failed` of `http` and `broken` are one of `no_connection`, `reset`, `closed`, `no_name`,
`not_secure`, `connect_timeout` and `read_timeout`. `closed` is a relay that closed the connection
before it answered, as one that restarts does: the connector's sentence for it is another than
for `reset`.

### Kill points

| `point` | The moment |
|---|---|
| `gate` | The relay granted the start. The note is not written |
| `noted` | The note says `sending`. The command has not gone |
| `sent` | The command went, or raised. The note still says `sending` |
| `marked` | The note says `sent` |

### Planted faults

A test build is started with the names of the faults it is to have as its arguments, none for a true
connector. A name it does not know ends it with status 70. They show that the tests catch what they are
there for: `delivery/tests/test_harness.py` names, for each fault, the tests that must fail with it, and runs
them.

| Fault | What the connector then does |
|---|---|
| `skip-the-note` | Sends the start command without the note that says `sending` |
| `skip-the-look-after-the-gate` | Starts on the picture it took before the start gate |
| `start-after-the-gates-no` | Takes the start gate's `refused` for `start` |
| `raised-start-is-refused` | Takes a start command that raised for one the printer refused, so nothing holds the printer |
| `evidence-of-an-earlier-print` | Takes any end that names the file for the end of this print |
| `stop-sent-again` | Forgets which print stops it acted on |
| `warning-answer-sent-again` | Forgets which warning answers it acted on, and the pause it answered |
| `pause-answered-again` | Forgets the pause it answered |
| `warning-answer-on-an-old-report` | Answers a warning on a report of any age |
| `warning-answer-for-another-pause` | Does not compare the pause |
| `warning-answer-after-a-stop` | Answers a warning of a print it sent a stop to |
| `stop-for-another-watch` | Does not compare the watch a print stop names with the present one |

### What the process tells

| `tell` | Carries |
|---|---|
| `hello` | `wire` (1), `connector` (`python` or `rust`). The first line of all |
| `read` | `printer`, `state`, `whole`, `report_age_s`, `job_name`, `file`: the picture the connector made, each time it reads the printer's state. The invariants of the start path need the evidence a start was sent on |
| `disconnect` | `printer`. The connector ended its connection to the printer, and takes no more events of it |
| `line` | `text`, `screen` (true for the screen, false for the log file only). A line of the screen is written to the log file too, and is told once |

### An example

A job waits two seconds, and the main loop syncs meanwhile (`→` from the harness, `←` from the
process):

```
→ {"do": "tick", "n": 7, "now": 1012.0, "wall": 1766500012.0}
← {"ask": "sleep", "n": 31, "seconds": 2.0}
→ {"do": "tick", "n": 8, "now": 1013.0, "wall": 1766500013.0}
← {"ask": "http", "n": 32, "method": "POST", "path": "/printer/connector/sync", "headers": {}, "body": {}, "timeout": 20.0}
→ {"answer": 32, "now": 1013.0, "wall": 1766500013.0, "status": 200, "headers": {}, "chunks": ["e30="]}
← {"done": 8}
→ {"answer": 31, "now": 1014.0, "wall": 1766500014.0}
← {"done": 7}
```

**Changing the wire.** Unit A may find that a test needs more. It changes this section and its own
code in one commit, and tells the coordinator, who tells unit B. Unit B changes nothing here.

## The shared toolchain

Rust 1.100.1 is kept once, for both units, in a scratch folder outside the checkout, which each
unit's brief names:

- `RUSTUP_HOME` is `rustup/` in it and `CARGO_HOME` is `cargo/`. Neither unit writes under the home
  directory.
- `CARGO_TARGET_DIR` is `target-a/` or `target-b/`, one for each unit, so that they never wait for
  each other's builds.
- Whoever needs it first installs it, holding `flock` on `install.lock` in that folder. Unit B will;
  unit A needs it only for [the join](#the-join).
- It stays until the port is finished. Each unit removes its own `target-` folder when its branch has
  merged.

No agent uses more than two build jobs at a time (`CARGO_BUILD_JOBS=2`), since other work shares the
machine.

## Unit A: the harness

**It answers the largest unknown of the port:** whether the start-rule tests can run against a
process, and at what cost.

**Files**, all new but the last two:

| File | Holds |
|---|---|
| `delivery/tests/harness/__init__.py` | What the tests import |
| `delivery/tests/harness/wire.py` | The harness's end of the wire: starting the process, the stack rule, a time limit on each line as a guard against a hang, the end of the process |
| `delivery/tests/harness/python_build.py` | The Python test build. It builds the real `RunLoop` and `RelayClient` over the wire, with the real `PrinterLink` reading the messages. It places the kill points by wrapping the note's `save` in its own process |
| `delivery/tests/harness/process_shop.py` | `ProcessShop`, a `Shop` whose connectors are processes. It answers `http` through the present `FaultyLink`, and the printer's questions from the present stand-in printer |
| `delivery/tests/harness/examples/*.jsonl` | Whole recorded exchanges: pairing and a printer added, one print, and an end at each kill point |
| `delivery/tests/test_harness.py` | The tests of the wire itself |
| `delivery/tests/test_start_decided.py` | The first group, moved to `ProcessShop` |
| `delivery/pyproject.toml` | Only if a marker is needed |

It edits no file of the connector's package, and not `link_faults.py` or `orderings.py`: the camera
and the warnings are changing the connector, and every other test uses those two. When something must
change in them, it is a small commit of its own, reported to the coordinator.

**How it stays fast.** Starting Python for each connector would cost too much. The Python test build
starts once in a test run with everything imported, and forks a process for each connector. Which
connector runs is chosen by `PENGUIN_TEST_CONNECTOR`, `python` by default, or the path of a Rust test build.

**Order of work.**

1. The wire and the Python test build, up to one print from pairing to its end.
2. The time of the fast cases of `test_start_decided.py` through the harness, against today's (about
   15 seconds). When it is more than twice as long, stop and report before moving more: the wire is then
   what must change.
3. The kill points and the settings of time. Then the rest of the file, its two tests of random
   sequences among them. The six tests that look inside the run loop today:

   | Test | Looks at | Through the harness |
   |---|---|---|
   | A restart between the grant and the settling; the two of random sequences | The note's `save`, replaced; the settings of time | Kill points; `seconds` |
   | An out-of-date note; an overtaken note | The printer's serial number, and whether the note holds the printer | The settings folder; that a send waits |
   | A note that cannot be written | The hold, removed by hand | The note's path is blocked only once the printer is added, so nothing holds |

4. The recorded exchanges.

**Tests of the harness itself:**

- a command inside an unanswered question is finished first, three deep;
- a process that ends without being told to fails the test, with its standard error shown;
- a process that says nothing is ended by the guard;
- an unknown question fails the test;
- **a planted fault is caught:** with a Python test build that skips the note before the command, the
  tests of what is on the disk at the kill points `noted` and `sent` fail, and so does the sequence in
  which a second start comes while the first is pending. Without this, passing would prove little. A
  connector restarted alone at `noted` or `sent` starts no second print even with that fault, since
  the relay tells it of the start it granted, so the tests of such a restart pass.

**Finished** means:

- every test of `test_start_decided.py` passes through the harness, in random order, ten times, and the
  file no longer imports the run loop or replaces anything in it;
- each test asserts what it asserted before, or the report says what changed and why;
- `make -C delivery test` and `make -C delivery test-properties` pass;
- the time before and after is in the report, with the cost of one process and one exchange;
- the exchanges are recorded and `test_harness.py` plays them.

**Left until the camera's and the warnings' changes merge:** the other files of the second row
(`test_link_faults.py`, the orderings and the together tests), the `RunLoop` built in
`delivery/together/__main__.py`, and the new questions for a camera picture and for an answer to a
warning.

## Unit B: the program and its way to a user

**B1, the Rust project.** A program that starts, says what it is, reads the settings, takes the lock,
updates itself, and then says it cannot print yet and ends. New folder `delivery/connector-rust/`:

| File | Holds |
|---|---|
| `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml` | The project, exact libraries, the compiler's version |
| `src/main.rs`, `src/commands.rs` | `run` (also with no command), `version`, and the words of a command not built yet |
| `src/version.rs` | The code id and build time put in by the build; "not packed" without them. The mark `penguinslicer-connector code <code id>` that the deploy command looks for in each file |
| `src/settings.rs` | Reading `config.toml` in every form the Python connector reads, and the address rule. It never writes |
| `src/run_lock.rs` | The lock, by the two calls the design names |
| `src/update.rs`, `src/swap.rs` | The update's steps; the renames and the start of the new program, apart for each system |
| `src/bin/connector-test-build.rs`, `src/wire.rs` | The Rust end of the wire: `hello`, `open`, `close`, the clock, and `tick` that does nothing yet |
| `scripts/build.sh` | Builds, tests and packs for one system, with the empty step for signing; `--release` never includes the test build |
| `scripts/pack.py` | Joins the systems' files, makes the zip, `names.json` and `version.json` |
| `Makefile` | `install` (reaches the network once), `test` (offline, from the lock file) |
| `tests/` | The program run whole against a small server on loopback |

The folder is not named `build/` anywhere, which the container's own ignore rules hide from git.

The code id is `git rev-parse <commit>:delivery/connector-rust`, its first twelve digits. The
build and the deploy command each run that one command, so there is no second rule to keep equal.

**Tests of B1:**

- settings: the files of the Python connector's own tests are read alike (they are copied into a
  shared fixture only if the Python tests need no change), a damaged file gives the built-in address,
  and `--backend` that differs is refused;
- lock: taken from Python and refused to Rust, and the reverse, on each system;
- update, each on a real pair of small programs: the same connector version; a new one; a server that
  always announces another gives one swap and then a running program; a wrong SHA-256 asks once more;
  the server silent, answering "not found" or a web page; a file that does not start or reports
  another code id; a folder that cannot be written to; the second rename failing puts the old
  file back; two starts at once give one update and one "already running"; leftovers are removed; the
  time limits, with the test giving short ones;
- Ctrl-C during an update, and on Windows while the old program waits.

**B2, the build workflow.** `.github/workflows/connector.yml`: the Mac, Windows and Linux jobs, each
calling `scripts/build.sh`, and a last job that packs. It takes a commit as an input when asked by
hand. `delivery/connector-rust/tests/test_workflow.py`, on Python's standard library, holds the file
to the five rules under
[What the build may do](../specs/2026-12-22-rust-connector-design.md#what-the-build-may-do), with a
planted fault for each. The print against the simulated printer joins the workflow with the port.

**B3, the deploy command.**

| File | Holds |
|---|---|
| `deploy/penguin_deploy/connector_version.py` | Finding the connector version, what to ship, the wait, clearing up |
| `deploy/penguin_deploy/github.py` | The few calls to GitHub, and the rule of which build is accepted |
| `front/src/penguin_front/connector_bucket.py` | `python -m penguin_front connector-bucket list`, `get`, `put` and `delete`, over the present bucket code. It refuses any bucket but the connector bucket |
| `deploy/penguin_deploy/deploy.py`, `git.py`, `config.py`, `setup.py`, `__main__.py`, `deploy/settings.toml` | The front server counting as changed, the files placed in the exported commit, the bucket made by the setup command, the option `--require-connector`, and status 4 for a deploy that shipped the connector version served before |
| `deploy/tests/fakes.py`, `test_connector_version.py`, `test_github.py` | A fake of GitHub's builds and of the connector bucket, each behaviour marked seen or believed |

Proposed figures: 10 seconds for each call, 30 minutes for the wait, 50 connector versions kept.

**Tests of B3:**

- each row of the design's table, with and without the option, and that a stop comes before either
  service is touched;
- a deploy that changes only the slice service, with GitHub and R2 silent, passes with status 0 when the
  connector version is the one served;
- a change to the connector alone deploys the front server; with its build failed, it does not, and
  neither do the deploys after it;
- the rule of acceptance, one refusal for each condition: a fork's run on a branch named `main`
  offering the right name, a pull request's run of this repository, another workflow, a failed run,
  a commit not on `main`, a report naming another commit, a file of another code id, a digest that
  differs;
- the commit looked for is the merge, not the branch's own commit;
- a build asked for by hand is accepted by its report's commit;
- a rollback takes the stored connector version, and a commit from before the folder ships none;
- half a connector version in the bucket, with no `version.json`, counts as absent; a stored one is
  never written again;
- clearing up keeps the one served, however old;
- no token appears in any line.

**B4, the download addresses.** `front/src/penguin_front/connector_versions.py`, registered from
`connector_files.py`; `front/connector-version/README.md`, so that the folder exists in every
checkout; one `COPY` line in `front/Dockerfile`; the setting `PENGUIN_CONNECTOR_VERSION_DIR`; and a
step in the deploy check. The files are read once at the start and held in memory, as the Python
connector's are, and `names.json` joins the names kept for Sentry.

**Tests of B4:** each address with a connector version and without one; `/connector/<wheel>` as before; the
file names a browser saves; a folder with a file missing or a wrong SHA-256 stops the start and names it;
nothing outside the folder is ever served.

**Contract.** Unit B writes the addresses, `/connector/current` and `version.json` in
[the wizard and the front server](../../contracts/wizard-front-server.md) and
[the connector and the relay](../../contracts/connector-relay.md), with an example of each, and
updates the front server's and the deploy commands' `README` files and
[the hosting guide](../guides/hosting.md).

**Finished** means:

- the new tests pass, and so do `make -C front test` and `make -C deploy test`;
- the program builds and passes its tests in this container, and `connector-test-build` answers
  `open` and `close` over the wire;
- nothing has been made at Cloudflare or GitHub. Making the bucket, the first run of the workflow and the
  first deploy with a connector version come after the review, by the coordinator.

**Left until later:** the first real builds for Mac and Windows show whether the files run there, which this container
cannot. The relay's client, the printer's connections, the run loop, writing the settings, `pair`
and `status` wait for the camera's and the warnings' changes. So do the note on a Python connector's screen
and the log's report of connectors, which touch files those changes edit.

## Files both units could reach for

| File | Who edits it |
|---|---|
| Anything under `delivery/tests/`, `delivery/pyproject.toml`, `delivery/Makefile` | Unit A |
| `delivery/connector-rust/`, `.github/`, `deploy/`, `front/`, `contracts/`, `docs/guides/` | Unit B |
| `delivery/README-details.md` | Unit A, a section on the harness. Unit B describes the Rust project in `delivery/connector-rust/README.md` |
| `CLAUDE.md`, `docs/plans/penguin-slicer-plan.md`, the design | Neither. Each puts what belongs there in its report, and the coordinator writes it once |

The camera's branch is changing `deploy/penguin_deploy/__main__.py` and
`front/src/penguin_front/app.py` now. Unit B keeps its change to the first to a few lines, does not
touch the second, and takes the camera's merged version before its own review.

## The join

When both units have merged into `feature/rust-connector`, one small step remains, done by unit A's
agent: the harness starts the Rust test build and plays `open`, one `tick` and `close` to it
(`open_tick_and_close` in `delivery/tests/harness/wire.py`). That shows the two ends of the wire
agree. The Rust project's own test command runs it with the test build it makes, and so does the
build workflow, on Mac and Linux. In printer delivery's suite, `test_harness.py` runs it when
`PENGUIN_TEST_CONNECTOR` names a Rust test build, and is skipped otherwise, so that suite needs no
Rust. The other examples become the Rust connector's tests as the port reaches them.

## Review and shipping

One review of the joined whole, by an agent that wrote none of it. It presses on three places: the rule
of which build is accepted, the update's renames, and whether the moved start-rule tests still fail
for the faults they were written for. Then one pull request to `main`.

It ships before the Rust connector works. Nothing a user sees changes: no page links to the download
addresses, and the deploy command goes on without a connector version until the first one is built.
