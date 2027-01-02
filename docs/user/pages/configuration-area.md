# The configuration area and the History

The [configuration area](glossary.md#configuration-area) is where you see and change a
[configuration](glossary.md#configuration): its printers, the
[printer types](glossary.md#printer-type) you slice for without sending to them, its filaments with
their profiles, and the History of every change. The Printers section and the filaments have pages
of their own: [Printers, printer connectors and nozzles](printers-section.md) and
[Filaments and profiles](filaments-section.md).

<!-- covers: screens config:history/entries -->

## The gear

The gear is on the first line at the top of the panel, between the help icon and the
[printer-status icon](glossary.md#printer-status-icon). Its tooltip reads **Configuration**. Press it
to open the configuration area.

Everyone in an [Onshape group](glossary.md#onshape-group) may change its configuration. There is no
separate administrator: anyone who can print can also add a printer, change a profile or put back an
earlier save. That way an Onshape group does not depend on one person, and the History is the safety
net, since it keeps every change and who made it. [Only me](glossary.md#only-me) is yours alone.

The configuration area covers the whole panel, the way
[advanced settings](glossary.md#advanced-settings) does on the Settings step. Your parts, layout and
settings stay as they were underneath, and nothing you do in the area clears them. Press **Close**
at the right end of the bar at the top to go back to them.

A change saved in an Onshape group's configuration reaches everyone in that Onshape group. Other users see it
the next time their page reads the configuration again: when they move to another step, open a menu
or come back to their tab.

## The configuration shown

![The menu of configurations open in the bar at the top of the configuration area](picture:configuration-menu)

A bar runs across the top of the area, the band. It reads Configuration, then the name of the
configuration shown, with **Close** at its right end. The name is a menu of your configurations: that
of each Onshape group you belong to, and Only me. Choose another to see and change that one.

The area opens on the configuration of the printer your parts are for, or on Only me when you have no
printer. Showing another configuration changes nothing about your parts: they stay on their printer,
with its filaments and profiles. To print with another configuration, choose one of its printers on
the Settings step ([The Settings step](settings-step.md#printer)).

Everything in the area belongs to the configuration shown: its printers, its filaments and its
History, and whatever you add goes into it. To add a printer for yourself alone, choose Only me
first.

If you belong to no Onshape group, Only me is your one configuration, and its name is plain text.

## The band and the sections

![The configuration area in a narrow panel, its menu of sections open](picture:config-area-320)

A long name in the band is cut short, and its tooltip shows it whole. In a narrow panel the band has a
second row, which holds the menu of sections and **Close**.

The sections are:

- **Printers**, with **For download** under its list. See
  [Printers, printer connectors and nozzles](printers-section.md).
- One section for each of the configuration's filaments, in alphabetical order under the heading
  **Filaments**, then **Add a filament** and **Import from Bambu Studio or Orca Slicer**. See
  [Filaments and profiles](filaments-section.md).
- **History**, under them. See [The History](configuration-area.md#the-history) below.
- **Claude**, last, for the people who have been let in to print with Claude. It is yours alone, whichever
  configuration is shown. See [Print with Claude](claude.md).

In a wide panel the sections are listed in a column on the left, and the section you chose fills
the rest. In a narrow panel, such as Onshape's right panel at its usual width, they are in a menu
you open from the band; the menu closes when you choose a section, click somewhere else or press
Escape. A long list scrolls on its own, so it never pushes your work out of sight.

## Moving between screens

Every screen works the same way:

- Each screen inside a section has a back button at the top that names where it goes, such as
  ‹ Printers on a printer's screen, or the filament's name on a profile's screen. Under the screen's
  title, one line says what it is, such as Printer on Shop.
- You edit one thing at a time. At the bottom is one **Save**, grey until you change something.
  Once you have, **Changes not saved** appears after it, and while the change is sent Save reads
  **Saving…**. Where the thing can be removed, its Remove button is at the right of the same row.
- A screen that adds something new, such as **Add a printer** or **Add a filament**, has one button
  of its own in place of Save.
- Before anything you typed would be lost, PenguinSlicer asks first, and the question takes the
  place of the buttons, so you answer it where you were looking.

If you try to leave a screen with changes not saved, by the back button, another section,
**Close** or the menu of configurations, PenguinSlicer asks first, at the top of the screen:

- On a screen you were editing: "Shop H2S has changes that are not saved." with **Save**,
  **Leave without saving** and **Keep editing**.
- On a screen that adds something: "Leave Add a printer? What you typed is not kept." with
  **Leave** and **Keep going**. Add a filament asks "Leave Add a filament? What you ticked is not
  kept."

When PenguinSlicer is updated, the page normally reloads itself to take the new version. It never
does that while you have changes not saved, so an update cannot lose what you typed.

## Saving

Press **Save**. One press is one save: if the network or an update of PenguinSlicer loses the
answer, the page sends the same save again, and the server makes it only once. A change is never
saved twice.

When the save is made, a green line says what changed, in the words the History uses, for example
"Added the profile Strong of PETG." The Settings step's menus show the change straight away.

If PenguinSlicer's server is slow or cannot be reached while you save, Save keeps reading
**Saving…** while the page tries again by itself. After 5 minutes with no answer, the line under the
step tabs says "The server could not be reached." with **Try again**. Your change stays on the
screen until it is saved.

You do not have to wait for the answer. Go to another section, or press **Close**, and
PenguinSlicer finishes the save by itself. If it is refused, PenguinSlicer tells you where you are:
at the top of the section you went to or, with the configuration area closed, at the top of the step,
with a button such as **Back to Shop H2S**. That button, or opening the configuration area again,
shows the screen as you left it, with what you typed. This also holds for adding, changing and
removing printers and [printer connectors](glossary.md#printer-connector).

What you typed is kept only while the page is open.

## When another user saved first

![Another user saved first: the amber message, Save again and Revert](picture:config-conflict)

Two people can open the same screen and both make changes. PenguinSlicer does not let the second
save quietly undo the first. When another user saved after you opened the screen, PenguinSlicer
refuses your save, reads the newer configuration and says what happened in amber above the buttons.
There are three cases.

Another user changed something else: "Alex Chen saved a change at 4:32 pm, after you opened this
screen." with "Save again to add your change to it, or Revert to see it." Press
**Save again** to keep both changes, or **Revert** to drop yours and see the configuration as it
is now.

Another user changed the same thing: "Alex Chen changed PETG at 4:32 pm, after you opened this
screen." with "Save again to replace that change with yours, or Revert to see it." Save again
puts your version in place of theirs; Revert keeps theirs.

Another user removed it: "Alex Chen removed Bambu Lab X1 Carbon at 4:32 pm, after you opened this
screen." with "Your change is not saved. The button at the top goes back." There is nothing left to
save your change to, so there are no buttons. When a whole section was removed, the second sentence
reads "Your change is not saved. Choose another section."

A save made on another day gives the day as well as the time, such as Tue Dec 15, 4:32 pm. When
PenguinSlicer does not know who made the other save, the message reads "Another change was
saved after you opened this screen."

Sometimes the newer configuration leaves no room for your change, for example when another user's
new filaments brought the configuration to its limit of 20. Then there is no Save again: the
message says what happened, the screen's own button stays off, and its tooltip says why.

Printers work a little differently. A printer's own changes, such as its name and its nozzles, are
written as they come, and the last one written wins. While you have typed nothing on a printer's
screen, it follows other users' changes as they happen.

The screens stop you from making a change the configuration's rules forbid. If the server still
refuses a save as not valid, the fault is PenguinSlicer's. The screen shows "Something went wrong
inside PenguinSlicer." and nothing is saved; see
[Reporting a problem](when-something-goes-wrong.md#reporting-a-problem) for what to send.

## A configuration that cannot be used

Very rarely, PenguinSlicer may no longer be able to read a saved configuration, for example after a change to the rules a configuration must follow. It does not stop you
printing. At the top of each section it says, for example, "The saved configuration of Quillmont
Makers cannot be used." and "PenguinSlicer uses its default until a change is saved here."

Until then, everyone who uses that configuration prints with the
[built-in default](glossary.md#built-in-default). The next save anyone makes in the area replaces
the configuration that could not be used, and the History records it as "Replaced the saved
configuration that could not be used."

## The History

![The History with four entries](picture:history-entries)

The **History** lists every kept change to the configuration shown, newest first. Each configuration
has a History of its own, which keeps the newest 100
saved changes and removes older ones (see [Limits and figures](limits.md)).

Each entry names who made the change and when, such as Alex Chen · 4:32 pm, with the day before the
time for a change on another day. When PenguinSlicer itself updates the built-in default, its entry
shows only the date. Under that come the change's lines, for example:

- "Added the profile Strong of PETG."
- "Removed the filament PLA."
- "Renamed the printer Shop H2S to Garage H2S."
- "Moved the printer connector Shop to Only me." The History of the other configuration says "Moved the
  printer connector Shop here from Quillmont Makers."

A save that made many changes lists the first few, then a line that counts the rest, such as And 3
more changes. With no changes at all, the History says "No changes yet."

### Download

Every entry has **Download**. It saves the configuration as it was right after that change to a
file on your computer, named for the configuration and the day, and then says under the entry which
file it saved. Keep such a file as a backup, or use it to copy filaments and profiles to another
configuration.

### Put back

Every save's entry but the newest has **Put back**. PenguinSlicer's own entries and a printer's
changes do not, since those are not yours to undo. Put back asks first, under the entry: whether to
put back the changes as they were after that save, naming who made it and when, and
saying that Put back undoes later changes and that the History keeps them.

Put back undoes every save made after that one but does not erase them: the History keeps every
entry, so you can put a later one back again. When PenguinSlicer has updated the built-in default
since that save, the question adds "PenguinSlicer's own changes since then stay." Put back restores
the changes people saved and leaves PenguinSlicer's updates in place.

If another user saves while the question is open, it comes again, under a line such as "Alex Chen
saved a change at 4:32 pm, after you opened the History."

### Put back from a file

![The question of Put back from a file](picture:history-file-question)

**Put back from a file**, at the top of the History, opens your browser's file chooser. Choose a file
that Download saved earlier. PenguinSlicer reads it, checks it with its server, says what it holds
(its configuration, who made the change and when, its filaments and how many profiles), and asks:

- For a file of the configuration shown: "Put back this configuration's changes as they were in this
  file? Put back undoes later changes. The History keeps them." with **Put back**.
- For a file of another configuration: "Replace the filaments and profiles of Quillmont Makers with
  those in this file? Printers stay as they are. The History keeps what is replaced." with
  **Replace**. Printers never travel in a file, since they belong to the
  [printer connectors](glossary.md#printer-connector) of their own configuration.

PenguinSlicer reads a file of at most 300 kB. It refuses a file, and changes nothing, when:

- the file is not a PenguinSlicer configuration: "penguinslicer-backup.json is not a PenguinSlicer
  configuration, so nothing was put back.";
- the file holds a value PenguinSlicer no longer accepts: "penguinslicer-backup.json holds a value
  PenguinSlicer does not accept, so nothing was put back.";
- your browser cannot read the file: "PenguinSlicer could not read penguinslicer-backup.json, so
  nothing was put back." with "Choose the file again. If it still cannot be read, open
  PenguinSlicer in a browser tab and put the file back from there."

Every Put back, from an entry or from a file, is a save like any other: a green line in the
History's words, the new configuration in use at once, and an entry of its own in the History.

### Inside Onshape's right panel

If the file chooser or the download does not open, open PenguinSlicer at its address in
a Chrome tab, sign in, and use the History there: it is the same configuration.
