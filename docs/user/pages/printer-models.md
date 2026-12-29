# Printer models and nozzles

PenguinSlicer slices for Bambu Lab printers with one nozzle and for eight Prusa models. It sends prints
to all the Prusas and to most of the Bambu Lab printers through the
[printer connector](glossary.md#printer-connector), a small program on a computer on the same network
as the printer.

A Bambu Lab printer needs two switches turned on at the printer, and three values from its
touchscreen to add it. Read
[What this changes on the printer](printer-models.md#what-this-changes-on-the-printer) before
you turn anything on. The change is easy to undo, but while it is on, the printer works differently
for everyone who uses it, not only through PenguinSlicer.

A Prusa needs neither switch.
[What works on a Prusa and what does not](printer-models.md#what-works-on-a-prusa-and-what-does-not) says
what PenguinSlicer offers for it.

## What PenguinSlicer needs

PenguinSlicer reaches a Bambu Lab printer only when two switches on the printer's touchscreen are
both on:

- [LAN Only Mode](glossary.md#lan-only-mode), on some models called LAN Mode or LAN-only Mode. The
  printer then works on its own network only, without Bambu Lab's cloud.
- [Developer Mode](glossary.md#developer-mode). The printer then takes commands from programs on its
  network that are not Bambu Lab's own.

Both are needed because of a change Bambu Lab made in January 2025. Since its firmware of that
month, a Bambu Lab printer takes another program's commands only when both are on. Bambu Lab's blog
post of 20 January 2025 says that Developer Mode leaves the printer's message channel, live stream
and file transfer open, and that someone must turn it on at the printer. Those are the ways the
printer connector talks to the printer, sends it a print and starts it.

PenguinSlicer never signs a command with Bambu Lab's keys and never uses Bambu Lab's own software to
reach a printer. A printer that takes only signed commands, even with both switches on, cannot print
from PenguinSlicer. When a printer's report says it may want signed commands, PenguinSlicer warns
you on the Send step with "Shop H2S may not take commands from PenguinSlicer." and "If the print
does not start, check that LAN Only Mode and Developer Mode are on." The warning does not stop a
send.

## What this changes on the printer

Turning on LAN Only Mode changes how the printer works for everyone, not only through
PenguinSlicer:

- The printer no longer connects to Bambu Lab's cloud. The Bambu Handy app on a phone stops working
  for this printer, and so does printing to it from Bambu Studio over the internet.
- The printer no longer updates its firmware by itself. Someone must update it at the printer. A
  firmware update could also change or remove Developer Mode, so read what an update says before you
  install it.
- Bambu Lab gives no customer support for Developer Mode, as its blog post of 20 January 2025 says.

To undo it, turn LAN Only Mode off on the same page of the touchscreen where you turned it on. The
cloud, the Bambu Handy app and the automatic updates should then come back, though the printer may
ask to be signed in to Bambu Lab's cloud again. PenguinSlicer cannot reach the printer until both
switches are on again.

## Turning the two modes on

The steps differ by the kind of printer. Find your printer's model below. Each section says where
on the printer's touchscreen the two switches are, and where it shows the
[serial number](glossary.md#serial-number), IP address and [access code](glossary.md#access-code)
that you type into PenguinSlicer when you add the printer.

The menus can differ with the firmware. If your
printer's touchscreen differs, Bambu Lab's own manual for your model says where the switches are.

### The H2 family: the Bambu Lab H2S

1. On the printer's touchscreen, open Settings, then the page LAN Only.
2. On that page, switch on LAN Only Mode. The printer warns that the mode ends its connection with
   Bambu Lab's cloud and its phone app.
3. On the same page, switch on Developer Mode.
4. On the same page, note the access code and the IP address.
5. On the page Device and Serial Number, note the serial number.

The page LAN Only now shows both switches on.

A third switch, [LAN Only Liveview](glossary.md#lan-only-liveview), lets programs on the printer's
network see its camera. PenguinSlicer uses it for [the camera](printer-status.md#the-camera) and prints
without it.

### The X1 family: the Bambu Lab X1 Carbon, X1 and X1E

This family needs firmware 01.08.03.00 or later for Developer Mode. An X1E may not have Developer
Mode: look for the switch before you plan on sending to one.

1. On the printer's touchscreen, open Settings, then LAN Mode.
2. Switch on LAN Only Mode there, then Developer Mode.
3. Note the access code, the IP address and the serial number. Look for them on
   the same settings page first.

Both switches should now show as on.

### The P1 family: the Bambu Lab P1P and P1S

This family needs firmware 01.08.02.00 or later for Developer Mode.

A printer of this family prints only from a microSD card, which must be in the printer.
PenguinSlicer sends the print to the card. Without a card, PenguinSlicer says that the printer has
no storage card in it, and does not send.

1. Check that a microSD card is in the printer.
2. On the printer's touchscreen, open Settings, then WLAN.
3. Switch on LAN Only Mode there, then Developer Mode.
4. Note the access code, the IP address and the serial number. Look for them on
   the same settings page first.

Both switches should now show as on.

### The A1 family: the Bambu Lab A1 and A1 mini

This family needs firmware 01.05.00.00 or later for Developer Mode.

A printer of this family prints only from a microSD card, which must be in the printer.
PenguinSlicer sends the print to the card. Without a card, PenguinSlicer says that the printer has
no storage card in it, and does not send.

1. Check that a microSD card is in the printer.
2. On the printer's touchscreen, open Settings, then WLAN, then LAN-only Mode.
3. Switch on LAN Only Mode there, then Developer Mode.
4. Note the access code, the IP address and the serial number. Look for them on
   the same settings page first.

Both switches should now show as on.

### The Bambu Lab P2S

PenguinSlicer slices for the P2S but does not send to it yet: nothing read so far says how a P2S
reports a print or starts one. A guide written by others says the P2S has had Developer Mode from the
start, under Settings, then LAN Mode.

To slice for a P2S, add it as a [printer type](glossary.md#printer-type) for download:

1. Open the [configuration area](glossary.md#configuration-area) with the gear at the top of the
   panel, and choose **Printers**.
2. Under the list, press **Add a printer type for download**.
3. Choose Bambu Lab P2S as the **Model**, then the **Nozzle** size and **Flow** fitted on it.
4. Press **Add**.

The Settings step then offers the P2S under For download. Slice for it, download the
[sliced file](glossary.md#sliced-file) on the Send step, and print the file another way, for example
from Bambu Studio. See [For download](printers-section.md#for-download).

If you add a P2S as a printer anyway, PenguinSlicer says it cannot send to it yet and refuses a send
to it. The printer still sends its messages to PenguinSlicer through the printer connector, and
PenguinSlicer developers can read them to learn how it works.
[First prints on a new model](printer-models.md#first-prints-on-a-new-model) says more.

### The Prusa MK3S+

PenguinSlicer reaches a Prusa MK3S+ through [PrusaLink](glossary.md#prusalink), version 0.7 or later,
which on this printer runs on a Raspberry Pi attached to it. Nothing has to be switched on. To add
the printer you type its IP address and the username and password that open its PrusaLink page in a
browser. [Get the printer ready](set-up-a-printer.md#a-prusa-mk3s) says where to find them. An MK3S
works too, and PenguinSlicer calls it a Prusa MK3S+.

While this printer waits for someone, PrusaLink does not take a stop. Stop the print on the printer's
own screen then.

### The Prusa MK3.5, MK4, MK4S, MINI+, XL, CORE One and CORE One L

These printers have PrusaLink in their own firmware, so they need no Raspberry Pi. The printer's own
screen shows the username and the password under Settings, Network, PrusaLink.
[Get the printer ready](set-up-a-printer.md#a-prusa-with-its-own-prusalink) has the steps.

Four things to know about them:

- A USB drive must be in the printer. The print is stored on it. Without one, PenguinSlicer says "The
  printer could not store the file."
- You choose the model. If the printer says that it is another one, PenguinSlicer shows, for example,
  "The printer says that it is a Prusa MK4." and goes on with the model you chose. To correct it,
  remove the printer and add it again. Older firmware does not say which model it is.
- PrusaLink tells the size of the nozzle and not its flow. PenguinSlicer lists a standard nozzle of
  that size when you add the printer. If an MK4S, CORE One or CORE One L has a
  [High Flow](glossary.md#high-flow) nozzle, add that nozzle to
  [its list](printers-section.md#the-nozzles) and remove the standard one.
- The printer may ask before it prints. It compares the file with its own model, nozzle and filament.
  When something differs, its screen asks whether to print. The print card meanwhile says "Look at the
  printer's screen."

Some models are added under another name: an MK3.5S as MK3.5, an MK3.9 as MK4, an MK3.9S as MK4S, a MINI
as MINI+, and an XL+ as XL. An XL prints with one tool: it asks at its screen which one. PenguinSlicer does
not slice for the INDX versions of the CORE One and CORE One L, the Pro HT90 or the iX.

### What works on a Prusa and what does not

What you can do with every Prusa in the list below:

- Print with PETG, PLA, G-Flex PETG and many more filaments
  ([Filaments on a Prusa](filaments-and-profiles.md#filaments-on-a-prusa)), on any of its nozzles.
- Send a print, follow it with its percentage and time left, and stop it.
- Have it on the same printer connector as Bambu Lab printers, and switch between them on the
  Settings step.
- Download the [sliced file](glossary.md#sliced-file), which for a Prusa ends in `.gcode`, and
  print it from the printer's SD card or USB drive.

What works differently from a Bambu Lab printer:

- Preparing is not shown as a stage of its own, and the print card gives no layer number, because
  PrusaLink does not report them.
- When the printer waits for someone, for example to change filament, the print card says "Look at the
  printer's screen." It cannot say what the printer asks.

What PenguinSlicer does not offer for a Prusa:

- the multi-material unit: a print has one filament;
- pictures from a camera, and answering a warning from the print card;
- finding the printer again when its IP address changes. Type the new one on
  [the printer's screen in the configuration area](printers-section.md#changing-a-prusas-ip-address-username-or-password).

## If a print does not start

If a Bambu Lab printer refuses to start a print, or
PenguinSlicer says that the printer may not take commands from it:

1. On the printer's touchscreen, check that LAN Only Mode is on.
2. On the same page, check that Developer Mode is on.
3. In PenguinSlicer, on the Send step, send the print again.

The print card should now move on from Starting to Preparing, and the printer's touchscreen show the
print.

If both were on and the print still does not start, the printer may be one that takes only signed
commands, which PenguinSlicer cannot send. A printer that says so when it refuses shows "Shop H2S
refused to start the print. It answered that it could not verify where the command came from." In
that case download the sliced file and print it another way.

If a Prusa refuses, look at its own screen and at its PrusaLink page. PrusaLink takes a print only
while the printer is free.

## Which models PenguinSlicer sends to

- Bambu Lab H2S: slicing and sending
- Bambu Lab X1 Carbon: slicing and sending
- Bambu Lab X1: slicing and sending
- Bambu Lab X1E: slicing and sending
- Bambu Lab P1P: slicing and sending
- Bambu Lab P1S: slicing and sending
- Bambu Lab A1: slicing and sending
- Bambu Lab A1 mini: slicing and sending
- Bambu Lab P2S: slicing and download only
- Prusa MK3S+: slicing and sending
- Prusa MK3.5: slicing and sending
- Prusa MK4: slicing and sending
- Prusa MK4S: slicing and sending
- Prusa MINI+: slicing and sending
- Prusa XL: slicing and sending
- Prusa CORE One: slicing and sending
- Prusa CORE One L: slicing and sending

PenguinSlicer asks each Bambu Lab printer for its model when the printer connector reaches it. It
also checks the answer against the serial number. A Prusa is the model you chose when you added it. Until the printer has answered, PenguinSlicer does not send to
it, and says "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." When the two
disagree, it says "PenguinSlicer cannot tell which Bambu Lab model Shop H2S is." and does not send
either. The model also decides what you can slice for: the Settings step offers a printer's model
with the nozzles listed for it. [Errors and warnings](errors.md#warnings-in-amber) lists every line
PenguinSlicer shows about a model.

On the X1, P1 and A1 families, a fault the printer reports shows its
[error code](glossary.md#error-code) without Bambu Lab's description of it: "The printer reports
0300-400C and gives no description of it." PenguinSlicer does not yet have those families' tables of
fault descriptions. Search for the error code to read what it means.

## Two-nozzle printers

PenguinSlicer does not slice for or send to a printer with two nozzles yet: the Bambu Lab H2D, H2D
Pro and X2D. They are not offered as printer types, and a printer of one of those models added to
the Printers section says "PenguinSlicer cannot slice for or send to a printer with two nozzles
yet." Nor does PenguinSlicer slice for the Bambu Lab H2C, the A2L, or models newer than those.

## Nozzle sizes and flows

A Bambu Lab nozzle has a size, 0.2, 0.4, 0.6 or 0.8 mm, and a [nozzle flow](glossary.md#nozzle-flow):
standard, or [High Flow](glossary.md#high-flow), which melts plastic faster. The 0.2 mm nozzle comes
in standard only. PenguinSlicer slices for one size and flow at a time, because both change the
result: the line widths and layer heights follow the size, and some filament settings, such as the
nozzle temperature, take a different value on a High Flow nozzle.

For a Prusa, PenguinSlicer slices for these nozzles, in millimetres:

| Model | Standard | High Flow |
|---|---|---|
| MK3S+, MK3.5, MK4, MINI+ | 0.25, 0.4, 0.6, 0.8 | none |
| MK4S, CORE One | 0.25, 0.3, 0.4, 0.5, 0.6, 0.8 | 0.4, 0.5, 0.6, 0.8 |
| CORE One L | 0.4, 0.5, 0.6, 0.8 | 0.4, 0.5, 0.6, 0.8 |
| XL, with one tool | 0.25, 0.3, 0.4, 0.5, 0.6, 0.8 | none |

If an MK3.5 or MINI+ has a High Flow nozzle, choose standard. It prints more slowly than the nozzle could,
because Orca Slicer has no printer profile for that nozzle.

- In the configuration area, each printer lists the nozzles you
  have for it, up to 8. See [Printers, printer connectors and nozzles](printers-section.md#the-nozzles).
- On the Settings step, you choose the printer and one of its listed nozzles. See
  [The Settings step](settings-step.md).
- Before a send, PenguinSlicer checks that the printer reports the nozzle the parts were sliced for.
  A nozzle PenguinSlicer chose for you follows the printer's report, and the parts are sliced again
  for it. A nozzle you picked yourself stays: if the printer reports another one, the Send step
  holds the send and says which nozzle to fit. When a
  printer reports only the size, PenguinSlicer checks the size and the Send step asks you to check
  the flow yourself. See [The Send step](send-step.md#the-nozzle).

PenguinSlicer slices only for printer types and nozzles Orca Slicer ships profiles for.
It does not offer a nozzle a model has no profile for, and a printer with such a nozzle fitted shows,
for example, "PenguinSlicer does not slice for a Bambu Lab A1 mini with a 0.2 mm High Flow nozzle
yet."

### The H2S's 0.8 mm nozzle

Every profile of the [built-in default](glossary.md#built-in-default), the configuration
PenguinSlicer ships, fails at the Preview step on a Bambu Lab H2S with a 0.8 mm nozzle. Orca Slicer
refuses their supports on that nozzle, and every built-in profile has supports on. On that nozzle,
set the **Supports** menu on the Settings step to Off: the same profiles then slice. See
[The H2S's 0.8 mm nozzle](settings-step.md#the-h2ss-08-mm-nozzle) and
[The built-in profiles](built-in-profiles.md#where-the-profiles-do-not-slice).

## First prints on a new model

For the X1, P1 and A1 families and every Prusa, a line in the configuration area says "Watch the
printer's own screen during the first prints." That is the screen on the printer itself. During the
first prints on such a model:

- Trust the printer's own screen over what PenguinSlicer shows, on the
  [printer-status icon](glossary.md#printer-status-icon) and in the
  [printer details](glossary.md#printer-details).
- If PenguinSlicer says that the printer did not show the print as started, look at the printer
  to see whether it started. PenguinSlicer never sends a print a second time by itself.
- On a Bambu Lab printer, a fault may show only as an error code, as above. Search for the error code to read what it means.

If what you see is wrong, [report it](when-something-goes-wrong.md#reporting-a-problem).
