# PR-2: the contracts' change

Part of [the plan](../2026-12-04-printer-after-first-prints-plan.md). Read its sections
"How every task runs", "Names and shapes this plan fixes" and "Decisions taken where the
spec is silent" first; this file does not repeat them.

**What this pull request is.** It fixes every name and shape that passes between components,
before any of them is built. Two kinds of change:

- **Words that the code as built already carries** (the stage label and the sentences that
  say "beside"): changed in the contracts, the examples and the code together, because the
  tests hold the code to the examples.
- **Shapes not yet built**: written into each contract under a heading "To be built: printer
  delivery after the first prints", with their examples under
  `contracts/examples/to-be-built/`, where no component's test reads them as built. Each
  later pull request moves the examples of what it builds over the as-built ones and moves
  the text out of "To be built".

After this pull request `main` behaves as before but for the words.

**Order.** T2.1 first. Then T2.2, T2.3, T2.4 (the words) in that order for T2.2 before
T2.3; T2.4 beside T2.3. Then T2.5 (alone: it moves text out of printer delivery's details).
Then T2.6, T2.7, T2.8, T2.11 in parallel (each owns one contract file), and T2.9 then T2.10
after T2.8's file is free (the three share `contracts/wizard-front-server.md`). T2.12 last.
`contracts/examples/to-be-built/README.md` is T2.1's alone: T2.1 writes a row for every
file that T2.6 to T2.10 name, and those tasks create the files and never edit the README.
The script's first check runs with `--allow-missing` until T2.12, which removes the
option.

---

### T2.1 A place for shapes not yet built, and a script that holds them

**Files**
- Create: `contracts/examples/to-be-built/README.md` (one table: file, what it is, which
  pull request of this plan builds it), holding a row for every file named in T2.6, T2.7,
  T2.8, T2.9 and T2.10 below, written here in advance; the sub-folders `wizard-front/`,
  `relay-caller/`, `connector-relay/` are created by the tasks that fill them.
- Create: `contracts/scripts/check_to_be_built.py` (standard library only).
- Modify: `contracts/README.md` (the rule above, in a short section "Shapes not yet built"),
  and each place that runs `contracts/scripts/check_user_words.py` today (find them with
  `grep -rn check_user_words --include=Makefile --include=*.py --include=*.toml .`), so the
  fast suites run the new script too.
- Test: `contracts/scripts/` has no test folder; the script's own `--self-test` plants one
  bad file of each kind in a temporary folder and must fail on each.

**Must not touch:** any example outside `to-be-built/`; any component's code.

**The script checks, and exits 1 naming the file otherwise:**
1. every file under `to-be-built/` is named in that folder's README, and the reverse
   (with `--allow-missing`, a row whose file does not exist yet passes; T2.12 removes the
   option);
2. every `.json` parses; every `.txt` stream example parses line by line as the as-built
   stream examples do;
3. every object with the error report's fields (`contracts/error-report.md`'s table) has
   all of them, and its `message` and `remedy` pass `check_user_words`'s list and the new
   words list of T2.2 (`daemon`, `the PenguinSlicer program`, `PenguinSlicer's printer
   program`, `computer beside`, `beside the printer`, `beside it`);
4. every code in a table under a contract's "To be built" heading whose row names an
   example file has that file;
5. no file under `to-be-built/` has the same bytes as the as-built example of the same name
   (a moved example was not deleted).

- [ ] The self-test written and seen to fail without the checks
- [ ] Built; `python3 contracts/scripts/check_to_be_built.py --self-test` and the three fast
      suites that run the contracts' scripts pass; committed

---

### T2.2 The words, in the relay, the contracts and their examples

Builds [The words a user reads](../../specs/2026-12-03-printer-after-first-prints-design.md#the-words-a-user-reads)
for the relay; record items 6 and 7.

**Files**
- Modify: `delivery/relay/penguin_delivery_relay/errors.py` (`CODES`: the sentences of
  `connector_never_reported`, `connector_silent`, `printer_unreachable`, `start_being_sent`,
  `start_without_instance`, `pairing_code_unknown`, `job_not_picked_up`, `job_not_confirmed`,
  `printer_unreachable_at_start`, `start_not_recorded`, `download_failed`,
  `download_corrupt`, `upload_failed`, `job_failed`), `deliveries.py:33` (the stage label).
- Modify: `contracts/wizard-front-server.md` (the stage table's label, and the sentence
  "a stage is never renamed once released" gains "from the first release"),
  `contracts/relay-caller.md:11`, `contracts/error-report.md:167-170`,
  `contracts/examples/wizard-front/README.md:118` and the eight example files that say
  "beside": `printer-delivery-events.txt`, `printer-cancel-cancelled.json`,
  `printer-send-accepted.json`, `printer-pairing-code-unknown.json`,
  `printer-send-connector-never-reported.json`, `printer-send-connector-silent.json`,
  `printer-cancel-start-being-sent.json`, `printer-send-printer-unreachable.json`.
- Modify: `contracts/scripts/check_user_words.py`: a second list, `NOT_THE_CONNECTORS_WORDS`,
  with the six patterns of T2.1 item 3, applied to every example's `message` and `remedy`.
- Test: `delivery/relay/tests/test_relay_service.py`
  (`test_no_sentence_a_page_can_meet_uses_the_old_words`, `test_the_stage_labels_are_the_contracts`),
  `delivery/relay/tests/test_relay_errors.py` (`CONNECTOR_SENTENCES`),
  `delivery/tests/test_words.py` (`OLD_WORDS`), `delivery/tests/secret_guard.py:114`.

**The words.** "the computer beside the printer" becomes "the computer the printer connector
runs on"; "the PenguinSlicer program" becomes "the printer connector"; "shop network" and any
other kind of network go ("its network"). The stage label is "Waiting for the printer
connector". "No computer beside a printer is showing that code right now." becomes "No
printer connector is showing that code right now."

**Tests first**
- `test_words.py`: `OLD_WORDS` gains the six patterns; the test must fail on today's
  `CODES`. Add a self-check with planted strings: "Start the daemon." and "the computer
  beside the printer" are refused, "Shop H2S does not answer the computer the printer
  connector runs on" and `daemon=True` in code (not a string constant) are not.
- `test_the_stage_labels_are_the_contracts` asserts the new label.

**Must not touch:** the wizard (T2.3); the connector's own sentences (T2.4).

- [ ] Tests changed and seen to fail
- [ ] Built; `make -C delivery test` and `python3 contracts/scripts/check_user_words.py`
      pass; `make -C front test` passes (its stand-in reads the examples); committed

---

### T2.3 The words, in the wizard (after T2.2: its fakes read the examples)

**Files**
- Modify: `wizard/src/printer-sentences.js` (lines 28, 51, 54, 59, 105: `HEARD.unreachable` and `UNREACHABLE` and `UNREACHABLE_WHAT` say "does not
  answer the computer the printer connector runs on"; `NOT_FINISHED_PAIRING` is "The printer
  connector has not finished pairing."; `OUTDATED` is "The printer connector for ${name} is
  out of date."), `wizard/tests/fakes/printer-cases.json:132` and any other fake that
  quotes a changed sentence, `wizard/README.md` and `wizard/README-details.md` wherever
  `grep -n -E "computer beside|beside the printer|beside it|PenguinSlicer program|printer program"`
  finds a sentence a user reads, and `docs/guides/how-to-pair-a-printer.md` wherever the
  same search finds one (the spec names the page among the places that never say the old
  words; its commands stay as they are until PR-4).
- Test: `wizard/tests/user-words.test.js`, `wizard/tests/pairing.test.js:90`,
  `wizard/tests_browser/test_pairing.py:18`.

**Tests first.** In `user-words.test.js`, `NEVER_READ` (lines 35-52): the rename's
`/\bconnector\b/i` is replaced by `/\bdaemon\b/i`, `/(?<!printer )\bconnector\b/i`,
`/the PenguinSlicer program/i`, `/PenguinSlicer's printer program/i`,
`/\bcomputer beside\b/i`, `/\bbeside (?:the printer|a printer|it)\b/i`. The self-check
(lines 184-195) plants "Start the daemon.", "The PenguinSlicer program has not finished
pairing.", "the computer beside the printer", "PenguinSlicer's printer program", "Restart
the connector." (each refused) and "The printer connector has not finished pairing.",
"beside the plate", "your CAD program" (each allowed). A new test,
`the page How to pair a printer says none of the old words`, runs `NEVER_READ` over every
line of `docs/guides/how-to-pair-a-printer.md` outside its code blocks.

**Must not touch:** `STOP_QUESTION`, `CARD_HEAD` (PR-10 and PR-11 change them).

- [ ] Tests changed and seen to fail
- [ ] Built; `make -C wizard test` and `make -C wizard test-browser` pass; committed

---

### T2.4 The words, on the connector's own screen and in the front server's test (beside T2.3)

**Files**
- Modify: `delivery/connector/penguin_delivery_connector/__main__.py` (lines 120-122, 181,
  266-270, 440-442, 499, 505, 545, 553, and the parser's help at 628-664),
  `relay_client.py:62-64`, `run_loop.py:581, 637, 789`, the docstrings at
  `relay_client.py:1-3` and `printer.py:1005-1006`.
- Modify: `front/tests/test_words.py:42` (`NOT_THE_USERS` gains the six patterns).
- Test: `delivery/connector/tests/test_connector_cli.py` (the status lines at 777-806 and
  every test that quotes a changed sentence), `test_connector_review_fixes.py:270`.

**The words.** "PenguinSlicer's printer program" and "this program" and "the running
program" become "the printer connector"; "Start the daemon/connector" becomes "Start the
printer connector"; the sentence about school networks becomes "Many networks do not pass on
the announcement a printer makes, so typing the address is common." Commands stay as they
are until PR-4.

**Why this could not be the relay's:** these are the sentences of the connector's own
screen, which the spec leaves to the connector.

**Must not touch:** the behaviour of any command; `config.PAIR_COMMAND` (PR-4).

- [ ] Tests changed and seen to fail (the words test of T2.2 already reads these strings)
- [ ] Built; `make -C delivery test` and `make -C front test` pass; committed

---

### T2.5 A contract for the connector and the relay, as built

The connector's requests are in no contract today
(`contracts/relay-caller.md:22-24`). The two halves now deploy at different moments (a
connector left running across a deploy), so their wire is a contract.

**Files**
- Create: `contracts/connector-relay.md`, holding as built, moved from
  `delivery/README-details.md` (the routes and the sync at about 1591-1631, telemetry's
  request at 2846-3105): each route under `/printer/connector/`, its request, its answers,
  the sync's body (the snapshot's keys) and answer (`job`, `holds`, `stopping`, `token`),
  the job's fields, the acknowledgement, the start gate, the telemetry request and its
  limits, the download.
- Create: `contracts/examples/connector-relay/README.md` and `offer.json`, `sync-body.json`,
  `sync-answer-job.json`, `sync-answer-idle.json`, `ack.json`, `start-gate-answer.json`,
  `telemetry-request.json`, each taken from what the code sends today.
- Modify: `delivery/README-details.md` (those sections keep their rules and link to the
  contract for the shapes), `contracts/README.md`, `CLAUDE.md` (the list of contracts),
  `README.md` if it lists them.
- Test: create `delivery/tests/test_connector_relay_contract.py`.

**Tests first**
- `test_the_sync_body_the_connector_sends_has_the_examples_keys`: a `RunLoop` on the fakes
  syncs once; the body's key set equals `sync-body.json`'s.
- `test_the_sync_answer_the_relay_gives_has_the_examples_keys`: for an idle and a job
  answer through `service_fakes.Bench`.
- `test_the_telemetry_request_has_the_examples_shape`, `test_the_offer_has_the_examples_shape`,
  `test_the_ack_has_the_examples_shape`, `test_the_start_gate_answer_has_the_examples_shape`.
- `test_every_route_the_contract_lists_is_served_and_no_other`: the headings
  `` ### `METHOD /printer/connector/...` `` of the contract equal the relay app's url map.

**Must not touch:** any behaviour. If an example cannot be made equal to what the code
does, the contract is wrong, not the code.

- [ ] Tests written and seen to fail (no examples yet)
- [ ] Built; `make -C delivery test` passes; committed

---

### T2.6 To be built, between the connector and the relay (after T2.5; owns `connector-relay.md`)

**Files**
- Modify: `contracts/connector-relay.md`: a section "To be built: printer delivery after
  the first prints".
- Create under `contracts/examples/to-be-built/connector-relay/`: `sync-body-report.json`,
  `sync-answer-print-stop.json`, `sync-answer-remove.json`, `job-print-from.json`,
  `telemetry-printer-messages.json` (a request with both lists) and
  `telemetry-answer-printer-messages.json`, `telemetry-connection-checked.json`,
  `connector-entry.json` (the keyword arguments of the entry call), `ack-printer-file.json`,
  `filament-source-places.json` (the places a start can name and the number each becomes:
  `external` is `[0]` with no AMS used; an `ams` unit 0 to 3 with slot 0 to 3 is
  `unit * 4 + slot`; a unit 128 to 135 is the unit's own number; read by one test in the
  relay's suite and one in the connector's, so the two sides cannot drift).

**The section fixes** (each with the pull request that builds it):

| Name | Shape | Built in |
|---|---|---|
| Abilities | Header `X-PenguinSlicer-Abilities` on every request of the connector and every answer of the relay: the sender's own abilities, names joined by commas, in alphabetical order. No header means none. A name the reader does not know is ignored. Names: `printer_messages`, `fault_codes`, `filament_sources`, `print_stop`, `remove_files` | PR-3 (the header and `printer_messages`), then one name per pull request |
| Whether to send printer messages | Sync answer `printer_messages`: `true` or `false`; left out means `false`. Given only to a connector that lists `printer_messages` | PR-3 |
| Printer messages, in the telemetry request | The request's body gains a list `printer_messages`, beside `reports` and apart from it, sent only to a relay that lists `printer_messages` and only by a connector whose token verifies. Each entry: `{"seq": <a count from 1 for this run of the connector (the request's `boot`), rising>, "at": <the time it was heard, in the form a telemetry report's `at` has today>, "bytes": <length as the printer sent it>, "message": <the JSON object>}`; when the payload is not a JSON object, `"raw_base64"` in place of `"message"`; `"access_code_found": true` when the connector replaced its access code inside it. Entries are in rising `seq`. With `printer_messages` not empty, `reports` may be empty. Never cut and never cleaned by the relay. At most 262,144 bytes an entry as serialised; larger is dropped by the connector and counted | PR-3 |
| The acknowledgement of printer messages | The telemetry answer gains `printer_messages_through`: the highest `seq` of this connector and `boot` that the relay has taken (written, or dropped at the day's ceiling or because the setting is off). The relay keeps that mark for each connector and `boot` beside `accepted_through`, and passes over an entry at or below it. The connector forgets an entry only at or below the mark. A telemetry report that waits for the minute's limit holds back no printer message | PR-3 |
| Printer messages dropped | Telemetry event `printer_messages_dropped`: `count`, `bytes`, `reason` (`memory`, `too_large`) | PR-3 |
| Telemetry's limits | A telemetry request from a connector whose token verifies: at most 1,048,576 bytes, of which `reports` at most 32,768 bytes and 50 telemetry reports, and `printer_messages` as many as fit. Any other telemetry request: 32,768 bytes, refused from its stated length before it is read. Every other route: 65,536 bytes. A paired connector: 12 requests a minute; 60 telemetry reports a minute and 5,000 a day, as today, printer messages counted in neither; 1,073,741,824 bytes of printer messages in one UTC day, counted in the relay's memory. Without a token: unchanged | PR-3 |
| The connection check's report | Telemetry event `connection_checked`, kept before pairing: `step` (`ports`, `system`, `tls`, `login`, `first_message`, `file_port`), `outcome` (`ok`, `failed`, `not_reached`), `reason` (a word), `took_ms`, `system` (`macos`, `windows`, `linux`, `other`), `command` (`pair`, `status`) | PR-5 |
| The connection check's codes | `delivery.check_unreachable`, `delivery.check_system_in_the_way`, `delivery.check_secure_connection`, `delivery.check_access_code`, `delivery.check_no_message`, `delivery.check_file_port`: one for each step, each with the sentence of the spec's table, shown on the connector's screen | PR-5 |
| The printer's report | Sync body `printer_report`: the printer's `print` object as the connector has merged it from the printer's messages (objects merged key by key at every depth, lists replaced whole), at most 49,152 bytes serialised; when larger, only the keys of the contract's keep list, with `printer_report_cut: true`. Sent by a connector that lists `fault_codes`. `state` is then from the printer's main state alone, every state of it: no fault moves it | PR-9 |
| The print the connector is watching | Sync body `watching`: `{"id": "w" and 16 hexadecimal digits, "job": <the delivery job's id when the print's name carries it> or null}`, or null when no print is going or waiting or what the connector knows is not whole and fresh. A new id for each unbroken watch | PR-11 |
| A print stop, to the connector | Sync answer `print_stop`: `{"id": "s" and 16 hexadecimal digits, "watch": <a watch id> or null, "job": <a delivery job's id> or null}`; given at each sync until the print ends, the print stop lapses or the printer is found not to have stopped. The connector lists the id of a print stop it sent in `print_stops_sent` at every sync in which the relay still gives that print stop; the relay takes a repeated id as the same fact | PR-11 |
| The name a file has on the printer | The acknowledgement that the upload is done gains `printer_file`: the name the connector wrote on the printer (`<safe name>-j<8 hex>.gcode.3mf`, no folder). The relay keeps it in the delivery job's record and holds no copy of the rule that makes it | PR-12 |
| Files to remove | Sync answer `remove`: at most 20 names, each a `printer_file` the relay was given; the connector still checks that each is of the form it writes. Sync body `removed`: the names removed or found not on the printer | PR-12 |
| The filament source of a job | The job's `print_from`: `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot": <int>}`; left out means the external spool. Given only to a connector that lists `filament_sources`. The places a start can name are in `filament-source-places.json`. The acknowledgement code `delivery.filament_source_empty_at_start` | PR-14 |
| The connector's code, as served | `GET /connector.py` and `GET /connector/penguin_delivery_connector-1.1.0-py3-none-any.whl` on the front server, no sign-in. The file calls `penguin_delivery_connector.entry.run(address=, script=, home=, fetched=, fetch_error=, argv=)`: this call is frozen in every file ever downloaded, so every later connector accepts exactly these keyword arguments. `fetch_error` is the last lines of `uv`'s error when this start's fetch failed, else `None`. The file's first lines name `uv` 0.8.14 as the lowest version it runs with. The package's version is 1.1.0 for good; the wheel holds a constant `code_of`, twelve hexadecimal digits of the hash of its files, which the `connector_started` report carries with `fetched` and `fetch_error` | PR-4 |
| A line of the log file with no event of its own | Telemetry event `note`: `kind` (a word) and that line's cleaned fields | PR-6 |

**Must not touch:** the as-built part of the contract; any code.

- [ ] `check_to_be_built.py` fails on a planted example that lacks a field of this table
      (add that check for the files of this folder: each example's key set is the table's)
- [ ] Built; the script and the fast suites pass; committed

---

### T2.7 To be built, in the sliced file's contract (parallel)

**Files:** `contracts/sliced-file.md` ("To be built": the summary's three fields, and the
sentence at lines 43-44 as it is to read), `contracts/examples/to-be-built/sliced-file.json`
and the three wizard-front examples that carry the summary unchanged
(`to-be-built/wizard-front/slice-done.json`, `slice-summary.json`, `slice-events.txt`).

| Field | Type | Meaning |
|---|---|---|
| `material` | string or null | The filament profile's `filament_type[0]`, as written (`PETG`) |
| `nozzle_diameter_mm` | number or null | The printer profile's `nozzle_diameter[0]` as a number (0.6) |
| `nozzle_flow` | `"standard"`, `"high_flow"` or null | From the printer profile's own `nozzle_volume_type[0]` (`Standard`, `High Flow`); any other value is null |

The example plate (0.4 mm nozzle, PLA Basic) reads `"PLA"`, `0.4`, `"high_flow"`. A value
missing or unreadable is null, never a failure. Built in PR-13.

- [ ] The script passes with the new files; committed

---

### T2.8 To be built, between the relay and its caller (parallel; owns `relay-caller.md`)

**Files:** `contracts/relay-caller.md`, `contracts/examples/to-be-built/relay-caller/`
(`delivery-record-print-from.json`, `delivery-record-stopped.json`,
`delivery-record-printing.json`, `paired-printer-print-stop.json`,
`log-line-printer-message.json`).

**The section fixes**

| Name | Shape | Built in |
|---|---|---|
| `RelaySettings` | `dev` is removed (the relay takes plain HTTP always). New field `printer_messages: bool = True`, the only one the front server sets | PR-3 (`printer_messages`), PR-4 (`dev`) |
| A connector body the relay takes | On the telemetry route 1,048,576 bytes with a token that verifies and 32,768 otherwise; 65,536 on every other route | PR-3 |
| The log line of a printer message | `log("connector", "printer_message", fields)` with `connector`, `boot`, `seq`, `connector_time`, `bytes`, `message` (an object) or `raw_base64`, and `access_code_found` when set. A printer message is known by its connector, `boot` and `seq`. The caller's log withholds inside `message` only a key named `access_code` | PR-3 |
| The connector's files | `pack_connector(folder: Path) -> ConnectorFiles` with `script_template: str`, `wheel_name: str`, `wheel: bytes`; raises `ConnectorUnusable` naming what is wrong | PR-4 |
| `UnknownDelivery` | Raised only for a delivery job of another group or not known, by `delivery`, `cancel`, `stop_following`, `subscribe` and `stop_print` | PR-10 |
| `stop_print(asker, print_id) -> Answer` | `202` with the printer object; `409` `delivery.nothing_printing`, `delivery.already_finished`, `delivery.print_stop_unavailable`; `429` counted with the changes | PR-11 |
| The paired-printer record's `print_stop` | `{id, print, watch, job, asked_by {user_key, name}, asked_at, given_at, sent_at, state}` or left out; `state` one of `asked`, `given`, `sent`, `lapsed`, `not_stopped`. `format` stays 1 | PR-11 |
| A delivery job's record | New fields, each left out when unset, `format` stays 1: `print_from`, `needs`, `stopped_by` (`{"kind": "user", "user_key", "name"}` or `{"kind": "printer"}`), `printer_file` (text), `file_removed_at`, and the marks of what has been seen of this print: `printer_stages_seen` (a list of stage names, in the order first seen), `figures_first` (`{"percent": <number or null>, "layer": <number or null>}`, the first values read after the start was allowed) and `figures_given` (`true` once the figures are this print's). A stopped print's record has `ended: "cancelled"` with `stopped_by`, so a relay of the previous deploy can read it. Examples: `delivery-record-print-from.json`, `delivery-record-stopped.json`, `delivery-record-printing.json` | PR-9, PR-10, PR-12, PR-14 |
| `PlateNeeds` | `material: str | None`, `nozzle_diameter_mm: float | None`, `nozzle_flow: str | None`; `SlicedFile.needs: PlateNeeds | None` | PR-13 |
| `printer(asker, plate: PlateNeeds | None = None)` | With a plate, the printer object carries `for_plate` | PR-13 |
| `send(asker, sliced_file, print_from: dict | None = None)` | `None` is the external spool | PR-14 |

- [ ] The script passes; committed

---

### T2.9 To be built, between the page and the front server: the printer's status and Send
(owns `wizard-front-server.md` first; T2.10 follows it)

**Files:** `contracts/wizard-front-server.md` ("To be built" inside "The printer, from
phase 5"), `contracts/examples/to-be-built/wizard-front/`: `printer-free-with-sources.json`,
`printer-free-for-plate.json`, `printer-free-for-plate-nozzle-refused.json`,
`printer-send-nozzle-mismatch.json`, `printer-send-filament-source-empty.json`,
`printer-send-filament-source-gone.json`, `printer-send-filament-source-unnamable.json`,
`printer-delivery-filament-source-empty-at-start.json`, `printer-delivery-upload-failed.json`.

**The section fixes**

- The printer object gains `nozzle`: `{"diameter_mm": number or null, "flow": "standard",
  "high_flow" or null}` or null; and `filament_sources`: a list or null, each
  `{"place", "material", "colour" ("#RRGGBB" or null), "name", "identified", "loaded",
  "empty", "choosable", "reason"}`, where `reason` is the relay's sentence when `choosable`
  is false, else null. Both are null when the printer reported none or the connector lacks
  the ability.
- A filament source's place: `{"kind": "external"}` or `{"kind": "ams", "unit": 0, "slot": 2}`,
  numbered as the printer numbers them.
- `GET /api/printer?slice=<id>`: with the asker's sliced file found, the object carries
  `for_plate`: `{"print_from": <place> or null, "send_allowed": bool, "refusal": <error
  report> or null, "warnings": [{"place", "message"}]}`; without `slice`, or the sliced file
  not found, `for_plate` is null. Counted as any status request.
- `POST /api/printer/deliveries` takes `{"slice", "print_from"}`; `print_from` left out is
  the external spool. New `409` answers, checked in this order after the present ones:
  `delivery.nozzle_mismatch`, `delivery.filament_source_gone`,
  `delivery.filament_source_empty`, `delivery.filament_source_unnamable`.
- `delivery.upload_failed`'s sentence says "the printer's storage may be full" (never
  "disk": the words script refuses it).
- `connector.outdated` is true when the relay lists an ability the connector does not.
- `GET /connector.py` and `GET /connector/<wheel>` in "The requests at a glance", no sign-in,
  offered only with a relay. `/connector.py` answers the file only when the front server's
  own address was set and the request came to that address; otherwise a plain sentence
  that names the setting. (These two are the front server's; the relay's routes for a
  connector's requests begin `/printer/connector/`. The contract says so in one line,
  since the two are one segment apart.)
- The page asks the printer's status every second after a pairing is accepted, in the tab
  that paired, until `state` is no longer `not_heard_from`, for at most thirty seconds; the
  limit sentence is recounted (one tab: 30 extra requests in that minute, of 120).

- [ ] The script passes; committed

---

### T2.10 To be built, between the page and the front server: the print card (after T2.9)

**Files:** the same contract; `contracts/progress-report.md` and `contracts/error-report.md`
("To be built" notes); examples under `to-be-built/wizard-front/`:
`printer-printing-anothers.json`, `printer-busy-at-the-printer.json`,
`printer-waiting-for-person.json`, `printer-delivery-printing.json`,
`printer-delivery-waiting.json`, `printer-delivery-stopped-by-user.json`,
`printer-delivery-stopped-at-printer.json`, `printer-delivery-failed.json`,
`printer-delivery-ended-while-waiting.json`, `printer-print-stop-accepted.json`,
`printer-print-stop-nothing-printing.json`, `printer-print-stop-already-finished.json`,
`printer-print-stop-unavailable.json`, `printer-print-stop-lapsed.json`,
`printer-print-stop-not-stopped.json`, `printer-free-after-stop.json`,
`printer-delivery-unknown.json`.

**The section fixes**

- Every user of the group gets `current.delivery`, and every request that names a delivery
  job answers any user of the group; `GET /api/printer/mine` stays the user's own.
  `front.delivery_unknown`'s detail is "no delivery job `<id>` in group `<group>`".
- `current.print`: the id a print stop names, the delivery job's id or a watch id; null
  when the connector reports none. `current.stop_offered`: true when the connector lists
  `print_stop` and the start has been allowed. `current.print_stop` and the progress
  report's `print_stop`: `{"state", "by": {"name", "you"}, "asked_at", "error": <error
  report> or null}` or null; `error` carries `delivery.print_stop_lapsed` ("The print could
  not be stopped from here. Stop it at the printer's screen.") or
  `delivery.printer_did_not_stop` ("The printer did not stop. Stop the print at the
  printer's screen.").
- `POST /api/printer/print-stop` with `{"print": "<current.print>"}`: `202` the printer
  object; `409` `delivery.nothing_printing`, `delivery.already_finished`,
  `delivery.print_stop_unavailable`; `404 front.delivery_unknown`; `429`; `503`. Marked as
  a changing request.
- `percent`, `layer`, `total_layers`, `remaining_min`, `expected_s`: each null until the
  relay holds it to be this print's. `printer_stage` and its label are left out for a stage
  the relay's table does not list. `printer_stages_seen`: the stable names of the printer's
  stages this print has passed, in the order first seen. While `waiting_for_person`,
  `expected_s` is null and `remaining_min` stays.
- `printer_fault`: `{"code": "0500-8061", "message": <the printer's sentence> or null,
  "kind": "print_error" or "health"}` or null, in `current`, in the progress report while
  waiting and on a final report, and in `last_print`. `waiting_label`, `printer_error`,
  `printer_error_meaning` and `failure_details` go. `at_the_printer` is the relay's fixed
  sentence: "Fix the error showing on the printer's screen, then resume the print from the
  printer's screen. To stop the print instead, press Stop print." (without its last
  sentence when `stop_offered` is false).
- Endings: `last_print.ended` gains `stopped`, with `stopped_by`: `{"kind": "user", "name",
  "you"}` or `{"kind": "printer"}`. A stopped delivery job's final report has `state`
  `cancelled` and `stopped_by` (never `cancel_reason`). After a stop the printer's `state`
  is `free`. A print that ended while it waited with a fault, with no sign of a stop, ends
  `failed` with the code `delivery.print_ended_while_waiting`. `delivery.print_failed`'s
  message is "The print failed."; `delivery.print_stopped` goes.
- The remedies of `delivery.start_being_sent` and `delivery.cancel_too_late` name Stop
  print.
- "What a restart does" gains the print stop's rows; "What the wizard needs" and the codes'
  table gain every name above.

- [ ] The script passes, and fails when `printer-print-stop-lapsed.json` loses its `error`
- [ ] Committed

---

### T2.11 Whatever holds code to the examples is ready for a tenth request (parallel)

**Files:** `front/tests/test_printer_examples.py` (`test_the_contract_is_read`, line 149,
counts exactly nine printer requests), `front/tests/relay_fake.py` (`example_answers`).

**Change.** The count is read from the contract's as-built headings and no longer written
as a number; the headings under "To be built" are not counted, and the stand-in reads only
as-built rows. A test `test_requests_to_be_built_are_not_offered` asserts that
`POST /api/printer/print-stop` answers `404 front.no_such_request` today.

- [ ] Test written and seen to fail; built; `make -C front test` and `make -C front coverage`
      pass; committed

---

### T2.12 Documents, and the standing check that keeps the old name out (last)

- `docs/plans/penguin-slicer-plan.md`: where printer delivery stands, with a link to this
  plan and to the design.
- `delivery/README.md` and `delivery/README-details.md`: "The words" (the rule at about
  line 3205 now names "the computer the printer connector runs on"); "To be built" lists
  the pull requests of this plan by name.
- `wizard/README-details.md` and `front/README-details.md`: "By phase" gain the items of
  this plan, each marked not built.
- `CLAUDE.md`: the contracts' list (the new contract and the new script).
- The spec's table "What this changes": the rows "The words a user reads" and "A stage's
  label" are built here; say so in the pull request's description.
- The rename retired the joined test of a previous connector and its `PreviousConnector`
  (neither is in the tree with the rename applied). A connector that lists no abilities
  stands for an older connector from PR-3 on, across the two halves.

- **The standing check.** Create `contracts/scripts/check_no_old_name.py` (standard library
  only), beside `check_user_words.py` and run wherever that one is run, so every fast
  suite runs it. It lists the tracked files (`git ls-files`) and exits 1, naming the file
  and the line, when "daemon" in any letter case is in a file's text or in a file's name.
  Passed over: `docs/orchestration/`, `docs/specs/`, `docs/plans/`, `docs/handoffs/`,
  `docs/research/` (dated records), the script itself and the words tests' own patterns
  (a short list of paths in the script), `delivery/relay/tests/records_before_the_rename.py`
  (records written before the rename, kept on purpose; never renamed, since renamed they
  would make the test of old records a test of new ones), and Python's own `daemon=True` and `.daemon`
  attribute of a thread. Its `--self-test` plants a field `daemon_id`, a test named
  `test_the_daemon_syncs` and a file named `daemon.py`, and must fail on each; it must
  pass on `threading.Thread(daemon=True)`. Whatever it finds in the tree today is renamed
  here.
- `check_to_be_built.py` loses `--allow-missing`: every row of the README now has its file.
- Records written before the rename are not this task's: see the plan's
  [Conditions on PR-1](../2026-12-04-printer-after-first-prints-plan.md#conditions-on-pr-1-the-rename-before-it-merges).

- [ ] The self-test seen to fail without the check; built
- [ ] Every fast suite, `make -C delivery test-sim` and `make -C together test` pass;
      the reviewer of this pull request reads every "To be built" table against the spec's
      [New entities and identifiers](../../specs/2026-12-03-printer-after-first-prints-design.md#new-entities-and-identifiers)
