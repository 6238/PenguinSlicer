# The configuration area and the History

The [configuration area](glossary.md#configuration-area) is where your
[Onshape group](glossary.md#onshape-group) keeps what everyone in it shares: the printers, the
[printer types](glossary.md#printer-type) it slices for without sending to them, the filaments with their profiles, and the
History of every change. An Onshape group is the Onshape company or classroom whose users share
one PenguinSlicer configuration. This page covers the area as a whole: how you open it, how you
move around in it, how saving works, what happens when two people change the configuration at the
same time, and the History. The sections themselves have pages of their own:
[Printers, printer connectors and nozzles](printers-section.md) and
[Filaments and profiles](filaments-section.md).

Two more words used on this page: a [printer connector](glossary.md#printer-connector) is the small
program, on a computer on the same network as your printers, that passes prints from PenguinSlicer
to them; and the [built-in default](glossary.md#built-in-default) is the configuration
PenguinSlicer ships, which every Onshape group starts from.

<!-- covers: screens config:history/entries -->

## The gear

The gear sits at the end of the Config line, the second line of the panel's header, after the
name of the configuration in use. Its tooltip reads **Configuration**. Press it to open the
configuration area.

Everyone in the Onshape group may open it. There is no separate administrator: anyone who can
print can also add a printer, change a profile or put back an earlier save. That keeps an Onshape
group from depending on one person, and the History is the safety net, since it keeps every change
and who made it.

The configuration area covers the whole panel, the way
[advanced settings](glossary.md#advanced-settings) does on the Settings step. Your parts, layout and
settings stay where they were underneath, and nothing you do in the area clears them. Close the
area with **Close** at the right end of its band; the keyboard focus goes back to the gear.

A change saved in the configuration area reaches every user of the Onshape group. Other users see
it the next time their page reads the configuration again: when they move to another step, open a
menu or come back to their tab.

## The band and the sections

![The configuration area below 480 px, its menu open](picture:config-area-320)

Across the top of the area runs one band. It reads Configuration · and the Onshape group's name,
with **Close** at its right end. A long name is cut short with an ellipsis, and its tooltip shows
it whole.

The sections are listed in this order:

- **Printers**, with **For download** under its list. See
  [Printers, printer connectors and nozzles](printers-section.md).
- One section for each of the Onshape group's filaments, by name in alphabetical order under the
  heading **Filaments**, then **Add a filament**. See [Filaments and profiles](filaments-section.md).
- **History**, apart at the foot of the list. See [The History](configuration-area.md#the-history)
  below.

Where the sections show depends on how wide the panel is:

- From 480 pixels wide, the sections stand in a column on the left, and the screen you chose fills
  the rest.
- Below 480 pixels, the sections are in a menu you open from the band. The menu closes when you
  choose a section, click somewhere else or press Escape.

Each list scrolls inside its own place, so a long list of filaments never pushes the screen you
are working on out of sight.

## Moving between screens

The same six rules hold on every screen of the area, at every width:

1. One band across the top, with the Onshape group's name and **Close**.
2. The sections in a column from 480 pixels, and in the band's menu below that.
3. A back button on every item and task, naming where it goes back to, such as ‹ Printers on a
   printer's screen, or the filament's name on a profile's screen.
4. A line under each item's title that says what it is, such as Printer on Shop for a printer.
5. One form at a time, with one foot. The foot holds **Save**, which stays grey until you change
   something, with **Changes not saved** after it once you have. While the change is sent, Save
   reads **Saving…**. Where the item can be removed, its Remove button stands at the right of the
   foot. A task, such as **Add a printer** or **Add a filament**, has one button of its own in place
   of Save.
6. A question before anything is lost stands in place of the foot, so you answer it where you were
   looking.

### Leaving a form with changes not saved

Every way off a form asks first: the back button, another section, **Close**, and a change to
another Onshape group. The question stands at the top of the form, for example:

- On an item: "Shop H2S has changes that are not saved." with **Save**, **Leave without saving**
  and **Keep editing**.
- On a task: "Leave Add a printer? What you typed is not kept." with **Leave** and **Keep going**.
  Add a filament asks "Leave Add a filament? What you ticked is not kept."

Changing to another Onshape group closes the area, since the area belongs to the Onshape group it
was opened for.

When a new version of PenguinSlicer is deployed, the page normally reloads itself to take it. It
never does that while a form has changes not saved, so an update cannot lose what you typed.

## Saving

Press **Save** at the foot of the form. One press is one save: if the network or a deploy of
PenguinSlicer loses the answer, the page sends the same save again unchanged, and the server makes
it only once. You never end up with a change saved twice.

When the save is made, a green line says what changed, in the same words the History uses, for
example "Added the profile Strong of PETG." The page takes the new configuration at once, so the
Settings step's menus show the change straight away.

If PenguinSlicer's server is slow or cannot be reached while you save, Save keeps reading
**Saving…** while the page retries by itself. After five minutes without an answer, the line under
the step tabs says "The server could not be reached." with **Try again**. Your change stays in the
form until it is saved or you leave it.

## When another user saved first

![Another user saved first: the amber message, Save again and Revert](picture:config-conflict)

Two people can open the same screen and both make changes. PenguinSlicer does not let the second
save quietly undo the first. Each save names the configuration it started from. When another user
saved after you opened the screen, your save is refused, the area reads the newer configuration,
and an amber message above the foot says what happened. There are three messages.

Another user changed something else:

- "Alex Chen saved a change at 4:32 pm, after you opened this screen." with "Save again to add your
  change to theirs, or Revert to see theirs."
- Press **Save again** to keep both changes, or **Revert** to drop yours and see the configuration
  as it is now.

Another user changed the same thing:

- "Alex Chen changed PETG at 4:32 pm, after you opened this screen." with "Save again to replace
  their change with yours, or Revert to see theirs."
- Save again puts your version in place of theirs; Revert keeps theirs.

Another user removed it:

- "Alex Chen removed Bambu Lab X1 Carbon at 4:32 pm, after you opened this screen." with "Your
  change is not saved. The button at the top goes back."
- There is nothing left to save your change to, so there are no buttons. On a section that was
  removed, the second sentence reads "Your change is not saved. Choose another section."

A save made on another day gives its day as well as its time, such as Tue Dec 15, 4:32 pm. When
PenguinSlicer does not know who made the other save, the message reads, for example, "Another user
of Quillmont Makers saved a change after you opened this screen."

Sometimes the newer configuration leaves no room for your change, for example when another user's
new filaments brought the configuration to its limit of 20. Then there is no Save again: the
message says what happened, the form's own button stays off, and its tooltip says why.

Printers work a little differently. A printer's own changes, such as its name and its nozzles, are
written as they come, and the last one written stands. While you have typed nothing on a printer's
screen, the screen follows other users' changes as they happen.

The screens prevent every change the configuration's rules forbid, so a save the server refuses
as not valid would be PenguinSlicer's own fault. It shows "Something went wrong inside
PenguinSlicer." and nothing is saved. See
[Errors and warnings](errors.md#something-went-wrong-inside-penguinslicer).

## A configuration that cannot be used

Very rarely, the configuration saved for your Onshape group may be one PenguinSlicer can no longer
read, for example after a change to the rules a configuration must follow. PenguinSlicer then does
not stop you printing. At the top of each section it says, for example, "The saved configuration
of Quillmont Makers cannot be used." and "PenguinSlicer uses its default until a change is saved
here."

Until then, everyone in the Onshape group prints with the built-in default. The next save anyone
makes in the area replaces the configuration that could not be used, and the History records it as
"Replaced the saved configuration that could not be used."

## The History

![The History with four entries](picture:history-entries)

The **History** lists every kept change to the configuration, newest first. It keeps the newest
100 saved changes; older ones are let go (see [Limits and figures](limits.md)).

Each entry names who made the change and when, such as Alex Chen · 4:32 pm, with the day before
the time for a change on another day. Changes PenguinSlicer made itself, such as an update of the
built-in default, show their date alone. Under that come the change's lines as sentences, for
example:

- "Added the profile Strong of PETG."
- "Removed the filament PLA."
- "Renamed the printer Shop H2S to Garage H2S."

A save that made many changes lists the first few, then a line that counts the rest, such as And 3 more changes. With
no changes at all, the History says "No changes yet."

### Download

**Download** stands on every entry. It saves the configuration as it was right after that change
to a file on your computer, named for the Onshape group and the day, and then says under the entry
which file it saved. Keep such a file as a backup, or use it to copy filaments and profiles to
another Onshape group.

### Put back

**Put back** stands on every save's entry but the newest. It never stands on PenguinSlicer's own
entries or on a printer's change, since those are not yours to undo. It asks first, in place,
under the entry: whether to put back the Onshape group's changes as they were after that save,
naming who made it and when, and saying that Put back undoes later changes and that the History
keeps them.

Put back undoes every save made after that one, but it does not erase them: the History keeps every
entry, so you can put a later one back again. When PenguinSlicer's own built-in default has changed
since that save, the question adds "PenguinSlicer's own changes since then stay." Put back restores
your Onshape group's own changes and leaves PenguinSlicer's updates in place.

If another user saves while the question is open, the question comes again, under a line such as
"Alex Chen saved a change at 4:32 pm, after you opened the History."

### Put back from a file

![The question of Put back from a file](picture:history-file-question)

**Put back from a file**, at the top of the History, opens your browser's file chooser. Choose a
file that Download saved earlier. PenguinSlicer reads it, has it checked, says what it holds (its
Onshape group, who made the change and when, its filaments and how many profiles), and asks:

- For a file of this Onshape group: "Put back this Onshape group's changes as they were in this
  file? Put back undoes later changes. The History keeps them." with **Put back**.
- For a file of another Onshape group: "Replace the filaments and profiles of Quillmont Makers with
  those in this file? Printers stay as they are. The History keeps what is replaced." with
  **Replace**. Printers never travel in a file, since they belong to the printer connectors of the
  Onshape group that added them.

PenguinSlicer reads a file of at most 300 kB. It refuses a file before anything changes when:

- the file is not a PenguinSlicer configuration, as in "penguinslicer-backup.json is not a
  PenguinSlicer configuration, so nothing was put back.";
- the file holds a value PenguinSlicer no longer accepts, as in "penguinslicer-backup.json holds a
  value PenguinSlicer does not accept, so nothing was put back.";
- your browser cannot read the file: "PenguinSlicer could not read penguinslicer-backup.json, so
  nothing was put back." with "Choose the file again. If it still cannot be read, open
  PenguinSlicer in a browser tab and put the file back from there."

Every Put back, from an entry or from a file, is a save like any other: a green line in the
History's words, the page taking the configuration at once, and an entry of its own in the History.

### Inside Onshape's panel

Download and Put back from a file have not yet been seen working inside Onshape's right panel; they
are believed to work there. If the file chooser or the download does not open in the panel, open
PenguinSlicer at its address in a Chrome tab, sign in, and use the History there: it is the same
configuration.
