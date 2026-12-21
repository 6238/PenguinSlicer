# Printer models and nozzles

PenguinSlicer slices for Bambu Lab printers with one nozzle, and sends prints to most of them
through the [printer connector](glossary.md#printer-connector), a small program on a computer on
the same network as the printer. This page says what a printer needs before PenguinSlicer can send
to it, what that changes on the printer, how to set it up on each kind of Bambu Lab printer, which
models PenguinSlicer sends to and how sure it is about each, and which nozzles it slices for.

Words used on this page:

- [LAN Only Mode](glossary.md#lan-only-mode) and [Developer Mode](glossary.md#developer-mode) are
  two switches on the printer's own screen; the next section explains them.
- A printer's [access code](glossary.md#access-code), IP address and
  [serial number](glossary.md#serial-number) are shown on the printer's own screen. You type all
  three into PenguinSlicer when you add the printer.
- A nozzle has a size and a [nozzle flow](glossary.md#nozzle-flow): standard or
  [High Flow](glossary.md#high-flow). A [printer type](glossary.md#printer-type) is a model with one
  nozzle size and flow, which is what PenguinSlicer slices for.
- An [Onshape group](glossary.md#onshape-group) is the Onshape company or classroom whose users
  share one PenguinSlicer configuration and its printers. Its printers are added in the
  [configuration area](glossary.md#configuration-area), the view behind the gear at the top of the
  panel.

Read [What this changes on the printer](printer-models.md#what-this-changes-on-the-printer) before
you turn anything on. The change is easy to undo, but while it is on, the printer works differently
for everyone who uses it, not only through PenguinSlicer.

## What PenguinSlicer needs

PenguinSlicer reaches a printer only when two switches on the printer's own screen are both on:

- LAN Only Mode (on some models called LAN Mode or LAN-only Mode). The printer then works on its own
  network only, without Bambu Lab's cloud.
- Developer Mode. The printer then takes commands from programs on its network that are not Bambu
  Lab's own.

Both are needed because of a change Bambu Lab made in January 2025. Since its firmware of that
month, a Bambu Lab printer takes another program's commands only when both are on. Bambu Lab's blog
post of Mon 2025-01-20 says that Developer Mode leaves the printer's message channel, live stream
and file transfer open, and that it must be turned on by hand at the printer. Those are the ways the
printer connector talks to the printer, sends it a print and starts it.

PenguinSlicer never signs a command with Bambu Lab's keys and never uses Bambu Lab's own software to
reach a printer. A printer that takes only signed commands, even with both switches on, cannot print
from PenguinSlicer. When a printer's report says it may want signed commands, PenguinSlicer warns
you on the Send step with "Shop H2S may not take commands from PenguinSlicer." and "If the print
does not start, check that LAN Only Mode and Developer Mode are on." The warning does not stop a
send.

## What this changes on the printer

Turning on LAN Only Mode changes how the printer works for everyone, not only through
PenguinSlicer. What follows comes from Bambu Lab's posts and from a guide written by others.
PenguinSlicer developers have seen it only in part, on one Bambu Lab H2S:

- The printer no longer connects to Bambu Lab's cloud. The Bambu Handy app on a phone stops working
  for this printer, and so does printing to it from Bambu Studio over the internet.
- The printer no longer updates its firmware by itself. Someone must update it at the printer. A
  firmware update could also change or remove Developer Mode, so read what an update says before you
  install it.
- Bambu Lab gives no customer support for Developer Mode, as its blog post of Mon 2025-01-20 says.

To undo it, turn LAN Only Mode off on the same screen where you turned it on. The cloud, the Bambu
Handy app and the automatic updates are then believed to come back, and PenguinSlicer is believed to
lose the printer: no print can be sent from PenguinSlicer until both switches are on again. Whether
the printer must be signed in to Bambu Lab's cloud again after that has not been seen yet.

## Turning the two modes on

The steps differ by the kind of printer. Find your printer's model below. Each section says where
on the printer's screen the two switches are, and where the printer shows its serial number, IP
address and access code.

Only the H2S has been used with PenguinSlicer. For every other model, where the switches are comes
from a guide written by others, and has not been checked on that model by PenguinSlicer developers.
If your printer's screen differs, Bambu Lab's own manual for your model says where the switches are.

### The H2 family: the Bambu Lab H2S

Seen on a Bambu Lab H2S on Sat 2026-12-05.

1. On the printer's screen, open Settings, then the page LAN Only.
2. On that page, switch on LAN Only Mode. The printer warns that the mode ends its connection with
   Bambu Lab's cloud and its phone app.
3. On the same page, switch on Developer Mode.
4. On the same page, note the access code and the IP address.
5. On the page Device and Serial Number, note the serial number.

When it worked, the page LAN Only shows both switches on.

### The X1 family: the Bambu Lab X1 Carbon, X1 and X1E

Not yet seen by PenguinSlicer developers. This family is believed to have had Developer Mode
since firmware 01.08.03.00. Bambu Lab's post names the X1, but not the X1E: no source read says that the
X1E has Developer Mode.

1. On the printer's screen, open Settings, then LAN Mode.
2. Switch on LAN Only Mode there, then Developer Mode.
3. Note the access code, the IP address and the serial number. Where the printer shows each has not
   been checked on this model yet; look first on the same settings screen.

When it worked, both switches show as on.

### The P1 family: the Bambu Lab P1P and P1S

Not yet seen by PenguinSlicer developers. This family is believed to have had Developer Mode
since firmware 01.08.02.00.

A printer of this family prints only from a microSD card, which must be in the printer.
PenguinSlicer sends the print to the card. Without a card, PenguinSlicer says that the printer has
no storage card in it, and does not send.

1. Check that a microSD card is in the printer.
2. On the printer's screen, open Settings, then WLAN.
3. Switch on LAN Only Mode there, then Developer Mode.
4. Note the access code, the IP address and the serial number. Where the printer shows each has not
   been checked on this model yet; look first on the same settings screen.

When it worked, both switches show as on.

### The A1 family: the Bambu Lab A1 and A1 mini

Not yet seen by PenguinSlicer developers. This family is believed to have had Developer Mode
since firmware 01.05.00.00.

A printer of this family prints only from a microSD card, which must be in the printer.
PenguinSlicer sends the print to the card. Without a card, PenguinSlicer says that the printer has
no storage card in it, and does not send.

1. Check that a microSD card is in the printer.
2. On the printer's screen, open Settings, then WLAN, then LAN-only Mode.
3. Switch on LAN Only Mode there, then Developer Mode.
4. Note the access code, the IP address and the serial number. Where the printer shows each has not
   been checked on this model yet; look first on the same settings screen.

When it worked, both switches show as on.

### The Bambu Lab P2S

PenguinSlicer slices for the P2S, but does not send to it yet: nothing read so far says how a P2S
reports a print or starts one. To slice for it, add a Bambu Lab P2S as a printer type for download,
in the Printers section's For download list, then download each
[sliced file](glossary.md#sliced-file) on the Send step and print it another way, for example from
Bambu Studio. A guide written by others says that the P2S came with Developer Mode from the start,
under Settings, then LAN Mode.

If you add a P2S as a printer anyway, PenguinSlicer says it cannot send to it yet, and refuses a
send to it. The printer still sends its messages to PenguinSlicer through the printer connector,
and PenguinSlicer developers can read them to learn how it works.
[First prints on a new model](printer-models.md#first-prints-on-a-new-model) says more.

## If a print does not start

If a printer of a model PenguinSlicer has not printed on yet refuses to start a print, or
PenguinSlicer says that the printer may not take commands from it:

1. On the printer's screen, check that LAN Only Mode is on.
2. On the same screen, check that Developer Mode is on.
3. In PenguinSlicer, on the Send step, send the print again.

When it worked, the print card moves on from Starting to Preparing, and the printer's screen shows
the print.

If both were on and the print still does not start, the printer may be one that takes only signed
commands, which PenguinSlicer cannot send. A printer that says so when it refuses shows "Shop H2S
refused to start the print. It answered that it could not verify where the command came from." In
that case download the sliced file and print it another way.

## Which models PenguinSlicer sends to

*Printed on* means PenguinSlicer developers have seen a whole print from PenguinSlicer on that
model. *Not yet printed on* means PenguinSlicer sends to it, but what it shows about a print on
that model may be wrong until someone prints on one: see
[First prints on a new model](printer-models.md#first-prints-on-a-new-model). *Slicing and
download only* means PenguinSlicer slices for it but does not send to it.

- Bambu Lab H2S: printed on
- Bambu Lab X1 Carbon: not yet printed on
- Bambu Lab X1: not yet printed on
- Bambu Lab X1E: not yet printed on
- Bambu Lab P1P: not yet printed on
- Bambu Lab P1S: not yet printed on
- Bambu Lab A1: not yet printed on
- Bambu Lab A1 mini: not yet printed on
- Bambu Lab P2S: slicing and download only

PenguinSlicer reads each printer's model from the printer itself when the printer connector reaches
it, and checks it against the serial number. Until the printer has answered, PenguinSlicer does not
send to it, and says "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." When the two
disagree, it says "PenguinSlicer cannot tell which Bambu Lab model Shop H2S is." and does not send
either. The model also decides what you can slice for: the Settings step offers a printer's model
with the nozzles listed for it. [Errors and warnings](errors.md#warnings-in-amber) lists every
standing a model can have, with the words PenguinSlicer shows for each.

On the X1, P1 and A1 families, a fault the printer reports shows its code without Bambu Lab's
description of it: "The printer reports 0300-400C and gives no description of it." PenguinSlicer
does not yet hold those families' tables of fault descriptions. Search for the code to read what it
means.

## Two-nozzle printers

PenguinSlicer does not slice for or send to a printer with two nozzles yet: the Bambu Lab H2D, H2D
Pro and X2D. They are not offered as printer types, and a printer of one of those models added to
the Printers section says "PenguinSlicer cannot slice for or send to a printer with two nozzles
yet." Nor does PenguinSlicer slice for the Bambu Lab H2C, the A2L, or models newer than those.

## Nozzle sizes and flows

A Bambu Lab nozzle has a size, 0.2, 0.4, 0.6 or 0.8 mm, and a flow: standard, or High Flow, which
is built to melt plastic faster. The 0.2 mm nozzle comes in standard only. PenguinSlicer slices for
one size and flow at a time, because both change the result: the line widths and layer heights
follow the size, and some filament settings, such as the nozzle temperature, take a different value
on a High Flow nozzle.

- In the configuration area, each printer lists the nozzles you have for it, up to 8. See
  [Printers, printer connectors and nozzles](printers-section.md#the-nozzles).
- On the Settings step, you choose the printer and one of its listed nozzles. See
  [The Settings step](settings-step.md#filament-printer-nozzle-and-profile).
- Before a send, PenguinSlicer checks that the printer reports the nozzle the parts were sliced for.
  If it reports another one, the Send step holds the send and says which nozzle to fit. A printer
  that reports no flow is trusted on the size alone, and the Send step asks you to check the flow
  yourself. See [The Send step](send-step.md#the-nozzle).

PenguinSlicer slices only for the printer types and nozzles Orca Slicer ships Bambu Lab profiles
for. A nozzle a model has no profile for is not offered, and a printer with such a nozzle fitted
says, for example, "PenguinSlicer does not slice for a Bambu Lab A1 mini with a 0.2 mm High Flow
nozzle yet."

### The H2S's 0.8 mm nozzle

Every built-in profile fails at the Preview step on the Bambu Lab H2S
with a 0.8 mm nozzle: Orca Slicer refuses their supports on that nozzle, and every built-in profile
has supports on. The [built-in default](glossary.md#built-in-default) is the configuration
PenguinSlicer ships. On that nozzle, choose another nozzle on the Settings step, or a profile with
supports off: turn supports off in [advanced settings](glossary.md#advanced-settings) for the parts,
or save such a profile for your
Onshape group. See [The built-in profiles](built-in-profiles.md#where-the-profiles-do-not-slice).

## First prints on a new model

PenguinSlicer has printed on one kind of Bambu Lab printer so far, the H2S. It also sends to the
other models listed as not yet printed on above, on what is known about them from Bambu Lab's posts,
from Orca Slicer's source and from guides written by others. Until someone prints on such a model,
nobody at PenguinSlicer has seen how it really reports a print.

When you add a printer of one of those models, PenguinSlicer says that it has not printed on that
model yet, for example "PenguinSlicer has not printed on a Bambu Lab X1 Carbon yet. Watch the
printer's own screen during its first prints." It says so again on the printer's screen in the
configuration area.

### What may be wrong until then

PenguinSlicer reads what the printer reports about a print: whether it is preparing, printing,
paused or done, how far it has got, and which filament it is printing from. On a model nobody has
printed on yet, that reading is a belief. So during the first prints:

- Watch the printer's own screen. It is the one to trust. What PenguinSlicer shows about the print,
  on the [printer-status icon](glossary.md#printer-status-icon) and in the
  [printer details](glossary.md#printer-details), may be late or wrong, and a print that ended may
  show as still going for a while.
- A print is never started twice. If PenguinSlicer cannot tell that the printer started the print it
  sent, it says that the printer did not show the print as started, and does not send it again.
  Check the printer's screen to see whether it started.
- A fault may show only as a code, as above. Search for the code to read what it means.

### What PenguinSlicer developers do with your first prints

Every message the printer sends while it is added to PenguinSlicer is kept, as it is for the H2S,
with its access code removed. PenguinSlicer developers read the messages of those first prints and
compare them with what PenguinSlicer believed about the model. Where the two differ, they correct
what PenguinSlicer believes. Once one whole print on that model has been read right, from sending to
the end of the print, PenguinSlicer counts the model as printed on, and stops saying that it has not
printed on it yet. A print on one model never counts for another: a print on a P1P does not count
for a P1S.

You do not need to send anything or tell anyone: the messages are kept by themselves.

### Which prints help most

If you want to help, these prints tell PenguinSlicer developers the most about a new model. Each is
an ordinary print sent from PenguinSlicer's Send step.

1. One print to its end: send a small print and let it finish on its own.
2. A stop from PenguinSlicer: send another print, and while it is printing, press **Stop print** in
   PenguinSlicer. Check on the printer's screen that it stopped.
3. A pause and a resume at the printer: send another print, and while it prints, pause it on the
   printer's own screen, wait a minute, then resume it there.
4. For a P1P, P1S, A1 or A1 mini, a send with the card taken out: take the microSD card out of the
   printer, then send a print from PenguinSlicer. PenguinSlicer should refuse it and say that the
   printer has no storage card in it. Put the card back afterwards.

When these are done, there is nothing more to do: PenguinSlicer developers read the rest from the
messages.
