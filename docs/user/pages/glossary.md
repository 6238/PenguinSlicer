# Words PenguinSlicer uses

PenguinSlicer has some words of its own, and uses a few ordinary words in one narrow sense. Each
entry below gives one meaning, says where you meet the thing, and links to the page that covers it.
Every entry makes sense on its own; a word with its own entry is linked where another entry uses it.

## access code

The access code is the short code a Bambu Lab printer shows on its touchscreen, under its LAN
settings, and asks for before it takes commands over its network. You type it once when you add the
printer in PenguinSlicer. The [printer connector](glossary.md#printer-connector) keeps it on its own
computer; PenguinSlicer's server never stores it. See
[Printers, printer connectors and nozzles](printers-section.md#a-printers-screen).

## advanced settings

Advanced settings is the view that lists every slicer setting you can change for the parts you are
printing. You open it with the **Advanced settings** button on the Settings step. Each
[profile](glossary.md#profile) in the [configuration area](glossary.md#configuration-area) has an
advanced settings view of its own, where its changes are stored. See
[Advanced settings, and every setting you can change](advanced-settings.md).

## badge

The badge is a small mark on the [printer-status icon](glossary.md#printer-status-icon) that tells
you a print has ended and you have not looked at how. It shows for up to 12 hours after the print
ended and goes once you have seen the ending. See
[The printer-status icon and the printer details](printer-status.md#the-badge).

## built-in default

The built-in default is the configuration PenguinSlicer ships: its filaments and their profiles,
which every [configuration](glossary.md#configuration) starts from. Its profiles are the built-in
profiles, such as PETG · Structural. The changes people save are kept apart from it, so
PenguinSlicer can update the built-in default without undoing them. See
[The built-in profiles](built-in-profiles.md).

## catalog

The catalog is PenguinSlicer's list of the filaments it can slice with and the
[printer types](glossary.md#printer-type) and nozzles it can slice for, taken from the profiles
Orca Slicer ships for Bambu Lab and Prusa printers. You pick from it when you add a filament or a printer type
for download. See [Filaments and profiles](filaments-section.md#a-filaments-section).

## Claude connection

A Claude connection is the link between your account at Claude, Anthropic's AI assistant, and
PenguinSlicer. With it Claude can print on your printers when you ask it to. You make one with a
[connection code](glossary.md#connection-code), and see and end yours on the Claude screen of the
[configuration area](glossary.md#configuration-area). See [Print with Claude](claude.md).

## configuration

A configuration is a set of printers, filaments and profiles that the same people use, with the
printer connectors that reach those printers and the printer types sliced for without sending. Each
[Onshape group](glossary.md#onshape-group) has one, which everyone in it uses and may change. Each
person also has one of their own, [Only me](glossary.md#only-me). The printer you choose decides which
one your parts use. See [The configuration area and the History](configuration-area.md).

## configuration area

The configuration area is the view where you edit the printers, filaments and profiles of a
[configuration](glossary.md#configuration) and see its [History](glossary.md#history). You open it with the gear
at the top of the panel, and choose which of your configurations it shows in the bar at its top. See
[The configuration area and the History](configuration-area.md).

## connection code

A connection code is the code PenguinSlicer shows for connecting Claude. You give it to Claude in a chat.
It is good for 15 minutes and for one [Claude connection](glossary.md#claude-connection). It is not the
[pairing code](glossary.md#pairing-code), which a printer connector shows. See
[Print with Claude](claude.md#connect-claude).

## connection check

The connection check is a test the [printer connector](glossary.md#printer-connector) runs in its
window for a Bambu Lab printer when you type its `status` command. It tries six steps in turn, from reaching the
printer on the network to logging in with the access code, and says the first one that fails. See
[The printer connector](printer-connector.md#the-connection-check).

## Developer Mode

Developer Mode is a switch on a Bambu Lab printer's touchscreen that lets the printer take commands
from programs on its network other than Bambu Lab's. PenguinSlicer needs it on, together with
[LAN Only Mode](glossary.md#lan-only-mode). See
[Printer models and nozzles](printer-models.md#what-penguinslicer-needs).

## error code

An error code is the number a Bambu Lab printer gives for a fault, such as 0500-8061. PenguinSlicer
shows it after the printer's own description of the fault, or alone when it has no description. It
is not the same thing as an [access code](glossary.md#access-code) or a
[pairing code](glossary.md#pairing-code). See [Errors and warnings](errors.md#how-a-print-ended).

## filament

A filament, in PenguinSlicer, is one entry in a [configuration's](glossary.md#configuration) list of filaments: a name
someone chose for it, made from one filament of PenguinSlicer's [catalog](glossary.md#catalog), with
one or more [profiles](glossary.md#profile). Two entries can be made from the same catalog filament,
for example for two brands of PETG that need different settings. See
[Filaments and profiles](filaments-section.md#a-filaments-section).

## filament source

A filament source is where a Bambu Lab printer feeds filament from: its external spool, or one slot of
an AMS unit. You choose one under **Print from** on the Send step, from the sources the printer reports. See
[The Send step and the print card](send-step.md#print-from).

## For download

For download is the list, in the configuration area's Printers section, of the
[printer types](glossary.md#printer-type) you can slice for without a printer
PenguinSlicer sends to, such as a Bambu Lab P2S. Parts sliced for one of them can only be downloaded
and printed another way. See [Printers, printer connectors and nozzles](printers-section.md#for-download).

## High Flow

High Flow is a kind of nozzle that melts plastic faster than the standard nozzle of the
same size. Bambu Lab and Prusa make them, for some of their models. Some settings take a different value on a High Flow nozzle, so PenguinSlicer counts the
kind of nozzle as part of what it slices for. See
[Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows).

## History

The History is the section of the [configuration area](glossary.md#configuration-area) that lists the
newest 100 saved changes of the configuration it shows, with who made each one and when. From it you can
download the configuration as it was after any of them, or put an earlier one back. See
[The configuration area and the History](configuration-area.md#the-history).

## instance

An instance is one copy of a part that PenguinSlicer places for printing: a part with a quantity of 4
has four instances, each placed and checked on its own on the Layout step. It is not the same thing
as an instance in an Onshape assembly. See [The Layout step](layout-step.md).

## LAN Only Mode

LAN Only Mode is a switch on a Bambu Lab printer's touchscreen that makes the printer work on its own
network only, without Bambu Lab's cloud. PenguinSlicer needs it on, together with
[Developer Mode](glossary.md#developer-mode). See
[Printer models and nozzles](printer-models.md#what-this-changes-on-the-printer).

## LAN Only Liveview

LAN Only Liveview is a switch on a Bambu Lab printer's touchscreen that lets programs on the printer's
own network see its camera. PenguinSlicer needs it on to show the camera, and prints without it. See
[The printer-status icon and the printer details](printer-status.md#the-camera).

## last-print card

The last-print card is the card on your Send step that says how your last print ended, such as Print
finished or Print failed, with when it ended. It replaces the [print card](glossary.md#print-card)
once the print is over. See [The Send step and the print card](send-step.md#the-print-card).

## Layers

Layers is a [profile's](glossary.md#profile) choice of Thin, Medium or Thick. It picks which of Orca
Slicer's own print settings the profile starts from on each printer and nozzle. Thin gives the
truest outlines and takes longest; Thick is the quickest and roughest; Medium is the usual choice.
See [Filaments and profiles](filaments-section.md#a-profiles-screen).

## line under the step tabs

The line under the step tabs is the single line below the row of step tabs. It says why a step will
not let you move on yet, such as Parts first: and the reason, and, while PenguinSlicer's server is
slow or cannot be reached, that the page is trying again. See
[When something goes wrong](when-something-goes-wrong.md#the-line-under-the-step-tabs).

## model

A model, in PenguinSlicer, is the kind of printer a printer is, such as a Bambu Lab H2S or a Prusa MK4S. PenguinSlicer asks a Bambu Lab printer for its model, and you choose a Prusa's when you add it. The model decides whether
PenguinSlicer sends to it. See [Printer models and nozzles](printer-models.md#which-models-penguinslicer-sends-to).

## Not connected

Not connected is what the [printer-status icon](glossary.md#printer-status-icon) says when
PenguinSlicer cannot reach a printer, whether the printer connector is offline or the printer does
not answer it. The [printer details](glossary.md#printer-details) then say which and what to do. See
[Errors and warnings](errors.md#not-connected).

## notification

A notification is a short message at the top of a step about something that just happened, such as
a part that could not be added, with a button to close it. It takes the colours every message
takes, but even a red one does not hold you on the step. It goes when you leave the step. See
[When something goes wrong](when-something-goes-wrong.md#notifications).

## nozzle flow

The nozzle flow is whether a nozzle is a standard one or a [High Flow](glossary.md#high-flow) one.
PenguinSlicer slices for one nozzle size and flow at a time, and before a send it checks that the
printer has that nozzle fitted. See [Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows).

## Only me

Only me is the [configuration](glossary.md#configuration) that is yours alone. Nobody else sees its printers, filaments
and profiles or can send to its printers. Everyone has one, whether or not they belong to an
[Onshape group](glossary.md#onshape-group). Add a printer of your own there. See
[The configuration area and the History](configuration-area.md#the-configuration-shown).

## Onshape group

An Onshape group is an Onshape company or classroom. Its users share one
[configuration](glossary.md#configuration) and its printers. You can belong to several, or to none.
See [Signing in, signing out and your Onshape group](signing-in.md#your-configurations-and-their-printers).

## pairing code

A pairing code is the eight-character code, shown as four characters, a hyphen and four more, that a
[printer connector](glossary.md#printer-connector) shows in its window until it is paired. You type
it into PenguinSlicer under **Add a printer connector**. Each code is good for 15 minutes. See
[Printers, printer connectors and nozzles](printers-section.md#add-a-printer-connector).

## panel

The panel is PenguinSlicer itself: the column with the steps, the header and everything under it.
It looks the same in Onshape's right panel and in a Chrome tab. See
[Getting started](getting-started.md).

## plate

The plate is the printer's build plate, the surface it prints on, which you choose on the
[Settings step](settings-step.md#build-plate). Some of PenguinSlicer's messages
also say plate for the parts you are printing together, as in "This plate's slice has expired.";
everywhere else these pages say the parts. See [The Layout step](layout-step.md).

## print card

The print card is the card on the Send step that follows a print on the chosen printer: Sending,
Starting, Preparing, Printing and Done, with the layer and the time left. Everyone who can
use the printer sees it there, with the name of whoever sent the print. See
[The Send step and the print card](send-step.md#the-print-card).

## printer connector

The printer connector is a small program that runs on a computer on the same network as your
printers. It passes each print from PenguinSlicer to the printer and reports back what the printer is
doing. It exists because your printers take commands only from their own network, and PenguinSlicer
runs on the internet. See [The printer connector](printer-connector.md).

## printer details

The printer details are the box that opens from the
[printer-status icon](glossary.md#printer-status-icon). They show what each printer is doing, how its
last print ended, and, when PenguinSlicer cannot connect to it, what to do. See
[The printer-status icon and the printer details](printer-status.md#the-printer-details).

## printer type

A printer type is a printer model as PenguinSlicer slices for it, such as the Bambu Lab X1 Carbon: its
build volume and the Orca Slicer profiles for its nozzles. PenguinSlicer offers 17: nine from Bambu Lab
and eight from Prusa.
Every printer you add is of one printer type, and parts are sliced for a printer type and one of its
nozzles. Under [For download](glossary.md#for-download) you can list a printer type with no printer
behind it, to slice for a printer PenguinSlicer does not send to. See
[The Settings step](settings-step.md).

## printer-status icon

The printer-status icon is at the right end of the PenguinSlicer line at the top of the panel: a
printer, a coloured dot and a word, such as Free or Printing. It shows the state of your
printer, or with several printers how many are free, and opens the
[printer details](glossary.md#printer-details). See
[The printer-status icon and the printer details](printer-status.md).

## printer's touchscreen

The printer's touchscreen is the screen on a Bambu Lab printer itself, where you turn on LAN Only Mode
and Developer Mode and read the access code, IP address and serial number. A Prusa has a screen
too, which these pages call the printer's own screen. It is not the printer's
screen in the configuration area, which is PenguinSlicer's page for that printer. See
[Printer models and nozzles](printer-models.md#turning-the-two-modes-on).

## profile

A profile is a named set of settings for one filament: what it is for, its
[Layers](glossary.md#layers), and the settings it changes from Orca Slicer's own. You choose one on the
Settings step, and anyone who uses the configuration can add or change its profiles in the configuration area.
See [Filaments and profiles](filaments-section.md#a-profiles-screen).

## PrusaLink

PrusaLink is Prusa's own program for printing over the network. On a Prusa MK3S+ it runs on a Raspberry
Pi, a small computer attached to the printer. The other Prusa models PenguinSlicer sends to have it inside them. It
shows a page you open in a browser with a username and a password. PenguinSlicer sends prints to a Prusa through it. See
[Set up a printer](set-up-a-printer.md#a-prusa-mk3s).

## Put back

Put back is the button in the [History](glossary.md#history) that makes the configuration what it
was after an earlier save. It undoes later saves without erasing them, so they can be put back in
turn. See [The configuration area and the History](configuration-area.md#put-back).

## serial number

The serial number is the code that names one printer. A Bambu Lab printer shows it on its touchscreen,
and you type it when you add the printer. For a Prusa the printer connector reads it from PrusaLink.
PenguinSlicer uses it to check that the printer at an IP address is the right one, and on its screens
shows only the last 4 characters. See
[Printer models and nozzles](printer-models.md#turning-the-two-modes-on).

## slice

A slice, in PenguinSlicer, is one run of Orca Slicer on PenguinSlicer's server for the parts, layout
and settings you have, started on the Preview step. Its result is a
[sliced file](glossary.md#sliced-file). See [The Preview step](preview-step.md).

## slicer

The slicer, in PenguinSlicer's messages, is Orca Slicer running on PenguinSlicer's server, shared by
everyone who uses PenguinSlicer. When it is busy or restarting, your slice waits. See
[The Preview step](preview-step.md#waiting-for-the-slicer).

## sliced file

The sliced file is the result of a [slice](glossary.md#slice): the file a printer prints from. For a
Prusa you download it as a `.gcode` file. PenguinSlicer keeps it for two hours after the slice ends or after its last print ends,
whichever is later, so you can send it or download it. See [Limits and figures](limits.md).

## slicing card

The slicing card is the card on the Preview step that shows a slice as it runs: its stage, the time
it has taken and, while it waits, how many slices are ahead of yours. See
[The Preview step](preview-step.md#submitting-and-the-slicing-card).

## step

A step is one of PenguinSlicer's five stages, each with its own tab: Parts, Settings, Layout,
Preview and Send. See [Getting started](getting-started.md).

## summary

The summary is the three lines at the top of every step: how many parts and instances,
the filament and profile with any changes, and the printer, nozzle and build plate the parts are for. See
[The Settings step](settings-step.md#the-summary).

## view tips

The view tips are the small question-mark buttons of the 3D views on the Layout and Preview steps.
Each opens a short box that says how to move the view. They are not the help icon at the top of the
panel. See [The Layout step](layout-step.md#view-tips).
