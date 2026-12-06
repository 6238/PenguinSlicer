# PR-8 to PR-11: while a print is going

Part of [the plan](../2026-12-04-printer-after-first-prints-plan.md). From here on each
pull request reads something of the printer that the spec's table
[What is not yet seen from the H2S](../../specs/2026-12-03-printer-after-first-prints-design.md#what-is-not-yet-seen-from-the-h2s)
lists as believed. Three rules hold for every task below:

1. **Read the log first.** Each pull request begins with a task numbered `.0`: run
   `make -C delivery printer-messages LOG=<the log folder of the front server the owner's
   connector talks to>` and write what the H2S really sends, for the fields this pull
   request reads, into `docs/orchestration/printer/h2s-messages.md` (key paths and example
   values only: no serial number, no file name, no address). Where the log shows a believed
   fact to be otherwise, the reader's table is built from the log and the difference is
   written down. Each `.0` task names the cases it needs. Where the log lacks a case that
   is on the plan's list "After PR-3 is deployed" (each can be made at the printer with
   only PR-3's connector running), the task stops, and the owner is told which case is
   missing; nothing of that pull request is built as believed meanwhile. Only a case that
   cannot exist before the pull request is built (a print stop from PenguinSlicer, a file
   removed after its print, a start from a slot sent by PenguinSlicer) is built as
   believed, and the task says so in `h2s-messages.md`.
2. **Every reader of the printer's report is a table in the relay,** in one module, reading
   both forms where two are believed. A value or a form it does not know gives "not known",
   never a guess, and one `printer_report_unread` line in the log with the key path and
   the value cut to 60 characters, at most once an hour for each path. The connector reads
   of the printer's report only the main state, for its own three rules, and at a start
   whether the chosen slot's tray names a material (T14.2).
3. **Scenarios from the log replace invented ones** as soon as the log holds the case
   (`make -C delivery scenario-from-log`); an agent who did not cut the scenario reads the
   output and the scenario before it is committed, the owner not a step.

---

## PR-8: the printer's own words for its faults, as data

Builds [The printer's own words for its faults](../../specs/2026-12-03-printer-after-first-prints-design.md#the-printers-own-words-for-its-faults)
as far as the tables and the lookup; record item 13. Nothing a user sees changes yet.
The tables are read in Orca's source; that the printer's message carries the screen's code
is believed, so the lookup takes keys and does not choose the field.

**Order.** T8.1, then T8.2; T8.3 beside them; T8.4 last.

### T8.1 The command that takes the tables from Orca

**Files:** create `delivery/scripts/take_fault_tables.py` (standard library only); modify
`delivery/relay/pyproject.toml` (`[tool.penguin-delivery] orca-fault-tables = "v2.5.3"`),
`delivery/Makefile` (target `fault-tables`); test
`delivery/tests/test_take_fault_tables.py` with a small fixture in Orca's shape
(`{"data": {"device_hms": {"en": [{"ecode", "intro"}]}, "device_error": {"en": [...]}}}`).

**Rules.** It reads the tag from `pyproject.toml`, lists `resources/hms` of Orca's
repository at that tag, fetches each `hms_en_<prefix>.json` over HTTPS, and writes
`delivery/relay/penguin_delivery_relay/fault_tables/<prefix>.json` as
`{"orca": "<tag>", "print_error": {"<8 hex>": "<message>"}, "health": {"<16 hex>":
"<message>"}}`, codes in capitals, keys sorted, an empty message kept as `""`. It keeps the
code and the English message and nothing else, and copies none of Orca's code. The tag is
not the slice service's Orca version: Orca 2.4.2 ships four models' tables and the spec asks
for seven.

**Tests first:** the output holds only codes and messages; another language's file is not
fetched; a code in lower case is written in capitals; two runs give the same bytes; a file
that does not parse stops the command naming it.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T8.2 The tables, checked in (after T8.1)

Run `make -C delivery fault-tables`; commit the seven files. Test
`delivery/relay/tests/test_relay_fault_tables.py`:
`test_there_are_seven_tables_and_each_names_the_tag_of_pyproject`;
`test_093_holds_05008061_with_the_words_the_h2s_showed` ("No print plate detected. Please
make sure it is placed correctly."); `test_093_words_0300400C_and_0500400E_as_a_cancelling`;
`test_every_code_is_8_or_16_capital_hexadecimal_digits`. The wheel of the relay package
includes the folder (a test opens one through `importlib.resources`).

- [ ] Tests pass; the count of entries and of empty messages for `093` goes into the build
      record (the spec expects 5,222 and 61); committed

### T8.3 The lookup (parallel)

**Files:** create `delivery/relay/penguin_delivery_relay/faults.py`; test
`delivery/relay/tests/test_relay_faults.py`.

**Interfaces (produces)**
- `print_error_key(value: int) -> str | None`: eight capital hexadecimal digits of the
  unsigned value; `None` for 0 or a value that is not an integer.
- `health_key(attr: int, code: int) -> str | None`: Orca's key, not the 64 bits printed:
  module, module number and part of `attr` (bits 24-31, 16-23, 8-15) as two digits each,
  five zeros, the level (`code >> 16`, kept only when below 5, else 0) as one digit, the
  message code (`code & 0xFFFF`) as four.
- `level(code: int) -> int`; `most_serious(entries: list) -> tuple[int, int] | None`: the
  lowest level from 1 to 4, the first of equals; level 0 last.
- `shown(key: str) -> str`: groups of four joined by hyphens (`0500-8061`).
- `message(serial: str, key: str) -> str | None`: from the table the first three characters
  of the serial name, loaded when first asked; `None` for no table, no entry or an empty
  message. A line break in a message becomes a space; the text is cut to 400 characters.
- `STOP_KEYS = frozenset({"0300400C", "0500400E"})`: the codes Orca's table words as a
  cancelling, in one place.

**Tests first:** a key whose `attr` has a reserved byte set and whose level is above 4; a
print error with the top bit set; an entry that is not two integers is passed over; a
serial that names no table; a code the table lacks; a code it holds with no message; the
table is read once.

**Must not touch:** `errors.py` (PR-9 removes the invented meanings).

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T8.4 Documents

`delivery/README-details.md` "Upstream" (a row: Orca's fault tables, the tag, the command,
that the owner decided on Thu 2026-12-03 they are copied in), `delivery/README.md`,
`CLAUDE.md` (the `delivery/` row's target), "To be built".

---

## PR-9: the relay reads what the printer reported

Builds [The principle](../../specs/2026-12-03-printer-after-first-prints-design.md#the-principle-the-connector-does-as-little-as-possible),
[Only this print's figures](../../specs/2026-12-03-printer-after-first-prints-design.md#only-this-prints-figures),
[A print waiting for a person](../../specs/2026-12-03-printer-after-first-prints-design.md#a-print-waiting-for-a-person)
and the rest of the fault words; record items 8, 10 and 13. Believed: which field carries
the fault; what tells this print's figures from the last.

**Order.** T9.0; then T9.1a and T9.2 in parallel; T9.1b after T9.1a; T9.3 after T9.1b and
T9.2; T9.4 after T9.3; T9.5 (contracts and stand-ins) after T9.4; T9.6 and T9.7 in
parallel after T9.5; T9.8 last.

### T9.0 What the H2S sends: `gcode_state`, `stg_cur`, `print_error`, `mc_print_error_code`, `hms`, the figures

As rule 1 above. Cases needed from the log: an ordinary print started after a finished
one; a print that waited because the plate was not in place; a print started after one
stopped partway. In particular: whether `print.ams` arrives whole or in parts; which field
held the code at a pause; the first messages after a start, and what they hold of the
previous print's layer, layer count, percent and minutes (for the rule of T9.3); whether
any health report stands while the printer is idle, and its level; and the size in bytes
of the largest merged `print` object, against the 49,152 of T9.1a.

### T9.1 The connector passes on the printer's report, as reported: two tasks

The merge and the slimming of the connector's reading are two reviewed changes.

#### T9.1a The connector's own merge of the printer's report, and its bound (parallel with T9.2)

**Files:** create `delivery/connector/penguin_delivery_connector/printer_report.py`; modify
`printer.py` (`PrinterLink` feeds each payload to the merge; `map_status` 426-481 adds
`printer_report` and `printer_report_cut`), `abilities.py` (`fault_codes`), both `EVENTS`
tables and the fixture (`printer_report_cut`). Tests: `test_connector_printer_report.py`
(new).

#### T9.1b The connector reads the main state alone (after T9.1a)

**Files:** `printer.py` (`PRINTER_VALUES` 84-162 keeps only the main-state classes;
`HMS_SEVERITY_STOPS` 176, `printer_stage` 181-187, `values_table` 190-210, `format_hms`
258-264, `_worst_hms` 355-363 go; `classify` 366-418 reads `gcode_state` and nothing
else; `map_status` drops `waiting_for`, `waiting_label`, `at_the_printer`, `stage`,
`stage_label`, `error`), `run_loop.py` (`_settled` 1758-1765 and `_snapshot_detail`
1833-1836 name the numbers). Tests: `test_connector_printer.py` (27-343, 1033-1043),
`test_connector_run_loop.py:310-336, 883`, `tests/upstream/…:189-199` (the stage table's
pin leaves; `test_the_gcode_states_are_the_ones_map_status_knows` stays).

**The rule.** `classify` maps `gcode_state` and reads no other field: `IDLE` is no print,
`FINISH` ended well, `FAILED` ended badly, `PAUSE` paused, `PREPARE`, `SLICING` and
`RUNNING` going, any other value unrecognised as today. An error of the print or a health
report, of any level, moves no class: an idle printer is idle whatever stands on its
screen. Today (`printer.py:398-415`) an error of the print or a health report of level 1
or 2 turns idle into ended badly and a going print into waiting; that reading of a
fault's weight is meaning, and it moves to the relay (T9.2, T9.3), which keeps what a
user sees.

**What this does to the three rules.** The start gate, the hold and "free for a send"
take the connector's class. For every main state they are given the class they were
given before; the one change is that a fault no longer moves a class. The implementer
lists, in the commit message, each place in `run_loop.py` that acted on waiting-by-fault
or on ended-badly-at-idle, and what it does now. The existing tests of the start gate,
the note of a start and the timed rules pass unchanged; if one of them must change, the
task stops and says which.

**Interfaces (produces), T9.1a**
- `printer_report.Merged()`: `.take(payload: bytes) -> None` (the `print` object of each message
  merged in: objects key by key at every depth, lists replaced whole; anything that is not
  a JSON object with an object `print` is passed over); `.reset()` at each connection;
  `.print -> dict`.
- `printer_report.bounded(print: dict, limit: int = 49_152) -> tuple[dict, bool]`: whole when it
  fits; else only `KEEP` (`gcode_state`, `stg_cur`, `mc_print_stage`, `mc_print_sub_stage`,
  `print_error`, `mc_print_error_code`, `hms`, `mc_percent`, `mc_remaining_time`,
  `layer_num`, `total_layer_num`, `gcode_file_prepare_percent`, `subtask_name`,
  `subtask_id`, `task_id`, `job_id`, `print_type`, `nozzle_diameter`, `nozzle_type`,
  `flag3`, `device`, `ams`, `vt_tray`, `vir_slot`, `command`, `result`, `reason`) and
  `True`; a telemetry event `printer_report_cut` with the size. `KEEP` is the contract's
  keep list, in the connector because the cut is made there. So "a third form is read by
  changing the relay alone" holds while the printer's report is under the bound; past
  it, a key outside `KEEP` needs a change here (the plan's decision 52).
- The snapshot: `printer_report`, `printer_report_cut`; and from T9.1b `state` from the
  main state alone (`PAUSE` is `paused`); the figures stay as numbers for a relay that
  lists no ability.

**Tests first, T9.1a**
- `test_a_message_that_carries_only_tray_now_keeps_the_list_of_units` (Review Focus 2)
- `test_a_list_that_arrives_replaces_the_old_list_whole`
- `test_a_printers_report_past_the_bound_keeps_only_the_named_keys_and_says_it_was_cut`
- `test_the_merge_starts_again_at_each_connection`

**Tests first, T9.1b**
- `test_the_connector_writes_no_stage_name_no_label_and_no_sentence_about_the_printer`
  (a scan of `printer.py`'s string constants)
- `test_a_health_report_never_changes_the_connectors_class`: for each main state, with
  health reports of level 1, 2, 3 and 4 and with an error of the print set, the class is
  the one the main state alone gives. An idle printer with a level 4 health report is
  idle; so is one with a level 1.
- `test_every_rule_reads_the_main_state_alone` (the start gate, the hold, free for a send)

**Why this could not be the relay's:** the merge must be the connector's, because the relay
sees only what a sync carries and the printer's messages can be turned off; the library's
own merge drops the list of AMS units when a message carries part of `ams`. Everything
removed in T9.1b is removed because it could be the relay's, the weight of a fault
included.

- [ ] T9.1a: tests seen to fail; built; `make -C delivery test` passes; committed
- [ ] T9.1b: tests seen to fail; built; `make -C delivery test`, `test-properties`,
      `test-upstream` pass; committed; checked by its own reviewer

### T9.2 The relay's reading of the report (parallel)

**Files:** create `delivery/relay/penguin_delivery_relay/printer_reading.py`; modify
`relay.py:44-96` (`bounded_snapshot` keeps `printer_report` up to its bound); test
`delivery/relay/tests/test_relay_printer_reading.py`.

**Interfaces (produces)**
- `STAGES: dict[int, tuple[str, str]]`: the printer's stage number to a stable name and the
  words a user reads; a guard test checks it against the stage names the connector's table
  held at the commit before T9.1, so no word is lost in the move.
- `read(printer_report: dict | None, serial: str, log) -> Reading` with
  `stage: tuple[str, str] | None` (none for a number the table lacks, with a
  `printer_report_unread` line), `waiting: bool` (the main state is a pause, or the stage
  is one of the table's waiting stages), `fault: Fault | None` (the error of the print
  when set, else the most serious health report; `Fault(key, kind, code_shown, message,
  level)`), `serious: bool` (an error of the print is set, or a health report of a level
  in `SERIOUS_LEVELS = frozenset({1, 2})`: the one table that says which levels count,
  as the connector's `HMS_SEVERITY_STOPS` said before T9.1b), `all_codes: list[str]`,
  `percent`, `layer`, `total_layers`, `remaining_min` (each as reported, or `None`),
  `name: str | None`.
- `FAULT_FIELDS = ("print_error",)`: the fields looked up as an error of the print, in one
  place, so the log can correct it.

**Tests first:** an unlisted stage gives no words and one line; the error of the print wins
over health reports; of several health reports the most serious; `hms` that is not a list;
a printer's report of `None` reads as nothing known; every value outside its type reads
as not known; `serious` is true for a level 1 or 2 health report and for an error of the
print, and false for levels 3 and 4 alone.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T9.3 Only this print's figures, the stages seen, and the wait (after T9.1b and T9.2)

**Files:** `deliveries.py` (364-410, `_build` 194-196), `service.py`
(`_current_at_the_printer` 1262-1277, `HEATING_STAGES` 75, 1193, 1201, 1242-1243,
1272-1275; the lines `delivery_stage` 875-878 and `delivery_ended` 970-976 gain
`printer_codes`), `errors.py` (`PRINTER_ERROR_MEANINGS`, `meaning_of`, `{meaning}`,
`failure_details`, `printer_code_shown` go; `AT_THE_PRINTER` is the contract's sentence),
`abilities.py` (`fault_codes`). Tests: `test_relay_deliveries.py` (138, 446-495, 993-1052,
1030), `test_relay_service.py` (603, 836-869, 952-991, 1013-1032), `test_relay_errors.py`
(225-261, 376, 384), `test_relay_review_fixes.py:148`, `test_relay_wizard_needs.py:83, 153`.

**Rules**
- A figure is given only once it is this print's. The relay keeps `figures_first`: the
  first percent and layer it reads after the start was allowed (for a print not sent
  from PenguinSlicer, when it first sees the print). The figures are this print's once
  the percent is above zero and differs from the first percent, or the layer is at least
  1, below the layer count and differs from the first layer; then for the rest of that
  print (`figures_given`). The spec's words alone ("the percent above zero, or the layer
  below the layer count") are met by what a previous print left: "0 of 59" after a
  finished print whose layer was reset before its count, and "20 of 59" at 34 percent
  after a print stopped partway, which is the second send of the walk that defines done.
  The rule is one function, `this_prints(seen: Seen, reading: Reading) -> bool`, so the
  log can replace it; T9.0's findings on the first messages after a start are checked
  against it before it is built, and what was found is noted in `h2s-messages.md` (the
  plan's decision 91).
- `printer_stages_seen` gains a stage's name when it is first read for this print.
- The marks are in the delivery job's record, in the fields the contract fixed in T2.8
  (`printer_stages_seen`, `figures_first`, `figures_given`), so a restart of the relay
  loses none. For a print not sent from PenguinSlicer there is no record: the marks are
  in the relay's memory and begin again after a restart.
- An idle printer: with a connector that lists `fault_codes`, the printer's status shows
  `failed` only when the reading is `serious`, as today's levels 1 and 2 did; a health
  report of level 3 or 4 alone leaves the printer `free`, and a send is not refused for
  it.
- While the reading says waiting: the stage is `waiting_for_person`, `printer_fault` is
  the reading's fault, `expected_s` is null, and the label of the wait is not joined to a
  printer stage.
- For a connector that does not list `fault_codes`: the figures as it reports them, no
  stage words, and its `error` text shown as a code alone.

**Tests first**
- `test_the_previous_prints_59_of_59_and_0_minutes_are_not_given_at_the_start_of_the_next`
- `test_layer_0_under_the_previous_prints_count_of_59_gives_nothing`
- `test_after_a_stopped_print_its_left_over_layer_and_percent_are_not_taken_as_the_next_prints`
  (20 of 59 at 34 percent left over: nothing is given until a figure changes)
- `test_they_are_given_once_the_percent_is_above_zero_and_has_changed` and
  `..._once_the_layer_is_at_least_1_below_the_count_and_has_changed`, and stay given after
- `test_an_idle_printer_with_only_a_level_4_health_report_is_free_and_a_send_is_allowed`
  and `test_an_idle_printer_with_a_level_1_health_report_shows_as_it_does_today`
- `test_a_stage_is_in_the_list_only_once_it_has_been_seen` (a pause while homing lists no
  heating stage)
- `test_stage_minus_one_gives_no_words_and_its_number_is_in_the_log`
- `test_a_waiting_print_carries_the_printers_message_and_code_and_no_expected_finish`
- `test_a_code_the_table_lacks_is_the_code_alone`
- `test_the_waiting_stopping_and_failing_lines_hold_the_printers_codes`
- `test_the_same_for_a_print_not_sent_from_penguinslicer`
- `test_a_connector_without_the_ability_is_shown_as_it_reports`
- `test_after_a_restart_of_the_relay_a_figure_already_given_is_still_given_and_no_stage_seen_is_lost`
  (the record's three fields equal the contract's example `delivery-record-printing.json`)

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-together` pass; committed

### T9.4 The name a printer gives a print it was not sent is not shown (after T9.3)

**Files:** `relay.py:346-354`, `errors.py` (`delivery.printer_busy`, `printer_paused`,
`printer_busy_at_start`, `start_other_file`: no `{name}` for a print not sent from
PenguinSlicer); tests `test_relay_errors.py:111-135`, `test_relay_review_fixes.py:160`;
examples `printer-send-refused-busy.json`, `printer-send-refused-paused.json`.

- [ ] `test_the_printers_own_name_for_a_print_reaches_no_sentence` seen to fail; built;
      committed

### T9.5 The contracts and the stand-ins follow (after T9.4)

Move from `to-be-built/` over the as-built examples: `printer-delivery-printing.json`,
`printer-delivery-waiting.json`, `printer-waiting-for-person.json`,
`printer-busy-at-the-printer.json`, `printer-printing-anothers.json` (its figures and fault
only; its `delivery` stays null until PR-10), `sync-body-report.json`; the contract text of
the figures, the stages seen and `printer_fault` moves out of "To be built". Update
`front/tests/relay_fake.py`, `wizard/tests/fakes/printer.js`, `printer-cases.json`,
`wizard/tests_browser/fake_printer.py`, `delivery/together/caller.py`.

- [ ] Every fast suite passes; committed

### T9.6 The wizard's card: ticks, "not known yet", the wait (parallel with T9.7)

**Files:** `wizard/src/printing.js` (`trackOf` 60-69, `printCard` 128-218),
`printer-sentences.js` (`CARD_HEAD.waiting`, `HEARD.waiting`, `CARD_CELL`),
`sending.js` (`busyCard` 53-61), `printer-model.js` (`printRows` 161-192),
`panel/print-card.js`. Tests: `printing.test.js` (113, 155, 191, 309, 337-401),
`printer-status.test.js` (362-372, 408), `sending.test.js` (177-216),
`tests_browser/test_print_card.py`.

**Rules.** A track step is ticked only when a stage of that step is in
`printer_stages_seen` and the print has moved past it. A figure that is null shows "not
known yet" on the card (the wizard's words) and is left out of the details and the busy
card. The waiting card's head is "Waiting for a person"; under it `The printer says:
"<message>" (<code>)`, or `The printer reports <code>.` when there is no message, then
`at_the_printer`; no expected finish; the line under the stages does not name a printer
stage. The printer's text is set as text, never as HTML.

**Tests first:** each rule above, one test; `kept figures through a restart never fill a
figure the relay withheld`; `a fault message holding a tag is shown as its characters`.

- [ ] Tests seen to fail; built; `make -C wizard test`, `test-browser` pass;
      `make -C wizard look-print-card` produces the changed screens (repair the target if it
      still stops before its last picture, and say what was wrong); committed

### T9.7 Scenarios of what was seen, and the simulator's tests moved to the relay's reading (parallel with T9.6)

**Files:** `delivery/simulator/scenarios/left_over_figures.json` (running at once with
layer 59 of 59, 0 minutes and stage -1, from a finished state: values seen on Thu
2026-12-03, field names believed), `plate_not_in_place.json` (homing, then a pause with
`print_error` 0x05008061: believed), the scenarios whose invented codes change
(`cover_open` no longer claims 0x0500400E is an open door), the README; tests
`test_simulated_printer.py` (200-329, 402-413, 710-814), `delivery/tests/test_together.py`
(236-302), `test_link_faults.py` (628-682), `link_faults.py` (`h2s_document` gains `hms`).

- [x] `make -C delivery test-sim`, `test` pass; committed (`test-together`: its files are T9.8's, see decisions-while-building)

### T9.8 Joined, and documents

`together/tests/test_browser_printer.py` (80, 228: the card at `starting` shows "not known
yet" under `left_over_figures`; 294-315: the failed card quotes the table's message for
07008011). Documents: `delivery/README.md` ("What the printer's status documents mean",
Security's invariant: through the relay's tables, or as one of a few short fields the relay
cuts and cleans), `delivery/README-details.md` ("What the printer's report means": the
table is now the relay's and printed from `STAGES`; the codes' table), `wizard/README.md`
and `-details` ("After Send", "The printer-status icon"), "By phase" and "To be built",
the spec's rows "The connector's table of what the printer's values mean" (the table and
the meanings) and "The print card and the busy card" (figures, ticks, the wait).

- [ ] `make -C together test` passes

---

## PR-10: the card for every user of the group, and how a print ended

Builds [How a print ended](../../specs/2026-12-03-printer-after-first-prints-design.md#how-a-print-ended)
and, of [Stopping a print](../../specs/2026-12-03-printer-after-first-prints-design.md#stopping-a-print),
that any user of the group sees the card and may cancel a send; record item 12. Believed:
that a stop at the printer's screen sets one of the two cancelling codes.

**Order.** T10.0; T10.1 then T10.2 (both in `service.py`); T10.3 after T10.2; T10.4 and
T10.5 in parallel after T10.3; T10.6 last.

### T10.0 What the H2S sends when a print is stopped at its screen, going and waiting

As rule 1. Cases needed from the log: a stop at the printer's screen of a print that is
going, and of one that is waiting. If the log shows another sign of a stop than
`STOP_KEYS`, the table changes here and the difference is written down.

### T10.1 A delivery job is its group's

**Files:** `service.py` (`_own` 1053-1068 becomes "of the asker's group", used by
`delivery`, `cancel`, `stop_following`, `subscribe`; `_current_of_delivery` 1235 and
`_last_print` 1307 give the delivery job's id to every user of the group; `mine` 1764-1767
unchanged), `front/src/penguin_front/printer.py:92-94` (the detail's words). Tests:
`test_relay_service.py` (630, 689, 774, 809, 843), `test_relay_wizard_needs.py:127`,
`front/tests/test_printer_requests.py` (156, 183-185).

**Tests first:** `test_any_user_of_the_group_reads_follows_cancels_and_stops_following_a_delivery_job`;
`test_another_groups_delivery_job_is_unknown_as_one_not_known`;
`test_mine_is_still_the_users_own`; the store-failure rule holds for each call.

- [ ] Tests seen to fail; built; `make -C delivery test`, `make -C front test` pass;
      committed

### T10.2 The endings (after T10.1)

**Files:** `deliveries.py` (376-390), `service.py` (`_ending` 919-928, `_last_print` 1311,
1207-1208), `errors.py` (`delivery.print_stopped` goes; `delivery.print_failed` is "The
print failed."; new `delivery.print_ended_while_waiting`; `delivery.upload_failed` says the
printer's storage may be full; the remedies of `start_being_sent` and `cancel_too_late`).
Tests: `test_relay_deliveries.py` (464), `test_relay_service.py` (1013, 1597),
`test_relay_errors.py`.

**Rules** (one function, `ending(reading_at_end, was_waiting, print_stop) -> Ending`)

| What the relay sees | The record | The page |
|---|---|---|
| The printer reports the print finished | `ended: done` | `done` |
| The print ended and its fault's key is in `STOP_KEYS` | `ended: cancelled`, `stopped_by {kind: printer}` | `stopped`, final state `cancelled` |
| The print ended while it waited with a fault, and no sign of a stop | `ended: failed`, code `delivery.print_ended_while_waiting`, the fault | `failed` with that code and `printer_fault` |
| Any other bad ending | `ended: failed`, `delivery.print_failed`, the fault | `failed` with `printer_fault` |

After `stopped` the printer's `state` is `free`. A record of a stopped print is read by a
relay of the previous deploy as cancelled, so no group is refused during or after a deploy.

**Tests first:** one test for each row; `test_the_icon_reads_free_after_a_stop_at_the_printer`;
`test_a_record_of_a_stopped_print_is_read_by_the_previous_code_as_cancelled` (the check
function of the commit before, kept as a fixture copy of its `ENDINGS`);
`test_an_upload_that_failed_says_the_printers_storage_may_be_full`.

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-together` pass; committed

### T10.3 The contracts and the stand-ins follow (after T10.2)

Move `printer-delivery-stopped-at-printer.json`, `printer-delivery-failed.json`,
`printer-delivery-ended-while-waiting.json`, `printer-free-after-stop.json`,
`printer-delivery-unknown.json`, `printer-delivery-upload-failed.json`,
`printer-printing-anothers.json` (now with its `delivery`), `delivery-record-stopped.json`;
the contracts' text; the stand-ins and fakes as in T9.5.
`front/tests/test_printer_streams.py`: a stopped print's final report closes the stream.

- [ ] Every fast suite passes; committed

### T10.4 The wizard: the card for a user who did not send the print (parallel with T10.5)

**Files:** `wizard/src/sending.js` (`sendView` 75-104, `busyCard` 37-63),
`printing.js` (a card model from `current`), `panel/send-step.js` (109-125),
`panel/print-card.js`. Tests: `sending.test.js` (177-244), `tests_browser/test_send_printer.py`.

**Rules.** Where the busy card was, a user who did not send the print sees the print card,
drawn from `current` at each status answer (every ten seconds), with Cancel sending while
`current.state` is `sending`. When `current` becomes null the card goes and Send is
offered; that user sees no ended line. A print not sent from PenguinSlicer shows no name.

**Tests first:** another user's card shows the same figures as the sender's; Cancel sending
from another user cancels; the card goes when the print ends; a print started at the
printer has a card and no name.

- [ ] Tests seen to fail; built; `make -C wizard test`, `test-browser` pass; committed

### T10.5 The wizard: one line for how the print ended (parallel with T10.4)

**Files:** `wizard/src/printing.js` (`finish` 357-374, `cardShown` 323-329, `note`/`ended`
280-311), `printer-sentences.js` (`CARD_HEAD`, `LAST_PRINT_NOTE`, new `ENDED`),
`printer-model.js` (`detailsOf` 132-149), `panel/print-card.js`. Tests: `printing.test.js`
(431-605, 1009-1044), `printer-status.test.js` (342-360, 415-420),
`tests_browser/test_print_card.py`.

**The line** (the wizard writes it, from the ending, who and when, in the browser's time):

| Ending | Line |
|---|---|
| `done` | "Your print finished at 8:42 pm." |
| `stopped`, `kind: user`, `you` | "Stopped by you at 8:50 pm." |
| `stopped`, `kind: user` | "Stopped by Alex Chen at 8:50 pm." |
| `stopped`, `kind: printer` | "Stopped at the printer at 8:50 pm." |
| `failed`, `delivery.print_failed` | "The print failed at 8:50 pm.", then the fault quoted |
| `failed`, `delivery.print_ended_while_waiting` | "The print ended at 8:50 pm while the printer waited.", then the fault quoted |
| `failed`, any other code (before printing) | the error report's own sentences |

Under it, folded under Details: the layer reached, the stages and the printer's code. Then
the line to check that the plate is clear, and the button that sends the plate again. The
line stands where the last-print note stood and replaces it; no red box, no visible track.
A final `cancelled` with `stopped_by` never says "Sending cancelled".

**Tests first:** one test for each row, in a time zone the test sets; `a real cancel still
says Sending cancelled`; `Details hold the layer the stages and the code`; `the details of
the icon say Last print stopped`; `Slice again is still offered when the sliced file is
gone`.

- [ ] Tests seen to fail; built; `make -C wizard test`, `test-browser`, `look-print-card`
      pass; committed

### T10.6 Joined, and documents

`together/tests/test_printer.py` (277-298: stop following by a second user now answers),
`test_browser_printer.py` (101-136 the other user's card; 151; 307);
`delivery/simulator/scenarios/stopped_at_printer.json` (both cancelling codes, believed).
Documents: `delivery/README.md` ("Cancelling", "Security": who may act),
`delivery/README-details.md`, `front/README.md:897-899` and `-details` (2523-2525,
2723-2725), `wizard/README.md` and `-details` ("After Send", "When Send is not offered",
"The user's last print"), `docs/plans/penguin-slicer-plan.md` (the standing requirement
"Cancellation" names the print stop to come), the spec's rows "The ways a delivery job
ends", "The guide, Security; the page's printer requests" (the group) and "The print card
and the busy card" (complete with PR-9).

- [ ] `make -C together test` passes

---

## PR-11: the print stop

Builds the rest of [Stopping a print](../../specs/2026-12-03-printer-after-first-prints-design.md#stopping-a-print);
record item 11. Believed: that the printer stops on the printer library's plain message.
The stop is built so that changing its form is one function and one test.

**Order.** T11.0; T11.1, T11.2, T11.4, T11.7 in parallel; T11.3 after T11.1 and T11.2;
T11.5 after T11.4; T11.6 after T11.5; T11.8 after T11.3 and T11.7; T11.9 last.

### T11.0 What the H2S answers to a command, and what a stop at its screen looks like

As rule 1 (the `command`, `result`, `reason` fields of an answer on the report topic).
Nothing can be read of a stop sent from PenguinSlicer before this is built; the owner's
walk settles it.

### T11.1 Each unbroken watch has an id (parallel)

**Files:** `print_sighting.py` (`Watch.id`: `"w"` and 16 hexadecimal digits from
`secrets.token_hex`; `Watch.job`: the delivery job's id when the name carries the
connector's own suffix; `started_by_us: dict[job id, watch id]`, set at the first watch
that shows a job this process started), `run_loop.py` (the sync body's `watching`). Tests:
`test_connector_print_sighting.py`.

**Tests first:** a new id after a break of each kind; the same file printed again is a new
id; `watching` is null when what is known is not whole and fresh; a restarted connector
has no `started_by_us`.

**Why this could not be the relay's:** only the connector sees whether its watch of the
printer broke.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T11.2 The one message that stops a print (parallel)

**Files:** `printer.py` (`PrinterLink.stop() -> bool`), `tests/connector_fakes.py`
(`FakeBambuPrinter.stop_print`, `FakePrinter.stop` with outcomes: obeyed, ignored, not
connected, raises), `delivery/together/stand_in.py`, `delivery/tests/link_faults.py`
(`CountingPrinter`, `LinkedPrinter`). Tests: `test_connector_printer.py`,
`tests/upstream/test_upstream_printer_library.py`.

**How.** `STOP_FORM = "library"`: `stop()` publishes `{"print": {"command": "stop"}}` on
the library's command topic through the paho client with a 5 s limit on the wait, and
returns whether it was published. `STOP_FORM = "orca"` (not used until the log says the
plain form is ignored) adds `param: ""` and a `sequence_id`, at QoS 1. It never raises.

**Tests first:** the exact payload of each form; not connected returns false and sends
nothing; a publish that never completes returns false after the limit; upstream:
`test_the_librarys_stop_print_sends_exactly_this_payload`,
`test_command_topic_is_where_the_connector_publishes`.

**Why this could not be the relay's:** the relay cannot reach the printer; it sends "stop
this print" as data and the connector's own reviewed code makes the message.

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-upstream` pass; committed

### T11.3 The connector acts on a print stop, once, and only for its own print (after T11.1, T11.2)

**Files:** `relay_client.py` (`sync_answer` reads `print_stop`, checked: three keys, ids of
the contract's form, anything else dropped with a `note`), `run_loop.py`, `abilities.py`
(`print_stop`), telemetry events `print_stop_sent`, `print_stop_held` (both `EVENTS`
tables and the fixture). Tests: `test_connector_print_stop.py` (new).

**The rule, in one function** `may_stop(stop, watch, whole, fresh, acted) -> bool`: true
only when `stop.id` is not in `acted`; what is known is whole and fresh; a watch is
current and its print is going or waiting; and either `stop.watch == watch.id`, or
`stop.watch` is null and `started_by_us.get(stop.job) == watch.id`. Then `stop()` once,
and `stop.id` into `acted` (the last 50 kept) with what `stop()` returned. Otherwise
nothing is sent and nothing is said to the relay, which lapses the print stop at its
minute.

**Telling the relay.** Every sync's `print_stops_sent` holds the id of the print stop the
relay gave in its last answer, when that id is in `acted` as published. So the id is
repeated at every sync for as long as the relay goes on giving that print stop, and a
sync lost to a deploy, a restart of the relay or the network loses nothing: the relay
learns at the next one that the message went, and credits the ending to the user who
pressed Stop print. Nothing is kept on disk for it; a restarted connector has no `acted`
and says nothing, as before.

**Tests first**
- `test_a_print_stop_for_the_watched_print_is_sent_once_however_often_it_is_given`
- `test_a_restarted_connector_sends_nothing`
- `test_a_second_print_of_the_same_file_is_not_stopped`
- `test_a_print_stop_pressed_before_the_printer_shows_the_print_is_held_then_sent`
- `test_nothing_is_sent_when_what_is_known_is_not_whole_or_not_fresh`
- `test_nothing_is_sent_for_a_print_that_has_ended`
- `test_a_print_stop_of_another_shape_is_dropped`
- `test_a_sent_print_stop_is_named_in_every_sync_while_the_relay_still_gives_it_and_the_message_goes_once`
  (three syncs, the first of them failing: one message to the printer, the id in each
  body)
- `test_a_stop_that_was_not_published_is_never_named_as_sent`
- a property test (`make -C delivery test-properties`): over random orders of snapshots,
  breaks and stops, a stop is never sent while the current watch's id differs from the one
  the stop names or was started for.

**Why this could not be the relay's:** this is one of the three rules the spec keeps in the
connector: it must hold from what the connector itself sees of the printer. The two
telemetry events are the connector's because only it knows that it sent the message, or
why it held one back; its table of events must list what it sends.

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-properties` pass; committed

### T11.4 The relay's print stop (parallel)

**Files:** `service.py` (`stop_print`, the paired-printer record's `print_stop`, the sync's
give and `print_stops_sent`, the round `tick` 435-493 and each status request check the two
timers, `_wake_holds`), `relay.py`, `deliveries.py` (the ending "stopped by a user"),
`errors.py` (`delivery.nothing_printing`, `delivery.print_stop_unavailable`,
`delivery.print_stop_lapsed`, `delivery.printer_did_not_stop`), `abilities.py`. Tests:
`test_relay_print_stop.py` (new), `test_relay_log.py`.

**Rules.** Written to the store before the answer, with who asked and when. One live print
stop for a printer: a second request for the same print while one is `asked`, `given` or
`sent` answers with the same one. Given at each sync to a connector that lists `print_stop`
while `asked`, `given` or `sent` (after `sent`, so that a connector whose word was lost
can say it again; the connector sends the printer nothing twice). An id in
`print_stops_sent` makes the print stop `sent` once; the same id again changes nothing.
Lapsed 60 s after `asked_at` when not `sent`. `not_stopped` 30 s
after `sent_at` when the print is still going or waiting. A print that ends other than
finished after `sent` ends stopped by that user; a print that finishes first ends done and
the print stop is dropped. Lines: `print_stop_asked`, `print_stop_given`,
`print_stop_sent`, `print_stop_lapsed`, `print_stop_not_stopped`, `print_stop_dropped`,
each with the user, the group, the connector and the delivery job when there is one.
`current.stop_offered` and `current.print` follow the contract.

**Tests first** (fake clock)
- one test for each row of the spec's table "What happens to a print stop"
- `test_it_lapses_at_sixty_seconds_and_not_at_fifty_nine`, and on a status request between
  two rounds
- `test_the_printer_did_not_stop_at_thirty_seconds_after_sent`
- `test_it_is_written_before_it_is_answered_and_a_store_failure_changes_nothing`
- `test_after_a_restart_of_the_relay_it_is_given_again_and_its_minute_counts_from_when_it_was_asked`
- `test_a_print_stops_id_named_as_sent_twice_is_one_fact`
- `test_a_relay_restarted_after_the_connector_sent_learns_it_at_the_next_sync_and_the_print_ends_stopped_by_that_user`
- `test_a_print_stop_naming_the_first_prints_watch_is_never_given_for_a_second_print`
- `test_two_users_pressing_at_once_make_one_print_stop`
- `test_nothing_printing_and_already_finished_and_unavailable_are_each_refused_with_their_code`
- `test_any_user_of_the_group_may_stop_and_another_group_cannot`
- `test_a_connector_without_the_ability_is_given_none_and_none_is_offered`
- `test_each_step_is_a_line_with_the_user`

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T11.5 The page's request (after T11.4)

**Files:** `front/src/penguin_front/printer.py` (`register` 56-71: `POST
/api/printer/print-stop`, `@acts_for_group`, `_object_with("print")`),
`front/tests/relay_fake.py` (50-62), `test_printer_requests.py`, `test_printer_examples.py`,
`test_printer_restarts.py`, `test_real_relay.py`; the contract's request and its examples
move out of "To be built"; `delivery/together/caller.py`, `together/joined/page.py`.

**Tests first:** a malformed body is `400` before the relay; `UnknownDelivery` is `404`,
`StoreUnavailable` `503`; each answer of the examples passes unchanged; another user of the
group reaches it; `test_a_print_stop_survives_the_application_built_again_on_the_same_state`
(the real relay).

- [ ] Tests seen to fail; built; `make -C front test`, `coverage` pass; committed

### T11.6 The wizard: Stop print (after T11.5)

**Files:** `wizard/src/printing.js` (`printCard` gains `stop`; `stopPrint()` shaped as
`cancel` 456-483), `printer-sentences.js` (`STOP_PRINT_QUESTION`, `STOP_QUESTION`'s last
clause), `panel/print-card.js`, the fakes. Tests: `printing.test.js` (762-945),
`tests_browser/test_print_card.py`, `test_keyboard.py`.

**Rules.** From Send to the print's end the card offers exactly one of Cancel sending
(until the start is allowed) and Stop print (after, when `stop_offered`). Stop print asks
first: "Stop Alex Chen's print of 2 instances of Pulley v3? This cannot be undone.", "Stop
your print of …?" for the user's own, "Stop the print that was started at the printer? This
cannot be undone." While a print stop is `asked` or `given` the button reads "Stopping…"
and is off; `lapsed` and `not_stopped` show the relay's sentence in amber and the button
comes back. Stop following stays for the sender of a print gone quiet, and its question no
longer says that a print is stopped only at the printer's screen.

**Tests first:** never both buttons and never neither, at each stage, with a connector that
can stop; no Stop print without `stop_offered`; each of the three questions; Keep changes
nothing; each refusal's sentence; the pending look survives a restart of the front server;
a second user's Stop print; the rate limit.

- [ ] Tests seen to fail; built; `make -C wizard test`, `test-browser`, `look-print-card`
      pass; committed

### T11.7 The simulated printer takes a stop (parallel)

**Files:** `delivery/simulator/printer.py` (`_command` 410-424 records every command and
answers `stop` in both forms; a QoS 1 publish is acknowledged, lines 392-396; scenario key
`stop`: `obey` or `ignore`, and `stopped` messages; `start_at_screen(name)`), scenarios
`stop_obeyed.json`, `stop_ignored.json`; tests `test_simulated_printer.py`.

- [x] Tests seen to fail; built; `make -C delivery test-sim` passes; committed

### T11.8 Across the halves and joined (after T11.3, T11.7)

`delivery/tests/test_print_stop_together.py` (new, on `Shop`): the connector restarted
between the asking and the giving; the relay restarted (`DeployShop`) between the asking
and the giving, and again between the stop being sent to the printer and the next sync
(the sync in between answered `stopping`): the print ends stopped by the user who
pressed, never "could not be stopped from here"; a second print of the same file begun (`CountingPrinter.someone_prints`); the stop obeyed and ignored.
`together/tests/test_printer.py`: `test_a_second_user_stops_a_print_and_it_ends_stopped_by_them`,
`test_a_print_stop_after_the_print_finished_is_refused`; 787-797 changes.
`together/tests/test_browser_printer.py`: 157-189 (after the start the card offers Stop
print), 269-291. The thirty seconds and the minute stay on the fake clock.

- [ ] `make -C delivery test-together` and `make -C together test` pass; committed

### T11.9 Documents

`delivery/README.md` ("Cancelling": a print can be stopped from PenguinSlicer after its
start is allowed; the window that remains, a print that begins between the connector's
check and the printer reading the message), `delivery/README-details.md` ("Cancellation",
the codes), `docs/plans/penguin-slicer-plan.md` (the standing requirement "Cancellation"),
`front/` and `wizard/` guides and details, the contracts, the spec's rows "The plan,
Cancellation and the guide, Cancelling" and "The guide, Security; the page's printer
requests" (complete).
