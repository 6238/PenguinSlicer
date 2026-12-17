# Feedback round 4: the fixes after the first review round

Written Thu 2026-12-17, Pacific time, by the fixer of
[the brief](feedback-round-4-fixes-brief.md), after
[the owner's read](reviews/feedback-round-4-owners-read-review.md) (20 findings) and
[buildability](reviews/feedback-round-4-buildability-review.md) (16 findings). The documents
changed: [the plan](../../plans/2026-12-15-before-other-groups.md), the five specs and their
details files in `docs/specs/`, and one entry of
[Known future work](../../plans/penguin-slicer-plan.md#known-future-work). The Sentry design
and the mockup were not touched; no product code changed.

## The terms, as the rulings fix them

| Term | Meaning, everywhere |
|---|---|
| printer type | A Bambu Lab model, as the page's Printer and Printer type menus list it ("Bambu Lab H2S"); nine in the catalog |
| Orca's printer profile | Orca's description of one model with one nozzle size ("Bambu Lab H2S 0.6 nozzle"); never on the page |
| a printer type and nozzle | What parts are sliced for; in code the two fields Orca's printer profile and a flow. "57 nozzles across nine printer types" counts them |
| Orca print settings | Orca's named set of settings, always with "Orca" ("0.30mm Standard @BBL H2S 0.6 nozzle"); the quiet line names which were taken |
| a setting | One value; "a filament setting" one of a filament profile's |
| changes | What a profile holds |
| advanced settings | The screen; its tabs keep their page names, Print settings and Filament |
| single-nozzle model | A model that is not a two-nozzle printer |
| printer type for download | A printer type added under For download, with the nozzle a new plate starts with; at most one entry per printer type |

## The owner's read: each finding

1. **Preview step names no printer.** Fixed in several printers: the slicing card and result
   add no printer line of their own; the summary above them names it.
2. **No printer and For download.** Several printers now states once what the Settings step
   lists: with printers, the supported printers then the entries under For download; with no
   supported printer, **Printer type** with every printer type (the nine models). An entry is a
   printer type with the nozzle a plate starts with, one per printer type, its row reading the
   model alone in both menus, its nozzle preselected. The catalog's paragraph is a gist and a
   link. "None. Add a printer type to slice for a printer PenguinSlicer does not send to." is
   quoted in the Printers section.
3. **"Printer type" two ways; "with one nozzle" two ways.** By the ruling, printer type is a
   model everywhere; Orca's printer profile is named as such; "single-nozzle models" replaces
   "models with one nozzle"; "for one model and nozzle size" for Orca print settings.
4. **"Print settings" two ways.** "Orca print settings" for the named set; "settings" (334
   settings) for single values; the tab name kept as the page's label.
5. **Download and the file chooser in Onshape's panel.** A risk in editing's main document,
   with the owner's evidence: Download works as the sliced file's download does (seen); the
   file chooser is believed and tried during the build; a browser tab is the fallback.
6. **Only unsupported printers read "no printer".** New words: Settings step "For a download.
   PenguinSlicer cannot send to this Onshape group's printers yet."; Send step "PenguinSlicer
   cannot send to this Onshape group's printers yet." / "Each printer's line in the
   configuration says why."; the icon keeps "No printer" (it counts printers it can send to)
   with the first sentence above in its details.
7. **Fitted nozzle outside the catalog.** The printer stays supported; its row in the Printers
   section reads model, state and count of nozzles; the catalog says the mockup's line-only
   rows are of an earlier text.
8. **Put back from a file.** The spec's question stands over the mockup's (said in the text);
   a second example for another Onshape group's file: "Replace the filaments and profiles of
   6238 (Popcorn Penguins) with those in this file? Printers stay as they are. The History
   keeps what is replaced.", button **Replace**, its own entry line.
9. **Design target for filaments.** Rule 2 of the area: designed for fewer than 10, most often
   fewer than 5; up to the limit of 20 the list and the menu scroll in place.
10. **"On it now" for a printer not connected.** "last reported by Alex's X1C" (grey) on the
    Settings step, "Last reported by Alex's X1C: …" on the Send step, "Last reported by
    Alex's X1C" on the printer's screen; fitted is defined as last reported.
11. **Go back on the Send step.** Each row of the change table that asks for work offers
    **Go back to Shop H2S**.
12. **Icon word for one printer.** "Nozzle not known", grey, named as the one word added to the
    built icon.
13. **Add a filament asks before leaving.** Rule stated for tasks and the section Add a
    filament ("once a box is ticked or a word typed"); the catalog repeats it at Add.
14. **Approved decisions.** The sections "Decided while aligning with the mockup" are removed
    from several printers, editing and profiles; each decision is stated in its body as
    design. Profiles' three agent decisions are design too (the quality rule, both flows
    always shown, Orca's values for the plate's printer type and nozzle).
15. **History.** The spec's "Changed the settings of Structural of PETG." is said to stand over
    the mockup's; Download on an entry that is not a save gives the newest save at or before
    it, now in the main document.
16. **Terms before definition.** The plan defines the offered list at first use, defines
    printer type, Orca's printer profile and Orca print settings in its catalog section, and no
    longer says "process profile"; editing writes "not counted among the 100 entries kept".
17. **Document map; one table's rows thrice.** The plan's list of specs says what to read
    before each, editing first. Several printers' table of states names the model rows and
    links to the other-models and catalog tables for their words.
18. **Size not measured.** "calculated at about 175 kB, not yet built".
19. **Differences bullet.** "today the line reads …".
20. **Plate-clear line.** "Check that the plate of Alex's X1C (printer connector Alex's house) is
    clear and PETG is loaded." No quotation marks around a printer connector's name in any
    quoted sentence of the main documents.

## Buildability: each finding

1. **Quality rule on the 0.4 mm nozzles.** By the ruling: Standard is the default Orca's
   printer profile names; Draft and Fine are Orca's general-purpose sets at the next thicker
   and thinner layer height, whatever the family word. Decided beyond the ruling:
   general-purpose is every family but "Strength" and "High Quality"; at a tie Standard's
   family wins. H2S rows seen in Orca 2.4.2's files and printed (0.6 mm: Draft as Standard,
   0.30mm Standard, Fine 0.24mm Balanced Quality); other printer types believed, the table made
   and checked while building, with its test. No full table in a main document.
2. **Conversion changes what the defaults print.** The requirement is the outcome: each
   built-in default profile slices as before on the H2S 0.6 mm High Flow nozzle, G-Flex PETG's
   equality test still passing; the conversion keeps every differing value as a change. Under
   the rule above, Structural, Mount, PLA Standard and G-Flex PETG's Standard become Fine
   (exact), Draft becomes Standard (exact). **Pulley** (0.18mm Balanced Quality) is the one
   exception: layer height is not a change a profile holds (ruling 3) and no word reaches
   0.18 mm on that nozzle, so it prints at 0.24 mm; stated in both specs' risks.
3. **A change out of range on another nozzle.** Layer height and line widths follow the nozzle
   and the quality and are never a profile's changes (list settled while building); Save as
   profile says so; any other change the slice service's check refuses for the printer type
   and nozzle shows "Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab A1
   takes at most 12000 mm/s². Choose another nozzle or profile." with Next off (the A1's limit
   seen in Orca's printer profile). The same check, not the table's static bounds, replaces the
   mockup's bed-temperature sentence at the Send step, which had no source. A real-Orca slice
   of each built-in default profile on the H2S's 0.2 and 0.8 mm nozzles is added. The backlog
   entry names the layer height case.
4. **Fetching the three values.** By the ruling: the wait is to the printer connector's next
   contact (about a second idle, up to about ten seconds while one of its printers prints,
   every 10 s as built); four cases, the fourth "Shop did not answer." with **Try again**,
   covering a restart, a two-relay deploy and an older printer connector; never retried by the
   server. Details: see the several printers details.
5. **Two-part Save.** The main document uses the built change's words with names and says what
   the form shows when the first part is saved and the second refused; a repeated Save is
   recognised. The details map every built state, result and refusal.
6. **Nozzles as a whole list.** The page sends the nozzles added and removed; both of two
   additions hold and each history line is true.
7. **History entry identifier.** One maker, the relay, in the save identifier's form.
8. **Format 1 shapes.** Each has a sentence and a test in the editing details.
9. **Sentry and free text.** The fetched and added values are counted among the values in hand
   while they pass; the relay contract's section on what the Sentry sender reads gains it; the
   planted-values test raises an exception holding them.
10. **The relay's model check.** Removed; the relay checks only what it can know.
11. **Security bullet.** Reworded to what holds: any Orca print settings a slice names must be
    a catalog entry fitting its Orca's printer profile; the front server writes `quality` from
    the merged configuration.
12. **A null flow in the list.** Written as standard.
13. **0.2 mm standard only.** Cited as read in Orca's source (`Plater.cpp`, on the web),
    believed; Orca's files carry both flows.
14. **Panel risk.** As owner's-read 5.
15. **File name and file limit.** The file's name is held to the names' character rule; the
    file may be 300 kB with its configuration at most 256 kB.
16. **Catalog entries route.** Bound raised to 57.

## Decisions beyond the rulings

- General-purpose Orca print settings exclude "Strength" and "High Quality"; Standard's family
  wins a tie (needed to make the rule determinate and the five 0.24 mm defaults exact).
- Pulley prints at 0.24 mm after the conversion (the rulings on conversion and on layer height
  cannot both hold for it).
- One entry per printer type under For download; its refusal becomes "Bambu Lab X1 Carbon is
  already under For download." and its removal question "Remove Bambu Lab X1 Carbon from For
  download?".
- An older printer connector's fetch falls under "no answer" (the ruling's list), so the
  "needs a restart" sentence for the fetch is gone.
- The icon keeps "No printer" when an Onshape group's only printers are not supported.
- Another Onshape group's file is put back with **Replace** and its own question and entry.
- A sample profile (Structural) is shown at quality Fine with "0.24mm Balanced Quality @BBL
  H2S 0.6 nozzle", as the conversion makes it; the quiet-line example for a word with none is
  Draft on the 0.6 mm nozzle.
- The plan stays over 400 lines (about 650): it is the top document with no details file, and
  the previous editor did not count it; cutting it is not a finding of either review.

## Mockup sentences and screens that differ from the specs

For the mockup to follow (the specs' words stand):

- Quotation marks around a printer connector's name: the printer details' row line for an
  offline printer connector (`#setup=several&s=details-row`, the icon's details), the
  plate-clear line (`#setup=several&s=send-free`), the Not connected amber line
  (`#setup=several&s=send-notconn`), in `js/wizard.js` lines 134, 468 and 583.
- `#setup=one&s=history-file`: the question that names no Onshape group.
- `#setup=several&s=history-putback`: "Changed the settings of Low fan."
- `#setup=several&s=send-settings`: the bed-temperature sentence, replaced by the check's.
- `#setup=several&s=printer-offline` and the Settings step: "On Alex's X1C now" for a printer
  not connected.
- `#setup=several&s=printers-unsupported`: "Shop A1" and "Old P1P" drawn as not supported.
- The quiet line "…Orca has only these for a 0.6 mm nozzle, so Fine changes nothing here." and
  the X1 Carbon's sample names.
- The For download refusal for a second entry of one printer type.

## What the details files gained

Proposed names for the builder, each marked *proposed*: a route for the page to ask the slice
service's check of a profile on a printer type and nozzle, and its error code
`slice.setting_past_printer_limit`; a `follows_nozzle` list (layer height, line widths); the
printer form's `PATCH` with `nozzles_added`, `nozzles_removed` and a `save` id; a
`replaced_from_file` history line beside `put_back_file`; the sync answer's field
`values_asked`; a table from every built connection-change state, result and refusal to its
sentence; a test for each of the four format-1 shapes. A connection change keeps its built
`other_serial_end` (four characters); an addition carries none.

## Checks

- `check_user_words.py`, `check_no_old_name.py`, `check_to_be_built.py`: ok, ok, ok.
- Lines: several printers 399, editing 400, catalog 352, profiles 400, other models 376. The
  plan is 645 (see the decisions above).
- Relative links and heading anchors in every changed document (the plan, the five specs, the
  five details files, the backlog): 0 broken.
- Counts across the plan, the five specs and their details: "printer type" 242 (each read for
  its sense: a model, or "printer type and nozzle"); "Orca's printer profile" 55; "Orca printer
  profile" 0; "Orca print settings" 105; bare "print settings" 2, both "Orca" broken across a
  line; "process profile" 6, each a quote of contract text or a code-mapping row naming
  Orca's own word; "single-nozzle" 7; "models with one nozzle" 0; "Decided while aligning" 0;
  "overruled" 0; a printer connector's name in quotation marks 0 (2 matches are a format
  string and a web search's text).

## What remains open

- The limits the slice service's check holds for each Orca's printer profile, and whether
  Orca refuses or clamps a value past them: settled while building (believed).
- The quality table beyond the H2S: made and checked while building.
- The file chooser inside Onshape's panel: tried during the build.
- The mockup sentences listed above, for the mockup to follow.
- The plan's length over 400 lines.
- Not reviewed again here: the fixes come before the second, fresh review round.

## For the owner

- "Printer type" now means a model everywhere; "Orca print settings" is Orca's named set;
  Orca's printer profile never shows on the page.
- Draft and Fine are Orca's general-purpose sets at the next layer heights, any family but
  Strength and High Quality: on the H2S's 0.6 mm nozzle Fine is 0.24mm Balanced Quality.
- Converted, five built-in profiles slice exactly as today; **Pulley prints at 0.24 mm, not
  0.18 mm**, since layer height is no longer a change a profile holds.
- A profile change a nozzle does not allow is named at the Settings step, Next off.
- One entry per printer type under For download; with no printer, every printer type is in
  the menu.
- Another Onshape group's file is put back with Replace and its own question.
- The approved decisions are stated as design; their sections are gone.
