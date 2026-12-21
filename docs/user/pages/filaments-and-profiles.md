# Add a filament and make your own profile

Here you learn to print with a material your [Onshape group](glossary.md#onshape-group) does
not have yet, to save slicing settings that worked as a profile everyone can choose, and to undo
a change to the configuration that went wrong. You need nothing new: everything here is in the
[configuration area](glossary.md#configuration-area), which page 2 opened to add the printer.

## A filament or a profile

The configuration your Onshape group shares holds filaments, and each filament holds profiles:

- A filament is a material. Each one is made from a filament in PenguinSlicer's catalog. The
  catalog holds the filament profiles Orca Slicer ships for Bambu Lab printers, such as Generic
  PETG and Bambu PLA Basic. The filament sets the temperatures, the cooling and how fast the
  filament can be pushed.
- A profile is how to print with that filament for one kind of part: its layers, and any
  settings it changes from Orca Slicer's own, such as more walls or more infill. Those settings
  are the profile's [advanced settings](glossary.md#advanced-settings), the same full list of
  settings you can open on the Settings step.

A profile's layers are set by one choice, Layers: Thin, Medium or Thick. For each printer and
nozzle, PenguinSlicer picks the matching set of Orca Slicer's own print settings, with finer or
coarser layers. Choose Thin when outlines must be true, such as gear teeth, and accept a longer
print. Choose Thick for a quick check of shape and fit. Medium suits most parts. In PETG, Thick
saves less time than you might expect, because how fast the nozzle can melt filament limits the
speed more than the layer height does.

So add a filament when you print a material that is not on the Filament menu. Add a profile when
you print the same material in a new way often enough to want it saved, such as stronger
brackets or faster drafts.

Every Onshape group starts with the configuration PenguinSlicer ships, the
[built-in default](glossary.md#built-in-default): PETG with the profiles Structural, Pulley,
Mount and Draft, PLA with one profile, and G-Flex PETG. The reasons behind each setting of the
PETG profiles are in
[The built-in profiles, and why each setting is what it is](built-in-profiles.md).

Whatever you add here, everyone in the Onshape group sees it the next time their panel reads the
configuration. Nobody has yet printed with a profile an Onshape group made, or with G-Flex
PETG's: they slice, but look closely at the first print of each.

## Add a filament

Sam wants to print some parts in PLA from a brand Quillmont Makers does not have yet.

1. At the top of the panel, press the gear after the configuration's name.
2. In the list of sections, under the filaments, choose **Add a filament**.
3. In the search box, type a name, brand or material. Sam types PLA. The list narrows as you
   type, and a line counts the filaments that fit your printers.
4. If you want, narrow the list further with the **Brand**, **Material** and **Printer** menus.
   **Printer** starts on Your printers, so the list holds only filaments that fit the
   Onshape group's printers.
5. Tick the box of each filament you want. A filament the Onshape group already has says so on
   its row.
6. Press **Add**.

![Add a filament with a search typed and two filaments ticked](picture:add-filament-search)

Each filament has a section of its own in the configuration area, listed under its name. The
section of the first new filament then opens, with a green line naming every filament
added. Each new filament has one profile, Standard, which prints it as Orca Slicer ships
it, with Medium layers. If you add a catalog filament the Onshape group already has, the new one
takes the next free number, such as Generic PETG 2, because two filaments cannot share a name.
Rename it under **This filament**, then press **Save**.

![A filament's section](picture:filament-section)

A configuration holds at most 20 filaments.

## Make a profile

A profile starts as a copy of another and changes from there. Sam wants a profile for brackets
that carry more load than Structural is meant for.

1. In the configuration area, choose the filament, here PETG.
2. In its section, press **Add a profile**.
3. Under **Name**, type a short name. Sam types Strong.
4. Under **What it is for**, describe the parts it suits, in a few words. Other users read this
   as the profile's tooltip on the Settings step.
5. Under **Start from**, choose the profile to copy. Sam keeps Structural.
6. Press **Add profile**.

The new profile's screen then opens. It holds:

- **Name** and **What it is for**, as you typed them.
- **Layers**: Thin, Medium or Thick, chosen as described at the top of this page. On printers
  other than the H2S, nobody has yet checked by slicing that each choice picks the settings it
  should. On such a printer, look at the layer height in the Preview step's layer preview before
  your first print with a new Layers.
- **What it changes**: every setting the profile sets differently from Orca Slicer's, in words.
- **Edit advanced settings**, which opens the profile's full list of settings.

![A profile's screen](picture:profile-screen)

Change what you need and press **Save**. A profile's changes apply to every printer and nozzle,
so one profile serves the whole Onshape group.
[Filaments and profiles in the configuration area](filaments-section.md) describes every field.

## Advanced settings in a profile

1. On the profile's screen, press **Edit advanced settings**. The profile's advanced settings
   open in the configuration area, with two tabs: **Print settings** and **Filament**.
2. Find the setting in its section, and type a new value. There is no search box, so go by
   Orca's sections. Structural already has 6 walls and 40% infill, so Sam opens the Strength
   section and sets Wall loops, in its Walls list, to 8, and Sparse infill density, in its Infill
   list, to 60%.
3. Go back to the profile's screen with the button at the top. The screen now says your changes
   are not saved.
4. Press **Save**.

Some filament settings, such as the nozzle temperature, depend on the
[nozzle flow](glossary.md#nozzle-flow): whether the nozzle is a standard one or a
[High Flow](glossary.md#high-flow) one, which melts more filament per second and usually wants a
hotter nozzle. Such a setting has two fields, **Standard** and **High Flow**. Fill in the one you
print with, or both, so that one profile serves both kinds of nozzle.

![A profile's advanced settings on the Filament tab](picture:profile-advanced)

Layer height and line widths cannot be changed here: they follow the nozzle and the Layers.
A value past what the setting takes is refused in its row, such as "Nozzle temperature must be
at most 350, not 2400." [Advanced settings](advanced-settings.md) lists every setting with the
values it takes.

## Save as profile

Save as profile is the other way to make a profile: from settings you already printed with,
rather than from scratch as above. If you changed settings for one print and it came out well,
you can save those changes as a profile without retyping them.

Say Sam printed some mounts with thicker walls on the Settings step, and they came out well:

1. On the Settings step, press **Advanced settings**.
2. Press **Save as profile**.
3. Choose a new profile for the filament, or replace one of its profiles.
4. Under **Name** and **What it is for**, describe the new profile. Sam names it Heavy. A name
   another profile of the filament already has, such as Strong, is refused.
5. Press **Save**.

![Save as profile](picture:save-as-profile)

The dialog says what is saved: the new profile takes the layers of the profile you started from
and serves every printer and nozzle. "Layer height and line widths are not saved. They follow
the nozzle and the layers." Filament settings are saved for the flow of the nozzle you sliced
for.

The dialog then says "Saved Heavy for PETG. Everyone in Quillmont Makers can now choose it."

## What other users see

A save changes the configuration for everyone in the Onshape group. Other users' panels read it
again when they move between steps, open a menu, or come back to the tab. What they see depends
on where they are:

- Before slicing, they see nothing: the new profile is on the Profile menu next time they look.
- After slicing, the result keeps the file they sliced, and adds a line with **Slice again**:
  "The configuration changed after these parts were sliced." Their parts are not sliced again
  without them pressing it, since they may be about to send a print they have already checked.
- If their filament or profile was removed, a notification names it and says what the parts
  now use instead, such as "The parts now use PETG · Structural."
- If they were editing the same screen, their save is refused and the screen says, in amber,
  who saved first and when, with **Save again** and **Revert**: "Save again to add your change to
  theirs, or Revert to see theirs."

## Put back an earlier save

Every save is kept in the History, so a change that went wrong can be undone, by anyone.

1. In the configuration area, choose **History**, at the foot of the list of sections. It lists
   every save, newest first, with who made it, when, and what changed.
2. Find the last save that was right, and press **Put back** on it.
3. Read the question, which names that save and says that later changes are undone but kept in
   the History, and press **Put back**.

![The History with four entries](picture:history-entries)

A green line then says what was put back, such as "Put back this Onshape group's
changes as they were on Tue Dec 15, 4:32 pm." Put back is itself a save, so it can be undone the
same way. The History keeps the newest 100 saves.

Each entry also has **Download**, which saves that version of the configuration as a file, and
the History has **Put back from a file** at the top. Nobody has yet tried either inside
Onshape's right panel. If the file chooser does not open there, use PenguinSlicer in a
Chrome tab, which does the same job. [The configuration area and the History](configuration-area.md)
covers the History in full.

## What comes next

The last page is about what happens when something fails: how PenguinSlicer tells you, what it
does by itself, and how to work through a printer, or its
[printer connector](glossary.md#printer-connector), that cannot be reached.
