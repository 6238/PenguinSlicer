# Profiles an Onshape group makes for itself: design

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. A user who has tuned a plate in advanced settings can keep that tuning:
"Save as profile" stores it in the Onshape group's configuration under a name, and every user
of the Onshape group can then pick it from the Profile menu. The tuning may change the
filament's own settings as well as print settings. It is the first half of the backlog entry
"Profiles made and edited from advanced settings, and advanced settings turned off for some
users" ([Known future work](../plans/penguin-slicer-plan.md#known-future-work)). The builders'
detail is in [the details file](2026-12-15-group-profiles-design-details.md), not needed to
approve it.

## The problem

Today a user can change any of 334 print settings in advanced settings, for one plate only,
in that browser. Keeping them means a configuration document written by hand and placed in
the state bucket by the owner. Filament settings cannot be changed at all: an Onshape group
that wants PETG at 240 °C, or with less fan for stronger layers, has no way to get it.

## Terms

The terms of [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) hold
here. A **printer profile** is an Orca printer profile with a nozzle flow (standard or High
Flow). A **catalog filament** is one row of Orca's filament page ("Generic PETG"), with one
**filament profile** for each printer profile it fits: Orca's filament settings for it
(temperatures, fan, flow limit). A **process profile** is Orca's print settings for one
printer and nozzle (layer height, speeds, walls), which the page calls **print settings**; a
**process setting** is one value it holds. Also:

- An Onshape group's **filament** is an item of the Filament menu ("PETG"), on one catalog
  filament.
- A **profile** is what a user picks on the Settings step's Profile menu, under a filament
  (Structural, Draft, Low fan). It holds a name, what it is for, the process settings it
  changes, the filament settings it changes, and, for each printer profile where a user chose
  one, its process profile. It prints with its filament's catalog filament.
- The **built-in default** is the configuration PenguinSlicer ships; an Onshape group's
  configuration is stored as its differences from it
  ([editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md#differences-from-the-built-in-default)).

## What the work does

- Advanced settings gains a **Filament** tab beside **Print settings**, the tab that holds the
  process settings. A plate's filament changes are sliced like its process setting changes.
- **Save as profile** stores the plate's changes, process and filament settings alike, as a
  new profile or into the one the plate uses.
- The configuration area's **Profiles** section is this design's screen: there each profile
  is renamed, removed, given its print settings for each printer profile, and given its
  filament settings for each nozzle flow.
- The slice service builds a plate's filament settings at each slice from the catalog
  filament and the profile's changes, and checks them at each slice and inside the save.
- **A profile made on the page becomes one PenguinSlicer ships by a copy,** and **G-Flex
  PETG is such an item** of the built-in default.

## What a user sees

### The Settings step

The changes box lists filament changes with process setting changes. A filament setting's line
ends with "(filament)", the Filament tab's name: "Nozzle temperature 240 °C (filament)". The
heading counts every change ("3 settings changed from Structural"), and changing the
filament or the profile clears every change, with the caution the step gives.

When the chosen profile sets a filament setting for the other nozzle flow only, one grey line
under the Profile menu says so while that profile is chosen: "Warm sets the nozzle
temperature for a High Flow nozzle only. Shop H2S prints Generic PETG's."

### Advanced settings

The header keeps "Advanced settings", "Structural, 3 changed" and **Reset all**, and gains
**Save as profile** beside Reset all, enabled once a setting is changed. Under it are two
tabs, **Print settings** and **Filament**, each with its count when it has changes ("Filament
· 1 changed"). Print settings opens first, unless a line of the changes box opened a filament
setting. Each tab's first line names what it shows: "Based on 0.24mm Balanced Quality", the
plate's print settings, and "Based on Generic PETG", the catalog filament. Filament holds
Orca's filament pages in Orca's order (at Orca 2.4.2: Filament, Cooling, Setting Overrides,
Multimaterial), drawn with Orca's labels and explanations. A value the profile changes shows as
the profile's value, as on Print settings. A setting on Setting Overrides may be left to
someone else's value, as in Orca: "Printer's value" for retraction, "Print settings' value"
for ironing. A built-in default profile may also set filament settings the page does not
offer; the tab lists them at its foot under "Also set by Standard", with their values and no
field.

The Filament tab's values are read when advanced settings opens. If they cannot be read, the
tab shows the service's two sentences ("Something went wrong inside PenguinSlicer." / "Tell
PenguinSlicer developers what you were doing when it happened.") and cannot be changed.

**One value for each nozzle flow.** Orca keeps 36 filament settings once for each nozzle flow,
among them nozzle temperature, flow ratio, flow limit and retraction; the part-cooling fan
settings are not among them (read in the pinned Orca's source), so a fan change holds for both.
A profile holds a separate value of such a setting for each flow. In advanced settings a change
is for the nozzle flow of the plate's printer profile; under it the tab says "For a High Flow
nozzle. Set the standard nozzle's in Profiles." A printer profile whose filament profile holds
one value (the A1's) prints the profile's value for its own flow. The flow limit, which Orca
itself sets differently by flow, is where one value for both would do harm.

**Temperatures.** A temperature outside the recommended range for the plate's printer (the
profile's own range where it sets one, else the catalog filament's) reads "280 °C is outside
the 220 to 270 °C that Generic PETG recommends." One past PenguinSlicer's ceiling is refused
as it is typed: "Nozzle temperature must be at most 350, not 2400." The ceilings are bounds the
table of settings already has: nozzle 350 °C, bed 120 °C, chamber 70 °C, each a little above
the highest a Bambu Lab profile asks (320, 110 and 65). They stop a typing mistake and refuse
nothing a Bambu Lab profile asks; a filament hotter than any waits for a pull request raising
the ceiling.

### Which filament settings are offered, and what bounds each

The pinned Orca has 126 filament settings. Each is read with its kind from Orca's source, and
whoever integrates an Orca version classifies each one, so a setting a new Orca adds is never
offered unseen.

- **Never offered: every setting that holds text,** 16 of them: three hold custom G-code,
  which runs on the printer; then the material (it stays the catalog filament's, because the
  Send step compares it with the printer's spools), the profile's bookkeeping (what it fits,
  what it inherits, its nozzle variants), the notes, the vendor, the colour, and three tables
  in a text form of Orca's own. Settings Orca shows on no page are not offered, nor the
  recommended temperature range, which only feeds the note above.
- **On and off** settings (19): "On" or "Off". **Choices** (3): one of Orca's values.
- **Numbers** (88 whole numbers, decimals and percentages): ASCII digits with one minus sign
  and one decimal point, a percent sign where the form takes one, at most 40 characters,
  within Orca's least and greatest values. PenguinSlicer sets a least value above 0 for the
  filament's diameter and its flow limit, where Orca's own explanation says zero is wrong,
  and the temperature ceilings. Where no greatest value is set, the slice job's time and
  memory limits bound whatever Orca does with a strange figure.

So no offered value can hold a letter, a line break, a brace or a semicolon, and no text a
user types reaches Orca ([Security](#security)).

### Save as profile

The dialog "Save as profile" offers two choices:

- **New profile for PETG**, chosen first, with "Name" (at most 40 characters) and "What it is
  for" (at most 120), which becomes the option's tooltip on the Profile menu. The
  configuration requires both.
- **Replace Structural**, the profile the plate uses.

Filament changes are saved in the profile with its process setting changes; no other thing is
made or named. When the plate changes a filament setting kept for each flow, the dialog says
under the choices "Filament settings are saved for a High Flow nozzle." **Save** and
**Cancel** close it; Save is off while a field is empty, and reads "Saving…" while the save
and its check run. A taken name shows in red as it is typed: "PETG already has a profile named
Low fan. Choose another name."

A new profile takes the plate's process profile for the plate's printer profile, and the
starting profile's choices for the others; it starts from the starting profile's changes with
the plate's on top. Replace does the same over the profile: every value the plate changed is
set, for the plate's nozzle flow where a setting is kept for each flow, and every other value
the profile holds stays as it was. A value a user typed is kept as typed, even where it equals
Orca's. **After saving,** the plate uses the saved profile with no changes left, advanced
settings stays open, and the panel says "Saved Low fan for PETG. Everyone in 6238 (Popcorn
Penguins) can now choose it." or "Saved the new settings of Structural."

**When another user saved first,** the dialog follows the one rule of
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md): it
stays open with the user's entries, shows that design's message above its buttons, and offers
**Save again**, which makes the same save on the newer document. If that document took the
new name, the taken-name line shows; if it removed the profile being replaced, the choice
moves to "New profile for PETG" with the old name filled in.

### The Profiles section of the configuration area

The configuration area and its sections belong to the editing design; **Profiles** is this
design's screen. It shows each filament with its profiles under it, in the Profile menu's
order, each row with the profile's name and what it is for. At the foot a muted line says: "A
new profile is made in advanced settings, with Save as profile." A row opens the
profile's screen, which saves one change at a time with its **Save**:

- **Name** and **What it is for**, and **Remove this profile**;
- **What it changes**, in advanced settings' words: "Wall loops 6 · Fan min speed 10 %
  (filament)". A filament setting kept for each flow shows one field for each nozzle flow
  among the Onshape group's printer profiles: "Nozzle temperature (filament) · Standard
  nozzle 230 °C · High Flow nozzle 245 °C". An empty field prints the catalog filament's value;
  values are checked as typed, as in advanced settings;
- **Print settings**: one line for each printer profile the Onshape group slices for, each a
  menu of every process profile Orca ships for it. The line reads the printer profile, then the
  printers that select it or "For download": "Bambu Lab H2S, 0.6 mm High Flow nozzle · Shop
  H2S, Garage H2S". With no printer and none for download, the one line is the built-in
  default's printer profile alone. The menu's first entry, "Automatic: 0.24mm Balanced
  Quality", shows what the catalog's rule picks, and holds until a user picks another.

With the wider catalog design's rule behind "Automatic", every profile slices on every
printer profile its filament fits; nothing reads "not set up". Chosen print settings off the
offered list read "No longer offered" and still slice; ones the catalog lost read as the
wider catalog design gives it: "PenguinSlicer can no longer slice with the print settings
0.24mm Balanced Quality. Choose others for Structural." A saved setting PenguinSlicer no longer
has shows its line with **Drop this setting** beside it.

**Rename** changes only the name shown: plates find their profile by a hidden identifier, so
a plate open in someone's browser keeps its profile and its unsaved changes.

**Remove** asks once: "Remove Low fan from PETG? Parts set to print with it change to
Structural, the first profile of PETG." The buttons, and what an open plate then shows, are
the editing design's. The only profile of a filament cannot be removed (tooltip "PETG needs
at least one profile.").

New settings are changed where they were made: on a plate, in advanced settings, with Save as
profile.

## How a plate is sliced with a profile's filament changes

The slice service never reads an Onshape group's configuration. For a plate whose profile
changes filament settings, the page takes the catalog filament's filament profile for the
plate's printer profile, as for any filament, and sends it with the profile's filament changes
for the plate's nozzle flow (the plate's own changes on top). The slice service checks them,
writes that filament profile with the changes over it, under its own name, into a file of its
own for that slice job, and slices. Nothing is kept afterwards.

A changed value prints as typed on every printer profile of its flow. Orca's own values can
differ by printer: Generic PETG's flow limit is 12 mm³/s on the H2S and 8 on the A1. A profile
that sets 15 prints 15 on both; one that does not change it prints each printer's own.

**The checks.** The page checks each value as it is typed, against the same values at every
setting's bounds that the slice service's suite is held to. The slice service checks again
at every slice, since a configuration may predate an Orca upgrade. A save that adds or
changes a profile's changed settings or its chosen process profiles is checked by the slice
service inside the editing design's save, before anything is written, for each printer
profile the Onshape group slices for at that moment: each changed setting is offered and its
value fits, and each chosen process profile fits. A filament that does not fit one of those
printer profiles is not an error: it is greyed for that printer, as the wider catalog design
shows. A printer added later is checked at its first slice. A rename or a removal needs no
check. **Every profile of the built-in default meets the same checks** in the fast suite, on
every printer profile its catalog filament fits, and the real-Orca suite slices each one once
on a printer profile it names.

## What the printer is told at Send

Nothing new. The sliced file carries the catalog filament's material and filament id, so the
Send step treats a profile's filament changes as its catalog filament: a PETG profile with
less fan preselects the spool an ordinary PETG plate does: right for one spool tuned two ways,
wrong for two spools. The backlog entries on that preselection and on an Onshape group's own
label for a filament source stay. The report of sends names each send's filament and profile
as the configuration names them, beside the catalog filament, so it shows how often this
arises.

## G-Flex PETG, an item of the built-in default

G-Flex PETG works as a profile an Onshape group makes. The built-in default's third filament,
"G-Flex PETG", is on the catalog filament Generic PETG. Its one profile, "Standard", holds
PETG's Structural print settings and, as changed filament settings, every value the filament
profile of [G-Flex PETG as a filament](2026-12-13-g-flex-petg-filament-design.md) replaces
today, all 29: among them 230 °C on a standard nozzle and 245 °C on a High Flow one,
Polymaker's filament id PMPE20, its vendor and its range ending at 240 °C. A built-in default
profile may hold any filament setting, so nothing is lost. What a user sees:

- **The Settings step:** "G-Flex PETG", then "Standard", as today; the Filament tab reads
  "Based on Generic PETG" with Standard's values, the id, vendor, range and the settings on no
  page of Orca's under "Also set by Standard".
- **The Send step:** as today. The sliced file's material is PETG and its id PMPE20, so a spool
  reported as PMPE20 is preferred (none is), else every PETG source; the plate-clear line ends
  "and G-Flex PETG is loaded".
- **The sliced file:** every value as today; only the filament profile's name inside it reads
  "Generic PETG @BBL H2S", where it read "Polymaker G-Flex PETG @BBL H2S".
- **The printer's screen:** the material, colour and id as today; whether it shows the
  filament profile's name is not seen, since G-Flex PETG has never printed.
- **The report of sends:** "G-Flex PETG · Standard", beside "Polymaker G-Flex PETG", the name
  of the id PMPE20, as today.
- **Which printers:** every printer profile Generic PETG fits, where today only the H2S's 0.4
  and 0.6 mm nozzles; untried beyond the H2S.

## A profile made on the page, shipped with PenguinSlicer

**The requirement.** A profile an Onshape group made on the page can become one
PenguinSlicer ships, by a copy and not a rewrite: the shape a profile is saved in on the page
is the shape the built-in default holds. A command, run by an agent, takes a named profile from
a named Onshape group's configuration and writes it as an item of the built-in default, with
its filament when the built-in default has none of that name, and adds the history line "Added
the profile Low fan of PETG." It refuses, with a sentence naming the reason, a name the
built-in default already holds in that place (a profile of that name in the filament, or a
filament of that name on another catalog filament), and a profile whose catalog filament or
chosen print settings the catalog does not hold or offer. Committed and deployed, the item
reaches every Onshape group that has not removed that filament; the Onshape group it came from
keeps its own and sees no history entry for it.

**The check.** Tests save a profile through the page's save, copy it with the command under an
existing filament and as a new one, and read each as an Onshape group with no differences: the
written file passes the built-in default's checks, and the plate configuration it slices with
equals the source Onshape group's on each printer profile. Each refusal is produced on purpose.

## When things fail

- **The slice service cannot be reached during a save** that needs its check: the save is
  refused with the service's two sentences, and the dialog or section keeps the changes.
- **A catalog filament the catalog no longer holds** (an Orca upgrade took it out): the
  filament is lost, with its profiles, as the wider catalog design describes. One taken off the
  offered list still slices, marked "No longer offered".
- **A saved setting PenguinSlicer no longer has** (a new Orca dropped it), or a saved value
  outside a new Orca's bounds: the page sees it in the table of settings and does not submit,
  saying "Low fan holds Pressure advance model, a setting PenguinSlicer no longer has." and
  "Choose another profile, or drop the setting in the configuration's Profiles." Nothing is
  dropped silently.
- **The configuration is full** (256 kB, the editing design's limit): "The configuration of
  6238 (Popcorn Penguins) is full." and "Remove profiles you no longer use, then save again."

## What is kept where, and who can see it

Profiles live in the Onshape group's configuration in the state bucket; only users signed in
to that Onshape group read or change them. Unsaved changes stay on the plate in the browser;
the slice service holds a plate's built filament settings only for its slice job. Each slice
job's line in the log names its filament and profile by identifier and name, so a rename does
not split the report of sends. Sentry may receive a filament's and a profile's name, as it may
a user's name; never a part's name or a serial number.

## Older pages and deploys

The slice service is deployed first. A page sends the new fields only for a plate that needs
them, so other plates slice against any slice service. A page loaded before a deploy has no
Filament tab until it reloads itself, and reads today's document, as the editing design says,
which holds no profile with filament changes; its G-Flex PETG still names Polymaker's filament
profile, which stays in the profile catalog until pages of before are no longer served and
leaves in the release after.

## New entities and identifiers

| Entity | Identifier | Lives | Made, renamed, removed |
|---|---|---|---|
| Profile | The editing design's hidden identifier; one of the built-in default's is fixed in the repository | The configuration, under its filament | Made by Save as profile, the editing design or the copy command; renamed and removed in Profiles |

## Security

Every user of an Onshape group may make, change and remove its profiles. Nothing secret is added. The
rule touched is the one for hostile input: typed values now reach Orca's filament profile.

**The requirement: nothing a user types into a profile can run a program, write a file on the
server, or add an instruction to the sliced file.** It holds because:

- no setting that holds text, G-code or a condition Orca evaluates is offered, and the
  table's build fails if such a setting is ever classified as offered;
- every offered value is "On", "Off", one of Orca's choices, a number of the form above or
  the word for someone else's value, checked by the page, at every slice and inside the save;
- a setting the page does not offer is accepted at a slice only with the value a built-in
  default profile holds for it, which the slice service reads from the repository;
- the slice service writes the filament profile under the catalog's own name, into a file it
  names itself, so no typed name reaches Orca.

## Risks and what is not known

The H2S is believed to print a profile's filament changes as its catalog filament, since the
material and id are the catalog filament's; only catalog profiles have printed, so the first
such print is the calibration run. G-Flex PETG has never printed, and on a printer other than
the H2S its values are Polymaker's H2S differences over that printer's Generic PETG, a mix
nobody has sliced or printed. What the H2S and the other models do with a temperature past
their hotend is not known; the ceiling binds first.

## What the owner must do

Nothing beyond approving this design: no choice is left here. The one owner's choice left in
the six designs is [Sentry's](2026-12-15-sentry-design.md#the-owners-choice-one-sentry-project-or-two).

## What this design needs from the others

- [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
  the profile's shape, in the built-in default and the differences alike, with its changed
  filament settings; its save, with the slice service's check inside it and its rule when
  another user saved first; what an open plate does when its profile changed or went; a
  built-in default item left out where an Onshape group's own holds its name.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): its rule for a
  process profile not chosen; the process profiles fitting a printer profile; a catalog
  filament's filament profile for a printer profile; "No longer offered" and lost.
- [Several printers](2026-12-15-several-printers-design.md): the printer profiles an
  Onshape group slices for, and the rule for the plate's target.
- [Sentry](2026-12-15-sentry-design.md): a filament's and a profile's name among its allowed
  fields; a refused filament setting is a user's error, not the service's.

## Differences from the code as built

- Advanced settings has no tabs and no Save as profile; the changes box lists process setting
  changes only.
- The table of settings, its classification and the plate configuration cover process settings
  only ("Only the process profile's values are ever replaced").
- The configuration holds no filament changes and no save is checked; its annotated example
  says another temperature needs another Orca filament profile. The page writes no
  configuration. The plan's backlog entry keeps its second half once this is built.
- **G-Flex PETG** is an own filament profile, `Polymaker G-Flex PETG @BBL H2S`, built into the
  profile catalog at a release from a file of its own kind in `slice/`, fitting the H2S's 0.4
  and 0.6 mm nozzles only; the built-in default's third filament names it. It becomes the
  built-in default item above, which fits every printer profile Generic PETG fits and whose
  sliced file names the filament profile "Generic PETG @BBL H2S"; every value, the id PMPE20
  and the Send step stay as built. The own filament profiles and their build rules leave in the
  release after the one that stops serving pages of before; PMPE20 stays in the table of names.
