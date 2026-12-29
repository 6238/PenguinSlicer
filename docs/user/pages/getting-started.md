# Getting started

Start here to learn what PenguinSlicer does, where you open it, how you sign in, and how to
find your way around it. You need an Onshape account and Chrome. You do not need a printer yet:
everything on this page works before anyone has set one up.

## What PenguinSlicer does

PenguinSlicer takes parts from Onshape to a 3D printer without a desktop slicer. It slices on
its own server with Orca Slicer, the open-source slicer, using profiles that are already set
up, so you install nothing and can print without tuning settings first.

You work in five steps, in order:

1. Parts: you choose what to print. You click parts in Onshape, or add STL files, and say how
   many of each.
2. Settings: you choose the filament, the printer, the nozzle and a profile, which is a saved
   set of slicing settings for one kind of print.
3. Layout: PenguinSlicer lays the parts out on the printer's build plate. You can move them,
   turn them, or lay one on another face.
4. Preview: PenguinSlicer slices the parts and shows the result layer by layer, with the print
   time and the filament it will use.
5. Send: you send the print to a Bambu Lab printer or a Prusa MK3S+, or download the file and
   print it another way.

Each step is one screen of the [panel](glossary.md#panel), the narrow column that is
PenguinSlicer on your screen. The tabs at its top take you back to any step you have already
passed.

![The Parts step with no part](picture:parts-empty)

## Where it runs

You can open PenguinSlicer in two places:

- In Onshape's right panel. Open a Part Studio or an Assembly in Onshape and click
  PenguinSlicer's icon among the panels at the right edge of the window. You then add parts by
  clicking them in Onshape.
- In a Chrome tab, at https://penguinslicer.popcornpenguins.com/app. You then add parts as
  STL files.

If the icon is not there, add PenguinSlicer to your Onshape account:

1. Open the [Onshape App Store](https://appstore.onshape.com) while you are signed in to Onshape.
2. Find PenguinSlicer and subscribe to it. It is free.
3. Reload the page of your Onshape document.

PenguinSlicer is not public in the store yet: you see it there only once it has been shared with
you. If you do not find it, write to penguinslicer@popcornpenguins.com, and use the Chrome tab
meanwhile. The tab does everything Onshape's right panel does except take clicks from Onshape.

Chrome is the browser PenguinSlicer is built for, and Edge works too. Safari, Firefox and Brave
are expected to work but nobody has tested them, and signing in inside Onshape takes one more step
there. See [Browsers](signing-in.md#browsers).

Your work stays in this browser. The parts you add, how you lay them out and the settings you
choose are kept in the browser as you go, so you can close the tab or reload the page and find
them again. Three limits apply:

- Work you leave unused for 12 hours is dropped, unless a tab that is still open shows it.
- When a different person signs in to PenguinSlicer in the same browser, everything stored
  there is cleared.
- Your work does not follow you to another computer or another browser, and Onshape's right
  panel and a Chrome tab on the same computer keep separate work.

## Signing in and your Onshape group

PenguinSlicer has no accounts or passwords of its own. You sign in with Onshape:

- In a Chrome tab, PenguinSlicer sends you to Onshape, where you sign in if you are not already
  signed in, and approve PenguinSlicer the first time. Onshape then sends you back.
- In Onshape's right panel, the first time, the panel shows a **Connect** button. Press it. A
  small window opens, goes to Onshape, then says "You are signed in to PenguinSlicer. This
  window closes by itself." The panel then shows the Parts step.

When you sign in, PenguinSlicer puts you in your
[Onshape group](glossary.md#onshape-group): the Onshape company or classroom your account
belongs to. If your account belongs to none, you are an Onshape group of one, and everything
below still works for you alone. Everyone in an Onshape group shares two things:

- The configuration: the filaments, profiles and printers everyone chooses from, named after the
  Onshape group. When someone adds a filament or a printer, everyone in the Onshape group sees
  it.
- The printers themselves: once someone sets up a printer, everyone in the Onshape group can
  send to it and see whether it is free or printing.

Because of this sharing, a new person has nothing to set up: someone set up the printer once,
and everyone after them just prints. Everyone in the Onshape group has
the same rights: to change the configuration, add a printer, send a print and stop one.

If you belong to several Onshape groups, a Chrome tab lets you choose which one to use, and
Onshape's right panel uses the one the open document belongs to.
[Signing in, signing out and your Onshape group](signing-in.md) covers all of this, including
signing out and a sign-in that fails.

## The panel's header

The top of the panel is the same on every step.

![The header: the configuration's name, the icons and the step tabs](picture:header)

- The first line reads PenguinSlicer. At its right end are two icons. The question mark in a
  circle is the help icon, which the next section describes. The pill with a printer, a
  coloured dot and a word is the [printer-status icon](glossary.md#printer-status-icon). It says
  whether the Onshape group's printers are free, busy or out of reach. With no printer set up
  yet it reads **No printer**. With several printers it counts the free ones, as the 2 of 2
  free in the picture does. Rest the pointer on it, or click it, to open the
  [printer details](glossary.md#printer-details), a small box with more about each printer.
- The second line names the configuration in use, with a gear at its end. The gear, whose
  tooltip says **Configuration**, opens the
  [configuration area](glossary.md#configuration-area), where the Onshape group's printers,
  filaments and profiles are edited. The next page uses it.
- The step tabs follow, one for each step, with a check mark after a step you have finished.
  Click a tab to go to that step. If an earlier step still needs something, you stay where you
  are, and the [line under the step tabs](glossary.md#line-under-the-step-tabs) says which step
holds you and why.

From the Settings step on, three lines under the step tabs, the summary, show what you are
printing: the parts and how many of each, the filament and profile, and the printer and nozzle.
At the bottom of every step are the **Back** and **Next** buttons. **Next** stays off until the
step has what it needs, and the step says what is missing.

## Getting help

There are four places to look:

- The help icon, on any screen, opens about one screenful of help for that screen: what it is
  for, what you do there, and what most often goes wrong. Its last line, Read more, opens the
  documentation page for that screen in a new browser tab, so your work stays where it was.
  Close the help with ×, the Escape key, or a click beside it.
- The [view tips](glossary.md#view-tips) are smaller and separate: a question-mark button by
  each 3D view, at the right of the Layout step's toolbar and under the Preview step's view.
  Each says how to move that view with the mouse.
- These pages. The how-to pages, read in order, take you from here to a finished print and
  through what to do when something fails.
- For a question these pages do not answer, write to penguinslicer@popcornpenguins.com.
  Page 7, When something goes wrong, says what to put in a report of a problem.

![The help overlay open over the Parts step](picture:help-overlay)

## What comes next

If someone in your Onshape group has already set up the printer, the printer-status icon shows
a word such as **Free** in place of No printer, and you can skip ahead to page 3, Print parts
from Onshape. Otherwise, the next page sets up the printer. Anyone in the Onshape group can do
it, once for each printer, in about a quarter of an hour.
