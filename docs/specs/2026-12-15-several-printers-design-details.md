# Several printers: details for the builders

The builder's companion of [the design](2026-12-15-several-printers-design.md), sectioned like
it. Not needed to approve the design. Everything here is "To be built": when a shape below is
built, its text moves into the named contract's body, as
[Shapes not yet built](../../contracts/README.md#shapes-not-yet-built) says. A detail marked
*proposed* is the builder's to settle while building; a name or a shape that passes between
components is fixed here and in the contracts.

## Terms, in code

| Design's term | In code and contracts |
|---|---|
| printer connector | the connector, id `connector` (`d` + 16 lowercase hex, unchanged, `pairing.py`) |
| printer | the printer, id `printer` (`p` + 16 lowercase hex) |
| the printer connector record | `printer/connectors/<group>/<connector>.json` |
| the printer record | `printer/printers/<group>/<printer>.json` |
| an addition | a connection change with `add: true` whose `values` hold `serial`, `address` and `access_code`, under the printer's id; its own id `c` + 16 lowercase hex |
| printer profile | `{"printer": <Orca printer profile name>, "nozzle_flow": "standard" or "high_flow"}`, the catalog design's two fields |
| the plate's target | the page's `plates/<plate_id>.target` in the browser's storage: `{"printer": <id>}` or `{"printer_profile": {...}}` |
| model | the printer object's and the printer record's `model`: "Bambu Lab " and the relay's model name ("Bambu Lab H2S", "Bambu Lab X1 Carbon"), the profile catalog's words, or `null` |
| not connected | the printer object's `state` `offline` or `unreachable`, as built |

## Which printer a plate starts on (the wizard)

- **The rule** is one pure function of the printers list, the configuration's printer profiles
  for download, the built-in default and `lastPrinter/<group>` (the printer id of the user's
  last accepted send in that group). Steps in the design's order; "by name" compares after
  Unicode case folding; "connected" is `state` neither `offline`, `unreachable` nor
  `not_heard_from`. Tested by table. The editing design's and the catalog design's details
  call it and keep no rule of their own.
- **A stored plate** keeps `target`. A target printer removed from the group, or a printer
  profile no longer enabled, falls back by the rule at the next read.
- **Plate size** comes from the printer profile the target selects (a printer through the
  catalog's selection from `model` and `nozzle`; a printer profile for download directly). The
  selection is [the wider profile catalog](2026-12-15-wider-profile-catalog-design-details.md)'s;
  this design holds no table of its own.
- **The line of figures** names the target: the printer's `name`, or the printer profile's name
  in the catalog's on-screen form (`wizard/README.md`, phase 5 item "not built").

## The printer choice at the Send step

- **Entries.** Printers from `GET /api/printers` by name, then the configuration's printer
  profiles for download under "For download". Two or more entries: a menu; one: plain text.
- **States** map from the printer object, first match wins: `model_standing`
  `model_not_known` (greyed, "Model not known"); `model_standing` `not_in_catalog`, or the
  catalog's selection giving no offered printer profile for `model` and `nozzle` (greyed,
  "Cannot be sliced for"); `nozzle` `null` (greyed, "Nozzle not known"); `model_standing`
  `slicing_only`, or `believed` under option 2 of that design's choice (for download, "Send
  not available"); `state` `offline` or `unreachable` (Not connected); a `current` print
  (Printing); `free`. `model_standing` is
  [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)' field, which
  owns its values; the words are its and the catalog's, copied into the page's text table,
  never rebuilt. A `model_standing` of `believed` adds that design's grey line and changes
  nothing else here.
- **A filament that does not fit:** when the plate's catalog filament has no filament profile
  for the printer profile another printer selects, that printer's row is greyed for this plate
  with the catalog's "Not for this printer" and its tooltip sentence as the line; the plate's
  filament is never changed.
- **Takes the plate as it is:** the printer profile the other printer selects equals the plate
  configuration's (`printer`, `nozzle_flow`), and that printer's `for_plate.refusal` is `null`
  (nozzle and filament sources). Then the page sends the same `slice` with the other `printer`.
- **Slice for** reads the configuration again (as entering the Preview step does), writes a new
  plate configuration with the other printer profile, the profile's form for it (filled by the
  catalog's rule where none was chosen), the same parts, placements and overrides, and opens the
  Preview step.
- **Overrides out of bounds.** Before offering Slice for, each override is checked against the
  other printer profile's bounds by the page's existing reading of the table of settings, which
  `contracts/scripts/make_settings_bounds.py` holds in agreement with the slice service. Any
  refused gives **Change settings** and one line per setting, from the table's own name and
  bound.
- **Fit.** The page's own placement check against the other plate, each instance moved by the
  difference of the two centres (`new = old − old_centre + new_centre`, plate millimetres). Any
  broken rule gives Lay out for. The check is the existing one
  (`contracts/scripts/make_nesting_plates.py`); no new rule.
- **Sliced plates per printer profile.** The stored plate gains `slices`, a map from a printer
  profile's key (`<printer>|<nozzle_flow>`) to the slice id, each kept under the two-hour rule as
  any sliced plate. Choosing an entry whose printer profile has a live slice uses it.
- **Lay out for** sets the target, applies the centre move and opens the Layout step. The status
  line's added sentence and **Go back to <name>** stay until a slice is accepted for the plate;
  Go back restores the previous target and placements.
- **A failed slice** for the other printer profile: the Preview step's failure as built, with
  **Go back to <name>** restoring the previous target and its slice from `slices`.
- **The free-printer line** shows when the chosen printer's `state` is not `free` and another
  printer that takes the plate as it is has `state` `free`; the first such by name.
- **The order of lines**, one table in the page (`send-step.js`), rows in the design's order:
  refusal (`for_plate.refusal`, the other-models design's storage-card refusals), state line,
  change line, free line, that design's signed-commands warning, plate-clear line (only while
  Send is on), its grey line under Send. Each row tested present and absent, and the order
  tested with all present.
- **The plate-clear line** gains ` at "<connector name>"` when `GET /api/printers` lists more
  than one printer connector.
- **The page's line `printer_chosen`** (new `what` of `POST /api/reports/failure`): sent when a
  user picks another entry, with `from`, `to` (printer ids or `download`), `outcome`
  (`same_slice`, `slice_again`, `lay_out`, `change_settings`, `kept_slice`, `download_only`)
  and `slice`. It counts how often changing printers happens and how often the plate fits. Not
  an error.

## The printer-status icon

- **The rules,** in the design's order, in a pure function of the printers list and the user key,
  tested by table. "The user's own print" is `current.sender.you` true on a printer whose
  `current` is not `null`. The latest sent is the largest `current.sent_at`.
- **The badge** shows when any printer's `last_ending` is news by the rule as built (12 hours,
  `NEWS_WINDOW_H`, exact time, not seen). `seen_endings` is keyed by ending id, so several
  printers need no change there.
- **The screen reader's sentence:** the summary ("2 of 3 printers are free."), then one sentence
  for each printer that is not free, then the news of any ending. A word up to "99 of 99
  free" is no longer than "Not connected", which fits the narrowest panel.
- **The printer details:** rows from `GET /api/printers`; a row opens the printer details for
  that printer object, less the pairing form, Unpair and the two connection fields, with the
  second line "<model>, <nozzle> · Printer connector: <name>" in place of the serial number's
  end and the address.

## The printers' screen

The frame, the entry point and the section **Printers** are
[editing a group's configuration](2026-12-15-editing-a-groups-configuration-design-details.md)'s.
This screen reads `GET /api/printers` and writes through the routes below; it is not part of the
configuration document and does not go through the configuration's save.

- **Names.** 1 to 40 characters after trimming, none a control, format or direction character;
  unique among the group's printer connectors (for a connector) or printers (for a printer,
  counting records in state `adding`), compared after trimming and Unicode case folding. The
  relay checks against the records it holds, in one process; two relays during a deploy's
  overlap can each accept one name, and nothing repairs it (the id is the identifier).
- **The addition's fields** keep their values in the tab's memory only, never the browser's
  storage, until the result `applied` or the tab closes. A result other than `applied` ends the
  addition but leaves the fields, so Add printer again sends a new addition with the same
  values. While an addition has no result, the tab resends it (same `id`, same `printer`, the
  values) when two status answers in a row lack it or show it `forgotten`, at most once each 30
  s *proposed*, until 10 minutes after the last press.
- **Result sentences** name no value, so they read the same after a reload and for another user
  looking at the screen.
- **The words beside the fields** are the H2S's (seen: Settings, then LAN Only, Thu 2026-12-03;
  Settings, then Device, believed). [Other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)
  adds its paragraph and link.
- **History.** On a pairing, a rename, a removal of a connector or a printer, and an addition
  reaching `applied`, the relay calls the caller's history writer (below), and the front server
  writes an entry in the configuration's history: `document` `null`, `revision` `null`,
  `put_back` `null`, `lines` `[{"what": "printer" or "printer_connector", "how": "added",
  "renamed" or "removed", "name", "old_name"?, "connector_name"?}]`. Never offered for Put back;
  counted in the 100 kept. A failure to write it is the editing design's
  `configuration_history_failed` line and fails nothing.

## When things fail: error codes and results

New codes, each with its example under `contracts/examples/to-be-built/wizard-front/` and a test
that produces it on purpose; each passes `check_user_words.py`
([the error report](../../contracts/error-report.md#printer-deliverys)).

| Code | Status | On | `retryable` | Sentence (message, then remedy) |
|---|---|---|---|---|
| `delivery.connector_name_taken` | `409` | pair, rename connector | false | "Another printer connector of this group is named Shop." "Choose another name." |
| `delivery.printer_name_taken` | `409` | add, rename printer | false | "Another printer of this group is named Garage H2S." "Choose another name." |
| `delivery.name_invalid` | `422` | pair, add, renames | false | By the rule broken: "A name has 1 to 40 characters." "Type a shorter name." / "A name cannot be empty." "Type a name." / "A name cannot hold that character." "Type the name again without it." |
| `delivery.serial_invalid` | `422` | add | false | "A serial number has 8 to 32 letters and digits." "Copy it again from the printer's screen." |
| `delivery.record_changed` | `409` | renames | false | "Sam Rivera renamed Garage H2S a moment ago." / "…renamed the printer connector Shop a moment ago." "Rename it again if needed." (carries the current object) |
| `delivery.connector_unknown` | `404` | add, rename, remove connector | false | "This printer connector is no longer in this group." "Look at the list of printers again." |
| `delivery.connector_offline` | `409` | add | true | "The printer connector "Shop" is offline." "Start it, then press Add printer again." |
| `delivery.remove_while_printing` | `409` | remove printer, remove connector | true | "Garage H2S is printing." "Remove it when the print has ended." |
| `delivery.remove_lost_print` | `409` | remove, without `confirm_lost` | false | "Alex's X1C was printing when "Alex's house" went offline." "Remove it anyway, and PenguinSlicer will not learn how that print ended." |
| `delivery.too_many_printers` | `409` | add | false | "The printer connector "Shop" already serves 10 printers." "Remove one before adding another." |
| `delivery.too_many_connectors` | `409` | pair | false | "This group already has 20 printer connectors." "Remove one before pairing another." |
| `delivery.printer_not_named` | `409` | send without `printer`, several printers | false | "This group has several printers, and this page did not say which." "Reload the page to choose a printer." |
| `delivery.connector_needs_restart` | final report of a delivery job | not started at the upgrade | false | "The print did not start: the printer connector needs a restart to take PenguinSlicer's update." "Send it again once it has restarted." |

`delivery.printer_unknown` (`404`) gains the routes that name a printer (send, rename, remove).
`delivery.already_paired` and `delivery.unpair_while_printing` are retired with their routes.
`delivery.remove_lost_print` applies when every live delivery job on the printer (or connector)
has had no sync of its connector for 3,600 s *proposed*; with `confirm_lost: true` the removal
ends each such job as `given_up` (the ending as built) and goes on.

**An addition's results**, in the sync body's `connection_changes[].results.add`, then in the
page's `additions[].result`:

| Result | When | Sentence |
|---|---|---|
| `applied` | added, or this addition's printer id already held with this serial | "Garage H2S is added. Everyone in <group> can now send to it." |
| `rejected` | the printer refused the login | "The printer rejected the access code." "Check the access code on the printer's screen, then press Add printer again." |
| `address_silent` | nothing passed the serial check within 15 s and no certificate was read | "Nothing answered at that IP address within 15 seconds." "Check the IP address on the printer's screen, and that the printer is on." |
| `address_other_serial` | a certificate with another serial was read | "The printer at that IP address has another serial number." "Check the serial number and the IP address on the printer's screen." |
| `already_added` | this serial is held under another printer id | "The printer connector "Shop" already has this printer, as Garage H2S." (`existing`, that id) |
| `not_accepting` | the typed serial's certificate was read, then the status port refused or no first status came within 20 s | "The printer answered, but the printer connector could not connect to it." "Check that LAN Only Mode and Developer Mode are on." |
| `not_added` | the relay's 10 minutes ended with no result | "Garage H2S was not added." "Add it again." |

No `pending`. No other serial's characters travel (`other_serial_end` is retired). The relay
drops an addition's `values` when the connector collects it (as it does for a change,
`service.py:2806`), so "at most 10 minutes" means "until collected, at most 10 minutes".

**The outage case `connector_needs_restart`**, the tenth: the printer's connector synced without
the ability `several_printers`. "The printer connector "<name>" needs a restart to take
PenguinSlicer's update."; its one step links "How to restart the printer connector".

## Two users at once

- Records carry `revision` (an integer, from 1, one more at each write). Renames send
  `based_on`; a write whose `based_on` is not the record's is `delivery.record_changed`. Every
  write is conditional on the store's marker (`if_marker`, `if_absent`), as built.
- Additions are held per connector, at most 5 at once *proposed*; two additions are independent.
  The connector checks them one at a time, off its sync loop; the second of one serial gets
  `already_added`.
- A connection change stays one per printer, the later replacing the earlier. As built
  `_changes` is keyed by the group alone (`service.py:2938`); it becomes keyed by
  `(group, printer)`.

## Adding and removing across a restart

**The printer record's `state`:** `adding`, `added`, `removing`. The connector record's `state`:
`paired`, `removed`.

1. **`add_printer`** checks the connector is online (a sync within `online_s`, 120 s), else
   `delivery.connector_offline`. It makes the printer id and the addition id, writes the
   printer record in state `adding` (`if_absent`; `added_by`, `name`, `connector`, no value),
   and only then holds the addition with its values and answers `202 {"addition", "printer"}`.
   A refused write raises `StoreUnavailable`, which the caller answers as for every relay call
   (`_uncounted_on_store_failure`, as built), and holds nothing.
2. **A resend** carries `id` and `printer`. A relay holding a record `adding` for that printer
   and connector holds the values again under the same ids; a record `added` answers `202` with
   the addition shown `done`/`applied` and holds nothing; no record, or `removing`, answers
   `404` `delivery.printer_unknown`.
3. **The connector** checks the addition off its sync loop. On success it writes the printer
   into its settings file under the addition's `printer` id, then reports `applied`. An
   addition whose `printer` it already holds with the same serial answers `applied` at once,
   never `already_added`. It checks the typed serial against the certificate and, for a change,
   against its own settings file's serial, since the sync answer carries no serial.
4. **Completion.** A relay that sees a printer id in a sync's `printers` (the connector reports
   every printer it holds, every sync) whose record is `adding` writes it `added` (with
   `added_at`), whether or not it holds the addition. The `applied` result alone also completes
   it. The answer to that sync names the printer in `printers`.
5. **Expiry.** A record `adding` with no addition held and none reported for 600 s since the
   last press or resend becomes `removing` with `why: "not_added"`, and the page shows
   `not_added`.
6. **Removal** writes the record `removing` first, then the sync answer carries
   `forget: [<printer>]` for it; the connector forgets it (settings file and the file of the
   last connection) and its next sync no longer lists it; the relay then deletes the record. A
   record `removing` stays until that happens, however long the connector is away.
7. **The connector forgets** a printer only when `forget` names it, or on `403 {"error":
   "unpaired", "removed": true}`, when it forgets every printer and its token and shows a new
   pairing code. A bare `403 unpaired` (a relay of before, after a rollback) makes it stop and
   say so on its screen, its settings file unchanged. A printer it holds that the relay has no
   record of is kept and logged (`printer_unknown_to_relay`), never forgotten.
8. **Removing a connector** writes its record `removed` (pairing fields cleared, kept 90 days
   *proposed*), its printers' records `removing`, and answers its token with `403 unpaired,
   removed: true`. After the 90 days the record is deleted; the connector then meets a bare
   `403`.

**Tests** (printer delivery's fast suite, `delivery/tests/`, the real connector run loop and
the relay on one fake clock, the store in memory shared between relays): for an addition, a
new relay replaces the old (a) before collection, (b) after collection and before the result,
(c) after `applied` and before the next answer, each with the tab's resend arriving before and
after the connector's next sync; the store refusing the `adding` write; expiry with the tab
closed; for a removal, a new relay before the connector's next contact; the upgrade with the
first write refused; an answer without `forget` naming a held printer; a bare `403`. Each ends
with the printer in both the records (`added`) and the settings file, or in neither, and the
page's addition showing the true result. A connector test: a print stop for printer A answered
while printer B's addition is being checked.

## The printer connector's own computer

- `run` with no token makes a pairing code and offers it every six seconds, then runs once
  paired. `pair` forgets the pairing and shows a new code (`--fresh` is removed). `status` runs
  the connection check for each printer in turn. The prompts for the printer (`_choose_printer`,
  `printer serial: `, `printer LAN access code: `, `printer IP address: `) and the 5 s discovery
  at `pair` are removed. `--printer-ports` moves to the addition: the simulated printer's ports
  travel as `address` `host:port,port` *proposed*, accepted only from a front server that is not
  hosted.
- **Its name** comes in the answer that gives the token and in each sync answer's `connector_name`,
  for its screen.
- **The settings file** (`config.toml`): top level `backend_url`, `connector_id`, `token`,
  `former_token`; one `[[printers]]` table each: `printer` (the id), `name` (the group's, from
  the sync answer), `printer_ip`, `printer_serial`, `access_code`, `printer_model`,
  `printer_found_by`, `printer_found_at`, `printer_mqtt_port`, `printer_ftps_port`. Written
  whole, mode 600. The file of the last connection becomes one per printer, by printer id.
- **A home of before** (flat `printer_*` fields) is read as one `[[printers]]` entry with
  `printer` empty, written in the new form at the first write; its id comes from `assign`.
- **One run loop for each printer**: `PrinterLink`, `Looking` (probe, search, following) and the
  printer messages' filter are per printer; the sync, the held wait and telemetry are one for the
  connector. The search looks for each printer's serial in turn on one pass of the network.
- **The model.** The connector reports `printer.model` as the relay's model name: the printer's
  answer to the model question, else the serial's first three characters looked up in the table
  the sync answer gives (`model_marks`, from the relay's one table in `printer_reading.py`). It
  never sends any part of the serial.

## What is kept where

**The printer connector record**, `format` 1: `group`, `connector`, `name`, `state`, `revision`,
`paired_by` `{user_key, name}`, `paired_at`, `code_hash`, `token_collected_at`, `token_key`,
`silent_since`, `connector_os`, `upgraded_printer` (the printer id of the upgrade, or `null`).
The token's claims stay `{connector, group, paired}`.

**The printer record**, `format` 1: `group`, `printer`, `connector`, `name`, `state`, `why`,
`revision`, `added_by` `{user_key, name}`, `added_at`, `model`, `nozzle` `{diameter_mm, flow}` or
null (written when it differs), and the fields that move from the paired-printer record
unchanged in meaning: `last_ending`, `print_stop`, `printer_lost_at`, `printer_lost_at_least`,
`address_entered` (who and when, never the address). No serial, address or access code in any
record.

**A delivery job's record** gains `printer`. Paths unchanged.

**The relay's memory** keys by `(group, printer)` what it keys by `(group, connector)` as built:
`_cases`, the printer notice, the job slot, the watch, the snapshot, `_changes` and
`_endings_due`. It keeps by `(group, connector)`: `_heard`, `_holds`, abilities, telemetry's
verified key. `_live(group)` becomes `_live(group, printer)`. The snapshot keeps no
`serial_mark` and no `address`; the outage keeps no `computer.address_now`/`address_then` and no
`other_serial_end`; `followed` keeps `age_s` only. An addition's or change's `values` stay until
collected.

**The printer object** loses `serial_end` and `address`, and the address parts of `followed`,
`outage.computer` and `connection_change`; the wizard's troubleshooting sentences that showed
them are reworded without a value, each passing `check_user_words.py`. `address_source` stays.

**The front server's log** withholds every field named `access_code` or `serial`, at any depth,
but a result word (`relaying.RESULT_WORDS` gains `already_added`, `not_accepting`, `not_added`),
and writes no part of an addition's `values`. Relay lines name `printer` beside `group` and
`connector`. The telemetry lines (`printer_messages`, the connector's events with addresses,
`printer_connecting` among them) are written to the log bucket as the connector sends them,
less the access code: they are the stated exception.

**The day's ceiling** on printer messages (`printer_messages` bytes a day) counts per
`(group, printer)` in place of per connector, at the same figure.

## New entities and identifiers (form and grammar)

- **Printer id** `p` + 16 lowercase hex, 64 random bits from the operating system's generator,
  made by the relay at `add_printer` and written in the `adding` record before the addition is
  held. The printer of the upgrade keeps the id of the rule as built (SHA-256 of `group connector
  paired_at`, first 16 hex), written into its record and the connector record's
  `upgraded_printer`. No rule derives an id afterwards; the record is the source.
- **Printer connector id** unchanged. **Addition id** `c` + 16 hex.
- **Record paths** as above. The paired-printer record (`printer/paired/<group>.json`) is retired.

## The moment this ships (the one release)

- **One ability,** `several_printers`, stands for the whole release: this design's sync shapes,
  [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)' merged reports,
  start command and `printer_family`, and the printer's id on the connector's reports, which
  [Sentry](2026-12-15-sentry-design-details.md)'s routing reads (Sentry's design changes
  nothing in the connector). A connector without it gets none of these.
- **At `start()` and `take_up()`**, for each `printer/paired/<group>.json` with no connector
  record for its connector, the relay writes (`if_absent`) the connector record (name
  "<paired_by.name>'s <system> computer", or "<paired_by.name>'s computer" when the system is
  not known; the pairing fields copied) and the printer record (state `added`, the id by the
  rule as built, `name` "Bambu Lab <model>" or "Bambu Lab printer", `model`, the moved fields),
  and writes `printer` into each delivery job record of that group. A refused write is tried
  again at each tick until it succeeds. Lines `printer_record_upgraded`.
- **At the end of the overlap** (`RelaySettings.overlap_s`), the relay copies the moved fields
  again from the paired-printer record when it changed since the first copy (a last ending, a
  print stop, a time of loss written by the previous front server), then removes the
  paired-printer record. A delivery job record still without `printer` is read as the
  connector record's `upgraded_printer`.
- **A connector without `several_printers`:** the relay answers its sync `200` with no job and
  no change, keeps nothing of its snapshot, gives its printer the case `connector_needs_restart`,
  and ends each live delivery job of that printer not yet started at the printer with the
  final report `delivery.connector_needs_restart`. A job whose print is going stays live; the
  restarted connector's watch finds the print by its file name carrying the job's id
  (`watching.job`), as after any restart.
- **The connector at its first start with the new code** sends its legacy printer with
  `printer` `null`; the relay answers `assign` `{"printer": <upgraded_printer>}` and the
  connector writes it. With no record yet the relay sends no `assign` and the connector keeps
  the printer.
- **Pages of before** keep `GET /api/printer` (below), retired by the plan's backlog entry once
  the log shows no request to it for 7 days, counted by the log's report of routes *proposed*.
- **A rollback** to a front server of before: it finds no paired-printer record and answers the
  connector `403 unpaired` without `removed`, so the connector stops with its file kept.

## Contract changes

### `contracts/connector-relay.md`, To be built

- **Ability** `several_printers`, listed by both halves.
- **Pair offer**: `printer_name` and `printer_model` retired.
- **Sync body**: top level `boot`, `os`, `hold`, `connection_changes` (a list of
  `{"id", "printer", "results", "existing"}`), and `printers`, a list of at most 10, each the
  snapshot as built with `printer` (the id, or `null` for a legacy printer) and the per-printer
  keys as built: `state`, `waiting_for`…, `file`, `job_name`, `stage_*`, `percent`,
  `remaining_min`, `layer`, `layers`, `error`, `whole`, `printer` `{model, found_by,
  found_age_s}`, `report_age_s`, `job_progress`, `printer_report`, `printer_report_cut`,
  `watching`, `print_stops_sent`, `print_stop_answers`, `removed`, `outage` (without addresses
  or serial characters), `followed` (`age_s` only). The printer's `name`, `serial`,
  `serial_mark` and `address` keys are retired.
- **Body size** on the sync: 65,536 bytes plus 53,248 for each printer beyond the first, at most
  544,768 (ten printers); refused `413` above. Under the front server's bound (7,864,321).
- **Sync answer**: `jobs` and `print_stops` (lists, each item gains `printer`), `remove` (a list
  of `{"printer", "file"}`), `connection_changes` (a list of `{"id", "printer", "add",
  "values"}`; an addition's `values` hold `serial`, `address`, `access_code`), `printers`
  (`[{"printer", "name"}]`, names for the screen only, never read as a list to forget by),
  `forget` (a list of printer ids), `assign` (once, for a legacy printer), `connector_name`,
  `model_marks`. `holds`, `stopping`, `printer_messages`, `printer_messages_filter`, `token`
  unchanged. A held sync is answered at once for a job, a print stop, a change, an addition, a
  rename or a removal of any of its printers.
- **`403`** gains `removed: true` for a removed connector.
- **Telemetry**: each `printer_messages` entry and each printer event (`printer_probe`,
  `printer_certificate`, `printer_connecting`, `printer_followed`, `printer_follow_refused`,
  `connection_change`) gains `printer`. The connector replaces each printer's access code in
  everything it passes on; serials and addresses stay in telemetry (the log bucket's exception).
- **Start gate and acknowledgement** unchanged: job ids are unique across printers.

### `contracts/relay-caller.md`, To be built

| Call | For | Answers |
|---|---|---|
| `printers(asker, plate=None)` | `GET /api/printers` | `200` `{"printers", "connectors", "additions"}`; each printer's `for_plate` given when `plate` is; `429` |
| `printer(asker, plate=None)` | `GET /api/printer` (pages of before) | as built, for the group's first printer by name, or `no_printer` |
| `pair_connector(asker, code, name)` | `POST /api/printer/connectors` | `201` `{"connector"}`; `404` `delivery.pairing_code_unknown`; `409` name taken, too many; `422` name; `429` |
| `rename_connector(asker, connector, name, based_on)` | `PATCH /api/printer/connectors/<id>` | `200`; `404`; `409` taken, changed; `422`; `429` |
| `remove_connector(asker, connector, confirm_lost=False)` | `DELETE /api/printer/connectors/<id>` | `200`; `409` `remove_while_printing`, `remove_lost_print`; `429`. Unknown is `200` |
| `add_printer(asker, connector, name, values, addition=None, printer=None)` | `POST /api/printer/printers` | `202` `{"addition", "printer"}`; `404` connector, printer; `409` taken, too many, `connector_offline`; `422` name, serial, access code, address; `429`; `StoreUnavailable` as every call |
| `rename_printer(asker, printer, name, based_on)` | `PATCH /api/printer/printers/<id>` | as `rename_connector` |
| `remove_printer(asker, printer, confirm_lost=False)` | `DELETE /api/printer/printers/<id>` | as `remove_connector` |
| `send(asker, sliced_file, print_from=None, printer=None)` | `POST /api/printer/deliveries` | as built, plus `404` `delivery.printer_unknown` and `409` `delivery.printer_not_named` before `delivery.not_paired` |
| `mine(asker)` | `GET /api/printer/mine` | gains `lives`, every live delivery job of the user; `live` stays, the latest sent |

The relay takes a `history` callable at construction *proposed* (`history(group, user, lines)`),
called as above. `pair`, `unpair` retire with their routes. `connection_change` names a printer
id. `previous_key_connectors` reads the connector records and gives `name`. The user's 10 a
minute of changes counts pairings with a right code, renames, removals and additions; wrong
pairing codes keep their own 10.

### `contracts/wizard-front-server.md`, To be built

- **`GET /api/printers`** (`?slice=` as `GET /api/printer` has it): `{"printers": [...],
  "connectors": [...], "additions": [...]}`. A printer is the printer object as built less the
  fields named above, plus `printer_connector` `{"id", "name"}`, `model`, `nozzle`, `revision`;
  its `name` is the group's. A connector: `id`, `name`, `revision`, `state` (`online`,
  `offline`, `not_heard_from`, `pairing`), `silent_for_s`, `silent_at_least`, `connector_os`,
  `paired` `{by, at}`, `connector` (`code_of`, `build_time`, `outdated`). An addition: `id`,
  `printer`, `connector`, `name`, `state`, `result`, `existing`, `by`, `asked_at`; never a value.
- **The six writes**, each with the mark, the group and the rules of every printer request.
  `POST /api/printer/printers` body: `connector`, `name`, `values` (exactly `serial`, `address`,
  `access_code`, each a string of at most 256 characters, trimmed by the page), and with a
  resend `id` and `printer`. Removals take `confirm_lost` (boolean). Any other shape is `400`
  `front.bad_request`, never reaching the relay.
- **`POST /api/printer/deliveries`** gains `printer`; left out, the group's printer when it has
  exactly one.
- **`GET /api/printer`** kept for pages of before until its retirement; `POST` and `DELETE
  /api/printer/pairing` answer `404` `front.no_such_request`.
- **The page's lines**: `printer_case_shown` gains `printer`; `printer_chosen` is new.
- **Examples**: every printer object example loses and gains the fields above; new examples for
  the list, each write, each refusal and each addition result, under
  `contracts/examples/to-be-built/wizard-front/`, held by `check_to_be_built.py`.

## Old and new pages, front servers and connectors

| Pairing | What a user sees |
|---|---|
| A page of before, a front server of now | `GET /api/printer` gives the first printer by name; a send without `printer` goes to the only printer or is `delivery.printer_not_named`; the pairing form gets `404` until the page reloads |
| A page of now, a front server of before | `GET /api/printers` is `404`: the page reads `GET /api/printer` as one printer, shows no menu, and the printers' screen reads "PenguinSlicer is being updated. Open this screen again in a minute." until an answer of now |
| Two front servers during a deploy | The page keeps the last printers list until two answers in a row lack it; records are read from the store before either relay says a printer is unknown |
| A connector of before, a relay of now | The case `connector_needs_restart`; jobs not started end |
| A connector of now, a relay of before (rollback) | Bare `403 unpaired`: the connector stops, its file kept |

## Figures and limits

| Figure | Value | Where |
|---|---|---|
| Printer connectors in a group | 20 *proposed* | relay setting |
| Printers on a printer connector | 10 (bounds the sync body) | relay setting and contract |
| Additions held for a connector | 5 *proposed* | relay setting |
| An addition held in memory, and an `adding` record's life | 600 s, `RelaySettings.connection_change_hold_s` | unchanged setting |
| A removed connector's record | 90 days *proposed* | relay setting |
| Remove of a printer whose connector went quiet during its job | after 3,600 s of no sync *proposed* | relay setting |
| Serial check at an addition | 15 s; first status document 20 s | connector settings, hidden from `--help` |
| Serial number accepted | 8 to 32 ASCII letters and digits (the H2S's is 15, believed of every model) | relay |
| Names | 1 to 40 characters | relay |
| Printer messages a day | the built figure (1 GB), per printer | relay setting |

## Tests, at the lowest level that shows each

- **Relay** (printer delivery's fast suite, fake clock, store in memory, log as a list): the
  records and their conditional writes and states; the upgrade from each shape of paired-printer
  record (with and without `last_ending`, `print_stop`, `printer_serial`), the copy again at
  the end of the overlap, delivery records gaining `printer`; jobs not started ended at the
  upgrade; two delivery jobs on two printers of one connector, and of two connectors; the send's
  refusals in order; removals refused while a job is live, and `remove_lost_print`; renames and
  `based_on`; names taken, counting `adding` records; each addition result and relay state;
  the held sync answered for each new cause; `forget` and `assign`; the history callable's
  calls; the day's ceiling per printer; no record, answer or relay line holding a serial
  number, address or access code the test made up, outside the telemetry lines.
- **Connector** (fake printers, fake relay): a home of before read and written anew; an
  addition against a fake printer for each result; a repeated addition id answered `applied`;
  `already_added`; forgetting only on `forget` and on `403 removed`; a bare `403` keeping the
  file; an answer leaving a printer out changing nothing; one link and one `Looking` per
  printer; the search for two serials on one pass; the model from `model_marks`; no serial
  characters in any sync body; the check off the sync loop.
- **Both halves together**: the restart cases listed under
  [Adding and removing across a restart](#adding-and-removing-across-a-restart); two printers
  printing at once; a removal reaching an offline connector at its return.
- **Front server**: the routes' shapes and `400`s without calling the relay; the history entry
  written on each call; no line holding a part of `values` (a made-up serial and access code
  searched in the log folder everywhere but the telemetry lines, where only the access code is
  searched); `GET /api/printer` kept.
- **Wizard** (Node): the rule of the plate's target as a table; the icon's rules as a table; the
  states' table; the menu's entries and each outcome of a change; overrides out of bounds; the
  fit check with the centre move; `slices` and the way back; the order of lines; the addition's
  tab memory and its resend; each sentence passing `check_user_words.py`; the old and new
  pairings above against the fake front servers.
- **Joined** (`together/`): one test changed, not added. `tests/test_browser_printer.py` pairs
  through the printers' screen and adds a second simulated printer from the page, then sends to
  the second while the first prints. What it shows that no faster test can: the real page,
  front server, relay and connector agree on which printer a send goes to across real
  processes, and a serial number typed in Chromium reaches the connector's settings file and no
  state bucket record or front server line, while the access code is in no file of the log
  folder and not on the connector's screen. `tests/test_browser_printer_unreachable.py` keeps
  its connection change, now from the printers' screen.

## Fakes and what each must do

- **The simulated printer** runs one process per printer, each with its own serial (beginning
  like an H2S's), ports and access code; it answers the certificate with its serial, refuses a
  wrong login, answers the model question and sends its first status. Two run side by side in
  the joined test. Marked believed: the model answer, the serial's form for other models.
- **The relay's fake for the wizard** (`wizard/tests/fakes/printer-cases.json` and the fake front
  servers): cases of one, two and three printers, one not connected, one of each state of the
  table, printer profiles for download, additions in each state and result. Every printer
  object field in every example.
- **The fake printer in the connector's suite** gains a list of printers, each with serial,
  address and access code.

## The three lists the design process asks for

### 1. Principles touched

| Principle | Where stated | Conforms or amends |
|---|---|---|
| Deploys: a deploy at any moment interrupts no user | plan, standing requirements | Conforms for pages (records written first, resends, the overlap, `GET /api/printer` kept). For the one printer connector the owner's direction replaces old and new together by a restart; a send not yet started at that moment ends with a stated sentence |
| Old and new together | architecture, "Old and new versions together"; `connector-relay.md` | Amended for the connector at this release only, on the owner's word; pages unchanged |
| Retrying | plan | Conforms: the tab's resend uses the one retry policy's figures; no new policy |
| Errors | plan | Conforms: every new refusal an error report with a test |
| Words | plan | Conforms: no "team", "student", "mentor" in any new sentence |
| The printer's access code stays out of the buckets and the log | architecture, Security, "Printers" | Conforms; the serial number and the IP address leave the state bucket, the records and the relay's memory, and stay in the log bucket's telemetry by the owner's word |
| Nothing read from the state bucket can start a print | architecture, Security | Conforms: no record holds a token or a secret |
| Sending needs a sign-in to the group | architecture, Security | Amended in wording: "a printer record of the group naming the connector" for "a paired-printer record" |
| Inside a group there is no further limit | architecture, Security | Conforms; the owner's choice could add a mark against slips only |

### 2. Which adversary each mechanism defends against

| Mechanism | Adversary | Kept |
|---|---|---|
| The serial check before the access code goes (now at an addition too) | A device on the printer's network posing as the printer to collect its access code | Yes |
| Serial, address and access code out of the state bucket and the relay's memory | Whoever reads the state bucket or the relay's memory (a leaked credential, the Railway project's members). A reader of the log bucket still gets serial numbers and addresses beside printer ids, by the owner's choice to keep evidence for calibration runs | Yes, the owner's direction |
| The connector forgets every printer on `403 removed` and a removed printer on `forget` | A former group whose printer connector stays on a computer it no longer controls | Yes |
| Records written before the connector acts; forgetting only on an explicit word | No adversary: restarts and deploys | Yes, correctness |
| Conditional writes and `revision` | No adversary: two honest users at once | Yes, correctness |
| Names unique in a group | No adversary: a user choosing between two "Shop H2S" | Yes, usability |
| Limits of 20 connectors, 10 printers, 5 additions | A runaway page or script inside a group; the sync body's bound | Yes, cheap |
| A limit on who may send to which printer | A user of the same group | Not built; the owner's choice offers a mark against slips only |

### 3. Load-bearing assumptions about outside systems

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| A Bambu Lab printer's certificate names its serial number | The H2S, Sat 2026-12-05 (`printer_certificate` lines) | Seen on the H2S; believed for other models | An addition is refused `address_other_serial` or `address_silent`; the other-models design owns the fix |
| The serial number, IP address and access code are on the printer's screen | The H2S's setup, Thu 2026-12-03 | Seen on the H2S (LAN Only), believed for Device | The words beside the fields are wrong for that model |
| The printer answers the model question | The 2026-12-07 design | Believed | The connector falls back to `model_marks`; failing both, `model` is `null`, and the printer reads Model not known and cannot be chosen |
| The printer reports its nozzle in its status | The H2S's report, `device.nozzle.info` | Seen on the H2S | `nozzle` stays `null`; the printer is greyed |
| One printer accepts several logins on its status port | Not tested | Believed | Two printer connectors on one printer fight; a stated risk |
| A printer refuses a second print command while one is going | Not tested | Believed | Two printer connectors serving one printer could start a print over a running one; a stated risk |
| Orca slices the same plate configuration for another printer profile with the placements moved | The slice service's checks | Seen for the H2S's four profiles only | The slice service refuses with its sentence; the Preview step shows it with Go back |
| Railway keeps the relay's memory between requests of one process | The connection change as built | Seen | Unchanged risk; the records written first cover a restart |

## Differences from the code as built

- `delivery/connector`: `config.py` (one printer to a list), `__main__.py` (`pair` prompts and
  `--fresh`, discovery at `pair`, `run` pairing when unpaired, `status` per printer, `403`
  handling), `looking.py` and `observe.py` (per printer), `last_connection.py` (per printer),
  the run loop (several links, additions off the sync loop), telemetry (`printer`), the model
  from `model_marks`, no `serial_mark` or address in the sync body.
- `delivery/relay`: `service.py` (keys, `_live`, records and states, pairing, send, calls, the
  upgrade, `forget`, `assign`), `telemetry.py`, `outage.py` (address and serial fields dropped
  from what is kept), `printer_reading.py` and `faults.py` (keyed by model in place of the
  serial's first three characters), the day's ceiling per printer, the store's paths; tests
  `test_relay_one_group_per_connector.py` and `test_relay_two_groups.py` rewritten.
- `front/`: the routes in `printer.py`, the log's withheld names, the history entries, the
  guide pages.
- `wizard/`: `state.js` (`printerStatus` to a list), `printer.js`, `panel/printer-icon.js`,
  `pairing.js` and `connection-change.js` (moved to the printers' screen), `sending.js`,
  `printing.js`, `panel/send-step.js`, `storage.js` (`target`, `slices`, `lastPrinter`), the
  Layout step's line of figures, the troubleshooting sentences without addresses.
- Contracts: the three above, their examples, `check_to_be_built.py`'s rules for the new examples.
- The plan's Known future work gains the entry retiring `GET /api/printer`.
- Documents (the narrative sweep): `delivery/README.md` ("A group has one printer", pairing,
  the table of what the connector keeps), `wizard/README.md` (the printer-status icon, the
  printer details, Pairing a printer, the Send step, the troubleshooting sentences),
  `front/README.md`, `docs/architecture.md` (Printers, Security), the plan's terms (group, "one
  printer") and its three backlog entries, `docs/guides/how-to-pair-a-printer.md`,
  `docs/guides/printer-connector.md`, `docs/guides/session-at-the-h2s.md`, `CLAUDE.md`'s
  component table and gotchas.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/several-printers-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
