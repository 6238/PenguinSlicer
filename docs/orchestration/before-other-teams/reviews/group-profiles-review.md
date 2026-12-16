# Adversarial review: profiles a group makes for itself

Reviewed on Wed 2026-12-16: [the design](../../../specs/2026-12-15-group-profiles-design.md)
(335 lines, "the spec" below) and
[its details file](../../../specs/2026-12-15-group-profiles-design-details.md) ("the
details"). Checked against the code of this worktree, the pinned Orca 2.4.2's fetched
source (`slice/tools/orca-source`), Orca's own profile files
(`slice/tools/orca/squashfs-root/resources/profiles/BBL`), the flattened profile catalog,
and the three sister specs it leans on. Nothing was run but read-only searches.

Counts: 8 must fix, 12 should fix, 7 notes.

What held up when checked: 334 process settings and 16 process profiles in the table; 126
names in Orca's filament list; 36 filament settings kept for each variant besides the
variant list itself; no process setting kept so (only the two bookkeeping names); G-Flex
PETG's 29 replaced settings with 5 differing by nozzle kind; Orca's page order (Filament,
Cooling, Setting Overrides, then Advanced, Multimaterial, Dependencies, Notes); the
commented-out lines of the two flush settings; Orca's greatest nozzle temperature of 1,500;
every plate sliced for High Flow today; the configuration's limits (40, 120, 20, 20,
262,144 bytes); the wizard never writing the configuration; the conditional write and the
repeated write answering as written.

## Must fix before the owner reads it

### M1. The design assumes one printer; three sister specs need a profile's form for each printer profile

- **Where.** Spec lines 31-39 (Terms), 166 ("fitting the group's printer"), 317-318; details
  lines 103-108 (`parent` = "the current catalog filament profile"), 173 (`POST
  /profiles/check` takes one `printer`), 224.
- **What is wrong.** A group's filament profile names one Orca filament profile as its
  parent, for example `Generic PETG @BBL H2S`, which fits only the H2S (its
  `compatible_printers` are the three H2S nozzles). A group's process profile names one
  process profile. The sister specs design for a group with several printer profiles and
  say what they need from this spec:
  - wider profile catalog, lines 284-286: "a configuration profile naming a process profile
    for each printer profile it is used on ... and a group's filament profile listed in the
    Filaments tab beside the catalog's"; line 277: a filament "names a catalog filament,
    not one printer's filament profile";
  - several printers, lines 339-341: "for a profile of the group and a printer profile, its
    filament and process profiles, or the word that the profile has no form for that
    printer".
  This spec provides neither and lists neither under "What this design needs from the
  others". Its own line 317 asks several printers that "a plate sliced again for another
  printer keeps its group's process profile", which its parent cannot follow: a profile
  saved on the shop's H2S has no form for a home's X1 Carbon or A1.
- **Fix.** Decide with the wider catalog's writer what a parent is: the catalog filament
  (one name across printers, the wider catalog's term) with the replaced settings laid over
  whichever printer's filament profile the plate is sliced for, or one printer's filament
  profile. Then state: which parent's values a save drops equal values against; what a
  replaced value means on a printer whose parent differs (Generic PETG's flow limit is 12
  on the H2S and 8 on the A1 in Orca's files); what the check at a save checks when the
  group has several printer profiles; and the answer several printers asked for when a
  profile has no form for a printer. Use "catalog filament" and "filament profile" as the
  wider catalog defines them.

### M2. Identity and rename contradict the editing design

- **Where.** Spec lines 147-149, 230-236; details lines 118-120.
- **What is wrong.** The spec says a group's process profile "keeps today's identity: its
  name" and "Renaming a profile does the same to a plate that had it chosen" (the plate
  switches to the filament's first profile). The editing design says the opposite, lines
  193-194 and 232-233: "Filaments and configuration profiles keep a hidden identifier
  across a rename, so a rename only changes the name shown", "a plate in a browser finds
  its filament by it". Under this spec's rule the cost is larger than stated: the wizard
  clears every unsaved change when the plate's profile moves (`wizard/src/settings.js`
  lines 299-303, "the filament or the profile changed from one the plate had: every change
  goes"), so one user's rename would wipe another user's tuning in progress.
- **Fix.** Take the editing design's identifier for a group's process profile, give a
  group's filament profile the same kind, drop the sentence about a rename switching the
  plate, and rewrite "New entities and identifiers" as the table form the editing design
  uses. The name bound (no control character, not a catalog name) stays for what is shown.

### M3. Three specs draw the same screens differently

- **Where.** Spec lines 48, 133-151; details lines 118-120.
- **What is wrong.**
  - The spec's "Profiles screen" is the editing design's section "Profiles made here"
    (line 84), and the wider catalog uses "the Profiles screen" for its own screen of
    catalog entries (lines 226, 277, 308). One name, two screens.
  - Rename and Remove of a profile are on this spec's screen and on the editing design's
    filament screen ("its configuration profiles, each with name, purpose, place and
    Remove", line 105). Two homes for one operation, with two confirmation texts ("Remove
    Low fan from PETG? ..." here; the editing design's notification reads "... is no longer
    in the configuration.", this spec quotes "... is no longer offered for PETG.").
  - The editing design says "What a profile slices with is edited on the profile's own
    screen, which the group profiles design owns" (line 106). This spec has no such screen:
    line 139, "Settings are changed where they were made".
  - The wider catalog expects a group's filament profile "listed in the Filaments tab
    beside the catalog's", so that it can be picked. This spec says "nothing else can pick
    it" and removes it with the last profile (line 150).
- **Fix.** With the two other writers: one name for each screen, one home for Rename and
  Remove, one confirmation text, and a statement in all three of whether a group's filament
  profile can be picked for a filament. Say plainly that no profile screen exists if editing
  in advanced settings is the design, so the editing design can drop its sentence.

### M4. "Bounded as process changes are" is not true of filament settings as the rules stand

- **Where.** Spec lines 83-90, 243-246; details lines 124-147, 389.
- **What is wrong.**
  - The table holds no free-text setting today: every one of its 334 entries is a number or
    a choice, and none is kept for each variant (read from `settings/table.json`). Filament
    settings would bring the first text that a user types into a profile Orca reads.
    `default_filament_colour` is a list of strings on Orca's Filament page (`Tab.cpp` line
    3909) and is in none of the fixed lists of details lines 133-142; "by the rules process
    settings follow" it is offered as text.
  - The rule process settings follow refuses almost every filament setting.
    `make_settings_table.py` `_entry` raises for a list type that is not kept for each
    variant: "a list of values ... that Orca does not keep for each extruder variant, which
    the table cannot hold; classify it not offered". Every filament setting is a list in
    Orca (one value for each filament), and only 36 are kept for each variant, so the fan
    speeds, the bed temperatures and pressure advance all meet that refusal. The details
    never say the rule changes; line 198-201 only describes the written file.
  - The recommended-range settings `nozzle_temperature_range_low` and `_high` are on the
    Filament page (`Tab.cpp` lines 3921-3922) and offered by the stated rule (see M5).
- **Fix.** In the details: fix as not offered every filament setting whose Orca type is a
  string or list of strings, whatever page it is on; state the new rule for a filament
  setting's list (one value for the plate's one filament, or one for each variant), and the
  test of it on the made-up Orca source. In the spec: say that no filament setting offered
  is text, so the only typed text that reaches Orca is the profile's name.

### M5. The temperature note is wrong as designed, and "nothing refuses a temperature" is the owner's choice

- **Where.** Spec lines 76-79, 250-254, 264-266; details lines 79-84, 396, 412.
- **What is wrong.**
  - **The note shows on an untouched plate.** The details show it when "the value (the one
    the plate slices with)" is outside the range. G-Flex PETG's own High Flow temperature
    is 245 °C and its range is 220 to 240 °C (the catalog's flattened file:
    `nozzle_temperature` `["230", "245"]`, `nozzle_temperature_range_high` `["240"]`), and
    every plate is sliced for High Flow today. Every G-Flex plate would read "Outside the
    recommended 220 to 240 °C for Polymaker G-Flex PETG." with nothing changed.
  - **The user can move the range.** The two range settings are offered (M4), so a group's
    filament profile can replace them. The details do not say whether the note reads the
    parent's range or the group's; if the group's, the sentence quotes the group's numbers
    under the parent's name.
  - **Only the nozzle is covered.** Orca's greatest bed temperature is 300 °C
    (`PrintConfig.cpp` line 1008) and its greatest chamber temperature is 1,500 °C (line
    6626), with a setting that turns chamber heating on; the filament's diameter has a least
    value of 0 and no greatest (lines 2610), and a tenth of the true diameter multiplies the
    extrusion a hundredfold. The spec says nothing of these.
  - **The safety rests on a belief with no source.** "That the H2S refuses a temperature
    beyond its hotend's is believed, not seen", and the details' "if wrong" row ("reaches
    the hotend's limit") assumes the same protection it is unsure of.
  - **Refusing nothing is a trade-off a user would feel.** A typed 2,400 for 240 reaches a
    printer in someone's house. The writer decided it in two sentences.
- **Fix.** Make it an owner's choice with its backing: what Orca allows for the nozzle, the
  bed and the chamber; what is known of the H2S's own limits and from where; the options
  (refuse nothing and note; refuse outside a fixed ceiling for each of nozzle, bed and
  chamber; refuse outside the parent's recommended range widened by a stated margin); what
  a user sees under each; a recommendation. A ceiling here is a guard against a typing
  mistake, not a defence against a user, so the proportionality lens does not reject it.
  Whatever is chosen: show the note only for a value the user changed, read the range from
  the parent, and either do not offer the two range settings or say what the note does when
  they are replaced.

### M6. The shared, automatically named filament profile is a choice the user feels

- **Where.** Spec lines 100-114, 137-138, 150-151, 230-234; details lines 100-110.
- **What is wrong.** The writer chose that filament changes become a separate entity that
  profiles share. A user meets its consequences without having asked for it:
  - replacing Structural changes Draft's filament settings too (line 107-108), announced by
    one line in a dialog;
  - a new profile with filament changes never shares: it makes "PETG Low fan 2", so the
    group collects near-copies and meets a limit of 40;
  - the name is made from the profile's name at the save and does not follow a later rename
    of the profile, though it appears in the Filament tab, the Profiles screen, the log and
    the report of sends;
  - removing the last profile removes the filament tuning with it, and the confirmation
    (line 143-145) does not say so.
  The plate configuration already carries the simpler form: a parent and the replaced
  filament settings. A group's process profile could hold its filament settings itself.
  That removes the automatic name and its " 2", the sharing line, the removal with the last
  profile, the limit of 40 and the rename of references, at the cost of tuning one spool
  twice for two profiles and of having no name for the backlog's "own label for a filament
  source" to point at. The wider catalog's wish to pick a group's filament profile (M3)
  pulls the other way.
- **Fix.** A section "The owner's choice: filament changes kept in the profile, or as a
  filament profile several profiles share", with both options, what a user sees under each,
  what each costs in entities and limits, and a recommendation. If the shared form stays,
  the removal confirmation says the filament settings go with the profile.

### M7. The nozzle-kind choice rests on incomplete figures, and its shapes cannot hold what Orca has

- **Where.** Spec lines 275-300; details lines 71-73, 165-171, 225.
- **What is wrong.** Read from Orca's Bambu Lab filament files:
  - **Variants are not always two.** 1,022 files list two (Direct Drive Standard, Direct
    Drive High Flow); 180 files, all for the X2D, list four (those two and Bowden Standard,
    Bowden High Flow); 996 list one or inherit one (the A1, P1 and X1 families mostly). The
    saved form `{standard, high_flow}` and the answer's `variants: ["standard",
    "high_flow"]` cannot hold the X2D's four, and "For the High Flow nozzle." under a
    setting means nothing on an A1.
  - **Orca's own profiles barely differ by kind.** In the 136 H2S filament files, the two
    values differ only for the flow limit (20 files), long retraction when cut (3) and
    retraction length (1). Nozzle temperature differs in none. The recommendation's reason,
    "Temperature and flow differ by nozzle kind by as much as G-Flex PETG shows", rests on
    PenguinSlicer's one own profile; the owner should read both facts.
  - **Not said:** what an unsaved change on a plate does when the plate is sliced again for
    a printer of the other kind (the plate's change is one value with no kind); that under
    "one for each kind" a profile tuned on High Flow prints the parent's value on a standard
    nozzle with no word, which is the same silent failure the recommendation argues against,
    seen from the other side; and that the two-nozzle models (H2D, H2D Pro, X2D) may carry
    two kinds at once, so "the plate's nozzle kind" is the printing nozzle's.
- **Fix.** Add the three counts and the "not said" items to the choice's "Today" and
  options. In the details, key a value by Orca's variant name, or state that only the kind
  matters and how the Bowden variants map; show the per-kind line only when the parent
  lists more than one variant.

### M8. The spec is 335 lines; the brief allows 200 to 300, and M5 to M7 add sections

- **Fix, by what to move to the details:** the table of checks at two moments (lines
  160-173: keep two sentences); the second bullet list of backlog entries (lines 186-193:
  one sentence and the link); "Limits" (lines 256-260: fold the one new figure into "When
  things fail"); the three conflict sentences (lines 126-131: keep one, the rest are in the
  details already); "Older pages and deploys" to three sentences; the last risk (lines
  271-273), which is a builder's matter. That frees about 45 lines for the two new choices.

## Should fix

### S1. The file written for Orca is not "the same file form" as G-Flex PETG

Details lines 197-203, 405. The details set `filament_settings_id` to the group's name.
Every flattened catalog file, G-Flex PETG's included, holds `filament_settings_id` as
`[""]`, a list with an empty text. A name there has never been sliced, and the stated form
is a text, not a list. Fix: set `name` only, as the G-Flex file does, or mark the new value
believed and let the real-Orca test assert what Orca writes into the sliced file.

### S2. What the H2S does with a group's filament profile has not been seen

Spec lines 264-266; details line 411. The observation cited (a 255 °C Generic PETG file
from a slot set to PolyLite PETG) is a catalog profile whose name and id the printer knows.
G-Flex PETG, the only profile with a name of PenguinSlicer's own, has never been printed
(`CLAUDE.md`, "never printed yet"). Fix: mark the row believed, and name the first print of
a group's filament profile as the calibration run that shows it.

### S3. The check at a save costs more than it stops

Details lines 173-180, 246-251, 390. By the details' own list the check at a save defends
against nobody. The page already holds each typed value to the shared bounds file, and the
slice checks again. What the save-time check adds is a new route, a 512 kB body, and three
failure modes: a save, a rename and a removal are all refused while the slice service
cannot be reached (a changed `filament_profiles` triggers the check); a slice service of
before answers 404 during a rollback, which the details do not map to anything; and a
changed document `printer` invalidates every parent yet is not in the trigger (line 247).
Cheapest sufficient version: no check at a save; the Profiles screen marks what the table
shows is wrong (details line 278 already does), and the slice refuses. If the check stays,
add `printer` to the trigger, let Rename and Remove through without it, say what a 404
means, and name the cost in the spec.

### S4. A save rebuilt after a conflict can name a filament profile that has gone

Details lines 109-117. User A removes the last profile on "PETG Low fan", which removes
that filament profile in the same write. User B meanwhile saves a new profile with no
filament changes on it, naming "PETG Low fan". B's rebuild rule checks only that the new
name is free, so it writes a profile naming an entry that no longer exists, read from then
on as a catalog name. None of the three conflict sentences fits. Fix: the rebuild also
requires every filament profile the save names to be present and equal; add the sentence
for the case and its wizard test.

### S5. One filament profile's values are asked for on the main path

Spec lines 271-273; details lines 65-69. The page asks "when the plate's filament profile is
chosen", which is every plate of every user, for a screen most never open. What the page
does when that request fails is not in "When things fail". Fix: ask when advanced settings
opens or when a filament change must be shown, and say what the Filament tab shows when
the values cannot be had.

### S6. "nil" is read from the page, and its label is wrong for half the page

Details lines 74-78, 147. The Setting Overrides page holds two groups: Retraction, whose
empty value means the printer profile's, and Ironing (`Tab.cpp` lines 3685-3768), whose
empty value means the process profile's. "Printer's value" is wrong for the ironing four.
Fix: take `nil_allowed` from Orca's nullable type, not from the page, and give the control
a label true of both, or one for each group.

### S7. A saved profile refused at a slice reads as if the user had changed something

Spec lines 204-206; details lines 209. A setting a newer Orca dropped is refused with "The
filament setting ${name} cannot be changed here." under the remedy of a bad override. The
user changed nothing on this plate; the saved profile holds it. Fix: a sentence for a saved
profile ("The filament profile PETG Low fan holds a setting this version of the slicer does
not have." with the remedy the parent's case already uses), and its test.

### S8. Sentences a user reads against the error report's rules

- Spec line 102, 105: "Your filament changes are saved as ..." is a passive that hides the
  actor. "PenguinSlicer saves your filament changes as the filament profile PETG Low fan,
  based on Generic PETG."
- Spec line 253: "Outside the recommended 220 to 270 °C for Generic PETG." has no subject.
  "240 °C is outside the 220 to 270 °C that Generic PETG recommends."
- Spec line 197: "The slicer cannot be reached" beside "the slice service" elsewhere; the
  user's word is fixed by the service's two sentences, so quote those.
- Spec line 62: "(filament)" marks a kind the user has just met; say in the spec that it is
  the Filament tab's name, so the two match.

### S9. The configuration's filament is never defined, and "profile" carries two meanings

Spec lines 26-39, 96, 135, 149. "New profile for PETG", "under its filament" and "the only
profile of a filament" use the Filament menu's entry ("PETG"), which Terms does not define,
beside "filament profile" and "group's filament profile". The line "Filament profile: PETG
Low fan" and the dialog "New profile for PETG" put three things named with "filament" and
"profile" on one screen. Fix: one Terms line for the configuration's filament, and "profile"
alone only for a group's process profile, said once.

### S10. Numbers with no bound reach Orca

Details lines 389, 408. Where Orca gives no least or greatest value the check holds only the
form: up to 40 characters of digits. A filament diameter of 0, a flow limit of 0 (Orca's
own explanation: "Can't be zero") or a 39-digit figure is accepted. What Orca does with
each is not in the list of assumptions. Fix: one row saying the slice job's existing time
and memory limits bound whatever Orca does, with a fast test that such a slice job ends as
an error report, and a real-Orca check of a zero diameter and a zero flow limit.

### S11. The name's rules leave three gaps

Details lines 189, 194, 327. (a) The summary's `filament_profile` is today the name cut at
" @" (`print_config.short_profile_name`); say the cut is not applied to a group's name, or
a name holding " @" is shortened in the log and the report of sends. (b) The bound names
U+0000 to U+001F and U+007F; add U+0080 to U+009F, U+2028 and U+2029, which some readers
treat as line ends. (c) The name also enters the sliced file's settings and its XML; that
Orca escapes it there is believed and should be a row of the assumptions.

### S12. Body text that speaks of how things were

Spec lines 64, 173, 177, 213, 224: "still clears", "as now", "as today". The brief keeps
today's state to "The problem" and "Differences from the code as built". Cut the phrases;
none carries a fact.

## Notes

- **N1.** The per-variant writing path (`write_process_with_overrides`) is exercised by no
  real setting today, since no table entry is kept for each variant. Filament settings are
  its first real use; the real-Orca test should replace one per-variant setting and one
  that is not (it does: nozzle temperature and the fan).
- **N2.** `standard` and `high_flow` are already mapped from Orca's words in
  `print_config.NOZZLE_FLOWS` (from `nozzle_volume_type`). The new answer maps them again
  from `filament_extruder_variant`. One mapping should serve both.
- **N3.** Orca's Bambu Lab filament files hold settings the pinned Orca's list does not
  (`filament_ramming_volumetric_speed`, `filament_pre_cooling_temperature`,
  `filament_overhang_*_speed` and others). The Filament tab cannot show them; a sentence in
  the details would save a builder the search.
- **N4.** "An older page ... is refused with the slice service's sentence" (spec lines
  224-226) was not checked against the page: an older page may refuse or switch the profile
  itself before it submits. The outcome is safe either way.
- **N5.** A front server of before reads a document with `filament_profiles` as invalid and
  serves the built-in default (details lines 236-239). Handed to the editing design, but
  the spec's "Older pages and deploys" should carry the one sentence, since a group would
  see its profiles vanish during a rollback.
- **N6.** A rename of a group's filament profile breaks the report of sends in two, since
  the log names it by name. With M2's identifier, log the identifier beside the name.
- **N7.** "What it is for" is required (Save is off while it is empty), as the contract
  requires `purpose`. It is one more field between a user and a save; worth one line saying
  the contract requires it.

## Per-lens dispositions: the standing architecture lenses

1. **Identity and entities.** Findings M1, M2, M6, N6. The spec has its "New entities and
   identifiers" section, but the identity it gives (the name) contradicts the editing
   design, and the parent's identity is one printer's.
2. **Single source of knowledge.** Finding N2, and S3 (the check in one place is the stated
   reason for the save-time route; the bounds file already keeps page and slice service in
   agreement). Otherwise pass: checked that the settings offered, their bounds and the
   classification each have one home (the table and its classification), and that the
   printer's id table is not copied.
3. **State layer and caching.** Finding S4. Otherwise pass: checked that the profiles live
   only in the configuration document under its conditional write, that the slice service
   keeps nothing after a slice job, and that the page's kept filament values are keyed by
   the Orca version and so cannot outlive an upgrade.
4. **Config, secrets and environment.** Pass: checked that the design adds no setting of the
   service, no environment variable and no secret; the two proposed limits are constants of
   the slice service.
5. **Layering and placement.** Findings M3 (two homes for Rename and Remove), S3 (the front
   server gains a call to the slice service inside a save), S5. The trust boundary does not
   move: both new routes sit behind sign-in and the group check, checked in the details.
6. **Succession.** Pass with one gap: the details' closing section lists the contracts,
   guides and backlog entries to change, and the annotated example's sentence; it does not
   list the editing design's and the wider catalog's sentences that M1 to M3 touch.
7. **Vocabulary and naming.** Findings M3 ("the Profiles screen" names two screens), S8, S9,
   and the set's "configuration profile" beside this spec's "group's process profile" (the
   spec says they are one thing; the writers' brief fixes "group's process profile", so the
   sister specs carry the fault, not this one).
8. **Security invariants.** Findings M4, M5, S10, S11. Checked and passed: the three G-code
   settings are fixed as never offered and are the only three in Orca's filament list; the
   two condition settings, which Orca evaluates, are not offered; the material, the
   filament id and the profile's bookkeeping cannot be replaced; the slice service names
   its own file; the slice checks everything again whatever a save checked; no secret is
   added and nothing new reaches a log but profile names and counts. The spec says which
   rule it touches (typed text reaching Orca).
9. **Proportionality.** Finding S3 (recommend dropping the check at a save). The name's
   bound, the file named by the service and the check at a slice each stop a named
   adversary or keep a file whole at no cost to a user, and pass. A ceiling on temperatures
   (M5) guards a typing mistake and is not theatre. Costs to name to the owner: one new
   route or two, the limit of 40, and the per-kind line if that option is chosen. No step
   is added for the people who run the service.

## Per-lens dispositions: the spec as a document

- **Lens 1, the set agrees with itself.** Findings M1, M2, M3. Within the two files the
  figures agree (126, 36, 29 and 5, 40, 90, 262,144; "about 7 kB" in both).
- **Lens 2, nothing assumed beyond what the reader has.** Finding S9. Otherwise pass:
  "parent", "own filament profile" and the two group's profiles are defined before use;
  "nil" and every code-level name stay in the details.
- **Lens 3, the facts that matter, in prose.** Findings M5 and M7 (conclusions whose facts
  are missing or partial), M8 (what to move). The spec holds no route, path, function or
  setting name.
- **Lens 4, each thing explained once.** Finding M3 (the removal confirmation, the notice
  for a profile that has gone and Rename are explained here and in the editing design).
  The spec's restatement of the G-Flex design is one sentence with a link, which passes.
