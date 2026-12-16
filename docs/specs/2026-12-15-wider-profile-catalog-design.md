# The wider profile catalog: design

PenguinSlicer slices for one printer today: the Bambu Lab H2S, always as if its nozzle were
High Flow. This design widens the profile catalog to every printer, filament and process
profile Orca 2.4.2 ships for the Bambu Lab printers with one nozzle, for the standard and the
High Flow nozzle. It says which printer profile each printer slices for, what each
configuration profile slices with on it, and how an Onshape group (the Onshape company or
classroom whose users share one configuration and its printers) finds the dozen or so
filaments it uses among 234. How Orca presents this choice is in
[the research note](../research/2026-12-15-how-orca-presents-profiles.md). What the builders
need is in [the details](2026-12-15-wider-profile-catalog-design-details.md), not needed for
approval.

## Terms

- The **profile catalog** is the set of profiles the slice service can slice with: Orca's
  Bambu Lab profiles, built again from Orca's files when an Orca version is taken, and the
  **own filament profiles** PenguinSlicer writes itself (today one, for Polymaker's G-Flex
  PETG, a tough PETG that bends).
- An **Orca printer profile** is one of Orca's printer profiles ("Bambu Lab H2S 0.6
  nozzle"). A **printer profile** is an Orca printer profile with a **nozzle flow**,
  "standard" or "High Flow". On screen: "Bambu Lab H2S, 0.6 mm High Flow nozzle".
- A **catalog filament** is what Orca's filament page shows as one row: every filament
  profile of one name, whatever printer and nozzle it is written for ("Bambu PETG HF").
  Each of those is a **filament profile**. An Onshape group's **filament** is what the
  Filament menu lists ("Black PETG"); it names one catalog filament.
- A **process profile** is one of Orca's process profiles ("0.20mm Standard @BBL H2S").
  Screens call them "print settings" and show the name before " @" ("0.20mm Standard"). One
  of the values a process profile holds is a **process setting** (wall loops, layer height).
- A **configuration profile** is what the Profile menu offers (Structural, Draft): a name, a
  purpose, replaced settings, and a process profile for each printer profile where a user
  chose one.
- The **table of settings** is the list of settings a user may change in advanced settings,
  with their bounds, which the page reads from the slice service.
- The **offered list** is the file in the repository that names the entries of the profile
  catalog PenguinSlicer does not offer, each with its reason. Every other entry is offered.
- An entry an Onshape group's configuration names is **no longer offered** when the offered
  list has dropped it, and **lost** when the profile catalog no longer holds it.

## The problem

- **One model, one nozzle flow.** The catalog holds the four H2S Orca printer profiles, 137
  filament profiles and 16 process profiles, and its build forces every Orca printer
  profile to High Flow. The owner's 0.4 mm standard nozzle, an A1 or an X1 Carbon cannot be
  sliced for, and since printer delivery refuses a send for a nozzle the plate was not
  sliced for, every send to a standard nozzle is refused.
- **27 H2S filaments are missing** because they have no High Flow form. All are addnorth's.
- **Orca 2.4.2 ships far more:** 48 Bambu Lab Orca printer profiles (12 models, four nozzle
  sizes each), 198 process profiles and 1,997 filament profiles.
- **Nothing notices a lost entry.** The Onshape group meets it as a refused slice.

## What the work does

The catalog holds Orca 2.4.2's Bambu Lab profiles for every model with one nozzle and the own
filament profiles, all offered unless the offered list says otherwise. Each printer selects
its printer profile from its model and nozzle; each configuration profile has a process
profile on every printer profile, chosen or filled by one rule. An Onshape group adds a
filament by searching. A lost entry, and a filament that does not fit, are marked before a slice.

## What the catalog holds on Orca 2.4.2

Counted from Orca's profile files on Tue 2026-12-15 and Wed 2026-12-16.

- **57 printer profiles, for nine models.** Seven models have a standard and a High Flow form
  of the 0.4, 0.6 and 0.8 mm nozzles and a standard 0.2 mm one; the A1 and A1 mini have four
  standard ones.
- **The models with two nozzles are left out:** the H2D, H2D Pro and X2D's 21 printer
  profiles, 48 process profiles and 530 filament profiles, so nothing is sliced or downloaded
  for them ([Two-nozzle printers](../plans/penguin-slicer-plan.md#known-future-work)).
- **234 catalog filaments** (233 from Orca, plus G-Flex PETG), from 12 brands. 109 fit some
  H2S printer profile, 220 the P1S, 100 the P2S; 21 fit all 57 printer profiles.
- **150 process profiles** under 45 names; one printer profile has 3 to 10.
- **Folding loses nothing:** "Bambu PETG HF on this printer profile" always means exactly one
  filament profile, and "0.20mm Standard on it" exactly one process profile.
- **High Flow speeds on 2.4.2.** Orca 2.4.2 slices every process profile at the standard
  nozzle's speeds, which slows 5 of the H2S's 16 on a High Flow nozzle (an outer wall at
  120 mm/s where 500 is written) and 8 of the P2S's 16. The plate is correct, only slower;
  this work leaves it in the backlog entry
  [Profiles for the real printer](../plans/penguin-slicer-plan.md#known-future-work).

## Which printer profile a printer selects

A printer selects the printer profile of its model, its nozzle's diameter and its nozzle's
flow, as it last reported them. No screen asks for a printer's nozzle, nobody adds a real
printer's printer profile by hand, and adding a printer writes nothing to the configuration.

- **A 0.2 mm nozzle selects the standard profile** whatever flow is reported, as Orca does.
  Printer delivery's check at Send then compares only the diameter.
- **A printer that reports no flow selects the standard profile.** This is PenguinSlicer's
  choice: Orca treats a printer that cannot report a flow as standard, but refuses to guess
  for one that can and did not. The printer's line on the printers' screen says so.
- **A model with two nozzles selects nothing,** since the catalog leaves those models out;
  its printer is not supported, with the line of
  [other Bambu Lab models](2026-12-15-other-bambu-models-design.md).
- **A nozzle changed at the printer** selects another printer profile at the next report. A
  plate sliced for the old nozzle is refused at Send, as today, and is sliced again.
- **A printer that selects nothing** cannot be sliced for:
  [the rows for the printer choice](#rows-for-the-printer-choice) give the cases.

**Printer profiles enabled for download.** An Onshape group with no printer, or one that
downloads for a printer it has not paired, enables printer profiles "for download" on the
printers' screen; the configuration lists only these. An Onshape group that never saved and
has no printer slices for the built-in default's printer profile, the H2S with the 0.6 mm High
Flow nozzle.
Which printer profile a plate is laid out and sliced for is
[several printers](2026-12-15-several-printers-design.md)' one rule.

## What a configuration profile slices with on a printer profile

A configuration profile always has a process profile for every printer profile. Where a
user chose one, it is used. Where none is chosen, the page fills it when needed, without
saving:

1. the process profile fitting that printer profile whose name before " @" is that of a
   process profile chosen for this configuration profile, the earliest choice first;
2. else Orca's default process profile for that printer profile (each of the 57 has one
   that fits both its flows).

The replaced settings are kept either way. The screen where a user sees and changes these
choices is [Onshape group profiles](2026-12-15-group-profiles-design.md)' Profiles section.

**When the rule falls back to Orca's default** for a configuration profile that has a choice
of its own, the Settings step shows one grey line under the Profile menu while that profile
is chosen:

> On Shop H2S, Structural prints with 0.20mm Standard, since 0.24mm Balanced Quality is not
> made for its 0.4 mm standard nozzle.

For a printer profile enabled for download it reads "For a Bambu Lab H2S with a 0.4 mm
standard nozzle, Structural prints with 0.20mm Standard, since 0.24mm Balanced Quality is
not made for it." A configuration profile with no choice uses Orca's default with no line.

**The built-in default on the H2S.** Its six configuration profiles hold choices for the
0.6 mm nozzle only. On the 0.8 mm nozzle Pulley and Draft fall back to 0.40mm Standard; on
the owner's 0.4 mm nozzle all six fall back to 0.20mm Standard, since Orca names that
nozzle's profiles differently. Real 0.4 mm choices stay in the backlog entry "Nozzle options".

## Which filaments fit a printer profile

A filament fits a printer profile when its catalog filament has a filament profile for that
Orca printer profile and for the nozzle's flow. The first half is Orca's rule. The second is
PenguinSlicer's, and whether to keep it is
[the owner's choice](#the-owners-choice-a-filament-with-no-high-flow-form-on-a-high-flow-nozzle).
An Onshape group's filament profile fits wherever the catalog filament it is based on fits.

## The offered list

Everything Orca ships is available, so the offered list names only what is not offered, to
keep an entry known to slice badly, or never shown to slice, out of the lists a user adds
from. A later Orca's new entries are offered at once.

- **At each build of the catalog,** a small part is sliced once on every printer profile
  with the real Orca, as a calibration run outside every suite. A printer profile whose
  slice fails or names another nozzle goes into the offered list with what the slice showed.
- **An entry taken off the list** leaves "Add a filament" and the choice of printer
  profiles for download. A configuration that names it keeps it: it still slices, marked
  "No longer offered". A printer whose printer profile is not offered is not supported,
  since no stored choice exists to keep.
- **To stop an entry from slicing,** the build leaves it out of the catalog: it becomes lost.
  A change to the list is a pull request; a name the catalog lacks fails the build.

## What a user sees

### On the main screen

- **A filament that does not fit** stays in the Filament menu, greyed, with "Not for this
  printer" under its name and the tooltip "Bambu PETG HF has no profile for a Bambu Lab H2S
  with a 0.6 mm High Flow nozzle." Choosing a printer it fits makes it available again.
- **When no filament fits,** the Settings step says "None of this group's filaments fits
  Shop H2S. Add one under Filaments in the configuration."
- **A stored plate** whose filament no longer fits or is lost moves by the
  [editing design's](2026-12-15-editing-a-groups-configuration-design.md) rule for a removed
  filament, but on a change of printer at the Send step, where nothing changes.

### In the configuration area

The configuration area, its one entry point and its sections belong to
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md).
This design adds to two sections and supplies one list to a third.

**Printers** ([several printers](2026-12-15-several-printers-design.md)' screen). Under each
printer, one line of the printer profile it selects ("Bambu Lab H2S, 0.6 mm High Flow
nozzle"), or the line of [the rows for the printer choice](#rows-for-the-printer-choice) for
one PenguinSlicer does not support. A
printer that reports no flow reads "Bambu Lab P1S, 0.4 mm nozzle. Nozzle flow not reported:
sliced for a standard nozzle." Then, under "For download", the printer profiles enabled with
no printer behind them, each with "Remove", and a button "Add a printer profile for
download". It opens a short choice taken from Orca's main screen (the research note's idea
5): the model, then "Nozzle" (0.2, 0.4, 0.6 or 0.8 mm) and "Flow" (Standard or High Flow,
shown only where the model has both and the nozzle is not 0.2 mm), then "Add". Only offered
printer profiles are listed. Adding one adds no filament: an Onshape group's filaments follow
its spools.

**Filaments: "Add a filament".** The button opens a search of the catalog filaments, the one
way a filament is added. It takes the note's ideas 1 to 4 from Orca's filament page: one row
per catalog filament, only what fits the Onshape group's printer profiles unless asked otherwise,
filters with a search where every word must match, and a count.

- At the top: "82 filaments fit your printers." (one H2S on the 0.6 mm High Flow nozzle; 109
  under option B of the owner's choice below); when a filter hides rows, "8 shown."
- A search box, "Search by name, brand or material": every word must match, in any order and
  case, so "petg bambu" finds Bambu PETG HF.
- Three menus: "Brand" (All brands, then each), "Material" (All materials, then each) and
  "Printer" (Your printers, then each printer profile the Onshape group slices for, then All
  printers).
- Each row: a box, the name, then brand and material ("Bambu Lab · PETG"). A catalog
  filament the Onshape group has reads "In use as Black PETG" and can be added again ("Orange
  PETG"). A row that fits only some of the Onshape group's printer profiles names those it does not:
  "Not for Garage A1 (0.4 mm nozzle)."
- **"Add"** adds every ticked row in one save, one entry of the History. Each new filament
  takes the catalog filament's name, starts grey (Orca gives its filaments no colour), and
  has one configuration profile, "Standard", with no process profile chosen. Renaming,
  colour, place and removing are the Filaments section's own.

**Profiles** ([Onshape group profiles](2026-12-15-group-profiles-design.md)' screen). For each
printer profile the Onshape group slices for, this design supplies the list a configuration
profile's process profile is chosen from: every offered process profile that fits it. One
slowed on a High Flow nozzle carries "Prints at the standard nozzle's speeds on a High Flow
nozzle." Whether process profiles are enabled one by one is
[the owner's choice](#the-owners-choice-whether-process-profiles-are-enabled-one-by-one).

## Lost and no longer offered

Only a lost entry stops slicing. "No longer offered" asks nothing of the user.

| Entry named | No longer offered | Lost |
|---|---|---|
| A filament | Its row in Filaments reads "No longer offered. It still slices." | Its row in Filaments reads "PenguinSlicer can no longer slice with this filament. Add another filament and remove this one." In the Filament menu it is greyed with "Can no longer be sliced". |
| A process profile chosen for a configuration profile | Its line in Profiles reads "No longer offered. It still slices." | Its line in Profiles reads "PenguinSlicer can no longer slice with the print settings 0.24mm Balanced Quality. Choose others for Structural." Meanwhile the rule fills it, and the Settings step reads "On Shop H2S, Structural prints with 0.20mm Standard, since PenguinSlicer can no longer slice with 0.24mm Balanced Quality." |
| A printer profile enabled for download | Its line on the printers' screen reads "No longer offered. It still slices." | Its line on the printers' screen reads "PenguinSlicer can no longer slice for this printer profile. Remove it and add another." It cannot be chosen in the printer choice. |

A real printer's printer profile is never stored, so it is never lost: a printer whose
printer profile the catalog lacks or does not offer is one of the rows below.

## Rows for the printer choice

[Several printers](2026-12-15-several-printers-design.md) owns the table of a printer's
states and places these words. A printer outside the profile catalog is not
[supported](2026-12-15-other-bambu-models-design.md#terms): absent from the main screens, its
line shows when it is added and under it on the printers' screen.

| State | In the printer choice | The line shown |
|---|---|---|
| Model outside the profile catalog | Absent | "PenguinSlicer cannot slice for a Bambu Lab H2C." |
| Nozzle outside the profile catalog (an A1 reporting High Flow) | Absent | "PenguinSlicer has no profile for a Bambu Lab A1 with a 0.4 mm High Flow nozzle." |
| Printer profile not offered | Absent | "PenguinSlicer does not slice for a Bambu Lab P1P with a 0.2 mm nozzle yet." |
| Nozzle not known (supported; no report has named it yet) | Greyed: "Shop H2S · Nozzle not known" | "PenguinSlicer reads this printer's nozzle when its printer connector reaches it." |

A printer whose nozzle flow is not reported is not a row: it can be chosen, and only its line
on the printers' screen says so.

## What the slice service checks, and what the page knows first

- **The page knows before a slice** whether the filament and process profile fit, from the
  catalog entries it reads for its Onshape group, and submits nothing that does not fit.
- **The slice service checks again** that the printer profile is in the catalog and the
  filament and process profiles fit it, with today's refusal sentences. It does not refuse
  by the offered list, and does not start on one that names an entry the catalog lacks.
- **Printer delivery's check at Send stays:** the plate's nozzle must be the nozzle the
  printer reports, the diameter alone for a 0.2 mm nozzle.

## What is kept where, and what the page downloads

Calculated from Orca 2.4.2's profile files; nothing is built yet.

| | Today | The wider catalog |
|---|---|---|
| Catalog in the repository | 158 files, 1.12 MB | 395 files, under 7.9 MB (counted with the two-nozzle models, so a bound), the largest about 110 kB |
| Stored table of settings | 375 kB, with every process profile's value of every setting | about 175 kB: the settings and Orca's default of each |
| Main screen's download | the whole table, 375 kB, 34 kB compressed | about 150 kB, plus about 10 kB for each process profile the Onshape group's printer profiles fit (180 kB for one H2S on the 0.6 mm nozzle) |
| "Add a filament"'s download | none | about 360 kB, 14 kB compressed, while the search is open |

## Restarts, deploys, older pages and printer connectors

A page of before keeps reading today's table of settings, from a kept copy, until the rule
for shapes kept for pages of before in
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md)
retires it. A plate configuration with no nozzle flow means High Flow, as today, but standard
for a 0.2 mm printer profile, so a plate of before for that nozzle still slices. The slice
service's start time and memory are measured at the build against the standing requirement
"Deploys". Printer connectors are untouched.

## New entities and identifiers

- **A printer profile** is identified by the Orca printer profile's name and the nozzle flow
  (standard or High Flow, in the sliced file's words), travelling as two fields.
- **A catalog filament** is identified by Orca's alias, its filament profiles' name before
  " @" ("Bambu PETG HF"); on 2.4.2 the 233 aliases match the 233 filament ids one to one.
- **Rename story.** Every name is Orca's. An entry a later Orca renames is lost, and the
  Onshape group picks again; following Orca's own record of renames is for the work of taking it.

## Security

This design touches no security rule. The catalog and the offered list hold Orca's public
data. The page's new lines hold an Onshape group's id, profile names and a printer's id, model and
nozzle, never a serial number or a part name.

## What this design needs from the others

- [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
  printer profiles for download as two fields; a filament naming a catalog filament; chosen
  process profiles kept in the order chosen; "Add" as one save; the catalog entries read
  again with every changed configuration; the rule for retiring a shape of before.
- [Several printers](2026-12-15-several-printers-design.md): each printer's model in one
  fixed form and its nozzle, kept from its last report; the rule for the plate's target; the
  table of states with this design's rows; the printer's line on the printers' screen.
- [Onshape group profiles](2026-12-15-group-profiles-design.md): the screen that chooses a
  configuration profile's process profile for each printer profile from this design's list,
  showing where the rule fills one; an Onshape group's filament profile based on a catalog
  filament.
- [Other Bambu Lab models](2026-12-15-other-bambu-models-design.md): the line for a printer
  with two nozzles, which this catalog leaves out.

## Risks and what is not known

- **The P1 and X1 families' nozzle flow:** whether they report it is not known. If not, a
  High Flow nozzle there is sliced as standard and printer delivery, which skips a flow the
  printer does not report, sends it; the line on the printers' screen says so.
- **Nothing has sliced** for any printer profile but the H2S with the 0.6 mm High Flow
  nozzle. The one-off slices show that Orca accepts each one, not that its prints are good.

## What the owner must do

Approve this design and answer the two choices below:
[whether process profiles are enabled one by one](#the-owners-choice-whether-process-profiles-are-enabled-one-by-one)
and [a filament with no High Flow form on a High Flow nozzle](#the-owners-choice-a-filament-with-no-high-flow-form-on-a-high-flow-nozzle).
The round of HTML mockups covers "Add a filament", the lines of the printers' screen and the
fallback line. At each Orca version the people who run PenguinSlicer gain one step, done by an
agent: the one-off slice of every printer profile (57 on 2.4.2), with its record.

## The owner's choice: whether process profiles are enabled one by one

**What it is.** The owner's direction names process profiles among what an Onshape group enables. A
user never picks one on the main screen: the user picks a configuration profile, which has a
process profile for each printer profile. The choice decides what Profiles offers and what
the rule may fall back to.

**Today and the figures.** The 16 H2S process profiles are all available to any
configuration. One printer profile has 3 to 10. Orca shows every one that fits.

- **Option A, they follow the printer.** Every offered process profile that fits a printer
  profile the Onshape group slices for can be chosen. Cost: nothing. A user never enables print
  settings before choosing one.
- **Option B, enabled one by one.** The printers' screen gets, under each printer profile,
  its process profiles with boxes. Cost: one more list in the configuration and a step
  before choosing print settings on a new printer; Orca's default stays enabled for the
  rule. A user sees a shorter choice in Profiles.

**Recommendation:** A, as Orca does. At most ten per printer profile leaves nothing to search.

**Not known:** whether Onshape groups will want to hide print settings they never use; B can
be added then.

## The owner's choice: a filament with no High Flow form on a High Flow nozzle

**What it is.** Many filament profiles carry values for the standard nozzle only. Orca lists
such a filament on a High Flow nozzle, since its list of printers names the printer, and is
believed to slice it with the standard values. PenguinSlicer can follow Orca or hide it.
Today the catalog leaves out the 27 addnorth filaments, which have no High Flow form.

**The figures**, catalog filaments that fit:

| Printer profile | Standard nozzle | High Flow nozzle, hidden |
|---|---|---|
| H2S, 0.4 or 0.6 mm | 109 | 82 (the 27 addnorth go) |
| P1S, 0.4 mm | 219 | 134 (85 go) |
| X1 Carbon, 0.4 mm | 219 | 133 (86 go) |

On the P1S, X1, X1 Carbon and X1E those that go include Generic PLA, PETG, ABS, ASA, PA and
TPU, so a new Onshape group with a High Flow P1S would find the built-in default's PETG and
PLA greyed. The A1 family has no High Flow nozzle.

- **Option A, hidden.** Cost: on a High Flow P1 or X1 an Onshape group loses the generic filaments
  and must pick a brand's filament with High Flow values (Bambu PLA Basic and Bambu PETG HF
  have them). A user sees "Not for this printer" on the rest.
- **Option B, offered with the standard values, as Orca does.** Cost: a plate prints with
  values written for a standard nozzle (its temperatures and lower flow limit), so slower
  than the nozzle allows; and Orca's handling is believed until one slice shows it. A user
  sees the filament in the menu; its row under "Add a filament" and in Filaments reads
  "Standard nozzle values on a High Flow nozzle."

**Recommendation:** B, once the one-off slice at the build shows Orca using the standard
values; A if it does not. The standard values are the cautious ones, and losing Generic PLA
and PETG on a common printer is felt at once.

**Not known:** how the standard values print on a High Flow nozzle; only test prints show it.

## Differences from the code as built

- The catalog build takes four H2S printer profiles forced to High Flow, skips filaments
  with no High Flow form and writes a file per profile; it gains every printer profile of a
  Bambu Lab model with one nozzle, with each flow, the grouped files, the one-off slice and
  the offered list.
- The table of settings stores every process profile's values and reaches the page whole;
  the slice service works them out, and the page reads its Onshape group's part.
- A plate configuration gains the nozzle flow, the fit check the flow, and the sliced
  file's summary the model. Printer delivery stops comparing the flow for 0.2 mm.
- Nothing compares a configuration with the catalog; the page marks lost entries.
- The guides, details, contracts and backlog entries that say the catalog is the H2S only
  change with it; the details list each.
