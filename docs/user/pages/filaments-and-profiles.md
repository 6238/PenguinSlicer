# Add a filament and make your own profile

Here you learn to print with a material your [Onshape group](glossary.md#onshape-group) does
not have yet, to save slicing settings that worked as a profile everyone can choose, and to undo
a change to the configuration that went wrong. You need nothing new: everything here is in the
[configuration area](glossary.md#configuration-area), which page 2 opened to add the printer.

## A filament or a profile

A [configuration](glossary.md#configuration) holds filaments, and each filament holds profiles:

- A filament is a material. Each one is made from a filament in PenguinSlicer's catalog, which
  comes from the filament profiles Orca Slicer ships for Bambu Lab and Prusa printers, such as
  Generic PETG and Bambu PLA Basic. The filament sets the temperatures, the cooling and how fast
  the filament can be pushed. [Filaments on a Prusa](filaments-and-profiles.md#filaments-on-a-prusa)
  says which ones work on both makers' printers.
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

Every configuration starts as the one PenguinSlicer ships, the
[built-in default](glossary.md#built-in-default): PETG with the profiles Structural, Pulley,
Mount and Draft, PLA with one profile, and G-Flex PETG. The reasons behind each setting of the
PETG profiles are in
[The built-in profiles, and why each setting is what it is](built-in-profiles.md).

What you add goes into the configuration named in the bar at the top of the configuration area. In an
Onshape group's configuration, everyone in the Onshape group sees it the next time their panel reads the
configuration. Look closely at the first print with a new profile.

## Add a filament

Sam wants to print some parts in PLA from a brand Quillmont Makers does not have yet.

1. At the top of the panel, press the gear. The configuration area opens on the configuration of the
   printer your parts are for. Choose another in the bar at the top if the filament is for that one.
2. In the list of sections, under the filaments, choose **Add a filament**.
3. In the search box, type a name, brand or material. Sam types PLA. The list narrows as you
   type, and a line counts the filaments that fit your printers.
4. If you want, narrow the list further with the **Brand**, **Material** and **Printer** menus.
   **Printer** starts on Your printers, so the list holds only filaments that fit the
   configuration's printers.
5. Tick the box of each filament you want. A filament the configuration already has says so on
   its row.
6. Press **Add**.

![Add a filament with a search typed and two filaments ticked](picture:add-filament-search)

Each filament has a section of its own in the configuration area, listed under its name. The
section of the first new filament then opens, with a green line naming every filament
added. Each new filament has one profile, Standard, which prints it as Orca Slicer ships
it, with Medium layers. If you add a catalog filament the configuration already has, the new one
takes the next free number, such as Generic PETG 2, because two filaments cannot share a name.
Rename it under **This filament**, then press **Save**.

![A filament's section](picture:filament-section)

A configuration holds at most 20 filaments.

## Filaments on a Prusa

A Prusa prints with 283 of the catalog's filaments, and with 291 if it is an XL, a CORE One or a
CORE One L. The eight more are Prusa's own Prusament filaments.

Of the filaments for Bambu Lab printers, 136 also work on a Prusa, among them Generic PETG, Generic PLA,
Generic TPU and Bambu PLA Basic. With one of these you can switch between a Bambu Lab printer and a Prusa and
keep your profile and your changes. A filament that Orca Slicer has settings for on one maker's printers
only is greyed on the other's, as "Not for this printer".

For a brand's filament on a Prusa, the temperatures and the cooling are the brand's, as Orca Slicer has
them. The start commands, the limit on how fast plastic is melted, and
the setting that keeps corners sharp come from Prusa's own settings for the same plastic, where there are any.

Two things can happen at the printer:

- It asks about the filament. A Prusa other than the MK3S+ compares the plastic named in the print
  with the filament loaded in it. If they differ, it asks on its own screen before it prints. It has no name for some
  plastics, so for these 12 filaments it asks at every print: Bambu PET-CF, Elegoo PET-CF, Fiberon
  PET-CF, COEX PCTG PRIME, FDplast SBS, Generic CoPE, Generic EVA, Generic PCTG, Generic PE, Generic PE-CF,
  Generic PHA and Generic SBS. If the right filament is loaded, choose Print there.
- It prints cooler than the filament asks. Six filaments ask for a nozzle at 300 °C: Fiberon PA6-CF,
  Fiberon PA6-GF, Fiberon PA12-CF, Fiberon PET-CF, FILL3D PP and FILL3D PPCF. Of the Prusa models only the MK3S+ goes that hot. The
  MINI+ stops at 280 °C and the others at 290 °C, and they should then print at that temperature. Nobody has tried it.
  Nine more ask for 285 or 290 °C, too hot for the MINI+ alone: AliZ PA-CF, Bambu PA-CF, Bambu PPA-CF, COEX NYLEX PA6-CF,
  DREMC PPA-CF, Elegoo PAHT-CF, Fiberon PETG-ESD, Generic PPA-CF and Generic PPA-GF.

Four filaments ask for a print chamber at 60 °C: Bambu PA6-GF, Bambu PAHT-CF, Bambu Support For PA/PET and COEX
NYLEX PA6-CF. A CORE One or CORE One L that does not get that warm says so on its screen, where you can skip the wait.

## Make a profile

A profile starts as a copy of another and changes from there. Sam wants a profile for brackets
that carry more load than Structural is meant for.

1. In the configuration area, choose the filament, here PETG.
2. In its section, press **Add a profile**.
3. Under **Name**, type a short name. Sam types Strong.
4. Under **What it is for**, describe the parts it suits, in a few words. It shows
   as the profile's tooltip on the Settings step.
5. Under **Start from**, choose the profile to copy. Sam keeps Structural.
6. Press **Add profile**.

The new profile's screen then opens. It holds:

- **Name** and **What it is for**, as you typed them.
- **Layers**: Thin, Medium or Thick, chosen as described at the top of this page. The Preview
  step's layer preview shows the layer height it gives.
- **What it changes**: every setting the profile sets differently from Orca Slicer's, in words.
- **Edit advanced settings**, which opens the profile's full list of settings.

![A profile's screen](picture:profile-screen)

Change what you need and press **Save**. A profile's changes apply to every printer and nozzle,
so one profile serves everyone who uses the configuration.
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

## Import from Bambu Studio or Orca Slicer

If you already tuned a filament or a way of printing in Bambu Studio or Orca Slicer, you can bring it
over instead of typing it again. Both programs call a saved set of settings a preset. A filament preset
becomes a filament here, and a process preset becomes a profile.

First export the presets, on the computer where you made them:

1. In Bambu Studio or Orca Slicer, open the File menu, then Export, then Export Preset Bundle.
2. Choose what to export. For one printer's filament and process presets together, choose
   Printer preset bundle in Bambu Studio or Printer config bundle in Orca Slicer. For a filament
   alone, choose Filament presets.
3. Tick the printers or the filaments whose presets you want.
4. Press OK and choose a folder. The program saves a file there for each one you ticked.

Then bring them into PenguinSlicer:

1. In the configuration area, choose **Import from Bambu Studio or Orca Slicer**, under **Add a filament**.
2. Press **Choose files** and pick the files you exported. You can pick several at once.
3. Clear the tick of each preset you do not want, and change any name.
4. For each profile, choose the **Filament** it goes under. When the same file brings a filament, that
   filament is already chosen.
5. Read what each preset says is not taken, and the list under **Cannot be added**.
6. Press **Add**.

![Presets read from a file, ready to add](picture:slicer-import)

PenguinSlicer adds everything you ticked in one save, opens the filament, and says in green what it
added. To undo it, [put back an earlier save](filaments-and-profiles.md#put-back-an-earlier-save).

Look closely at the first print. PenguinSlicer takes the values you changed, but some things stay
behind, such as custom G-code.
[What an import takes](filaments-section.md#what-an-import-takes) lists them.

If the file chooser does not open in Onshape's right panel, use PenguinSlicer in a browser tab.

## What other users see

A save in an Onshape group's configuration changes it for everyone in the Onshape group. Other users' panels read it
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
  it, or Revert to see it."

## Put back an earlier save

Every save is kept in the History, so a change that went wrong can be undone, by anyone.

1. In the configuration area, choose **History**, at the foot of the list of sections. It lists
   every save, newest first, with who made it, when, and what changed.
2. Find the last save that was right, and press **Put back** on it.
3. Read the question, which names that save and says that later changes are undone but kept in
   the History, and press **Put back**.

![The History with four entries](picture:history-entries)

A green line then says what was put back, such as "Put back this configuration's
changes as they were on Tue Dec 15, 4:32 pm." Put back is itself a save, so it can be undone the
same way. The History keeps the newest 100 saves.

Each entry also has **Download**, which saves that version of the configuration as a file, and
the History has **Put back from a file** at the top. If the file chooser does not open in Onshape's right panel, use PenguinSlicer in a
Chrome tab, which does the same job. [The configuration area and the History](configuration-area.md)
covers the History in full.

## What comes next

The last page is about what happens when something fails: how PenguinSlicer tells you, what it
does by itself, and how to work through a printer, or its
[printer connector](glossary.md#printer-connector), that cannot be reached.
