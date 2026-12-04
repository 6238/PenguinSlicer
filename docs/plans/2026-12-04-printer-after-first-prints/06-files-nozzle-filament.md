# PR-12 to PR-15: files on the printer, the nozzle, the filament source, and closing

Part of [the plan](../2026-12-04-printer-after-first-prints-plan.md). These rest most on
what is only believed of the H2S, so they come last. The three rules at the top of
[PR-8 to PR-11](05-while-a-print-is-going.md) hold here too: read the log first (a task
`.0`), every reader a table in the relay, scenarios from the log in place of invented
ones.

---

## PR-12: files on the printer

Builds [Files on the printer](../../specs/2026-12-03-printer-after-first-prints-design.md#files-on-the-printer);
record item 2. Believed, from nothing: that the printer lets a file be removed just after
its print and loses nothing by it. So a removal that fails is only tried again.

**Order.** T12.0; T12.1 and T12.2 in parallel; T12.3 after both; T12.4 last.

### T12.0 What the log shows around a print's end

As rule 1: the messages just after a print ends, for any sign of the file still in use.

### T12.1 The relay names the files to remove (parallel)

**Files:** `service.py` (the acknowledgement's `printer_file` kept in the delivery job's
record; the sync answer's `remove`, the sync body's `removed`, the record's
`file_removed_at`; `_under_pairing` 1284-1294 selects this pairing's delivery jobs),
`connector_app.py` (the acknowledgement's new field, checked: a text of at most 255
characters with no `/`, `\` or control character, else dropped with a line),
`abilities.py` (`remove_files`). Tests: `test_relay_remove_files.py` (new). The relay
gets no copy of the rule that names a file on the printer: `relay.py:124-141` goes on
only taking the suffix off a name for display, as today.

**Rules.** Named: the `printer_file` of each delivery job of this pairing that has ended,
has a `printer_file` (so was uploaded by a connector that says the name), and has no
`file_removed_at`; at most 20 a sync, oldest first; only to a connector that lists
`remove_files`. A job whose record has no `printer_file` is never named. Never the file of a live delivery job, of another
pairing, or of a job that ended before its upload. A name the connector reports in
`removed` gets `file_removed_at`. A record is removed a day after its job ended, so a file
not removed within that day is never named again; the guide says so.

**Tests first:** an ended job's file is named until reported removed; a live job's, another
pairing's and a never-uploaded job's are never named; the 21st waits; a connector without
the ability is given none; a `removed` name the relay did not name changes nothing; the
name sent in `remove` is the very text the acknowledgement gave; a job acknowledged with
no `printer_file`, or with one holding a folder, is never named.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T12.2 The connector removes a named file at a free moment (parallel)

**Files:** `relay_client.py` (`sync_answer` reads `remove`; the acknowledgement that the
upload is done carries `printer_file`, the name `run_loop.py:1111` made), `run_loop.py`
(the main loop, at most one removal a tick), `abilities.py`, telemetry event `file_removed` (`outcome`:
`removed`, `not_on_printer`, `unconfirmed`, `refused_name`; both tables and the fixture).
Tests: `test_connector_remove_files.py` (new); `test_connector_job_flow.py:942-981` stays.

**The rule, in one function** `may_remove(name, snapshot, whole, fresh, hold, running_job,
start_note) -> bool`: the name is exactly of the form the connector writes
(`safe_file_name(name) == name` and the `-j<8 hex>.gcode.3mf` suffix, no folder); what is
known is whole and fresh; no print is going or waiting; no start is unsettled; no delivery
job is running in this process (the upload and the removal share the library's one file
connection); and the name is not the one the note of a start names. `REMOVED` and
`NOT_ON_PRINTER` are reported in `removed` at each sync for as long as the relay still
names that file (a sync lost to a deploy loses nothing, and a file already gone is found
`NOT_ON_PRINTER`); `UNCONFIRMED` is not, so the relay names the file again.

**Tests first:** not removed while a print goes; while a start is unsettled; while a
delivery job runs; when it is the start note's file; when the relay did not name it
(nothing is ever removed that no sync answer named); a name with a folder, or not of the
connector's form, is refused and said; an unconfirmed removal is tried at the next free
moment; one removal a tick; the acknowledgement names the file exactly as it was written
on the printer.

**Why this could not be the relay's:** "a file is never removed while it prints" is one of
the three rules the spec keeps in the connector; the relay chooses the names, the connector
checks for itself that removing is safe and that the name is one of its own. The rule
that names a file stays in one place, the connector, which tells the relay the name. The
telemetry event is the connector's because only it knows what the printer answered.

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-properties` pass; committed

### T12.3 The simulated printer, and joined (after T12.1, T12.2)

`delivery/simulator/printer.py:503-506` (scenario key `remove`: `obey` or
`refuse_while_printing`; `__main__` prints `removed <name>` and `remove refused <name>`);
`delivery/together/stand_in.py`; `delivery/tests/test_remove_files_together.py`;
`together/tests/test_printer.py`: `test_after_a_finished_print_its_file_is_removed_from_the_printer`.

- [ ] `make -C delivery test-sim`, `test-together`, `make -C together test` pass; committed

### T12.4 Documents

`delivery/README.md` ("Printed files left on the printer" becomes "Printed files are
removed", with its conditions and the one-day limit), `-details`, the contracts' rows, the
spec's row "Printed files left on the printer".

---

## PR-13: what the plate needs, what the printer has, and the nozzle

Builds [What the printer has, and what the plate needs](../../specs/2026-12-03-printer-after-first-prints-design.md#what-the-printer-has-and-what-the-plate-needs)
and [The nozzle](../../specs/2026-12-03-printer-after-first-prints-design.md#the-nozzle);
the nozzle half of record item 9. Believed: the forms the nozzle and the filament sources
are reported in, and that the flow is reported at all.

**Order.** T13.0; T13.1, T13.2 in parallel; T13.3 after T13.2; T13.4 after T13.1 and T13.3;
T13.5 after T13.4; T13.6 beside T13.5; T13.7 last.

### T13.0 What the H2S sends of its nozzle and its filament sources

As rule 1. Cases needed from the log: the printer's whole report after a connection; a
print from a slot of the AMS; a print from the external spool while the AMS holds the
loaded filament. To read: `nozzle_diameter` (a number or a text, and its exact value),
`nozzle_type`, `flag3`, `device.nozzle`, `device.extruder`, `ams` (whole or in parts;
`tray_now`; `tray_exist_bits` and `ams_exist_bits`, and which of them moves when a slot
is emptied or filled), `vt_tray`, `vir_slot`. If the log shows a third form, the reader's
table gains it here, before anything else is built.

### T13.1 The slice service writes what the plate needs (parallel)

**Files:** `slice/src/penguin_slice/print_config.py` (a reader beside `printer_profile`,
120-123), `service.py` (`SUMMARY_FIELDS` 79-80, `slice_plate_configuration` 673-702),
`slice/tests/fake_orca.py` if the summary is made there for the joined suite,
`contracts/sliced-file.md` and its examples (out of "To be built"). Tests:
`slice/tests/test_contracts.py` (187-198), `test_web.py:326-327`,
`slice/tests_orca/test_orca.py:141-146`, `front/tests/sliced_helpers.py`,
`slice_standin.py`.

**Interfaces (produces):** `plate_needs(profiles: SliceProfiles) -> dict` with `material`,
`nozzle_diameter_mm`, `nozzle_flow`; each null when missing or unreadable, never a failure.

**Tests first:** the default profiles read `PETG`, 0.6, `high_flow`; the 0.4 mm printer
reads 0.4; `Standard` reads `standard`; another value, a missing key, an empty list and a
value that is not a list each read null; `test_every_catalog_printer_has_a_nozzle_diameter_and_a_volume_type_and_every_filament_a_type`;
real Orca: the summary's three fields, and what `Metadata/slice_info.config` says of the
nozzle's `volume_type` for this slice is written to the build record.

- [ ] Tests seen to fail; built; `make -C slice test`, `make -C front test` pass;
      `make -C slice test-upstream` passes (one real Orca at a time); committed

### T13.2 The relay reads the nozzle and the filament sources, in both forms (parallel)

**Files:** `printer_reading.py`; test `test_relay_printer_reading.py`.

**Interfaces (produces)**
- `nozzle(report) -> Nozzle | None`; `Nozzle(diameter_mm: float | None, flow: str | None)`.
  The new form (`device.nozzle.info` and the extruder's current nozzle) wins over the two
  plain fields. The diameter is read from a number or from a text that is wholly a
  number, rounded to 0.01 mm (Orca's source says the printer sends "a number or a
  string"; a value such as `0.6000000238418579` is 0.6); anything else, `"0.6mm"`
  included, is `None` with a `printer_report_unread` line. The flow comes only from a
  four-character type whose second character is in `FLOW_LETTERS` (`S`, `A`, `X`
  standard; `H`, `E`, `U`, `B` high flow) or from `flag3`. **`flag3` can only say high
  flow, and only when its bits 10 to 12 are set** (in Orca they mark one maker's
  high-flow nozzle, on some printers only); with those bits clear it says nothing.
  **A plain name such as `hardened_steel` gives a flow of `None`, never standard,
  whether or not `flag3` is present.**
- `sources(report) -> list[Source] | None`; `Source(place, material, colour, name,
  identified, loaded, empty, unit_kind)`. Units from `ams.ams[]`; a unit whose kind the
  table `UNIT_KINDS` does not list is kept with `unit_kind: None`. The external spool from
  `vir_slot` when present, else `vt_tray`. Loaded from `tray_now` (`255` nothing, `254` the
  external spool, 128 to 135 that unit, else unit `n >> 2` and slot `n & 3`) or the
  extruder's `snow`. A slot is empty (an AMS slot; the external spool is never empty, and a
  missing `tray_type` there is only a material not reported) when it has no `tray_type`, or its presence bit is
  reported and unset. Where that bit is depends on the unit's kind, and `UNIT_KINDS` says
  it for each kind in one place (believed, from Orca's source: for a unit of a type
  below 4, bit `unit * 4 + slot` of `tray_exist_bits`; for an AMS HT unit, ids 128 to
  135, a bit of `ams_exist_bits` from bit 4, never `tray_exist_bits`, whose bits from
  512 up are always unset). A kind with no entry for its bit is read from `tray_type`
  alone. A slot that the printer's report does not hold at all (the list of units not
  yet received after a reconnection) is not in the list, and is never read as empty.
  `UNIT_KINDS` also says which kinds a start can name; a test holds it to the contract's
  `filament-source-places.json`. `material` is cut to 16 characters, `name` to 40,
  both cleaned as the relay cleans a snapshot's text; `colour` is `#RRGGBB` from six or
  eight hexadecimal digits, else null. `None` when the report holds neither form.

**Tests first:** each nozzle form; a plain name (Review Focus 3); a plain name with
`flag3` present and its bits 10 to 12 clear reads a flow of `None`; `flag3` with those
bits set reads high flow; a diameter of `"0.6"`, of `0.6000000238418579` and of `0.6`
each match a plate that needs 0.6, and `"0.6mm"` is not reported; each flow letter;
neither form; an AMS HT unit whose bit of `ams_exist_bits` is set holds a spool, though
its bit of `tray_exist_bits` is unset; a report without `ams.ams` lists no slot as
empty; each `tray_now` value (`255`, `254`, `0` to `15`, `128` to `135`, missing, not a
number); `vir_slot` beside `vt_tray`; a tray with no `tray_type`; an external spool with
no `tray_type` is not empty; a material of 500
characters and one holding a tag; a colour that is not hexadecimal; a unit of an unknown
kind; a printer's report with a third form reads as `None` with a
`printer_report_unread` line.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T13.3 The printer's status holds them, and a send is refused for the nozzle (after T13.2)

**Files:** `contract.py` (`PlateNeeds`, `SlicedFile.needs`), `service.py` (the printer
object 1134-1213; `printer(asker, plate=None)` and `for_plate`; `_send_refusal` 1595-1624),
`errors.py` (`delivery.nozzle_mismatch`), new `plate_fit.py` (`nozzle_refusal(needs, nozzle)
-> ErrorReport | None`). Tests: `test_relay_plate_fit.py` (new), `test_relay_service.py`
(472-549).

**Rules.** A send is refused when the printer reports a diameter and the plate needs
another, or reports a flow and the plate needs another; whatever either side lacks is not
checked. The sentence names both: "This plate was sliced for a 0.6 mm high-flow nozzle; the
printer reports a 0.6 mm standard nozzle." `for_plate.send_allowed` and `.refusal` are the
same function's answer. At this pull request `for_plate.print_from` is null and `warnings`
empty, and since no connector can start from a chosen source yet, every source but the
external spool has `choosable` false with the reason "The printer connector cannot start a
print from this unit." (the contract's `choosable` row). T13.7 moves a copy of each of the
three printer-object examples holding those values and leaves the examples under
`to-be-built/` for PR-14 (the contract's paragraph after `connector.outdated`).

**Tests first:** refused for the diameter; for the flow; not refused when the printer
reports no flow, no nozzle, or the plate has no needs (a sliced file of before the deploy);
the sentence's exact words; the status's verdict equals the send's; a connector that sends
no printer's report (it does not list `fault_codes`) gets `nozzle` and `filament_sources`
null; with an AMS reported, every AMS slot is not choosable with the connector's reason and
the external spool is. The two diameters are compared after each is rounded to 0.01 mm.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T13.4 The front server passes the plate's needs (after T13.1, T13.3)

**Files:** `front/src/penguin_front/printer.py` (`_sliced_file_to_send` 186-245 reads the
three fields from `record["summary"]`; `GET /api/printer` takes `slice`, finds the asker's
sliced file as a send does, and passes `plate=`), `relay_fake.py`. Tests:
`test_printer_send.py` (44-60), `test_printer_requests.py`, `test_real_relay.py`.

**Rules.** A field of the wrong type (a material that is not a text of at most 16
characters, a diameter that is not a positive number, a flow that is neither word) is
passed as `None` with a line `plate_needs_unreadable`. A `slice` that is not found, not the
asker's group's, or not done gives `for_plate` null, never a refusal of the status.

**Tests first:** the three fields reach `SlicedFile.needs`; a summary without them gives
`needs` of three `None`s; each wrong type; the status with `slice` passes the plate; with a
slice not found it answers as without.

- [ ] Tests seen to fail; built; `make -C front test`, `coverage` pass; committed

### T13.5 The wizard: the nozzle turns Send off (after T13.4)

**Files:** `wizard/src/printer.js` (the Send step asks with the done slice job's id),
`printer-model.js` (`isPrinter` checks `nozzle`, `filament_sources`, `for_plate` apart: a
malformed one is treated as null and the icon is not greyed), `sending.js` (`sendView`: a
kind `nozzle`, Send off, the relay's sentence in amber), `panel/send-step.js`. Tests:
`sending.test.js`, `printer-status.test.js`, `tests_browser/test_send_printer.py`.

**Tests first:** the verdict turns Send off with the relay's sentence; a `409
delivery.nozzle_mismatch` shows in place of Send; no verdict leaves the step as today; a
malformed `for_plate` leaves the icon as it was; the status is asked with `slice` only on
the Send step with a sliced plate.

- [ ] Tests seen to fail; built; `make -C wizard test`, `test-browser`,
      `look-pairing-send` pass; committed

### T13.6 Scenarios and joined (beside T13.5)

`delivery/simulator/scenarios/`: the `idle` documents gain a nozzle and an AMS in each
believed form (`nozzle_plain_fields`, `nozzle_new_form`, `nozzle_standard_0_6`,
`nozzle_not_reported`; `ams_whole`, `ams_in_parts`), each marked believed until T13.0's
findings replace it. `delivery/tests/link_faults.py` (`h2s_document`),
`delivery/together/caller.py` (`sliced_file()` carries needs).
`together/tests/test_printer.py`: `test_a_plate_sliced_for_high_flow_is_refused_by_a_printer_reporting_a_standard_nozzle`.

- [ ] `make -C delivery test-sim`, `test-together`, `make -C together test` pass; committed

### T13.7 Documents

`slice/README.md` and `-details` (the summary; that "high flow" means the High Flow variant
was selected, and that the value is written by the profile flattening script),
`delivery/README.md` (what the printer's status holds; until profiles are made for a
printer, a printer with a standard nozzle is refused every send), `-details`, `front/`,
`wizard/` guides and details, the contracts (a copy of each of the three printer-object
examples moved over the as-built ones with PR-13's values, the examples under
`to-be-built/` left for PR-14), the spec's rows "The sliced file's contract"
and "The printer's status and the send request" (the nozzle).

---

## PR-14: choosing the filament source

Builds [Choosing the filament source](../../specs/2026-12-03-printer-after-first-prints-design.md#choosing-the-filament-source);
the filament half of record item 9. Believed: that a print starts from a slot the start
command names, and from the external spool when it names none.

**Order.** T14.0; T14.1, T14.2, T14.5 in parallel; T14.3 after T14.1; T14.4 after T14.3;
T14.6 after all; T14.7 last.

### T14.0 What the log shows of a start, and one real sliced file read

As rule 1. Cases needed from the log: a print from a slot of the AMS and one from the
external spool while the AMS holds the loaded filament, each started from Bambu's own
software or the printer's screen. To read: the messages around a start (which source
`tray_now` shows after a start from the external spool with an AMS loaded). A start from
a slot that PenguinSlicer names cannot be in the log before this is built; that part is
built as believed. And: open one real sliced file's
`Metadata/project_settings.config` and confirm it lists exactly one filament; if it lists
more, stop and say so, since the mapping is one entry for each.

### T14.1 The relay offers, preselects, warns and refuses (parallel)

**Files:** `plate_fit.py` (`choices(needs, sources) -> Choices`), `service.py`
(`for_plate.print_from` and `warnings`; `send(asker, sliced_file, print_from=None)`; the
job and the record carry `print_from`), `connector_app.py:45-57` (`wire_job`), `errors.py`
(`delivery.filament_source_gone`, `_empty`, `_unnamable`, `_empty_at_start`),
`abilities.py` (`filament_sources`). Tests: `test_relay_plate_fit.py`,
`test_relay_service.py`.

**Rules**
- Preselected, among the choosable sources only: the loaded source if its material is the plate's; else the first AMS slot
  whose material is the plate's; else the external spool if its material is the plate's;
  else none.
- Two materials are the same when their names are equal after trimming and upper-casing;
  `PETG` and `PETG-CF` are not.
- Choosable: not empty, and of a unit kind the start command can name (`NAMEABLE_KINDS`,
  one table). Otherwise `reason` is the relay's sentence ("This slot is empty.", "The
  printer connector cannot start a print from this unit.").
- A warning for a choosable source whose material differs from the plate's ("This spool is
  PLA; the plate was sliced for PETG.") or that the printer has not identified ("The
  printer has not identified this spool; the plate was sliced for PETG.").
- A send: `print_from` not listed is `filament_source_gone`; empty is `_empty`; not
  nameable is `_unnamable`; a warning never refuses. To a connector without the ability,
  `print_from` is not passed and the print is from the external spool; so with such a
  connector every source but the external spool is not choosable, with the reason "The
  printer connector cannot start a print from this unit.", the preselection is the external
  spool or none, and a send naming another source is `_unnamable` (the contract's
  `choosable` row). This holds for a connector left running across this deploy, which
  passes on the printer's report but cannot start from a chosen source.
- With no sources reported: `filament_sources` null, `for_plate.print_from` null, a send
  with no `print_from` as today.
- After a start that named a source, the relay compares the source the printer's report
  shows as loaded with the one named. When they differ once the print is going, it
  writes one line, `filament_source_not_used`, with both places; nothing a user sees
  changes. The spec's fallback for a printer that ignores the slot (sends go on as now
  and the Send step says which source will be used) is not built here: it is the owner's
  to ask for once T14.0 or that line shows the H2S ignores the slot (the plan's decision
  96).

**Tests first:** each of the four preselection cases; `PETG` against `PETG-CF` and against
` petg `; each warning's words; each refusal with its code; no sources; the ability absent
(a connector listing `fault_codes` but not `filament_sources`, with an AMS reported: its
slots not choosable with the reason, an AMS slot of the plate's material loaded yet not
preselected, and a send naming it refused `delivery.filament_source_unnamable`);
`UNIT_KINDS`' nameable kinds and numbers equal `filament-source-places.json`; a start
whose loaded source differs from the one named writes `filament_source_not_used` once;
the record keeps `print_from` across a restart of the relay.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T14.2 The connector starts from the chosen source (parallel)

**Files:** `printer.py` (`PrinterLink.start(remote_name, source)` 958-976; one function
`start_fields(source) -> dict`), `relay_client.py:276-279` (the job's `print_from`, checked
against the two forms), `run_loop.py` (`_start` 1580-1660: the one look after the gate),
`abilities.py`. Tests: `test_connector_printer.py:881-887`, `test_connector_job_flow.py`,
`tests/upstream/…:202-217`, `connector_fakes.py:678-685`.

**Rules.** `{"kind": "external"}` or none: `use_ams` false, `ams_mapping` `[0]` (the one
form that has run on the H2S). `{"kind": "ams", "unit": u, "slot": s}` with `u` 0 to 3:
`use_ams` true, `ams_mapping` `[u * 4 + s]`; `u` 128 to 135: `[u]`. Any other shape or
number is refused before the upload (`delivery.filament_source_unnamable`). The ranges
and the numbers are those of the contract's `filament-source-places.json`, which a test
here reads, as a test of the relay's `UNIT_KINDS` does.

**The one look after the gate** uses no form of its own beyond one path, and fails open.
The connector looks in its merged printer's report for the chosen unit and slot under
`ams.ams[].tray[]` (matched by their `id`s). Only when it finds that tray, and the tray
has no `tray_type`, is the file removed, nothing started, and the job acknowledged
`delivery.filament_source_empty_at_start`. When it does not find the tray (the list of
units is missing from the merge after a reconnection, the unit or slot is not listed, or
the printer reports its sources in a form the connector does not know), the slot is "not
known": the print is started, and a telemetry report `filament_source_not_seen` says
which. The connector reads no presence bits and never a material. So when the log shows
a third form and the relay's table gains it, sends go on with no change to the
connector; only this last look is then not made.

**Tests first:** the start's fields for the external spool, unit 0 slot 0, unit 1 slot 3
(`[7]`), unit 128 (`[128]`), each equal to the contract's example; a source of another
shape is refused with no upload; a slot found empty at the start: no command, the file
removed, the code; a merged printer's report with no `ams.ams` starts the print and
reports `filament_source_not_seen`; so does one that holds the sources only in a third
form (under `device`); an AMS HT unit's tray with a material starts, whatever any bit
field says; the note of a start and
the start gate are untouched (their tests pass unchanged); upstream:
`test_start_print_passes_use_ams_and_ams_mapping_through_and_sends_no_ams_mapping2`.

**Why this could not be the relay's:** the mapping is the start command's own wire form,
made by the connector's reviewed code from the relay's data; the look for a spool must be
the connector's because it is the moment before the command, when what the relay last
read may be seconds old. It is kept to one path and one question, and whatever it cannot
answer it leaves to the printer, so it never stands between the relay's tables and a
send.

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-upstream` pass; committed

### T14.3 The front server carries the choice (after T14.1)

**Files:** `front/src/penguin_front/printer.py` (`send` 176-181: `print_from` is an object
of exactly one of the two forms, or absent; an extra key, a boolean `unit` or `slot`, and
`null` are among the anything else that is `400 front.bad_request` before the relay, as
the contract says), `relay_fake.py`. Tests: `test_printer_send.py` (47), `test_printer_requests.py`.

- [ ] `test_a_malformed_print_from_never_reaches_the_relay`,
      `test_an_absent_one_reaches_it_as_none`, `test_each_new_refusal_passes_unchanged` seen
      to fail; built; `make -C front test`, `coverage` pass; committed

### T14.4 The wizard: "Print from" (after T14.3)

**Files:** `wizard/src/sending.js` (`sendView` returns the sources and the preselection;
`createSending` keeps the choice; `send()` sends it), `printer-sentences.js`
(`CLEAR_PLATE` without the filament when sources are shown), `panel/send-step.js` (a radio
group under "Print from": a colour swatch, the material, the name; "empty" for an empty
slot; the reason for one that cannot be chosen), the fakes. Tests: `sending.test.js`
(123-135, 306), `tests_browser/test_send_printer.py`, `test_keyboard.py`.

**Tests first:** the relay's preselection is drawn; with none Send is off until a choice;
a warning shows and Send stays on; an empty and an unnameable source cannot be chosen and
show the reason; the choice survives a status answer and falls back to the preselection
when its source is gone; the chosen place is in the send; with no sources the step and the
send are as today; a colour that is not six hexadecimal digits never reaches a style; a
name holding a tag is shown as its characters; after an ended print the choice stands above
the Send button.

- [ ] Tests seen to fail; built; `make -C wizard test`, `test-browser`,
      `look-pairing-send` pass; committed

### T14.5 The simulated printer draws from the named source (parallel)

`delivery/simulator/printer.py` (`_start_print` 334-348 moves `tray_now` to the slot the
start names, or `254` when it names none; scenario key `start_from_slot`: `obey` or
`ignore`), scenarios `ams_slot_empty.json`, `ams_ht_unit.json`; tests
`test_simulated_printer.py:144-146` and new ones (the slot emptied between the upload and
the start).

- [ ] `make -C delivery test-sim` passes; committed

### T14.6 Joined (after all)

`together/joined/page.py:170-171` (`send(print_from=)`), `together/tests/test_printer.py`:
`test_a_print_sent_from_a_slot_draws_from_that_slot` (the simulator's `tray_now`),
`test_a_send_naming_an_empty_slot_is_refused`,
`test_a_printer_that_ignores_the_chosen_slot_is_written_to_the_log` (the simulator's
`start_from_slot: ignore`; the line `filament_source_not_used` is in the log folder and
the print goes on); `test_browser_printer.py`: the walk chooses a source.

- [ ] `make -C together test` passes; its time goes into `together/Makefile`'s comment, and
      `RUN_LIMIT_S` is raised if the run passed 1,500 s; committed

### T14.7 Documents

`delivery/README.md`, `-details` (the start command; the abilities, now five; the codes),
`front/`, `wizard/` guides and details ("The Send step"), the contracts (the three
printer-object examples moved over PR-13's copies as they stand; nothing left under
"To be built"; `contracts/examples/to-be-built/` and `check_to_be_built.py` are removed with
their rule in `contracts/README.md`), the spec's rows "The connector's start command" and
"The printer's status and the send request" (complete).

---

## PR-15: closing

**T15.1 The walk and the checklist.** `docs/guides/session-at-the-h2s.md` becomes the
owner's short checklist of the plan's section
[Verification](../2026-12-04-printer-after-first-prints-plan.md#verification) ("Only the
owner, at the H2S"), and says that the written walk with a record command and a sheet is
superseded. `delivery/README-details.md`'s "Before trusting it at the H2S" follows.
`delivery/connector/tests/hardware_smoke.py` keeps starting a real print, with the start's
new signature and the external spool.

**T15.2 The spec's table, row by row.** Read
[What this changes](../../specs/2026-12-03-printer-after-first-prints-design.md#what-this-changes)
against `main`: each of its 25 rows is true of the code and the living documents, or the
row and what is missing are named in the pull request's description. Read each of the 14
items of [the record](../../orchestration/printer/first-setup-at-the-h2s.md) the same way.

**T15.3 The living documents agree.** For each of `delivery/`, `front/`, `wizard/`,
`slice/`, `together/`: the guide and the details say the same; the guide holds no
code-level name; "To be built" and "By phase" list nothing this plan built; the opening
paragraphs' lists of what is built name it. `docs/plans/penguin-slicer-plan.md`,
`docs/architecture.md` (the log; where the connector's code comes from), `CLAUDE.md` (the
table's rows and every gotcha this plan made untrue), `README.md`.

**T15.4 The whole, once more.** Every command of the plan's Verification section, in
random order where the suite allows it, by someone who wrote none of it; the changed checks
mutated by hand; hostile inputs tried at each new seam (the abilities header, `print_from`,
`remove`, `print_stop`, a printer message, the address in `connector.py`).
