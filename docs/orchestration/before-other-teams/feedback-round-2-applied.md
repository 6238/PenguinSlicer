# Feedback round 2 applied: what changed

The owner's feedback of Wed 2026-12-16 ([owner-feedback.md](owner-feedback.md), section 6),
applied to the six specs, their details files, the top document, the plan's "Known future
work" and [the rulings](rulings-after-review.md), by the checklist of
[the editor's brief](feedback-round-2-editor-brief.md). Nothing is committed.

Short names below: S several printers, E editing an Onshape group's configuration, C wider
profile catalog, G Onshape group profiles, O other Bambu Lab models, Y Sentry; "-d" is the
details file; "top" is [the top document](../../plans/2026-12-15-before-other-groups.md).

## Item by item

1. **"Onshape group".** All twelve files and top: prose says "Onshape group" in full; each
   main document defines it in one sentence at first use (S Terms, E "The problem", C intro,
   G intro, O Terms, Y Terms, top first paragraph). Titles changed: E, E-d, G, G-d, top
   ("Before other Onshape groups use PenguinSlicer"); link labels to them updated. Anchors
   changed and every link updated: top `#editing-an-onshape-groups-configuration`, G
   `#the-owners-choice-how-an-onshape-groups-filament-profile-is-named-and-kept`. Left as they
   are: file names, code and contract names (`config/<group>.json`, `group`,
   `group_filament_profiles`), titles of other documents and backlog entries ("More than one
   printer for a group", "Permissions inside a group", wizard heading "The current group"),
   the wizard's element "group details", "setting groups", and every quoted sentence a user
   reads, which keeps the built wizard's "this group" / "the group" (as in "This group
   already has a printer paired"). S's printer choice is reworded ("first each supported
   printer of the Onshape group, by name"; "the same whether the Onshape group has one printer
   or several").
2. **Decided choices become the design.** S: "Which printer a plate starts on" now states the
   Layout step's menu on the line of figures; "The order of the Send step's lines" states no
   limit at a home, the place named at the press. Both "The owner's choice" sections and their
   links in "What the owner must do" are gone; S-d's principles and adversaries tables say
   the owner decided. O: the two-nozzle choice section is gone (see 3). O also lost its
   choice "sending to a believed model": the owner's confirmation (a believed model appears
   and is sent to, its caution off the Send step) leaves only option 1; see "Questions".
3. **Two-nozzle printers omitted.** C: "What the catalog holds" gives 57 printer profiles for
   nine models, 150 process profiles under 45 names, 234 catalog filaments with 21 fitting all
   57, and a bullet naming the 21 printer profiles, 48 process profiles and 530 filament
   profiles left out; the two-nozzle selection rule, the main-nozzle offered-list test, the
   risk and the X2D speed figure are gone; files 446 → 395. C-d: counts section, build rules
   (skip `TWO_NOZZLE_MODELS`, list in `skipped`), storage table, process values, one-off slice
   (57, one of the 21), same-name counts (8, 4, 16 over 57), offered-list example, examples,
   tests, assumptions. O: "Which models" (nine of twelve in the catalog; table row "two
   nozzles"), standing `two nozzles`, model rows, "Differences" (today's two-nozzle behaviour
   moved there). O-d: family table loses its two-nozzle column, `TWO_NOZZLE_MODELS` and
   standing `two_nozzles`, the scenario `two_nozzle_idle` dropped. G and G-d: X2D and
   two-nozzle mentions removed from the nozzle-flow choice and the variant mapping. Top:
   short answer, "More printers" section. Backlog entry "Two-nozzle printers" added.
4. **Unsupported printers only in adding and configuration.** S: "supported" defined in Terms;
   the states table gains "In the printer choice" with rows believed model, model not known,
   outside the catalog, two nozzles, the P2S marked Absent; new section "A printer
   PenguinSlicer does not support"; icon counts and printer details say supported printers
   only; the rule for a plate's target skips them; "Added" outcome row. S-d: one `supported`
   function shared by target, both choices, icon and details; states mapping; tests. O: "The
   words for the printer's models" table has the same rows as S's; the first-prints paragraph
   shows at adding and on the printers' screen, never at the Send step (the Send-step line is
   gone). C: "Rows for the printer choice" marks its rows Absent (nozzle not known stays
   greyed); example "Garage H2D" replaced by a P1P 0.2 mm. The icon section otherwise stands.
5. **Message cut.** "...which Bambu Lab model it is." now ends there in S and O; no other copy
   exists.
6. **No "plate" in quoted sentences.** S: blue line ("can print these parts as they are laid
   out"), change table ("The parts are sliced again", "do not fit on Alex's X1C"), Layout line
   of figures ("Shop H2S: 340 × 320 mm, ..."), the plate-clear line renamed **bed-clear line**
   ("Check that the print bed of Alex's X1C at "Alex's house" is clear and PETG is loaded.").
   E: "Back to the plate" button renamed **Close configuration**; "The configuration changed
   after these parts were sliced."; "The parts are now laid out for Shop H2S." G: "Choose
   another profile for these parts."; "Parts set to print with it change to Structural...". O:
   "These parts were sliced for a Bambu Lab H2S...". Kept, with reason: E's "The plate now uses
   PLA · Standard." (built, and E now says this work does not change it); O's "No print plate
   detected." (the printer's own fault sentence, quoted as an example of one).
7. **No distance words for the computer.** S Terms ("on the same network as its printers,
   which reaches them there") and "Adding a printer connector" step 1; E step 1 of "A new
   Onshape group with another printer". Search of all twelve files: no other placing of the
   printer connector's computer.
8. **Removal.** S "The printers' screen": Remove never off, for a printer and a connector,
   online or offline, with what a user sees (leaves the page at once, dropped at next contact,
   print keeps going unfollowed with the card's sentence, connector loses access, clears its
   printers when it next runs, values stay in its settings file meanwhile), History. The
   failure bullet "Removing while a print is going" is gone. S-d: codes
   `remove_while_printing` and `remove_lost_print` and `confirm_lost` gone, new final report
   `delivery.printer_removed`; removal steps 6 to 8 rewritten; contract tables updated.
9. **Robust to restarts and an intermittent network.** S: section "Adding and removing hold
   through restarts and a network that comes and goes" states the requirements and "How it is
   verified". S-d: the store as the one truth across relays, `forget` read from the store at
   each sync, `forget` before additions in one answer (so a removal never undoes a re-add),
   the start gate refusing a removed printer, and a table of required orderings with fakes
   that hold, drop or repeat each request and answer.
10. **Last four characters on the server, no IP address.** S: printers' screen and printer
    details show "Serial number ending 7Q2X"; "What is kept where" rows for the state bucket,
    the relay's memory, Sentry and the page; security paragraph; Differences. S-d: printer
    record `serial_end`, printer object keeps `serial_end` and loses `address`. "Who last
    changed its IP address" stays: the record stores who and when, never the address. Y: the
    Never list ("any part of a printer's serial number, its last four characters included"),
    the planted-values test; Y-d: field lists, never-read fields, planted serial
    `0938PLANTEDSNQZXW` with `QZXW` checked. Top: short answer and "What holds".
11. **Warning of one printer on two connectors.** S printers' screen and the "Added" outcome;
    S risk entry rewritten; S-d rule (same model and `serial_end`, page-side, tested by table)
    and adversary row.
12. **No rollback.** One line in S "The moment this ships" and in S-d's matching section, and
    one in top's several-printers section. Removed from S (the moment this ships, the restart
    bullet), S-d (`403` rollback text, the rollback table row), E ("after an earlier release
    is put back", twice), E-d, G, G-d, C-d.
13. **Per-printer cap, checked.** S risk "The log's size" states the test and the hosted log
    line; S-d "The day's ceiling": the test (one printer at its ceiling cuts nothing of
    another's) and the line `printer_messages_day` *proposed*. Y and Y-d count the early
    warning and the figure per printer. Top's Sentry section says per printer.
14. **The H2S and the model question, left as written.** Locations: S "Risks and what is not
    known", bullet "Model and nozzle come from the printer"; S-d "Load-bearing assumptions",
    row "The printer answers the model question"; O "Risks", bullet "Serial prefixes" (its
    clause "never yet seen answered, not even by the H2S" unchanged; the sentence before it
    lost the H2D Pro's prefix); O-d assumptions row "The printer answers the model question
    with `product_name`".
15. **Backlog entries** in [the plan's Known future work](../../plans/penguin-slicer-plan.md#known-future-work):
    "Renaming "group" to "Onshape group" everywhere else", "Two-nozzle printers", "The word
    check refusing "plate"". Linked from top (first paragraph; "What holds", a new bullet on
    sentences a user reads; short answer), from O and C (two-nozzle), O-d, C-d.

The rulings file: rulings 4, 8, 11 and 12 rewritten; rulings 15 to 19 added (removal,
robustness, the two-connector warning, the per-printer ceiling, no rollback); the list of
choices for the owner updated for S and O.

## Figures and how they were derived

Counted on Wed 2026-12-16 from an Orca 2.4.2 BBL profile tree on this machine (the PenguinCAM
checkout's Orca); this worktree's `slice/` holds only a test fixture. The method was checked
by reproducing the details file's own figures with the two-nozzle models included (48
machine profiles, 198 process, 1,997 filament profiles, 233 aliases, 20 aliases fitting all
78, same-name counts 16, 10, 22). Without the H2D, H2D Pro and X2D: 36 machine profiles of 9
models, 57 printer profiles, 150 process profiles under 45 names (121 fit one model, 27 four,
2 three), 1,467 filament profiles, all 233 aliases kept, 21 aliases fitting all 57, same-name
counts 8, 4 and 16, 395 catalog files, 1,653 flattened profiles.

**Not derived:** the catalog's sizes in bytes without the two-nozzle models (7.9 MB, the
`printer/` 611 kB, the `filament/` 5.77 MB, the format 2 table's 150 kB and 28 kB
compressed). The sentences say "under" the measured figure and that the build records the
real one; no new figure is written.

## Questions section 6 leaves for the owner

- **Sending to a believed model.** O's choice section is gone, on the reading that the
  owner's confirmation settles it as option 1 (option 2 refused sending, option 3 asked at
  the Send step). If the owner meant to keep option 3, the section comes back.
- **The button "Close configuration"** replaces "Back to the plate"; a new label for the mockup
  round.
- **"Bed-clear line" and the words "print bed"** replace the built plate-clear sentence; new
  wording a user reads.
- **Which states count as not supported** was decided here: model not known, outside the
  catalog, two nozzles and the P2S are absent from the main screens; "Nozzle not known" stays
  greyed at the Send step, as a passing state of a printer that may be supported. A P2S is
  sliced for through a printer profile enabled for download.
- **A two-nozzle printer's first report** still sends the Sentry error "model not yet seen"
  (O, "Who learns of it"), so the owner hears that someone owns one.
- **Quoted sentences keep "group"** as the wizard says it ("Another printer of this group is
  named Garage H2S."); the backlog entry on the rename says the page's words are a separate
  decision.

## Kept although a search finds them

- "two nozzles", "H2D", "X2D": only where the text says they are left out, in O-d's list of
  sources as read, and in C-d's counts of Orca's whole tree, which the build must recognise
  to skip; the top document's Orca release note naming the H2D.
- "IP address": the typed field, the settings file, the printer connector's own screen, the log
  bucket's stated exception, and sentences that say none is shown.
- "beside", "near": none places the printer connector's computer.
- "Remove is off" (E): only "for the only filament", unrelated to printers.
- "rollback": the one line per place named in item 12.
- "no longer": quoted sentences and the defined term "no longer offered" only.

## The checks

- `python3 contracts/scripts/check_no_old_name.py`: `ok`
- `python3 contracts/scripts/check_user_words.py`: `ok`
- `wc -l` on the six specs: E 398, G 399, O 352, Y 400, S 400, C 400.
- Every link with an anchor into the edited files, from every Markdown file of the worktree:
  0 broken.
