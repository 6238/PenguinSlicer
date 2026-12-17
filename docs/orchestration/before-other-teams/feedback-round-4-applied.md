# The fourth applied set: the specs brought into line with the mockup

Applied Thu 2026-12-17 (Pacific) by the one editor, from
[the brief](feedback-round-4-editor-brief.md), on the branch
`feature/before-other-groups-specs`. The authority was sections 8 to 11 of
[the owner's feedback](owner-feedback.md), then the mockup at its fourth round with the fifth
round's two changes ([round 5's report](mockup-round-5-report.md)), then the builders' reports
of rounds [2](mockup-round-2-report.md), [3](mockup-round-3-report.md) and
[4](mockup-round-4-report.md) as the checklist. No product code, no mockup file and neither
Sentry file was changed.

Documents changed: [several printers](../../specs/2026-12-15-several-printers-design.md),
[editing the configuration](../../specs/2026-12-15-editing-a-groups-configuration-design.md),
[the wider profile catalog](../../specs/2026-12-15-wider-profile-catalog-design.md),
[Onshape group profiles](../../specs/2026-12-15-group-profiles-design.md),
[other Bambu Lab models](../../specs/2026-12-15-other-bambu-models-design.md), each with its
details file; [the top document](../../plans/2026-12-15-before-other-groups.md); and the
backlog, [Known future work](../../plans/penguin-slicer-plan.md#known-future-work).

## Where each feedback item now lives

"Several printers" below is the several printers spec, "editing" the editing spec, "catalog"
the wider profile catalog spec, "profiles" the Onshape group profiles spec, "models" the
other Bambu Lab models spec. A section name in quotation marks is a heading of that spec.

### Section 8, on the first mockup

| Item | Where |
|---|---|
| No "Printers" link at the foot of the printer choice | Several printers, "The printer-status icon" and "Which printer a plate starts on" (nothing in the steps links into the configuration area); differences |
| "Back to configuration" confusing; two levels deep | Editing, "The configuration area", rules 2 and 3 |
| A printer and its nozzle grouped too tightly | Several printers, "A printer's screen" (a printer's list of nozzles) and "The steps from Settings on" (the nozzle chosen per print) |
| History looks good | Editing, "The history" (kept, with Download and Put back from a file added) |
| Depth: context, distinctiveness, wider panel with navigation on the left | Editing, "The configuration area", rules 1 to 3 (the band, the list on the left from 480 px) |
| No printer and one printer shown across the page | Several printers, "The steps from Settings on" (Printer type with no printer, a plain line with one), "Which printer a plate starts on" (no printer at Send), "The printer-status icon" |

### Section 9, on the second mockup

| Item | Where |
|---|---|
| Uploaded files handled as before | Editing, "The configuration area" (not configured there; the built switch stays); its details, "The configuration button and the area" |
| No row of pills; never two rows | Editing, rule 2 (the menu behind the section's name below 480 px) |
| The location line redundant and too large; "Configuration" three times | Editing, rule 1 (one band, "Configuration · 6238 (Popcorn Penguins)") |
| "‹ Profiles" redundant with breadcrumbs | Editing, rule 3 |
| Navigation not thought through | Editing, the six rules |
| All navigation at the top | Editing, rule 1 ("Nothing that navigates sits anywhere else") |
| Save, revert, add and remove may stay at the bottom | Editing, rule 5 |
| Close or Save; the user's mental model | Editing, rule 1 (Close only leaves) and "Saving" (one form, one Save) |
| Filaments and Profiles as two sections is strange | Editing, rule 2 and "A filament's section" |
| The configuration mode must be obvious | Editing, rule 1 (the dark band on every screen) |
| Design target under 10 filaments | Editing, rule 2 (each filament a section); stated in the approved page, not repeated |
| The lone "‹" too subtle | Editing, rule 3 (a bordered button naming where it goes) |
| The printer's screen inconsistent with Save and Revert | Editing, rule 5; several printers, "A printer's screen" ("One Save, a result in two parts") |
| A profile's screen says its filament | Editing, rule 4; profiles, "A profile's screen and its advanced settings" ("Profile of PETG") |
| Add a nozzle and Change the access code without depth | Editing, rule 6; several printers, "A printer's screen" |
| Go with concept A's third drawing | Editing, "The configuration area" |

### Section 10, on the third mockup

| Item | Where |
|---|---|
| Moving a printer connector to another computer | Several printers, "Removing, and moving a printer connector"; its details, "The Printers section" (the guide's new section, to be written); top document, "Several printers on one printer connector…"; backlog entry "Moving a printer connector from the page" for the screen not built |
| A printer's screen shows serial number, IP address and access code, fetched | Several printers, "A printer's screen", "When things fail", "What is kept where", "Security", "Decided while aligning", differences (section 6 relaxed for one screen); its details, "The Printers section" (the fetch), "Contract changes"; top document, "What holds for every design" |
| Where each printer's nozzle options come from | Several printers, "A printer's screen" (Orca's catalog, seen in its files); catalog, "What the catalog holds on Orca 2.4.2" |
| Larger dropdown arrows | The mockup's look, which editing names as the reference ("The configuration area", the opening paragraph); no words |
| A filament has no colour and no place in a menu | Editing, "A filament's section"; catalog, "In the configuration area"; their details (`colour`, `order` gone) |
| "Kept nozzle" not understood | Several printers, Terms (a nozzle has no name) |
| A profile leads to an advanced configuration screen | Profiles, "A profile's screen and its advanced settings"; editing, rule 3 (the one exception) |
| History: download an entry, put back from a file | Editing, "The history"; its details, "The history" (Download, the configuration file, Put back from a file) |
| Remove Uploaded files from configuration | Editing, "The configuration area" |
| The Settings step chooses printer and nozzle; the order; Send shows what is fitted; Layout and Preview show printer and nozzle | Several printers, "The steps from Settings on", "The printer choice at the Send step", "The nozzle at the Send step" |
| How profiles interact with nozzles | Profiles, "Which print settings a profile slices with" |
| The three values only on the printer's screen, not kept | Several printers, "A printer's screen" and "What is kept where" |
| Answer: a profile is not tied to a nozzle | Profiles, Terms, "What the work does", "Which print settings a profile slices with" |
| Answer: moving a printer connector, copy its file | Several printers, "Removing, and moving a printer connector" |
| Answer: nozzles have no names | Several printers, Terms |
| Answer: wait for the swap at Send | Several printers, "The nozzle at the Send step"; models, "Refusals and warnings at Send" |
| What Orca does (the brief) | Profiles, "Which print settings a profile slices with" and its details, "The quality table" (each fact marked seen or believed) |
| One nozzle of a two-nozzle printer | Backlog entry "One nozzle of a two-nozzle printer", replacing "Two-nozzle printers"; linked from several printers, catalog, models, their details and the top document |

### Section 11, on the fourth mockup

| Item | Where |
|---|---|
| Printer and nozzle at the top, beside filament and profile | Several printers, "The steps from Settings on" (the summary's three lines, as round 5 drew them) |
| The same on the Preview and slicing screens | The same section ("every step from Settings on"; the Preview step names no printer itself) |
| Go: align the specs | This set |
| Answer: Orca's named print settings picked by no user | Profiles, "What the work does" and "Which print settings a profile slices with"; catalog, "Which printer type the parts are sliced for" (gist); catalog differences (the sections on offering print settings gone) |
| Answer: the three values fetched when the screen opens, no extra press | Several printers, "A printer's screen" |
| Answer: Put back from a file takes any configuration file, naming the Onshape group and time; printers never in the file | Editing, "The history" |
| Agent's decisions (approved by the owner Wed 2026-12-16) | "Decided while aligning with the mockup" in editing (a task asks before leaving, the conversion with no way back, the mockup as reference) and in several printers (the list of nozzles, the fitted nozzle preselected, the three values never kept or logged) |

## Decisions made that the owner did not make

- **One name per thing across the set.** "Printer profile" became **printer type** everywhere
  (the mockup's and the owner's word), "process profile" became **print settings** (Orca's name
  for one set kept as the code name in details), "item" kept only for the configuration area's
  items, with **catalog entry** for the catalog's and "filament or profile" for the
  differences', and "the printers' screen" became **the Printers section**. Two names for one
  thing would break the owner's rule.
- **The quality table's rule:** Standard is Orca's own default print settings for the Orca
  printer profile; Draft and Fine the same family's next coarser and finer layer heights;
  where none, the Standard one, and the Settings step says so. It reproduces every name the
  mockup shows and is the only rule Orca's files support for every model.
- **A fitted nozzle the catalog lacks** (an A1 reporting High Flow, a printer type not
  offered) is not offered at the Settings step and gets no "Slice for … instead", though the
  approved decision says the fitted one is always offered: it cannot be sliced for.
- **Supported depends on the model only:** a printer is supported when its model has at least
  one offered printer type; a nozzle never makes it unsupported. Follows from the nozzle being
  chosen per print.
- **The conversion of a profile that named print settings:** Fine for a finer layer height
  than Orca's Standard there, Draft for a coarser, else Standard, the named layer height kept
  as a change. The brief asked what happens; this keeps the one value a user most sees.
- **A configuration file put back is checked as a save** (rules, limits, the slice service's
  check), since a file may be edited by hand; its name and contents never reach the log.
- **The fetch of the three values:** an ask in the printer connector's next sync answer, the
  page's request held up to 15 seconds, a new ability `printer_values`, a line of who asked
  and the outcome; two sentences for a printer connector of before and for no answer.
- **A printer's list of nozzles** holds 1 to 8, unique by size and flow, never empty once a
  report arrived; nozzle changes are printers' history entries ("Added a 0.4 mm standard
  nozzle to Shop H2S.").
- **The summary's words and the Layout line** follow round 5 of the mockup, made the same day
  for section 11.
- **The upload units:** the configuration keeps `upload_units` as built with no screen; the
  wizard guide's open question whether the switch stays is answered: it stays.
- **Two backlog entries added** for what this round defers: "A profile's changes adjusted for
  the nozzle" (the risk the owner accepted) and "Moving a printer connector from the page".

## Mockup sentences corrected in the specs

| The mockup reads | The spec reads | Why |
|---|---|---|
| "penguinslicer-6238-2026-12-15.json was saved after Alex Chen's change of Tue Dec 15, 4:32 pm. It holds the filaments …, with 9 profiles." | "penguinslicer-6238-2026-12-15.json holds the configuration of 6238 (Popcorn Penguins) after Alex Chen's change of Tue Dec 15, 4:32 pm: the filaments PA6-CF, PETG and TPU, with 9 profiles." | The owner's answer: the question names the Onshape group it came from |
| "Changed the settings of Structural." (the history line after Save as profile) | "Changed the settings of Structural of PETG." | One form for the line everywhere, as the profile's own Save writes it; two filaments may each have a Structural |

Sentences the specs add that the mockup does not draw (for the mockup to follow, or the
reviews to check): "Shop needs a restart to take PenguinSlicer's update, so these cannot be
shown."; "Shop did not answer, so these cannot be shown."; "PenguinSlicer does not slice for a
Bambu Lab P1P yet." (a model with no offered printer type); "None of this Onshape group's
filaments fits Shop H2S. Add one with Add a filament in the configuration." (was "under
Filaments", a section that no longer exists); the error report sentences of
`delivery.nozzles_invalid` and `delivery.values_no_answer` in several printers' details.

## What the specs deliberately do not follow in the mockup

- **A printer whose fitted nozzle is outside the catalog, or not offered, is not marked "not
  supported".** The mockup's `unsupportedLine` still has the standings `nozzle_outside` and
  `not_offered` from before nozzles were chosen per print; the specs make such a printer
  supported, with the nozzle not offered and its line on the printer's screen.
- **The mockup's quoted connector names.** Its configuration screens write "The printer
  connector Shop is offline." with no quotation marks, while its Send step keeps the built
  "The printer connector "Alex's house" is offline." The specs quote each screen as the
  mockup has it, so the two forms both stand; one form should be chosen when the build comes
  (listed under "What could not be resolved").
- **Values the mockup invents** (the X1 Carbon's, P1S's and A1's print settings named with the
  H2S's layer heights) are stated in the specs as believed until the quality table is built.
- **The fetched values' answer time** ("about a second") is the mockup's fake; the specs hold
  the page's request up to 15 seconds.

## Checks and their results

- `python3 contracts/scripts/check_user_words.py`, `check_no_old_name.py`,
  `check_to_be_built.py`, run from the worktree's root: **ok**, **ok**, **ok**.
- `wc -l` on the main documents: several printers 400, editing 400, profiles 398, other models
  376, catalog 346 (Sentry 400, not edited). All at most 400.
- Relative links: a script in the scratchpad checked every relative link and anchor of the five
  specs, their details files, the top document and the plan: **0 broken**. Links from other
  documents into these specs: none broken by this work (three broken links in an old review
  record, `reviews/whole-set-check-2.md`, were broken before and are not edited).
- What must be gone, counted in the five specs, their details files and the top document:
  - nozzle names and "kept nozzle": **0**;
  - a profile naming a nozzle or an Orca process profile: **0** in any design body; 9 hits, all
    in the differences sections' "from the text before the mockup rounds", in rule 11's list of
    refused fields, or the catalog entries answer's `processes` (the print settings the quality
    table names, not a profile's choice);
  - "Uploaded files" as a section: **0**; 5 hits say it is not configured there, list it as
    gone, or name the architecture's principle "Uploaded files as hostile input";
  - a filament's colour or place: **0** as a field or control; 13 hits say there is none, list
    it as gone, or name Orca's `default_filament_colour` setting;
  - "Close configuration": **0** in a design body; 2 hits in the differences sections;
  - the breadcrumb line: **0**;
  - the choice about offering print settings: **0**;
  - a Printers section with no Save: **0**.
- Diagrams: none added (the one drafted for the configuration area was cut for the 400-line
  limit).

## What could not be resolved

- **Quotation marks around a printer connector's name** differ between the mockup's
  configuration screens (none) and its Send step (built, with them). The specs follow each
  screen; one form needs choosing before the build, in the mockup and the built sentences.
- **The quality table beyond the H2S** is believed: whether the X1 family (which also serves
  the P1S) and the A1 have three layer heights of one family at 0.4 mm was not counted, so
  Draft and Fine may change nothing on more nozzles than the H2S's 0.2, 0.6 and 0.8 mm.
- **Download and the file chooser inside Onshape's panel** are believed to work (seen in a
  browser tab only); stated as an assumption in editing's details.
- **The Sentry spec** is built and not edited: the new log line `printer_values_asked` and the
  withheld bodies of the two fetch routes are stated in several printers' details and its
  "What this design needs from the others"; whether the Sentry sender's field list needs the
  line named is for the builder to check against the built sender.

## For the owner

- Every profile is now a quality (Draft, Standard, Fine) and changes; the print settings
  come from one table made from Orca's catalog. On the H2S only the 0.4 mm nozzle has three
  qualities; on 0.2, 0.6 and 0.8 mm all three print the same, and the page says so.
- "Printer profile" is now "printer type" and "process profile" "print settings" in every
  document, to keep one name per thing.
- A printer's own screen shows its whole serial number, IP address and access code to any
  user of the Onshape group; this is the one exception to the earlier rule, noted in several
  printers' differences.
- A printer whose reported nozzle PenguinSlicer cannot slice for stays supported; only that
  nozzle is not offered. The mockup still marks such a printer not supported.
- Put back from a file checks the file as a save, so a hand-edited file cannot slip past.
- A configuration saved before this work is converted at first read, keeping each profile's
  layer height as a change; the built-in default's profiles are rewritten the same way.
- The backlog gains "One nozzle of a two-nozzle printer", "A profile's changes adjusted for
  the nozzle" and "Moving a printer connector from the page".
- One open point: whether a printer connector's name is quoted in sentences (the mockup
  differs between screens).
