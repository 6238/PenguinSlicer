# Filaments and profiles in the configuration area

A [configuration](glossary.md#configuration)'s [filaments](glossary.md#filament) and their
[profiles](glossary.md#profile) are what the Settings step offers for its printers. You add and change
them in the [configuration area](glossary.md#configuration-area). To make your first profile step by
step, read [Add a filament and make your own profile](filaments-and-profiles.md).

<!-- covers: screens config:filament/filament config:add_filament/search config:slicer_import/presets config:filament/add_profile config:filament/profile config:filament/profile_advanced -->

## A filament's section

![A filament's section](picture:filament-section)

The configuration area lists one section for each filament, in alphabetical order under the heading
**Filaments**, after **Printers**. Choose one to open its section.

**Profiles** lists the filament's profiles in the order the Settings step shows them. Each row gives
the profile's name, then what it is for and its [Layers](glossary.md#layers), such as Strong parts:
6 walls, 40% infill · Medium. A profile that holds a setting PenguinSlicer no longer has, or a value
it no longer takes, says so on its row in amber (see
[A setting PenguinSlicer no longer has](filaments-section.md#a-setting-penguinslicer-no-longer-has)).
Choose a row to open the profile's screen. **Add a profile** comes after the list.

Under **This filament** are:

- **Name**, the section's one field, with **Save** and **Revert**. A name has 1 to 40 characters.
  It may not be a name another filament already has, with capitals and small letters counted alike:
  "Another filament is already named orange petg."
- **From PenguinSlicer's catalog**, which you cannot change: the filament of PenguinSlicer's
  [catalog](glossary.md#catalog) this filament is made from, such as Generic PETG. To use another
  catalog filament, add a new filament.

The catalog can add a line to a filament:

- "No longer offered. It still slices." The catalog no longer offers this filament to add, but your
  filament keeps working.
- "PenguinSlicer can no longer slice with this filament. Add another filament and remove this one."
  (in amber) The catalog lost the filament, usually after PenguinSlicer moved to a new version of
  Orca Slicer. Parts set to it cannot be sliced until they use another filament.
- "Standard nozzle values on a High Flow nozzle." The catalog has no
  [High Flow](glossary.md#high-flow) form of this filament for one of your High Flow nozzles, so on
  that nozzle it slices with the values for a standard nozzle. That usually works, but check the
  result.

**Remove this filament** asks first, where the buttons were, naming every profile it takes with it
and, in an [Onshape group](glossary.md#onshape-group)'s configuration, saying that everyone in it loses them. After the removal, the area opens the next
filament by name. The button is off for the only filament: "The configuration needs at least one
filament." Parts that were set to a removed filament move to another on the Settings step, which
says what they now use.

## Add a filament

![Add a filament with a search typed and two filaments ticked](picture:add-filament-search)

**Add a filament** comes after the filaments in the list of sections. Its line says, for example,
"Filaments from PenguinSlicer's catalog, for Quillmont Makers". While PenguinSlicer reads its
catalog the screen says "Reading PenguinSlicer's catalog…"; it reads the catalog again each time
the screen opens.

A count line says how many filaments match, for your printers or for the model chosen. To narrow the
list:

- Type in **Search by name, brand or material**.
- Choose a **Brand** (it starts on **All brands**) or a **Material** (it starts on
  **All materials**).
- Choose a **Printer**. It starts on **Your printers**: the [printer types](glossary.md#printer-type)
  of the configuration's printers and of its For download list, or the Bambu Lab H2S when there are
  none. Choose one model to see what fits it, or **All printers**.

Each filament is a box to tick, with lines under its name where they apply:

- In use as and your filament's name, such as "In use as Generic PETG", for a catalog filament the
  configuration already has. You can still add it again.
- Not for and a model, such as "Not for a Bambu Lab A1.", where the filament does not fit that model,
  or "Not for your printers." when it fits none of them.
- The High Flow line above, where it applies.

A box stays ticked while a search hides it, so you can tick filaments from several searches. With
nothing matching, the screen says "No filament matches. Change the search or the menus."

**Add** adds every ticked filament in one save. PenguinSlicer gives each new filament one profile,
named Standard, with Medium layers. What it is for reads, for example, "Generic PETG as Orca ships it". So a new filament prints as Orca Slicer's profile does until you change it. On a Prusa, a brand's
filament takes a few values from Prusa's own settings
([Filaments on a Prusa](filaments-and-profiles.md#filaments-on-a-prusa)). A second filament made from the same catalog filament takes the next free number, such as
Generic PETG 2. Add then opens the first new filament's section, which lists in green every filament
added.

Add is off once the configuration would hold more than 20 filaments, counting those ticked, and its
tooltip says "The configuration holds at most 20 filaments." Leaving with boxes ticked asks "Leave
Add a filament? What you ticked is not kept."

## Import from Bambu Studio or Orca Slicer

![Presets read from a file, ready to add](picture:slicer-import)

**Import from Bambu Studio or Orca Slicer** comes after **Add a filament** in the list of sections. It
reads the presets you exported from either program and adds them to the configuration named in the bar.
[Import from Bambu Studio or Orca Slicer](filaments-and-profiles.md#import-from-bambu-studio-or-orca-slicer)
gives the steps, from the export on.

**Choose files** takes one or more files that end in .json, .zip, .bbscfg, .bbsflmt, .orca_printer or
.orca_filament. Your browser reads them. The files themselves are not sent to PenguinSlicer.

Each preset it can add is a box to tick. Under its name are the preset it is based on, how many changed
settings are taken, and what is not taken, with the reason. Each one has these fields:

- **Name**, the name it gets here. A name already used gets a number after it.
- **Filament**, for a profile: the filament it goes under, one of this import or one the configuration
  already has.

**Add** adds everything ticked in one save. If PenguinSlicer does not accept one of the presets, nothing is added and
the message names the preset.

### What an import takes

- A filament preset becomes a filament, made from the filament of PenguinSlicer's
  [catalog](glossary.md#catalog) that the preset is based on.
- Bambu Studio has filaments of its own for one printer, such as Generic PLA @BBL X1C. PenguinSlicer
  uses its own Generic PLA for that printer instead, and the row names both. The values you changed are
  the same. The others come from PenguinSlicer's filament and can differ from Bambu Studio's, such as a fan
  speed or the most plastic the filament can melt in a second, so compare them before you print.
- A process preset becomes a profile. Its [Layers](glossary.md#layers) are Thin, Medium or Thick,
  whichever is nearest to the preset's layer height, and the row says which one and its height.
- Filament settings belong to the profile here. So an imported filament's changes are in every profile
  added with it. A filament that comes without a process preset gets one profile, named Standard, with Medium
  layers.
- A profile that goes under a filament you already have takes the filament settings that all of that filament's
  profiles share.
- A filament preset that says nothing about [High Flow](glossary.md#high-flow) nozzles changes the
  values for a standard nozzle only, as it does in Bambu Studio and Orca Slicer.

### What an import leaves out

The row names each changed setting that is not taken, with one of these reasons:

- Custom G-code. PenguinSlicer never takes it.
- Post-processing scripts. PenguinSlicer never runs them.
- Line widths. PenguinSlicer sets them from the nozzle and the Layers.
- A process preset's separate value for a High Flow nozzle. The value for a standard nozzle is used on
  every nozzle.
- A setting PenguinSlicer does not have, or a value it does not accept.
- A filament's type, when it differs from the catalog filament's.

Under **Cannot be added** are the presets and files that PenguinSlicer cannot take:

- A printer preset. Add the printer in the [Printers section](printers-section.md) instead.
- A preset based on one PenguinSlicer does not have, such as a preset for a printer with two nozzles, or
  one based on another preset of your own.
- A preset based on no other one, when PenguinSlicer cannot tell which catalog filament or which printer
  it is for.
- A file that is damaged, locked with a password, too large, or holds no presets.

## A profile's screen

![A profile's screen](picture:profile-screen)

Choose a profile in its filament's section. The screen's title is the profile's name, the line under
it names its filament, such as Profile of PETG, and its back button names the filament. One **Save**
writes everything on it:

- **Name**: 1 to 40 characters, not the name of another profile of the same filament. A name already
  used is refused under the field, as in "PETG already has a profile named Strong. Choose another
  name."
- **What it is for**: 1 to 120 characters. The Settings step shows it with the profile, so write what
  someone choosing a profile needs to know, such as the parts it suits. A longer text is refused
  with "What it is for has 1 to 120 characters."
- **Layers**: Thin, Medium or Thick. On each printer and nozzle, PenguinSlicer looks up which of Orca
  Slicer's print settings that choice means. Thin gives the truest outlines and the slowest print;
  choose it for gears, pulleys and fine detail. Thick is the quickest, for a rough check of shape and
  fit; in PETG it saves less time than you might expect, because the filament's flow limit holds the
  speed down (see [The flow limit](built-in-profiles.md#the-flow-limit)). Medium suits most parts. On
  a nozzle where Orca Slicer ships nothing thinner or thicker, the Settings step says that Thin or
  Thick prints as Medium there.
- **What it changes**: every setting the profile changes from Orca Slicer's values, named as in
  [advanced settings](glossary.md#advanced-settings). A setting that differs by flow is shown flow by flow, such as Nozzle temperature
  230 °C on a standard nozzle, 245 °C on a High Flow nozzle. With no changes: "Nothing yet: Orca's
  print settings and Generic PETG's values as they are."
- **Edit advanced settings** opens the profile's advanced settings, below.
- A quiet example says what the profile prints with on a real printer, such as "For example, on Shop
  H2S with a 0.6 mm High Flow nozzle, Strong prints with Orca's 0.24mm Balanced Quality @BBL H2S 0.6
  nozzle and these changes." It names the configuration's first printer that PenguinSlicer sends to,
  or else the Bambu Lab H2S.
- The catalog filament's line, as on the filament's section.

A profile of the [built-in default](glossary.md#built-in-default), the configuration PenguinSlicer
ships, also sets some filament settings that advanced settings does not offer. They are listed,
read-only, under Also set by and the profile's name. PenguinSlicer ships and checks them, so they are
never marked as a problem on a built-in profile.

### Saving a profile

When you press **Save**, PenguinSlicer checks the profile's changes, then saves them, and a green line
says what changed, such as "Changed the settings of Strong of PETG." Everyone who uses the configuration
sees the profile the next time their page reads the configuration.

PenguinSlicer checks that every value is
one Orca Slicer takes, but that is not a print. Look closely at the first parts you print with a new
profile.

## A setting PenguinSlicer no longer has

![A profile with a setting PenguinSlicer no longer has](picture:profile-lost-setting)

PenguinSlicer takes its list of settings from Orca Slicer, again each time it moves to a new version
of Orca Slicer. A new version can drop a setting, rename it, or stop taking a value it took before. A
profile someone saved earlier may then hold a change PenguinSlicer can no longer pass on.

On the profile's screen, such a change is in an amber box under What it changes, under Orca Slicer's
own name for it, since PenguinSlicer no longer has its label:

- "pressure_advance 0.02 (filament): a setting PenguinSlicer no longer has."
- Or, for a value: "Nozzle temperature 400 °C: a value PenguinSlicer no longer takes."

Press **Drop this setting** to remove the change. The box then says, for example, "pressure_advance
is dropped when you save." with **Keep it** to undo. Press **Save** to make it final.

Until someone drops it, parts set to that profile cannot be sliced. When you reach the Preview step
with them, PenguinSlicer stops before sending anything and says, for example, "Strong holds
pressure_advance, a setting PenguinSlicer no longer has." with "Choose another profile, or drop the
setting on Strong's screen in the configuration." It refuses rather than slicing without the change,
because the result would not be what the profile promises. A built-in profile is never refused this
way.

## Add a profile and Remove this profile

**Add a profile**, after a filament's profiles, opens a screen whose line says, for example, "A new
profile of PETG".

1. Fill in **Name** and **What it is for**.
2. Choose a profile under **Start from**. The screen says what that means, for example "The new
   profile starts with the layers and changes of Structural. Change them on its screen."
3. Press **Add profile**.

PenguinSlicer saves the new profile and opens its screen. Starting from an existing profile is the
quickest way to make a variant, such as Structural with more infill.

A filament holds at most 20 profiles, so that the Settings step's Profile menu stays short enough to
choose from. **Add profile** is not turned off at 20: the save of a 21st is refused with "Something
went wrong inside PenguinSlicer." Remove a profile you no longer use first.

You can also make a profile from the parts you are printing: change settings in advanced settings on
the Settings step, then press **Save as profile** there. See
[Advanced settings](advanced-settings.md#save-as-profile).

**Remove this profile** asks first, for example: "Remove Light from PETG? Parts set to print with it
change to Structural, the first profile of PETG." It is off for a filament's only profile, with "PETG
needs at least one profile."

## A profile's advanced settings

![A profile's advanced settings on the Filament tab](picture:profile-advanced)

**Edit advanced settings** on a profile's screen opens that profile's advanced settings inside the configuration area. The title is
**Advanced settings**, the line under it names the profile and its filament, such as Profile Strong
of PETG, and the back button names the profile.

The two tabs, **Print settings** and **Filament**, each count the profile's changes in them, such as
Filament · 1 changed. Each tab's sections are listed where the area's sections usually are, in the
column of a wide panel or the band's menu of a narrow one, each with its own count.

### What the values shown are

A line at the top of each tab says what the values are based on:

- Print settings: "Based on Orca's print settings for this profile's layers on the printer and
  nozzle chosen."
- Filament: the catalog filament, such as Based on Generic PETG.

The printer and nozzle chosen are those of the parts you have open on the Settings step, or, with
none, the Bambu Lab H2S with a 0.6 mm High Flow nozzle. Orca Slicer's values differ from one printer
type to another, so the same profile can show different starting values on different printers. Your
changes are the same on every printer.

### A value for each flow

A setting that can differ by [nozzle flow](glossary.md#nozzle-flow), such as Nozzle temperature, has
two fields: **Standard** and **High Flow**. Each holds the profile's value for that kind of nozzle.
Empty one to take that flow's change away and use Orca Slicer's value for it. When you slice,
PenguinSlicer uses the value for the flow of the nozzle chosen on the Settings step.

### What you cannot change here

Layer height and the line widths show Orca Slicer's value and have no field. They follow the nozzle
and the Layers, so a fixed value would be wrong on another nozzle.

### Changing a value

- A value you type is kept even when it equals Orca Slicer's value on this printer, because Orca
  Slicer's value differs from one printer type to another. **Reset** takes your change away; its
  tooltip names Orca Slicer's value.
- A figure past the setting's greatest value is refused in its row, as in "Nozzle temperature must
  be at most 350, not 2400." Where PenguinSlicer sets a ceiling of its own on a setting, that ceiling
  is the greatest value.
- Text that is not a figure, in a row that takes a figure, is refused with what it must be.
- A nozzle temperature outside the range the catalog filament recommends gets a note, such as
  "270 °C is outside the 230 to 260 °C that Generic PETG recommends." The figures come from the
  catalog filament. It is a caution, not a refusal.

When the parts are sliced, the Settings step also checks a profile's changes against the printer
type chosen, since some printers take less than others: see [The Settings step](settings-step.md).

### Going back

The back button keeps what you changed. The profile's screen then shows **Changes not saved**, and
its one **Save** writes everything, the screen's fields and the advanced settings together.
