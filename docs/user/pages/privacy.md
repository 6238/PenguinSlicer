# What PenguinSlicer keeps about you

PenguinSlicer needs some information from Onshape and from your printer to do its work, and it keeps
a record of what happened so that faults can be found. This page says what it reads, what it keeps
and for how long, who can see it, and how to have it removed.

## What it reads from Onshape

PenguinSlicer can read your Onshape account's profile and your documents. It cannot change anything
in Onshape. It reads:

- when you sign in: your name, your Onshape user id, and the names and ids of the companies and
  classrooms you belong to;
- when you click a part: the list of parts in that Part Studio, or what that Assembly is made of,
  with its units, and the shape of the part you clicked.

It does not list your documents. It opens only the one you clicked in and, for a part of an
Assembly, the one that part comes from. In a browser tab it reads
nothing but what it needs to sign you in.

## What it keeps, and for how long

Your parts, layout and settings stay in your browser, as
[What the browser keeps](signing-in.md#what-the-browser-keeps) describes. PenguinSlicer's server keeps
the rest:

| What | How long |
|---|---|
| The shapes of the parts you slice | Until 2 hours after they were last used |
| The [sliced file](glossary.md#sliced-file) | 2 hours after the slice, or after its last print |
| A print you sent: your name, the parts' names and how it went | Until a day after the print ends |
| Your [Onshape group](glossary.md#onshape-group)'s configuration, and its last 100 saved changes with the name of who made each | As long as the Onshape group uses PenguinSlicer |
| Each [printer connector](glossary.md#printer-connector) and printer: its name, the last four characters of the [serial number](glossary.md#serial-number), and who set it up | Until someone removes it |
| The record of what happened, described below | 90 days |
| Reports of faults, which can hold your name, your Onshape group's name and a printer's name | 30 days |

There are no accounts or passwords. Your sign-in is an encrypted cookie in your browser. It holds your name, your Onshape groups and the permission Onshape gave,
and it ends 30 days after you last used PenguinSlicer.

### The record of what happened

PenguinSlicer writes down what it does, so that when you report a problem, the time and the message
are enough to find it. The record holds:

- your name, your Onshape user id and your Onshape groups;
- the names, sizes and number of the parts you slice, and the settings you chose;
- what Onshape answered when you clicked a part, which includes the names of the other parts in that
  Part Studio or Assembly;
- the kind of browser and computer you use;
- what your printer reports while the printer connector runs: its state, its filaments, the names of
  the files it prints, its serial number and its address on your network.

### What it never keeps

- A printer's [access code](glossary.md#access-code) is kept only by the printer
  connector, on its own computer. It passes through the server when you type it or look at it, and
  is not stored there.
- Camera pictures: a picture you ask for passes through the server's memory on its way to your page,
  and is dropped within 2 minutes. It is not saved.
- Your Onshape password: you type it only on Onshape's own page.

## Who can see it

- People in your Onshape group see its configuration, who changed it, what its printers are printing
  and who sent it. They also see each printer's serial number, IP address and access code, while its
  printer connector is online, and can take a picture with its camera.
- Someone who leaves your Onshape group may keep all of that access until they sign in to
  PenguinSlicer again. Their sign-in lasts for as long as they use PenguinSlicer at least once every
  30 days.
- People who were never in your Onshape group see nothing of yours in PenguinSlicer.
- The people who run PenguinSlicer can read everything the server keeps. They do so to find faults
  and to answer you, and they use AI coding assistants for that work, which read the same records.
- PenguinSlicer runs in a hosting project shared with a few other websites. The people who manage that
  project can reach the same records.
- Three companies store it for PenguinSlicer: Railway runs the server, Cloudflare stores the files and
  the record, and Sentry stores the reports of faults.

Your data is not sold, and there is no advertising. PenguinSlicer uses no AI to slice or
print, and collects nothing in order to train an AI model.

## Stop using it, and have your data removed

1. In a browser tab, press **Sign out** at the foot of any step.
2. In Onshape, open My account, then Applications, and revoke PenguinSlicer. It can then read nothing
   more from Onshape.
3. If you set up a printer, remove it, as
   [Printers, printer connectors and nozzles in the configuration area](printers-section.md) describes.
4. To have what the server keeps removed sooner than the table says, write to
   penguinslicer@popcornpenguins.com. Give your name in Onshape and the name of your Onshape
   group.

Write to the same address with any question about this page.
