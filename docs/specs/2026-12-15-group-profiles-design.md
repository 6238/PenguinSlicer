# Profiles an Onshape group makes for itself: design

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. A user who has tuned a plate in advanced settings can keep that tuning:
"Save as profile" stores it in the Onshape group's configuration under a name, and every user
of the Onshape group can then pick it from the Profile menu. The tuning may change the
filament's own settings as well as process settings. The owner asked for it on Tue
2026-12-15. It is the first half of the backlog entry "Profiles made and edited from advanced
settings, and advanced settings turned off for some users"
([Known future work](../plans/penguin-slicer-plan.md#known-future-work)). The builders' detail
is in [the details file](2026-12-15-group-profiles-design-details.md), not needed to approve it.

## The problem

Today a user can change any of 334 process settings in advanced settings, for one plate only,
in that browser. Keeping them means a configuration document written by hand and placed in
the state bucket by the owner. Filament settings cannot be changed at all: an Onshape group that wants
PETG at 240 °C, or with less fan for stronger layers, has no way to get it. PenguinSlicer's
one filament profile of its own, G-Flex PETG, took a file in the repository and a release.

## Terms

The terms of [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) hold
here: a **printer profile** is an Orca printer profile with a nozzle flow (standard or High
Flow); a **catalog filament** is one row of Orca's filament page ("Generic PETG"), with one
**filament profile** for each printer profile it fits; a **process profile** is one of
Orca's process profiles, which the screens call "print settings", and a **process setting** is
one value a process profile holds. Also:

- An Onshape group's **filament** is an entry of the Filament menu ("PETG"), on one catalog filament.
- A **configuration profile** is an entry of the Profile menu under a filament (Structural,
  Draft, Low fan): a name, what it is for, the process settings it replaces, and, for each
  printer profile where a user chose one, its process profile. "Profile" alone means a
  configuration profile.
- An **own filament profile** is one PenguinSlicer ships, a parent and the filament settings
  it replaces ([the G-Flex PETG design](2026-12-13-g-flex-petg-filament-design.md)). An
  **Onshape group's filament profile** has the same form but is the Onshape group's, made by a user and kept
  in the configuration. Its **parent** is a catalog filament, so it has a form on every
  printer profile that catalog filament fits.

## What the work does

- Advanced settings gains a **Filament** tab beside **Print settings**, the tab that holds the
  process settings. A plate's filament changes are sliced like its process setting changes.
- **Save as profile** stores the plate's changes as a new configuration profile, or into the
  one the plate uses. Filament changes become an Onshape group's filament profile, which that
  configuration profile prints with.
- The configuration area's **Profiles** section is this design's screen: there each profile
  is renamed, removed and given its process profile for each printer profile.
- The slice service builds an Onshape group's filament profile at each slice, with the checks the
  release build makes for an own filament profile, and checks inside the save as well.

The Settings step gains one word in the changes box and the printer is told nothing new;
everything else sits inside advanced settings and the configuration area.

## What a user sees

### The Settings step

The changes box lists filament changes with process setting changes. A filament setting's line
ends with "(filament)", the Filament tab's name: "Nozzle temperature 240 °C (filament)". The
heading counts every change ("3 settings changed from Structural"), and changing the
filament or the profile clears every change, with the caution the step gives.

### Advanced settings

The header keeps "Advanced settings", "Structural, 3 changed" and **Reset all**, and gains
**Save as profile** beside Reset all, enabled once a setting is changed. Under it are two
tabs, **Print settings** and **Filament**, each with its count when it has changes ("Filament
· 1 changed"). Print settings opens first, unless a line of the changes box opened a filament
setting. Filament holds Orca's filament pages in Orca's order (at Orca 2.4.2: Filament,
Cooling, Setting Overrides, Multimaterial), drawn with Orca's labels and explanations. Its
first line names what the plate prints with: "Filament profile: Generic PETG", or "Filament
profile: PETG Low fan, based on Generic PETG". A setting on Setting Overrides may be left to
someone else's value, as in Orca: "Printer's value" for retraction, "Print settings' value"
for ironing.

The Filament tab's values are read when advanced settings opens. If they cannot be read, the
tab shows the service's two sentences for a failure of the service and cannot be changed.

A temperature the user changed outside the parent's recommended range for the plate's printer
reads "260 °C is outside the 220 to 240 °C that Polymaker G-Flex PETG recommends." Under the
recommendation of [the owner's choice on temperatures](#the-owners-choice-a-temperature-far-past-what-a-printer-takes),
one past PenguinSlicer's ceiling is also refused as it is typed.

### Which filament settings are offered, and what bounds each

The pinned Orca has 126 filament settings. Each is read with its kind from Orca's source, and
whoever integrates an Orca version classifies each one, so a setting a new Orca adds is never
offered unseen.

- **Never offered: every setting that holds text,** 16 of them: three hold custom G-code,
  which runs on the printer; then the material (it stays the parent's, because the Send step
  compares it with the printer's spools), the profile's bookkeeping (what it fits, what it
  inherits, its nozzle variants), the notes, the vendor, the colour, and three tables in a
  text form of Orca's own. Settings Orca shows on no page are not offered, nor the
  recommended temperature range, which only feeds the note above.
- **On and off** settings (19): "On" or "Off". **Choices** (3): one of Orca's values.
- **Numbers** (88 whole numbers, decimals and percentages): ASCII digits with one minus sign
  and one decimal point, a percent sign where the form takes one, at most 40 characters,
  within Orca's least and greatest values. PenguinSlicer sets a least value above 0 for the
  filament's diameter and its flow limit, where Orca's own explanation says zero is wrong,
  and the temperature ceilings. Where no greatest value is set, the slice job's time and
  memory limits bound whatever Orca does with a strange figure.

So no offered value can hold a letter, a line break, a brace or a semicolon. The only typed
text that reaches Orca is an Onshape group's filament profile's name ([Security](#security)).

### Save as profile

The dialog "Save as profile" offers two choices:

- **New profile for PETG**, chosen first, with "Name" (at most 40 characters) and "What it is
  for" (at most 120), which becomes the option's tooltip on the Profile menu. The
  configuration requires both.
- **Replace Structural**, the profile the plate uses.

When filament settings changed, a line says where they go (recommended form of
[the owner's choice on naming](#the-owners-choice-how-an-onshape-groups-filament-profile-is-named-and-kept)):

- a new profile: "PenguinSlicer saves your filament changes as the filament profile PETG
  Low fan, based on Generic PETG." The name follows what the user types;
- replacing a profile on a catalog filament: "PenguinSlicer saves your filament changes as
  the filament profile PETG Structural, based on Generic PETG.";
- replacing a profile whose Onshape group's filament profile another profile shares: "Draft also
  uses the filament profile PETG Low fan. Saving changes Draft's filament settings too."

**Save** and **Cancel** close it; Save is off while a field is empty. A taken name shows in
red as it is typed: "PETG already has a profile named Low fan. Choose another name." When
"PETG Low fan" is taken as a filament profile's name, by the Onshape group or the catalog, the next
free of "PETG Low fan 2", "PETG Low fan 3" is used and the line shows it.

A new profile takes the plate's process profile for the plate's printer profile, and the
starting profile's choices for the others. **After saving,** the plate uses the saved profile
with no changes left, advanced settings stays open, and the panel says "Saved Low fan for
PETG. Every user of the group can now choose it." or "Saved the new settings of Structural."

**When another user saved first,** the dialog follows the one rule of
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md): it
stays open with the user's entries, shows that design's message naming who saved and when,
and offers **Save again**, which makes the same save on the newer document. If that document
took the new name, the taken-name line shows; if it removed the profile being replaced, the
choice moves to "New profile for PETG" with the old name filled in; if it removed the Onshape group's
filament profile being written into, Save again makes a new one with every value the user saw.

### The Profiles section of the configuration area

The configuration area and its sections belong to the editing design; **Profiles** is this
design's screen. It shows each filament with its profiles under it, in the Profile menu's
order. A profile's row shows:

- its name and what it is for, with **Rename** (both fields) and **Remove**;
- what it changes, in advanced settings' words: "Wall loops 6 · Nozzle temperature 240 °C
  (filament)", a value held for one nozzle flow marked so: "Flow limit 20 mm³/s (filament,
  High Flow nozzle)";
- when it prints with an Onshape group's filament profile, "Filament profile: PETG Low fan, based on
  Generic PETG"; that filament profile is listed and renamed in the Filaments section;
- **Print settings**: one line for each printer profile the Onshape group slices for, named as the
  catalog names it ("Shop H2S · Bambu Lab H2S, 0.6 mm High Flow nozzle"), each a menu of the
  process profiles the catalog lists as fitting it. Its first entry, "Automatic: 0.24mm
  Balanced Quality", shows what the catalog's rule picks, and holds until a user picks another.

With the wider catalog design's rule behind "Automatic", every profile slices on every
printer profile its filament fits; nothing reads "not set up". The section's **Save** saves.
A chosen process profile off the offered list reads "No longer offered" and still slices;
one the catalog lost reads as the wider catalog design gives it: "PenguinSlicer can no longer
slice with the print settings 0.24mm Balanced Quality. Choose others for Structural."

**Rename** changes only the name shown: plates find their profile by a hidden identifier, so
a plate open in someone's browser keeps its profile and its unsaved changes.

**Remove** asks once: "Remove Low fan from PETG? Parts set to print with it change to
Structural, the first profile of PETG." For the last profile printing with an Onshape group's filament profile it
adds "The filament profile PETG Low fan goes with it." The buttons, and what an open plate
then shows, are the editing design's. The only profile of a filament cannot be removed
(tooltip "PETG needs at least one profile.").

A profile's settings are changed where they were made: on a plate, in advanced settings,
with Save as profile and Replace.

## How a plate is sliced with an Onshape group's filament profile

The slice service never reads a configuration. For a plate on an Onshape group's filament profile,
the page takes the parent catalog filament's filament profile for the plate's printer
profile, as for any filament, and sends it with the Onshape group's replaced settings (the plate's
own changes on top) and the Onshape group's filament profile's name. The slice service checks them,
writes that filament profile with the replaced settings over it into a file of its own for
that slice job, and slices. Nothing is kept afterwards.

A replaced value prints as typed on every printer profile. Orca's own values can differ by
printer: Generic PETG's flow limit is 12 mm³/s on the H2S and 8 on the A1. A profile that
sets 15 prints 15 on both; one that does not change it prints each printer's own.

**The checks.** The page checks each value as it is typed, against the same values at every
setting's bounds that the slice service's suite is held to. The slice service checks again
at every slice, since a configuration may predate an Orca upgrade. A save that adds or
changes an Onshape group's filament profile, a profile's replaced settings or its chosen process
profiles is checked by the slice service inside the editing design's save, before anything
is written, for each printer profile the Onshape group slices for at that moment: each replaced
setting is offered and its value fits; the parent is a catalog filament; the name is no
catalog filament profile's; each chosen process profile fits. A filament that does not fit
one of those printer profiles is not an error: it is greyed for that printer, as the wider
catalog design shows. A printer added later is checked at its first slice. A rename or a
removal needs no check. A value equal to the parent's is not kept.

## What the printer is told at Send

Nothing new. The sliced file carries the parent's material and filament id, so the Send step
treats an Onshape group's filament profile as its parent: a PETG profile with less fan preselects the
spool an ordinary PETG plate does: right for one spool tuned two ways, wrong for two spools.
The backlog entries on that preselection and on an Onshape group's own label for a filament source
stay; the report of sends names the Onshape group's filament profile, so it shows how often it arises.

## When things fail

- **The slice service cannot be reached during a save** that needs its check: the save is
  refused with the service's two sentences, and the dialog or section keeps the changes.
- **A parent the catalog no longer holds** (an Orca upgrade took it out): slicing is refused
  with "PenguinSlicer can no longer slice with the filament profile PETG Low fan." and
  "Choose another profile for these parts."; its row in Profiles says the same and offers
  Remove. A parent taken off the offered list still slices, marked "No longer offered".
- **A saved setting PenguinSlicer no longer has** (a new Orca dropped it), or a saved value
  outside a new Orca's bounds: the page sees it in the table of settings and does not submit,
  saying "The filament profile PETG Low fan holds a setting PenguinSlicer no longer has:
  Pressure advance model." and "Choose another profile, or drop the setting in the
  configuration's Profiles.", where the row offers **Drop this setting**. Nothing is dropped
  silently.
- **The configuration is full** (40 Onshape group's filament profiles or 256 kB, the editing
  design's limits): "The group's configuration is full. Remove profiles you no longer use,
  then save again."

## What is kept where, and who can see it

Both kinds of profile live in the Onshape group's configuration document in the state bucket; only
users signed in to that Onshape group read or change them. Unsaved changes stay on the plate in the
browser; the slice service holds an Onshape group's filament profile only for its slice job. Each
slice job's line in the log names its Onshape group's filament profile by identifier and name, so a
rename does not split the report of sends. Sentry may receive a profile's name and an Onshape group's
filament profile's name, as it may a user's name; never a part's name or a serial number.

## Older pages and deploys

The slice service is deployed first. A page sends the new fields only for a plate that needs
them, so other plates slice against any slice service. A page loaded before a deploy has no
Filament tab until it reloads itself, and, by the editing design's rule, leaves every
profile on an Onshape group's filament profile out of its Profile menu, so its plate changes profile
with the notice it gives: an older page never prints an Onshape group's filament profile as its
parent.

## New entities and identifiers

| Entity | Identifier | Lives | Made, renamed, removed |
|---|---|---|---|
| Onshape group's filament profile | A hidden identifier of the editing design's form; the name (1 to 90 characters, no control character, unique, never a catalog filament profile's) is only shown | The configuration, in the editing design's one list (limit 40) | Made by Save as profile; renamed in Filaments, which changes only the name; removed with the last profile printing with it |
| Configuration profile | The editing design's hidden identifier | The configuration, under its filament | Made by Save as profile or the editing design; renamed and removed in Profiles |

## Security

Every user of an Onshape group may make, change and remove its profiles. Nothing secret is added. The
rule touched is the one for hostile input: typed values now reach Orca's filament profile.

**The requirement: nothing a user types into a profile can run a program, write a file on the
server, or add an instruction to the sliced file.** It holds because:

- no setting that holds text, G-code or a condition Orca evaluates is offered, and the
  table's build fails if such a setting is ever classified as offered;
- every offered value is "On", "Off", one of Orca's choices, a number of the form above or
  the word for someone else's value, checked by the page, at every slice and inside the save;
- the one typed text that reaches Orca, an Onshape group's filament profile's name, holds no line
  break or control character (nor the characters some readers take as line ends), is written
  by the slice service only into the name field of a file it writes and names itself.

## Risks and what is not known

The H2S is believed to print an Onshape group's filament profile as its parent, since the material and
id are the parent's; only catalog profiles have printed, so the first such print is the
calibration run. What Orca does with the name in the sliced file is believed; the name's
bound makes it harmless either way, and the real-Orca test records it. Whether a fan setting
is among the 36 Orca keeps for each nozzle flow, and so what the second choice below means
for a fan value, is not settled.

## The owner's choice: how an Onshape group's filament profile is named and kept

**What it is.** Filament changes saved with a profile become an Onshape group's filament profile. Who
names it, and does it live as long as the profiles that use it, or until a user removes it?

**Today.** None exists; G-Flex PETG is the one own filament profile.

**Named by the page, removed with the last profile that uses it.** The save names it from the
filament and the profile ("PETG Low fan") and never asks. A user sees one line in the save
dialog and one in the removal question. Costs: a new profile with filament changes always
makes a new filament profile, so near-copies collect ("PETG Low fan 2") toward the limit of
40; replacing a profile that shares one changes its sharer too; the name does not follow a
later rename of the profile.

**Named and kept by the user.** The save asks for its name, or offers an existing one of the
same catalog filament. It stays in Filaments until a user removes it there, which names the
profiles using it and asks once, and any profile of a filament on that catalog filament can
choose it. Costs: one more field and choice at every save with filament changes, filament
profiles no profile uses that someone must tidy, and one more menu on a Profiles row.

**Recommendation:** named by the page. The dialog stays two fields, and the second form can
be added later on the same data.

**Not known:** how often an Onshape group tunes one spool for several profiles.

## The owner's choice: one value, or one for each nozzle flow

**What it is.** Orca keeps some filament settings once for each nozzle flow. Does a saved
change hold for both flows, or only for the flow the plate was sliced for?

**Today.** Orca 2.4.2 keeps 36 filament settings for each variant, among them nozzle
temperature, flow ratio, flow limit and retraction. Counted as files (more than the 1,997
filament profiles, since files that others inherit from count too), 1,022 of Orca's Bambu Lab
filament files list two variants (standard and High Flow), 996 list one or inherit their list
(mostly the A1, P1 and X1 families), and 180, all the X2D's, list four. In the 136 H2S
filament files the two values differ only for the flow limit (20 files), long retraction when
cut (3) and retraction length (1); nozzle temperature differs in none. G-Flex PETG differs in
5 of its 29 settings (230 °C standard, 245 °C High Flow). Today every plate is sliced for High
Flow. Under either option a plate's unsaved change is one value.

**One value for both.** One number on screen, printed on every nozzle. A flow limit raised to
30 mm³/s for High Flow is also asked of a standard nozzle, which cannot melt that fast, and
the print under-extrudes with no message. A profile over G-Flex PETG loses its 15 °C
difference for any setting it changes.

**One for each flow.** The saved value holds for the flow the plate was sliced for; the other
keeps the parent's. On the other flow, advanced settings says under the setting "Low fan
changes this for the High Flow nozzle only.", and the Profiles row names the flow; neither
shows where the parent lists one variant, as on an A1. A second user on a standard nozzle gets
the parent's value with nothing on the main screen saying so: silent too, but the value is
Bambu Lab's own for that nozzle. Costs: that line, a value per flow in the saved form, and an
Onshape group printing on both flows tunes each by slicing for it.

**Recommendation:** one for each flow. The setting Orca itself sets differently, the flow
limit, is where a wrong value does harm, and the silent case prints a sane value.

**Not known:** how many Onshape groups print one filament on both flows.

## The owner's choice: a temperature far past what a printer takes

**What it is.** A user who types 2400 for 240 °C: what stops it?

**Today.** Orca allows nozzle and chamber temperatures up to 1,500 °C and a bed up to 300 °C,
and its printer profiles state no hotend limit. Bambu Lab's filament files ask at most 320 °C
of the nozzle (PPS on the X1E) and recommend at most 340 °C, at most 110 °C of the bed and
65 °C of the chamber. That the H2S refuses a temperature beyond its hotend's is believed with
no source; nothing has been tried.

**A note only.** Nothing is refused. A changed temperature outside the parent's recommended
range shows the note given under advanced settings. A typed 2400 is saved and sent, and the
printer is the only guard.

**A refusal past a fixed ceiling,** with the note. The ceilings are PenguinSlicer's bounds in
the table of settings: nozzle 350 °C, bed 120 °C, chamber 70 °C, each a little above the
highest Bambu Lab asks. A typed 2400 is refused as it is typed: "Nozzle temperature must be
at most 350, not 2400." Cost: a filament hotter than any Bambu Lab profile waits for a pull
request raising the ceiling.

**A refusal outside the parent's range widened by a margin** (20 °C, say): tighter, but it
refuses deliberate tuning.

**Recommendation:** the ceiling, with the note. It stops typing mistakes, refuses nothing a
Bambu Lab profile asks, and uses the bounds the table already has.

**Not known:** what the H2S and the other models do with a temperature past their hotend.

## What the owner must do

Nothing beyond approving this design and choosing in the three sections above:
[how an Onshape group's filament profile is named and kept](#the-owners-choice-how-an-onshape-groups-filament-profile-is-named-and-kept),
[one value, or one for each nozzle flow](#the-owners-choice-one-value-or-one-for-each-nozzle-flow)
and [a temperature far past what a printer takes](#the-owners-choice-a-temperature-far-past-what-a-printer-takes).

## What this design needs from the others

- [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md): the
  one list of Onshape group's filament profiles with identifiers, a profile naming one, the profile's
  chosen process profiles; its save, with the slice service's check inside it and its rule
  when another user saved first; Filaments listing and renaming Onshape group's filament profiles;
  what an open plate does when its profile changed or went; its page leaving out a profile on
  an Onshape group's filament profile until the page can send that profile's settings.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): its rule for a
  process profile not chosen; the process profiles fitting a printer profile; a catalog
  filament's filament profile for a printer profile; "No longer offered" and lost.
- [Several printers](2026-12-15-several-printers-design.md): the printer profiles an
  Onshape group slices for, and the rule for the plate's target.
- [Sentry](2026-12-15-sentry-design.md): the Onshape group's filament profile's name among its
  allowed fields; a refused filament setting is a user's error, not the service's.

## Differences from the code as built

- Advanced settings has no tabs and no Save as profile; the changes box lists process setting
  changes only.
- The table of settings, its classification and the plate configuration cover process settings
  only ("Only the process profile's values are ever replaced").
- The configuration has no Onshape group's filament profiles and no save is checked; its annotated
  example says another temperature needs another Orca filament profile.
- The slice service builds own filament profiles only at a release; the page writes no
  configuration. The plan's backlog entry keeps its second half once this is built.
