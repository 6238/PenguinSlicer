# Words PenguinSlicer uses

PenguinSlicer uses a few words of its own, and a few ordinary words in a narrow sense. Each
section below defines one of them in a sentence or two, says where you meet it, and links to the
page that covers it in full. Each definition stands on its own, so you can land on any one of them
from a link; a word defined further down the page is linked where it is used.

## access code

The access code is a short code that a Bambu Lab printer shows on its own screen, under its LAN
settings, and asks for before it takes commands over its network. You type it once when you add
the printer; the [printer connector](glossary.md#printer-connector) keeps it on its own computer,
and PenguinSlicer's server never stores it. See
[Printers, printer connectors and nozzles](printers-section.md#a-printers-screen).

## advanced settings

Advanced settings is the view that lists every slicer setting you can change for the parts you
are printing, opened with the Advanced settings button on the Settings step. A
[profile](glossary.md#profile) in the [configuration area](glossary.md#configuration-area) has its
own advanced settings too. See
[Advanced settings, and every setting you can change](advanced-settings.md).

## built-in default

The built-in default is the [configuration](glossary.md#configuration) PenguinSlicer ships: its
filaments and their profiles, which every [Onshape group](glossary.md#onshape-group) starts from.
An Onshape group's own changes sit on top of it, and PenguinSlicer can update it without undoing
them. See [The built-in profiles](built-in-profiles.md).

## catalog

The catalog is PenguinSlicer's list of the filaments, printer models and nozzles it can slice for,
taken from the filament and printer profiles Orca Slicer ships for Bambu Lab printers. You pick
from it when you add a filament or a printer type for download. See
[Filaments and profiles](filaments-section.md#a-filaments-section).

## configuration

The configuration is what one [Onshape group](glossary.md#onshape-group) shares: its printers, the
printer types it slices for without sending to them, and its filaments with their profiles. Every
user of the Onshape group sees the same configuration and may change it. See
[The configuration area and the History](configuration-area.md).

## configuration area

The configuration area is the view behind the gear on the Config line of the panel's header,
where anyone in an [Onshape group](glossary.md#onshape-group) edits its printers, filaments,
profiles and [History](glossary.md#history). See
[The configuration area and the History](configuration-area.md).

## Developer Mode

Developer Mode is a switch on a Bambu Lab printer's own screen that lets the printer take commands
from programs other than Bambu Lab's on its network. PenguinSlicer needs it on, together with
[LAN Only Mode](glossary.md#lan-only-mode). See
[Printer models and nozzles](printer-models.md#what-penguinslicer-needs).

## filament

A filament, in PenguinSlicer, is one entry of the configuration's list of filaments: a name you
choose, made from one filament of PenguinSlicer's [catalog](glossary.md#catalog), with one or more
[profiles](glossary.md#profile). Two entries can be made from the same catalog filament, for
example two brands of PETG with different settings. See
[Filaments and profiles](filaments-section.md#a-filaments-section).

## filament source

A filament source is where a printer feeds filament from: its external spool, or a slot of an AMS
unit. You choose one under Print from on the Send step, from the sources the printer reports. See
[The Send step and the print card](send-step.md#print-from).

## High Flow

High Flow is a kind of Bambu Lab nozzle made to melt plastic faster than the standard nozzle of
the same size. PenguinSlicer treats the flow as part of the nozzle: some settings take a different
value on a High Flow nozzle, and you tell PenguinSlicer which kind each printer has fitted. See
[Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows).

## History

The History is the section of the [configuration area](glossary.md#configuration-area) that lists
the newest 100 saved changes of the configuration, with who made each and when. From it you can
download the configuration as it was after any of them, or put an earlier one back. See
[The configuration area and the History](configuration-area.md#the-history).

## instance

An instance is one copy of a part placed for printing. A part with a quantity of 4 has four
instances, and each one is placed, turned and checked on its own on the Layout step. See
[The Layout step](layout-step.md).

## LAN Only Mode

LAN Only Mode is a switch on a Bambu Lab printer's own screen that makes the printer work on its
own network only, without Bambu Lab's cloud. PenguinSlicer needs it on, together with Developer
Mode. See [Printer models and nozzles](printer-models.md#what-this-changes-on-the-printer).

## Layers

Layers is a [profile's](glossary.md#profile) choice of Thin, Medium or Thick. It picks which of
Orca Slicer's own print settings the profile starts from on each printer and nozzle, so one profile
works on every printer of the [Onshape group](glossary.md#onshape-group). See
[Filaments and profiles](filaments-section.md#a-profiles-screen).

## model

A model is the kind of Bambu Lab printer a printer is, such as the Bambu Lab H2S or the Bambu Lab
P1S. PenguinSlicer asks the printer for its model, and the model decides whether PenguinSlicer can
send to it. See [Printer models and nozzles](printer-models.md#which-models-penguinslicer-sends-to).

## nozzle flow

The nozzle flow is whether a nozzle is a standard nozzle or a High Flow nozzle. PenguinSlicer
slices for one nozzle size and flow at a time, and checks before a send that the printer has that
nozzle fitted. See [Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows).

## Onshape group

An Onshape group is the Onshape company or classroom whose users share one PenguinSlicer
configuration and its printers. PenguinSlicer reads which Onshape groups you belong to when you
sign in. See [Signing in, signing out and your Onshape group](signing-in.md).

## printer connector

The printer connector is a small program that runs on a computer on the same network as your
printers. It passes each print from PenguinSlicer to the printer and reports back what the printer
is doing, because a Bambu Lab printer in LAN Only Mode takes commands only from its own network.
See [The printer connector](printer-connector.md).

## printer details

The printer details are the box that opens from the
[printer-status icon](glossary.md#printer-status-icon). They show what the printer is doing, how
its last print ended, and, when PenguinSlicer cannot connect to the printer, what to do about it.
See [The printer-status icon and the printer details](printer-status.md#the-printer-details).

## printer type

A printer type is a [model](glossary.md#model) together with a nozzle size and flow, such as a
Bambu Lab H2S with a 0.6 mm High Flow nozzle. PenguinSlicer slices for one printer type at a time,
since the printer's size and the nozzle both change the result. See
[The Settings step](settings-step.md).

## printer-status icon

The printer-status icon is the word at the right end of the PenguinSlicer line at the top of the
panel, such as Free or Printing. It shows the state of the printer the parts are for, and opens the
printer details. See [The printer-status icon and the printer details](printer-status.md).

## profile

A profile is a named set of settings for one filament: what it is for, its Layers, and the
settings it changes from Orca Slicer's own. You choose a profile on the Settings step, and anyone
in the Onshape group can add or change profiles in the configuration area. See
[Filaments and profiles](filaments-section.md#a-profiles-screen).

## serial number

The serial number is the code a Bambu Lab printer shows on its own screen that names that one
printer. PenguinSlicer uses it to check that the printer at an IP address is the right one, and on
its screens shows only the last 4 characters. See
[Printer models and nozzles](printer-models.md#turning-the-two-modes-on).

## slice

To slice is to turn the parts, their layout and the settings into the instructions a printer
follows, layer by layer. PenguinSlicer slices on its own server with Orca Slicer when you reach
the Preview step. See [The Preview step](preview-step.md).

## sliced file

The sliced file is the result of a [slice](glossary.md#slice): the file a Bambu Lab printer prints
from. PenguinSlicer keeps it for two hours after the slice ends, or after its last print ends, so
you can send it or download it. See [Limits and figures](limits.md).

## step

A step is one of the five stages of the wizard, each with its own tab: Parts, Settings, Layout,
Preview and Send. You move between them with the tabs, Back and Next. See
[Getting started](getting-started.md).

## view tips

The view tips are the small question-mark buttons inside the 3D views of the Layout and Preview
steps. Each opens a short box that says how to move the view. They are not the help icon at the
top of the panel. See [The Layout step](layout-step.md#view-tips).
