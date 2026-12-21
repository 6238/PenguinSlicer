# Filaments and profiles in the configuration area

Your [Onshape group](glossary.md#onshape-group)'s filaments and their profiles are what the
Settings step offers everyone in it. This page covers every screen where they are edited, in the
[configuration area](glossary.md#configuration-area): a filament's section, Add a filament, a
profile's screen, Add a profile, a profile's
[advanced settings](glossary.md#advanced-settings), and what happens when PenguinSlicer
no longer has a setting a profile changes. To make your first profile step by step, read
[Add a filament and make your own profile](filaments-and-profiles.md); this page is the reference
behind it.

The words this page uses:

- An Onshape group is the Onshape company or classroom whose users share one PenguinSlicer
  configuration. The configuration area is the view behind the gear on the panel's Config line
  where anyone in the Onshape group edits it.
- A [filament](glossary.md#filament) is one entry of the configuration's list: a name you choose,
  made from one filament of PenguinSlicer's [catalog](glossary.md#catalog). The catalog holds the
  filament profiles Orca Slicer ships for Bambu Lab printers, such as Generic PETG or Bambu PLA
  Basic.
- A [profile](glossary.md#profile) belongs to one filament. It has a name, what it is for, its
  [Layers](glossary.md#layers) (Thin, Medium or Thick), and the settings it changes from Orca
  Slicer's own. Layers picks which of Orca Slicer's print settings the profile starts from on each
  printer and nozzle, so one profile works on every printer of the Onshape group.
- A nozzle is standard or [High Flow](glossary.md#high-flow), and some settings, such as the nozzle
  temperature, can take a different value for each [nozzle flow](glossary.md#nozzle-flow).
- Advanced settings is the view that lists every setting you can change. The parts you print have
  one on the Settings step; each profile has its own here.
- A [printer type](glossary.md#printer-type) is a printer model with one nozzle size and flow,
  such as a Bambu Lab H2S with a 0.6 mm High Flow nozzle.
- The [built-in default](glossary.md#built-in-default) is the configuration PenguinSlicer ships,
  with its own filaments and profiles; [The built-in profiles](built-in-profiles.md) explains them.

<!-- covers: screens config:filament/filament config:add_filament/search config:filament/add_profile config:filament/profile config:filament/profile_advanced -->

## A filament's section

![A filament's section](picture:filament-section)

The configuration area lists one section for each filament, by name in alphabetical order, under
the heading **Filaments**, after **Printers**. Choose one to open its section.

**Profiles** lists the filament's profiles in the order the Settings step shows them. Each row gives
the profile's name, then what it is for and its Layers, such as Strong parts: 6 walls, 40% infill ·
Medium. A profile that holds a setting PenguinSlicer no longer has, or a value it no longer takes,
says so on its row in amber (see
[A setting PenguinSlicer no longer has](filaments-section.md#a-setting-penguinslicer-no-longer-has)).
Choose a row to open the profile's screen. **Add a profile** follows the list.

Under **This filament** stand:

- **Name**, the section's one field, with **Save** and **Revert**. A name has 1 to 40 characters,
  and may not be one another filament already has, with capitals and small letters counted alike:
  "Another filament is already named orange petg."
- **From PenguinSlicer's catalog**, read-only: the catalog filament this filament is made from, such
  as Generic PETG. To make the same entry from another catalog filament, add a new filament.

The catalog can add a line to a filament:

- "No longer offered. It still slices." The catalog no longer offers this filament to add, but your
  filament keeps working.
- "PenguinSlicer can no longer slice with this filament. Add another filament and remove this one."
  (in amber) The catalog lost the filament, usually after an update of Orca Slicer's profiles.
  Parts set to it cannot be sliced until they use another filament.
- "Standard nozzle values on a High Flow nozzle." The catalog has no High Flow form of this filament
  for one of your High Flow nozzles, so on that nozzle it slices with the values for a standard
  nozzle. That usually works, but check the result.

**Remove this filament** asks in place of the foot, naming every profile it takes with it, and that
everyone in the Onshape group loses them. Once removed, the area opens the next filament by name.
It is off for the only filament: "The configuration needs at least one filament." Parts that were
set to a removed filament move to another on the Settings step, which says what they now use.

## Add a filament

![Add a filament with a search typed and two filaments ticked](picture:add-filament-search)

**Add a filament** stands after the filaments in the list of sections. Its line reads, for example,
"Filaments from PenguinSlicer's catalog, for Quillmont Makers". While the catalog is read the screen
says "Reading PenguinSlicer's catalog…"; it reads the catalog again each time it opens.

A count line says how many filaments match, for your printers or for the model chosen. Then:

- A search box, **Search by name, brand or material**, narrows the list as you type.
- **Brand**, starting on **All brands**, and **Material**, starting on **All materials**.
- **Printer**, starting on **Your printers**: the printer types of the Onshape group's printers that
  PenguinSlicer sends to and of For download, or the built-in default's Bambu Lab H2S when there are
  none. Choose one model to see what fits it, or **All printers**.

Each row is a box to tick, with lines under its name where they apply:

- In use as and your filament's name, such as "In use as Generic PETG", for a catalog filament the
  Onshape group already has. You can still add it again.
- Not for and a model, such as "Not for a Bambu Lab A1.", where the filament does not fit that
  model. Or "Not for your printers." when it fits none of them.
- The High Flow line above, where it applies.

A box stays ticked while a search hides its row, so you can tick filaments from several searches.
With nothing matching: "No filament matches. Change the search or the menus."

**Add** adds every ticked filament in one save. Each new filament gets one profile, named Standard,
with what it is for set to the catalog filament's name and as Orca ships it, and Medium layers, so
it prints exactly as Orca Slicer's profile does until you change it. A second filament made from the
same catalog filament takes the next free number, such as Generic PETG 2. Add then opens the first
new filament's section, which says in green every filament added.

Add is off once the configuration would hold more than 20 filaments, counting those ticked, and its
tooltip says "The configuration holds at most 20 filaments." Leaving with boxes ticked asks "Leave
Add a filament? What you ticked is not kept."

## A profile's screen

![A profile's screen](picture:profile-screen)

Choose a profile in its filament's section. The screen's title is the profile's name, its line
names its filament, such as Profile of PETG, and its back button names the filament. It is one form
with one **Save**:

- **Name**: 1 to 40 characters, not another profile's name of the same filament. A name already
  used is refused under the field, as in "PETG already has a profile named Strong. Choose another
  name."
- **What it is for**: 1 to 120 characters. The Settings step shows it with the profile, so write
  what someone choosing a profile needs to know, such as the parts it suits.
  "What it is for has 1 to 120 characters."
- **Layers**: Thin, Medium or Thick. On each printer and nozzle, PenguinSlicer looks up which of Orca
  Slicer's print settings that Layers means. On a nozzle where Orca Slicer ships nothing thinner or
  thicker, the Settings step says that Thin or Thick prints as Medium there.
- **What it changes**: every setting the profile changes from Orca Slicer's values, in the words of
  advanced settings. A setting that differs by flow is shown flow by flow, such as Nozzle temperature
  230 °C on a standard nozzle, 245 °C on a High Flow nozzle. With no changes: "Nothing yet: Orca's
  print settings and Generic PETG's values as they are."
- **Edit advanced settings** opens the profile's advanced settings, below.
- A quiet example says what the profile prints with on a real printer, such as "For example, on Shop
  H2S with a 0.6 mm High Flow nozzle, Strong prints with Orca's 0.24mm Balanced Quality @BBL H2S 0.6
  nozzle and these changes." It names the Onshape group's first printer that PenguinSlicer sends to,
  or the built-in default's Bambu Lab H2S.
- The catalog filament's line, as on the filament's section.

A built-in default profile also sets some filament settings that advanced settings does not offer.
Those are listed under Also set by and the profile's name, read-only. PenguinSlicer ships and checks
them, so they are never marked as a problem on a built-in default profile.

### Saving a profile

A profile's changes are checked before they are saved, and a green line then says what
changed, such as "Changed the settings of Strong of PETG." Everyone in the Onshape group sees the
profile the next time their page reads the configuration.

A profile an Onshape group made has not been printed yet: PenguinSlicer checks that every value is
one Orca Slicer takes, but nothing has been learned from a real print of such a profile. Check the
first parts you print with a new profile.

## A setting PenguinSlicer no longer has

![A profile with a setting PenguinSlicer no longer has](picture:profile-lost-setting)

PenguinSlicer's list of settings comes from Orca Slicer, and it is taken again whenever PenguinSlicer
moves to a new version of Orca Slicer. A new version can drop a setting, rename it, or stop taking
a value it took before. A profile your Onshape group saved earlier may then hold a change
PenguinSlicer can no longer pass on.

On the profile's screen, such a change stands in an amber box under What it changes, named by Orca
Slicer's own name for it, since PenguinSlicer no longer has its label:

- "pressure_advance 0.02 (filament): a setting PenguinSlicer no longer has."
- Or, for a value: "Nozzle temperature 400 °C: a value PenguinSlicer no longer takes."

Press **Drop this setting** to remove the change. The box then says, for example,
"pressure_advance is dropped when you save." with **Keep it** to undo. Press **Save** to make it
stick.

Until someone drops it, parts set to that profile cannot be sliced. When you reach the Preview step
with them, PenguinSlicer stops before sending anything and says, for example, "Strong holds
pressure_advance, a setting PenguinSlicer no longer has." with "Choose another profile, or drop the
setting on Strong's screen in the configuration." It refuses rather than slicing without the change,
because the result would not be what the profile promises. A built-in default profile is never
refused this way.

## Add a profile and Remove this profile

**Add a profile**, at the foot of a filament's profiles, is a task. Its line reads, for example, "A
new profile of PETG". Fill in **Name** and **What it is for**, and choose **Start from**: one of
the filament's profiles, the first chosen at the start. The screen says, for example, "The new
profile starts with the layers and changes of Structural. Change them on its screen." Press
**Add profile**: it saves the new profile in one save and opens its screen.

Starting from an existing profile is the quickest way to make a variant, such as Structural with
more infill.

You can also make a profile from the parts you are printing: change settings in advanced settings
on the Settings step, then press **Save as profile** there. See
[Advanced settings](advanced-settings.md#save-as-profile).

**Remove this profile** asks in place of the foot, for example: "Remove Light from PETG? Parts set
to print with it change to Structural, the first profile of PETG." It is off for a filament's only
profile, with "PETG needs at least one profile."

## A profile's advanced settings

![A profile's advanced settings with a value for each flow](picture:profile-advanced)

**Edit advanced settings** on a profile's screen opens its advanced settings inside the configuration
area. The title is **Advanced settings**, the line names the profile and its filament, such as
Profile Strong of PETG, and the back button names the profile.

The two tabs, **Print settings** and **Filament**, each count the profile's changes in them, such as
Filament · 1 changed. Each tab's sections stand in the area's list from 480 pixels wide, and in the
band's menu below that, each with its own count.

### What the values shown are

A line at the top of each tab says it:

- Print settings: "Based on Orca's print settings for this profile's layers on the printer and
  nozzle chosen."
- Filament: based on the catalog filament, such as Based on Generic PETG.

The printer and nozzle chosen are those of the parts you have open on the Settings step, or, with
none, the built-in default's Bambu Lab H2S with its 0.6 mm High Flow nozzle. Orca Slicer's values
differ from one printer type to another, so the same profile can show different starting values on
different printers. Your changes are the same on every printer.

### A value for each flow

A setting that can differ by nozzle flow, such as Nozzle temperature, has
two fields: **Standard** and **High Flow**. Each holds the profile's value for that kind of nozzle.
Empty one to take that flow's change away and use Orca Slicer's value for it. When you print on the
Settings step, PenguinSlicer uses the value for the flow of the nozzle chosen.

### What you cannot change here

Layer height and the line widths show Orca Slicer's value and have
no field: they follow the nozzle and the Layers, so a fixed value would be wrong on another nozzle.

### Changing a value

- A value you type is kept even when it equals Orca Slicer's value on this printer, because Orca
  Slicer's value differs from one printer type to another. Reset takes your change away; its tooltip
  names Orca Slicer's value.
- A figure past the setting's greatest value is refused in its row, as in "Nozzle temperature must
  be at most 350, not 2400." Where PenguinSlicer sets a ceiling of its own on a setting, that
  ceiling is the greatest value.
- Text that is not a figure, in a row that takes a figure, is refused with what it must be.
- A nozzle temperature outside the range the catalog filament recommends gets a note, such as
  "270 °C is outside the 230 to 260 °C that Generic PETG recommends." The figures come from the
  catalog filament. It is a caution, not a refusal.

When the parts are sliced, the Settings step also checks a profile's changes against the printer
type chosen, since some printers take less than others: see
[The check of a profile](settings-step.md#the-check-of-a-profile).

### Going back

The back button keeps what you changed. The profile's screen then reads **Changes
not saved**, and its one **Save** writes everything, the screen's fields and the advanced settings
together.
