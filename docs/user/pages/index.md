# PenguinSlicer documentation

PenguinSlicer prints parts from Onshape on a 3D printer. You pick the parts, lay them out,
and PenguinSlicer slices them on its own server with Orca Slicer, then sends them to a Bambu
Lab printer or gives you the file to download.

These pages are for someone who has 3D printed before and knows Onshape, and who wants to
learn how PenguinSlicer works and how it handles problems. The how-to pages tell one story,
from the first time you open PenguinSlicer to recovering when something goes wrong. The
reference pages cover each screen and topic completely, for when you want every detail.

A few of PenguinSlicer's own words appear in the titles below. An
[Onshape group](glossary.md#onshape-group) is the Onshape company or classroom whose users
share one set of printers and settings. The [printer connector](glossary.md#printer-connector)
is a small program that runs on a computer on the same network as the printer and passes
prints to it. The [configuration area](glossary.md#configuration-area) is where an Onshape
group's printers, filaments and profiles are edited. [Advanced settings](glossary.md#advanced-settings)
is the view of every slicing setting. The [printer-status icon](glossary.md#printer-status-icon)
at the top of the panel shows what the printer is doing, and the
[printer details](glossary.md#printer-details) open from it. The
[glossary](glossary.md) explains every other term.

## How-to pages: read these in order

1. [Getting started](getting-started.md): what PenguinSlicer does, where it runs, signing
   in, and how to find your way around the panel.
2. [Set up a printer](set-up-a-printer.md): get a Bambu Lab printer ready, run the program
   that links it to PenguinSlicer, and add the printer. Done once for everyone who prints.
3. [Print parts from Onshape](print-parts.md): one print from start to end, through the five
   steps.
4. [Watch a print and stop it](watch-a-print.md): follow a print, stop it, and see how it
   ended, even after you closed the tab.
5. [Keep the printer connector running](run-the-printer-connector.md): check, start, restart,
   update and move the program that talks to the printer.
6. [Add a filament and make your own profile](filaments-and-profiles.md): print with other
   materials and save settings that worked.
7. [When something goes wrong](when-something-goes-wrong.md): how PenguinSlicer reports
   problems, and a path to follow when the printer cannot be reached.

## Reference

### Using PenguinSlicer

- [Signing in, signing out and your Onshape group](signing-in.md): signing in with Onshape in
  a tab and in Onshape's panel, browsers, and being in several Onshape groups.

### The wizard's steps

- [The Parts step](parts-step.md): adding parts, quantities, and every refusal.
- [The Settings step](settings-step.md): filament, printer, nozzle, profile and the quick
  changes.
- [Advanced settings, and every setting you can change](advanced-settings.md): the full view
  of the settings, with a table of each one.
- [The Layout step](layout-step.md): moving and laying parts, Arrange, and the placement rules.
- [The Preview step](preview-step.md): slicing, the layer preview, and every slice failure.
- [The Send step and the print card](send-step.md): choosing the printer, sending, and the
  card that follows a print.
- [The printer-status icon and the printer details](printer-status.md): every state a printer
  can show, and how a print's ending is shown.

### The configuration area

- [The configuration area and the History](configuration-area.md): editing what everyone
  shares, saving, and putting back an earlier save.
- [Printers, printer connectors and nozzles in the configuration area](printers-section.md):
  every screen of the Printers section.
- [Filaments and profiles in the configuration area](filaments-section.md): every screen for
  filaments and profiles.

### Printers

- [The printer connector](printer-connector.md): what it is, what it needs, its screen and its
  connection check.
- [Printer models and nozzles](printer-models.md): which Bambu Lab printers PenguinSlicer
  sends to, the two modes each needs, and nozzle sizes.
- [The built-in profiles, and why each setting is what it is](built-in-profiles.md): the PETG
  profiles PenguinSlicer ships, and the reasons behind them.

### Looking something up

- [Errors and warnings](errors.md): every message, grouped by where you see it.
- [Limits and figures](limits.md): every limit, with its figure and its reason.
- [Words PenguinSlicer uses](glossary.md): the terms these pages use, each with a link to
  where it is covered.
