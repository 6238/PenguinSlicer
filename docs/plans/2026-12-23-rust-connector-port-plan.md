# The Rust connector: the plan for the port

This plan finishes [the Rust connector](../specs/2026-12-22-rust-connector-design.md), written
Wed 2026-12-23. It starts from two things that exist: units A and B of
[the plan for the parts built first](2026-12-23-rust-connector-plan.md) (the harness, and a program that starts,
updates itself and does not print yet), and the Python connector as it is on the branch
`feature/warnings-with-camera` at commit `3205ecd5`, with the camera picture and the warning answers.

The terms of the design and of that first plan hold, the **harness**, the **wire** and the **test
build** among them. In addition:

- A **ported module** is a module of the Python connector whose behaviour the Rust connector has.
- The **port list** is the file that says which state of each Python module was ported
  ([below](#a-change-to-the-python-connector-during-the-port)).
- The **printer values** are what the connector believes or knows of a printer: messages, limits of
  age and time, and the form of its secure connections ([below](#values-kept-in-one-place)).

**Not ported:** the temporary debug mode (`debug_mode.py`, `debug_child.py`, `debug_signature.py`
and the option `--debug-mode`), and `connector.py` with its fetch by `uv`, which the self-update replaces.

## The units

Eight units, C to J. They are listed by risk, riskiest first.

| Unit | Delivers | What makes it risky |
|---|---|---|
| E, the run loop | Everything from a sync's answer to the start command and its evidence | A mistake starts a print twice, or on a plate that is not empty. The Python code runs one step inside another and shares its state between threads. Rust allows neither as written, so this is the one part whose shape changes |
| D, the harness for starts, stops and warning answers | The tests that hold E, run against the Python connector first | E is only as safe as these tests. A test moved badly passes and shows nothing |
| F, the printer's connections | Status port, file port, camera, light, serial check | What the real printer accepts is partly believed. The Python connector leans on a printer library whose waits and reconnections become the connector's own |
| G, what it hears, keeps and sends | The printer's picture, the relay's client, the settings file, the reports | Large, and well covered by recorded data. The danger is a secret in a report, or a settings file the Python connector cannot read back |
| H, the harness for the other tests of both halves | The tests that still build a Python run loop inside themselves | Many tests that look inside the run loop are rewritten one by one |
| J, the whole program | `run`, `pair`, `status`, the joined suite, the move by hand | It is where Mac and Windows differ, and where parts that each passed first run together |
| I, looking at the network | Why a printer does not answer, and finding it again | Rests on the text of each system's own tools. A mistake gives a wrong explanation, and never a wrong print |
| C, the shared ground | The interfaces, the printer values, the port list | Little by itself. Everything stands on it |

**The order of building follows what stands on what,** within the limit of three agents at once:

```mermaid
flowchart TB
    C["C: shared ground"] --> E["E: run loop"]
    D["D: harness for starts,<br/>stops, warning answers"] --> E
    C --> F["F: printer's connections"]
    C --> G["G: hears, keeps, sends"]
    G --> I["I: looking at the network"]
    D --> H["H: harness for the rest"]
    F --> J["J: whole program"]
    E --> J
    H --> J
    I --> J
```

| Step | Built at the same time | Starts when |
|---|---|---|
| 1 | C and D | `feature/warnings-with-camera` is merged into the port's branch. It need not have reached `main` |
| 2 | E, F and G | C and D have merged |
| 3 | H and I, while E finishes | H when a first agent is free, I when F and G have merged |
| 4 | J | All others have merged |

G hands over in three merges, in this order, because E waits for the first: the printer's picture, the relay's
client and the settings file; then the reports; then the rest. Until the first arrives, E works
on its rules against fakes.

**Branches.** Each unit has its own worktree and branch, from `feature/rust-connector`, and merges
back there. The interface between units is changed only by a small commit of its own there, which
every running unit then merges.

## The interfaces, fixed first

Unit C writes these in `src/ports.rs`, with a fake of each in `src/fakes.rs` (built for tests
only). Both the released program and the test build give the run loop its implementations: the first
real ones, the second ones that ask on the wire. Nothing else in the run loop knows which it has.

| Interface | What it offers | Released program (unit) | Test build |
|---|---|---|---|
| `Clock` | `now()` in seconds, monotonic. `wall()`, seconds since 1970. `sleep(seconds)`, which a stop ends early, and `pause(seconds)`, which it does not: the light is put back while the connector stops | The system's (C) | The wire's clock and `sleep` |
| `Http` | `send(request) -> Answer` with status, headers and a body read in pieces. A failure is one of the wire's seven words, before the answer or in the middle of the body | `ureq` (G) | `http` |
| `PrinterPort` | One printer's connections: `connect(place, hear)`, `disconnect`, `ask_report`, `ask_model`, `upload`, `delete(folder, name)`, and `send(command)` | F | `connect`, `ask_report`, `upload`, `delete`, `start`, `stop` and `answer_warning`. `ask_model` asks nothing, since the harness gives the model after each connection |
| `Command` | The only things ever sent to a printer to act on: `Start`, `Stop`, `AnswerWarning`, `Light`, each with all that its message holds | Turned into messages by `printer_values.rs` (C) | One question each, but for `Light`, which the harness never causes |
| `Sent` | What became of a command: `No`, `Left`, or `MayHaveLeft` with the reason | F | `accepted`, or `failed` |
| `PrinterEvent` | What a connection says, in order: connecting, failed, connected, lost, a message as its bytes, the certificate, another serial number, the form of the secure connection | F | The wire's `events` |
| `Runners`, `Runner` | `worker(name)`, the one worker of a printer, and `each_its_own(name)`, a new thread each time. Each gives a `Runner`: `run(work)` and `finish()` | Threads (C) | On this thread |
| `Tell` | `say` (the screen), `note` (the log file and a report), `error`, `lasting`, and `add_secret`, a text that no line may hold | G | `tell` `line` |
| `Points` | `reached(point, file)` at `gate`, `noted`, `sent` and `marked`. An error counts as one of writing the note | Does nothing (C) | `point` |
| `CheckPrinter` | `check(place)`, the check of a printer being added: a result word of the contract | F | `check_addition` |
| `Chance` | `number()` from 0 to 1, `below(end)`, new ids and pairing codes | The system's (C) | `rand` for `number` alone, `code`, `new_codes` |

`Stop` is a handle that all parts share: asked once, it ends every `sleep` in hand.

**`PrinterLink` is code, not an interface.** It stands above `PrinterPort`: it merges the messages, makes
the printer's picture, keeps the gap between two requests for a whole report, and keeps the printer's answers. The
run loop, the harness and the real program all use the same one (G). It also counts the sequence numbers of
its messages, since it knows the printer's replies by them.

**When a command counts as sent.** A start and a warning answer count unless the outcome is `No`: neither is ever
sent a second time. A stop and a light count only when it is `Left`. In the test build, `accepted` false is `No`, and a
start's `failed` is `MayHaveLeft`.

**Rules of the shape,** which the port follows everywhere:

- **No `async`.** Threads, as the Python connector has them. So the MQTT client is a small one of unit F's own:
  the usual library brings `tokio`, and sends a message again after a new connection, which a command must never be.
- **The test build does all its work on the thread that reads the wire,** one step inside another, as the
  Python one does. This takes the place of the two threads that the first plan's stack rule speaks of.
- **`run` is called with no lock held,** since on that one thread the work is done when `run` returns. Python's locks let
  the same thread in twice and hid this. File removal marks a file as being removed, in place of a lock held over `delete`.
- **`Chance::number` is drawn exactly where the Python run loop draws `rand`,** and for nothing else, or the
  harness's numbers go to other waits.
- **No lock is held while a question is asked.** Methods take `&self`, the state stands behind locks,
  and a lock is let go before `Http`, `sleep`, `upload`, `delete`, `Command::Start` or a kill point. The harness
  runs a `tick` inside the answer to a job's `sleep`, so a lock held there stops the test at once.
- **One exception:** the lock that keeps two sync answers apart stays held while a stop or a warning answer is
  sent, and while a report is asked for on its behalf, so that no second answer comes between the look at the
  printer and the message. The harness sends no command while it answers `stop`, `answer_warning` or `ask_report`,
  and fails the test if it is made to.
- **A fault ends its own piece of work, not the program.** Each pass of the main loop and each piece
  of work given to a `Runner` is caught, written to the log and reported, and a lock left by it is
  taken over. In the test build it ends the process instead.
- **Names stay.** A Rust module keeps its Python module's name, so a change is easy to carry over. The two
  large files are cut, as the units say.

**Shared files.** Unit C declares every module in `lib.rs`, empty, and adds the libraries to `Cargo.toml`.
After that no unit needs either file, but to add a library. A library that no code uses yet is named by `use … as _` in the
empty module that will use it. Its unit removes that line.

## Values kept in one place

The tests at the H2S may change values. Each is written once in the Rust connector, in
`src/printer_values.rs`, with a mark for seen or believed and its evidence. A second file holds the same:
`delivery/connector/tests/fixtures/printer-values.json`, made by unit C from the Python connector as it is, with each
message whole. One test on each side holds its connector to that file. So a finding changes one
line in the file, one in each connector, and the simulated printer. A change on only one side fails.

| What | The value today | Its state |
|---|---|---|
| Camera login | User `bblp`, the access code, Digest before Basic | Believed |
| Camera connection | RTSP over TLS, the video inside the same connection. Port and path come with the ask | Address, port 322 and path seen in the H2S's report, the rest believed |
| Camera format and waits | `H264`; a whole picture within 15 s; at most 2,000,000 bytes | Believed |
| Camera's certificate | Names the printer's serial number, as the status port's does | Believed |
| Light command | `system` / `ledctrl`, with `led_node`, `led_mode`, `led_on_time` 500, `led_off_time` 500, `loop_times` 0, `interval_time` 0 | Believed |
| Lights | `chamber_light` and `chamber_light2` | Names seen in the report, believed in the command |
| Light's waits | On within 4 s, then 1 s to settle, off within 10 s, said again each 3 s; a debt ends after 300 s or 8 tries | Believed |
| Warning answer | `ignore` or `resume`, with `err` as a decimal text, `param` `reserve`, the report's `job_id` | Seen from the printer's screen, believed from the network |
| Age of the report a warning answer rests on | Under 3 s, waited for at most 5 s | A choice, to be confirmed by how often the H2S reports |
| Age of the report a start rests on | At most 15 s | In use |
| Stop message | The form `orca` | Seen to stop a print. Believed while the printer prepares or waits |
| Start message | The one the H2S took on Sat 2026-12-05 | Seen |
| Gap between two requests for a whole report | 300 s until the relay names the printer's family | In use |

**The ciphers and TLS versions** are chosen in one other file, `src/connections/secure.rs`, which is the only one
to name the TLS library. The Python connector now reports the form of each connection to a printer (`printer_tls`): the
status port's after the next restart of a connector with a real printer, the file port's at its next
upload. **Unit F reads those lines first, before any code.** If they show a cipher `rustls` does not offer,
this file uses OpenSSL and nothing else changes, as
[the design says](../specs/2026-12-22-rust-connector-design.md). If no line has come, F
goes on with `rustls`, and the question stays open until a file has gone to a real printer.

The run loop's own intervals stand in `src/timing.rs`, one structure, with the names `seconds`
has on the wire and the hidden options of `run`.

## A change to the Python connector during the port

The Python connector goes on changing: the tests at the H2S will change it, and users need it mended. The
port list catches each change, and no change to the Python connector waits for the Rust one.

- **The list** is `delivery/tests/ported_from_python.toml`. For each module of the Python connector and each of its test
  files it holds git's hash of the file as ported and the Rust files that answer to it, or a
  reason for not porting it.
- **The port report,** `make -C delivery/connector-rust port-report`, compares git's hash of each file with the
  list. It names each file that differs, is new or is gone, and prints the command that shows what changed,
  `git diff <hash ported> <file>`. With `AT=<commit>` it does so for the Python connector at that commit. It is a
  report: it fails nothing, and no suite that a change to the Python connector has to pass runs it. The
  Rust project's `make test` ends with it.
- **What the one who follows a change does:** carry the change to the Rust connector with its test, or find that
  it needs none, and then write the new hash. The commit says which.
- **When:** each time `main` has moved, in a piece of work of its own. Until the Rust connector is the one people use, it
  may be behind the Python one; before it is offered to anyone, the port report must name nothing.
- **Why the list is not in the Rust connector's folder:** any change in that folder makes a new connector
  version, and every user would download it for a comment changed in Python.

The list says that something changed. **What catches a wrong port** is that both connectors pass the same tests
through the harness, hold to the same recorded data and speak the same contract.

## How each kind of test moves

| Kind | What becomes of it |
|---|---|
| Tests of both halves, in `delivery/tests/` | Kept in Python and moved to the harness (D and H). They run against either connector |
| The connector's own tests, in `delivery/connector/tests/` | Rewritten in Rust, by the unit that ports the module, on fakes and a clock the test moves. One a moved test already shows for the Rust connector is not written again, and the port list's entry says which test shows it |
| Recorded data | Read by both: the telemetry examples, the contract's examples, the outputs of the systems' tools, the certificates, the settings files, the simulated printer's scenarios, the printer values |
| Tests of the printer library, `tests/upstream/` | Not moved. What the Python connector relied on becomes tests of F |
| Tests about Python packaging | Give way to the update's tests, which exist |

Real connections are tested with the simulated printer of `delivery/simulator/`, started once for a test run on
loopback.

**The start rules, the start notes across restarts, the print stop and the warning answers come under the
harness before anything is called done.** No unit after E is reported as finished while one of their tests fails
or is skipped for the Rust connector.

## Unit C: the shared ground

**Owns:** `src/ports.rs`, `src/fakes.rs`, `src/printer_values.rs`, `src/timing.rs`, `src/system.rs` (the real clock,
threads and chance), `src/python_json.rs` (JSON byte for byte as Python writes it), `src/lib.rs`, `Cargo.toml`, the port list and its test, `printer-values.json` and the test on each side.

The build workflow starts for a change to `printer-values.json` too, and to every other file outside
`delivery/connector-rust/` that the Rust tests read (unit J, held by `tests/test_workflow.py`).

**Covers:** no module whole. The messages out of `printer.py`, `chamber_light.py` and `warning_answer.py`, and
every constant in the tables above.

**Finished means:**

- the empty modules build on Mac, Windows and Linux, and each interface has a fake with a test of its own;
- both connectors pass the test of the printer values, and changing one line in either fails it;
- the port list names every file of the Python connector and its tests, and changing a letter in one fails its
  test with the command in the message.

## Unit D: the harness for starts, stops and warning answers

It works on the Python side only, so it needs nothing from C.

**Owns:** `delivery/tests/harness/`, `link_faults.py`, and the test files below. It adds to
[the wire](2026-12-23-rust-connector-plan.md#the-wire) the question `answer_warning` (`printer`, `command`,
`print_error`, `job_id`, `sequence_id`; answered with `accepted`), the `sequence_id` of `stop`, the wait of 5 s
among `seconds`, the printer's replies among the events, and the names of
[the planted faults](2026-12-23-rust-connector-plan.md#planted-faults), and writes them into that section.

| Test file | Tests | What it holds |
|---|---|---|
| `test_start_decided.py` | 23 | The start rules, the kill points, the start gate's no, and a printer that changes while the start gate is asked |
| `test_link_faults.py` | 36 | Every fault of the link round one print, and restarts |
| `test_print_stop_together.py` | 8 | The print stop |
| `test_warning_answer_together.py` | 14 | The warning answers |

New tests, each for what the Python tests show only from inside: a connector killed after a stop
or a warning answer was sent and started again sends no second one; syncs that give the same
warning answer send one message; a warning answer that has waited for a report is not sent once another
warning shows, nor once the relay stops giving it; one pause takes one message whatever the relay
gives; no answer goes to a print a stop was sent to; a printer's refusal is synced at once; and a printer that
is busy, silent or gone when the start gate says yes is not started.

**Two rules the harness cannot reach,** because the relay keeps them too and never gives what would
break them: that a warning answer names the present watch, and that a print stop is acted on before a warning
answer of the same sync. They are held by the connector's own tests, so unit E writes those two in Rust:
`test_a_restarted_connector_sends_nothing` and `test_a_stop_sent_holds_every_later_answer_of_that_print`.

**Finished means:** all of these pass with the Python connector as a process, and
**each planted fault is caught.** The test build takes
[the names of the faults](2026-12-23-rust-connector-plan.md#planted-faults) as its arguments, and
`CAUGHT_BY` in `test_harness.py` names the tests that must fail for each: among them the note not
written, the look after the start gate skipped, the evidence of an earlier print taken for this one, a
stop sent twice, a warning answer sent on an old report, and one sent for another pause. The Rust test
build has the same faults by the same names, and that test then runs them.

## Unit E: the run loop

**Owns:** `run_loop.rs`, `printer_run.rs`, `job.rs`, `start_hold.rs`, `start_record.rs`,
`print_stop.rs`, `warning_answer.rs`, `print_sighting.rs`, `file_removal.rs`, `additions.rs`, `wire.rs`
and the test build.

**Covers:** `run_loop.py` (3,160 lines, cut into the first four files), `start_record.py`, `print_stop.py`,
`warning_answer.py`, `print_sighting.py`, `file_removal.py`, `additions.py` without its check at the printer.

**The order inside it,** riskiest first: `start_hold.rs` and `job.rs` with their rules on fakes; one print
through the wire; the kill points; stops and warning answers; then syncs, pairing,
additions, removals and several printers.

What is easy to miss:

- the start note keeps its present form, and a damaged note holds the printer;
- after a restart, a note's time counts from the relay's grant as soon as the relay has told its age;
- past the start gate there is one look and no wait;
- a start command that raised counts as sent;
- a warning answer is remembered before its message goes and forgotten only when it was not handed over; the
  pause it answered is remembered until the printer shows that it left it;
- one the relay stops giving is held as `withdrawn`;
- `warning_answers_held` and the printer's replies make a sync due at once;
- the order of things in one pass of the main loop.

**Tests that prove it:** the 81 of unit D, and `test_harness.py`, with `PENGUIN_TEST_CONNECTOR` naming the Rust test build, and the
harness's recorded examples. In Rust: `test_connector_run_loop`, `_job_flow`, `_rhythms`, `_start_record`, `_print_stop`, `_warning_answer`,
`_print_sighting`, `_remove_files`, `_additions`, `_several_printers`, `_seams_2a`,
`_review_fixes`, `_closing_branches`, `_keys`, `test_forgetting`, `test_pairing_again` and `test_printer_values_answer`.

**Finished means:** those pass; the wire's recorded examples play to the Rust test build line for
line; the Rust test build catches the same planted faults as the Python one, by the same tests; and the random
sequences of `test_start_decided.py` pass with ten times their usual number of examples, once.

## Unit F: the printer's connections

**Owns:** `src/connections/` (`secure.rs`, `certificate.rs`, `status_port.rs`, `file_port.rs`,
`announcements.rs`, `port.rs`), `connection_check.rs`, `camera_reader.rs`, `chamber_light.rs`, `camera_pictures.rs`, and what
the simulated printer lacks.

**Covers:** `certificate.py`, the half of `printer.py` that talks to a printer, `connection_check.py`, the check at the
printer of `additions.py`, `camera_reader.py`, `chamber_light.py`, `camera_pictures.py`.

**The order inside it:** the `printer_tls` lines of the log; the file port; the status port; the serial check;
the camera; the rest.

What is easy to miss:

- the access code goes only to a device whose certificate names the serial number, on all three ports;
- the data connection says goodbye in TLS before it closes, and resumes the control connection's session;
- an upload is judged by the size the printer lists, whatever it replied;
- a "deleted" and a "no such file" are told apart from no answer;
- the waits between two tries to connect double, and are reported (`next_try_s`);
- the light's debt is on the disk before the first command, and is paid after a restart or given up by its
  age. The note `light-<printer>.json` keeps its form, so that either connector pays the other's debt;
- the camera has one time limit for the whole picture, however slowly it sends.

**Tests that prove it:** in Rust against the simulated printer and camera, with its faults (login refused, silence, a
connection cut in the middle, TLS 1.2 and 1.3, another serial number):
`test_connector_printer` (its connection part), `_serial_check`, `_certificate_line`,
`_connection_check`, `_camera_pictures`, and the behaviours listed in `tests/upstream/`.
Shared: the certificates and the printer values.

**Finished means:** a small Rust test program uploads a file to the simulated printer, starts it, stops it,
answers a warning, takes a picture and switches the light, and the simulated printer recorded the
same messages as from the Python connector; and it does so on Mac and Windows in the build workflow.

## Unit G: what it hears, keeps and sends

**Owns, in the order of its merges:**

1. `printer_link.rs`, `printer_report.rs`, `print_names.rs`, `relay_client.rs`, `abilities.rs`,
   `settings.rs` with the new `settings_writer.rs`, `pairing.rs`, `last_connection.rs`, `paths.rs`;
2. `telling.rs`, `telemetry.rs` with the new `watches.rs` and `computer.rs`, `log_file.rs`, and the new
   `secrets.rs` and `dates.rs`, and `retrying.rs`, whose waits the reports keep first;
3. `printer_messages.rs`.

**Covers:** the half of `printer.py` that only reads (the picture, the names, the filament slots, the
gap between whole reports, the wait before a start, the printer's answers), `printer_report.py`, `relay_client.py`,
`abilities.py`, `config.py`, `pairing.py`, `last_connection.py`, `paths.py`, `telling.py`, `telemetry.py`,
`log_file.py`, `printer_messages.py`, `retrying.py`.

What is easy to miss:

- the list of abilities is the Python connector's, `camera_picture` and `warning_answers` among them;
- `err` is merged only from messages whose command is `push_status`, and `err` and `job_attr` are kept
  when a report is cut to its limit;
- lists in a report are merged by `id` or replaced whole, by the kind of message;
- the settings file gains no key, is written whole through a second file with mode 600, and has one writer;
- a size limit counts the bytes as sent: `Request::body_text` gives them, written as Python writes them;
- every text is cleaned of the access codes, the tokens, the pairing codes and the folders before it leaves. `Secrets`
  does it, and there is one, `RelayClient::secrets`. Whoever makes a pairing code (E) adds it there before saying it;
- `runtime` says `Rust` and its version, which is how the owner sees who has moved.

**Tests that prove it:** shared data first: `events.json`, `exchanges.json`, `scripted-run.json`, the contract's examples,
the settings files, the scenarios. In Rust: `test_connector_relay_client`,
`_relay_client_printers`, `_abilities`, `_config`, `_settings_file`, `_pairing`, `_last_connection`, `_printer` (its reading part),
`_printer_report`, `_merge_by_model`, `_merge_properties`, `_filament_source`, `_before_start`, `_whole_report_gate`, `test_start_message`,
`_telemetry`, `_telling`, `_log_file`, `_retrying`, `_printer_messages`, `_printer_messages_by_printer`.

**Finished means:** those pass; one test plays every scenario of the simulated printer to both connectors'
readers and compares the pictures, field by field; and a settings folder written by the Rust connector is
read, changed and written by the Python one and read again by the Rust one with nothing lost.

## Unit H: the harness for the other tests of both halves

**Owns:** `delivery/tests/` but for unit D's files, `delivery/together/`, `orderings.py`, `joined_steps.py`, and
the harness from here on.

| Test files | Tests | What they need |
|---|---|---|
| `test_orderings_*.py` | 54 | The shared class `orderings.py` on the process, and the held check of an addition (`addition`) |
| `test_together.py`, `test_pairing_together.py`, `test_deploys_together.py`, `test_keys_together.py`, `test_by_hand.py` | 51 | Token, code, address and printers read from the settings folder |
| `test_abilities_together.py`, `test_connector_relay_contract.py`, `test_contracts.py`, `test_model_refused_together.py`, `test_plate_and_files_together.py`, `test_sliced_file_together.py`, `test_retrying_within_the_relays_limits.py`, `test_fixed_sequences.py` | 37 | Mostly their shared parts |
| `test_telemetry_together.py`, `test_rhythms_together.py`, `test_connection_change_together.py` | 14 | Three new things on the wire: reports sent, the held sync, and the network as the harness describes it. `open` turns each on, so the other tests stay as they are |

The guard that looks for secrets in every report and log line looks at what the process tells and sends.

`test_previous_connector.py` keeps running the Python connector as released. Tests of the tools, the
words and the guards have no connector to choose. Nor do these of the table:

- `test_by_hand.py` and `test_retrying_within_the_relays_limits.py` whole: the relay alone, and figures compared.
- In `test_together.py`, the pieces of the together run, which unit J moves with `together/`, and the four
  tests that hold a Python function of each half to the other.
- In `test_contracts.py`, all but the shape of every progress report.
- In `test_connector_relay_contract.py`, the relay's own, and three requests of the Python `Telemetry`: with every
  event of two examples, and the connection check's, which a command makes and the main loop does not. The
  reports a run makes are held to the same examples on the process.

`test_fixed_sequences.py` moved with unit D.

**Finished means:** every file of the table passes with either connector; none of them imports `run_loop`; each file
moved was seen to fail for one fault planted for it; and printer delivery's whole suite takes at most
twice its present time with the Python connector. The run with the Rust one, on this machine and in the
build workflow, waits for unit E and is unit J's.

## Unit I: looking at the network

**Owns:** `looking.rs`, `observe.rs`, `outage.rs`, `system_check.rs`, `connection_change.rs`.

**Covers:** the five modules of the same names. The certificate and the login come from F.

**Tests that prove it:** the recorded outputs of each system's tools, read by both. In Rust: `test_connector_probe`, `_search`,
`_search_several`, `_system_check`, `_cases`, `_incident`, `_connection_change`.

**Finished means:** those pass; the incident of Sun 2026-12-06 plays through to the same cases; and the
build workflow runs each system's own tools once on Mac and Windows and finds their output readable. That is the first time
real output of a Mac and a Windows is read, so a pattern found wrong there is mended in both
connectors.

## Unit J: the whole program

**Owns:** `commands.rs`, `main.rs`, `screen.rs`, `interrupt.rs`, `delivery/connector-rust/README.md`, `together/`, the build workflow,
the contract's and the documentation's pages.

**Covers:** `__main__.py`, `commands.py`, and what of `entry.py` applies.

It joins the parts into `run`, `pair` and `status`. It adds:

- **the joined suite with the Rust connector:** the six tests that use a printer connector, the camera's
  two, and a twin of `test_connector_file.py` that downloads the executable, pairs, updates and prints;
- **the move by hand and the way back:** one settings folder used by the Python connector, then the Rust one,
  then the Python one, each making a print, and once with a start whose outcome is not yet known at each change;
- **one print, stop and picture against the simulated printer** on Mac, Windows and Linux in the build workflow;
- the window that stays open when a program started by a double-click ends;
- the sentences that name the executable in place of `connector.py`, held by `test_words.py` with the rest;
- the documentation page for trial users, with the two lines, what each system shows, moving by hand
  and going back. No other page links to it;
- the changes to the contract that
  [the design lists](../specs/2026-12-22-rust-connector-design.md#what-must-change-elsewhere) for before the trial, and the owner's report of who runs
  which connector.

What the run loop leaves to `run`:

- `starting.rs` makes each printer's link and looking (`start_printer`, with `looking::announcements` to listen
  and a runner of `each_its_own`) and the reports of the start and the stop (`tell_started`, `tell_stopped`).
  The reports name the connector, so its id is settled before `Telemetry` is made.
- The held sync has a runner of its own, never the one of the checks of added printers.
- `CameraPictures` finds a printer through the run loop that holds it, as `World::made` in
  `run_loop/tests.rs` does; `PrinterLink` is its `Lamp`. The wire has no question for a picture, so the harness shows none.
- Nothing notes the place of a panic yet: a report `error` says `where` `unknown`, and Rust's own hook prints the panic on
  the screen. A panic hook of the program's mends both.
- The sentence for a pairing that is not recognised is given the command `pair` as the program is started.

**Tests that prove it:** the above, and in Rust `test_connector_cli`, `_run_wiring`, `_screen`, `_portability` where it still applies.

The connector's remaining test files are not rewritten, and the port list says why: `_code_id`, `_entry`, `_file` and
`_package` are about Python packaging, `_run_lock` was ported with the lock in unit B, `_debug_mode` tests what is not ported,
and `_fakes` tests Python's own fakes.

**Finished means:** all pass on the three systems; the port list has no entry without its Rust files or
its reason; and every test of the table in
[the design](../specs/2026-12-22-rust-connector-design.md#how-the-tests-prove-the-port) passes with either connector.

## What a trial user can do at the end of each step

| After | What someone can try | What the owner can see |
|---|---|---|
| Step 1 | Nothing new. The executable starts, updates itself and says it cannot print | The tests of starts, stops and warning answers pass with the Python connector as a process, and catch each planted fault |
| Step 2 | Nothing for a user. An agent sends a print to the simulated printer with the connections, and plays one through the run loop on the wire, apart from each other | One print, its start rules and its kill points pass with the Rust connector |
| Step 3 | Still nothing for a user | Every test of starts, stops and warning answers, then all tests of both halves, pass with either connector |
| Step 4 | Everything: paste the line, pair or move over, print, stop, answer a warning, see the camera, go back | The whole program printing on the simulated printer on Mac, Windows and Linux |

Until step 4 is on `main` and deployed, the served executable goes on saying that it cannot print. No unfinished
state reaches a user, because the port's branch merges to `main` whole.

## Review and shipping

- **A review when E has finished,** of units D and E only, by an agent that wrote neither. It asks one question:
  how could this start a second print, or send a message meant for another pause?
- **A review of the joined whole after step 4,** once, by another agent. It presses on what the tests cannot show:
  threads, secrets, and what differs between Mac and Windows.
- **One pull request to `main`.** The joined suites run once on it, and it ships when they pass.

**Resources.** Two Rust units may compile at once on this machine, each with a target folder of its own and
`CARGO_BUILD_JOBS=2`; in step 2, unit G shares E's folder, since E waits for G's first merge. The whole suites run
one at a time. A unit's folder goes when it has merged.

## The owner's choice: which printer is first

**What it is.** No contained test can show that a real H2S accepts the Rust connector's connections. Someone's first
print with it does. Three things are only learned there: whether the file port agrees on a cipher, whether the
messages arrive in the form sent, and whether the system lets an unsigned program reach the printer.

| Option | What it costs | What a user sees |
|---|---|---|
| The owner's H2S first, then the trial | One move by hand, one print, one stop, one camera picture, and the way back if something fails | Trial users get a program that has printed once on a real printer |
| A trial user's printer first | Nothing of the owner's time. A fault is met by someone who did not expect it, and is read from the log | That user may have to go back to `connector.py`, which takes one command and keeps the pairing |

**What the code does if it fails.** An upload that cannot agree on a cipher ends the job before the start command, so
nothing prints and the page says that the file could not be sent. A job on the simulated printer passes the
same path.

**Recommendation:** the owner's H2S first, as the last lines of
the session at the H2S that is already planned. Nothing in the building waits for this choice.

**What is not known:** the cipher of the H2S's file port, which the Python connector reports at its
next upload. If that report comes before unit F ends, the largest of the three unknowns is gone before
anyone's first print.
