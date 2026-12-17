# Profiles an Onshape group makes for itself: design

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. A user who has tuned a plate in advanced settings can keep that tuning:
"Save as profile" stores it in the Onshape group's configuration under a name, and every user
of the Onshape group can then pick it from the Profile menu. A profile is a filament's, not a
printer's or a nozzle's: it says what quality to print at and what to change, and serves every
printer type and nozzle. It is the first half of the backlog entry "Profiles made and edited
from advanced settings, and advanced settings turned off for some users"
([Known future work](../plans/penguin-slicer-plan.md#known-future-work)). The builders'
detail is in [the details file](2026-12-15-group-profiles-design-details.md); the screens'
look and words are [the mockup's at its fourth round](../mockups/before-other-groups/README.md).

## The problem

Today a user can change any of 334 print settings in advanced settings, for one plate only,
in that browser. Keeping them means a configuration document written by hand and placed in
the state bucket by the owner. Filament settings cannot be changed at all: an Onshape group
that wants PETG at 240 °C, or with less fan for stronger layers, has no way to get it. And a
profile today names Orca's print settings for one nozzle, so three printer models with two or
three nozzles each, times the filaments, would leave a user keeping dozens of profiles.

## Terms

The terms of [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md#terms)
hold here. A **printer type** is a Bambu Lab model with one nozzle ("Bambu Lab H2S, 0.6 mm High
Flow nozzle"), a **nozzle** a size and a **flow** (standard or High Flow). A **catalog
filament** is one row of Orca's filament page ("Generic PETG"), with one **filament profile**
for each printer type it fits: Orca's filament settings for it (temperatures, fan, flow
limit). **Print settings** are Orca's named settings for printing on one printer type (layer
height, speeds, walls), "0.30mm Standard @BBL H2S 0.6 nozzle", the same for both flows; a
**print setting** is one value they hold. Also:

- An Onshape group's **filament** is what the Filament menu lists ("PETG"), on one catalog
  filament.
- A **profile** is what the Settings step's Profile menu lists under a filament (Structural,
  Draft, Low fan): a name, what it is for, a **quality** in words (Draft, Standard or Fine),
  and its **changes**, the print settings and filament settings it sets to other values. It
  prints with its filament's catalog filament.
- The **built-in default** is the configuration PenguinSlicer ships; an Onshape group's
  configuration is stored as its differences from it
  ([editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md#differences-from-the-built-in-default)).
  The **configuration area**, its **band** (the one navigation line), **sections**, **items**
  and **tasks** are that design's. A printer's **fitted** nozzle is the one it reports on it.

## What the work does

- **A profile is a quality and changes.** PenguinSlicer takes Orca's print settings for the
  printer type and nozzle chosen at the Settings step and the profile's quality, by one table
  made from the catalog, applies the profile's changes, and shows which print settings it
  took. Nobody picks Orca's named print settings anywhere.
- Advanced settings gains a **Filament** tab beside **Print settings**. A plate's filament
  changes are sliced like its print setting changes.
- **Save as profile** stores the plate's changes, print and filament settings alike, as a new
  profile or into the one the plate uses.
- **A profile's screen** in the configuration area holds its name, what it is for, its quality
  and its changes, and leads to **its advanced settings**, where its changes are edited.
- The slice service builds a plate's filament settings at each slice from the catalog
  filament and the profile's changes, and checks them at each slice and inside the save.
- **A profile made on the page becomes one PenguinSlicer ships by a copy,** and **G-Flex
  PETG is such a profile** of the built-in default.

## Which print settings a profile slices with

**The quality table** is made from the catalog at each build, one row for each Orca printer
profile (a model with a nozzle size), and committed: **Standard** is the print settings Orca
itself starts that printer with (its default); **Draft** and **Fine** are the print settings
of the same family (the word after the layer height, "Standard" or, on the A1's 0.6 mm nozzle,
"Strength") with the next larger and the next smaller layer height that Orca ships for that
printer. **Where the family has one layer height for a nozzle size, all three qualities take
it,** and the Settings step says so. The flow chooses nothing: Orca's print settings serve
both flows (seen in its files). On the H2S, read in Orca 2.4.2's files:

| Orca printer profile | Draft | Standard | Fine |
|---|---|---|---|
| Bambu Lab H2S 0.2 nozzle | as Standard | 0.10mm Standard @BBL H2S 0.2 nozzle | as Standard |
| Bambu Lab H2S 0.4 nozzle | 0.24mm Standard @BBL H2S | 0.20mm Standard @BBL H2S | 0.16mm Standard @BBL H2S |
| Bambu Lab H2S 0.6 nozzle | as Standard | 0.30mm Standard @BBL H2S 0.6 nozzle | as Standard |
| Bambu Lab H2S 0.8 nozzle | as Standard | 0.40mm Standard @BBL H2S 0.8 nozzle | as Standard |

The rows of the other models are counted at the build and are believed until then; the
mockup's names for them are samples. A test fails the build when a row names print settings
the catalog lacks, or a Draft not coarser or a Fine not finer than its Standard.

The profile's changes are then applied as they are, on every printer type. **The owner
accepted the risk this carries:** a change tuned on one nozzle may not suit another (six walls
at 0.6 mm are thicker than six at 0.4 mm), and there are no per-nozzle exceptions. Only the
filament settings Orca keeps for each flow hold a value for each.

## What a user sees

### The Settings step

The Settings step asks for the filament, the printer, the nozzle and the profile
([several printers](2026-12-15-several-printers-design.md#the-steps-from-settings-on)). Under the
Profile menu one quiet line says what slices: "Print settings: Orca's 0.30mm Standard @BBL H2S
0.6 nozzle, with Structural's changes." Where the quality had no print settings of its own:
"Print settings: Orca's 0.30mm Standard @BBL H2S 0.6 nozzle, with Pulley's changes. Orca has
only these for a 0.6 mm nozzle, so Fine changes nothing here."

The changes box lists filament changes with print setting changes; a filament setting's line
ends with "(filament)": "Nozzle temperature 240 °C (filament)". The heading counts every change
("3 settings changed from Structural"), and changing the filament or the profile clears every
change, with the caution the step gives. When the chosen profile sets a filament setting for
the other flow only, one grey line says so: "Warm sets the nozzle temperature for a High Flow
nozzle only. On a 0.6 mm standard nozzle it prints Generic PETG's."

### Advanced settings

The header keeps "Advanced settings", "Structural, 3 changed" and **Reset all**, and gains
**Save as profile** beside Reset all, on once a setting is changed. Under it are two tabs,
**Print settings** and **Filament**, each with its count when it has changes ("Filament · 1
changed"). Each tab's first line names what it shows: "Based on 0.30mm Standard @BBL H2S 0.6
nozzle", the print settings the quality took, and "Based on Generic PETG", the catalog
filament. Filament holds Orca's filament pages in Orca's order (at Orca 2.4.2: Filament,
Cooling, Setting Overrides, Multimaterial), with Orca's labels. A setting on Setting Overrides
may be left to someone else's value, as in Orca: "Printer's value" for retraction, "Print
settings' value" for ironing. A built-in default profile may also set filament settings the
page does not offer, listed at the tab's foot under "Also set by Standard". If the Filament
tab's values cannot be read, it shows the service's two sentences ("Something went wrong
inside PenguinSlicer." / "Tell PenguinSlicer developers what you were doing when it
happened.") and cannot be changed.

**One value for each flow.** Orca keeps 36 filament settings once for each flow, among them
nozzle temperature, flow ratio, flow limit and retraction; the part-cooling fan settings are
not among them (read in the pinned Orca's source). A change on a plate is for the nozzle
chosen's flow; under it: "For a High Flow nozzle. Set the standard nozzle's in Structural's
advanced settings in the configuration." A printer type whose filament profile holds one
value (the A1's) prints the profile's value for its own flow.

**Temperatures.** A temperature outside the catalog filament's recommended range (or the
profile's own, where it sets one) reads "280 °C is outside the 220 to 270 °C that Generic PETG
recommends." One past PenguinSlicer's ceiling is refused as typed: "Nozzle temperature must be
at most 350, not 2400." The ceilings, nozzle 350 °C, bed 120 °C and chamber 70 °C, are bounds
the table of settings already has, each a little above the highest a Bambu Lab profile asks
(320, 110 and 65).

### Which filament settings are offered, and what bounds each

The pinned Orca has 126 filament settings. Each is read with its kind from Orca's source, and
whoever integrates an Orca version classifies each one, so a setting a new Orca adds is never
offered unseen.

- **Never offered: every setting that holds text,** 16 of them: three hold custom G-code,
  which runs on the printer; then the material (it stays the catalog filament's, because the
  Send step compares it with the printer's spools), the profile's bookkeeping, the notes, the
  vendor, the colour, and three tables in a text form of Orca's own. Settings Orca shows on no
  page are not offered, nor the recommended temperature range, which only feeds the note above.
- **On and off** settings (19): "On" or "Off". **Choices** (3): one of Orca's values.
- **Numbers** (88): ASCII digits with one minus sign and one decimal point, a percent sign
  where the form takes one, at most 40 characters, within Orca's least and greatest values.
  PenguinSlicer sets a least value above 0 for the filament's diameter and its flow limit, and
  the temperature ceilings. Where no greatest value is set, the slice job's time and memory
  limits bound whatever Orca does with a strange figure.

So no offered value can hold a letter, a line break, a brace or a semicolon, and no text a
user types reaches Orca ([Security](#security)).

### Save as profile

The dialog "Save as profile" offers **New profile for PETG**, chosen first, with "Name" (at
most 40 characters) and "What it is for" (at most 120, the Profile menu's tooltip), both
required, and the line "It takes Structural's quality, Standard, and serves every printer and
nozzle."; or **Replace Structural**, the profile the plate uses. When the plate changes a
filament setting kept for each flow, it adds "Filament settings are saved for a High Flow
nozzle." **Save** and **Cancel**; Save is off while a field is empty and reads "Saving…" while
the save and its check run. A taken name shows as typed: "PETG already has a profile named Low
fan. Choose another name."

A new profile takes the starting profile's quality and its changes with the plate's on top.
Replace sets every value the plate changed, for the nozzle chosen's flow where a setting is
kept for each flow, and leaves every other value of the profile as it was. A value a user typed
is kept as typed, even where it equals Orca's. **After saving,** the plate uses the saved
profile with no changes left, advanced settings stays open, and the panel says "Saved Low fan
for PETG. Everyone in 6238 (Popcorn Penguins) can now choose it." or "Saved the new settings
of Structural." **When another user saved first,** the dialog follows the one rule of
[the editing design](2026-12-15-editing-a-groups-configuration-design.md#when-another-user-saved-first),
with **Save again** and **Leave without saving**.

### A profile's screen and its advanced settings

A profile opens from its filament's section, one step below it, as one form by
[the area's rules](2026-12-15-editing-a-groups-configuration-design.md#the-configuration-area):
"Structural", then "Profile of PETG", which tells two profiles named Structural apart. Then:

- **Name**, **What it is for** and **Quality** (Draft, Standard, Fine).
- **What it changes**, a list in advanced settings' words: "Wall loops 6", "Sparse infill
  density 40 %", "Nozzle temperature 230 °C on a standard nozzle, 245 °C on a High Flow
  nozzle"; with none, "Nothing yet: Orca's print settings and Generic PETG's values as they
  are." A saved setting PenguinSlicer no longer has reads "Pressure advance model 0.02
  (filament): a setting PenguinSlicer no longer has." with **Drop this setting**, which marks
  it for the form's Save ("Pressure advance model is dropped when you save." with **Keep it**).
- **Edit advanced settings**, then a quiet example: "For example, on Shop H2S with a 0.6 mm
  High Flow nozzle, Structural prints with Orca's 0.30mm Standard @BBL H2S 0.6 nozzle and these
  changes." (the Onshape group's first printer with its fitted nozzle, or the built-in
  default's printer type).
- The foot: Save, Revert and **Remove this profile**, off for a filament's only profile ("PETG
  needs at least one profile."). Remove asks "Remove Low fan from PETG? Parts set to print with
  it change to Structural, the first profile of PETG."

**Its advanced settings** take over the area's content: the band and Close stay, the back
button reads "‹ Structural", the title "Advanced settings", the line under it "Profile
Structural of PETG". Below, the wizard's own two tabs, rows and controls, "Based on Orca's
print settings for the printer, nozzle and quality chosen at the Settings step." on Print
settings and "Based on Generic PETG." on Filament. From 480 px the left side lists the tabs'
groups of settings (Quality, Strength, Speed, Support, Others; Filament, Cooling, Setting
Overrides, Multimaterial) with the count of changed values in amber; below 480 px they are the
band's menu. A value that differs from Orca's is marked as the wizard marks a changed one, with
"Orca's value 3" and **Reset**; a setting kept for each flow shows two fields, **Standard** and
**High Flow**. It is part of the profile's form: Save and Revert at its foot act on the profile,
and the back button keeps what changed, so the profile's foot reads "Changes not saved" and
What it changes lists it.

**Add a profile**, a task of the filament's section ("A new profile of PETG"), takes Name, What
it is for and **Start from**, a profile of the same filament: "The new profile starts with the
quality and changes of Structural. Change them on its screen." **Add profile** opens the new
profile. **Rename** changes only the name shown: plates find their profile by a hidden
identifier.

## How a plate is sliced with a profile's changes

The slice service never reads an Onshape group's configuration. The page takes the print
settings the quality table gives for the plate's printer type, and the catalog filament's
filament profile for it, and sends them with the profile's print setting changes and its
filament changes for the nozzle chosen's flow (the plate's own changes on top). The slice
service checks them, writes the filament profile with the changes over it, under its own name,
into a file of its own for that slice job, and slices. Nothing is kept afterwards. A changed
value prints as typed on every printer type: Generic PETG's flow limit is 12 mm³/s on the H2S
and 8 on the A1, and a profile that sets 15 prints 15 on both.

**The checks.** The page checks each value as it is typed, against the same values at every
setting's bounds that the slice service's suite is held to. The slice service checks again at
every slice, since a configuration may predate an Orca upgrade. A save that adds or changes a
profile's changes is checked by the slice service inside the editing design's save, for each
printer type the Onshape group slices for at that moment (each printer's model with each
nozzle of its list, and the printer types for download): each changed setting is offered and
its value fits. A filament that does not fit one of them is greyed there, not an error. A
quality, a rename or a removal needs no check. **Every profile of the built-in default meets
the same checks** in the fast suite on every printer type its catalog filament fits, and the
real-Orca suite slices each once.

## What the printer is told at Send

Nothing new. The sliced file carries the catalog filament's material and filament id, so the
Send step treats a profile's filament changes as its catalog filament: a PETG profile with
less fan preselects the spool an ordinary PETG plate does, right for one spool tuned two ways
and wrong for two spools. The backlog entries on that preselection and on an Onshape group's
own label for a filament source stay. The report of sends names each send's filament and
profile beside the catalog filament, so it shows how often this arises.

## G-Flex PETG, a profile of the built-in default

G-Flex PETG works as a profile an Onshape group makes. The built-in default's filament "G-Flex
PETG" is on the catalog filament Generic PETG. Its one profile, "Standard", has PETG
Structural's quality and print setting changes and, as filament changes, every value the
filament profile of [G-Flex PETG as a filament](2026-12-13-g-flex-petg-filament-design.md)
replaces today, all 29: among them 230 °C on a standard nozzle and 245 °C on a High Flow one,
Polymaker's filament id PMPE20, its vendor and its range ending at 240 °C. What a user sees:
the Settings step and the Send step as today; the Filament tab reads "Based on Generic PETG"
with Standard's values and "Also set by Standard"; the sliced file names the filament profile
"Generic PETG @BBL H2S" where it read "Polymaker G-Flex PETG @BBL H2S", every value as today;
the report of sends reads "G-Flex PETG · Standard". It fits every printer type Generic PETG
fits, untried beyond the H2S.

## A profile made on the page, shipped with PenguinSlicer

**The requirement.** A profile an Onshape group made on the page can become one PenguinSlicer
ships, by a copy and not a rewrite: the shape a profile is saved in on the page is the shape
the built-in default holds. A command, run by an agent, takes a named profile from a named
Onshape group's configuration and writes it into the built-in default, with its filament when
the built-in default has none of that name, and adds the history line "Added the profile Low
fan of PETG." It refuses, with a sentence naming the reason, a name the built-in default already
holds in that place, and a profile whose catalog filament the catalog does not hold or offer.
Committed and deployed, it reaches every Onshape group that has not removed that filament.
**The check:** tests save a profile through the page's save, copy it with the command under an
existing filament and as a new one, and read each as an Onshape group with no differences: the
written file passes the built-in default's checks, and the plate configuration it slices with
equals the source Onshape group's on each printer type. Each refusal is produced on purpose.

## When things fail

- **The slice service cannot be reached during a save** that needs its check: the save is
  refused with the service's two sentences, and the dialog or form keeps the changes.
- **A catalog filament the catalog no longer holds:** the filament is lost, with its profiles,
  as the wider catalog design describes. One taken off the offered list still slices.
- **A saved setting PenguinSlicer no longer has** (a new Orca dropped it), or a value outside a
  new Orca's bounds: the page does not submit, saying "Low fan holds Pressure advance model, a
  setting PenguinSlicer no longer has." and "Choose another profile, or drop the setting on Low
  fan's screen in the configuration." Nothing is dropped silently.
- **The configuration is full** (256 kB): "The configuration of 6238 (Popcorn Penguins) is
  full." and "Remove profiles you no longer use, then save again."

## What is kept where, and who can see it

Profiles live in the Onshape group's configuration in the state bucket; only users signed in to
that Onshape group read or change them. Unsaved changes stay on the plate in the browser, or in
a profile's form while its screen is open; the slice service holds a plate's built filament
settings only for its slice job. Each slice job's line in the log names its filament and
profile by identifier and name, and the print settings the quality took. Sentry may receive a
filament's and a profile's name, as it may a user's name; never a part's name or a whole serial
number.

## Older pages and deploys

The slice service is deployed first. A page sends the new fields only for a plate that needs
them, so other plates slice against any slice service. A page loaded before a deploy has no
Filament tab until it reloads itself, and reads today's document, as the editing design says;
its G-Flex PETG still names Polymaker's filament profile, which stays in the profile catalog
until pages of before are no longer served and leaves in the release after. A configuration
saved before this work is converted when first read, each profile's named print settings
becoming a quality
([the editing design](2026-12-15-editing-a-groups-configuration-design.md#older-pages-restarts-and-deploys)).

## New entities and identifiers

| Entity | Identifier | Lives | Made, renamed, removed |
|---|---|---|---|
| Profile | The editing design's hidden identifier; one of the built-in default's is fixed in the repository | The configuration, under its filament | Made by Save as profile, Add a profile or the copy command; renamed and removed on its screen |
| A row of the quality table | The Orca printer profile's name | The repository, made at each catalog build | Never renamed; built again with the catalog |

## Security

Every user of an Onshape group may make, change and remove its profiles. Nothing secret is
added. The rule touched is the one for hostile input: typed values now reach Orca's filament
profile. **The requirement: nothing a user types into a profile can run a program, write a file
on the server, or add an instruction to the sliced file.** It holds because:

- no setting that holds text, G-code or a condition Orca evaluates is offered, and the table's
  build fails if such a setting is ever classified as offered;
- every offered value is "On", "Off", one of Orca's choices, a number of the form above or the
  word for someone else's value, checked by the page, at every slice and inside the save;
- a setting the page does not offer is accepted at a slice only with the value a built-in
  default profile holds for it, which the slice service reads from the repository;
- the quality is one of three words, and the print settings it gives are named by the
  repository's table, never by the page's text;
- the slice service writes the filament profile under the catalog's own name, into a file it
  names itself, so no typed name reaches Orca.

## Decided while aligning with the mockup

Decided by the agent from the owner's answers of Wed 2026-12-16, each overruled here if need
be: **Draft and Fine take the same family's next layer heights**, and Standard is Orca's own
default, because those are the only print settings Orca ships that differ from Standard mainly
in layer height; **the Filament tab's per-flow fields always show both flows** on a profile's
advanced settings, since one profile serves every nozzle; **the profile's advanced settings
show Orca's values for the plate's printer type**, the one the Settings step has chosen.

## Risks and what is not known

- **A change tuned on one nozzle may not suit another;** no per-nozzle exception exists, by
  the owner's decision. The H2S is believed to print a profile's filament changes as its
  catalog filament; only catalog profiles have printed, so the first such print is the
  calibration run.
- **The quality table beyond the H2S** is believed until counted at the build; the qualities of
  some sizes may all be one print settings, as on the H2S's 0.6 mm nozzle.
- G-Flex PETG has never printed, and on a printer other than the H2S its values are
  Polymaker's H2S differences over that printer's Generic PETG, a mix nobody has sliced or
  printed. What a printer does with a temperature past its hotend is not known; the ceiling
  binds first.

## What the owner must do

Nothing beyond approving this design: no choice is left here.

## What this design needs from the others

- [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
  the profile's shape with its quality and changes; its save, with the slice service's check
  inside it and its rule when another user saved first; the area's rules, which a profile's
  screen and its advanced settings follow; what an open plate does when its profile changed
  or went.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): the print settings
  it holds for each Orca printer profile, from which the quality table is made; a catalog
  filament's filament profile for a printer type; "No longer offered" and lost.
- [Several printers](2026-12-15-several-printers-design.md): the printer types an Onshape group
  slices for, the printer and nozzle chosen at the Settings step.
- [Sentry](2026-12-15-sentry-design.md), built and not changed here: a filament's and a
  profile's name among its allowed fields; a refused filament setting is a user's error.

## Differences from the code as built

- Advanced settings has no tabs and no Save as profile; the changes box lists print setting
  changes only. A profile names one of Orca's print settings and one filament profile; no
  quality exists, and no table of qualities.
- The table of settings, its classification and the plate configuration cover print settings
  only ("Only the process profile's values are ever replaced").
- The configuration holds no filament changes and no save is checked; its annotated example
  says another temperature needs another Orca filament profile. The page writes no
  configuration. The plan's backlog entry keeps its second half once this is built.
- **G-Flex PETG** is an own filament profile, `Polymaker G-Flex PETG @BBL H2S`, built into the
  profile catalog at a release, fitting the H2S's 0.4 and 0.6 mm nozzles only. It becomes the
  built-in default's profile above; the own filament profiles and their build rules leave in
  the release after the one that stops serving pages of before; PMPE20 stays in the table of
  names.
- **From the text before the mockup rounds:** a profile's print settings chosen for each
  printer type, the menu "Automatic: …", the Profiles section with one Save per change, the
  per-flow fields only for the Onshape group's flows, and "Set the standard nozzle's in
  Profiles." are gone.
