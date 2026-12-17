# Buildability review of the fourth applied set

Reviewed Thu 2026-12-17 (Pacific), read-only, after
[the fourth applied set](../feedback-round-4-applied.md). The question: could a builder build
this, and is it true. Every finding below was checked against the code, a contract or Orca's
installed files; a statement that could not be checked is marked believed.

## What was read

Short names used below, each a link once:

- **front door**: [Before other Onshape groups use PenguinSlicer](../../../plans/2026-12-15-before-other-groups.md)
- **printers main / details**: [several printers](../../../specs/2026-12-15-several-printers-design.md), [its details](../../../specs/2026-12-15-several-printers-design-details.md)
- **editing main / details**: [editing an Onshape group's configuration](../../../specs/2026-12-15-editing-a-groups-configuration-design.md), [its details](../../../specs/2026-12-15-editing-a-groups-configuration-design-details.md)
- **catalog main / details**: [the wider profile catalog](../../../specs/2026-12-15-wider-profile-catalog-design.md), [its details](../../../specs/2026-12-15-wider-profile-catalog-design-details.md)
- **profiles main / details**: [Onshape group profiles](../../../specs/2026-12-15-group-profiles-design.md), [its details](../../../specs/2026-12-15-group-profiles-design-details.md)
- **models main**: [other Bambu Lab models](../../../specs/2026-12-15-other-bambu-models-design.md) (its details file was searched, not read whole)
- **the brief**: [Orca presets and nozzles](../orca-presets-and-nozzles-brief.md)
- Contracts: [configuration](../../../../contracts/configuration.md), [table of settings](../../../../contracts/settings-table.md), [relay and caller](../../../../contracts/relay-caller.md), [connector and relay](../../../../contracts/connector-relay.md), [wizard and front server](../../../../contracts/wizard-front-server.md), [sliced file](../../../../contracts/sliced-file.md)
- Code: `front/src/penguin_front/sentry.py`, `relaying.py`, `records.py`, `configuration.py`, `default_configuration.json`; `delivery/relay/penguin_delivery_relay/plate_fit.py`, `printer_reading.py`, `service.py`; `slice/src/penguin_slice/settings/table.json`; [printer delivery's details](../../../../delivery/README-details.md)
- Orca 2.4.2's installed files under `slice/tools/orca/squashfs-root/resources/profiles/BBL/` (`machine/`, `process/`), every instantiable machine and process profile loaded by a throwaway script with `inherits` resolved. Orca was not run.

Not read: the mockup's files, the Sentry design, the models details file beyond searches, the
wizard's code beyond searches. Lines of the front door outside 150 to 300 were only searched.

## Findings

Sixteen findings: four must-fix, twelve should-fix. Most serious first.

### 1. The quality rule gives Draft and Fine nothing on the 0.4 mm nozzle of the X1, P1 and A1 families (must-fix)

- **Where:** profiles main lines 65 to 83 and 341 to 344; profiles details lines 184 to 196;
  catalog main lines 123 to 126; the applied set's lines 101 to 104 and 192 to 194.
- **The claim:** Draft and Fine are "the print settings of the same family (the word after the
  layer height)" with the next layer heights, "the only print settings Orca ships that differ
  from Standard mainly in layer height", and "the only rule Orca's files support for every
  model". The other models' rows are "believed until counted at the build".
- **The evidence:** the files are installed and were counted for this review. With the rule as
  written (the default's family word, the profiles listing the machine in
  `compatible_printers`, `layer_height` resolved):

  | Orca printer profile | Default (Standard) | Same-family heights | Draft, Fine by the rule |
  |---|---|---|---|
  | X1 Carbon, X1, X1E, P1S 0.4 nozzle | 0.20mm Standard @BBL X1C | 0.20 only | both as Standard |
  | P1P 0.4 nozzle | 0.20mm Standard @BBL P1P | 0.20 only | both as Standard |
  | A1 0.4 nozzle, A1 mini 0.4 nozzle | 0.20mm Standard @BBL A1 / A1M | 0.20 only | both as Standard |
  | A1 0.6 nozzle | 0.30mm Strength @BBL A1 0.6 nozzle | 0.30 only | both as Standard |
  | X1 Carbon, P1S, X1E 0.2, 0.6, 0.8 nozzle | 0.10 / 0.30 / 0.40 Standard @BBL X1C | five each | work |
  | H2S, P2S 0.4 nozzle | 0.20mm Standard | 0.16, 0.20, 0.24 | work |

  On those 0.4 mm nozzles Orca does ship layer-height variants, under other family words:
  `0.24mm Draft @BBL X1C`, `0.28mm Extra Draft @BBL X1C`, `0.16mm Optimal @BBL X1C`,
  `0.12mm Fine @BBL X1C` (the same four for P1P, A1, A1M; the A1 0.6 nozzle has
  `0.36mm Draft`, `0.24mm Optimal`, `0.18mm Fine`). `0.24mm Draft @BBL X1C` differs from
  `0.20mm Standard @BBL X1C` in 9 resolved keys, the same count as the H2S's 0.24 against its
  0.20 Standard (10). So the rule's stated reason is false for these families, and a profile's
  quality changes nothing on the most common nozzle of seven of the nine models. The mockup's
  sample names for the X1 Carbon (the H2S's layer heights under "Standard") name files that
  do not exist.
- **What would fix it:** define Draft and Fine by layer height across the families Orca ships
  for the machine, with a stated tie-break (for example: the nearest coarser and the nearest
  finer layer height among the profiles listing the machine, preferring the default's family,
  then Orca's "Draft" and "Optimal" or "Fine" words, never "High Quality", "Strength" or
  "Balanced Quality" unless nothing else exists), and print the whole table for all 36
  machine profiles in the details now, marked seen. The table test stays as written.

### 2. The conversion changes what the built-in default's profiles print, and one named test cannot pass (must-fix)

- **Where:** editing main lines 325 to 329 and 370 to 371; editing details lines 157 to 160
  and 279 to 284; profiles main lines 253 to 263; profiles details lines 265 to 300.
- **The claim:** a converted profile keeps the named print settings' layer height and
  "nothing else"; how much it prints differently "is known only from test prints"; G-Flex PETG
  slices with "every value as today"; a real-Orca test holds "the two G-code files equal but
  for the lines that name the filament profile".
- **The evidence:** five of the six built-in default profiles name
  `0.24mm Balanced Quality @BBL H2S 0.6 nozzle` or the 0.18 one
  (`front/src/penguin_front/default_configuration.json`). The difference from what they
  convert onto, `0.30mm Standard @BBL H2S 0.6 nozzle`, is countable from the files today: 6
  resolved keys for the 0.24 one (`layer_height`, `outer_wall_speed` 200 against 120 on the
  value Orca 2.4.2 reads, `prime_tower_brim_width` -1 against 3, and three speeds equal in
  their first value), 8 for the 0.18 one (also `support_top_z_distance` and
  `support_bottom_z_distance` 0.18 against 0.2). None of Structural, Mount, PLA Standard or
  G-Flex Standard overrides `outer_wall_speed`, so at the deploy their outer wall drops from
  200 to 120 mm/s on the owner's printer. The G-code of G-Flex PETG through the entry
  therefore differs from the own filament profile's in more than the filament profile's name,
  and the equality test fails as specified.
- **What would fix it:** the conversion carries every key in which the named print settings
  differ from the print settings the quality takes (at the value Orca reads), not the layer
  height alone; it is a handful of keys and makes the conversion exact on the printer type
  the profile was written for. Then "every value as today" and the equality test are true.
  State the counted figures in place of "known only from test prints".

### 3. A change that is out of range on another nozzle: no rule, no sentence, and the conversion ships one in every default profile (must-fix)

- **Where:** profiles main lines 85 to 88 and 231 to 240; profiles details lines 428 to 439;
  printers main lines 160 to 161; printers details lines 128 to 132.
- **The claim:** changes are "applied as they are, on every printer type"; a save is checked
  "for each printer type the Onshape group slices for … its value fits"; every built-in
  default profile meets the checks "on every printer type its catalog filament fits"; at a
  change of printer "each override is checked against the other printer type's bounds by the
  page's existing reading of the table of settings", with the sentence "Bed temperature
  120 °C is more than Alex's X1C heats, at most 110 °C."
- **The evidence:** the table of settings has one `min` and `max` for a setting, none for a
  printer type (the contract's "Setting" table; `table.json` gives `layer_height` `min` 0 and
  no `max`, `line_width` 0 to 1000). The catalog's format 2 adds none (catalog details lines
  345 to 352). So no check anywhere can refuse a value for one nozzle, and the bed
  temperature sentence has no source for "at most 110 °C". Meanwhile finding 2's conversion
  writes `layer_height` 0.24 or 0.18 into five built-in default profiles, and the H2S 0.2
  nozzle's machine profile holds `max_layer_height` 0.14 (the 0.24 also exceeds the nozzle's
  diameter). The fast check passes it (static bounds) and the real-Orca suite slices the
  default on the 0.6 mm High Flow nozzle only. What Orca's command line does with a layer
  height above the nozzle's limit is believed (a refused slice; `Print.cpp` is not among the
  fetched source files) and stated nowhere. The owner accepted "may not suit another nozzle";
  a default profile that may not slice on a supported nozzle is a different risk.
- **What would fix it:** say what a user sees when Orca refuses such a slice (the built
  failure with Orca's sentence under Details, if that is the answer) and name its test; add
  one real-Orca slice of a built-in default profile on a 0.2 mm and a 0.8 mm printer type,
  recording what Orca does; either drop the per-printer sentence at a change of printer or
  name the data it reads (the machine profile's limits would have to join the catalog
  entries). The backlog entry "A profile's changes adjusted for the nozzle" should name the
  layer height case.

### 4. The fetch of the three values: latency while printing, two relays and a restart are not designed (must-fix for the two-relay case, the rest should-fix)

- **Where:** printers main lines 218 to 224, 293 to 295 and 320 to 324; printers details lines
  294 to 316, 835 to 844 and 1095.
- **The claim:** "Asking Shop… (about a second)"; the ask goes "in the printer connector's
  next sync answer (a held sync is answered at once)"; the assumption table rests on "the
  connector's run loop as built answers a sync at once".
- **The evidence:**
  - A connector holds a sync only while idle. While a printer prints or is paused it syncs
    every 10 s with no held sync (printer delivery's details, the rhythms table at lines 3577
    to 3579 and line 3624). With several printers on one connector, one printing is the
    ordinary case, so the wait is up to about 10 s of the 15.
  - During a deploy both relays answer pages and connectors (relay and caller, lines 416 to
    431), and the ask is held in one relay's memory. A page request held by one relay while
    the connector's sync, or its `POST /api/connector/printer-values`, reaches the other ends
    as `no_answer` with the sentence "Shop did not answer", which is not what happened. The
    design's table of required orderings (printers details lines 647 to 669) has a row for
    every other exchange on two relays and none for this one.
  - A front server stopping drops the held page request; no sentence and no test says whether
    the page asks again.
  - Details line 300 names the sync answer's field as a bare `{"ask", "printer"}` and line
    838 as `values_asked`; both routes are marked *proposed* though the file's own opening
    says a shape between components is fixed.
- **What would fix it:** state the real latency ("up to about 10 seconds while one of the
  connector's printers prints"); have the relay that receives an answer for an ask it does
  not hold answer so that the connector's answer is not lost silently, and have the page ask
  once more on `no_answer` from a front server other than the one that took the request, or
  on a dropped request, by the one retry policy; add the two-relay and restart orderings to
  the table; fix the field name and the two route names.

### 5. One Save in two parts: the built connection change's words and refusals are not mapped (should-fix)

- **Where:** printers main lines 233 to 239; printers details lines 263 to 276.
- **The claim:** the field notes come "from the change's result as built: `trying` …
  `accepted` … `rejected`", and "the rejection, the IP address's and the offline notes are in
  the details".
- **The evidence:** the built result words are `applied`, `rejected`, `pending`,
  `address_silent`, `address_other_serial`, `not_this_printer` (wizard and front server
  contract, lines 2359 to 2368), and the built states are `sending`, `collected`, `done`,
  `not_collected`, `forgotten`, `too_old` (relay and caller, lines 749 to 756). There is no
  `trying` or `accepted`. The details give no note for `address_silent`,
  `address_other_serial`, `not_this_printer`, `not_collected`, `forgotten`, another user's
  change replacing this one, nor for the route's refusals `409
  delivery.connection_change_unavailable`, `422 delivery.access_code_invalid`, `422
  delivery.address_invalid` and `429`, each of which arrives after the first part (name and
  nozzles, with its history entries) has already been saved. What the form shows then (Save
  grey or not, the typed value kept or not, "Changes not saved" or not) is not said.
- **What would fix it:** one table in the details from each built state, result and refusal
  to the note under the field, saying for each whether the form stays dirty; a wizard test
  for the first part saved and the second refused.

### 6. A printer's nozzles sent as the whole list, last write wins, loses a concurrent addition and writes a false history line (should-fix)

- **Where:** printers main lines 290 to 292; printers details lines 266 to 268 and 289 to 293.
- **The claim:** `PATCH` sends "`nozzles` as the whole new list", "last write wins, as a
  rename is", "both in the history".
- **The evidence:** two users each adding a nozzle from the same starting list: the later
  `PATCH` replaces the list, the earlier user's nozzle is gone, and the history line the
  relay works out for the later save reads "Removed the 0.4 mm standard nozzle from Shop H2S."
  under a user who removed nothing. The printer object already carries `revision` (details
  line 919) and the editing design refuses exactly this for the configuration.
- **What would fix it:** send the nozzles added and removed, not the list (then both
  additions hold and each history line is true); a retried `PATCH` stays harmless since an
  addition of a nozzle already listed changes nothing.

### 7. Who makes a printer entry's history identifier, and in what form (should-fix)

- **Where:** editing main line 304; editing details lines 399 to 400, 429 and 456 to 458;
  printers details lines 346 to 351.
- **The claim, three ways:** "for a change to a printer one the front server makes"; "made by
  the front server in the same form [as a save's id, 20 characters of `[a-z0-9]`]"; "`entry`
  is the identifier the relay makes", `h` and 16 hex (17 characters).
- **The evidence:** the history routes refuse "an `<entry>` not of the save id's form" before
  any read, and every entry, printer entries included, has Download (editing details lines
  466 to 468). A 17-character relay id fails the 20-character form, so Download of a printer
  entry would be refused.
- **What would fix it:** one maker (the relay, since `history_due` must survive a restart)
  and one grammar accepted by the routes, stated in both "New entities" tables.

### 8. The conversion is undefined for four shapes format 1 allows (should-fix)

- **Where:** editing details lines 271 to 303 and 312 to 315.
- **The evidence:** the configuration contract says the front server checks no Orca name
  ("What the front server does not check", lines 92 to 99) and "a wrong printer is not
  caught" (line 237). So a stored format 1 document may hold:
  - a `process` the catalog lacks: "the layer height of the print settings it names" has no
    value;
  - a `printer` the catalog lacks, or a 0.2 mm one: the Standard row "for `{printer,
    "high_flow"}`" does not exist, and `download_printers` `[{printer, "high_flow"}]` names a
    printer type the catalog rules out (a 0.2 mm nozzle is standard only, catalog details
    lines 119 to 121);
  - a top-level `note` (the hand-written example has one): the differences name no such
    field and rule 11 refuses a field the format does not name;
  - a document that is invalid in format 1 (served as the default today): the `shape=new`
    read "else with `config/<group>.json` turned into differences" says nothing for it.
- **What would fix it:** a sentence and a test for each (for example: Standard and no
  override; the built-in default's printer type; `note` dropped; no differences and
  `unusable` as for an unusable format 2 document).

### 9. Sentry and the fetched values: field names are covered, free text is covered only for values in hand (should-fix)

- **Where:** printers main lines 310 and 377 to 379; printers details lines 305 to 306 and
  735 to 739.
- **The claim:** Sentry never receives "the fetch's answer", "nor their exception messages";
  the relay "keeps nothing: no store, no line field, no Sentry attribute".
- **The evidence:** the gate drops fields named `serial`, `address` and `access_code` at any
  depth (`sentry.py` lines 163 to 176 and 1106 to 1131) and replaces IP addresses in any text
  (lines 200 to 222). A serial number or an access code inside free text (an exception's
  message) is replaced only when it is among the values in hand (lines 1133 to 1137), which
  the relay supplies from `values_in_hand()`: connection changes and what is passing
  (`service.py` lines 580 to 594). The details say the fetched answer is "handed to that
  request and dropped" and do not put it among the values in hand while it passes. As built,
  that function also takes each paired-printer record's whole serial, which this design
  removes from the records; nothing says what replaces it.
- **What would fix it:** require the fetched values (and an addition's) to be in
  `values_in_hand()` while they pass, amend "What the front server's Sentry sender reads" in
  the relay's contract, and make the planted-values test raise an exception that holds them.

### 10. The relay is asked to check a nozzle against "a model whose printer types are standard only", which only the slice service's catalog knows (should-fix)

- **Where:** printers details lines 280 to 283.
- **The evidence:** the relay depends on the contracts only; the catalog and `nozzlesOf` live
  in the slice service and the wizard (catalog details lines 206 to 221). The check would
  need a second copy of which models have High Flow, with no source or drift check named.
  The page already prevents each case and the Send step checks the fitted nozzle.
- **What would fix it:** keep in the relay only what it can know (the list not empty, no pair
  twice, the four sizes, no High Flow at 0.2 mm) and leave the model's flows to the page.

### 11. The Security section says the page never names Orca's print settings; the details have the page write the name (should-fix)

- **Where:** profiles main lines 334 to 335; profiles details lines 201 to 204.
- **The evidence:** "the print settings it gives are named by the repository's table, never
  by the page's text" against "The page writes the chosen name into the plate
  configuration's `process`, as today". The slice service checks only that the process fits
  the printer type. Harmless (every catalog process is safe to slice with), but the sentence
  is false as designed, and the slice job's new `quality` field has no stated source.
- **What would fix it:** reword the bullet to what holds (any name must be a catalog entry
  that fits), and say the front server writes `quality` from the merged configuration.

### 12. A reported nozzle with no flow: what goes into the printer's list (should-fix)

- **Where:** printers details lines 21 to 23 and 277 to 279.
- **The evidence:** a list entry's flow is never `null`, the list starts with "the first
  report's nozzle", and the relay reads no flow from a plain nozzle type name (only a
  four-character type or `flag3`'s bits, which "can only say high flow",
  `printer_reading.py` lines 588 to 639). A printer of the X1, P1 or A1 families is therefore
  expected to report a `null` flow, and the rule for writing it into the list is missing.
- **What would fix it:** "written as standard", as `defaultNozzle` already reads it.

### 13. "High Flow for 0.4, 0.6 and 0.8 mm" is marked seen in Orca's files; the files say otherwise (should-fix)

- **Where:** printers main lines 243 to 246.
- **The evidence:** the 0.2 mm machine profiles of the two-flow models inherit both variants
  (`Bambu Lab H2S 0.2 nozzle` resolves `printer_extruder_variant` to Standard and High
  Flow). That a 0.2 mm nozzle is standard only comes from Orca's `Plater.cpp`, read on the
  web (catalog details lines 107 to 111), not from the files.
- **What would fix it:** cite the source the rule rests on, marked as the catalog details
  mark it.

### 14. Download and the file chooser inside Onshape's panel are missing from the main document's risks (should-fix)

- **Where:** editing main lines 363 to 371; editing details line 652.
- **The evidence:** the details mark it believed, rightly: no built code saves a file from
  script or opens a file chooser inside the panel (uploads are offered outside Onshape
  only), the fake Onshape's panel frame carries no `sandbox` attribute so no suite can show
  it, and no record says whether Onshape's own frame allows downloads. The owner approves
  from the main document, which does not mention it.
- **What would fix it:** one line under "Risks and what is not known", with what a user sees
  if it fails (the feature works in a browser tab).

### 15. The configuration file: its name is shown to other users unchecked, and a full configuration's file is refused (should-fix)

- **Where:** editing details lines 354 to 358 and 490 to 508.
- **The evidence:** `file_name` is bound only by length (1 to 120) and is stored in the
  history line `put_back_file`, which every user's History shows; every other name in the
  set bars control, format and direction characters (printers details line 207). The file is
  "at most 256 kB, as the document", but it wraps a document of up to 256 kB with its
  heading and `summary`, so a group at the limit downloads a file Put back from a file
  refuses.
- **What would fix it:** the names' character rule for `file_name`; a file limit above the
  document's (the wrapper is small), or the document's limit applied to `differences`.

### 16. The catalog entries route takes at most 40 printer types; the catalog holds 57 (should-fix)

- **Where:** catalog details lines 363 to 368.
- **The evidence:** the body lists "an Onshape group's printers' nozzles and its printer
  types for download". A group with full lists of nozzles on five two-flow models and an A1
  already names 39; the limits elsewhere (20 connectors, 10 printers each, 8 nozzles) allow
  all 57.
- **What would fix it:** 57 is the natural bound (the catalog's own count), or the page
  asks only for the printer types of the plate's target.

## The seven concentrations

1. **Profiles free of nozzles and the quality table.** Findings 1, 2, 3, 11. Passed: every
   machine profile's `default_print_profile` exists and lists its machine; no process profile
   on a two-flow machine lacks the High Flow variant string (0 of 150 counted), so the flow
   chooses nothing, as claimed; the H2S table in profiles main is correct; changes are stored
   as absolute values under Orca's names, so they apply on any base as the slice service
   applies overrides today. Each Orca statement is marked, but for finding 13.
2. **The three values.** Findings 4 and 9. Passed: the route can reach a connector through
   the sync answer as designed; an older connector is told apart by the ability; field names
   are in the Sentry never list; the front log's built withholding covers `access_code` only,
   and the details correctly ask for the whole body of both routes to be withheld.
3. **One Save in two parts.** Findings 5 and 6. Passed: the built route is offered for every
   paired printer, a repeated change with its `id` changes nothing, and the tab's resend
   after a relay restart is built.
4. **The nozzle at Settings and Send.** Finding 12. Passed: the built refusal compares the
   diameter, and the flow only when both are known (`plate_fit.py` lines 76 to 96), as the
   specs say; `slices` keyed by printer type keeps each sliced file under the two-hour rule.
5. **Download and Put back from a file.** Findings 14 and 15. Passed: depth is bounded as
   built (`records.py` lines 62 to 63, `configuration.py` lines 249 to 253); unknown keys
   are refused by rule 11; identifiers cannot collide since the differences are replaced
   whole and built-in ids are shared by design.
6. **The conversion.** Findings 2 and 8. Passed: derived ids are deterministic; the write is
   `if_absent`; today's document is never written again and is served unchanged to pages and
   front servers of before.
7. **Contradictions and gaps.** Findings 7, 10, 11, 16.

## Per-lens dispositions

1. **Identity and entities.** Finding 7 (a history entry's id has two makers and two
   grammars). Otherwise checked: each spec carries its table of new entities with lifetime
   and renaming; the fetch's `ask` id is ephemeral and has no stated form, which finding 4's
   fix covers.
2. **Single source of knowledge.** Finding 10 (a second copy of which models have High Flow).
   Otherwise checked: the quality table, the slice service's copy of the built-in default's
   values and `default_version` are each derived with a failing test; the page's copy of the
   model rows' words has no equality check named, which is real but not worth a mechanism.
3. **State layer and caching.** Finding 6 (last write wins on a list) and finding 4 (an ask
   held in one relay's memory during a two-relay overlap). Otherwise checked: every new
   record's writes are conditional, and what lives in memory only is named as such.
4. **Config, secrets and environment.** Pass: no new secret; the three values are designed
   to rest nowhere on the server; new intervals (`values_wait_s`) are settings.
5. **Layering and placement.** Finding 10. Otherwise pass: the slice service alone checks
   Orca's settings; the front server alone merges.
6. **Succession.** Pass: each spec lists what it retires and its narrative sweep; the own
   filament profile and the format 1 read have stated sunset conditions.
7. **Vocabulary.** Pass, with one remark: details still write `trying` and `accepted` for
   states the built contract names otherwise (finding 5). The open point on quotation marks
   around a connector's name is already recorded by the editor.
8. **Security invariants.** Finding 9 (free text to Sentry) and finding 15 (a file's name
   shown unchecked). The specs name the invariant they touch (the three values reaching the
   page) and flag it to the owner.
9. **Proportionality.** Finding 10 recommends removing a check, not adding one. Findings 15
   and 16 are real and small; each fix is one line. No finding here asks for a new state, an
   operator step or a required setting.
