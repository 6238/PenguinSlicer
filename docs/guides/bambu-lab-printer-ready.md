# Getting a Bambu Lab printer ready for PenguinSlicer

<!--
Keep this page in step with the relay's table of models and their families,
delivery/relay/penguin_delivery_relay/model_families.py: the front server's suite compares
the list under "Which models PenguinSlicer sends to" with that table. PenguinSlicer links to
this page from the screen for adding a printer, from the link beside its fields, and from the
warning that a printer may not take commands, each to the section for the printer's family by
its heading's anchor, so change a family's heading only together with those links.
-->

PenguinSlicer sends a print to a Bambu Lab printer over the printer's own network, through
the printer connector, a small program on a computer on the same network as the printer.
For that to work, the printer must be in a mode that lets a program other than Bambu Lab's
own give it commands. This page says which mode that is, what it changes on the printer, how
to turn it on for each kind of Bambu Lab printer, and which models PenguinSlicer sends to.

Read the part [What this changes on the printer](#what-this-changes-on-the-printer) before
you turn anything on. The change is easy to undo, but while it is on, the printer works
differently for everyone who uses it, not only through PenguinSlicer.

## What PenguinSlicer needs

PenguinSlicer reaches a printer only when two settings on the printer's own screen are both
on:

- **LAN Only Mode** (on some models called LAN Mode or LAN-only Mode). The printer then
  works on its own network only, without Bambu Lab's cloud.
- **Developer Mode**. The printer then takes commands from programs on its network that are
  not Bambu Lab's own.

Both are needed because of a change Bambu Lab made in January 2025. Since its firmware of
that month, a Bambu Lab printer takes another program's commands only when both modes are
on: Bambu Lab's blog post of Mon 2025-01-20 says that Developer Mode leaves "the MQTT
channel, live stream, and FTP open" and "must be manually enabled on the printer". Those are
the ways the printer connector talks to the printer, sends it a print and starts it.

PenguinSlicer never signs a command with Bambu Lab's keys and never uses Bambu Lab's own
software to reach a printer. A printer that takes only signed commands, even with both modes
on, cannot print from PenguinSlicer.

## What this changes on the printer

Turning on LAN Only Mode changes how the printer works for everyone, not only through
PenguinSlicer. What follows comes from Bambu Lab's posts and from a guide written by others.
PenguinSlicer developers have seen it only in part, on one Bambu Lab H2S:

- **The printer no longer connects to Bambu Lab's cloud.** The Bambu Handy app on a
  telephone stops working for this printer, and so does printing to it from Bambu Studio
  over the internet.
- **The printer no longer updates its firmware by itself.** Someone must update it at the
  printer. A firmware update could also change or remove Developer Mode, so read what an
  update says before you install it.
- **Bambu Lab gives no customer support for Developer Mode.** Its blog post of
  Mon 2025-01-20 says that Bambu Lab "will not be able to provide customer support for this
  mode".

**To undo it,** turn LAN Only Mode off on the same screen where you turned it on. The cloud,
the Bambu Handy app and the automatic updates are then believed to come back, and
PenguinSlicer is believed to lose the printer: no print can be sent from PenguinSlicer until
both modes are on again. Whether the printer must
be signed in to Bambu Lab's cloud again after that has not been seen yet.

## Turning the two modes on

The steps differ by the kind of printer. Find your printer's model in the sections below.
Each section says where on the printer's screen the two switches are, and where the printer
shows its serial number, IP address and access code, which you type into PenguinSlicer when
you add the printer.

Only the H2S has been used with PenguinSlicer. For every other model, where the switches are
comes from a guide written by others, and has not been checked on that model by PenguinSlicer
developers. If your printer's screen differs, Bambu Lab's own manual for your model says where
the switches are.

### The H2 family: the Bambu Lab H2S

Seen on a Bambu Lab H2S on Sat 2026-12-05.

1. On the printer's screen, open **Settings**, then the page **LAN Only**.
2. On that page, switch on **LAN Only Mode**. The printer says that the mode ends its
   connection with Bambu Lab's cloud and its telephone app.
3. On the same page, switch on **Developer Mode**.
4. On the same page, note the **access code** and the **IP address**.
5. On the page **Device and Serial Number**, note the **serial number**.

When it worked, the page **LAN Only** shows both switches on.

### The X1 family: the Bambu Lab X1 Carbon, X1 and X1E

Not yet seen by PenguinSlicer developers. Developer Mode is believed to come with firmware
01.08.03.00 and later. Bambu Lab's post names the X1, but not the X1E: no source read says
that the X1E has Developer Mode.

1. On the printer's screen, open **Settings**, then **LAN Mode**.
2. Switch on LAN Only Mode there, then Developer Mode.
3. Note the access code, the IP address and the serial number. Where the printer shows each
   has not been checked on this model yet; look first on the same settings screen.

When it worked, both switches show as on.

### The P1 family: the Bambu Lab P1P and P1S

Not yet seen by PenguinSlicer developers. Developer Mode is believed to come with firmware
01.08.02.00 and later.

**A printer of this family prints only from a microSD card, which must be in the printer.**
PenguinSlicer sends the print to the card. Without a card, PenguinSlicer says that the printer
has no storage card in it, and does not send.

1. Check that a microSD card is in the printer.
2. On the printer's screen, open **Settings**, then **WLAN**.
3. Switch on LAN Only Mode there, then Developer Mode.
4. Note the access code, the IP address and the serial number. Where the printer shows each
   has not been checked on this model yet; look first on the same settings screen.

When it worked, both switches show as on.

### The A1 family: the Bambu Lab A1 and A1 mini

Not yet seen by PenguinSlicer developers. Developer Mode is believed to come with firmware
01.05.00.00 and later.

**A printer of this family prints only from a microSD card, which must be in the printer.**
PenguinSlicer sends the print to the card. Without a card, PenguinSlicer says that the printer
has no storage card in it, and does not send.

1. Check that a microSD card is in the printer.
2. On the printer's screen, open **Settings**, then **WLAN**, then **LAN-only Mode**.
3. Switch on LAN Only Mode there, then Developer Mode.
4. Note the access code, the IP address and the serial number. Where the printer shows each
   has not been checked on this model yet; look first on the same settings screen.

When it worked, both switches show as on.

### The Bambu Lab P2S

PenguinSlicer slices for the P2S, but does not send to it yet: nothing read so far says how
a P2S reports a print or starts one. To slice for it, add a Bambu Lab P2S as a printer type
for download, then download each sliced file and print it another way. A guide written by
others says that the P2S came with Developer Mode from the start, under **Settings**, then
**LAN Mode**.

If you add a P2S as a printer anyway, it sends its messages to PenguinSlicer like any printer,
and PenguinSlicer developers can read them to learn how it works. The page
[First prints on a new model](https://penguinslicer.popcornpenguins.com/guides/first-prints-on-a-new-model)
says more.

## If a print does not start

If a printer of a model PenguinSlicer has not printed on yet refuses to start a print, or
PenguinSlicer says that the printer may not take commands from it:

1. On the printer's screen, check that LAN Only Mode is on.
2. On the same screen, check that Developer Mode is on.
3. Send the print again from PenguinSlicer.

If both were on and the print still does not start, the printer may be one that takes only
signed commands, which PenguinSlicer cannot send. Download the sliced file and print it
another way.

## Which models PenguinSlicer sends to

"Printed on" means PenguinSlicer developers have seen a whole print from PenguinSlicer on that
model. "Not yet printed on" means PenguinSlicer sends to it, but what it shows about a print
on that model may be wrong until someone prints on one: the page
[First prints on a new model](https://penguinslicer.popcornpenguins.com/guides/first-prints-on-a-new-model)
says what that means and how to help. "Slicing and download only" means PenguinSlicer slices
for it but does not send to it.

- Bambu Lab H2S: printed on
- Bambu Lab X1 Carbon: not yet printed on
- Bambu Lab X1: not yet printed on
- Bambu Lab X1E: not yet printed on
- Bambu Lab P1P: not yet printed on
- Bambu Lab P1S: not yet printed on
- Bambu Lab A1: not yet printed on
- Bambu Lab A1 mini: not yet printed on
- Bambu Lab P2S: slicing and download only

PenguinSlicer does not slice for or send to a printer with two nozzles yet: the Bambu Lab H2D,
H2D Pro and X2D. Nor does it slice for the Bambu Lab H2C, the A2L, or models newer than those.
