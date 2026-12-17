# Feedback round 4: the second and last adversarial review

Written Thu 2026-12-17 00:43 PT, read-only, by a reviewer who saw none of the sessions that
produced the set. Reviewed: the front door
[before other Onshape groups](../../../plans/2026-12-15-before-other-groups.md) and the five
specs ([several printers](../../../specs/2026-12-15-several-printers-design.md),
[editing](../../../specs/2026-12-15-editing-a-groups-configuration-design.md),
[the wider profile catalog](../../../specs/2026-12-15-wider-profile-catalog-design.md),
[Onshape group profiles](../../../specs/2026-12-15-group-profiles-design.md),
[other Bambu Lab models](../../../specs/2026-12-15-other-bambu-models-design.md)), each main
document read whole from its first line. The Sentry design was not reviewed. Held to sections
8 to 12 of [the owner's feedback](../owner-feedback.md), the mockup served at
`http://127.0.0.1:6240/index.html`, the code and contracts, and Orca 2.4.2's installed files.
After [the fixes](../feedback-round-4-fixes.md) to the first round
([the owner's read](feedback-round-4-owners-read-review.md),
[buildability](feedback-round-4-buildability-review.md)).

Short names: `plan`; `printers`, `editing`, `catalog`, `profiles`, `models` for the five main
specs in `docs/specs/`; `<name>-details` for the details file beside each. A mockup screen is
its address, `#setup=<setup>&s=<screen>`.

**How much was read.** The six main documents whole. Of the details files: `printers-details`
lines 1 to 555 and 887 to 1186; `editing-details` lines 176 to 765; `profiles-details` lines
72 to 250 and 310 to 625; `catalog-details` lines 196 to 410; `models-details` searched only.
A defect in a part not read is not ruled out. Orca's files were loaded by a throwaway script
(every instantiable machine and process profile, `inherits` resolved); Orca was not run. No
suite was run.

## Findings

Twelve findings: two must-fix, ten should-fix. Most serious first.

### 1. Pulley's change from 0.18 mm to 0.24 mm does not follow from the owner's decisions and is avoidable (must-fix: decide before the build, or build an alternative)

- **Where:** `profiles`:281-288 and 365; `editing`:330-337 and 368-370; `editing-details`:324-333;
  `profiles-details`:349-372; the fixes' "Decisions beyond the rulings".
- **What is wrong.** The owner decided that a profile is "a filament plus its changes and a
  quality in words" serving every printer type and nozzle, with "no per-nozzle exceptions"
  (section 10), and that a saved configuration is converted with no way back (section 11).
  Nothing of the owner's says that layer height may not be a change, that there are exactly
  three words, or that Standard must be Orca's default: those are the orchestrator's rulings
  and the fixer's. The fixes' brief required the outcome "each built-in default profile slices
  to the same result as before on the printer type and nozzle it was made for"; the fixer
  found two rulings in conflict for Pulley and chose to break that one. The built-in profile
  whose purpose is "pulleys, gears and sprockets, where the teeth must be true" then prints a
  third coarser on the owner's own printer from the deploy on, with the owner away.
- **The evidence.** Orca 2.4.2's files for `Bambu Lab H2S 0.6 nozzle` hold exactly three sets:
  `0.18mm Balanced Quality`, `0.24mm Balanced Quality` and `0.30mm Standard` (the default),
  none thicker. Under the rule as written two of the three words collapse there (Draft is "as
  Standard") while 0.18 mm is reachable by no word. The mockup the owner approved shows the
  three built-in profiles at three different qualities, `#setup=one&s=filament`: "Structural …
  · Standard", "Pulley … · Fine", "Draft … · Draft"; the specs now make them Fine, Fine and
  Standard, which the fixes do not list among the mockup's differences.
- **The alternatives.**
  1. *Three adjacent heights around the default, shifted where one side is empty.* Where Orca
     has no general-purpose set thicker than its default, the default is Draft and the next
     two thinner are Standard and Fine (mirrored where none is thinner). On the H2S 0.6 mm
     nozzle: Draft 0.30, Standard 0.24, Fine 0.18. All six built-in profiles then convert
     exactly (Draft to Draft, the four on 0.24 to Standard, Pulley to Fine), the qualities
     equal the mockup's, and no word is wasted on the owner's nozzle. Cost: Standard is not
     Orca's default on the 0.6 and 0.8 mm nozzles of the H2S; the rule gains one clause.
  2. *Layer height allowed as a change, refused per nozzle by the check that already exists.*
     Pulley keeps `layer_height` 0.18; on a nozzle whose printer profile's limit is lower (the
     H2S 0.2 nozzle's `max_layer_height` is 0.14) the Settings step's sentence names it.
     Cost: it reopens ruling 3 for one setting.
  3. *A fourth word* below Fine. Cost: a fourth row everywhere.
  4. *As written:* Pulley at 0.24 mm, accepted by the owner.
- **What would fix it.** Take alternative 1 (it needs no owner's decision, since it changes no
  print) or get the owner's word on alternative 4 before the conversion ships. Whichever is
  taken, list `#setup=one&s=filament`, `#setup=one&s=adv-save` and `#setup=one&s=profile` among
  the mockup's differences if the qualities still differ from them.

### 2. A save refused for another printer's limit: two answers for what the user reads, no sentence, and against "serves every printer" (must-fix)

- **Where:** `profiles`:249-254; `profiles-details`:400-417, 466-474 and 552-554;
  `editing`:151-157; `editing-details`:258-274, 414-416 and 590.
- **What is wrong.** The save's check runs "for each printer type and nozzle the Onshape group
  slices for" and now includes "each value against the limits of that Orca's printer profile"
  (`printer_limits`). So an Onshape group with an H2S and an A1 cannot save a profile tuned
  on the H2S whose value passes the A1's limit, though the owner's rule is that a profile
  serves every printer type and nozzle, and the ruling put this check at the Settings step
  ("Next is off until another nozzle or profile is chosen"), not at the save. What the user
  then reads is told two ways: `profiles-details`:553 "A check refusal at save shows in the
  dialog or the section with its sentence", and `editing-details`:590 with `editing`:153-154,
  where `front.configuration_invalid` is a failure of the service because "every case a
  screen can cause is prevented there". The screen cannot prevent this one (the page checks
  typed values against the table's bounds only), no sentence is given for
  `slice.setting_past_printer_limit` at a save, and no test names a save refused by a limit.
  The same hole is in Put back from a file ("one the slice service refuses reads as any save
  it refuses", `editing`:262-263).
- **What would fix it.** The save's check holds names, forms and the table's bounds only, as
  before the fixes; printer limits are asked at the Settings step and at a change of printer
  only. Then every refusal of a save a screen can cause is prevented, and the two documents
  agree. If the save is to refuse by limits after all, give its sentence, its kind (the user
  can act on it) and its test.

### 3. The conversion's requirement says every built-in profile slices as before, in the sentence before its exception, and Pulley's test is told two ways, one of which cannot be written (should-fix)

- **Where:** `editing`:333-336 against `editing`:368-370; `editing-details`:329-332 against
  `profiles-details`:367-370.
- **What is wrong.** `editing`:333 "each built-in default profile then slices as before" is
  false of Pulley by the same document's risk. For the test, `editing-details` holds "every
  line of its G-code equal but those that layer height decides": at another layer height
  every layer, height and extrusion line differs, so no such comparison exists.
  `profiles-details` says "every value but the layer height and what follows from it", which
  does not say values of what.
- **What would fix it.** Moot under finding 1's first alternative. Otherwise: add "but Pulley"
  to the requirement, and name the comparison once (the settings Orca writes at the end of
  the G-code, equal but for the names of `follows_nozzle`).

### 4. The offered list is defined two opposite ways, and "taken off" and "goes into" mean the same thing (should-fix)

- **Where:** `plan`:72-73 and 238-239; `catalog`:45-51, 143-155; `profiles-details`:449.
- **What is wrong.** `plan`: "What PenguinSlicer offers to every Onshape group is a list kept
  as a file in the repository, the offered list" and "The catalog entries PenguinSlicer offers
  … are the offered list". `catalog`:45: "the file in the repository that names the catalog
  entries PenguinSlicer does not offer" (the file's field is `not_offered`,
  `catalog-details`:265-275). Inside `catalog` an entry that fails its slice "goes into the
  offered list" (line 149) and, three lines on, "A catalog entry taken off the list leaves
  Add a filament" (line 150); line 49 has "the offered list has dropped it". Both verbs mean
  "is no longer offered". A reader cannot tell which way the file reads.
- **What would fix it.** One sentence in `plan` and `catalog`: the offered list names what is
  not offered, each with its reason; everything else is offered. Then write "listed there" and
  "no longer offered" in place of "goes into", "taken off" and "dropped".

### 5. "Draft" and "Standard" each name a quality and a built-in profile, and after the conversion they disagree (should-fix)

- **Where:** `profiles`:40-42 and 281-288; `editing`:128-142 and 204; `catalog`:211-212;
  `front/src/penguin_front/default_configuration.json`.
- **What is wrong.** The built-in default has a profile named Draft under PETG and profiles
  named Standard under PLA and G-Flex PETG; every filament added from the catalog gets a
  profile "Standard". The quality words are Draft, Standard and Fine. As converted, the
  filament's section reads "Draft · Standard" (the profile Draft at quality Standard) and
  "Standard · Fine"; `profiles`:115-116 needs an invented profile "Quick" to show the quality
  Draft, and `editing`:204 renames "Draft" to "Quick". "standard" is also a flow, on the same
  screen ("0.6 mm standard"). One word, three things, in sentences a user reads.
- **What would fix it.** Finding 1's first alternative removes the disagreement (Draft is
  Draft, the Standards are Standard). The collision of names remains and is the owner's to
  judge; say in `profiles` that a profile's name and its quality are independent and may read
  the same, or rename the built-in profile Draft.

### 6. A row under For download: the model alone in the details, the model and its nozzle in the mockup, and nothing says which stands (should-fix)

- **Where:** `printers`:210-212; `printers-details`:295; `catalog-details`:307-308;
  `#setup=several&s=printers`.
- **What is wrong.** The mockup's Printers section reads "Bambu Lab X1 Carbon, 0.4 mm
  standard nozzle" and "Bambu Lab P1P, 0.2 mm standard nozzle". The details say the rows read
  "the model". Neither the applied set nor the fixes list this among the differences. The
  Printers section is the only place a user could see which nozzle an entry starts a plate
  with, and an entry is changed only by removing and adding it.
- **What would fix it.** The row in the Printers section reads the model and the nozzle, as
  the mockup and the history line do; the menus on the Settings and Send steps read the model
  alone, as now.

### 7. The limit of 10 printer types for download cannot be reached (should-fix)

- **Where:** `editing`:314-315; `catalog`:187; `editing-details`:209;
  `printers-details`:298.
- **What is wrong.** The fixes made it one entry for each printer type; the catalog holds
  nine. "Add a printer type for download is off at 10" and the tooltip "For download holds at
  most 10 printer types." describe a state no Onshape group reaches, and a test of it cannot
  be written honestly.
- **What would fix it.** Say what the task shows when every offered printer type is already
  there (Add off, with one sentence), and keep 10 only as the document's bound.

### 8. The two routes that carry the three values are marked proposed in the prose and fixed in the contract list (should-fix)

- **Where:** `printers-details`:7-8, 375 and 387 against 954-961 and 1014, 1049.
- **What is wrong.** The file's opening says a name or shape that passes between components
  is fixed and never *proposed*. `GET /api/printer/printers/<id>/values` and
  `POST /api/connector/printer-values` are marked *proposed* where they are described and
  stated plainly under "Contract changes". The first round named this; the field's name was
  fixed and the routes' marks were left.
- **What would fix it.** Drop the two marks.

### 9. A file put back shows the user the file's own claim of what it holds (should-fix)

- **Where:** `editing-details`:529-544; `editing`:243-249 and 347-349.
- **What is wrong.** The question's filaments and count of profiles come from the file's
  `summary`, and the Onshape group's name and the user's from `group_name` and `by`. The
  design calls the file hostile input and checks its differences, but a file edited by hand
  can state "the filaments PETG and PLA, with 4 profiles" over differences that remove every
  filament the Onshape group has. The user is then asked to approve something other than
  what is written.
- **What would fix it.** The page works the names and the count out from the file's
  differences (it holds the built-in default's merged configuration already, or the front
  server answers a dry merge), and uses `summary` for nothing. Proportion: the adversary is
  whoever hands a user a file; the History undoes it, so this is not must-fix.

### 10. Small disagreements between a main document and its details, or with the mockup, not listed anywhere (should-fix)

- `models`:136-137 "under its row in the Printers section" against `printers`:209-210 "one not
  supported with its line instead" (of the model, state and count). The mockup shows the line
  in place of them (`#setup=several&s=printers`, "Shop H2D"). Use "in place of".
- `printers`:110 adds "Last reported by Alex's X1C: 0.6 mm High Flow" on the Send step for a
  printer not connected; `#setup=several&s=send-notconn` shows no such line, and the fixes
  list only the printer's screen and the Settings step. List it.
- `#setup=several&s=printer-offline` reads "Printer on Alex's house (offline since 9:12 am) ·
  …" under the title; `editing`:93-95 and `printers`:219 give the line without it. Say
  whether a printer's line names its printer connector's outage.
- `#setup=several&s=history-putback` and `#setup=one&s=history-file` read "Added the filament
  PA6-CF, with the profile Structural."; `editing`:203 gives only "Added the filament Generic
  PETG." Say which form a filament added with profiles takes.

### 11. The grammar of "Orca's printer profile" breaks with a number or an article (should-fix)

- **Where:** `plan`:223-225 "the four H2S Orca's printer profiles", "48 Orca's printer
  profiles"; `catalog`:55, 61 and 333; `profiles`:31 "each Orca's printer profile"; and "an
  Orca print settings" (`profiles`:387-388 "one Orca print settings").
- **What is wrong.** The owner reads these aloud as errors, and "each Orca's printer profile it
  fits" has to be read twice. The terms are right; their plurals and counts were replaced by
  search.
- **What would fix it.** "four of Orca's printer profiles for the H2S", "48 of Orca's printer
  profiles", "one set of Orca print settings".

### 12. A function named for a printer type returns a printer type and nozzle (should-fix)

- **Where:** `catalog-details`:217-225.
- **What is wrong.** `printerType(model, nozzle)` returns the pair the set calls "a printer
  type and nozzle", and its reason `printer_type_not_offered` means a nozzle that is not
  offered. The set fixed "printer type" as a model everywhere; this is the one place the old
  sense survives, in the names a builder will copy.
- **What would fix it.** Mark both names *proposed* and name them for the pair.

## Job 1: the twelve most serious first-round findings, each fix verified

| First-round finding | Verdict | Where checked |
|---|---|---|
| Owner's read 1, the Preview step names no printer | Fixed | `printers`:49-54; `printers-details`:85-88; `#setup=one&s=preview-line` |
| Owner's read 2, no printer and For download | Fixed in the Settings step, the rule and the menus; a new disagreement on the Printers section's row (finding 6) and a dead limit (finding 7) | `printers`:56-93; `catalog`:118-121; `printers-details`:57-81; `editing-details`:209 |
| Owner's read 3, "printer type" two ways | Fixed in every main document; one survival in code names (finding 12); grammar damaged (finding 11) | every Terms section; `catalog-details`:19-30 |
| Owner's read 4, "print settings" two ways | Fixed: the named set is "Orca print settings", a value is "a setting"; the page's labels "Print settings" kept as labels | `catalog`:35-37; `profiles`:32-35 |
| Owner's read 6, only unsupported printers read "no printer" | Fixed, with a test of each sentence | `printers`:63-66, 98-103, 190-192; `printers-details`:57-68 |
| Owner's read 8, Put back from a file | Fixed, both questions and both entries, with tests; finding 9 is new | `editing`:239-263; `editing-details`:539-563, 634-648 |
| Buildability 1, the quality rule | Fixed and determinate. Every H2S row was checked against the files and is true; "0.24mm Draft @BBL X1C" and "0.16mm Optimal @BBL X1C" exist and are what the rule gives; the A1 0.6 nozzle's default is "0.30mm Strength", as the details say | `profiles`:65-96; `profiles-details`:199-237 |
| Buildability 2, the conversion | Fixed for five profiles (exact); not for Pulley (findings 1 and 3) | `editing-details`:276-333; `profiles-details`:349-372 |
| Buildability 3, a change out of range on another nozzle | Fixed at the Settings and Send steps, with the A1's 12000 true of the files; the fix reached the save too and made finding 2 | `profiles`:98-122; `printers-details`:146-158; `profiles-details`:118-130, 400-417 |
| Buildability 4, the fetch of the three values | Fixed: the honest wait, four cases, the two-relay answer dropped with a line, never retried; tests for each on a fake clock | `printers`:256-265; `printers-details`:374-420, 1112-1118 |
| Buildability 5, one Save in two parts | Fixed: every built state, result and refusal mapped to a sentence and whether the field stays dirty; the built sentences were found in `wizard/src/outage-sentences.js` | `printers`:238-247; `printers-details`:311-345 |
| Buildability 6 and 7, nozzles as a list; the history entry's identifier | Fixed: additions and removals; one maker, the relay, in the save identifier's form, in both tables of entities | `printers-details`:346-373, 898-901; `editing`:308; `editing-details`:432-437 |

No fix was found that was claimed and not made. Two fixes made a new contradiction: findings
2 and 7.

## Job 3: as tech lead, item by item

- **The quality table and what a profile's changes may hold.** Buildable: the rule is
  determinate, the file's shape and its test are named, and every statement about Orca's
  files that was checked is true. Not settled: finding 1. The list of settings that follow
  the nozzle and the printer limits are rightly left to the build.
- **The conversion.** Buildable for every shape, with a test for each of the four odd
  shapes of format 1; findings 1 and 3.
- **The fetch of the three values.** Buildable and honest; each of the four states has its
  sentence and its test; nothing needs a real printer or a production timer (the 15 s wait
  is a relay setting moved on a fake clock). Finding 8 only.
- **One Save in two parts.** Buildable from the table; the test of the first part saved and
  the second refused is named.
- **The nozzle at Settings and the Send step's wait for the swap.** Buildable; the built
  refusal stays as the backstop; Send turns on at the built ten-second poll, which the page's
  suite drives without waiting. The four changes of printer each have a sentence and a test.
- **History's Download and Put back from a file.** Buildable; another Onshape group's file
  has its question, button, entry and tests; the panel's file chooser is rightly a risk tried
  during the build, with its fallback stated. Findings 2 (a file the check refuses) and 9.
- **Older pages, restarts and deploys.** Each change says what a page of before and two front
  servers see. The order "slice service first" (`profiles`:326) is what the deploy command
  already does (the hosting guide, step 3). The one release of the printer connector and its
  "needs a restart" case are stated with their sentences and tests.

## Job 4: what a builder would have to ask the owner

1. Pulley at 0.24 mm, or one of finding 1's alternatives.
2. Whether a save may be refused because another of the Onshape group's printers does not
   allow a value (finding 2).
3. Whether a profile and a quality may share the names Draft and Standard (finding 5).

Rightly left to the builder, and marked so: the list of settings that follow the nozzle; which
printer limits the check holds; the quality table beyond the H2S; the file chooser inside
Onshape's panel; every name marked *proposed*. Findings 3, 4, 6 to 8 and 10 to 12 a builder
can settle alone by the fix given.

## Job 5: mockup screens compared with the specs' words

Twenty-six screens were read as text in the browser. No printer: `settings`, `send-none`,
`area`. One printer: `preview-line`, `send-one-unknown`, `send-one-mismatch`, `printer`,
`printer-shown`, `change-code-saved`, `profile`, `profile-adv`, `add-profile`, `download-add`,
`history-file`, `adv-save`, `filament`. Several printers: `send-free`, `send-notconn`,
`send-no-hf`, `send-download`, `send-same`, `send-settings`, `settings-printer-open`,
`printers`, `printer-offline`, `history-putback`.

- Disagreements not listed by the applied set or the fixes: `#setup=several&s=printers`
  (finding 6); `#setup=one&s=filament`, `#setup=one&s=adv-save` and `#setup=one&s=profile`
  (the qualities and the Orca print settings of Structural, Pulley and Draft, finding 1);
  `#setup=several&s=send-notconn`, `#setup=several&s=printer-offline`,
  `#setup=several&s=history-putback` and `#setup=one&s=history-file` (finding 10).
- Disagreements the fixes list, each confirmed on the screen: the quotation marks at
  `#setup=several&s=send-free` and `#setup=several&s=send-notconn`; the question at
  `#setup=one&s=history-file`; "Changed the settings of Low fan." at
  `#setup=several&s=history-putback`; the bed-temperature sentence at
  `#setup=several&s=send-settings`; "On Alex's X1C now" at `#setup=several&s=printer-offline`.
- Agreeing: the summary's three lines on every step read; the Printer type menu's nine models
  and its line; the Send step with no printer; the Printer menu's rows and "For download";
  the nozzle's lines and "Slice for the 0.4 mm standard nozzle instead"; "Go back to Shop H2S";
  the icon's "Nozzle not known"; the printer's form in its asking and shown states, the line
  under the title dropping the serial number's end once the values show; Add a profile; a
  profile's advanced settings; Add a printer type for download; Save as profile's lines.

## Disposition by lens: the four document lenses

- **Lens 1, the set agrees with itself:** findings 2, 3, 4, 6, 7 and 10. Checked and
  agreeing: 12 models and 9 in the catalog; 48 and 36 of Orca's printer profiles; 78 and 57
  nozzles (seven models with seven nozzles, two with four, true of the files' extruder
  variants); 15 seconds and 10 minutes; the limits of 20, 20, 256 kB, 300 kB and 100; who
  makes a history entry's identifier.
- **Lens 2, nothing assumed beyond the prerequisites:** pass. The plan's list of specs says
  what to read before each; each spec defines printer type, nozzle, Orca print settings,
  profile, quality and changes at its head or links the owner of the term in one sentence;
  "offered list" is defined at first use in the plan (wrongly, finding 4).
- **Lens 3, the facts that matter, in prose:** pass. The risks a decision depends on are in
  the main documents (the file chooser, the quality table beyond the H2S, a change tuned on
  one nozzle, Pulley); no main document piles up code names.
- **Lens 4, each thing explained once:** pass. The table of a printer's states is in
  `printers` with the model rows' words linked to their owners; the quality rule is in
  `profiles` with a gist in `catalog`; the conversion is in `editing` with the built-in
  profiles' table in `profiles`.

## Disposition by lens: the nine standing lenses

1. **Identity and entities.** Pass: each spec carries its table; a printer entry's identifier
   has one maker and one form; the ask's identifier is ephemeral and marked so; the save
   identifier of a printer's form is stated. A quality-table row keyed by the name of Orca's
   printer profile has its rename story.
2. **Single source of knowledge.** Pass: the quality table, the slice service's copy of the
   built-in default's values and the page's text table each have a failing test; the relay no
   longer holds which models have High Flow.
3. **State layer and caching.** Pass: the nozzles' write is conditional and by additions and
   removals; the ask lives in one relay's memory and says so, with the lost half of a
   two-relay exchange answered honestly.
4. **Config, secrets and environment.** Pass: no new secret; the three values rest nowhere on
   the server; the new waits are settings.
5. **Layering and placement.** Finding 2 (a limit of one printer type enforced at the save of
   a thing that belongs to no printer type). Otherwise pass.
6. **Succession.** Pass: each "Differences from the code as built" names what goes; the own
   filament profile, the format 1 read and `GET /api/printer` have stated sunsets. Finding 7
   is a limit the succession left behind.
7. **Vocabulary.** Findings 4, 5, 11 and 12. Checked and holding one meaning each: printer
   type, Orca's printer profile, Orca print settings, a setting, changes, nozzle, flow,
   fitted, section, item, task, supported, the plate's target, the nozzle chosen. In the
   quoted sentences: no printer connector's computer placed by distance; no "plate" for the
   user's work in a new sentence (the plate-clear line names the printer's plate, "Your
   sliced plate is kept until 4:15 pm." is built); no bare "group"; no "student", "mentor" or
   "team"; no quotation marks around a printer connector's name; nothing that explains how a
   Bambu Lab printer works beyond what PenguinSlicer needs.
8. **Security invariants.** Finding 9. Otherwise pass: the specs name the rule they touch (the
   three values reaching the page; typed values reaching Orca's filament profile) and what
   holds each, with planted-value and hostile-input tests.
9. **Proportionality.** Finding 2 recommends removing a check. Finding 9's fix is small and
   may be declined. No finding asks for a new state, operator step or required setting.

## Ready to build from, or not

Ready to build from once findings 1 and 2 are settled, and both can be settled before the
build starts, without the owner: finding 1 by the rule that shifts the three words where Orca has nothing
on one side of its default, which changes no print of the built-in default and matches the
qualities the owner saw in the mockup; finding 2 by keeping printer limits out of the save.
If they are built as written instead, Pulley prints coarser on the owner's printer from the
first deploy, and a save can fail with the service's own failure sentence for a reason the
user could act on. Everything else in the set is buildable from the page: the first round's
fixes are real, each hard exchange (the fetch, the two-part Save, the swap of nozzles, the
file) has its sentences and its tests, and no test needs a real printer, an outside service
or a production timer. The other ten findings are wording and small rules that a builder can
apply while building, by the fix given with each.

## Left behind

Nothing in the worktree. The browser tool was run from the session's scratch folder, so its
`.playwright-cli` folder is there, not in the repository; the browser session was closed.
