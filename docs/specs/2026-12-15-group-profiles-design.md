# Profiles an Onshape group makes for itself: design

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. A user who has tuned a plate in advanced settings can keep that tuning:
"Save as profile" stores it in the Onshape group's configuration under a name, and every user
of the Onshape group can then pick it from the Profile menu. A profile is a filament's, not a
printer's or a nozzle's: it says how thick to print the layers and what to change, and serves
every printer type and nozzle. It is the first half of the backlog entry "Profiles made and edited
from advanced settings, and advanced settings turned off for some users"
([Known future work](../plans/penguin-slicer-plan.md#known-future-work)). The builders'
detail is in [the details file](2026-12-15-group-profiles-design-details.md); the screens'
look and words are [the mockup's at its fourth round](../mockups/before-other-groups/README.md);
where a sentence quoted here differs, it stands over the mockup's.

## The problem

Today a user can change any of 334 settings in advanced settings, for one plate only, in that
browser. Keeping them means a configuration document written by hand and placed in the state
bucket by the owner. Filament settings cannot be changed at all: an Onshape group that wants
PETG at 240 °C, or with less fan for stronger layers, has no way to get it. And a profile today
names Orca print settings for one nozzle, so three printer models with two or three nozzles
each, times the filaments, would leave a user keeping dozens of profiles.

## Terms

The terms of [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md#terms)
hold here. A **printer type** is a Bambu Lab model ("Bambu Lab H2S"), a **nozzle** a size and
a **flow** (standard or High Flow); parts are sliced for a printer type and a nozzle. **Orca's
printer profile** is Orca's description of one model with one nozzle size, never shown on the
page. A **catalog filament** is one row of Orca's filament page ("Generic PETG"), with one
**filament profile** for each of Orca's printer profiles it fits: its filament settings
(temperatures, fan, flow limit). **Orca print settings** are Orca's named set of settings for
one of Orca's printer profiles (layer height, speeds, walls), "0.30mm Standard @BBL H2S 0.6
nozzle", the same for both flows. A **setting** is one value, a **filament setting** one of a
filament profile's. **Advanced settings** is the screen where settings are changed.
Also:

- An Onshape group's **filament** is what the Filament menu lists ("PETG"), on one catalog
  filament.
- A **profile** is what the Settings step's Profile menu lists under a filament (Structural,
  Draft, Low fan): a name, what it is for, its **Layers** in a word (**Thin**, **Medium** or
  **Thick**), and its **changes**, the settings and filament settings it sets to other
  values. It prints with its filament's catalog filament. A profile's name and its Layers are
  independent: the built-in profile Draft has Layers Thick.
- The **built-in default** is the configuration PenguinSlicer ships; an Onshape group's
  configuration is stored as its differences from it
  ([editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md#differences-from-the-built-in-default)).
  The **configuration area**, its **band** (the one navigation line), **sections**, **items**
  and **tasks** are that design's. A printer's **fitted** nozzle is the one it last reported.

## What the work does

- **A profile is its Layers and its changes.** PenguinSlicer takes the Orca print settings for
  the printer type and nozzle chosen at the Settings step and the profile's Layers, by one
  table made from the catalog, applies the profile's changes, and shows which Orca print
  settings it took. Nobody picks Orca print settings anywhere.
- Advanced settings gains a **Filament** tab beside **Print settings**; **Save as profile**
  stores the plate's changes, filament settings included, as a new profile or into its own.
- **A profile's screen** in the configuration area holds its name, what it is for, its Layers
  and its changes, and leads to **its advanced settings**, where its changes are edited.
- The slice service builds a plate's filament settings at each slice from the catalog
  filament and the profile's changes, and checks them at each slice and inside the save.
- **A profile made on the page becomes one PenguinSlicer ships by a copy,** and **G-Flex
  PETG is such a profile** of the built-in default.

## Which Orca print settings a profile slices with

**The table of layers** is a file in the repository, made from the catalog at each build, one
row for each printer type and nozzle size (each of Orca's printer profiles), naming the Orca
print settings for Thin, Medium and Thick. The candidates are Orca's general-purpose sets for
that printer profile: every family but "Strength" and "High Quality", which Orca makes for a
purpose beyond the layer height ("0.24mm Draft", "0.16mm Optimal" and "0.24mm Balanced
Quality" are general-purpose).

- **Three candidates:** Thin, Medium and Thick in order of layer height.
- **More than three:** Medium is Orca's default for that printer profile, Thin and Thick the
  next thinner and thicker.
- **Fewer than three:** Medium is the default, the other set is Thin or Thick by its layer
  height, and a missing word takes the nearest set, Medium's; the Settings step's quiet line
  says which was taken.

The flow chooses nothing: Orca print settings serve both flows (seen in its files). On the
H2S, seen in Orca 2.4.2's files:

| Orca's printer profile | Thin | Medium | Thick |
|---|---|---|---|
| Bambu Lab H2S 0.2 nozzle | as Medium | 0.10mm Standard @BBL H2S 0.2 nozzle | 0.12mm Balanced Quality @BBL H2S 0.2 nozzle |
| Bambu Lab H2S 0.4 nozzle | 0.16mm Standard @BBL H2S | 0.20mm Standard @BBL H2S | 0.24mm Standard @BBL H2S |
| Bambu Lab H2S 0.6 nozzle | 0.18mm Balanced Quality @BBL H2S 0.6 nozzle | 0.24mm Balanced Quality @BBL H2S 0.6 nozzle | 0.30mm Standard @BBL H2S 0.6 nozzle |
| Bambu Lab H2S 0.8 nozzle | 0.24mm Balanced Quality @BBL H2S 0.8 nozzle | 0.32mm Balanced Quality @BBL H2S 0.8 nozzle | 0.40mm Standard @BBL H2S 0.8 nozzle |

The rows of the other printer types are believed until the table is made and checked while
building (on the X1 Carbon's 0.4 mm nozzle the rule gives "0.16mm Optimal @BBL X1C", "0.20mm
Standard @BBL X1C" and "0.24mm Draft @BBL X1C"); the mockup's names for them are samples. A
test holds every row to Orca print settings the catalog holds that fit that printer profile.
The interactions between printers, nozzles, filaments and profiles are expected to be revised
with experience (the owner, Wed 2026-12-16).

**What a profile's changes may hold.** Layer height and line widths follow the nozzle and the
profile's Layers, so they are never a profile's changes; the exact list of settings that follow
the nozzle is settled while building. Every other change is applied as it is, on every printer
type and nozzle. **The owner accepted the risk this carries:** a change tuned on one nozzle may
not suit another (six walls at 0.6 mm are thicker than six at 0.4 mm), and there are no
per-nozzle exceptions; only the filament settings Orca keeps for each flow hold a value for
each. A change the slice service's check refuses for the chosen printer type and nozzle is
caught before slicing ([below](#the-settings-step)).

## What a user sees

### The Settings step

The Settings step asks for the filament, the printer, the nozzle and the profile
([several printers](2026-12-15-several-printers-design.md#the-steps-from-settings-on)). Under the
Profile menu one quiet line says what slices: "Print settings: Orca's 0.24mm Balanced Quality
@BBL H2S 0.6 nozzle, with Structural's changes." Where the Layers word has no Orca print
settings of its own: "Print settings: Orca's 0.10mm Standard @BBL H2S 0.2 nozzle, with Pulley's
changes. Orca has nothing thinner for a 0.2 mm nozzle. Thin prints as Medium here."

**A change this printer type and nozzle do not allow** shows one amber sentence naming the
profile, the setting and the limit, and Next is off until another nozzle or profile is chosen:
"Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab A1 takes at most 12000
mm/s². Choose another nozzle or profile." (the A1's limit seen in Orca's printer profile; which
limits the slice service's check holds is settled while building).

The changes box lists filament changes with the others; a filament setting's line ends with
"(filament)": "Nozzle temperature 240 °C (filament)". The heading counts every change ("3
settings changed from Structural"), and changing the filament or the profile clears every
change, with the caution the step gives. When the chosen profile sets a filament setting for
the other flow only, one grey line says so: "Warm sets the nozzle temperature for a High Flow
nozzle only. On a 0.6 mm standard nozzle it prints Generic PETG's."

### Advanced settings

The header keeps "Advanced settings", "Structural, 3 changed" and **Reset all**, and gains
**Save as profile** beside Reset all, on once a setting is changed. Under it are two tabs,
**Print settings** and **Filament**, each with its count when it has changes ("Filament · 1
changed"). Each tab's first line names what it shows: "Based on 0.24mm Balanced Quality @BBL
H2S 0.6 nozzle", the Orca print settings the Layers took, and "Based on Generic PETG", the
catalog filament. Filament holds Orca's filament pages in Orca's order and labels (at Orca
2.4.2: Filament, Cooling, Setting Overrides, Multimaterial); a setting on Setting Overrides may
be left to someone else's value, as in Orca ("Printer's value", "Print settings' value"). A
built-in default profile may set filament settings the page does not offer, listed under "Also
set by Standard". If the Filament tab's values cannot be read, it shows the service's two
sentences and cannot be changed.

**One value for each flow.** Orca keeps 36 filament settings once for each flow, among them
nozzle temperature, flow ratio, flow limit and retraction; the part-cooling fan settings are
not among them (read in the pinned Orca's source). A change on a plate is for the nozzle
chosen's flow; under it: "For a High Flow nozzle. Set the standard nozzle's in Structural's
advanced settings in the configuration." A printer type whose filament profile holds one
value (the A1's) prints the profile's value for its own flow.

**Temperatures.** One outside the catalog filament's recommended range (or the profile's own)
reads "280 °C is outside the 220 to 270 °C that Generic PETG recommends." One past
PenguinSlicer's ceiling is refused as typed: "Nozzle temperature must be at most 350, not
2400." The ceilings, nozzle 350 °C, bed 120 °C and chamber 70 °C, are the table of settings'
bounds, each a little above the highest a Bambu Lab profile asks (320, 110 and 65).

### Which filament settings are offered, and what bounds each

The pinned Orca has 126 filament settings, each classified with its kind from Orca's source
at every Orca version taken, so a setting a new Orca adds is never offered unseen.

- **Never offered: every setting that holds text,** 16 of them (three hold custom G-code,
  which runs on the printer; the material stays the catalog filament's, since the Send step
  compares it with the printer's spools), settings Orca shows on no page, and the recommended
  temperature range, which only feeds the note above.
- **On and off** settings (19): "On" or "Off". **Choices** (3): one of Orca's values.
- **Numbers** (88): ASCII digits with one minus sign and one decimal point, a percent sign
  where the form takes one, at most 40 characters, within Orca's least and greatest values and
  PenguinSlicer's own (a least above 0 for diameter and flow limit, the ceilings); the slice
  job's time and memory limits bound the rest. No offered value can hold a letter, a line
  break, a brace or a semicolon ([Security](#security)).

### Save as profile

The dialog "Save as profile" offers **New profile for PETG**, chosen first, with "Name" (at
most 40 characters) and "What it is for" (at most 120, the Profile menu's tooltip), both
required, and the line "It takes Structural's layers, Medium, and serves every printer and
nozzle."; or **Replace Structural**, the profile the plate uses. When the plate changes a
filament setting kept for each flow, it adds "Filament settings are saved for a High Flow
nozzle."; when it changes the layer height or a line width, "Layer height and line widths are
not saved. They follow the nozzle and the layers." **Save** and **Cancel**; Save is off while a
field is empty and reads "Saving…" while the save and its check run. A taken name shows as
typed: "PETG already has a profile named Low fan. Choose another name."

A new profile takes the starting profile's Layers and changes with the plate's on top;
Replace sets every value the plate changed (for the nozzle chosen's flow where a setting is
kept for each) and leaves the rest. A typed value is kept, even where it equals Orca's.
**After saving,** the plate uses the saved
profile with no changes left, advanced settings stays open, and the panel says "Saved Low fan
for PETG. Everyone in 6238 (Popcorn Penguins) can now choose it." or "Saved the new settings
of Structural." **When another user saved first,** the dialog follows the one rule of
[the editing design](2026-12-15-editing-a-groups-configuration-design.md#when-another-user-saved-first),
with **Save again** and **Leave without saving**.

### A profile's screen and its advanced settings

A profile opens from its filament's section, one step below it, as one form by
[the area's rules](2026-12-15-editing-a-groups-configuration-design.md#the-configuration-area):
"Structural", then "Profile of PETG", which tells two profiles named Structural apart. Then:

- **Name**, **What it is for** and **Layers** (Thin, Medium, Thick).
- **What it changes**, a list in advanced settings' words: "Wall loops 6", "Sparse infill
  density 40 %", "Nozzle temperature 230 °C on a standard nozzle, 245 °C on a High Flow
  nozzle"; with none, "Nothing yet: Orca's print settings and Generic PETG's values as they
  are." A saved setting PenguinSlicer no longer has reads "Pressure advance model 0.02
  (filament): a setting PenguinSlicer no longer has." with **Drop this setting**, which marks
  it for the form's Save ("Pressure advance model is dropped when you save." with **Keep it**).
- **Edit advanced settings**, then a quiet example: "For example, on Shop H2S with a 0.6 mm
  High Flow nozzle, Structural prints with Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle
  and these changes." (the Onshape group's first printer with its fitted nozzle, or the
  built-in default's).
- The foot: Save, Revert and **Remove this profile**, off for a filament's only profile ("PETG
  needs at least one profile."). Remove asks "Remove Low fan from PETG? Parts set to print with
  it change to Structural, the first profile of PETG."

**Its advanced settings** take over the area's content: the band and Close stay, the back
button reads "‹ Structural", the title "Advanced settings", the line under it "Profile
Structural of PETG". Below, the wizard's own two tabs, rows and controls, "Based on Orca's
print settings for this profile's layers on the printer and nozzle chosen." on Print
settings and "Based on Generic PETG." on Filament: Orca's values for the plate's printer type
and nozzle. From 480 px the left side lists the tabs' groups of settings with the count of
changed values in amber; below 480 px they are the band's menu. Layer height and line widths
show Orca's value and cannot be changed. A changed value is marked as the wizard marks one,
with "Orca's value 3" and **Reset**; a setting kept for each flow always shows two fields,
**Standard** and **High Flow**, since one profile serves every nozzle. Save and Revert at its
foot act on the profile; the back button keeps what changed, so the profile's foot reads
"Changes not saved" and What it changes lists it.

**Add a profile**, a task of the filament's section ("A new profile of PETG"), takes Name, What
it is for and **Start from**, a profile of the same filament: "The new profile starts with the
layers and changes of Structural. Change them on its screen." **Add profile** opens it. A
rename changes only the name shown: plates find their profile by a hidden identifier.

## How a plate is sliced with a profile's changes

The slice service never reads an Onshape group's configuration. The page takes the Orca print
settings the table of layers gives for the plate's printer type and nozzle, and the catalog
filament's filament profile there, and sends them with the profile's changes, its filament
changes for the nozzle chosen's flow (the plate's own changes on top). The slice service checks
them, writes the filament profile with the changes over it, under its own name, into a file of
its own for that slice job, and slices. Nothing is kept afterwards. A changed value prints as
typed on every printer type: Generic PETG's flow limit is 12 mm³/s on the H2S and 8 on the
A1, and a profile that sets 15 prints 15 on both.

**The checks.** The page checks each value as it is typed, against the same values at every
setting's bounds that the slice service's suite is held to. The slice service checks again at
every slice, since a configuration may predate an Orca upgrade, and the page asks the same
check, with the limits of that printer type and nozzle, whenever the Settings step's printer
type, nozzle or profile changes. **A save is never refused for a printer's or a nozzle's
limit:** a profile serves every printer type and nozzle, so those limits are checked where the
printer and nozzle are known, at the Settings step. A save that adds or changes a profile's
changes is checked by the slice service inside the editing design's save only for what is
wrong whatever the printer: each changed setting is offered, has its form and lies within the
table of settings' own bounds, the same bounds the page holds as typed. Layers, a rename or a
removal need no check. **Every profile of the built-in
default meets the same checks** in the fast suite on every printer type and nozzle its catalog
filament fits, and the real-Orca suite slices each once on the H2S's 0.2 mm and 0.8 mm
nozzles beside the 0.6 mm one.

## What the printer is told at Send

Nothing new. The sliced file carries the catalog filament's material and filament id, so a
PETG profile with less fan preselects the spool an ordinary PETG plate does, right for one
spool tuned two ways and wrong for two spools; the backlog entries on that preselection and on
an Onshape group's own label for a filament source stay. The report of sends names each send's
filament and profile, so it shows how often this arises.

## G-Flex PETG, a profile of the built-in default

G-Flex PETG works as a profile an Onshape group makes. The built-in default's filament "G-Flex
PETG" is on the catalog filament Generic PETG. Its one profile keeps its name, "Standard", and
has PETG Structural's Layers, Medium, and changes, and, as filament changes, every value the
filament profile of [G-Flex PETG as a filament](2026-12-13-g-flex-petg-filament-design.md)
replaces today, all 29: among them 230 °C on a standard nozzle and 245 °C on a High Flow one,
Polymaker's filament id PMPE20, its vendor and its range ending at 240 °C. What a user sees:
the Settings step and the Send step as today; the Filament tab reads "Based on Generic PETG"
with Standard's values and "Also set by Standard"; the sliced file names the filament profile
"Generic PETG @BBL H2S" where it read "Polymaker G-Flex PETG @BBL H2S", every value as today;
the report of sends reads "G-Flex PETG · Standard". It fits every printer type Generic PETG
fits, untried beyond the H2S.

**The built-in default's profiles, converted.** Each named Orca print settings; each takes the
Layers word whose Orca print settings those are on the H2S's 0.6 mm nozzle
([the conversion](2026-12-15-editing-a-groups-configuration-design.md#older-pages-restarts-and-deploys)).
Structural, Mount, PLA Standard and G-Flex PETG's Standard named 0.24mm Balanced Quality and
become Medium; Draft named 0.30mm Standard and becomes Thick; Pulley named 0.18mm Balanced
Quality and becomes Thin. Each slices to the same result as before, which a real-Orca test
holds for every one, without exception.

## A profile made on the page, shipped with PenguinSlicer

**The requirement.** A profile an Onshape group made on the page can become one PenguinSlicer
ships, by a copy and not a rewrite: the shape a profile is saved in on the page is the shape
the built-in default holds. A command, run by an agent, writes a named profile of a named
Onshape group into the built-in default, with its filament when the built-in default has none
of that name, and adds the history line "Added the profile Low fan of PETG."; it refuses, with
a sentence naming the reason, a name already held there and a catalog filament not held or
offered. **The check:** a profile saved through the page's save and copied by the command
passes the built-in default's checks and slices with the same plate configuration as the
source Onshape group's on each printer type; each refusal is produced on purpose.

## When things fail

- **The slice service unreachable at a save:** the service's two sentences; the form keeps the changes.
- **A catalog filament the catalog no longer holds:** the filament is lost, with its profiles.
- **A saved setting PenguinSlicer no longer has** (a new Orca dropped it), or a value outside a
  new Orca's bounds: the page does not submit, saying "Low fan holds Pressure advance model, a
  setting PenguinSlicer no longer has." and "Choose another profile, or drop the setting on Low
  fan's screen in the configuration." Nothing is dropped silently.
- **The slice service refuses a slice anyway:** the Preview step's built failure, Orca's or the
  service's sentence under Details.
- **The configuration is full** (256 kB): "The configuration of 6238 (Popcorn Penguins) is
  full." / "Remove profiles you no longer use, then save again."

## What is kept where, and who can see it

Profiles live in the Onshape group's configuration in the state bucket, read and changed only
by its users. Unsaved changes stay on the plate in the browser or in an open profile's form;
the slice service holds a plate's built filament settings only for its slice job. Each slice
job's line names its filament, profile and the Orca print settings the Layers took. Sentry may
receive a filament's and a profile's name; never a part's name or a whole serial number.

## Older pages and deploys

The slice service is deployed first. A page sends the new fields only for a plate that needs
them. A page loaded before a deploy has no Filament tab until it reloads itself and reads
today's document; its G-Flex PETG still names Polymaker's filament profile, which stays in the
catalog until pages of before are no longer served.

## New entities and identifiers

| Entity | Identifier | Lives | Made, renamed, removed |
|---|---|---|---|
| Profile | The editing design's hidden identifier; one of the built-in default's is fixed in the repository | The configuration, under its filament | Made by Save as profile, Add a profile or the copy command; renamed and removed on its screen |
| A row of the table of layers | The name of Orca's printer profile | The repository, made at each catalog build | Never renamed; built again with the catalog |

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
- a profile's Layers is one of three words, and the Orca print settings a slice names must be a
  catalog entry that fits its printer profile, which the slice service checks, so no other
  name reaches Orca;
- the slice service writes the filament profile under the catalog's own name, into a file it
  names itself, so no typed name reaches Orca.

## Risks and what is not known

- **A change tuned on one nozzle may not suit another;** no per-nozzle exception exists, by
  the owner's decision. The H2S is believed to print a profile's filament changes as its
  catalog filament; only catalog profiles have printed, so the first such print is the
  calibration run.
- **The table of layers beyond the H2S** is believed until made and checked while building;
  on some nozzle sizes a word prints as Medium, as Thin does on the H2S's 0.2 mm nozzle.
- G-Flex PETG has never printed; on a printer other than the H2S its values are Polymaker's
  H2S differences over that printer's Generic PETG, a mix nobody has sliced or printed.

## What the owner must do

Nothing beyond approving this design: no choice is left here.

## What this design needs from the others

- [Editing](2026-12-15-editing-a-groups-configuration-design.md): the profile's shape; its save
  with the check inside it and the rule when another user saved first; the area's rules; the
  conversion; what an open plate does when its profile changed or went.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): the Orca print
  settings for each of Orca's printer profiles, a catalog filament's filament profiles, lost.
- [Several printers](2026-12-15-several-printers-design.md): the printer types and nozzles an
  Onshape group slices for, the printer and nozzle chosen at the Settings step.
- [Sentry](2026-12-15-sentry-design.md), built and not changed here: a filament's and a
  profile's name among its allowed fields; a refused filament setting is a user's error.

## Differences from the code as built

- Built in stage 1 of [the plan](../plans/2026-12-17-before-other-groups-plan.md) (Thu
  2026-12-17), under the screens: profiles with Layers and the table of layers, the filament
  settings and their classification, the configuration's filament changes, the one check at a
  save and at the slice, and G-Flex PETG as the built-in default's profile over Generic PETG;
  shipped Thu 2026-12-17. Built in stage 3 (Sun 2026-12-20), not yet shipped: advanced
  settings' tabs with the Filament tab, Save as profile, a profile's screen with its advanced
  settings, Add a profile and Remove this profile; the plan's backlog entry keeps its second
  half. The choices of stage 3 that differ from this text: a setting PenguinSlicer no longer has
  is named by Orca's name, since the table no longer holds its label; a built-in default profile
  is never refused before the slice nor marked for its settings beyond the table, which are
  listed under "Also set by"; a profile holding such a setting, or a value no longer taken, is
  refused at the Preview step as a plate not ready, and a value no longer taken has its own
  sentence; the Filament tab's values are asked once and asked again only at its next opening.
- **G-Flex PETG's own filament profile** stays in the profile catalog for pages of before,
  fitting the H2S's 0.4 and 0.6 mm nozzles only; the own filament profiles leave in the
  release after the one that stops serving pages of before.
- **From the text before the mockup rounds:** a profile's Orca print settings chosen for each
  printer type, the menu "Automatic: …", the Profiles section with one Save per change, the
  per-flow fields only for the Onshape group's flows, "Set the standard nozzle's in Profiles."
  and a choice named "Quality" (Draft, Standard, Fine), now Layers, are gone.
