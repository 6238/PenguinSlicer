# Advanced settings, and every setting you can change

<!-- covers: screens advanced -->

[Advanced settings](glossary.md#advanced-settings) holds every slicing setting you can change. You
open it from the Settings step with the **Advanced settings** button, or, once you have changed a
setting, from a line of the yellow box that takes that button's place there and lists your changes
([Advanced settings](settings-step.md#advanced-settings) on the Settings step). It covers the whole panel until you press **Back to
Settings**.

It shows Orca Slicer's own names, sections and explanations for its settings. PenguinSlicer slices
with Orca Slicer (version 2.4.2), so if you know Orca, you find each setting where Orca has it, and
anything written about Orca's settings applies here. PenguinSlicer takes the list of settings from
Orca's source code, so the list changes when PenguinSlicer moves to a new version of Orca.

A change you make here applies to the parts you are printing now, on top of the
[profile](glossary.md#profile) chosen on the Settings step. To keep a set of changes for next time,
save them as a profile ([Save as profile](advanced-settings.md#save-as-profile)).

## The two tabs

![Advanced settings on the Print settings tab, with one value changed](picture:advanced-settings-tabs)

The view has a header with the word PenguinSlicer and the
[printer-status icon](glossary.md#printer-status-icon), then the title Advanced settings with the
profile's name and how many settings are changed, and the **Reset all** and **Save as profile**
buttons. Under it are two tabs:

- **Print settings**: how the printer prints, such as layer height, walls, infill, speeds and
  supports. Its first line names the Orca print settings these values are based on, such as 0.24mm
  Balanced Quality @BBL H2S 0.6 nozzle.
- **Filament**: how the filament is melted and cooled, such as nozzle temperature and fan speeds. Its
  first line names the filament in Orca's catalog these values are based on, such as Generic PETG.

A tab with changes shows its count, such as Filament · 1 changed.

The first time the Filament tab opens, it asks PenguinSlicer's server for the filament's values on
your printer and nozzle, and says "Reading the filament settings…" until they arrive. If they cannot
be read, the tab shows no settings and says "Something went wrong inside PenguinSlicer." with "Tell
PenguinSlicer developers what you were doing when it happened."
([Reporting a problem](when-something-goes-wrong.md#reporting-a-problem) says how to report it). Nothing else is affected,
and the tab asks again the next time you open advanced settings.

Some filament settings can be left to the printer or to the print settings. Such a setting has a
menu before its field. Choose the printer's value or the print settings' value there, or choose to
type your own.

After the last section, the Filament tab may list what the profile sets beyond the settings offered
here, under "Also set by Structural" (or the profile's name). Those are shown but cannot be changed.

## Sections and quick changes

The settings are in Orca's sections, in Orca's order. With Orca 2.4.2, Print settings has six
sections (Quality, Strength, Speed, Support, Multimaterial and Others) and Filament has four (Filament,
Cooling, Setting Overrides and Multimaterial). Each section is split into smaller titled lists, such
as Precision, that open and close.

- In a narrow panel, each section is a card with its name and a chevron. Each card opens and closes
  by itself.
- In a wider panel, the section names are in a column on the left, with the chosen section's
  settings beside them.

Each section's name shows its count of changed settings, and so does each of its smaller lists. One
button, a double chevron, opens or closes every list of a section; its tooltip says Expand all or
Collapse all. While you scroll through a long section, its name stays pinned at the top.

Everything starts open the first time advanced settings is shown. Advanced settings remembers what
you close until the page is reloaded.

There is no search box and no filter. To find what you changed, use the counts beside each section,
or go back to the Settings step: its changes box lists every change, and so does the pill that counts
your changes in the [summary](glossary.md#summary) under the header
([The summary](settings-step.md#the-summary)).

Four quick changes on the Settings step, Infill, Walls, Supports and Bed adhesion, change settings
you also find here; Bed adhesion stands for two, Brim type and Raft layers. Point
at a setting's name to read Orca's explanation of it. For those five settings, the tooltip ends, for
example, "Also on the Settings step as Infill." A quick change and the setting here are the same change.

### Each setting's control

A setting is a row: its name, its control and its unit.

- A setting with fixed choices is a menu of Orca's choices. A setting that is on or off is a menu of
  Off and On.
- A number is a number field, with Orca's unit after it.
- A setting that takes a length or a percentage of one, such as 0.62 or 110%, is a text field.

## A changed setting

A changed setting has a tinted background, a bar on its left and a dot after its name. The line under
it gives the profile's value and a **Reset** link that puts that one setting back.

Your changes are part of your work. They are kept in your browser in the order you made them, and
they come back after a refresh, as does advanced settings itself if it was open.

## Reset and Reset all

- **Reset**, under a changed setting, puts that setting back to the profile's value at once.
- **Reset all**, in the header, puts every changed setting back. It asks first, naming how many
  settings and the profile, with **Reset all** and **Keep my changes**.

Choosing another filament or profile on the Settings step also clears every change, since a change
only means something against the profile it was made on.

## A value the printer cannot take

PenguinSlicer checks what you type as you type it, against the same rules its slicer uses, so
nothing is sent that the slicer would refuse. A value that does not fit its setting is refused in red
under the field. That covers a value outside the setting's range, a value of the wrong form (a
fraction where a whole number is needed, letters where a number is needed) and a text too long. The
red line says what the setting must be and which value it keeps, or "Type a value that fits." The
setting keeps its last good value.

A figure past the setting's greatest value is refused as you typed it, for example "Nozzle
temperature must be at most 350, not 2400."

Under a nozzle temperature, a note says when the value is outside what the filament's maker
recommends, for example "280 °C is outside the 230 to 260 °C that Generic PETG recommends." This is a
note, not a refusal: you may have a reason.

After PenguinSlicer moves to a new version of Orca, a change kept in your browser may name a setting
that no longer exists, or a value the setting no longer takes. The slicer would refuse it, so
PenguinSlicer drops that change when the page opens.

Some printers take lower values than others, for example for acceleration. The Settings step checks
the profile's changes against the printer and nozzle you chose
([The check of a profile](settings-step.md#the-check-of-a-profile)).

### A filament setting kept for each nozzle flow

Some filament settings, such as the nozzle temperature, can be set separately for a standard nozzle
and a [High Flow](glossary.md#high-flow) nozzle, because the two melt plastic at different rates.
Standard and High Flow are the two kinds of [nozzle flow](glossary.md#nozzle-flow). The tables at
the end of this page mark these as Set per flow. A change to one of them here is for the flow of the
nozzle you chose, and a line under it says so, for example "For a High Flow nozzle. Set the standard
nozzle's in Structural's advanced settings in the configuration." The other flow's value is set in
the profile's own advanced settings, in the
[configuration area](glossary.md#configuration-area) behind the gear
([A profile's advanced settings](filaments-section.md#a-profiles-advanced-settings)).

### Settings that are not offered

Some of Orca's settings are not offered, and the slicer refuses them: settings that run a program,
name a file on PenguinSlicer's server, or hold custom G-code, since they would let anyone run
something on that server. Four settings that hold a piece of text in a form of Orca's own are not
offered either: the profile's notes, Insert solid layers, and the two infill rotation templates.

## Save as profile

![The Save as profile dialog open above the tabs](picture:save-as-profile)

**Save as profile**, beside **Reset all**, keeps your changes as a profile in the
[configuration](glossary.md#configuration) of the printer you chose. In an
[Onshape group](glossary.md#onshape-group)'s configuration, everyone in the Onshape group can then choose it. It is off while nothing is changed. It is the
quickest way to keep settings that printed well.

It opens a dialog above the tabs with two choices:

- "New profile for PETG" (with the filament's name): a new profile, starting from the profile you
  chose, with your changes on top.
- Replace and a profile's name: writes your changes over that profile. Every other setting it holds
  stays as it was.

Then:

- **Name**: 1 to 40 characters. A name the filament already has is refused as you type, for example
  "PETG already has a profile named Strong. Choose another name."
- **What it is for**: 1 to 120 characters. This is the profile's tooltip in the Profile menu.

The dialog explains what will be saved:

- "It takes Structural's layers, Medium, and serves every printer and nozzle." A profile is not tied
  to one printer: PenguinSlicer works it out for each printer and nozzle.
- When a change is to a filament setting kept for each flow, a line such as "Filament settings are
  saved for a High Flow nozzle." The other flow's value stays as it was.
- When you changed the layer height or a line width: "Layer height and line widths are not saved.
  They follow the nozzle and the layers." Those depend on the nozzle size, so a profile that fixed
  them would be wrong on another nozzle.

Press **Save**, or **Cancel** to close the dialog without saving. When it is saved, a message says,
for example, "Saved Strong for PETG. Everyone in Quillmont Makers can now choose it." or, for Replace,
"Saved the new settings of Structural." Your parts then use the saved profile, with no changes left.

If another user saved a change to the configuration after the dialog opened, nothing is saved yet.
The dialog says who saved and when, then "Save again to add your change to theirs, or leave without
saving." (or, when they changed the same profile, "Save again to replace their change with yours, or
leave without saving."), with **Save again** and **Leave without saving**.

If the filament itself was removed meanwhile, the dialog says "PETG is no longer in the configuration,
so the profile cannot be saved." and "Your changes stay in advanced settings."

The slicer accepts a new profile
and makes a [sliced file](glossary.md#sliced-file), but that does not show how it prints. Look
closely at the first print from a new profile. [The built-in profiles](built-in-profiles.md#the-four-profiles) explains what each
built-in profile is for, which helps when you choose one to start from.

### A profile that holds a setting PenguinSlicer no longer has

When PenguinSlicer moves to a new version of Orca, a setting may disappear or stop taking a value it
used to take. A profile someone saved in the configuration may still hold it. Such a profile stops the slice at
the Preview step, before anything is sent, with **Back to Settings**. The message names the profile
and the setting, then says "Choose another profile, or drop the setting on Structural's screen in the
configuration." (with the profile's name).
[A setting PenguinSlicer no longer has](filaments-section.md#a-setting-penguinslicer-no-longer-has)
describes the fix. A built-in profile is never refused this way: it ships with PenguinSlicer, and the
slicer checks it.

## Every setting you can change

The tables below come straight from PenguinSlicer's list of settings, so they match what advanced
settings offers. Print settings come first, then filament settings, one
table for each section and each of its smaller lists. Each row gives:

- Setting: the name advanced settings shows;
- Unit: the unit after its field, if any; % means a percentage;
- Values: the range or choices it takes;
- Nozzle: Follows the nozzle, for a setting PenguinSlicer sets from the nozzle size and the profile's
  Layers (layer height and line widths), which no profile can fix; or Set per flow, for a filament
  setting kept apart for standard and High Flow nozzles;
- Orca Slicer's explanation: Orca's own text for the setting, marked as Orca's.

<!-- generated: settings-table -->
