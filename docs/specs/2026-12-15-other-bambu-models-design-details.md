# Sending to other Bambu Lab models: details for the builders

The builders' companion to [the design](2026-12-15-other-bambu-models-design.md), sectioned
like it. It holds the code-level names, the contract changes (all "To be built"), the
figures, the error codes, the tests and the fakes, the three lists the design process asks
for, and every source read with its date and mark. A name marked *proposed* is the
builder's to settle; a shape that passes between components is fixed here and goes into its
contract under "To be built".

Marks: **seen** (at the H2S, with where), **src** (read in Orca's source, file and version
named; believed for the printer), **post** (Bambu Lab's own blog; believed), **guide**
(a third-party guide; believed), **claim** (a community library or report; believed).

## Sources read, with dates

Read on Tue 2026-12-15, Pacific time, unless another date or a repository record is named.

| Address | What it gave | Mark |
|---|---|---|
| https://blog.bambulab.com/updates-and-third-party-integration-with-bambu-connect | Post dated Mon 2025-01-20: Developer Mode, "for the X1, P1, A1, and A1 Mini", leaves "the MQTT channel, live stream, and FTP open", "must be manually enabled on the printer"; Bambu Lab "will not be able to provide customer support for this mode". The X1E is not named | post |
| https://blog.bambulab.com/firmware-update-introducing-new-authorization-control-system-2 | Post dated Thu 2025-01-16, updated Fri 2025-01-17 and Mon 2025-01-20: authorization first for X1 firmware 01.08.03.00 and later, P and A series later; LAN mode is "a working mode ... the printer does not connect to the cloud service"; starting a print over LAN needs authorization outside Developer Mode | post |
| https://help.simplyprint.io/en/article/bambu-lab-lan-only-mode-and-developer-mode-how-to-enable-xa0hch/ | Page "Updated on: 25/05/2026": Developer Mode from X1 01.08.03.00, A1 01.05.00.00, P1 01.08.02.00, H2D 01.01.00.01; "P2 series: shipped with Developer Mode from the start"; access code places by family; Bambu Handy stops working; a USB stick or microSD card is needed for file transfers | guide |
| https://wiki.bambulab.com/en/knowledge-sharing/enable-developer-mode | HTTP 402 to the automated fetch: not read. A search summary said Developer Mode appears once LAN Only Mode is on, under Settings, WLAN | not read |
| https://wiki.bambulab.com/en/software/third-party-integration | HTTP 402: not read | not read |
| `api.github.com/repos/OrcaSlicer/OrcaSlicer/contents/resources/hms?ref=v2.4.2` | Orca 2.4.2 ships fault tables for the prefixes 093, 094, 22E and 239 only | src |
| `api.github.com/repos/OrcaSlicer/OrcaSlicer/contents/resources/hms?ref=v2.5.3`, read Wed 2026-12-16 | Files `hms_<language>_<prefix>.json` and `hms_action_<prefix>.json` for 093, 094, 20P, 22E, 239, 26A, 31B; no licence or README file in the part of the listing read (the listing's last 4,380 characters were not read) | src |
| `raw.githubusercontent.com/OrcaSlicer/OrcaSlicer/v2.5.3/README.md`, read Wed 2026-12-16 | "OrcaSlicer is licensed under the GNU Affero General Public License, version 3."; nothing on the licence of profiles or resources; the networking plugin "is based on non-free libraries from BambuLab" | src |
| `.../contents/resources/printers?ref=v2.4.2` and `raw.githubusercontent.com/OrcaSlicer/OrcaSlicer/v2.4.2/resources/printers/<id>.json` for BL-P001, C11, C12, C13, N1, N2S, N6, N7, O1D, O1E, O1S | Per model: `display_name`, `ftp_folder` (`sdcard/` for C11, C12, N1, N2S; absent for the others), `support_print_without_sd` (false for C11, C12, N1, N2S; true for the others), `use_ams_type` (`f1`, the AMS Lite, for N1 and N2S), `printer_series`. The X1's own file (`BL-P002`) was not read: the X1 row rests on the X1 Carbon's | src |
| `.../v2.4.2/src/slic3r/GUI/Jobs/PrintJob.cpp` | Orca's LAN print hands the folder, the TLS flags and the address to the networking plugin; the start command itself is the plugin's | src |
| `.../v2.4.2/src/slic3r/GUI/DeviceManager.cpp` | `push_status` with `msg` 0 resets the held report, `msg` 1 is merged (`diff2all`, not read), and a failed merge asks for `pushall`; no `msg` is whole "at LAN mode". The card's state is `home_flag` bits 8 and 9, or `aux` bits 12 and 13 when `aux` is sent | src |
| `raw.githubusercontent.com/OrcaSlicer/OrcaSlicer/v2.4.2/src/slic3r/GUI/DeviceCore/DevStorage.h`, read Wed 2026-12-16 | `enum SdcardState`: `NO_SDCARD = 0`, `HAS_SDCARD_NORMAL = 1`, `HAS_SDCARD_ABNORMAL = 2`, `HAS_SDCARD_READONLY = 3` | src |
| `.../v2.4.2/src/slic3r/GUI/HMS.cpp` | Local tables for `{"094", "239", "093", "22E"}`; other prefixes are downloaded from Bambu Lab's host, only with Bambu Lab's networking plugin installed | src |
| `delivery/.venv/.../bambulabs_api/mqtt_client.py` 2.6.6, `start_print_3mf` | The library's start sends `url` `ftp:///<file>`, `bed_type` `textured_plate`, `sequence_id` `10000000` for every model; the upload stores at the file store's root | src |
| ha-bambulab `pybambu/const.py` and `models.py`, main (read by the review of Wed 2026-12-16) | Signing read from `fun` bit `0x20000000`, else `flag3` bit `0x10` when `fun` is empty; the card as two bits (present `0x100`, abnormal `0x200`); "Do not know if the X1E requires this"; no `file:///sdcard/` address in the three files read | claim |
| A web search of Wed 2026-12-16 (pages not opened) | A decoder on Bambu Lab's forum gives serial prefix 22E for the P2S and 239 for the H2D Pro; Bambu Lab's wiki on finding the serial number gives 239 for the H2D Pro; community posts show a refused start answered with `result` failed, `reason` "mqtt message verify failed"; posts disagree on the X1's start address | claim, summary only |
| A web search of Wed 2026-12-16, "Bambu Lab P2S Developer Mode LAN only mode MQTT print start" (summaries only) | SimplyPrint's P2S setup guide and help page repeat "shipped with Developer Mode from the start"; no source on the P2S's reports or start | guide, summary only |
| [docs/research/2026-12-05-bambu-printer-messages.md](../research/2026-12-05-bambu-printer-messages.md) (Sat 2026-12-05) | Its table "What differs by model", with its marks: deltas on the P1 and A1, idle 255, signing thresholds, the library's `pushall` after 60 s without data | as marked there |
| [h2s-messages.md](../orchestration/printer/h2s-messages.md) | Every H2S row marked seen | seen |

## Which models, and the family table

One table in the relay, *proposed* `delivery/relay/penguin_delivery_relay/model_families.py`,
`MODEL_FAMILIES`, keyed by family. Each row lists its models, each model with its own
`standing` and the mark and firmware of that standing, and the family's facts, each with its
own mark. A calibration run on one model corrects the family's facts and changes only that
model's `standing`.

| Field | X1 | P1 | A1 | P2S | H2 |
|---|---|---|---|---|---|
| models and `standing` | X1 Carbon, X1, X1E: `believed` | P1P, P1S: `believed` | A1, A1 mini: `believed` | P2S: `slicing_only` | H2S: `seen` (Sat 2026-12-05) |
| `reports` | whole (claim, OpenBambuAPI) | changes (claim) | changes (claim) | not known | whole (seen) |
| `idle_stage` | -1 (claim) | 255 (claim) | 255 (claim) | not known | -1 (seen) |
| `needs_storage_card` | false (src) | true (src) | true (src) | false (src) | false (seen) |
| `start_address` | `store`, weakly believed: Orca's profile has no `ftp_folder` (src); posts disagree (claim) | `sdcard` (claim, research note) | `sdcard` (claim) | not known | `store` (seen) |
| `upload_folder` | root (src, no `ftp_folder`) | `sdcard/` (src) | `sdcard/` (src) | not known | root (seen) |
| `whole_report_every_s` | 3 (src, Orca's least gap) | 300 (claim, OpenBambuAPI's rule for a P1P) | 300 (claim) | 300 (none: the safe figure) | 3 |
| `screen_place` | "Settings, then LAN Mode" (guide) | "Settings, then WLAN" (guide) | "Settings, then WLAN, then LAN-only Mode" (guide) | "Settings, then LAN Mode" (guide) | "Settings, then LAN Only" (seen) |
| `fault_prefixes` | none (src) | none (src) | none (src) | 22E (claim, not opened) | 093 (believed in the code; every H2S fault read so far found there) |
| answers the model question (`get_version`, `product_name`) | claim (OpenBambuAPI; ha-bambulab) | claim | claim | not known | seen once on the H2S (Sun 2026-12-13, the hosted log: module `ota`, `product_name` "Bambu Lab H2S") |

The three models with two nozzles have no family row: *proposed* `TWO_NOZZLE_MODELS` lists
them ("Bambu Lab H2D", "Bambu Lab H2D Pro", "Bambu Lab X2D") with the standing `two_nozzles`,
and the relay neither reads their reports for a send nor sends to them. Their family's facts
are the work of the backlog entry
[one nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer).

`idle_stage` and `reports` are documentation: `printer_reading.NO_STAGE` reads -1 and 255 as
no stage for every model, and the merge handles both forms. Orca's `support_ssl_for_mqtt` is
not used. The X1 sends to the file store's root as today's library does for every model; a
refused start says so at once.

`model_standing(model_name)` (*proposed*) gives the model's `standing` for a listed model;
`two_nozzles` for a model of `TWO_NOZZLE_MODELS`; `not_in_catalog` for a model `MODEL_IDS`
names but no family lists (H2C, A2L) and for a name no table lists; `model_not_known` when no
model is known or the answer and the prefix disagree.

**The model's identity** (`printer_reading.model_name`): the printer's answer to the model
question (`product_name`; seen once on the H2S, Sun 2026-12-13, the hosted log; claim for every
other model) first; `SERIAL_PREFIXES` only with no answer. Both known
and different: none, and the line `printer_model_disagrees` (`group`, `connector`,
`printer`, `answer`, `prefix_model`; never the serial). A name no table lists: the line
`printer_model_unlisted` with the name, cut to 40 printable characters. `SERIAL_PREFIXES`
gains no row until the pages naming 22E and 239 are read.

## What a user sees: contracts

### The printer object (`contracts/wizard-front-server.md`, To be built)

On every printer the object lists (the list the design for several printers makes), in every
`contracts/examples/wizard-front/printer-*.json` and every body of
`wizard/tests/fakes/printer-cases.json`:

| Field | Type | Meaning |
|---|---|---|
| `model_standing` | string | `seen`, `believed`, `slicing_only`, `two_nozzles`, `not_in_catalog` (`not_in_catalog` is the standing the design calls outside the profile catalog) or `model_not_known`. Worked out by `model_standing` from the printer record's `model` at every answer, so a restart of the front server changes nothing and the field is never `null`; a record with no `model` reads `model_not_known`. The page's `supported` ([several printers' details](2026-12-15-several-printers-design-details.md#the-printer-choice-at-the-send-step)) leaves a printer whose standing is `slicing_only`, `two_nozzles`, `not_in_catalog` or `model_not_known` out of every main screen. Tested: a new relay's first answer gives each printer its standing before any sync |
| `printer_warnings` | list | Warnings about the printer, not a source: `{"code", "message"}`; today only `delivery.signed_commands_possible`. A page of before ignores the field |

`for_plate.warnings` is unchanged: every entry names a place, so the previous page's
`isWarning` (`wizard/src/printer-model.js`) still reads the verdict. The model's name for the
sentences is in the form the design for several printers fixes. With `slicing_only`,
`two_nozzles`, `not_in_catalog` or `model_not_known`, `for_plate.send_allowed` is false and
`for_plate.refusal` is the error report below, so a send from a page that still lists the
printer is refused.

### Error codes (`delivery/README-details.md`)

Each is produced on purpose by a test, and its sentences pass
`contracts/scripts/check_user_words.py`.

| Code | Status | When | Sentence |
|---|---|---|---|
| `delivery.model_cannot_be_sent_to` | 409 | `model_standing` refuses; `detail` names which | The design's lines in "The words for the printer's models" |
| `delivery.plate_for_another_model` | 409 | The plate's `printer_model` and the printer's model are both known and differ, compared in the one form of a model | The design's words |
| `delivery.storage_card_missing` | 409 | `needs_storage_card` and the card reads 0 | The design's words, with the model's name |
| `delivery.storage_card_problem` | 409 | `needs_storage_card` and the card reads 2 or 3 | "... reports a problem with its storage card ..." |
| `delivery.start_refused_unverified` | (delivery job's end) | The start's answer has `result` failed and `reason` naming verification (claim) | The design's words: "<name> refused to start the print. It answered that it could not verify where the command came from." / "Check that LAN Only Mode and Developer Mode are on, then send again.", with the link "How to check" to the guide page's section for the family |

All but the last are refusals at the send and in `for_plate`, never failures of the
service. A card state the report does not give refuses nothing: the upload's own failure
then speaks. `delivery.signed_commands_possible` goes in `printer_warnings` when `fun`, read
as hexadecimal, has bit `0x20000000` set, or `fun` is empty and `flag3` has bit `0x10` set
(claim, ha-bambulab; `fun` clear on the H2S, seen Sat 2026-12-05). A `fun` of another form is
a `printer_report_unread` line and no warning. `upload_refused` and `start_not_shown` gain
one step, "Check that LAN Only Mode and Developer Mode are on.", with the link "How to check"
to the guide page's section for the family (the page names no place on the printer's screen).

### The sliced file's summary (the wider profile catalog's change)

`printer_model` (string or null) in the summary is the wider profile catalog's change to
`contracts/sliced-file.md`. This design reads it: `PlateNeeds` gains `printer_model`, passed
through by the front server as the nozzle is. A sliced file of before has none and is
refused nothing on its account (sliced files live two hours).

### The connector and the relay (`contracts/connector-relay.md`, To be built)

- Each entry of the sync answer's `printers` list (the design for several printers) gains
  `printer_family`: `{"standing", "start_address": "sdcard" | "store", "upload_folder",
  "whole_report_every_s", "reports": "whole" | "changes" | null}`, from the relay's table,
  `null` when the model is not known. The connector holds no family table of its own.
- The report cut's keep list (`printer_report.KEEP`) gains `fun`, `home_flag` and `aux`.
- The start's answer (`command` `project_file`, `result`, `reason`) passes on like a stop's.

## One reading for every model: the connector

**The merge,** in `printer_report.Merged.take` (*proposed* names inside it):

1. `push_status` with `msg` 0 replaces the held report (src).
2. `push_status` with `msg` 1 is merged. Objects merge key by key at every depth, as today. A
   list whose every entry, old and new, is an object with an `id` merges by `id`; any other
   list replaces whole (`hms` among them).
3. No `msg`: replaces when `_carries_main_state` (today's test); otherwise merged as in 2.
4. A `msg` 1 with no whole report since the connection began is merged, and a whole report
   is asked for.
5. Any other message (command answers) merges as today; a `msg` of another value is merged
   and noted once a connection in the log file.

**The gate** (*proposed* `printer.WholeReportGate`): every `pushall`, from `request_report`
(the run loop's waits, `REPORT_REQUEST_SECONDS`), the connection check's `PUSHALL`, the
printer library's own request after a silence, the connection's and rule 4's, goes through
one gate keeping `whole_report_every_s` since the last (default 300 until the first sync
answer names the family; a setting `--whole-report-seconds` that `--help` does not show).
A request the gate holds is sent when the gap ends, never dropped. Where the library's own
request cannot be routed through the gate, the builder replaces it by the connector's.

**Before every start** on a printer whose `printer_family.reports` is `changes` (or `null`):
after the delivery job arrives, one whole report is asked for through the gate, and the job
waits in today's `waiting_for_printer` stage for a report with the main state that arrived
after the request, within `PRINTER_WAIT_SECONDS`. The chosen source is checked against it
with today's `plate_fit.source_refusal` rules; a refusal ends the job unstarted with
`delivery.filament_source_gone` or `delivery.filament_source_empty`.

**The start** is the connector's own message on the library's command topic, as the stop is
today. Its fields are the H2S's as recorded at the real H2S, but `url`: `file:///sdcard/<name>`
for `start_address` `sdcard` (claim) and `ftp:///<name>` for `store` (seen). Its answer is
read as the stop's is (`STOP_ANSWER_FIELDS`).

**The notes for a believed model** (`printer_family.standing` `believed`): the model
question's answer whole, the start message as published and its answer, and of the listing
read after the upload only the entry of the file just sent. Each is a `note` report at level
`info`, never `warning` or `error`, so Sentry's routing sends none; the access code is
replaced as in everything passed on.

## The relay's reading

- `_loaded`: a `snow` or `tray_now` naming a unit and slot that `sources` did not list reads
  as nothing loaded, with no line (covers the X1 Carbon's `snow` `0xFF`, claim).
- Storage card: `aux` bits 12 and 13 when `aux` is present, else `home_flag` bits 8 and 9
  (src), values from `SdcardState` (src, read).
- Every other rule is today's: `vir_slot` before `vt_tray`, nested nozzle before plain,
  `NO_STAGE` -1 and 255.

## How a model moves from believed to seen

- **The line and the Sentry error.** The relay writes `printer_model_not_yet_seen` (`group`,
  `connector`, `printer` (the id), `printer_name`, `model`, `family`) at a printer's first
  report while its model's `standing` is `believed`, `slicing_only` or `two_nozzles`, and for a
  `printer_model_unlisted` printer with `model` `unlisted`; at most once for each printer id
  in a front server's life. [Sentry's design](2026-12-15-sentry-design-details.md) sends it
  as its error "model not yet seen", fingerprint `[relay, model_not_yet_seen, <model>]`, and
  keeps the once-for-each-model mark in its record of faults sent, so a restart that writes
  the line again sends nothing. The owner is mailed once a model. For a model of
  `TWO_NOZZLE_MODELS` the line records interest for the backlog entry; no calibration run
  follows it.
- **The calibration run** uses `make -C delivery printer-messages LOG=<folder>` filtered to
  the connector, then `scenario-from-log`, with step 3 of
  [the scenarios' README](../../delivery/simulator/scenarios/README.md). A row's mark becomes
  `seen <date>: <where>, firmware <version>`; a model's `standing` becomes `seen` once one
  whole print is read right from that model's messages. The record goes beside
  [what the H2S sends](../orchestration/printer/h2s-messages.md), one file per model
  (*proposed* `<model>-messages.md`).
## The guide pages

Each is made from `docs/guides/<guide>.md` with `front/scripts/render_guide.py`, as today's
guide pages are, and written to the rules for a guide for a person in `CLAUDE.md`.

- **"Getting a Bambu Lab printer ready for PenguinSlicer"** (new, *proposed*
  `docs/guides/bambu-lab-printer-ready.md`, served at `/guides/bambu-lab-printer-ready`), linked
  from the add-printer screen's sentence ("What this changes on the printer"), its link beside
  the fields ("Where to find these on the printer's screen") and the signed-commands warning
  ("How to check"). Its content, to be written at the build:
  - what PenguinSlicer needs: LAN Only Mode and Developer Mode both on, and why (since Bambu
    Lab's firmware of January 2025 a printer takes another program's commands only so);
  - what that changes on the printer: it no longer connects to Bambu Lab's cloud, so the
    Bambu Handy app and printing from Bambu Studio over the internet stop working for it, and
    it no longer updates its firmware by itself (guide; believed); turning LAN Only Mode off
    brings them back, and PenguinSlicer then cannot reach the printer (believed; to be seen at
    the H2S, with whether the printer must sign in again);
  - that Bambu Lab gives no customer support for Developer Mode (post of Mon 2025-01-20);
  - for each family, a section with where the two switches are on its screen
    (`screen_place`) and where the serial number, IP address and access code are read;
  - for the P1 and A1 families, that the printer prints only from a microSD card, which must
    be in it;
  - "Which models PenguinSlicer sends to", each model with its standing in words ("printed
    on", "not yet printed on", "slicing and download only"); a front server test compares
    that list with `MODEL_FAMILIES`.
- `docs/guides/how-to-pair-a-printer.md` (or the page the design for several printers makes
  of it) links the new page in place of explaining the modes.
- **"First prints on a new model"** (new, *proposed* `docs/guides/first-prints-on-a-new-model.md`):
  the short list for a person at the printer (one print to its end, a stop from PenguinSlicer
  while it prints, a pause and a resume at the printer's screen, and, for a P1 or A1, a send
  with the card taken out); that PenguinSlicer developers read the messages of those prints,
  which PenguinSlicer keeps; and that until they have, what PenguinSlicer shows about a print
  on that model may be wrong, so the printer's own screen is the one to watch.

## Fault sentences

`make -C delivery fault-tables` takes today's seven tables from Orca's repository at the tag
in `relay/pyproject.toml`, and gains a second source: for the X1, P1 and A1 families'
prefixes (to be read from the first printer of each, or from Bambu Lab's host as Orca's
`HMS.cpp` asks it), the tables Bambu Lab's server answers, in the same `hms_<language>_<prefix>`
form, fetched over HTTPS by the command only, at a release, by an agent, and committed beside
the others with the date and address they came from. No component fetches them at run time,
and no fast test reaches the server (the command's parsing is tested on a recorded answer). A
fault code no table holds, or a family whose table the server did not give, shows today's
sentence with the code, as built. The address Orca's `HMS.cpp` uses is read from its source
at the build; that the server answers a program other than Bambu Lab's is believed.

## Tests, by level

Each behaviour once, at the lowest level that shows it.

- **Connector, fast:** each merge rule, an unmarked fragment keeping the main state, nozzle
  and sources, the list merge by `id`, a property test (`test-properties`) that any split of
  a whole report into a whole report plus changes merges back to it; the gate on a fake
  clock with every asker; the before-start report and a slot emptied by a change after the
  Send step read it, ending the job unstarted; the H2S's start equal, field for field, to the
  recorded one; the `url` for each `start_address`; the start's answer and a verification
  refusal; the notes' level and the listing cut to one entry; the keep list.
- **Relay, fast:** `model_standing` for every model of `MODEL_IDS`, an unlisted name, none,
  and a disagreement; each error code produced on purpose; the signed-commands warning from
  `fun`, from `flag3`, and a `fun` of another form; the card's four values from each field;
  `_loaded` naming an unlisted slot; `printer_family` on each entry of a sync answer; the
  `printer_model_not_yet_seen` line once per printer id.
- **Relay against the simulated printer (`test-sim`):** each new scenario read as its
  family's rows say.
- **Front server, fast:** the guide page's list against the table; `printer_model` passed
  into the relay's plate needs; the two new guide pages equal what `render_guide.py` makes of
  their sources.
- **Printer delivery, fast:** the fault-table command's parsing of a recorded answer of Bambu
  Lab's server; a code no table holds read as today.
- **Wizard, fast (Node):** the model rows, a printer that is not supported absent from the
  main screens and shown with its line in the Printers section and on its screen, the
  first-prints line at the addition and on the printer's screen and absent from the Send
  step, a printer of any model waiting for the swap of nozzles alike, `printer_warnings`,
  and the previous page's `printer-model.js` reading the new examples' verdict whole.
- **Joined suite:** nothing new. Each behaviour is shown by a fake that orders events.

## Fakes

The simulated printer's scenarios gain keys beside today's `reports` (`whole` or
`changes`, already there): `card` (`none`, `normal`, `abnormal`, `readonly`, `absent`),
`fun` and `flag3`, `start_answer` (`accept`, `verify_failed`), `start_address` (the `url`
form it takes), `model_answer` (a `product_name` or none). Every behaviour is marked believed
in the scenarios' README, but the H2S's `model_answer`, seen once (Sun 2026-12-13, the hosted
log: `get_version`, module `ota`, `product_name` "Bambu Lab H2S"). Hand-written scenarios, believed until cut from a real printer's
log: `p1_changes_only_print`, `p1_slot_emptied_before_start`, `p1_no_card`,
`a1_mini_ams_lite_print`, `x1_idle_snow_ff`, `signed_only_refused`.

## The three lists

### 1. Stated principles the design touches

| Principle | Where stated | Conforms or amends |
|---|---|---|
| Errors: every failure an error report with a code and a test | the plan, "Errors" | conforms |
| Words: no "team", "student" or "mentor" | the plan, "Words" | conforms; "PenguinSlicer developers" is the one name, on screen and in the documents |
| Supportable from the server | the plan | conforms: the lines, the connector's notes for a believed model |
| Upstream code: read Orca, never copy its code | the plan, CLAUDE.md | conforms for code; the fault tables are data taken whole by a command at a release, whose licence position is unsettled and stated as a risk in the design |
| Deploys, and one printer connector release | the plan; the owner's direction; ruling 10 | conforms: ships in the several printers design's release; the previous page reads the verdict |
| Tests | the plan, "Tests" | conforms: no real printer, fake clock for the gate |
| What may go to Sentry | ruling 11 | conforms: model, family, printer id and name only |
| Security, "Printers" | the architecture | amends by adding one written rule: never signing, never the plugin or its keys, only LAN Only Mode with Developer Mode |

### 2. Which adversary each mechanism defends against

| Mechanism | Defends against |
|---|---|
| The refusals (another model, the card, a model that cannot be sent to) and the before-start report | No adversary: a user's mistake, a stale plate or a stale picture, which would waste a print |
| The signed-commands bit as a warning, never a refusal | No adversary: a wrong belief must not block a printer that prints |
| The second agent's check of a cut scenario | Anyone reading the public repository |
| Never signing, never using the plugin | No adversary: Bambu Lab's terms and the plugin's licence |

No mechanism defends against the owner or a user of the same Onshape group.

### 3. Load-bearing assumptions about outside systems

| Assumption | Rests on | Mark | If wrong |
|---|---|---|---|
| The X1, P1 and A1 families have Developer Mode from the firmware named | post (models), guide (firmware) | post, guide | A refused start says so; the model becomes slicing only by a row change |
| The X1E has Developer Mode | Orca's profile groups it with the X1 | none read | As above |
| The P2S has Developer Mode | guide | guide | Nothing now: it is slicing only |
| The printer marks a need for signing in `fun` bit `0x20000000` or `flag3` bit `0x10` | ha-bambulab; H2S clear | claim | A needless or missing warning; nothing is refused on it |
| A refused start is answered with `result` failed and a verification `reason` | community posts | claim | It ends as start not shown, as today |
| P1 and A1 send changes with `msg` 1 and a whole report on `pushall` | Orca's source; OpenBambuAPI | src, claim | Unmarked partial reports merge; nothing held is dropped |
| Lists in a change carry only changed entries, by `id`; nothing is ever removed by a change | Orca's merge (not read); ha-bambulab | claim | Stale entries, caught by the before-start report |
| An unmarked report carrying the main state is whole | today's H2S reports | seen on the H2S only | A fragment replaces the picture until the next whole report; the before-start report still holds |
| P1 and A1 print only from the card and start with `file:///sdcard/` | `ftp_folder`, `support_print_without_sd` (src); research note (claim) | src, claim | A refused start, said at once |
| The X1 starts from the file store's root | no `ftp_folder` (src); posts disagree | claim | As above |
| The card's state is in `home_flag` or `aux`, values as `SdcardState` | Orca's source | src | A wrong card refusal; the upload's own failure still speaks |
| `pushall` no more than every 300 s on a P1 is safe | OpenBambuAPI | claim | A slow printer or dropped connection; the figure is a row |
| The printer answers the model question with `product_name` | OpenBambuAPI; ha-bambulab; the hosted log, Sun 2026-12-13 | seen once on the H2S (`get_version`, module `ota`, "Bambu Lab H2S"); claim for every other model | Models without a known prefix read as model not known |
| The serial prefix table | community lists | claim | A wrong model; the answer wins where given |
| The main state takes the same values on every model | every source read gives the same; none names a difference | claim | A print started twice is still guarded by the start-not-shown rule |
| The start's other fields (bed type, AMS mapping's form, the AMS Lite) are the same for every model | the H2S's recorded start; the library's form | seen on the H2S only | A refused start, said at once |
| The upload's port and form are the same for every model | the library; Orca's flags | src | A refused upload, as today |
| The printer's certificate carries its serial number | the H2S | seen on the H2S, believed elsewhere | The serial check refuses before any access code is sent |
| A printed file can be removed from a card | the H2S's store | believed | The file stays on the card; a line says so |
| The X1, P1 and A1 have no fault sentences in Orca's local tables | Orca's `resources/hms` and `HMS.cpp` | src | None |
| Bambu Lab's server gives those families' tables to the command | `HMS.cpp` fetches them (src); its terms not read | believed | Those codes show today's sentence with the code |
| Orca's tables carry no licence of their own beyond Orca's AGPL | Orca's README; the folder's listing | src, part read | A reading of the terms settles it; the design states it as a risk |
| A firmware update in LAN Only Mode needs a person's act | guide | guide | Printers could lose Developer Mode unchosen |
| Turning LAN Only Mode off brings the cloud back | none read | believed; can be seen at the H2S | The guide page's sentence changes |
| Stop, pause and resume messages are the same for every model | Bambu Studio and Orca source | src | A stop refused; the existing refusal reading shows it |

## Differences from the code as built

- `delivery/connector/penguin_delivery_connector/__main__.py`: `SUPPORTED_MODEL` and the
  pairing warning go.
- `printer_report.py`: the merge as above (today every message merges and lists replace
  whole; `reset` at a connection stays); `KEEP` gains three keys.
- `printer.py`: the start becomes the connector's own message, its answer read; the gate in
  front of `request_report` and of the library's own `pushall`; the upload folder from the
  family. `_whole_since_connect`, `_carries_main_state` and `_ask_model` exist and are reused.
- `run_loop.py`: the before-start report for a changes-only family; the waits'
  `request_report` through the gate. `connection_check.py`: its `PUSHALL` through the gate.
- `printer_reading.py`: `_loaded`'s unlisted slot; the card state; the signing bits; the
  model's identity order. The family table is new beside `MODEL_IDS` and `SERIAL_PREFIXES`.
- `plate_fit.py`: the model refusal and the card refusals before the nozzle's;
  `printer_warnings`.
- `delivery/simulator/printer.py`: the new scenario keys beside `reports`.
- Contracts: the printer object, the connector and the relay, under "To be built" with
  examples under `contracts/examples/to-be-built/`.
- `make -C delivery fault-tables`: today it reads Orca's repository only; it gains Bambu
  Lab's server for the X1, P1 and A1 families.
- `delivery/README.md` "Which printers are supported" and "The printer's required mode",
  `delivery/README-details.md`, `docs/guides/how-to-pair-a-printer.md`, the two new guide
  pages, the plan's backlog
  entry "Other Bambu Lab models" (closed by this work, beside the entry
  [one nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)), and the scenarios'
  README.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/other-bambu-models-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
