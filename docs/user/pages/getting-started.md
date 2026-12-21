# Getting started

This page says what PenguinSlicer does, where you open it, how you sign in, and how to find
your way around its panel. You need an Onshape account and Chrome. You do not need a printer
yet: everything here works before anyone has set one up.

## What PenguinSlicer does

PenguinSlicer takes parts from Onshape to a 3D printer without a desktop slicer. It slices on
its own server with Orca Slicer, the open-source slicer, using profiles that are already set
up, so you do not install anything or tune settings to get a good first print.

The work is split into five steps, which you go through in order:

1. Parts: you choose what to print. You click parts in Onshape, or add STL files, and say how
   many of each.
2. Settings: you choose the filament, the printer, the nozzle and a profile, which is a saved
   set of slicing settings for one kind of print.
3. Layout: PenguinSlicer lays the parts out on the printer's plate. You can move them, turn
   them, or lay one on another face.
4. Preview: PenguinSlicer slices the parts and shows the result layer by layer, with the print
   time and the filament it will use.
5. Send: you send the print to a Bambu Lab printer, or download the file and print it another
   way.

Each step is one screen of the panel. The tabs at the top let you go back to any step you have
already passed.

![The Parts step with no part](picture:parts-empty)

## Where it runs

PenguinSlicer runs in two places, and both show the same panel:

- In Onshape's right panel. Open a Part Studio or an Assembly in Onshape and click
  PenguinSlicer's icon among the panels at the right edge of the window. You then add parts by
  clicking them in Onshape.
- In a Chrome tab, at https://penguinslicer.popcornpenguins.com. You then add parts as STL
  files.

Whether the icon is in Onshape depends on PenguinSlicer having been added to your Onshape
account. If you cannot find it, use the Chrome tab: it does everything the panel does except
take clicks from Onshape.

Chrome is the browser PenguinSlicer is built for, and Edge works too. Safari is refused: it gets
a page that says "PenguinSlicer needs Chrome." and nothing else. Firefox has not been tested.

Your work stays in this browser. The parts you add, how you lay them out and the settings you
choose are kept in the browser as you go, so closing the tab or reloading the page loses
nothing. They do not follow you to another computer or another browser. Onshape's panel and a
Chrome tab on the same computer keep separate work, too.

## Signing in and your Onshape group

PenguinSlicer has no accounts or passwords of its own. You sign in with Onshape:

- In a Chrome tab, the page sends you to Onshape, where you sign in if you are not already
  signed in, and approve PenguinSlicer the first time. Onshape then sends you back to the panel.
- In Onshape's panel, the first time, the panel shows a Connect button. Press it. A small window
  opens, goes to Onshape, then says "You are signed in to PenguinSlicer. This window closes by
  itself." The panel then shows the Parts step.

When you sign in, PenguinSlicer puts you in your
[Onshape group](glossary.md#onshape-group): the Onshape company or classroom you belong to.
Everyone in an Onshape group shares two things:

- The configuration: the filaments, profiles and printers everyone chooses from. When someone
  adds a filament or a printer, everyone in the Onshape group sees it.
- The printers themselves: a printer set up once can be sent to by everyone in the
  Onshape group, and everyone sees whether it is free or printing.

This sharing is why PenguinSlicer can be ready to print for a new person in minutes: someone
set up the printer once, and everyone after them just prints. No user has rights another lacks.
Anyone in the Onshape group can change the configuration or add a printer.

If you belong to several Onshape groups, a Chrome tab lets you choose which one to use, and
Onshape's panel uses the one the open document belongs to.
[Signing in, signing out and your Onshape group](signing-in.md) covers all of this, including
signing out and a sign-in that fails.

## The panel's header

The top of the panel is the same on every step.

![The header: the configuration's name, the icons and the step tabs](picture:header)

- The first line reads PenguinSlicer. At its right end are two icons. The question mark in a
  circle is the help icon, described under Getting help below. The pill with a printer, a
  coloured dot and a word is the [printer-status icon](glossary.md#printer-status-icon). It says
  whether the printer is free, busy or out of reach. With no printer set up yet it reads
  **No printer**. Rest the pointer on it, or click it, to open the
  [printer details](glossary.md#printer-details), a small box with more about the printer.
- The second line names the configuration in use, after the word Config, with a gear at its
  end. The gear, whose tooltip says **Configuration**, opens the
  [configuration area](glossary.md#configuration-area), where the Onshape group's printers,
  filaments and profiles are edited. The next page uses it.
- The step tabs follow: a number and a name for each step, with a check mark after a step you
  have finished. In a panel narrower than 480 pixels they shrink to five numbered circles. A
  click on a tab goes to that step when every step before it allows it. When one does not, a
  line under the tabs says which step holds you and why.

From the Settings step on, three lines under the tabs sum up what you are printing: the parts
and how many of each, the filament and profile, and the printer and nozzle. At the bottom of
every step are the Back and Next buttons. Next stays off until the step has what it needs, and
the step says what is missing.

## Getting help

There are three places to look:

- The help icon, on any screen, opens about one screenful of help for that screen: what it is
  for, what you do there, and what most often goes wrong. Its last line, Read more, opens the
  documentation page for that screen in a new browser tab, so your work in the panel stays
  where it was. Close the help with ×, the Escape key, or a click beside it.
- The [view tips](glossary.md#view-tips) are a separate, smaller thing: the question-mark
  buttons inside the 3D views of the Layout and Preview steps. Each says how to move that view
  with the mouse.
- These pages. The how-to pages, read in order, take you from here to a finished print and
  through what to do when something fails.

![The help overlay open over the Parts step](picture:help-overlay)

## What comes next

If someone in your Onshape group has already set up the printer, the printer-status icon shows
a word such as **Free** in place of No printer, and you can skip ahead to page 3, Print parts
from Onshape. Otherwise, the next page sets up the printer. It is done once, by anyone in the
Onshape group, and takes about a quarter of an hour.
