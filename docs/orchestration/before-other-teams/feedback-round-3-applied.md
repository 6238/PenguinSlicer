# Feedback round 3: what was applied

The owner's feedback from "## 7." to the end of [owner-feedback.md](owner-feedback.md), applied
on Wed 2026-12-16 to the six specs, their details files, the top document
([before other Onshape groups](../../plans/2026-12-15-before-other-groups.md)), the plan's
"Known future work" and [the rulings](rulings-after-review.md), by the items of
[the editor's brief](feedback-round-3-editor-brief.md). Spec names below: E editing an Onshape
group's configuration, G Onshape group profiles, C wider profile catalog, O other Bambu Lab
models, S several printers, Y Sentry.

## By item

1. **"Onshape group" on the page.** E states it once under "What the work does" as a
   requirement and lists the built sentences under "Differences from the code as built"
   (relay: "No printer is paired with this group yet.", "This group already has a printer
   paired.", "This printer is no longer paired with this group."; front server: "You are not
   in that group." / "Choose one of your own groups and try again."; printer connector: "the
   address your group opens PenguinSlicer at"), whole in E's details ("The code today", error
   codes, differences). Quoted sentences reworded: E ("This Onshape group no longer slices
   for…"), C and C details ("None of this Onshape group's filaments fits…"), S ("Another
   printer of this Onshape group is named…"), S details (connector and printer names taken,
   connector unknown, too many connectors, printer not named, printer unknown, no supported
   printer, a target that went, `delivery.not_paired`). G's saved line now names the Onshape
   group by its name ("Everyone in 6238 (Popcorn Penguins) can now choose it."). The plan's
   backlog entry "Renaming "group" to "Onshape group" everywhere else" now keeps only the
   documents, CLAUDE.md, the contracts' prose and code names, and links E's differences.
2. **Files, not a database:** E, section "Differences from the built-in default", paragraph
   "Files, not a database"; the top document's editing section; ruling 7.
3. **The muted line:** E's "The configuration area" now reads only "Shared by everyone in
   6238 (Popcorn Penguins)."; E details (`CONFIG_SHARED_BY`, whatever the source; a Node test).
4. **Put back:** E, "The history", paragraph "Put back"; the choice section and its entry in
   "What the owner must do" are gone. 100 entries, each save's with the Onshape group's
   differences; limits and storage figures changed (about 27 MB at every limit). E details:
   history storage (a document for every save), retention, the document route without "only
   with Put back", tests. Ruling 7.
5. **Differences from the built-in default:** E gains the section "Differences from the
   built-in default" (the rules), a term, a bullet in "What the work does", PenguinSlicer's
   entries in "The history", the conversion in "Older pages, restarts and deploys", "What is
   kept where", a risk in place of "a frozen default", and differences. E details: "The
   built-in default and an entry" (the file, fixed ids, `dropped`, `changes`,
   `default_version`), "An Onshape group's differences, format 2" (shape, merge, rules 7 to
   12, the conversion), reads and saves sending differences, the history merging
   PenguinSlicer's entries, tests. Worked through: C (printer profiles for download, the "No
   longer offered" column for a dropped default entry, the default's printer profile rule),
   G (profiles written as differences; G details "What a save writes"), S's step 5 of the
   plate's target unchanged, Y (slice job's start line names filament and profile as the
   configuration names them). The section "A new Onshape group" is gone; the header names the
   Onshape group always.
6. **Catalog choices settled:** C's two choice sections are gone; "What a profile slices with"
   states that every process profile Orca ships can be chosen; "Which filaments fit a printer
   profile" states that a filament with no High Flow form is offered with standard values, with
   its reason and its risk; the count in "Add a filament" is 109; Terms now explain the three
   kinds of Orca profile for a reader who never saw Orca. "Configuration profile" replaced by
   "profile" in C, C details, E, E details, G, G details and the rulings (ruling 5 says it is
   not used). C details: the fit rule, counts and tests reworded without options.
7. **Filament changes stored in the profile:** G rewritten: no named filament profile, no
   naming choice, no limit of 40, no Filaments list or rename of one, no removal question, no
   sharing, no hidden id, no Sentry name, no slice service name fields; the checked save is one
   adding or changing a profile's changed settings or chosen process profiles; the
   temperature ceiling with its note is the design ("Temperatures"); one value for each nozzle
   flow is the design ("One value for each nozzle flow"); no owner's choice remains. G details
   rewritten to match (`filament_overrides` on the entry; `POST /profiles/check` body; one
   plate configuration field; two error codes in place of four; tests). E: Terms, Filaments
   section, "Saving", identifiers, limits. Y and Y details: names, the slice job's start line.
   Top document: the profiles section and the list of specs. Ruling 2.
8. **G-Flex PETG:** G section "G-Flex PETG, an entry of the built-in default" and its
   differences bullet; G details section of the same name (the entry, which settings carry
   over, the own filament profile kept while pages of before are served); C differences and C
   details (catalog 233, 394 files); E's walk-through; S's example of a filament that does not
   fit (now Bambu PPA-CF on an A1, read from Orca's files); the plan's backlog entry on the
   Send step's preselection gains one sentence. Decisions listed below as questions.
9. **A profile copied into the built-in default:** G section "A profile made on the page,
   shipped with PenguinSlicer" (requirement and check); G details section of the same name
   (the proposed command `python -m penguin_front profile-to-default`, its rules, the
   round-trip test). Ruling 27.
10. **The page explains no Bambu Lab product:** O's "Before adding a printer" is now one
    sentence and a link to the new guide page **"Getting a Bambu Lab printer ready for
    PenguinSlicer"**, whose content is listed in O details "The guide pages". Other page text
    moved the same way: S's "Adding a printer" lost the three sentences on where each value is
    on the printer's screen (now O's link "Where to find these on the printer's screen"); O's
    storage-card refusal lost "a P1S prints only from its card" (the guide page says it); O's
    signed-commands warning lost the screen path (link "How to check"); O's first-prints
    paragraph lost the explanation of calibration (moved to the guide page of first prints).
11. **Short sentences:** P2S line, the believed-model line (now "PenguinSlicer has not printed
    on a Bambu Lab P1S yet. Watch the printer's own screen during its first prints.", renamed
    "the first-prints line" in O, S and S details), the two-nozzle line, O's card refusals and
    amber warning, E's conflict messages and unusable-configuration message, S's removal
    question for a printer connector, S's ending for a print going on a removed printer, S's
    restart ending (spec and details). "PenguinSlicer developers" in C ("What the owner must
    do"), O details (principles), the top document (three places) and ruling 22.
12. **Fault sentences:** O's choice section is gone; O gains "Fault sentences" (fetched once by
    a command at a release and committed, never by a running service; a code with no sentence
    shows today's sentence with the code); the licence question is a risk; O details section
    "Fault sentences", a test, assumptions and differences. Ruling 28.
13. **One owner's choice left:** "What the owner must do" in E, C, G, O and S say no choice is
    left (G, O and S link Sentry's); Y says its choice is the one left; the top document's list
    of specs says so; the rulings' choice section lists Y only.

## Decisions made that the owner did not

Questions for the owner, each kept as the design until answered:

- **G-Flex PETG (item 8).** A user picks "G-Flex PETG", then "Standard", as today. The Settings
  step shows those names; advanced settings' Filament tab reads "Based on Generic PETG". The
  sliced file, the Send step and the relay see Generic PETG's material (PETG) and filament id
  (`GFG99`, not Polymaker's `PMPE20`), so a G-Flex plate prefers a spool reported as Generic
  PETG, as an ordinary PETG plate does. The plate-clear line names "G-Flex PETG". The report of
  sends shows "G-Flex PETG · Standard" beside Generic PETG, read from the slice job's line. The
  settings no profile can change stay Generic PETG's: the filament id, the vendor, the
  recommended range (270 °C, not 240) and any replaced setting the classification does not
  offer (the hole and counter coefficients are candidates). G-Flex PETG then fits every printer
  profile Generic PETG fits, not only the H2S's 0.4 and 0.6 mm nozzles. The own filament profile
  stays in the catalog until pages of before stop being served (they still read today's default
  file, which names it), then leaves with `PMPE20` in the table of names.
- The header names the Onshape group always; "Config: PenguinSlicer default" goes (E).
- PenguinSlicer's entries in a history come from a list of changes kept with the built-in
  default and are merged in by date for every Onshape group, written nowhere per Onshape group
  and never put back (E).
- A field an Onshape group changed replaces the built-in default's field whole (a changed
  profile's `overrides` is the Onshape group's, whatever the default later adds to it); a field
  it never changed follows the built-in default (E).
- An entry the built-in default drops stays in the built-in default's file under `dropped`, so
  an Onshape group whose differences change it or add a profile under it still reads it ("uses
  it", read as that); for every other Onshape group it leaves (E).
- A built-in default entry whose name an Onshape group's own entry holds in the same place is
  left out for that Onshape group. This also keeps the Onshape group a copied profile came from
  showing its own once (E, G).
- Filament order: the differences keep the order last saved; a filament PenguinSlicer adds
  later follows them in the built-in default's order (E details).
- The limits (20 filaments, 20 profiles) count the merged configuration at a save that adds an
  entry; a filament PenguinSlicer adds may take an Onshape group past 20, which then adds none
  until it removes one (E).
- The conversion of the one configuration saved whole today happens in memory at each read
  until the first save, as the earlier design had it, and a built-in default entry the old
  document lacks (G-Flex PETG, if it was saved before Mon 2026-12-14) is not recorded as
  removed, so it appears (E).
- The slice service writes a profile's filament changes under the catalog filament profile's
  own name, so no typed name reaches Orca; the sliced file names the catalog filament (G).
- The copy command writes the profile under the built-in default's filament of the same name
  and catalog filament, else as a new filament; it refuses a name the target filament already
  holds (G details).
- The guide page's name, "Getting a Bambu Lab printer ready for PenguinSlicer", its proposed
  path `docs/guides/bambu-lab-printer-ready.md`, and the wording of every reworded sentence
  above: defaults for the mockup round.
- S's removal question for a printer connector drops "Nobody in … can send to them until they
  are added again." to stay within two sentences; a print going gets its own line under it.

## Not applied, and why

- The quoted sentences "PenguinSlicer reaches a printer only when LAN Only Mode and Developer
  Mode are both on." (O) and "If the print does not start, check that LAN Only Mode and
  Developer Mode are on." (O), and S details' `not_accepting` remedy, name LAN Only Mode inside
  a quoted sentence. They were kept: they say what PenguinSlicer needs and what to do, which
  the owner's rule allows; none explains what the mode does.
- The built quoted sentences "The plate now uses PLA · Standard." (E) and the plate-clear line
  (S) keep "plate", as ruling 20 allows.
- "The group details" (E, E details) stays: it is the built name of the wizard's box, not a
  sentence; the backlog entry on the rename covers code-facing names.
- The figure "about 27 MB" for the history at every limit is calculated (100 × (16 kB + 256
  kB) + 256 kB), not measured.

## The checks

The searches of the brief over the twelve files and the top document: no "group's filament
profile", no "configuration profile" outside ruling 5's statement that it is not used, no "the
people who run" but ruling 22's "never", no "this group" or "the group" inside a quoted
sentence but E's list of the built sentences it rewords, "The owner's choice" only in the
Sentry spec, no "filament profile" naming the removed thing. Every link and anchor of the
twelve files, the top document, the rulings and the plan resolves (a throwaway checker in the
scratch folder: `bad 0`).

```
$ python3 contracts/scripts/check_no_old_name.py
ok
$ python3 contracts/scripts/check_user_words.py
ok
$ wc -l docs/specs/2026-12-15-*-design.md
   399 docs/specs/2026-12-15-editing-a-groups-configuration-design.md
   351 docs/specs/2026-12-15-group-profiles-design.md
   364 docs/specs/2026-12-15-other-bambu-models-design.md
   400 docs/specs/2026-12-15-sentry-design.md
   400 docs/specs/2026-12-15-several-printers-design.md
   354 docs/specs/2026-12-15-wider-profile-catalog-design.md
```
