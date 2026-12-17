# Before other Onshape groups use PenguinSlicer: what is left

Written Tue 2026-12-15, Pacific time, from a reading of the plan, the specs, the review
guides, the build records and the code. An **Onshape group** is the Onshape company or
classroom whose users share one configuration and its printers; this document and the six
specs write the name in full, and the rest of the repository still says "group"
([the backlog entry](penguin-slicer-plan.md#known-future-work) "Renaming "group" to "Onshape
group" everywhere else"). This document lists what
stands between PenguinSlicer as it runs for its first Onshape group and PenguinSlicer used by
other Onshape groups: what holds for every
design, the six designs that hold the four features asked for, what the records leave
open, the testing still owed, and the six specs. It holds the owner's decisions of
Tue 2026-12-15 as the design. It gives no order of work and no time estimates.

The evidence is in five briefs, each item there with its file and heading:
[printer delivery](../orchestration/before-other-teams/printer-brief.md),
[slicing, the wizard and profiles](../orchestration/before-other-teams/slicing-brief.md),
[hosting, Onshape and Onshape groups](../orchestration/before-other-teams/hosting-brief.md),
[the code behind the four features](../orchestration/before-other-teams/code-brief.md) and
[Sentry in the statbotics mirror](../orchestration/before-other-teams/sentry-brief.md).

## Short answer

- **Nothing in the service stops a second Onshape group signing in, and it would get the
  first Onshape group's setup;** whether a person outside the owner's Onshape account can
  approve the Onshape app has never been seen. Anyone with an Onshape account may sign in.
  Every Onshape group gets the built-in default configuration:
  the Bambu Lab H2S with the 0.6 mm High Flow nozzle and three filaments. No screen
  changes it. Every plate is sliced for that nozzle and a send is refused for a nozzle the
  plate was not sliced for, so a printer with any other nozzle is refused every send.
- **What is left is six designs, each its own spec.** Several printers on one printer
  connector, several printer connectors for an Onshape group and a printer connector that only
  pairs are one: a printer is added by typing its serial number, IP address and access code,
  which rest on its printer connector; on the server the last four characters of each
  serial number rest in the state bucket to tell printers apart, and, by the owner's
  decision, the log bucket in R2 is the one place a whole serial number or IP address rests,
  in what the printer connector passes on for calibration runs (the printer's messages and its
  own lines about reaching a printer), never the access code, which it replaces first. Editing
  an Onshape group's configuration is the second, and every user of an Onshape group may,
  since every user of an Onshape group is an administrator and no user has more rights than another. The wider profile catalog
  is the third. Profiles an Onshape group makes for itself, each its Layers in a word (Thin,
  Medium or Thick) and the changes it makes, filament settings among them, are the fourth. Sending to other Bambu Lab models, taken from how Orca talks to
  them, is the fifth. Errors, logs and
  background work recorded in Sentry are the sixth, and part of this work. A clickable
  [mockup](../mockups/before-other-groups/README.md), taken through four rounds of the
  owner's feedback, is the reference for the new screens' look and words; the specs state
  the design it shows, then the build.
- **Other printer models are offered for slicing, and for sending where the model has
  Developer Mode and its reports are understood: the spec keeps the P2S to slicing only, and
  printers with two nozzles are left out for now**
  ([one nozzle of a two-nozzle printer](penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)). The profile catalog gives
  the slicing. The sending is
  built from what Orca's source shows of each model, read for its method and never copied,
  and stays believed for a model until a calibration run on one; people of FRC Team 6238
  have other Bambu Lab printers, so some calibration runs are possible. It is the largest
  unknown: printer delivery has read the H2S only, and some models' firmware needs signed
  commands the printer connector cannot make.
- **The slice service stays on Orca 2.4.2.** Every profile it ships for the Bambu Lab
  single-nozzle models (each of Orca's printer, filament and print profiles) becomes
  available, standard and High Flow, but for the entries the offered list names as not
  offered (below); the catalog is built again when Orca 2.5.x is taken.
- **Until the Onshape app is public,** calls to Onshape count against a yearly allowance
  of 2,500 (257 used on Sun 2026-12-06 08:22 PT); which calls count is not yet known.
- **Much that is built has never met the real printer or real Onshape:** at the printer, a
  printer that cannot be connected to, the last print's ending, most AMS cases, the G-Flex
  PETG and PETG profiles as prints; in Onshape, a second person's account and clicks in
  very complicated assemblies.
- **Nobody is told when the service fails.** There is no monitor, no way for a user to
  reach PenguinSlicer developers, and the regular look for errors had never been
  run before Tue 2026-12-15. The owner's direction of that day is to move errors to
  Sentry.
- **What PenguinSlicer does not offer is named in a file in the repository, the offered
  list,** each entry with its reason; every catalog entry it does not name is offered, and
  each Onshape group's users choose from those. No owner's choice is left in the six specs
  ([The specs](#the-specs)).

## What holds for every design

These hold across the six designs (the owner, Tue 2026-12-15):

- **Uncommon operations stay off the main screen.** Adding and removing printers, editing
  the configuration, choosing which profiles an Onshape group uses, changing the offered list,
  making or editing a profile, and even advanced settings used to change a profile are
  rare. A user slices and sends without thinking about any of them; the Settings step and
  the Send step are where a user says which printer and which nozzle (the owner, Wed
  2026-12-16).
- **All configuration is reached from one button or menu item,** the configuration area.
- **Every user of an Onshape group is an administrator;** no user has more rights than another.
- **Less security-sensitive information on the server:** a printer's serial number, IP
  address and access code rest on its printer connector. The state bucket, the relay's
  records, the history, Sentry and the page hold no whole serial number, IP address or access
  code; the last four characters of the serial number rest in the state bucket and show on
  the page, to tell printers apart (the owner, Wed 2026-12-16). One screen is the exception:
  a printer's own screen in the configuration area fetches its whole serial number, IP
  address and access code from its printer connector as it opens and shows them, keeping
  them nowhere and logging only who asked and when (the owner, Wed 2026-12-16). The log bucket in R2, which
  keeps what the printer connector passes on for calibration runs (the printer's own messages
  whole and the printer connector's lines about reaching a printer), is the one place a whole
  serial number or IP address rests, by the owner's decision (Tue 2026-12-15: everything may
  go to R2, where deletion is under control). The access code never rests there: the printer
  connector replaces it first.
- **LAN Only Mode with Developer Mode is the only way to a printer.**
- **Sentences a user reads** never call the user's work a plate, and never place the printer
  connector's computer by distance: it is on the same network as the printer and reaches it
  there (the owner, Wed 2026-12-16). Making the word check refuse "plate" is the backlog
  entry ["Plate" refused for the user's work](penguin-slicer-plan.md#plate-in-the-users-words).
  They say "Onshape group", never "group" alone, and "PenguinSlicer developers" for the
  people behind the product. They are short: what was seen, then what to do. The page says
  what PenguinSlicer needs and what to do; how a Bambu Lab printer behaves goes on a guide
  page the page links (the owner, Wed 2026-12-16).
- **Orca 2.4.2 stays.**
- **No very large files:** a tree of files, grouped where it helps.

The work proceeds in three rounds. First, a spec for each design, written for a person
acting as product manager, user interface designer and tech lead, with a details document
beside it that holds what the agents who build it need; each passes adversarial review
before the owner reads it. Second, the clickable
[mockup](../mockups/before-other-groups/README.md) of the new screens, which the owner took
through four rounds of feedback on Wed 2026-12-16 and which the specs now follow, the
mockup at its fourth round being the reference for the look of the new screens as
[the print wizard mockup](../mockups/print-wizard/index.html) is for the wizard. Then the
build.

## The six designs

Each list headed "Settled in the spec" below names what that design's spec, listed under
[The specs](#the-specs), decides; none is open. The features asked for are in the first, third and fourth; the second is what the third
and fourth rest on; the fifth and the sixth follow from the owner's decisions of
Tue 2026-12-15.

### Several printers on one printer connector, and a printer connector that only pairs

A printer connector that only pairs is one whose only step at its own computer is
pairing: every printer's serial number, IP address and access code is then entered on the
page. Asked for as two features; they are one design, and the plan already holds three
backlog entries for it:
[More than one printer for a group](penguin-slicer-plan.md#known-future-work),
[One printer connector serving several printers, each added and changed from the page](penguin-slicer-plan.md#known-future-work)
and
[Several printers for a group, some reachable only some of the time](penguin-slicer-plan.md#known-future-work).

An Onshape group may have several printer connectors, and each serves several printers.
Printer connectors are chosen, so each has a name. The case designed for is FRC Team 6238's:
one printer connector at the shop and one or more at the houses of other people of the
Onshape group.
A user adds a printer by typing its serial number, IP address and access code, which a Bambu
Lab printer shows on its own screen, and naming the printer connector it is added to; the
printer connector's search of its own network is not the main way to find a printer. The
three values pass through the relay to that printer connector and rest there. The server
keeps the last four characters of the serial number in the state bucket, and the whole serial
number and IP address, never the access code, only in what the printer connector passes on to
the log bucket for calibration runs: the printer's messages and its own lines about reaching a
printer. Each
printer has its own delivery job, print stop, last ending and error tracking. Printer
configuration sits behind the one button or menu item of the configuration area. A nozzle
is a size and a flow, with no name; PenguinSlicer keeps a list of nozzles for each printer,
starting with the one it reports. A user chooses the printer and the nozzle on the Settings
step, the fitted one preselected, and the Send step waits for a nozzle to be swapped or
slices again for the fitted one (the owner, Wed 2026-12-16); changing printer at the Send
step, when one is busy and another free, keeps the parts, the layout and the profile and
slices the plate again for the new printer. There is no old and new together for the printer
connector: one printer connector exists, and the owner upgrades it when the change ships,
on both sides at once. Every change these designs make to the printer connector, several
printers' and other Bambu Lab models', ships as one printer connector release with one
restart, which
[the several printers spec](../specs/2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release)
owns; Sentry's design changes nothing in the printer connector. All of this is the owner's,
Tue 2026-12-15. A rollback is not designed for: PenguinSlicer is in early development and the
owner is its one real user (the owner, Wed 2026-12-16).

Today an Onshape group has one printer, one printer connector and one paired-printer record; a
second pairing is refused. The printer connector keeps one printer's IP address, serial
number and access code in its settings file, typed at its own computer by its `pair`
command. The paired-printer record holds the printer's serial number, of which this design
keeps only the last four characters in the state bucket; the printer messages kept in R2 for
calibration runs still hold it whole. The relay keeps everything about a printer by Onshape
group and printer connector; the page holds one printer's status,
and a send names no printer. The page can already change the access code and the IP
address of the paired printer, and those values pass through the relay's memory to the
printer connector without being stored on the server: that route is the start of setup on
the web.

Settled in the spec: how printers and printer connectors are named and shown on
the Settings and Send steps and in the printer-status icon; a printer's list of nozzles and
the nozzle chosen; a printer's screen showing its three values; moving a printer connector
to another computer by copying its settings file
([the guide's new section](../specs/2026-12-15-several-printers-design.md#removing-and-moving-a-printer-connector));
and what a user sees when the plate does not fit the printer changed to.

### Editing an Onshape group's configuration

The backlog entry
[Edit screens for the configuration](penguin-slicer-plan.md#known-future-work) is this
design. Every user of an Onshape group may edit the Onshape group's configuration, with a record of who
changed what (the owner, Tue 2026-12-15). This design holds the configuration area, the
one button or menu item that every other design's configuration screens sit behind. The
configuration stores each Onshape group's differences from the built-in default, in files with
conditional writes, so what PenguinSlicer adds to the built-in default reaches every Onshape
group (the owner, Wed 2026-12-16).

Today the configuration is one document for each Onshape group. The route that saves one exists
and refuses the second of two saves made at once; no screen uses it. A document that is
not valid gives the Onshape group the built-in default.

Settled in the spec: choosing the printer, the nozzle and the filaments from what
PenguinSlicer offers ([the list of what is offered](#more-printers-nozzles-and-filaments-from-the-profiles-orca-ships));
what a user sees when another user changed the configuration while a plate was open; and
what a user sees of a configuration that names a profile the catalog has lost.

### More printers, nozzles and filaments, from the profiles Orca ships

Every Bambu Lab profile Orca 2.4.2 ships is available, for standard and High Flow nozzles
alike (the owner, Tue 2026-12-15), but for the entries the offered list names as not offered,
each with its reason, and but for the printers with two nozzles, left out for now (the owner, Wed
2026-12-16). An Onshape group needs about a dozen and searches a much larger set, so
searching the catalog must be efficient; the design looks at how Orca Slicer presents that
choice. A **printer type** is a Bambu Lab model as the page lists it ("Bambu Lab H2S"); parts
are sliced for a printer type and a nozzle. An Onshape group adds filaments, and printer types
for download; **Orca print settings**, Orca's named sets of settings for printing, are picked
by no user anywhere: a profile's Layers takes them for the printer type and nozzle
(the owner, Wed 2026-12-16). The catalog is a tree of files, profiles grouped into one file
where the design finds it helps, with no very large file.

Today the profile catalog holds four of Orca's printer profiles for the H2S (Orca's printer
profile is Orca's description of one model with one nozzle size), each forced to its High Flow
nozzle, 137 filament profiles and 16 sets of Orca print settings. The pinned Orca 2.4.2 ships,
for Bambu Lab, 48 of Orca's printer profiles (12 models, four nozzle sizes each), which make
78 nozzles across the 12 printer types once each has its flow, 198 sets of Orca print settings
and 1,997 filament profiles; without the three models with two nozzles, 57 nozzles across
nine printer types, 150 sets of Orca print settings and 1,467 filament profiles. The script that builds the catalog takes the H2S alone and leaves out
27 filaments that have no High Flow form.

Settled in the spec:

- **The table of settings, growing with the catalog:** the part holding the values of each
  set of Orca print settings is 366 kB today for 16 of them; the wider catalog's stored table is
  calculated at about 175 kB, not yet built. The build plate stays the backlog entry
  [The build plate a slice is for](penguin-slicer-plan.md#known-future-work).
- **The search, and what is offered.** What PenguinSlicer offers to every Onshape group is
  set by the offered list, a file in the repository that names the catalog entries not
  offered, each with its reason; every other entry is offered (the owner, Tue 2026-12-15).
  Changing it is a pull request and a deploy, and it needs no new role and no page. Every
  user of an Onshape group adds filaments and printer types for download from what is
  offered. The spec settles the list's form, the search, and what an Onshape group sees of an
  item its configuration names once it is listed there, no longer offered. Many of Orca's 1,997 Bambu Lab filament
  profiles are one filament repeated for each printer and nozzle.
- **Editing an Onshape group's configuration** is a design of its own, above.
- **Orca 2.4.2.** What follows from staying on the pinned Orca 2.4.2: the models and
  profiles Orca added after 2.4.2 are absent; on a High Flow nozzle five of the sixteen
  H2S Orca print settings slice at the standard nozzle's speeds (an outer wall at 120 mm/s
  where the profile asks 500), as today; and the catalog is built again when Orca 2.5.x is taken
  ([Taking Orca 2.5.x](penguin-slicer-plan.md#known-future-work)), since 2.5 packs the
  Bambu Lab profiles in a file the catalog script cannot read.
- **A configuration that names a profile the catalog has lost.** Nothing notices today; a
  catalog whose entries can be disabled makes that case ordinary.
- **Sending to another model** is a design of its own, below.

### Profiles an Onshape group makes for itself

The backlog entry is
[Profiles made and edited from advanced settings, and advanced settings turned off for some users](penguin-slicer-plan.md#known-future-work).
An Onshape group's profiles hold the changes they make, to filament settings and to the other
settings alike (the owner, Wed 2026-12-16). A profile is a filament's, with its Layers in a
word (Thin, Medium, Thick) and its changes, and serves every printer type and nozzle:
PenguinSlicer takes the Orca print settings for the printer type and nozzle size by the
Layers, applies the changes, and shows which Orca print settings it took, with no per-nozzle
exceptions (the owner, Wed 2026-12-16).

Today advanced settings change 334 settings, none a filament setting, for one plate, kept in
the browser until 12 hours after the plate was last used and cleared when the filament or
the profile changes. A profile in an Onshape group's configuration is a name, three Orca profile
names and a list of replaced settings, so a saved profile fits the configuration as it is. A
filament's own settings (temperature, fan, flow limit) cannot be replaced by a configuration. An **own filament profile** is a filament profile
PenguinSlicer ships, written as an Orca filament profile plus the settings it replaces;
G-Flex PETG is the only one. It is a file in the repository, checked and built into the
profile catalog when a release is made.

Settled in the spec:

- **Filament changes as the Onshape group's data.** A profile holds its changes to filament
  settings beside its other changes, in the Onshape group's configuration, and the slice
  service builds them over the catalog filament when a plate is sliced, where an own filament
  profile is built into a release today; G-Flex PETG becomes such a profile of the built-in
  default, and a profile made on the page can be copied into the built-in default (the owner,
  Wed 2026-12-16). The checks the build makes now (a setting the parent lacks, a value of the
  wrong form) are made when a user saves.
- **Filament settings in the table of settings and in advanced settings,** which hold no
  filament setting today.
- **Profiles free of nozzles:** a profile's Layers and its changes, the Orca print settings
  taken by a table made from the catalog, and a profile's own screen and advanced settings in
  the configuration area.
- **What the printer is told.** A send compares the plate's filament with the printer's
  filament sources by material, and the printer knows a filament by an id from its own
  list; a profile's filament changes need both.
- **Saving:** from advanced settings under a name, a name that is taken, two users saving
  at once (the route that saves a configuration already refuses the second), and a profile
  whose parent the catalog later loses.

Every user of an Onshape group may save, change and remove the Onshape group's profiles. Advanced settings
turned off for some users, the second half of the backlog entry, needs users who are not
administrators and is not part of this work.

### Sending to other Bambu Lab models

A model in the catalog is offered for slicing, and for sending where the model has
Developer Mode, the sending built from what Orca's source shows of how Orca talks to each
model (the owner, Tue 2026-12-15); a model without it cannot be sent to, and is sliced for
only, as the spec settles. The backlog entry is
[Other Bambu Lab models](penguin-slicer-plan.md#known-future-work).

Today printer delivery supports the H2S only. The pair command warns, without refusing,
when it learns from the printer's announcement that the model is another; nothing refuses
a send to another model, and its user would see sends refused because the printer's state
is not understood, or prints reported wrongly. Printer delivery's readings of a printer's
messages are tables, each row marked believed until a calibration run on that model shows
it. The fault tables of seven models and the form of the print stop are already taken from
Orca. People of FRC Team 6238 have other Bambu Lab printers, so some calibration runs on
other models are possible (the owner, Tue 2026-12-15).

Settled in the spec:

- **The tables for each model, from Orca's source:** reports that carry only what changed
  (P1, A1) merged; the idle stage, the storage folders and the print address, the
  loaded-source fields and the AMS kinds, which differ by model. Orca is AGPL and
  PenguinSlicer MIT, so the source is read for its method and its facts and no code is
  copied, as the plan's standing requirement on upstream code says.
- **What a user of a model not yet seen is told,** and how that model's first real messages
  reach the log, so that the first printer of such a model is its calibration run.
- **Signed commands.** Some firmware needs commands signed; the H2S in LAN Only Mode with
  Developer Mode on needs none. Which models can be driven without signing is believed
  from community sources, not seen.

**Orca's own connection is not available to PenguinSlicer.** Orca connects to a printer
through Bambu Lab's networking plugin, a closed program that is not part of Orca's source
and that Orca fetches from Bambu Lab when it runs; it exists for Linux, Windows and macOS
(read on the web, Tue 2026-12-15). Nothing found grants another program its use: Bambu
Lab's firmware announcement of January 2025 said third-party tools would no longer use
the plugin's interface for the operations that need authorisation, a developer's version
of Orca that restored them was withdrawn after Bambu Lab threatened legal action, and the
Software Freedom Conservancy disputes the plugin's standing under the AGPL. The plugin's
own licence text was not found and read. So what Orca's source gives this design is each
model's facts, how its reports are read and where its files go, and the connection stays
the printer connector's own: directly to the printer in LAN Only Mode with Developer Mode
on, the way Bambu Lab left open to other programs, which needs no plugin and no signing.

**What Bambu Lab has closed and left open** (read on the web, Tue 2026-12-15). Since its
firmware of January 2025 a printer in its ordinary state, or in LAN Only Mode alone, lets
another program read its status and refuses that program's commands, which must be signed
by Bambu Lab's own software. Developer Mode, a switch that appears once LAN Only Mode is
on, opens the message channel and the file transfer to other programs, and Bambu Lab's
wiki names it as the route for local integrations. Orca's release notes of February 2026
say the H2D and H2S need both modes for full support; community projects report the same
of the H2C and one print on a P2S. The H2S of FRC Team 6238 printed this way on
Sat 2026-12-05 and Sun 2026-12-13. A printer in Developer Mode cannot connect to Bambu
Lab's cloud, so its owner gives up the telephone app and printing from afar.

Not known: an official list of the models that offer Developer Mode, since the evidence
for each model is from community projects that disagree in places; and whether Bambu Lab
keeps the mode, which a firmware update could change.

### Errors, logs and background work in Sentry

PenguinSlicer's errors move to Sentry so that no error system of PenguinSlicer's own is
maintained, and it is part of this work because keeping track of errors matters most as
other Onshape groups arrive (the owner, Tue 2026-12-15). The backlog entry is
[Errors to Sentry](penguin-slicer-plan.md#known-future-work). It follows the statbotics
mirror, the owner's other hosted project, where Sentry was built and went live on
Tue 2026-12-15; [the brief](../orchestration/before-other-teams/sentry-brief.md) holds
each pattern with its file.

The patterns to take over, each built and seen working on the mirror:

- **One place, on Sentry's free plan.** On the mirror, one Sentry project for the server
  side and one for the pages, the address a project sends to (its DSN) a plain setting; the
  one secret is the token an agent uses to configure and read Sentry. A release is named by
  its commit.
- **Errors by kind.** Every failure has a kind from a fixed list, a title that says what
  happened and to what, so that the mail alone tells, and a subject that is never an
  error's own text. PenguinSlicer's error report already carries a stable code for each
  failure, which is the same idea.
- **A repeating failure is one error, then log lines,** with limits in PenguinSlicer's own
  code on errors from one run, one route in a day and one browser, since the free plan's
  5,000 errors a month have no limit of their own for each sender.
- **Background work writes a line when it starts and when it finishes,** with its figures
  and early warnings (slow, memory high, retrying). A start with no finish shows work
  that was killed. For PenguinSlicer that is every slice job, every delivery job, the
  sweeps and the deploy.
- **The service's own failure check answers for every kind of background work at once,**
  and Sentry mails the owner on a new error. On the mirror one uptime monitor calls that
  check; PenguinSlicer has no such monitor yet, as said below.
- **Sentry failing never fails the work:** a send that is refused, dropped or stuck is
  printed and counted, and a test holds a send that never answers.
- **No test reaches Sentry:** a sender the tests replace, nothing sent without a DSN
  outside production, a fake Sentry for the command that configures it, and one
  calibration run against real Sentry whose answers the fake is made from.
- **Commands an agent runs:** one that configures everything in Sentry and changes only
  what differs, and ones that read the month's use, the recent errors and the recent runs.

The mirror's newer conventions are taken over too: slow API and HTTP requests are
recorded, and the progress of long-running work is kept, slicing first. The parts the
mirror has no counterpart for are decided by the owner (Tue 2026-12-15 and
Wed 2026-12-16):

- **Two senders, one Sentry project, its address kept out of the page and the repository.**
  The front server sends for itself, the relay, the page and the printer connector; the
  page and the printer connector, which runs on a user's own computer, never talk to Sentry.
  The slice service sends for itself, so a slice's failures, Orca's reason and its progress
  reach Sentry from where they happen. Nothing is reported twice.
- **What never goes to Sentry:** the inside of a user's documents (part names, geometry,
  the contents of files), secrets, whole printer serial numbers and IP addresses. Everything
  else an error carries may go, error free text, user names, document names and the last
  four characters of a serial number among it; free text can occasionally quote a part
  name. Everything may still go to R2 for calibration runs, where deletion is under control.

Settled in the spec, because the mirror has no such part:

- **Sentry is for alerts and the log of the service as it runs; the evidence for
  calibration runs stays in R2** (the owner, Tue 2026-12-15). The printer messages, kept
  whole, and the other detail a calibration run reads stay in the log bucket: one printer
  may write 1 GB of them in a day, against Sentry's 5 GB of logs a month. The
  design settles where the line falls for the rest of the log bucket, its reader and its
  reports (errors, slicing, the panel, sends). Keeping fewer printer messages as each
  printer's behaviour becomes known is the backlog entry
  [Keeping fewer printer messages](penguin-slicer-plan.md#known-future-work).
- **How the never list is held.** The mirror sends request paths and query strings
  because its addresses hold nothing personal. PenguinSlicer's lines hold part names and
  printer serial numbers, so each sender copies only the fields of a fixed list.
- **Fitting the shared allowance.** PenguinSlicer uses the owner's one Sentry
  organisation, which the mirror uses too (the owner, Tue 2026-12-15): Sentry's free plan
  gives one organisation, and the organisation is a setting, so a move to another later
  is a change of that setting. The 5,000 errors a month are shared, and the design keeps
  PenguinSlicer well inside them. The mirror has used fewer than 10. The week of the
  first regular look for errors held 103 errors in PenguinSlicer's log, 99 of them from
  automated clients that were not signed in, which must not be sent as errors.
- **No uptime monitor for PenguinSlicer yet.** The mirror uses the organisation's one
  uptime monitor and its one scheduled-work monitor. PenguinSlicer builds its failure
  check and is called by no monitor for now (the owner, Tue 2026-12-15); one monitor that
  calls both services' checks is the backlog entry
  [One uptime monitor for PenguinSlicer and the statbotics mirror](penguin-slicer-plan.md#known-future-work).
  Until then a failure reaches the owner as a Sentry error's mail, and a service that is
  down sends none.
- **The regular look for errors,** which reads the log's reports today and would read
  Sentry.

Not known: what Sentry does once the month's 5,000 errors are spent, which the mirror has
not seen; and whether Railway lets the Sentry library's background sending run after a
request is answered, which the mirror's host does not.

## What the records leave open

Each line says what an Onshape group other than the first meets today.

### Signing in, Onshape groups and the Onshape app

- **The Onshape app outside the owner's account: never seen.** No record shows a second
  person's Onshape account approving it, or says whether another company must subscribe to
  see the panel.
- **The yearly allowance of 2,500 calls** holds until the app is public. A sign-in spends
  2 calls and a first click in an element 4 or 5. Publishing asks for five active testers
  and a developer agreement; Onshape's API agreement has never been read.
- **Every user of an Onshape group is an administrator,** and stays one in this work
  ([What holds for every design](#what-holds-for-every-design)): any of them may edit the
  configuration, unpair the printer, change its access code or send a print with nobody
  at the printer. Limits inside an Onshape group are the backlog entry [Permissions inside a group](penguin-slicer-plan.md#known-future-work).
- **A user removed from an Onshape company keeps the Onshape group until that user next signs
  in:** the service reads a user's companies and classrooms at sign-in, and reads them
  daily only once the app is public.
- **Chrome only.** Safari is refused with a page; whether Edge was ever tested is recorded
  both ways.

### Printers that are not the first Onshape group's H2S

- **Any nozzle but the 0.6 mm High Flow is refused every send,** because no plate can be
  sliced for another; slicing for a nozzle chosen from the printer's own list, the fitted one
  first, is the change
  ([Nozzle options, and a test with each of the owner's nozzles](penguin-slicer-plan.md#known-future-work)).
- **The printer must be in LAN Only Mode with Developer Mode on,** which costs its owner
  Bambu Lab's cloud and telephone app. That the H2S refuses a start otherwise is read from
  Bambu Lab's and Orca's notes, not shown at the printer; what other models need is known
  only from community projects
  ([Sending to other Bambu Lab models](#sending-to-other-bambu-lab-models)).
- **Other models** are not supported today, and everything known of them is believed;
  sending to them is [one of the six designs](#sending-to-other-bambu-lab-models). A
  printer of another model at the home of someone of FRC Team 6238, or a printer at another Onshape group, is the chance at a
  calibration run.
- **The printer connector on another person's computer**
  ([The guide page for the printer connector, tried on each system](penguin-slicer-plan.md#known-future-work),
  [A connector that installs itself to start at boot](penguin-slicer-plan.md#known-future-work)):
  the guide's commands on Windows, the starts at sign-in and the macOS network permission
  are untried; nothing stops two copies running at once; it does not start at boot.
- **One filament in a sliced file, one build plate (Textured PEI), no check that the plate
  is clear, no label of an Onshape group's own for a spool**
  ([The build plate a slice is for](penguin-slicer-plan.md#known-future-work),
  [Whether the plate is clear when a print starts](penguin-slicer-plan.md#known-future-work),
  [A group's own label for a filament source](penguin-slicer-plan.md#known-future-work)).

### Security and what is kept

- **The slice service has no sign-in** and shares Railway's private network with four
  services that are not PenguinSlicer's. The hosting design recommends a shared secret
  between the front server and the slice service before users outside FRC Team 6238.
- **Configurations and paired-printer records have no second copy.**
- **The log keeps users' names, part names and printer serial numbers for 90 days,** and
  whole answers from Onshape with document and company names; removing one user's lines is
  not designed. The plan says the Onshape answers are cut back at the latest when the app
  is made public
  ([Cutting back what the log keeps of Onshape's answers](penguin-slicer-plan.md#known-future-work)).
- **Terms never examined:** Onshape's API agreement on storing exported geometry, what
  the AGPL asks of a service that runs Orca for others, and Bambu Lab's terms.

### Capacity

- **One slice at a time and four waiting, for every Onshape group together;** one user can hold
  all five places. The backlog entry
  [A pool of slice service processes, sized by how busy slicing is](penguin-slicer-plan.md#known-future-work)
  takes its figures from the log's report of slicing.
- **No plate between 2,600 MB and the 6,000 MB memory ceiling has been sliced at Railway.**
- **About fifty idle printer connectors** fit the front server's threads before the held
  wait needs an asynchronous server
  ([An asynchronous server for the held wait](penguin-slicer-plan.md#known-future-work)).

### Errors and running the service

- **No monitor and no alert.** The owner learns that the service is down from a user.
  The design for Sentry brings the alert, a mail on a new error; a monitor that notices
  the service is down waits for a backlog entry named there.
- **A user has no way to reach PenguinSlicer developers:** the product's sentence
  for a failure of the service calls them "the PenguinSlicer team" and gives no address. The
  editing spec rewords it to name "PenguinSlicer developers"; the address waits.
- **Nothing starts a deploy;** it waits for the owner's talk with the co-lead who owns the
  Railway project ([What starts a deploy](penguin-slicer-plan.md#known-future-work)).
- **The regular look for errors** was first run on Tue 2026-12-15 and found no fault of
  the service in the seven days before it, though the week says nothing yet about
  capacity ([its ledger](../error-looks.md)).
- **Errors, logs and background work go to Sentry** as part of this work:
  [its design](#errors-logs-and-background-work-in-sentry), with the backlog entry
  [The regular look for errors, run by itself](penguin-slicer-plan.md#known-future-work)
  after it.

## Testing still owed

- **At the H2S** ([the session's checklist](../guides/session-at-the-h2s.md)): a print
  that fails by itself; a stop from the page while the printer prepares or waits; every
  AMS case but a print from the first slot; every case of a printer that cannot be
  connected to and of the last print's ending, both built against fakes only; a send
  refused for the nozzle; a start refused with Developer Mode off; the first prints of
  G-Flex PETG and of the four PETG profiles.
- **In real Onshape:** a second person's account; clicks in very complicated assemblies;
  the fixes after the second use; which calls count against the allowance
  ([A test routine for clicks in very complicated assemblies](penguin-slicer-plan.md#known-future-work),
  [The fixes after the second use, seen in real Onshape](penguin-slicer-plan.md#known-future-work),
  [Which calls Onshape counts against the yearly allowance](penguin-slicer-plan.md#known-future-work)).
- **Old and new together:** the tests that run the previous release's page and slice
  service against the new front server were to start "with the second release". Releases
  have followed one another since Sat 2026-12-05 and the tests are not built. Every design
  above changes a shape that an older page still speaks; the printer connector is upgraded
  on both sides at once
  ([Several printers](#several-printers-on-one-printer-connector-and-a-printer-connector-that-only-pairs)).
- **Two faults recorded and never closed:** a page refreshed during a print once sent an
  empty plate and did not return to the print card; the first printer status after a
  delivery job's deadline names the ended job as current.
- **Measurements never made:** Chrome on a Mac, the 3D views with a graphics card, the
  front server's memory at its stated load, a real month's bill.
- **Pictures:** two of the commands that draw the wizard's screens beside the mockup's fail
  before they finish, so those screens have no current pictures; the cause is not found.

## Documents that disagree with what happened

The plan's phase 4 text, the architecture and the component table in `CLAUDE.md` say the
panel is "not yet used in real Onshape"; the plan's "Where things stand" and the panel's
setup guide record its first use on Sun 2026-12-06. Printer delivery's guide and the
pairing guide say the printer connector never ran on Windows and nothing is hosted; the
record of Sat 2026-12-05 shows a Windows printer connector printing through the hosted
service. The slice service's guide says the hosted figures are still to be measured. These
are corrected with the first spec's pull request.

## The specs

One spec for each of the six designs, in `docs/specs/`, each with a details document beside
it, and each written, reviewed and approved alone; their changes to the printer connector
are released together, as the several printers spec says. No owner's choice is left in the
six. Each entry says what to read before it; a reader new to the set starts with editing,
which defines the configuration area and the terms the others share:

- [Editing an Onshape group's configuration](../specs/2026-12-15-editing-a-groups-configuration-design.md):
  the configuration area, its edit screens open to every user of an Onshape group, saving, the
  configuration stored as differences from the built-in default, and the record of who
  changed what with Put back. Rests on no other spec.
- [Several printers](../specs/2026-12-15-several-printers-design.md): printer connectors
  named and several for an Onshape group, printers added, changed and chosen on the page, each
  with its own delivery job, print stop and last ending. Read editing first.
- [The wider profile catalog](../specs/2026-12-15-wider-profile-catalog-design.md): every
  Bambu Lab profile of Orca 2.4.2, the offered list, the search, and a configuration that
  names a profile the catalog has lost. Read editing and several printers first.
- [Profiles an Onshape group makes for itself](../specs/2026-12-15-group-profiles-design.md):
  profiles holding their Layers and their changes, saved from advanced settings, G-Flex PETG as
  such a profile of the built-in default, and a profile copied into the built-in default. Read
  the catalog first.
- [Sending to other Bambu Lab models](../specs/2026-12-15-other-bambu-models-design.md):
  each model's tables from Orca's source, and the calibration run a first printer of a
  model becomes. Read several printers first.
- [Errors, logs and background work in Sentry](../specs/2026-12-15-sentry-design.md): the
  alert the service lacks, what is withheld and what stays in R2; the monitor that notices
  the service is down waits
  ([One uptime monitor for PenguinSlicer and the statbotics mirror](penguin-slicer-plan.md#known-future-work)).
  Built; rests on no other spec.

The six specs are these backlog entries: the three entries on several printers, "Edit
screens for the configuration", "Nozzle options, and a test with each of the owner's
nozzles" as far as slicing for a nozzle chosen from the printer's list, the first half of "Profiles made and
edited from advanced settings, and advanced settings turned off for some users", "Other
Bambu Lab models" and "Errors to Sentry". Every other backlog entry linked above is
outside the specs, as work of its own, among them
[The build plate a slice is for](penguin-slicer-plan.md#known-future-work) and
[Making the Onshape app public](penguin-slicer-plan.md#known-future-work). Outside the
specs too are the following, which have no backlog entry yet:

- **A first use of the Onshape app by a person outside the owner's Onshape account.**
- **A user removed from an Onshape company:** whether the service reads a user's
  companies and classrooms more often than at sign-in before the app is public.
- **A start with Developer Mode off at the H2S:** tried at the printer, since that the H2S
  refuses such a start is believed, not shown.
- **The shared secret between the front server and the slice service:** the hosting
  design's recommendation, built before users outside FRC Team 6238.
- **A second copy of the state:** configurations and paired-printer records copied
  somewhere a loss of the state bucket does not reach.
- **The tests of old and new together:** the previous release's page and slice service run
  against the new front server.
- **The session at the H2S:** the cases its checklist lists.
- **A way for a user to reach PenguinSlicer developers:** an address in the
  product's sentence for a failure of the service.
- **Removing one user's lines from the log:** a design for taking out one user's names
  from 90 days of log.
- **The terms never examined:** a reading of Onshape's API agreement, the AGPL and Bambu
  Lab's terms against what the service does.
- **A plate near the memory ceiling:** a plate between 2,600 MB and 6,000 MB sliced at
  Railway.
- **One user holding every place in the slice queue:** a limit on one user's slice jobs,
  which needs design.
- **More than one filament in a sliced file:** a design of its own.
- **Browsers other than Chrome:** what Edge and Safari need, tried in each.
- **The two faults never closed:** each reproduced and fixed.
- **The measurements never made:** Chrome on a Mac, the 3D views with a graphics card,
  the front server's memory at its stated load, a real month's bill.
- **The two broken picture commands:** their cause found and the pictures drawn.
- **The documents that disagree with what happened:** corrected with the first spec's
  pull request.
