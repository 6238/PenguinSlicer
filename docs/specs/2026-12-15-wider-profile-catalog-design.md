# The wider profile catalog: design

PenguinSlicer slices for one printer today: the Bambu Lab H2S, always as if its nozzle were
High Flow. This design widens the profile catalog to every printer, filament and Orca print
settings Orca 2.4.2 ships for the Bambu Lab single-nozzle models, for the standard and the
High Flow nozzle. It says which printer type and nozzle the parts are sliced for, which
filaments fit them, and how an Onshape group (the Onshape company or classroom whose users
share one configuration and its printers) finds the dozen or so filaments it uses among 233.
How Orca presents this choice is in [the research note](../research/2026-12-15-how-orca-presents-profiles.md).
What the builders need is in [the details](2026-12-15-wider-profile-catalog-design-details.md);
the screens' look and words are [the mockup's at its fourth round](../mockups/before-other-groups/README.md);
where a sentence quoted here differs, it stands over the mockup's.

## Terms

Orca describes a print with three kinds of profile, each one of its files: one for the
printer, one for the filament and one for how to print. PenguinSlicer takes them as
they are and names them so:

- The **profile catalog** is the set of Orca's Bambu Lab profiles the slice service can slice
  with, built again from Orca's files when an Orca version is taken.
- A **printer type** is a Bambu Lab model as the page's menus list it ("Bambu Lab H2S"). A
  **single-nozzle model** is one whose printers have one nozzle, not two.
- A **nozzle** is a size and a **flow**, "standard" or "High Flow"; a printer's **fitted**
  nozzle is the one it last reported. Parts are sliced for a printer type and a nozzle, which
  the page writes "Bambu Lab H2S, 0.6 mm High Flow nozzle" (a 0.2 mm nozzle, and every nozzle
  of a model with one flow, reads "standard").
- **Orca's printer profile** is Orca's description of one model with one nozzle size ("Bambu
  Lab H2S 0.6 nozzle"); it never appears on the page.
- A **filament profile** is Orca's filament settings (temperatures, fan, flow limit) for one
  filament on those of Orca's printer profiles it is written for. A **catalog filament** is what
  Orca's filament page shows as one row: every filament profile of one name ("Bambu PETG HF").
  An Onshape group's **filament** is what the Filament menu lists ("Black PETG"); it names one
  catalog filament.
- **Orca print settings** are Orca's named set of settings for printing with one of Orca's
  printer profiles: layer height, speeds, walls. The page shows the whole name, "0.30mm
  Standard @BBL H2S 0.6 nozzle". A **setting** is one value (wall loops, layer height).
- A **profile** is what the Settings step's Profile menu lists (Structural, Draft), the page's
  one use of the word: PenguinSlicer's, not Orca's, a name, a purpose, its Layers (Thin,
  Medium or Thick) and its changes, serving every printer type and nozzle
  ([Onshape group profiles](2026-12-15-group-profiles-design.md#terms)).
- The **table of settings** is the list of settings a user may change in advanced settings,
  with their bounds, which the page reads from the slice service.
- A **catalog entry** is one profile of the profile catalog (Orca's printer profile with a
  flow, a filament profile or Orca print settings). The **offered list** is the file in the
  repository that names the catalog entries PenguinSlicer does not offer, each with its
  reason; every entry it does not name is offered. An entry it names is "listed there" and
  "no longer offered"; nothing is ever "taken off" or "put into" it in another sense.
- A catalog entry an Onshape group's configuration names is **no longer offered** when the
  offered list names it, or the built-in default has dropped it and the Onshape group keeps
  it; it still slices either way. It is **lost** when the profile catalog no longer
  holds it.

## The problem

- **One model, one flow.** The catalog holds four of Orca's printer profiles, the H2S's, 137 filament
  profiles and 16 sets of Orca print settings, and its build forces every one to High Flow. The
  owner's 0.4 mm standard nozzle, an A1 or an X1 Carbon cannot be sliced for, and since
  printer delivery refuses a send for a nozzle the parts were not sliced for, every send to a
  standard nozzle is refused.
- **27 H2S filaments are missing** because they have no High Flow form. All are addnorth's.
- **Orca 2.4.2 ships far more:** 48 of Orca's printer profiles for Bambu Lab (12 models, four
  nozzle sizes each), 198 sets of Orca print settings and 1,997 filament profiles.
- **Nothing notices a lost catalog entry.** The Onshape group meets it as a refused slice.

## What the work does

The catalog holds Orca 2.4.2's Bambu Lab profiles for every single-nozzle model, all offered
unless the offered list says otherwise. The parts are sliced for the chosen printer's printer
type and the nozzle chosen at the Settings step; a profile's Layers takes its Orca print
settings there by one table. An Onshape group adds a filament by searching. A lost catalog
entry, and a filament that does not fit, are marked before a slice.

## What the catalog holds on Orca 2.4.2

Counted from Orca's profile files on Tue 2026-12-15 and Wed 2026-12-16.

- **Nine printer types with 57 nozzles between them.** Seven have a standard and a High Flow
  form of the 0.4, 0.6 and 0.8 mm nozzles and a standard 0.2 mm one; the A1 and A1 mini have
  four standard ones. These are the sizes and flows a printer's list of nozzles is chosen from
  ([several printers](2026-12-15-several-printers-design.md#a-printers-screen)). Orca's files
  carry both flows for the 0.2 mm nozzle too; that it is standard only is read in Orca's
  source (`Plater.cpp`, read on the web), so believed.
- **The models with two nozzles are left out:** the H2D, H2D Pro and X2D's 21 nozzles, 48
  Orca print settings and 530 filament profiles, so nothing is sliced or downloaded for them
  ([one nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)).
- **233 catalog filaments**, from 12 brands. 109 fit the H2S (the same 109 on each of its
  nozzles, the 0.6 mm High Flow one included), 220 the P1S, 100 the P2S; 21 have a form of
  their own for every printer type and nozzle.
- **150 sets of Orca print settings** under 45 names; each of Orca's printer profiles has 3
  to 10. The same Orca print settings serve both flows (seen in Orca's files).
- **Folding loses nothing:** "Bambu PETG HF on this printer type and nozzle" always means
  exactly one filament profile.
- **High Flow speeds on 2.4.2.** Orca 2.4.2 slices all Orca print settings at the standard
  nozzle's speeds, which slows 5 of the H2S's 16 on a High Flow nozzle (an outer wall at
  120 mm/s where 500 is written) and 8 of the P2S's 16. The parts print correctly, only
  slower; this work leaves it in the backlog entry
  [Profiles for the real printer](../plans/penguin-slicer-plan.md#known-future-work).

## Which printer type and nozzle the parts are sliced for

The parts are sliced for the plate's target's printer type with the **nozzle chosen** at the
Settings step, which starts as the printer's fitted nozzle
([several printers](2026-12-15-several-printers-design.md#the-steps-from-settings-on)).
Nothing is stored for a real printer's printer type, and adding a printer writes nothing to
the configuration.

- **A 0.2 mm nozzle is always standard.** Printer delivery's check at Send then compares only
  the diameter.
- **A printer that reports no flow** is checked at Send by size alone; the nozzle chosen says
  what is sliced, and the Send step reminds the user to check the flow.
- **A model with two nozzles is no printer type,** since the catalog leaves those models out;
  its printer is not supported, with the line of
  [other Bambu Lab models](2026-12-15-other-bambu-models-design.md).
- **A nozzle the catalog does not hold for a printer type** (an A1 reporting High Flow, a
  nozzle not offered) is never offered at the Settings step; a model with no offered nozzle at
  all cannot be sliced for: [the rows for the printer choice](#rows-for-the-printer-choice).

**Printer types for download** are the only printer types the configuration holds: each with
the nozzle a new plate starts with, added in the Printers section. What the Settings
step's menu lists with and without printers, and which target a new plate starts on, are
[several printers](2026-12-15-several-printers-design.md#the-steps-from-settings-on)'.

**The Orca print settings a profile slices with** are those its Layers takes on the printer
type and nozzle size, by the table of layers made from this catalog at each build: Orca's
general-purpose sets for that printer type and nozzle size, Thin, Medium and Thick by layer
height, owned by
[Onshape group profiles](2026-12-15-group-profiles-design.md#which-orca-print-settings-a-profile-slices-with).
Nobody picks Orca print settings anywhere.

## Which filaments fit a printer type and nozzle

A filament fits a printer type and nozzle when its catalog filament has a filament profile for
that Orca's printer profile, Orca's own rule. **A filament with no High Flow form on a High
Flow nozzle is offered with its standard values, as Orca does:** its row under "Add a filament"
and its section read "Standard nozzle values on a High Flow nozzle." It prints with values
written for a standard nozzle, so slower than the nozzle allows, and that Orca slices it so is
believed until the one-off slice at the build shows it. Otherwise a new Onshape group with a
High Flow P1S would find Generic PLA and PETG greyed. A profile's filament changes fit
wherever its catalog filament fits.

## The offered list

Everything Orca ships is available, so the offered list names only what is not offered, to
keep a catalog entry known to slice badly, or never shown to slice, out of the lists a user
adds from. A later Orca's new catalog entries are offered at once.

- **At each build of the catalog,** a small part is sliced once on every printer type and
  nozzle with the real Orca, as a calibration run outside every suite. One whose slice fails or
  names another nozzle is listed there, no longer offered, with what the slice showed.
- **A catalog entry no longer offered** leaves "Add a filament", the Size and Flow menus of a
  printer's nozzles, the choice of printer types for download and the table of layers (which
  takes the next Orca print settings by its rule). A configuration that names it keeps it: it
  still slices, marked "No longer offered".
- **To stop a catalog entry from slicing,** the build leaves it out of the catalog: it becomes
  lost. A change to the list is a pull request; a name the catalog lacks fails the build.

## What a user sees

### On the main screen

- **A filament that does not fit** stays in the Filament menu under the Onshape group's name
  for it ("Black PPA"), greyed, with "Not for this printer" under its name and the tooltip
  "Bambu PPA-CF cannot be printed on a Bambu Lab A1.", which names the catalog filament, since
  that is what does not fit. Choosing a printer it fits makes it available again.
- **When no filament fits,** the Settings step says "None of this Onshape group's filaments
  fits Shop H2S. Add one with Add a filament in the configuration."
- **A stored plate** whose filament no longer fits or is lost moves by the
  [editing design's](2026-12-15-editing-a-groups-configuration-design.md) rule for a removed
  filament, except when the printer is changed at the Send step: there the page never
  changes the filament ([several printers](2026-12-15-several-printers-design.md#changing-the-printer-at-the-send-step)).

### In the configuration area

The configuration area, its sections, items and tasks belong to
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md#the-configuration-area).
This design supplies the section Add a filament, the task Add a printer type for download,
and its lines.

**Add a printer type for download**, a task of Printers ("A printer type to slice for and
download, for 6238 (Popcorn Penguins)"), takes from Orca's main screen the menu **Model**, then
**Nozzle** (0.2, 0.4, 0.6 or 0.8 mm) and **Flow** (Standard or High Flow, shown only where the
model has both and the nozzle is not 0.2 mm), the nozzle a new plate starts with, then
**Add**. Only offered printer types and nozzles are listed; a printer type already there reads
"Bambu Lab X1 Carbon is already under For download." Adding it is a save, "Added Bambu Lab X1
Carbon, 0.4 mm standard nozzle under For download.", and adds no filament: an Onshape group's
filaments follow its spools. Each row under "For download" has Remove, asking in its row
"Remove Bambu Lab X1 Carbon from For download?". Each printer type is there at most once, so
once every offered one is there, Add a printer type for download is off with "For download
already holds every printer type PenguinSlicer offers."

**Add a filament** is a section of the list, the one way a filament is added: a search of the
catalog filaments under "Filaments from PenguinSlicer's catalog, for 6238 (Popcorn Penguins)",
one row per catalog filament, only what fits the Onshape group's printer types and nozzles
unless asked otherwise.

- At the top, the count of what the Printer menu names: "109 filaments fit your printers." for
  Your printers, "109 filaments fit a Bambu Lab H2S." for one model (and for Your printers when
  the Onshape group has no printer and none for download, naming the built-in default's),
  "233 filaments." for All printers; when a filter hides rows, "8 shown." follows.
- A search box, "Search by name, brand or material": every word must match, in any order and
  case, so "petg bambu" finds Bambu PETG HF. Search and menus filter as the user types.
- Three menus: **Brand** (All brands, then each), **Material** (All materials, then each) and
  **Printer** (Your printers, then each printer type of the Onshape group's printers and
  printer types for download, "Bambu Lab H2S", then All printers).
- Each row: a box, the name, then brand and material ("Bambu Lab · PETG"). A catalog filament
  the Onshape group has reads "In use as Black PETG" and can be added again. A row that fits
  only some of the Onshape group's printer types names the printers it does not fit: "Not for
  Garage A1." or, for a printer type for download, "Not for a Bambu Lab X1 Carbon."; under All
  printers, a row that fits none reads "Not for your printers." With no row left: "No filament
  matches. Change the search or the menus."
- **Add**, in the foot, is off while nothing is ticked, and at 20 filaments with the tooltip
  "The configuration holds at most 20 filaments." It adds every ticked row in one save, one
  entry of the History, and opens the first new filament's section. Each new filament takes
  the catalog filament's name and one profile, "Standard", with Layers Medium and no changes.
  Once a box is ticked, leaving asks first, as a task does.

## Lost and no longer offered

Only a lost catalog entry stops slicing. "No longer offered" asks nothing of the user.

| The configuration names | No longer offered | Lost |
|---|---|---|
| A filament | Its section reads "No longer offered. It still slices." | Its section reads "PenguinSlicer can no longer slice with this filament. Add another filament and remove this one." In the Filament menu it is greyed with "Can no longer be sliced". |
| A printer type for download | Its row reads "No longer offered. It still slices." | Its row reads "PenguinSlicer can no longer slice for this printer type. Remove it and add another." It is absent from the printer choice. |

A real printer's printer type is never stored, so it is never lost. A filament or profile the
built-in default drops and an Onshape group keeps reads "No longer offered. It still slices."
([the editing design](2026-12-15-editing-a-groups-configuration-design.md#differences-from-the-built-in-default)).

## Rows for the printer choice

[Several printers](2026-12-15-several-printers-design.md) owns the table of a printer's
states and places these words; this design owns them. A printer whose model has no offered
nozzle is not [supported](2026-12-15-other-bambu-models-design.md#terms): absent from the
main screens, its line shows when it is added and on its screen.

| Case | In the printer choice | The line shown |
|---|---|---|
| Model outside the profile catalog | Absent | "PenguinSlicer cannot slice for a Bambu Lab H2C." |
| Model with no offered nozzle | Absent | "PenguinSlicer does not slice for a Bambu Lab P1P yet." |
| A fitted nozzle outside the catalog (an A1 reporting High Flow) | Can be chosen; that nozzle is not offered | On the printer's screen, above its nozzles: "PenguinSlicer cannot slice for a Bambu Lab A1 with a 0.4 mm High Flow nozzle." |
| A fitted nozzle not offered | Can be chosen; that nozzle is not offered | On the printer's screen: "PenguinSlicer does not slice for a Bambu Lab P1P with a 0.2 mm standard nozzle yet." |

The last two are supported printers: in the Printers section their rows read their model,
state and count of nozzles like any other, where the mockup draws only the line, from an
earlier text. A printer whose flow is not reported, and one whose nozzle is not yet known, can
be chosen like any; [several printers](2026-12-15-several-printers-design.md#the-nozzle-at-the-send-step)
says what the Send step shows.

## What the slice service checks, and what the page knows first

- **The page knows before a slice** whether the filament fits the printer type and nozzle, and
  which Orca print settings the profile's Layers takes, from the catalog entries it reads for its
  Onshape group, and submits nothing that does not fit.
- **The slice service checks again** that Orca's printer profile is in the catalog and the
  filament profile and Orca print settings fit it, with today's refusal sentences. It does not
  refuse by the offered list, and does not start on one that names a catalog entry the
  catalog lacks.
- **Printer delivery's check at Send stays** as the backstop: the nozzle sliced for must be
  the nozzle the printer reports, the diameter alone for a 0.2 mm nozzle or a printer that
  reports no flow.

## What is kept where, and what the page downloads

Calculated from Orca 2.4.2's profile files; nothing is built yet.

| | Today | The wider catalog |
|---|---|---|
| Catalog in the repository | 158 files, 1.12 MB | 394 files and the table of layers, under 7.9 MB (counted with the two-nozzle models, so a bound), the largest about 110 kB |
| Stored table of settings | 375 kB, with the value of every setting in each set of Orca print settings | about 175 kB: the settings and Orca's default of each |
| Main screen's download | the whole table, 375 kB, 34 kB compressed | about 150 kB, plus about 10 kB for each set of Orca print settings the table of layers names for the Onshape group's printer types and nozzles (about 180 kB for one H2S with one nozzle) |
| "Add a filament"'s download | none | about 360 kB, 14 kB compressed, while the search is open |

## Restarts, deploys, older pages and printer connectors

A page of before keeps reading today's table of settings, from a kept copy, until the rule
for shapes kept for pages of before in
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md)
retires it. A plate configuration with no flow means High Flow, as today, but standard for a
0.2 mm nozzle, so a plate of before for that nozzle still slices. The slice service's start
time and memory are measured at the build against the standing requirement "Deploys". Printer
connectors are untouched by this design.

## New entities and identifiers

- **A printer type and nozzle** travel as two fields: the name of Orca's printer profile,
  which carries the model and the nozzle's size, and the flow (standard or High Flow, in the
  sliced file's words).
- **A catalog filament** is identified by Orca's alias, its filament profiles' name before
  " @" ("Bambu PETG HF"); on 2.4.2 the 233 aliases match the 233 filament ids one to one.
- **Orca print settings** are identified by Orca's whole name.
- **Rename story.** Every name is Orca's. A catalog entry a later Orca renames is lost, and the
  Onshape group picks again; following Orca's own record of renames is for the work of taking it.

## Security

This design touches no security rule. The catalog, the table of layers and the offered list
hold Orca's public data. The page's new lines hold an Onshape group's id, profile names and a
printer's id, model and nozzle, never a serial number or a part name.

## What this design needs from the others

- [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
  printer types for download as two fields; a filament naming a catalog filament; "Add" as one
  save; the catalog entries read again with every changed configuration; the rule for retiring
  a shape of before.
- [Several printers](2026-12-15-several-printers-design.md): each printer's model in one fixed
  form, its fitted nozzle and its list of nozzles; the nozzle chosen; the Settings step's menus
  and the rule for the plate's target; the table of states with this design's rows.
- [Onshape group profiles](2026-12-15-group-profiles-design.md): the table of layers, made from
  this catalog; a profile's filament changes over its catalog filament.
- [Other Bambu Lab models](2026-12-15-other-bambu-models-design.md): the line for a printer
  with two nozzles, which this catalog leaves out.

## Risks and what is not known

- **The P1 and X1 families' flow:** whether they report it is not known, nor whether a real
  P1S or X1 Carbon takes a High Flow nozzle, though Orca's files carry both flows for them. If
  a printer does not report its flow, a High Flow nozzle there is checked by size only; the
  Send step's line says to check it.
- **Nothing has sliced** for any printer type and nozzle but the H2S with the 0.6 mm High Flow
  nozzle. The one-off slices show that Orca accepts each one, not that its prints are good.
- **Standard values on a High Flow nozzle:** that Orca uses them is believed until the one-off
  slice shows it; how they print is known only from test prints. If the slice shows Orca does
  not, such a filament is not offered on a High Flow nozzle, and the owner is told.

## What the owner must do

Nothing beyond approving this design: no choice is left here. At each Orca version
PenguinSlicer developers gain one step, done by an agent: the one-off slice of every printer
type and nozzle (57 on 2.4.2), with its record.

## Differences from the code as built

- The catalog build takes the H2S's four printer profiles forced to High Flow, skips filaments
  with no High Flow form and writes a file per profile; it gains every single-nozzle model's
  printer profiles, with each flow, the grouped files, the table of layers, the one-off
  slice and the offered list. The own filament profile of G-Flex PETG is not offered from the
  first release, is counted nowhere, and leaves the catalog as the
  [Onshape group profiles design](2026-12-15-group-profiles-design.md#differences-from-the-code-as-built)
  says.
- The table of settings stores the values of every set of Orca print settings and reaches the page
  whole; the slice service works them out, and the page reads its Onshape group's part.
- A plate configuration gains the flow, the fit check the flow, and the sliced file's summary
  the model. Printer delivery stops comparing the flow for 0.2 mm.
- Nothing compares a configuration with the catalog; the page marks lost catalog entries.
- The guides, details, contracts and backlog entries that say the catalog is the H2S only
  change with it; the details list each.
- **From the text before the mockup rounds:** a printer selecting what it is sliced for from
  the nozzle it reports; a profile's Orca print settings chosen for each printer type and the rule
  that filled them, with its grey fallback line; the list of Orca print settings this design
  supplied to the Profiles section; the line of a printer's printer type on the printers'
  screen; a filament's colour; Orca print settings shown by the name before " @"; and several
  entries of one printer type under For download are gone.
