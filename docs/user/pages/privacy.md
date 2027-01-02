# What PenguinSlicer keeps about you

PenguinSlicer needs some information from Onshape and from your printer to do its work, and it keeps
a record of what happened so that faults can be found. This page says what it reads, what it keeps
and for how long, who can see it, and how to stop using it.

## What it reads from Onshape

PenguinSlicer can read your Onshape account's profile and your documents. It cannot change anything
in Onshape. It reads:

- when you sign in: your name, your Onshape user id, and the names and ids of the companies and
  classrooms you belong to. It reads those companies and classrooms again after 30 days;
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
| Your [Onshape group](glossary.md#onshape-group)'s configuration and your own, [Only me](glossary.md#only-me), each with its last 100 saved changes and the name of who made each | As long as the Onshape group, or you, use PenguinSlicer |
| Each [Claude connection](glossary.md#claude-connection), described under [When you connect Claude](privacy.md#when-you-connect-claude) | Until you end it, or 7 days after it ended by itself |
| What Claude works on for you: its parts, layout, settings and slice | 7 days after it was last used, the newest 20 |
| A design file Claude sends | An hour |
| Which printer you last printed on, so that new parts start on it | Until you print on another |
| Each [printer connector](glossary.md#printer-connector) and printer: its name, the last four characters of the [serial number](glossary.md#serial-number), and who set it up | Until someone removes it |
| The record of what happened, described below | 90 days |
| Reports of faults, which hold ids in place of names | 30 days |

There are no accounts or passwords. Your sign-in is an encrypted cookie in your browser. It holds your name, your Onshape groups and the permission Onshape gave,
and it ends 30 days after you last used PenguinSlicer.

### The record of what happened

PenguinSlicer writes down what it does, so that when you report a problem, the time and the message
are enough to find it. The record holds:

- your Onshape user id and the ids of your Onshape groups, without their names or yours;
- the sizes and number of the parts you slice and the settings you chose. A part is written
  as a number, not by its name;
- the ids of the documents and parts you clicked, and how many parts Onshape listed;
- the kind and version of the browser and computer you use;
- what your printer is doing while the printer connector runs: its state, how far the print is, its
  fault codes, its nozzle and its filament types, with the last four characters of its serial number;
- when the printer connector cannot connect to your printer, send it a file, start a print or remove
  a file, what the printer or the printer connector answered. File names, network addresses and
  the [access code](glossary.md#access-code) are taken out first.

For the Onshape group of the Popcorn Penguins, who run PenguinSlicer, the record and the reports of faults are
kept in full. They also hold the names of people, parts and printers, what Onshape answered, and all
that the printer reports, with its serial number and its address on the network.

### When you connect Claude

This is only for the people who have been let in to [print with Claude](claude.md). PenguinSlicer then keeps:

- for your connections: your name, your time zone, the configurations you can open, when Onshape was last
  asked about them, and when each connection was made and last used. Your permission from Onshape is not
  kept there;
- in the record of what happened: which of its tools Claude used, when, on which printer and print, and how it
  ended. The codes, the designs and the pictures are never in it.

A Claude that was added to PenguinSlicer and given no code is connected to nobody, and is told nothing about
anybody. Claude changes no filament, profile or printer: you do that in the
[configuration area](glossary.md#configuration-area).

Claude is Anthropic's. What PenguinSlicer tells Claude for you becomes part of your chat there: the names of
your printers, filaments and profiles, what a printer is doing, who changed a configuration, and a camera
picture you ask for. Anthropic's terms say how long a chat is kept and what it is used for. PenguinSlicer
never tells Claude an access code, a serial number in full or a PrusaLink password.

### What it never keeps

- A Bambu Lab printer's [access code](glossary.md#access-code), and the username and password of a
  Prusa's [PrusaLink](glossary.md#prusalink), are kept only by the printer connector, on its own
  computer. They pass through the server when you type them or look at them, and are not stored
  there.
- Camera pictures: a picture you ask for passes through the server's memory on its way to your page,
  and is dropped within 2 minutes. It is not saved. One that Claude takes for you goes on into your chat.
- Your Onshape password: you type it only on Onshape's own page.

## Who can see it

- People in your Onshape group see its configuration, who changed it, what its printers are printing
  and who sent it. While a printer's printer connector is online, they also see the printer's IP address
  and what opens it: the serial number and access code of a Bambu Lab printer, or the PrusaLink username
  and password of a Prusa. On a printer whose camera PenguinSlicer can read, they can take a picture.
- Nobody else sees what is in Only me or what its printers are printing.
- PenguinSlicer reads who belongs to an Onshape group when each person signs in, and again after 30 days.
- People who were never in your Onshape group see nothing of yours in PenguinSlicer.
- The people who run PenguinSlicer can read everything the server keeps. They do so to find faults
  and to answer you, and they use AI coding assistants for that work, which read the same records.
- Three companies store it for PenguinSlicer: Railway runs the server, Cloudflare stores the files and
  the record, and Sentry stores the reports of faults.

Your data is not sold, and there is no advertising. PenguinSlicer uses no AI to slice or
print, and collects nothing in order to train an AI model.

## Stop using it

1. In a browser tab, press **Sign out** at the foot of any step.
2. If you connected Claude, open the Claude screen in the [configuration area](glossary.md#configuration-area) and press **End** on each
   connection.
3. In Onshape, open My account, then Applications, and revoke PenguinSlicer. It can then read nothing
   more from Onshape.
4. If you set up a printer, remove it, as
   [Printers, printer connectors and nozzles in the configuration area](printers-section.md) describes.

Write to penguinslicer@popcornpenguins.com with any question about this page.
