# Printer delivery after the first prints at the H2S: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps
> use checkbox (`- [ ]`) syntax for tracking.

Written Fri 2026-12-04, Pacific time, and changed the same day by its adversarial review
([what was folded in](#adversarial-review-folded-in)). It gives no time estimates and no
priorities.

**Goal:** A person sets the printer connector up with a download and two short commands
and prints without help, and when something goes wrong PenguinSlicer says what, as
specifically as the printer's own screen does.

**Architecture:** The connector does only what must happen where the printer can be
reached; the relay owns everything a user reads and reads the printer's report itself,
through tables; the server sends the connector data, never behaviour. The contracts fix
every name and shape first, then the printer's messages are kept in the server's log, and
everything after is built against what the H2S really sends.

**Tech stack:** Python 3.11 (`uv` projects: `delivery/`, `front/`, `slice/`, `together/`),
the printer library `bambulabs_api` 2.6.6 over paho MQTT and FTPS, Flask for the relay's
connector routes, plain JavaScript on Node's test runner for the wizard, Chromium through
Playwright for the browser and joined suites.

**Spec:** [the design](../specs/2026-12-03-printer-after-first-prints-design.md), approved
by the owner on Fri 2026-12-04. What happened at the printer is in
[the record of the first setup](../orchestration/printer/first-setup-at-the-h2s.md), items
1 to 14. Executors read both, and `CLAUDE.md`.

**The task detail is in five files beside this one:**
[PR-2, the contracts](2026-12-04-printer-after-first-prints/02-contracts.md);
[PR-3, printer messages in telemetry](2026-12-04-printer-after-first-prints/03-printer-messages.md);
[PR-4 to PR-7, setting up](2026-12-04-printer-after-first-prints/04-setting-up.md);
[PR-8 to PR-11, while a print is going](2026-12-04-printer-after-first-prints/05-while-a-print-is-going.md);
[PR-12 to PR-15, files, nozzle, filament and closing](2026-12-04-printer-after-first-prints/06-files-nozzle-filament.md).

## Global constraints

- **One name per thing:** connector (a user reads "the printer connector"), relay, front
  server, wizard, filament source, print stop, printer's status, printer message, fault,
  "the computer the printer connector runs on". "Daemon" is used nowhere, and no sentence
  says a computer is beside the printer. Two things were both called a report and are
  told apart everywhere: a **telemetry report** is one thing a connector tells the server
  about itself; **the printer's report** is the printer's merged `print` object, which the
  connector passes on in each sync as `printer_report`. A **printer message** is neither:
  it is one message as the printer sent it.
- **The connector does as little as possible.** A change that could be made on either side
  is made in the relay. Every task that changes the connector carries a line "Why this
  could not be the relay's"; a reviewer rejects a connector change whose line does not
  hold.
- **The server sends data, never behaviour.** Every new thing the relay sends the connector
  (a filament source, a print stop, names of files, whether to send printer messages) is
  checked by the connector against a fixed shape, and each action checks for itself, from
  what the connector sees of the printer, that it is safe.
- **Three rules stay the connector's and are never weakened:** a print is never started
  twice; a print stop reaches only its own print; a file is never removed while it prints.
  No task touches the start gate, the note of a start or the timed rules.
- **Believed is not known.** Nothing in the spec's table "What is not yet seen from the
  H2S" is built as a fact: each is read by a table in the relay, both forms where two are
  believed, and an unknown form is logged and treated as not known.
- **No Mac-only assumption in the connector.** Windows, over Tailscale, is the next system
  tried. File modes, `errno` numbers, signals, console encodings and tools are each used
  only behind a check or a per-system table.
- **A deploy at any moment interrupts no user.** Every pull request leaves `main` working
  and deployable; a connector left running across a deploy keeps working with the abilities
  it has; no record is written that the previous deploy's relay cannot read. One known
  exception, PR-1: the rename changes a key of every relay record with no reader for the
  old key, in both directions, so its deploy and any rollback of it need the store's
  printer records cleared first ([Conditions on PR-1](#conditions-on-pr-1-the-rename-before-it-merges)).
- **The quality bar of `CLAUDE.md`:** no test sleeps; time is a fake clock; the fast suites
  use no real printer, no real Orca and no fixed port and pass in any order; every failure
  a caller can see is an error report with a stable code and a test that produces it on
  purpose; a change is checked by someone who did not write it.
- **Orca's source is read, never copied.** The fault tables are data the owner decided to
  copy in (Thu 2026-12-03).
- **No secret in a log:** no access code, token or pairing code in any telemetry report.
- **The figures marked proposed in the spec** are taken as proposed: five log files of
  2 MB; 256 kB a printer message; 1 GB a connector's day; 5 GB for the log folder.

## Review focus

Five inputs the spec implies and names no test for, each most likely to bite a person
using this. Each has its test in the task that owns the code.

1. **A printer message that is not JSON, not a JSON object, or not UTF-8.** It is kept as
   sent and nothing on the connector stops. Tests in T3.6 and T3.7.
2. **A printer message that carries only part of the AMS** (only which slot is loaded).
   The list of filament sources is not lost. Test in T9.1a.
3. **A nozzle reported by a plain name with no flow, or with `flag3` present and its
   high-flow bits clear.** The flow is "not reported", never "standard", or the owner's
   high-flow H2S is refused every send. A diameter sent as `"0.6"` or as
   `0.6000000238418579` is 0.6. Tests in T13.2.
4. **`connector.py` saved as `connector (1).py`, in a folder with a space or a non-ASCII
   letter, or where the settings folder cannot be written.** Every sentence names the file
   as saved and a failure is a sentence. Tests in T4.3 and T4.9.
5. **A file in the log folder that the log did not write.** The ninety days and the size
   never remove it. Test in T3.11.

## How every task runs

- **No task starts before the rename is merged into the build branch.** The branch
  `build/printer-after-first-prints` was cut from `main` before the rename; every task is
  built on the names after it, and from T2.12 on a standing check fails any suite that
  finds the old name.
- **One implementer subagent for each task,** with test-driven development: write the
  tests the task names and see them fail for the right reason; build the least that passes
  them; run the component's fast suite; change the documents the task names; commit. A
  fresh reviewer checks each task before the next that depends on it starts.
- **Each task says** the files it touches, the tests it adds first, what it produces for
  later tasks (exact names), and what it must not touch. A task touches no file outside
  its list; if it must, it stops and says so.
- **Parallel and serial.** Each pull request's file opens with its order. Tasks marked
  parallel touch disjoint files. Tasks that share a file are serial in the order given.
  A task whose file list is given by a pattern ("every `RelaySettings(dev=True)`") finds
  the files with the `grep` the task names and lists them in its commit message.
- **Reading code.** Line numbers are of the tree with the rename applied
  (`.worktrees/connector-rename`, Fri 2026-12-04). They are places to start reading, not
  promises.
- **Commands.** One plain command with absolute paths for each call (`make -C <component>
  <target>`, `git -C <tree> …`). No `rm` on a path built from a variable. Files are
  written with the Write and Edit tools. One real Orca at a time. Pytest is run through
  the make targets, which bound it; a timeout is never put on a wrapper.
- **Documents move with the code.** A component's `README.md` and `README-details.md` never
  disagree with the code or with each other; the guide holds no code-level name. The last
  task of each pull request lists its documents.
- **Reading the H2S's messages.** From PR-8 on, each pull request begins by reading the
  front server's log folder ([the three rules](2026-12-04-printer-after-first-prints/05-while-a-print-is-going.md)).
  Where the log lacks a case the owner can make at the printer with only PR-3's connector
  running, that pull request stops and says which case; the pull requests that rest on no
  believed fact (PR-4 to PR-8) go on meanwhile.

## Conditions on PR-1, the rename, before it merges

PR-1 is in hand and its tasks are not planned here. Two things are conditions of merging
it, because this plan found them and nothing after PR-1 can repair them.

- **The store's printer records are cleared before PR-1 is deployed.** The rename changes
  the key `daemon` to `connector` in every paired-printer record and delivery job's record
  and keeps `format` at 1. The renamed relay reads only the new key: an old delivery job's
  record is unreadable, which answers that group `503`, and an old paired-printer record
  still waiting for its token raises an exception while the relay loads its records. A
  rollback of PR-1 fails the other way. The spec keeps no old form ("nothing of it is
  carried over"), so no reader for the old key is written. PR-1's description says, and
  the owner's checklist begins with: unpair the printer in PenguinSlicer, stop the
  installed connector, stop the front server, remove the `printer/` records of the
  relay's store, then deploy. Only the owner has such records.
- **One test in PR-1 fixes what an old record does:**
  `test_a_record_with_the_key_of_before_the_rename_is_unreadable_and_raises_nothing_else`
  in `delivery/relay/tests/test_relay_service.py`, on records taken from the examples as
  they stood on `main` (`git show main:contracts/examples/relay-caller/<file>` into the
  scratch folder; no new worktree). It covers a delivery job's record and a paired-printer
  record waiting for its token. If the second raises anything but `Unreadable`, the read
  at `service.py:840` is made to raise `Unreadable`; that is the whole change.

## The pull requests

In the owner's order. PR-1, the rename, is in hand; its two conditions are above. "Believed"
says which rows of the spec's table "What is not yet seen from the H2S" the pull request
rests on; those that rest on none come first.

| PR | What it builds | Sections of the spec | Record items | Believed facts it rests on |
|---|---|---|---|---|
| 2 | The contracts' change: every name and shape that passes between components, and the words | The name; The words a user reads; New entities and identifiers; Old and new together; Failures a user can see (the codes) | 5 (the sentence), 6, 7 | None |
| 3 | Printer messages in telemetry: the raised limits, the day's ceiling, the relay saying at each sync whether to send them, abilities' first name, the log folder's ninety days and size, the connector's log file, no record command | The printer's messages, kept; Old and new together (begun); What the printer connector shows (the log file) | 10 (the log holds the codes), 14 (the log file) | None. "The access code is not expected in a message" is checked by the connector and by a command |
| 4 | `connector.py` and the connector's code served by the front server; any address; an offer every six seconds; the page asking every second | One file, short commands; Pairing; Security (where the code comes from; a plain connection) | 3, 4, 7 (the commands) | None of the H2S. Of `uv`: seen at version 0.8.14 only, which `connector.py` names as the lowest version it runs with |
| 5 | The connection check | The connection check | 1, 5 | None. The Windows row stays empty |
| 6 | The connector's screen | What the printer connector shows while it runs | 14 | None |
| 7 | From the log to a test | The printer's messages, kept ("From the log to a test") | None | None |
| 8 | The fault tables from Orca and their lookup | The printer's own words for its faults (the data) | 13 | None (the tables are read in Orca's source) |
| 9 | The connector passes on the printer's report; the relay reads stages, faults and figures from it | The principle; Only this print's figures; A print waiting for a person; The printer's own words (the rest); Security (the invariant) | 8, 10, 13 | Which field carries the fault; what tells this print's figures from the last |
| 10 | The card for every user of the group; how a print ended | How a print ended; Stopping a print (who sees the card and may cancel); Security (who may act) | 12 | A stop at the screen sets a cancelling code |
| 11 | The print stop | Stopping a print | 11 | The printer stops on the library's plain message |
| 12 | Printed files removed | Files on the printer | 2 | The printer lets a file be removed after its print |
| 13 | What the plate needs; the nozzle and filament sources in the printer's status; a send refused for the nozzle | What the printer has, and what the plate needs; The nozzle | 9 (the nozzle) | The forms the nozzle and sources are reported in; that the flow is reported |
| 14 | Choosing the filament source, and starting from it | Choosing the filament source | 9 (the filament) | A print starts from the slot the start command names |
| 15 | Closing: the checklist for the owner, the spec's table row by row, the documents | What this changes; Not in this design | All, read once more | None |

Each of PR-3 to PR-14 can be deployed when merged. PR-3 is complete enough to deploy
alone, so that the owner's H2S starts filling the log before PR-4 is begun. The owner's
list [after PR-3 is deployed](#only-the-owner-at-the-h2s) holds every case that can be
made at the printer with nothing more built, so that PR-9, PR-10, PR-13 and PR-14 are
built against what the H2S sent and not against what is believed.

## New files, and what each is for

| File | Its one job | Made in |
|---|---|---|
| `contracts/connector-relay.md`, `contracts/examples/connector-relay/` | The wire between the two halves of printer delivery | PR-2 |
| `contracts/examples/to-be-built/`, `contracts/scripts/check_to_be_built.py` | Shapes fixed and not yet built; gone when PR-14 merges | PR-2 |
| `contracts/scripts/check_no_old_name.py` | The standing check that "daemon" is in no tracked file or file's name | PR-2 |
| `contracts/examples/connector-relay/filament-source-places.json` | The places a start can name and the number each becomes, read by a test on each side | PR-2 (to be built), PR-14 |
| `delivery/relay/penguin_delivery_relay/abilities.py`, `delivery/connector/penguin_delivery_connector/abilities.py` | Each side's own list, the header's reading and writing | PR-3 |
| `…connector/printer_messages.py` | The byte-bounded store of printer messages waiting to be sent | PR-3 |
| `…connector/log_file.py` | The five files of 2 MB | PR-3 |
| `front/src/penguin_front/log_retention.py` | Ninety days and 5 GB for the log folder | PR-3 |
| `delivery/scripts/printer_messages.py` | Reading printer messages out of a log folder: a summary, a search for the access code, a scenario | PR-3, PR-7 |
| `…connector/entry.py`, `commands.py`, `delivery/connector/connector.py` | What `connector.py` calls; the command in each system's form; the file itself | PR-4 |
| `…relay/connector_files.py`, `front/src/penguin_front/connector_files.py` | Packing the wheel; serving it and `connector.py` | PR-4 |
| `…connector/system_check.py`, `connection_check.py` | The one per-system question; the six steps | PR-5 |
| `…connector/telling.py`, `print_sighting.py` | The screen, the log file and telemetry behind one function; the watch of the current print (`PrintSighting`, named apart from the existing `PrinterWatch`, which watches for the printer's silence) | PR-6 |
| `…relay/fault_tables/*.json`, `faults.py`, `delivery/scripts/take_fault_tables.py` | Orca's tables as data; keys and lookup; the command that takes them | PR-8 |
| `…connector/printer_report.py` | The connector's own merge of the printer's report, and its bound | PR-9 |
| `…relay/printer_reading.py` | Every table that reads the printer's report: stages, faults, figures, nozzle, filament sources | PR-9, PR-13 |
| `…relay/plate_fit.py` | Whether a plate suits the printer: the nozzle's verdict, the choice of source | PR-13, PR-14 |
| `docs/orchestration/printer/h2s-messages.md` | What the H2S was seen to send, by key path | PR-8 on |

## Names and shapes this plan fixes

The contracts hold them in full ([PR-2](2026-12-04-printer-after-first-prints/02-contracts.md)).
In short:

| Thing | Name and shape |
|---|---|
| Abilities | Header `X-PenguinSlicer-Abilities` on every connector request and every relay answer. Names: `printer_messages`, `fault_codes`, `filament_sources`, `print_stop`, `remove_files` |
| A printer message, on the wire | The telemetry request's own list `printer_messages`, beside `reports`: each `{seq, at, bytes, message (an object) or raw_base64, access_code_found}`, in rising `seq`. The answer's `printer_messages_through` is the acknowledgement. The log line `printer_message` carries `connector`, `boot`, `seq`, `connector_time` |
| Whether to send them | Sync answer `printer_messages: true / false`; relay setting `printer_messages`; front server setting `PENGUIN_PRINTER_MESSAGES` (`on` or `off`; unset is `on`) |
| Telemetry's limits | 262,144 bytes a printer message; 1,048,576 bytes a telemetry request from a connector whose token verifies and 32,768 from any other; the request's `reports` stay within 32,768 bytes and 50; 1,073,741,824 bytes of printer messages a connector's UTC day; other telemetry reports keep 5,000 a day |
| The connector's code, as served | `GET /connector.py`; `GET /connector/penguin_delivery_connector-1.1.0-py3-none-any.whl`; the call `penguin_delivery_connector.entry.run(address=, script=, home=, fetched=, fetch_error=, argv=)`; `connector.py` names `uv` 0.8.14 as the lowest it runs with |
| The printer's report | Sync body `printer_report` (the merged `print` object, at most 49,152 bytes) and `printer_report_cut`. Sent by a connector that lists `fault_codes` |
| The print the connector is watching | Sync body `watching: {id, job}`; a watch id is `w` and 16 hexadecimal digits |
| A print stop | Page: `POST /api/printer/print-stop` `{"print"}`. Relay: `stop_print(asker, print_id)`. Connector: sync answer `print_stop: {id, watch, job}`, sync body `print_stops_sent` (each id repeated at every sync for as long as the relay gives that print stop). Store: the paired-printer record's `print_stop` |
| The ending "stopped" | Page: `ended: "stopped"` with `stopped_by`; final state `cancelled`. Record: `ended: "cancelled"` with `stopped_by` |
| A fault | `printer_fault: {code, message, kind}`; keys of 8 and 16 capital hexadecimal digits; shown in groups of four |
| Figures and stages | Each figure null until it is this print's; `printer_stages_seen`. The delivery job's record keeps `printer_stages_seen`, `figures_first` and `figures_given` |
| What a plate needs | Summary fields `material`, `nozzle_diameter_mm`, `nozzle_flow`; `PlateNeeds`; `SlicedFile.needs` |
| The printer's nozzle and sources | Printer object `nozzle`, `filament_sources`; with `GET /api/printer?slice=<id>`, `for_plate: {print_from, send_allowed, refusal, warnings}` |
| A filament source's place | `{"kind": "external"}` or `{"kind": "ams", "unit", "slot"}`; `print_from` in the send, the record and the job |
| Files to remove | The acknowledgement's `printer_file` (the name the connector wrote on the printer), kept in the record; sync answer `remove`, holding those names; sync body `removed`; record field `file_removed_at` |
| The connection check | Telemetry event `connection_checked`; steps `ports`, `system`, `tls`, `login`, `first_message`, `file_port` |
| New codes | `delivery.nozzle_mismatch`, `delivery.filament_source_gone`, `delivery.filament_source_empty`, `delivery.filament_source_unnamable`, `delivery.filament_source_empty_at_start`, `delivery.nothing_printing`, `delivery.print_stop_unavailable`, `delivery.print_stop_lapsed`, `delivery.printer_did_not_stop`, `delivery.print_ended_while_waiting`, and the six `delivery.check_…` codes. `delivery.upload_failed` is reworded; `delivery.print_stopped` goes |

## Decisions taken where the spec is silent

Each is the simplest thing that fits the spec. Those marked **departs** do not meet a
sentence of the spec as written, and say why.

### The contracts

1. **Shapes not yet built live under `contracts/examples/to-be-built/`** with a script that
   holds them, because the tests hold the code to the as-built examples and `main` must
   keep working between pull requests.
2. **The connector's and the relay's wire becomes a contract** (`connector-relay.md`). The
   two halves now deploy at different moments, and the owner's step fixes every shape that
   passes between components.
3. **Abilities travel in one header,** on every request and every answer. That is "every
   exchange" in one place on each side, with no body's shape changed.
4. **The five abilities are the spec's five names, each meaning one thing.** `fault_codes`
   means the connector passes on the printer's report, whole; the relay reads the faults,
   the figures, the nozzle and the filament sources from whatever the report holds.
   `filament_sources` means the connector starts a print from a chosen source. The spec
   words `filament_sources` as "passing on the nozzle and filament sources"; passing on
   is one behaviour and has one name here.
5. **The relay refuses no version.** `oldest_connector_version`, the `403 outdated` answer
   and `current_connector_version` go. "Out of date" means the relay lists an ability the
   connector does not.
6. **The connector's id keeps its first letter `d`.** It is not the word, and a test pins
   it.
7. **A stopped print's record is `ended: "cancelled"` with `stopped_by`,** and the page is
   told `stopped`. A record with a new `ended` value would be refused by the previous
   deploy's relay, which then answers that whole group `503` during a deploy and after a
   rollback.
8. **A print that ended while it waited with a fault, with no sign of a stop,** ends
   `failed` with its own code, `delivery.print_ended_while_waiting`; the wizard's line for
   that code says "ended", neither "stopped" nor "failed".
9. **The nozzle's metal is not passed to the page.** The spec says "material" for the
   filament and for the nozzle; nothing checks the nozzle's, so "material" means the
   filament's only.
10. **Two materials match when equal after trimming and upper-casing.**
11. **The plate reaches the printer's status by `GET /api/printer?slice=<id>`.** The spec
    puts the preselection, the warning and the nozzle's verdict in the printer's status,
    which names no plate today; the rule stays in the relay.
12. **A sliced file with no needs, and a printer that reports no nozzle, are not checked.**
    A sliced file from before the deploy lives two hours.
13. **A send with no filament source prints from the external spool,** as today: a page of
    the previous version sends none.
14. **Every request that names a delivery job answers any user of the group,** Stop
    following and the progress stream included; "the user's own delivery jobs" stays the
    user's own. The Security section says there are no permissions inside a group.
15. **"Seven contract examples say beside" is eight files,** with two contract sentences
    and one README row besides.

### Printer messages, telemetry and the log

16. **"As sent" means the same JSON value, not the same bytes.** A message travels as an
    object, so that the log can be searched; a payload that is not a JSON object travels
    as base64. The length as sent is kept beside it. Inside a printer message the front
    server's log withholds only a key named `access_code`; the other names it withholds
    elsewhere (`token`, `download`, `password`, `cookie`, `authorization`, `pairing_code`,
    `secret_key`) are left as the printer sent them, and no key is renamed. Those names
    are the relay's own vocabulary, a printer's field of the same name is not the relay's
    secret, and a changed message would be false evidence for every later pull request.
    This narrows a security rule and is
    [shown to the owner](#what-the-owner-is-shown-before-the-build-goes-on).
17. **The connector replaces its access code inside a printer message** and marks it.
    **Departs** from "as sent" in the one case that matters, so that "no secret in
    a log" holds even then. The code is replaced wherever its characters occur: in a
    text, in a key, as a number, and in the raw bytes of a payload that is not a JSON
    object, before those bytes are encoded. Eight digits can occur by chance (in a serial,
    a file's name, a time), so the search command counts the marked messages and prints
    the key path of each, and the owner tells a real occurrence from a coincidence.
18. **Printer messages are heard by wrapping paho's own callback,** so that a message the
    printer library cannot parse is still kept.
19. **"Turned off or down" is on or off.** Thinning is out of the design, so "down" has no
    meaning yet. One front server setting turns it: `on` or `off`, unset meaning `on`,
    read by its own small reader (the other flags are `1` or unset, with unset meaning
    off). With it off the relay also drops any printer message a connector sends anyway.
20. **The day's ceiling counts the bytes of printer messages only.** Other telemetry
    reports keep their 5,000 a day, so that a connector whose printer messages reached the
    ceiling still reports its errors, a job's steps and the connection check. The count
    is kept in the relay's memory, so a deploy starts a new allowance. **Departs** from
    the spec's "what it can add to the log in a day is bounded by the ceiling": across
    deploys the bound that always holds is the log folder's 5 GB.
21. **A telemetry request may be 1 MiB only from a connector whose token verifies,**
    checked before the body is read. Any other telemetry request stays at 32,768 bytes,
    refused from its stated length without being read, so "the limits without a token
    stay as they are" holds for the body's size too. Every other connector request is
    64 kB as now. 1 MiB is under the front server's own bound of 7,864,320 bytes.
22. **The connector holds at most 8 MiB of printer messages** that the relay has not
    acknowledged, dropping the oldest and saying so; other telemetry reports keep their
    own memory of 500. *Proposed figure, the builder's.*
23. **Printer messages are written to the log's files and not to standard output;** one
    printed line a minute says how many were kept. **Departs** from the front server's rule
    that every line is printed. Printed, an hour's print would put about 10 MB into the
    terminal and the host's log view, where a person reads the other lines.
24. **The front server's memory of unwritten log lines is bounded at 64 MiB** as well as
    100,000 lines. *Proposed figure, the builder's.*
25. **The log folder's oldest file is the one whose name sorts first** (the names are the
    minute written, in UTC). Only files of the log's own name form are ever removed. Hosted,
    the bucket's rule does it and this does not run.
26. **5 GB against 1 GB a day:** one flooding connector fills the folder in five days,
    after which the size, not the ninety days, decides what every component keeps. Taken as
    proposed and written into the front server's guide.
27. **Only `run` writes the connector's log file.** `pair` and `status` write none: two
    processes rotating one file collide on Windows.
28. **Every line of the log file has its telemetry report.** A line whose kind is one of
    telemetry's events goes as that event; any other goes as the event `note`, with its
    kind and its cleaned fields. No event carries a log line's text. A test scans every
    kind the connector notes.
29. **"From the log to a test" is printer delivery's command,** reading a log folder by
    path. It also replaces any IPv4 address, each unit's serial and each spool's tag, and
    fails if the access code is anywhere.
30. **The record command and the simulator's `recording` key go in PR-3.**

### The connector's file, and any address

31. **The command in every sentence is the form that works on that computer:** on Windows,
    and wherever the file has no execute bit, `uv run connector.py pair`; otherwise
    `./connector.py pair`. **Departs** from "nothing else is typed": a file downloaded by a
    browser has no execute bit, so `./connector.py` needs `chmod +x` first. The page "How
    to pair a printer" gives macOS and Linux one line that downloads the file and sets the
    bit.
32. **`connector.py` fetches by running `uv sync --script … --reinstall-package` itself,
    then imports the connector.** The shebang alone cannot both fetch again and fall back.
    It waits 10 s and retries once (`uv`'s own default is about two minutes). The fetch
    resolves the wheel's five pins again each time, so bringing the code up to date needs
    both PenguinSlicer's address and the public package index to answer. The fallback
    line therefore blames neither ("Could not fetch the printer connector's latest code;
    running the copy on this computer."), and the last lines of `uv`'s error go to the
    server in the `connector_started` report.
33. **On the very first start with the server not answering, or with a `uv` older than
    0.8.14, `uv`'s own error is shown.** **Departs** from the screen's rule; nothing of
    `connector.py` has run yet. Accepted. `connector.py` names 0.8.14 as the lowest `uv`
    in its own first lines, so an older one says so itself and never runs old code under
    the fallback line for good.
34. **The connector's code is one wheel, built by the standard library at the front
    server's start** from the checkout. A source archive would make `uv` fetch an unpinned
    build package on the user's computer. On one machine "at its deploy" is "at each
    start"; hosted, the image holds `delivery/connector/` (phase 3 builds the image).
35. **The connector package's version is 1.1.0 for good.** `uv` refuses a wheel whose file
    name does not carry its real version, and every `connector.py` ever downloaded names
    that file. So that the log still says which code a connector runs, the packing writes
    one constant into the wheel, `code_of`: the first twelve hexadecimal digits of the
    SHA-256 of the package's files. `connector_started` carries it. It decides nothing.
36. **The call from `connector.py` into the package is a contract** that every later
    connector accepts.
37. **The address in `connector.py` is the front server's `PENGUIN_BASE_URL`,** never
    anything of the request, checked against a strict form and written as a quoted literal.
    For a connector on another computer the owner sets it to the address that computer
    reaches. The setting's default names loopback on one port whatever the front server
    listens on, so `connector.py` is served only when the setting was set, and only to a
    request whose `Host` is the setting's host and port (a comparison, nothing of the
    request is written). Otherwise the answer is a plain sentence naming the setting.
38. **The settings folder is `printer-connector/` beside the file,** holding the settings,
    the downloads and the log files. On Windows it is protected only by the folder the
    person chose; the page says not to use a folder synced to a cloud.
39. **`connector.py` asks for a Python from 3.11 to 3.14,** so that a future `uv` cannot
    pick one the pins have no wheels for. When `uv` downloads a Python it comes from
    GitHub, a source the spec does not name; the documents say so.
40. **The relay takes plain HTTP too.** "Any address accepted" cannot be met by the
    connector alone, since the relay refuses plain HTTP outside its development mode;
    `RelaySettings.dev` goes.
41. **`run` refuses settings paired to another address** than the one its `connector.py`
    names, and says how to pair. A token is never silently pointed at another server.
42. **At six seconds an offer, one unpaired connector uses the relay's whole limit of ten
    offers a minute for an address.** A second one behind the same address waits its
    `Retry-After`. The guide's "room for five" is corrected.
43. **Only the tab that paired asks every second,** ending at the first state other than
    "not heard from".
44. **The joined test of a previous connector stays retired.** The rename retired it
    (that connector speaks routes the relay no longer serves). A client that lists no
    abilities stands for an older connector, across the two halves, from PR-3 on.
45. **The joined test with the real `uv` and the real connector is its own make target,**
    since the five pins come from the public package index. The fetch, the changed code and
    the server not answering are also tested with a toy wheel over loopback only.

### The connection check and the screen

46. **When `pair` hears no printer, it asks for the address first and then runs the
    check;** if the check finds something on this computer in the way, that sentence comes
    before any other question. **Departs** from "says so before asking for an address": the
    check's second step needs an address.
47. **`pair` and `status` send the check's reports without the token,** so a `status`
    beside a running `run` does not replace the relay's telemetry key for that connector.
48. **Windows finds nothing in the way,** whatever fails, until a run on Windows gives
    evidence. A timeout never blames a system.
49. **The first-message step waits as long as today:** 20 s for `pair`, 10 s for `status`.
50. **The line "nothing sent to print" leaves the screen altogether.**
51. **The screen says how a print ended in the connector's own short words** ("The print
    finished.", "The print ended at the printer."), from the class of the ending. The
    relay's sentence is not available to a connector the server may not be answering.

### While a print is going

52. **The connector passes the printer's whole merged `print` object** (at most 48 kB; past
    that, a fixed list of keys and a mark). The principle says "as reported"; a third form
    is then read by changing the relay alone, as long as the printer's report is under
    48 kB. Past it, a key outside the fixed list needs a change to the connector; T9.0
    writes down how large the H2S's report really is.
53. **The connector keeps its own merge of the printer's report.** The printer library
    merges one level deep and loses the list of AMS units when a message carries part of
    it.
54. **The connector's state comes from the printer's main state alone,** every state of
    it: idle is idle and a pause is "paused" whatever faults are set. A fault's severity
    is its meaning, and meaning is the relay's. The relay decides "waiting for a person"
    from the stage and the faults, and how a print ended from the printer's report. For an idle
    printer the relay keeps what a user sees today, read from the printer's report itself: an
    error of the print, or a health report of level 1 or 2, shows the printer as failed;
    a health report of level 3 or 4 leaves it free.
55. **The fault tables come from Orca `v2.5.3`,** named in the relay's `pyproject.toml` and
    in printer delivery's "Upstream" table, fetched file by file. The slice service's
    Orca 2.4.2 ships four models' tables; the spec asks for seven.
56. **The two cancelling codes are `0300400C` and `0500400E`.** The relay as built calls
    the second an open door; that goes.
57. **"The most serious" health report is the one of the lowest level from 1 to 4,** as
    Orca reads the number.
58. **"Not known yet" is the wizard's words** for a figure the relay withholds. The busy
    card and the details leave such a figure out.
59. **The time left stays while a print waits;** only the expected finish goes, as the spec
    says.
60. **The waiting card's head is "Waiting for a person";** the fault is in the message
    under it.
61. **The lines with a time and "you" are the wizard's sentences,** built from what the
    relay gives (the ending, who, when, the quoted fault). **Departs** from "the relay owns
    every sentence about a print": only the browser knows its time zone and who is looking.
62. **Every ending shows one line in the place of the last-print note,** for the sender
    only, finished included. A user who did not send the print sees the card go and Send
    come back.
63. **A send that ended before printing** shows the error report's own sentences.
64. **The line to check that the plate is clear stays** above the button that sends again.
65. **The question before a stop uses the plate's description as the contract writes it:**
    "Stop Alex Chen's print of 2 instances of Pulley v3?"; "Stop your print of …?" for the
    user's own.
66. **A page of the previous version, shown a stopped print, says "Sending cancelled."**
    No version is released and only the owner has a page; accepted, and not tested.

### The print stop, files, nozzle and filament source

67. **A print stop names a watch id.** The connector gives each unbroken watch of a print
    an id; the relay names the id it held when the print stop was asked. "Watched without a
    break since before the print stop was asked" is then data, with no clocks compared. A
    restarted connector has new ids and sends nothing.
68. **A print stop pressed before the printer shows the print names the delivery job,** and
    the connector acts only for the first watch of a job that this process started.
69. **The connector says only "sent".** A print stop it cannot act on is left to lapse at
    the relay's minute, with a telemetry report of why.
70. **One live print stop for a printer,** kept on the paired-printer record, for a print
    sent from PenguinSlicer and for one that was not. Two users pressing at once make one.
71. **The minute and the thirty seconds are checked on the relay's round and on each status
    request,** so neither fires five seconds late.
72. **After "did not stop" or "could not be stopped", Stop print comes back;** a second
    press is a new print stop.
73. **Stop following stays,** for a print gone quiet, beside Stop print.
74. **Neither stop message names a print,** so the printer stops whatever it is printing. A
    print that begins between the connector's check and the printer reading the message
    cannot be told apart. Written into the guide as the window that remains.
75. **The stop is the printer library's plain form, sent with a 5 s limit;** Orca's form is
    one constant away.
76. **The connector removes only names of its own form,** with no folder, when no delivery
    job is running in its process, one a tick. A removal that is not confirmed is not
    remembered: the relay names the file again. The relay holds no copy of the naming
    rule: the connector says in a job's acknowledgement the name it wrote on the printer,
    the relay keeps that name in the record and sends it back.
77. **A file not removed within a day of its job's end is never named again,** since the
    record is gone.
78. **The external spool's start keeps `ams_mapping [0]`,** the one form that has run on the
    H2S.
79. **"Holds a spool"** is the relay's reading: a slot with a material and, where the
    printer reports presence bits, its bit set, the bit's field and place taken from one
    table by the unit's kind (believed: an AMS HT unit's presence is in another field than
    an AMS's). The external spool is taken as present. The connector's own look at the
    start reads no bits: it ends a send only when it finds the chosen slot's tray in its
    merged report and that tray names no material. A slot it does not find is "not
    known": the print starts and a telemetry report says so.
80. **The simulated printer's serial begins `093`,** so the fault tables are met.

### What passes between the halves, and what a failure does to it

81. **Printer messages are their own list in the telemetry request,** numbered by their
    own `seq` for each run of the connector, with their own acknowledgement
    (`printer_messages_through`) and their own mark in the relay for each connector and
    run. The other telemetry reports are one rising number with one mark, where a
    telemetry report that waits for the minute's limit holds back everything numbered
    after it; in one sequence, printer messages would be limited after all. They still
    travel by the same request, under the same token. **Departs** in the letter from "one
    more kind of report beside its others".
82. **A printer message is forgotten by the connector only when the relay has acknowledged
    it** or the 8 MiB bound pushed it out, counted. A request that fails, is refused or
    is limited loses none and sends none twice.
83. **A request holds as many printer messages as fit its bytes.** The count of 50 bounds
    the other telemetry reports only. At one request every ten seconds that is 1 MiB of
    printer messages every ten seconds, far above anything expected; the summary command
    prints the real rate.
84. **The connector sends the larger request only to a relay that lists
    `printer_messages`.** To any other relay its request is as today: 32,768 bytes and no
    list of printer messages.
85. **Before it is told whether to send, a connector holds printer messages,** within the
    same 8 MiB; told yes, it sends them; told no, it discards each as it arrives and
    counts none. An unpaired connector holds too and sends none: the printer's whole
    report comes within a second of each connection, which on a first run is before the
    pairing, and the log must hold it. What was held is sent once the connector is paired
    and told yes.
86. **The search for the access code reads the code from the environment** (the variable
    `PENGUIN_PRINTER_ACCESS_CODE`), or else from the connector's own settings file by the
    path of its folder. No file is made to hold the code.
87. **The connector's requests follow no redirect.** A redirect is a failure of its own,
    with a line that says the server redirected. The token and a download's secret go
    only to the address the connector was given.
88. **An address has no path.** PenguinSlicer is served at the root of its address; an
    address with a path is refused by the connector and by the front server's check.
89. **`entry.run` imports every module of the connector and the printer library before it
    runs a command.** A `pair` or `status` started beside a running `run` installs the
    package again into the environment `run` uses; a module `run` had not yet imported
    would then come from the new code. Every command fetches, `status` included, so that
    `connector.py` has one path and no command's name frozen in it.
90. **A print stop the connector has sent is named again in every sync** for as long as
    the relay gives it, so a sync lost to a deploy or a failure does not lose the fact.
    The relay takes the repeat as the same fact.
91. **A figure is this print's once it has been seen to change since the start.** The
    relay keeps the first percent and layer it reads after the start was allowed (or when
    the watch began). A figure is given once the percent is above zero and differs from
    that first percent, or the layer is at least 1, below the layer count and differs from
    that first layer; then for the rest of the print. The spec's rule alone (percent above
    zero, or layer below the count) takes the left-over "20 of 59" of a print stopped
    partway, or "0 of 59", as this print's. One function in the relay, so the log can
    replace it.
92. **A nozzle's diameter is read from a number or a numeric text, rounded to 0.01 mm.**
    Anything else is "not reported". `flag3` can only say high flow, and only with its
    high-flow bits set; it never says standard.
93. **The connector's log file stays bounded when a rotation fails.** The file is closed
    before each rotation; after a failed one, writing stops once the file is twice its
    size, and the lines dropped are counted.
94. **A delivery job that ends before it prints has its line on the connector's screen:**
    "The print could not be sent to the printer." with the connector's own short words for
    the step that failed.
95. **"Daemon" is kept out by a standing check,** a script the fast suites run, not by a
    search run once.
96. **A printer that ignores the chosen slot is written to the log** (the source the
    printer loaded after the start differs from the one the start named). The spec's
    fallback, the Send step saying which source will be used, is not built until T14.0 or
    that line shows it is needed.
97. **The page "How to pair a printer" gains more than the new words and commands:** `uv`'s
    lowest version and where to get it, the one line that downloads the file and sets its
    execute bit, where not to put the file, and where the H2S shows each value. **Departs**
    from "these words and the new commands and no more"; each is something a person
    cannot set up without.

## The four parts the owner's review added

The owner's review added these to the spec after its two adversarial reviews, so the spec's
own text of them was never reviewed that way; this plan's adversarial review read them with
extra care. Each risk has the test or the review that answers it. The reviewer of PR-2, PR-3 and PR-4 reads this section first,
and each of those pull requests gets a security review of its diff beside the ordinary one.

### The connector served by the front server

| Risk | What answers it |
|---|---|
| The front server now hands out code that runs on users' computers. Text from a request reaching that code would let anyone who can send a request write it | The address is `PENGUIN_BASE_URL` only, strict form, quoted (T4.5: `test_the_address_is_never_taken_from_the_request`, `test_a_base_url_that_fails_the_strict_form_stops_the_start`, `test_the_served_file_parses_as_python…`) |
| A path under `/connector/` reaching a file outside the wheel | Two fixed routes, bytes held in memory from the start (T4.5: `test_no_other_path_under_connector_is_served`) |
| A cache serving a previous deploy's code | `no-store` on both answers (T4.5: `test_the_headers`) |
| `connector.py` is frozen once downloaded; a later connector that changes the call breaks every copy at its next start | The call is a contract with an example; T4.3: `test_the_entry_accepts_exactly_the_contracts_keyword_arguments`; the version frozen by test (T4.4) |
| The wheel is made by hand: an invalid one fails only on a user's computer | T4.4's tests of `RECORD` and `METADATA`; the real `uv` installs it (T4.10) |
| The pins are not what the wheel asks for | T4.4: `test_metadata_names_the_five_pins_exactly_as_pyproject_does` |
| The fetch fails and the old code runs with nobody knowing | The dated fallback line; `fetched`, `fetch_error` and `code_of` in the `connector_started` report (T4.3, T4.4, T4.6) |
| The fetch needs the public package index as well as PenguinSlicer, so it fails on a network that blocks the index though the server answered | The fallback line blames neither; `fetch_error` says which; T4.9's toy wheel with one dependency, run with the dependency's folder gone. Written into the guide: bringing the code up to date needs both |
| An older `uv` fails every fetch and the person runs old code for good | `connector.py` names 0.8.14 as the lowest `uv`; an older one stops with `uv`'s own sentence (T4.6, T4.9). A later `uv` may change how it keeps a script's environment: T4.9 runs with whatever `uv` is installed and is the only check |
| A front server whose `PENGUIN_BASE_URL` was never set hands out a `connector.py` naming loopback on port 8600, which on the connector's computer is that computer itself | Served only when the setting was set and the request's `Host` is the setting's (T4.5); the joined front server is started with the setting (T4.10) |
| Over an `http://` address the connector's code itself is fetched unencrypted at every start: whoever is on the path chooses what runs on that computer at its next start | Not built against. Written where the person reads it (T4.11) and [shown to the owner](#what-the-owner-is-shown-before-the-build-goes-on): the spec accepted only the token and the sliced files in clear |
| A start waits two minutes on a server that does not answer | T4.6: `test_the_fetch_is_asked_with_reinstall_and_the_short_waits`; T4.9 with the server stopped |
| `pair` or `status` started beside a running `run` fetches into the environment `run` uses, on every system: a module `run` imports later is the new code or is missing | `entry.run` imports everything first (T4.3: a scan finds no import inside a function). On Windows a held file may still not be replaced: on the owner's checklist; the guide says what the fallback line means |
| Settings beside the file on Windows: the access code is protected only by the folder | The page says where not to put the file; the guide's "not in this version" stays. Not solved |
| A network that intercepts TLS fails `uv`'s fetch | Written down; `UV_NATIVE_TLS` named in the guide. Not solved |
| Whoever can deploy the front server decides what runs on every connector's computer | The spec accepts it (Security). The front server's guide says so in plain words |
| Hosted, no container exists: "packed at deploy" is not built | Decision 34; phase 3's plan gains the line |

### Printer messages in telemetry

| Risk | What answers it |
|---|---|
| The access code inside a printer message reaches the log | The connector replaces and marks it, in an object and in the raw bytes of any other payload (T3.7); the front server withholds a key named `access_code` inside the object (T3.10); the secret guard reads every printer message in every test; `make -C delivery printer-messages-secret` on the real log decodes base64 and reads keys and numbers; the owner's first read |
| Cleaning alters a message (a fault code looks like a pairing code; a printer's field is named `download`) | T3.4: `test_a_printer_message_is_not_cleaned`; T3.10: `test_a_key_named_download_inside_a_printer_message_is_kept_as_sent` (decision 16) |
| A printer message is lost or kept twice when a request fails, is refused or is limited | Its own `seq` and acknowledgement (decisions 81, 82); T3.4 and T3.7's tests of a failed request, a limited one and a lost answer |
| The printer's whole report, sent within a second of the connection, is dropped because the connector was not yet told to send | Held until told (decision 85); T3.7; T3.14's first kept message holds `print.gcode_state` |
| A caller with no token posts 1 MiB bodies, each parsed in full | The larger body only with a token that verifies, decided before the body is read (T3.4) |
| A connector of this pull request sends a body an earlier relay refuses, after a rollback | 32,768 bytes unless the relay lists `printer_messages` (T3.7) |
| A broken or hostile connector fills the disk | The day's ceiling for printer messages (T3.4), the folder's size (T3.11). The ceiling is in memory: a restart renews it, so the folder's size is the bound that always holds (decision 20) |
| A printer that reports all day while idle reaches the ceiling, and the connector's other telemetry reports are lost with it | Only printer messages count toward the ceiling (T3.4: `test_other_reports_are_kept_after_printer_messages_reach_the_days_ceiling`). The summary command prints bytes for each hour, idle and printing apart; the owner reads it before leaving the connector running overnight |
| The folder's size erases every component's older history after a flood | Decision 26; in the guide. Not solved |
| 256 kB lines exhaust the front server's memory while the folder cannot be written | T3.10: the byte bound |
| A printer message of the largest size is refused by a body limit on the way | T3.4 (the relay), T3.10 (through the running front server) |
| Work or a failure on paho's thread stalls the connector's hearing of the printer | T3.6: the hook appends only and never raises |
| The connector's memory grows through a long silence | T3.7: the byte-bounded store, oldest dropped and said |
| A printer that sends many messages a second falls behind | A request holds as many as fit 1 MiB (decision 83); T3.7: twenty a second for a minute, none dropped. The summary command shows the real rate and its peak |
| The log folder, which now holds serials and file names, is readable by other accounts of the machine | No mechanism. The front server's guide says, under "The log", who can read the folder on one machine and that where it is put is the owner's choice (T3.15) |
| Printer messages from a connector with no token are kept | T3.4: `test_a_printer_message_without_a_token_is_dropped`; T3.7; T3.14 |
| A printer message's own `time` field collides with the line's | It travels inside `message`; the report's time is `connector_time` (T3.10) |
| What a message holds (serials, file names, perhaps an address) reaches the public repository | Only through `scenario-from-log`, which cleans and prints what it replaced and what it left; the owner reads it first (T7.2) |
| Turning them off does not stop them | T3.5, T3.7, T3.14; a connector that sends them anyway has them dropped by the relay (T3.4: `test_with_the_setting_off_a_printer_message_sent_anyway_is_dropped`) |

### Any address accepted

| Risk | What answers it |
|---|---|
| Over plain HTTP the token and the sliced files travel in clear | The spec accepts it. The guide for the person who sets one up says it in one sentence; no screen line warns |
| The relay still refuses plain HTTP, so the decision is not met | T4.2 |
| Something that is not an address is taken | T4.1: `test_an_address_that_is_not_http_or_https_with_a_host_is_refused` (an address with a path is one: decision 88) |
| A server, or anyone on a plain connection, redirects a request, and the token or a download's secret is asked of another host | The connector's requests follow no redirect; a redirect is its own failure (T4.1: `test_a_redirect_is_not_followed_and_is_a_failure_of_its_own`). Hosted, `connector.py` from the hosted address names `https://`, so no redirect is met |
| A front server with the development identity, reachable from a tailnet, signs in anyone who reaches it | The existing warning; the section "A connector on another computer" repeats it (T4.11) |
| A `PENGUIN_BASE_URL` that begins `https://` switches the cookie and the framing rule to their hosted forms | Written into the same section |

### The rename

| Risk | What answers it |
|---|---|
| The rename turned the wizard's words test around: "daemon" allowed, "connector" forbidden | T2.3 rewrites it with planted sentences both ways |
| User words the rename did not touch ("beside", "the PenguinSlicer program") | T2.2 to T2.4; the words script over the examples |
| "daemon" left in a living document, a route, a field or a test's name, now or in any later pull request | T2.12: the standing check `check_no_old_name.py`, run by every fast suite; no task starts before the rename is in the build branch |
| The joined test of a previous connector cannot pass | The rename retired it (decision 44) |
| The owner's installed connector speaks routes that are gone | It is stopped and replaced (the spec, Old and new together); first on the owner's checklist |
| Records in the store written before the rename are not read after it, and the other way after a rollback | [Conditions on PR-1](#conditions-on-pr-1-the-rename-before-it-merges): the store's printer records are cleared before the deploy, and one test fixes what an old record does |

## What the owner is shown before the build goes on

Five things this plan found that the spec did not state. Each is built the way the first
sentence says unless the owner says otherwise; each can be changed later at the cost named.

### The connector's code travels in clear over a plain address

**What it is.** `connector.py` fetches the connector's code from the address it was
downloaded from, at every start. With an address that begins `http://`, that code is
fetched unencrypted. Whoever can see and change the connection chooses what runs on the
connector's computer at its next start. The spec accepted that the token and the sliced
files travel in clear; it also says a taken-over server "could not run anything on the
connector's computer" through a running connector. This goes further than both.

**What the plan builds.** No mechanism. One row in this plan, one sentence in the front
server's Security text, and one in "A connector on another computer": over a plain
address, whoever can see the connection can change the code the connector runs at its
next start, so a plain address is for a network trusted end to end, such as a tailnet.

**The other way.** `connector.py` fetches code over `http://` only from loopback or from
an address in 100.64.0.0/10 (Tailscale's range), and otherwise runs the copy it has. A
person on a plain home network would then never get new code and would not see why.
That rule would be frozen in every file downloaded.

**Not built and why.** A hash of the wheel inside `connector.py`: the file is frozen once
downloaded and cannot follow a deploy.

**Not known.** Whether anyone but the owner will use a plain address before the hosted
service exists.

### What the log withholds inside a printer message

**What it is.** The front server's log replaces the value of any key named `token`,
`access_code`, `pairing_code`, `secret_key`, `download`, `authorization`, `cookie` or
`password`, at any depth, and renames a key that collides. A printer message travels as
an object, so that rule would reach inside it.

**What the plan builds.** Inside a printer message only `access_code` is withheld
(decision 16). The connector has already replaced the access code's characters wherever
they occur. A printer's field named `download` or `token` is kept as sent.

**The other way.** The full list applies inside a message too. A message holding such a
key is then changed in the log, and the later pull requests are built against the changed
form. What the H2S puts under such a name, if anything, is not known until the log is
read.

**Either way** T3.10 has a test of a message with a `download` key, so the outcome is
fixed.

### Bringing the connector up to date needs the public package index, and a recent `uv`

**What it is.** The fetch at each start resolves the connector's five pinned packages
again, from the public package index. On a network that blocks or intercepts that index
the fetch fails though PenguinSlicer answered, and the connector runs the copy it has.
The file also needs `uv` 0.8.14 or later, the only version its behaviour was seen at.

**What the plan builds.** The fallback line names no culprit; the reason goes to the
server; `connector.py` names the lowest `uv`, so an older one stops with `uv`'s own
sentence; the page says which `uv` is needed. Both cost the person something: a `uv`
installed long ago must be updated before the first start.

**Not known.** Whether a later `uv` keeps a script's environment the same way.

### The store's printer records are cleared before the rename is deployed

Set out under [Conditions on PR-1](#conditions-on-pr-1-the-rename-before-it-merges). The
cost is one unpairing and one pairing, by the owner, once. The other way is a relay that
reads the old key as well, which the spec's "nothing of it is carried over" rules out.

### The day's ceiling does not hold across deploys

Decision 20. The count of a connector's day is in the relay's memory, and the project
deploys continuously, so a hostile connector gets a new gigabyte at each deploy. The log
folder's 5 GB is the bound that holds. The other way is to keep the count on the
paired-printer record, written at most once a minute: one more write to the store a
minute for each connector that sends printer messages.

**Also to say at the hand-off:** three kinds of id the spec does not list (a watch id,
`w` and 16 hexadecimal digits; a print stop's id, `s` and 16; a printer message's `seq`
within one run), each short-lived and in the contract; and that a connector on another
computer needs `PENGUIN_BASE_URL` set on the front server.

## The documents that change with each pull request

The last task of each pull request lists its documents in full. In one view:

| PR | Components' guides and details | The plan, `CLAUDE.md`, other | Rows of the spec's "What this changes" |
|---|---|---|---|
| 2 | `delivery/` ("The words", "To be built"), `wizard/`, `front/` ("By phase") | The plan (where printer delivery stands); `CLAUDE.md` (the contracts' list) | The words a user reads; A stage's label |
| 3 | `delivery/` (telemetry, what the connector keeps, versions), `front/` (the log and who can read its folder, limits, running the relay) | `CLAUDE.md` (the last gotcha; the `delivery/` row); the plan; the walk for the session at the H2S, marked superseded | The record command; Telemetry's limits; The log on one machine; What tells the relay what a connector can do |
| 4 | `delivery/` (running the connector, pairing, Windows), `front/` (requests with no sign-in, security, the printer on one machine), `wizard/` (pairing's waits) | The page "How to pair a printer"; `CLAUDE.md` (the pairing gotcha; targets) | How the connector is installed; The front server; The connector's offer; The page after a pairing; The pair and status commands (the address) |
| 5 | `delivery/` (the codes, telemetry) | The page "How to pair a printer" | The pair and status commands |
| 6 | `delivery/` (the screen, the log file), `together/` | | The connector's screen while it runs |
| 7 | `delivery/` (the scenarios) | `CLAUDE.md` (the simulator's gotcha) | |
| 8 | `delivery/` (Upstream) | `CLAUDE.md` (the target) | |
| 9 | `delivery/` (what the report means, Security's invariant), `wizard/`, `front/` | | The connector's table and the relay's meanings; The guide's invariant; The print card and the busy card |
| 10 | `delivery/`, `front/`, `wizard/` (who may act; after Send; the last print) | The plan (Cancellation) | The ways a delivery job ends; The guide, Security |
| 11 | `delivery/` (Cancelling), `front/`, `wizard/` | The plan (the standing requirement "Cancellation") | The plan, Cancellation and the guide, Cancelling |
| 12 | `delivery/` (printed files) | | The guide, Printed files left on the printer |
| 13 | `slice/`, `delivery/`, `front/`, `wizard/` | | The sliced file's contract; The printer's status and the send request |
| 14 | `delivery/`, `front/`, `wizard/` (the Send step) | `contracts/README.md` (the to-be-built rule goes) | The connector's start command |
| 15 | All five, read against each other | The plan; the architecture; `CLAUDE.md`; the walk for the session at the H2S | The walk; The record of the first setup; every row read once more |

## Verification

### What an agent runs here

Against the simulated printer, the joined suites and Chromium. Nothing here proves
anything of the real H2S.

| Command | What it runs | Exists today |
|---|---|---|
| `make -C delivery test` | Printer delivery's fast suite | Yes |
| `make -C delivery test-properties` | The random sequences | Yes |
| `make -C delivery test-sim` | The connector against the simulated printer | Yes |
| `make -C delivery test-upstream` | The printer library's pins, and `test-sim` | Yes |
| `make -C delivery test-together` | Both halves on real threads and a fake clock | Yes |
| `make -C delivery test-uv` | `connector.py` with the real `uv` and a toy wheel, loopback only | **Added by T4.9** |
| `make -C delivery printer-messages`, `printer-messages-secret` | Reading a log folder's printer messages; searching them for the access code | **Added by T3.13** |
| `make -C delivery scenario-from-log` | A stretch of the log as a scenario | **Added by T7.2** |
| `make -C delivery fault-tables` | Taking Orca's tables | **Added by T8.1** |
| `make -C front test`, `make -C front coverage` | The front server's fast suite; 100% of branches | Yes |
| `make -C wizard test`, `make -C wizard test-browser` | The page's tests on Node; in Chromium | Yes |
| `make -C wizard look-print-card`, `look-pairing-send`, `look-printer` | The changed screens' pictures | Yes (`look-print-card` is broken today; T9.6 repairs it) |
| `make -C slice test`, `make -C slice test-upstream` | The slice service's fast suite; with the real Orca | Yes |
| `make -C together test` | The joined suite: real front server, relay, connector, simulated printer, Chromium | Yes |
| `make -C together test TESTS=tests/test_connector_file.py` | The real connector fetched from the real front server by the real `uv`, part of the joined suite | **Added by T4.10** |
| `python3 contracts/scripts/check_user_words.py`, `check_to_be_built.py`, `check_no_old_name.py` | The examples' words; the shapes to be built; "daemon" in no tracked file | The second **added by T2.1**, the third **by T2.12** |

### Each guarantee of the spec, and its test

| Guarantee | Test (task) |
|---|---|
| "Daemon" is used nowhere | The three words tests (T2.2, T2.3, T2.4), which also read the page "How to pair a printer"; the standing check of T2.12, in every fast suite |
| The server sends data, never behaviour | Each new input checked against its shape: `test_a_print_stop_of_another_shape_is_dropped` (T11.3); a name not of the connector's form refused (T12.2); a source of another shape refused (T14.2); the switch read as a boolean (T3.7) |
| The connector's own code reaches a user only through PenguinSlicer's address | T4.5 (served only at the address that was set); `test_the_file_holds_none_of_the_old_words_and_states_no_pins_version` (T4.6) |
| Each start runs the connector the server then has, and the copy it has when the fetch fails | T4.6; `make -C delivery test-uv` (T4.9, with a dependency the index would serve); the joined suite's `tests/test_connector_file.py` (T4.10) |
| An `http://` address is taken as readily as `https://`; no request follows a redirect | T4.1, T4.2 |
| A printer message is kept once, in order, whatever a request met | T3.4, T3.7 (a failed request, a limited one, a lost answer, twenty a second) |
| The printer's whole report after a connection reaches the log | T3.7, T3.14 |
| A printer with only a notice standing is free; the connector's state moves on no fault | T9.1b, T9.3 |
| No step's failure is reported under another's words | `test_no_steps_failure_is_reported_under_anothers_words` (T5.4) |
| A system is blamed only on evidence | T5.2's four macOS cases; `test_a_timeout_never_blames_the_system` (T5.4) |
| No sentence of the connector names a kind of network | T5.2, T5.5; the words test |
| Each step's outcome is a telemetry report, from `pair` and from an unpaired connector | T5.3, T5.5, T5.6 |
| Each screen line is dated; a lasting condition is two lines; no route, id or file name | T6.1, T6.2a to T6.2c, T6.5 |
| What the log file holds can be read from the server | `test_every_note_of_the_log_file_reaches_telemetry` (T6.1) |
| The log file is five files of 2 MB, the oldest removed, bounded even when a rotation fails; printer messages are not in it | T3.9 |
| A user waits at most about seven seconds after a right code | T4.7 (six seconds; a sync within a second), T4.8 (every second) |
| The print starts from the chosen source; an emptied slot starts nothing | T14.2, T14.6 |
| The relay decides the preselection, the choice and the warning | T14.1; the wizard only draws them (T14.4) |
| A nozzle of another diameter or flow turns Send off and is refused; what is not reported is not checked | T13.2, T13.3, T13.5 |
| Figures are shown only once they are this print's; a stage is ticked only when it has happened; an unlisted stage shows no words | T9.3, T9.6 |
| Any user of the group can stop any print and sees the card | T10.1, T10.4, T11.4, T11.6, T11.8 |
| Exactly one of Cancel sending and Stop print | T11.6 |
| A print stop reaches only its own print | T11.3 (its unit and property tests), T11.4, T11.8 |
| The print stop is written before it is answered | T11.4, T11.5 |
| The connector tells the printer once for each print stop | T11.3 |
| The card says the printer's own message, quoted, with its code | T8.3, T9.3, T9.6 |
| No table of meanings is kept in the connector | `test_the_connector_writes_no_stage_name_no_label_and_no_sentence_about_the_printer`, `test_a_health_report_never_changes_the_connectors_class` (T9.1b) |
| Every log line of a print waiting, stopping or failing holds the printer's codes | T9.3 |
| The card's title and sentence agree for each ending; the icon reads Free after a stop | T10.2, T10.5 |
| The connector never removes a file the relay did not name, nor while a print goes, nor while a start is unsettled | T12.2 |
| A print is never started twice | Untouched: the existing tests of the start gate, the note of a start and the timed rules pass unchanged in every pull request (T14.2 asserts it) |
| A paired connector sends every printer message; an unpaired one sends none | T3.6, T3.7, T3.14 |
| The limits without a token stay as they are | T3.4: `test_a_body_over_32768_bytes_without_a_token_that_verifies_is_refused_unread`, and the counts unchanged |
| The log does not fill a disk | T3.11 |
| The name a printer gives a print it was not sent is not shown | T9.4, T10.4 |
| No secret in a log | The secret guard (T3.7, T6.4); `no_secret_in` joined (T3.14); T3.13 |
| Each side uses a new thing only when the other lists it | T3.1 to T3.3; one "ability absent" test in each of T9.3, T11.4, T12.1, T14.1 |
| A page of the previous version never sees a final state it does not know | By shape only (T10.2: the final state is `cancelled`). No test runs an older page (decision 66) |

### "Failures a user can see, and their tests", carried forward

Each error report, with the test that produces it on purpose:

| The spec's item | Code | Tests |
|---|---|---|
| A send refused for the nozzle's diameter or flow | `delivery.nozzle_mismatch` | T13.3; front T13.4; wizard T13.5; joined T13.6 |
| A send that names an empty or vanished filament source, or one that cannot be named | `delivery.filament_source_empty`, `_gone`, `_unnamable`, `_empty_at_start` | T14.1, T14.2, T14.3, T14.4, T14.6 |
| A print stop refused (nothing is printing; the print has ended) | `delivery.nothing_printing`, `delivery.already_finished` | T11.4, T11.5, T11.6, T11.8 |
| A print stop that lapsed, and "the printer did not stop" | `delivery.print_stop_lapsed`, `delivery.printer_did_not_stop` | T11.4 (fake clock), T11.6 |
| An upload that failed, saying the storage may be full | `delivery.upload_failed` | T10.2; simulator `upload_refused`; wizard T10.5 |
| Each step of the connection check, on the connector's screen | The six `delivery.check_…` codes | T5.4, T5.5, T5.6 |

The spec's tests on the fake clock, by name:

| The spec's words | Task |
|---|---|
| The minute after which a print stop lapses, and the thirty seconds | T11.4 |
| A print stop with the connector restarted, with the front server restarted (between the asking and the giving, and between the sending and the next sync), and with a second print of the same file begun | T11.3, T11.5, T11.8 |
| A file not removed while a print goes, while a start is unsettled, and when the relay did not name it | T12.2 |
| The page's asking every second after a pairing and its end | T4.8 |
| Each figure withheld until it is this print's | T9.3, T9.6 |
| Each row of the two tables of endings and of print stops | T10.2, T10.5, T11.4, T11.6 |
| The connection check's second step with each system's evidence faked present and absent | T5.2 |
| A connector and a relay with each ability present and absent | T3.1 to T3.3, T9.3, T11.4, T12.1, T14.1 |
| The screen's lines, each dated, one at the start and one at the end of a silence, none holding a route, an id or a file's name | T6.1, T6.2, T6.5 |
| The connector's log file and the server's log folder each filled past its size | T3.9, T3.11 |
| A printer message of the largest size taken, and the day's ceiling reached | T3.4, T3.7, T3.10 |
| `connector.py` fetched from the front server, started with the code changed, and started with the server not answering | T4.5, T4.6, T4.9, T4.10 |
| The words test | T2.2, T2.3, T2.4 |

### Only the owner, at the H2S

A short checklist. PR-15 puts it in the guide in place of the written walk.

**Before PR-1, the rename, is deployed**
- [ ] Unpair the printer in PenguinSlicer; stop the installed connector; stop the front
      server; remove the `printer/` records of the relay's store; deploy. The same again
      before any rollback of PR-1.

**After PR-3 is deployed.** Each case below needs nothing more built: it is made at the
printer's own screen or from Bambu's own software, with PR-3's connector running, so
that the log holds it before the pull request that reads it is begun. The pull request
in brackets stops at its first task if the log lacks its case.
- [ ] Start the connector of this pull request; pair it.
- [ ] Send one print in the ordinary way, after a finished print [PR-9].
- [ ] Have an agent run `make -C delivery printer-messages LOG=<the log folder>` and
      `printer-messages-secret`; read the summary. The access code must be in no message;
      for each message marked as having held it, the key path says whether it was the
      code or a coincidence.
- [ ] Read the summary's bytes for each hour, idle and printing, before the connector is
      left running overnight: at the idle rate, a day must stay well under 1 GB.
- [ ] A print that waits because the plate is not in place [PR-9].
- [ ] A stop at the printer's screen, of a print that is going, and of one that is
      waiting [PR-10].
- [ ] A print stopped partway, then a new print: what the first messages of the new
      print hold of the old one's layer and percent [PR-9].
- [ ] A print from a slot of the AMS; and one from the external spool while the AMS holds
      the loaded filament [PR-13, PR-14].

**The walk of "What it is for", after PR-14**
- [ ] Set up: download `connector.py` from PenguinSlicer's address into any folder; `pair`;
      `run`. Nothing else typed (on a Mac, the one line that sets the execute bit).
- [ ] Pair: the printer's state shows within about seven seconds of a right code.
- [ ] Send; the card shows no figure of the previous print and ticks no stage that has not
      happened.
- [ ] A print that waits for a person (leave the plate out): the card quotes the printer's
      own message with its code.
- [ ] Stop print from PenguinSlicer: the print stops; the card reads "Stopped by you"; the
      icon reads Free.
- [ ] A second send; the first print's file is gone from the printer.
- [ ] A plate printed from a chosen slot of the AMS.
- [ ] The connector's screen through all of it: dated lines, few, none with a route, an id
      or a file's name.

**The two cases of "Worth doing at the printer" that need something built**
- [ ] After PR-11: a print stop from PenguinSlicer, while the printer heats, and while it
      prints.
- [ ] After PR-12: a file removed just after its print: what the printer says.

**On the Windows computer, over Tailscale** (the next system tried; not a condition of
done)
- [ ] `uv run connector.py pair` and `run`, the front server's address set to the one that
      computer reaches.
- [ ] What the firewall asks, and when; whether `pair` hears the printer (over Tailscale it
      will not).
- [ ] What the connection check says with the printer off, and with the route missing.
- [ ] `status` beside a running `run`: whether the fallback line appears.
- [ ] The command each sentence prints, copied into `cmd.exe` and into PowerShell, with
      the file saved as `connector (1).py`.
- [ ] Closing the console window: the next start says the last run was cut off.

Each finding goes into `docs/orchestration/printer/h2s-messages.md` or the connection
check's Windows row, and corrects the reader's table it concerns.

## Adversarial review (folded in)

Four reviewers read this plan on Fri 2026-12-04, each through nine lenses. Each finding
was checked against the code with the rename applied. What they found is in the text
above; this section says where.

### What the plan now says for each finding accepted

| Finding | What the plan now says | Where |
|---|---|---|
| Records written before the rename are not read after it, nor the other way after a rollback (two reviewers) | The store's printer records are cleared before PR-1 is deployed; one test in PR-1 fixes what an old record does; the deploy constraint names the exception; no reader for the old key | Conditions on PR-1; Global constraints; the owner's checklist |
| Printer messages had no designed order or acknowledgement: one rising `n`, `take()` with no way back, a count from the run's start with no `boot` (two reviewers) | Their own list in the request, their own `seq` for each `boot`, their own acknowledgement and mark; forgotten only when acknowledged; the log line carries `boot` | Decisions 81, 82; T2.6, T2.8; T3.4, T3.7, T3.14 |
| `classify` without severity made an idle printer with any health report read as ended badly (three reviewers) | The connector's class comes from `gcode_state` alone, for every state; the relay reads which faults are serious, from one table, and keeps what a user sees today for levels 1 and 2 | Decision 54; T9.1b, T9.2, T9.3 |
| A print stop sent to the printer was told to the relay in one sync only | The id is named in every sync while the relay still gives that print stop; the relay takes a repeat as one fact; a joined test with a deploy between the sending and the next sync | Decision 90; T2.6; T11.3, T11.4, T11.8 |
| The front server's withholding by key name would change printer messages | Inside a printer message only `access_code` is withheld; a test with a `download` key fixes the outcome; shown to the owner | Decision 16; T3.10; What the owner is shown |
| The connector's larger body broke it against a relay of an earlier deploy (two reviewers) | 32,768 bytes and no list unless the relay lists `printer_messages`; the telemetry reports of any request stay within 32,768 | Decision 84; T3.7 |
| The relay had its own copy of the rule that names a file on the printer | The connector says the name in the acknowledgement; the relay keeps it and sends it back | Decision 76; T2.6, T2.8; T12.1, T12.2 |
| Tasks marked parallel shared files; T4.2 named eleven files of eighteen; `--dev` was still passed by the joined suite | T2.1 owns the to-be-built README; T4.1 then T4.2, each finding its files by a named search; T4.1 takes `--dev` out of the joined suite and runs it | 02 Order, T2.1; T4.1, T4.2 |
| `CODE_FILE` put the access code in a file of its own | Read from an environment variable, or from the connector's own settings file | Decision 86; T3.13, T7.2 |
| `PrintWatch` beside `PrinterWatch`; "report" for several things | `PrintSighting`; "telemetry report" and "the printer's report", with `printer_report`, `printer_report_cut`, `printer_report_unread` | Global constraints; T2.6; T6.3; T9.1a, T9.2 |
| T6.2 and T9.1 were each more than one reviewed change | T6.2a, T6.2b, T6.2c by area of the run loop; T9.1a the merge, T9.1b the reading | T6.2; T9.1 |
| An old `uv` failed every fetch under the wrong words; the frozen file named no lowest `uv` (two reviewers) | `connector.py` names `uv` 0.8.14 as the lowest; an older one stops with `uv`'s own sentence; the page says the version | Decision 33; T4.6, T4.9, T4.11 |
| `pair` or `status` beside a running `run` installs into the environment `run` uses, on every system (three reviewers) | `entry.run` imports every module first; a scan finds no import inside a function | Decision 89; T4.3 |
| With the version fixed for good, no telemetry report says which code a connector runs (two reviewers) | The wheel carries `code_of`; `connector_started` reports it | Decision 35; T4.3, T4.4 |
| The record's marks of what has been seen were in no contract | `printer_stages_seen`, `figures_first`, `figures_given` in T2.8 with an example | T2.8; T9.3 |
| The fetch at each start needs the public package index, and the fallback line blamed PenguinSlicer | The line blames neither; `fetch_error` is in the frozen call and in `connector_started`; a toy with one dependency tests it; written down | Decision 32; T2.6; T4.3, T4.6, T4.9, T4.11 |
| The store of printer messages dropped whatever came before it was told to send, the printer's whole report included (two reviewers) | Three states; held until told, an unpaired connector included; a joined test that the first kept message is the whole report | Decision 85; T3.7, T3.12, T3.14 |
| The connector's own pace capped printer messages at five a second (two reviewers) | A request holds as many as fit its bytes; a test of twenty a second; the summary prints the peak | Decision 83; T3.7, T3.13 |
| The access code inside a payload sent as base64 passed both guards; an eight-digit coincidence could not be told from the code (two reviewers) | Replaced in the raw bytes, in keys and as a number; the search decodes base64 and lists each marked message's key path | Decision 17; T3.7, T3.13, T7.2 |
| `flag3` read on any printer could turn a high-flow nozzle into a standard one | `flag3` can only say high flow, with its bits set | Decision 92; Review focus 3; T13.2 |
| The nozzle's diameter was compared without parsing or rounding | A number or a numeric text, rounded to 0.01 mm | Decision 92; T13.2, T13.3 |
| An AMS HT unit's presence was read from the wrong field; a slot missing from the merge was read as empty | The bit's place by unit kind in one relay table; the connector reads no bits and ends a send only for a tray it finds with no material | Decision 79; T13.2, T14.2 |
| The connector had its own reader of a believed form of the AMS | The look at the start is one path, fails open, and a third form needs no change to the connector | Decision 79; T14.2 |
| "The layer below the layer count" was met by layer 0 under the old count, and by a print stopped partway (two reviewers) | A figure is this print's once it has changed since the start | Decision 91; T9.0, T9.3 |
| A rename that fails for long left the log file with no bound | Closed before a rotation; bounded at twice its size | Decision 93; T3.9 |
| "Quoted" did not say how, and shells differ | The exact forms in the test | T4.3; the Windows checklist |
| The relay and the connector each held the unit ranges | One contract example read by a test on each side | T2.6; T13.2, T14.1, T14.2 |
| A front server whose address was never set handed out a `connector.py` naming loopback; T4.10 could not pass | Served only when the setting was set and the request came to it; the joined front server is started with it | Decision 37; T4.5, T4.10 |
| Over a plain address the connector's code is fetched in clear (two reviewers) | No mechanism; a row, a sentence where the person reads it, and shown to the owner with the other way | The four parts; T4.11; What the owner is shown |
| The 1 MiB body was read before the token was looked at | The larger body only with a token that verifies, decided before the body is read | Decision 21; T3.4 |
| The day's ceiling counted every telemetry report, so a printer that reports all day silenced the connector's errors | Printer messages alone count; the summary gives bytes for each hour; the owner reads it before an overnight run | Decision 20; T3.4, T3.13; the owner's checklist |
| Turning printer messages off rested on the connector obeying; the setting's form contradicted itself | The relay drops them too; `on` or `off`, unset is `on`, its own reader | Decision 19; T3.4, T3.5 |
| The connector's requests follow redirects | They follow none; a redirect is its own failure | Decision 87; T4.1 |
| Nothing standing kept "daemon" out after PR-2 | A script in every fast suite; no task starts before the rename is in the build branch | Decision 95; How every task runs; T2.12 |
| The log folder's privacy was checked nowhere | One sentence in the front server's guide | T3.15 |
| The cases that settle the believed facts came after the build that rests on them | They are on the list "After PR-3 is deployed"; a `.0` task stops when its case is missing | The pull requests; 05 rule 1; the owner's checklist |
| A note whose kind is not an event reached the log file alone | Every note is a telemetry report | Decision 28; T2.6; T6.1 |
| The day's ceiling is in memory and the spec says it bounds a day | Marked as departing; the folder's size named as the bound; the other way shown to the owner | Decision 20; What the owner is shown |
| No screen line for a delivery job that ends before it prints | One line, with the step that failed | Decision 94; T6.2 |
| The connector's keep list is a second place a third form must be added | Said: the claim holds under 48 kB; T9.0 measures the H2S's report | Decision 52; T9.0, T9.1a |
| `fault_codes` and `filament_sources` both meant "sends the printer's report" | `fault_codes` alone means it | Decision 4; T2.6 |
| The fallback for a printer that ignores the chosen slot had no task | A log line and a joined test; the Send step's wording left to the owner | Decision 96; T14.1, T14.6 |
| A fixture was to be made through `git worktree` | `git show` into the scratch folder, in PR-1 | Conditions on PR-1 |
| The walk and `CLAUDE.md` described the record command until PR-15 | Marked superseded in PR-3 | T3.15 |
| "Any address" was narrowed to no path with no decision | Written down | Decision 88; T4.1, T4.5 |
| The page "How to pair a printer" was read by no words test, and gained more than the spec allows | The wizard's words test reads it; its additions are a decision | Decision 97; T2.3; T4.11 |
| T5.3, T11.3 and T12.2 changed the connector's events with no line of why | Each has its line | T5.3, T11.3, T12.2 |
| "Beside the H2S" in the plan's own text | "Paired with the H2S" | 03, twice |

### Findings not taken

- **`PreviousConnector` and its joined test are still in the tree.** Not so: a search of
  `together/` with the rename applied finds neither. T2.12's conditional clause is gone
  and decision 44 says the rename retired them.
- **`status` does not fetch.** `connector.py` would then hold a command's name, frozen
  for good, and a `status` run first would find no copy. Importing everything at the
  start answers the collision (decision 89).
- **The relay sends the keep list, and the path of a slot's presence field, as data.**
  More to pass and to check than the fault is worth: the keep list matters only past
  48 kB, and the connector's look at the start now fails open.
- **Keep the day's count in the store.** Not built; shown to the owner as the other way.
- **Refuse to fetch code over plain HTTP outside loopback and Tailscale's range.** Not
  built; shown to the owner as the other way.
- **Send telemetry sooner while printer messages wait.** Not needed once a request is
  bounded by bytes: 1 MiB every ten seconds.
- **Drop a payload that is not JSON and holds the access code.** Replacing the code in
  its bytes keeps the message, by the same rule as for an object.
- **One rising `n` for telemetry reports and printer messages.** A telemetry report that
  waits for the minute's limit would then hold back every printer message after it.
- **A hash or a signature on the wheel.** A frozen file cannot follow deploys, and whoever
  deploys the front server is trusted.

### By lens

| Lens | Disposition |
|---|---|
| 1 Identity and entities | The watch id, the print stop's id, the fault keys, the wheel's name and the abilities were each found in the contracts. Added: a printer message is known by its connector, `boot` and `seq`; the record's three marks of what was seen. The three ids the spec does not list are named to the owner at the hand-off |
| 2 Single source of knowledge | Three second copies removed or held: the file's name on the printer (the connector says it), the unit ranges (one contract example), the front server's address (served only when set). One kept and said: the connector's keep list, past 48 kB. The fault tables, stop keys, flow letters, stage words and the nozzle's rule were each already in one place |
| 3 State layer and caching | Changed: printer messages are acknowledged; a sent print stop is repeated; the store of printer messages has three states; records across the rename are cleared, not read. Kept and said: the day's count in the relay's memory. The print stop in the store, written before the answer, passed |
| 4 Config, secrets and environment | Changed: no file made for the access code; `PENGUIN_PRINTER_MESSAGES` has one stated form; `connector.py` needs the address to have been set; the lowest `uv` is named. The new settings fail closed, as before |
| 5 Layering and placement | Changed: the weight of a fault left the connector; the connector's look at the start no longer reads a believed form; the body's size is decided before it is read. Named: the public package index, and the code in clear over a plain address. Every connector task now has its line of why |
| 6 Succession | The rename had already retired the previous connector's joined test. Added: the walk marked superseded in PR-3; `--dev` out of the joined suite in T4.1. The other removals each had their task |
| 7 Vocabulary and naming | Changed: `PrintSighting`; "telemetry report" against "the printer's report"; `fault_codes` meaning one thing; a standing check for "daemon"; "paired with the H2S". Kept: the front server's `/connector/…` beside the relay's `/printer/connector/…`, which the spec names; the contract says which is which |
| 8 Security invariants | Changed: the larger body only with a verified token; no redirect followed; the access code replaced in raw bytes; the relay drops printer messages when they are off. Put before the owner: the narrower withholding inside a printer message; the code in clear over a plain address; the ceiling across deploys |
| 9 Proportionality | Costs the owner should see, each in "What the owner is shown" or on the checklist: clearing the store once before PR-1; `PENGUIN_BASE_URL` to set for a connector on another computer; `uv` 0.8.14 or later on the person's computer; reading an hour's bytes before an overnight run; the cases to make at the printer after PR-3. Nothing built defends against a principal; the heavier fixes offered were not taken |
