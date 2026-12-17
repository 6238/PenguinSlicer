# Feedback round 4: the fixes to the second review

Written Thu 2026-12-17 01:02 PT by the fixer of
[the second review](reviews/feedback-round-4-second-review.md), to
[its brief](feedback-round-4-second-fixes-brief.md). Changed: the top document
[before other Onshape groups](../../plans/2026-12-15-before-other-groups.md), the five specs and
their details files in `docs/specs/`, and one backlog entry of
[the PenguinSlicer plan](../../plans/penguin-slicer-plan.md) ("A profile's changes adjusted
for the nozzle", which said "quality word"). The Sentry design and `docs/mockups/` were not
touched. No product code changed.

Short names, as the review's: `plan`, `printers`, `editing`, `catalog`, `profiles`, `models`,
and `<name>-details`.

## The findings, each with what was done

1. **Pulley's change to 0.24 mm.** Fixed at its cause by the brief's ruling on the table of
   layers. Three candidates give Thin, Medium and Thick in order of layer height; more than
   three, Medium is Orca's default and Thin and Thick its neighbours; fewer, a missing word
   takes Medium's set and the quiet line says so. Checked in Orca 2.4.2's installed files: the
   H2S 0.4, 0.6 and 0.8 mm nozzles have exactly three candidates each, the 0.2 mm nozzle two.
   On the 0.6 mm nozzle Pulley (0.18) becomes Thin, Structural, Mount, PLA Standard and G-Flex
   PETG's Standard (0.24) Medium, Draft (0.30) Thick: all six convert exactly. The Pulley
   exception, its risk lines and its odd test are gone from `profiles`, `profiles-details`,
   `editing` and `editing-details`. The H2S rows are rewritten as seen.
2. **A save refused for another printer's limit.** A save is never refused for a printer's or
   a nozzle's limit. The save sends `POST /profiles/check` with `printers` empty, so the check
   holds names, forms and the table of settings' bounds only. A printer's limit is checked only
   for one printer type and nozzle: at the Settings step, at the Send step's change of printer,
   and at the slice. The two details files now agree. A `422 front.configuration_invalid` on a
   save from a screen stays a failure of the service, since the page holds the same bounds as
   typed. A file put back gets `front.configuration_file_invalid` with `why` `"value"`, read as
   "<file> holds a value PenguinSlicer does not accept, so nothing was put back." over the
   check's own sentence. Tests named: `test_save_never_checks_printer_limits` (front server),
   `POST /profiles/check` with no printer (slice service), and both of a file's refusal
   sentences (wizard).
3. **The conversion's requirement against its exception.** Moot under 1. The requirement
   reads "without exception, Pulley included" in `editing`, with its test
   `test_converted_default_profiles_slice_as_before` in `editing-details`. That test holds the
   G-code equal but for the lines naming the profiles. `profiles-details`' table gives every
   row "None" for changes carried.
4. **The offered list defined two ways.** The catalog's definition stands everywhere: the
   file names the catalog entries not offered, each with its reason, and every entry it does
   not name is offered. `plan` now follows it (the summary bullet, the catalog paragraph, "the
   search, and what is offered"). "Goes into", "taken off", "stands in" and "the list drops
   it" became "is listed there" or "no longer offered" in `catalog`, `catalog-details`,
   `profiles-details` and `plan`. The details' Terms row says what the file's two lists hold.
5. **Draft and Standard as a quality and a profile.** Removed by the ruling: the choice is the
   profile's **Layers** (Thin, Medium, Thick). `profiles`' Terms add one sentence: a profile's
   name and its Layers are independent ("the built-in profile Draft has Layers Thick").
   `profiles` drops the invented profile "Quick" from the quiet line's example. "Renamed the
   profile Draft of PETG to Quick." stays in `editing` as an ordinary rename example.
6. **A row under For download.** In the Printers section the row reads the model and its
   nozzle ("Bambu Lab X1 Carbon, 0.4 mm standard nozzle"), as the mockup draws it. The menus
   on the Settings and Send steps read the model alone. Changed in `printers`,
   `printers-details` and `catalog-details`.
7. **The unreachable limit of 10.** 10 stays as the document's bound only. **Add a printer
   type for download** is off once every printer type PenguinSlicer offers is there, with the
   tooltip "For download already holds every printer type PenguinSlicer offers." (*proposed*
   `DOWNLOAD_ALL_ADDED`, with a wizard test). Changed in `editing`, `editing-details`,
   `catalog`, `catalog-details`, `printers` and `printers-details`.
8. **Two routes marked proposed.** The marks on `GET /api/printer/printers/<id>/values` and
   `POST /api/connector/printer-values` are dropped in `printers-details`.
9. **A file's own claim of what it holds.** The configuration file no longer carries
   `summary`. The page sends the file's differences to *proposed* `POST
   /api/configuration/file-preview`, which runs the same rules, limits and check as the save,
   merges over the built-in default, writes nothing, and answers the filaments and the count
   of profiles. The question is built from that answer. `group_name`, `by` and `at` stay the
   file's own record of where it came from, and decide nothing. Tests: a heading that claims
   other filaments shows only what the differences give. Also stated in `editing`'s Put back
   from a file and its Security section.
10. **Small disagreements.**
    - (a) `models`: "in its row in the Printers section in place of its model, state and count
      of nozzles".
    - (b) The Send step's "Last reported by Alex's X1C: 0.6 mm High Flow" for a printer that is
      not connected is kept in the spec and listed below for the mockup.
    - (c) A printer's line under its title names its printer connector's outage, as the mockup
      does: "Printer on Alex's house (offline since 9:12 am) · …" (`printers`, and
      `printers-details` with a wizard test).
    - (d) A filament added always names its profiles, as the mockup's entries do: "Added the
      filament Generic PETG, with the profile Standard.", "…with the profiles Structural and
      Draft." The history line gains `profiles`, and the built-in default's `changes` example
      carries it (`editing`, `editing-details`).
11. **The grammar of "Orca's printer profile".** Corrected across the set: "four of Orca's
    printer profiles for the H2S", "48 of Orca's printer profiles for Bambu Lab", "each of
    Orca's printer profiles", "one set of Orca print settings", "150 sets of Orca print
    settings". Where the term was already given in the same sentence, it became "that printer
    profile".
12. **`printerType` returning a pair.** Renamed *proposed* `printerTypeAndNozzle(model,
    nozzle)`, with the reason *proposed* `printer_type_and_nozzle_not_offered`, at every use in
    `catalog-details`.

## Decisions beyond the rulings

- **Layers is a word of the profile, written `layers` with `"thin"`, `"medium"` and
  `"thick"`.** The table is `layers-table.json` (*proposed*), with flags `thin_as_medium` and
  `thick_as_medium`. The history line kind is `profile_layers`, the slice job's line field
  `layers`, and the catalog entries answer's field `layers`. In sentences the word is
  lowercase ("Changed the layers of Structural of PETG to Thin.", "It takes Structural's
  layers, Medium, …", "They follow the nozzle and the layers.").
- **The default when it is not a candidate.** The A1 0.6 mm nozzle's default is "0.30mm
  Strength". The default then stands for the candidate at its layer height, else the nearest,
  the thinner on a tie. Ties at one height: the default's family wins, then the first by
  name. A candidate the offered list names is not a candidate.
- **The fewer-than-three rule.** Medium is the default, the other set is Thin or Thick by its
  height, and a missing word takes Medium's set, which is always the nearest. The quiet line
  now reads "Orca has nothing thinner for a 0.2 mm nozzle, so Thin prints as Medium here."
  The example uses Pulley on the H2S 0.2 mm nozzle, a real case.
- **The conversion's fallback.** A format 1 `process` the catalog lacks gives `"medium"`, and a
  tie in nearest layer height goes to Medium. A test of an Onshape group's own profile on a
  set no word names replaces the Pulley test.
- **A file refused by the check is the user's to act on.** It uses
  `front.configuration_file_invalid` with `why` `"value"`, not the service's failure: the file,
  not a screen, caused it.
- **A profile's advanced settings' first line** reads "Based on Orca's print settings for
  this profile's layers on the printer and nozzle chosen." The earlier "chosen at the Settings
  step" said that the Layers is chosen there, which it is not.
- **No main document narrates the renaming.** `profiles`' and `profiles-details`'
  sections "Differences" record that "Quality" (Draft, Standard, Fine) is gone for Layers. The
  body states only the design.

## Where the mockup must now follow the specs

Mockup screens are given by address, `#setup=<setup>&s=<screen>`.

1. **Every screen showing a profile's quality** reads **Layers** with Thin, Medium or Thick:
   - `#setup=one&s=profile` and `#setup=one&s=profile-adv`: the field "Quality" becomes
     "Layers", with its menu Thin, Medium, Thick.
   - `#setup=one&s=filament` and every filament's section: the rows read "Structural … ·
     Medium", "Pulley … · Thin", "Draft … · Thick", and an added filament's "Standard" reads
     Medium. The mockup's data gives the built-in profiles Standard, Fine and Draft.
2. `#setup=one&s=adv-save`: "It takes Structural's layers, Medium, and serves every printer
   and nozzle." Also the line "Layer height and line widths are not saved. They follow the
   nozzle and the layers."
3. `#setup=one&s=add-profile`: "The new profile starts with the layers and changes of
   Structural. Change them on its screen."
4. `#setup=one&s=profile-adv` (Print settings tab): "Based on Orca's print settings for this
   profile's layers on the printer and nozzle chosen."
5. `#setup=one&s=settings-fine` and `#setup=one&s=settings-only` (any setup): the quiet line follows the
   table of layers. On the H2S 0.6 mm nozzle Medium is "0.24mm Balanced Quality @BBL H2S 0.6
   nozzle", Thin "0.18mm Balanced Quality…" and Thick "0.30mm Standard…". The missing-word
   form reads "Orca has nothing thinner for a 0.2 mm nozzle, so Thin prints as Medium here." in
   place of "Orca has only these … so Fine changes nothing here.". The mockup's table of
   layers (`PS.ORCA_LAYERS`) and its "Strength" family for the A1 0.6 mm nozzle follow the
   rule.
6. Every history list (`#setup=one&s=history-file`, `#setup=several&s=history-putback` and the
   other History screens): "Changed the layers of <profile> of <filament> to <word>."
   - Every "Added the filament X." names its profiles: "Added the filament G-Flex PETG, with
     the profile Standard.", "Added the filament Black PPA, with the profile Standard.",
     "Added the filament Silk Blue, with the profile Standard."
7. `#setup=several&s=printers`: the tooltip of **Add a printer type for download** is "For
   download already holds every printer type PenguinSlicer offers.", shown once all nine are
   there, not "For download holds at most 10 printer types." at 10. The rows already read the
   model and its nozzle, as the specs now say.
8. `#setup=several&s=send-notconn`: under the printer choice, "Last reported by Alex's X1C:
   0.6 mm High Flow" in place of the "On … now" line.
9. `#setup=one&s=history-file` and the question for another Onshape group's file: the
   question's filaments and count are worked out from the file's differences. The words stand
   as `editing` quotes them, over the mockup's, which name no Onshape group (already listed by
   the first fixes).
10. A file the check refuses (no mockup screen): "penguinslicer-6238-2026-12-15.json holds a
    value PenguinSlicer does not accept, so nothing was put back." over "Structural of PETG:
    Nozzle temperature must be at most 350, not 2400."

`#setup=several&s=printer-offline` ("Printer on Alex's house (offline since 9:12 am) · …")
and `#setup=several&s=history-putback` ("Added the filament PA6-CF, with the profile
Structural.") already agree with the specs now.

## The checks

- `python3 contracts/scripts/check_user_words.py`, `check_no_old_name.py`,
  `check_to_be_built.py`, from the worktree's root: **ok, ok, ok**.
- `wc -l` of the five main specs: several printers 400, editing 400, catalog 355, profiles
  400, models 376. All at most 400.
- Every relative link in the eleven changed documents resolves, heading anchors included. A
  script reported 9 anchors into the PenguinSlicer plan as missing
  (`#one-nozzle-of-a-two-nozzle-printer`, `#plate-in-the-users-words`). Both are explicit
  `<a id>` anchors in the plan's backlog table, so the links work.
- **Searches across the set** (the plan and the five specs with their details files):
  - "quality" naming the choice of layers: **0**. The 2 hits left are the two "Differences"
    lines that record the old choice as gone. "Balanced Quality" and "High Quality" remain as
    Orca names.
  - "Draft", "Standard" and "Fine" naming the choice: **0**. What remains are profile names
    (Draft, Standard), the flow "standard", Orca's set names and family words, and the two
    "Differences" lines.
  - The Pulley exception: **0**. "Pulley" remains 8 times, as a profile name and in
    statements that it converts exactly.
  - "offered list" in the opposite sense: **0**. Every definition (plan, catalog,
    catalog-details) says the file names what is not offered. "Goes into", "taken off" and
    "the list drops it": 0.
  - `printerType` and `printer_type_not_offered`: 0.
  - "an/one/each/four/48 Orca's printer profile(s)", "an Orca print settings", "one Orca
    print settings": 0.
  - "quality" anywhere else in the repository's documents outside `docs/orchestration`, the
    Sentry design and the mockup: 0. The contracts hold Orca names only.

## What remains open

- The table of layers beyond the H2S is believed until made and checked while building. The
  A1 0.6 mm nozzle's Medium, under the "default not a candidate" clause, is the first row to
  check.
- Which printer limits the check holds, the list of settings that follow the nozzle, and the
  file chooser inside Onshape's panel stay the builder's, as before.
- The mockup is not changed. The list above is for the build's pictures and words.

## For the owner

- **The choice of layers is renamed: "Quality" (Draft, Standard, Fine) is now the profile's
  Layers (Thin, Medium, Thick).** It is the orchestrator's decision, made so that it no
  longer reads like the profiles named Draft and Standard. It is yours to overrule.
- With the new rule every built-in profile converts exactly: Pulley stays at 0.18 mm (Thin),
  Draft is Thick and the others are Medium. On the H2S 0.6 and 0.8 mm nozzles, Medium is not
  Orca's default.
- A save is never refused for one printer's limit. Limits are checked at the Settings step,
  for the printer and nozzle chosen.
- A file put back shows what its contents hold, worked out from them, not what the file
  claims.
- Under For download, a row names its nozzle. Add turns off once all nine printer types are
  there.
- A filament added in the history always names its profiles.
- Nothing is left for you to choose in the specs.
