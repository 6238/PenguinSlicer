# Sending to other Bambu Lab models: design

The backlog entry is
[Other Bambu Lab models](../plans/penguin-slicer-plan.md#known-future-work), and the
direction is the section "Sending to other Bambu Lab models" of
[Before other Onshape groups use PenguinSlicer](../plans/2026-12-15-before-other-groups.md#sending-to-other-bambu-lab-models).
What the agents who build it need (code-level names, contract changes, tests, fakes, the
family table cell by cell, every source with its date and mark) is in
[the details](2026-12-15-other-bambu-models-design-details.md), which is not needed for approval.

## Terms

- An **Onshape group** is the Onshape company or classroom whose users share one
  configuration and its printers.
- A **model** is a Bambu Lab printer model as Bambu Lab names it (P1S, A1 mini). A **model
  family** is a set of models that report, store and start a print the same way, as far as
  the sources say (the X1 family is the X1 Carbon, X1 and X1E); the **family table** holds one
  row of the facts that differ for each family.
- A fact is **seen** when a calibration run at a printer of that model showed it, and
  **believed** when it rests only on a source (Orca's source, Bambu Lab's posts, a community
  library or page). A **calibration run** compares what a printer really sent, kept whole in
  the log bucket, with PenguinSlicer's tables and the simulated printer's scenarios, and
  corrects them where they differ.
- A model's **standing** says what PenguinSlicer does with it: **seen**, **believed**,
  **slicing only**, **two nozzles**, **outside the profile catalog** or **model not known**.
  Standing belongs to a model, never to its family; a **believed model** is one whose standing
  is believed. A model is **not yet seen** while its standing is anything but seen.
- **Supported**, defined here once for every spec, since this design owns which models
  PenguinSlicer sends to: a printer is supported when its model's standing is seen or believed
  and its model is a **printer type** PenguinSlicer slices for, one for which the profile
  catalog holds and offers at least one nozzle
  ([the catalog's terms](2026-12-15-wider-profile-catalog-design.md#terms)). The nozzle it
  reports never makes a printer unsupported: a printer whose nozzle is not yet known can be
  chosen, with Send off, and counts as not free; a reported (fitted) nozzle the catalog lacks
  is only not offered ([which printer type and nozzle the parts are sliced for](2026-12-15-wider-profile-catalog-design.md#which-printer-type-and-nozzle-the-parts-are-sliced-for)).
  Every other printer is **not supported**: model not known, outside the profile catalog (no
  offered nozzle there for its model), two nozzles, or the P2S. Where such a printer shows is
  [several printers](2026-12-15-several-printers-design.md#the-printer-choice-at-the-send-step)'.
- The **main state** is the one word a printer reports for what it is doing (idle, running,
  finished, failed). The **AMS** is Bambu Lab's unit of four filament slots.
- The **serial prefix** is the first three characters of a serial number, which name the
  model. The **model question** is the printer connector's request, at each connection, for
  the printer's model.

## The problem

Printer delivery has read one printer, FRC Team 6238's H2S. People in its Onshape group own
other Bambu Lab printers, and other Onshape groups will too. Today any Bambu Lab printer can be
paired and sent to: the printer connector warns that only the H2S is supported, and then
nothing refuses. A P1S, by the sources, sends only what changed, and the printer connector's
merge replaces a list whole, so a change to one AMS slot would erase its picture of the rest. A
P1S without a storage card cannot take the file, and its user would see no reason. Nobody
would be told the model is new to PenguinSlicer, or read its first messages.

## What the work does

- **Every model in the profile catalog can be sliced for,** and those within reach can be sent
  to, as the table below says. Printers with two nozzles are left out for now.
- **One reading for every model.** The merge never drops what it holds on a belief, and
  before every start on a printer that reports only changes, the printer connector reads a
  whole, fresh report, so a slot emptied since is never printed from. Rules read each form by
  what the report holds, never by the model's name.
- **What comes from where.** Orca's code is never copied (Orca is AGPL, PenguinSlicer MIT);
  facts are read from Orca's source, Bambu Lab's posts and community sources. Data is taken
  whole by a command at a release and committed: the table of settings from Orca's source,
  the fault tables from Orca's repository and, for the X1, P1 and A1, from Bambu Lab's server
  ([Fault sentences](#fault-sentences)). The printer connector never uses Bambu Lab's closed
  networking plugin, which Orca needs.
- **A believed model can be sent to,** and appears at the Send step like any printer. The
  [first-prints line](#the-first-prints-line), which says PenguinSlicer has not printed on it
  yet, shows when it is added and on the printer's screen, never at the Send step. The first
  printer of a model becomes its calibration run, and the owner is mailed once for each such
  model.
- **The page says what PenguinSlicer needs of a printer, and no more;** how a Bambu Lab
  printer behaves in the mode PenguinSlicer needs is on a guide page the page links.

## Which models, and what each rests on

Orca 2.4.2 ships profiles for twelve Bambu Lab models. The profile catalog reaches nine of
them; the H2D, H2D Pro and X2D, which have two nozzles, are left out of it, so they are neither
sliced for nor sent to (the backlog entry
[One nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)). The H2C, the A2L and
later models are **outside the profile catalog** until Orca 2.5.x is taken.

| Model | Family | Standing | What sending rests on |
|---|---|---|---|
| H2S | H2 | seen | Printed from PenguinSlicer on Sat 2026-12-05 and Sun 2026-12-13 |
| X1 Carbon, X1 | X1 | believed | Bambu Lab's post of Mon 2025-01-20 names Developer Mode for the "X1, P1, A1, and A1 Mini"; a third-party guide gives firmware 01.08.03.00 |
| X1E | X1 | believed | Orca's profile puts it with the X1. No source read says it has Developer Mode; one community library says it does not know |
| P1P, P1S | P1 | believed | The same post; firmware 01.08.02.00. Needs a storage card (Orca's source) |
| A1, A1 mini | A1 | believed | The same post; firmware 01.05.00.00. Needs a storage card (Orca's source) |
| P2S | P2S | slicing only | A third-party guide says it shipped with Developer Mode. Nothing read says how it reports a print, starts one, or shows idle |
| H2D, H2D Pro, X2D | none | two nozzles | Left out of the catalog and of sending |

**The P2S is slicing only until its reports are read.** Every cell of its row that decides
a send would be "not known", and no fake could be written for it. A P2S that is added sends
its messages to the log bucket like any printer; a calibration run that reads them fills its
row, and the P2S then takes the standing the other believed models have. Until then an Onshape
group slices for it by adding its printer type for download. A two-nozzle printer that is
added sends its messages to the log bucket too, like any printer, within its own day's ceiling.

**No source read says a model in the catalog lacks Developer Mode,** and Bambu Lab's own
page could not be read. A printer without the switch is told apart by
its answer, not its model ([When things fail](#when-things-fail)). What differs by family
(reports whole or as changes, a storage card, the start, the screen's places, the fault
table, how often a whole report may be asked for) is believed in every cell but the H2S's.

## What a user sees

Printer names ("Shop P1S") are examples. Adding, naming and choosing printers, and where
every line below is placed, belong to
[the design for several printers](2026-12-15-several-printers-design.md).

### Before adding a printer: what PenguinSlicer needs

On the screen for adding a printer, above the fields, one sentence and a link:

> PenguinSlicer reaches a printer only when LAN Only Mode and Developer Mode are both on.
> **What this changes on the printer**

The link opens a new guide page, **"Getting a Bambu Lab printer ready for PenguinSlicer"**,
open to anyone like the guide page on the printer connector. It explains what the page does
not: what the two modes change on the printer (Bambu Lab's cloud, the Bambu Handy app,
printing from Bambu Studio over the internet, firmware updates), how to turn them on and off
on each family's screen, where the serial number, IP address and access code are, and that
Bambu Lab gives no customer support for Developer Mode. Its content is listed in
[the details](2026-12-15-other-bambu-models-design-details.md#the-guide-pages). Beside the
fields, the link **Where to find these on the printer's screen** opens that page at its
sections for each family.

### The words for the printer's models

The design for several printers holds one table of a printer's states and places each row.
These are this design's rows, the same rows as there; it places none of them. A printer that
is not supported is absent from the Settings and Send steps, the printer-status icon's
counts and the printer details; its line shows when it is added, in its row in the Printers
section in place of its model, state and count of nozzles, and on its own screen.

| Model row | In the printer choice | The line, when added and on the printer's screen |
|---|---|---|
| A believed model | Can be chosen, as any printer: "Free", "Printing 61%" | The first-prints line below |
| Model not known | Absent | "Alex's printer has not told PenguinSlicer which Bambu Lab model it is.", or when its answer and its serial number disagree, "PenguinSlicer cannot tell which Bambu Lab model Alex's printer is." |
| Not a printer type PenguinSlicer slices for: outside the profile catalog, or no nozzle offered | Absent | [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md#rows-for-the-printer-choice)'s line, with the model as the printer names it, a model no table of PenguinSlicer's lists included |
| Two nozzles | Absent | "PenguinSlicer cannot slice for or send to a printer with two nozzles yet." |
| The P2S | Absent | "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." |

### The first-prints line

When a printer of a believed model is added, the "Added" sentence of the design for several
printers is followed by this line, which also stands under the title of the printer's
screen:

> PenguinSlicer has not printed on a Bambu Lab P1S yet. Watch the printer's own screen
> during its first prints.

The Send step says nothing of it: configuration stays off the main screens. That PenguinSlicer
developers read the messages of those first prints, and what may read wrong meanwhile, is on
the guide page of first prints ([How a model moves from believed to seen](#how-a-model-moves-from-believed-to-seen)).
The line goes once the model is seen; a print on a P1P never makes a P1S seen.

### Refusals and warnings at Send

The design for several printers orders these among the Send step's lines.

| When | What the user reads | Send |
|---|---|---|
| Sliced for another model | "These parts were sliced for a Bambu Lab H2S, and Shop P1S is a Bambu Lab P1S. Slice them again for Shop P1S, then send." | off |
| A model that needs a storage card reports none | "Shop P1S has no storage card in it." / "Put a microSD card in the printer, then send again." | off |
| The printer reports a problem with its card | "Shop P1S reports a problem with its storage card." / "Check the card in the printer, then send again." | off |
| The printer's report suggests it takes only signed commands | Amber: "Shop P1S may not take commands from PenguinSlicer." / "If the print does not start, check that LAN Only Mode and Developer Mode are on." with the link **How to check**, to the guide page's section for its family | on |

The first refusal guards the several printers design's slice again for another model, and
catches a plate sliced before the printer's model was known. The amber line says "may"
because its reading rests on one community library and was seen only clear, on the H2S. A
printer that reports another nozzle than the one chosen is no refusal here: the Send step
waits for the swap, by [several printers](2026-12-15-several-printers-design.md#the-nozzle-at-the-send-step),
on every model alike.

### What PenguinSlicer cannot read

Today's words stay for a status the tables do not understand, on every model; the printer
details add nothing for a believed model, since its caution stays in the configuration area. A
field the tables do not know reads as not known, never as a guess, and one line goes to the log. A fault code
with no sentence: [Fault sentences](#fault-sentences).

### Fault sentences

A printer's fault arrives as a code; the printer's own sentence for it ("No print plate
detected.") comes from a table of Bambu Lab's text. PenguinSlicer holds seven such tables,
taken whole from Orca's repository by a command; none covers the X1, P1 or A1 families, whose
tables Orca fetches from Bambu Lab's server at run time through its networking plugin. **The
same command fetches those three families' tables from Bambu Lab's server,** once, when an
agent runs it at a release, and the tables are committed; no running service ever fetches
them. A user then reads Bambu Lab's sentence for the fault beside the code. A code with no
sentence (one the tables lack, or a family whose table the server would not give) shows
today's sentence, "The printer reports 0500-8061 and gives no description of it.", whose code
a user can search for.

## One reading for every model

Each point is a requirement with how it is shown. The technique is the builder's.

- **Nothing held is dropped on a belief.** A report the printer marks whole replaces what
  is held; one marked as changes is merged onto it, lists of AMS units and slots by their
  number. A report with no mark replaces only when its content shows it whole (it carries
  the main state, today's test); otherwise it is merged. *Shown by:* two fast tests, in the
  details.
- **A whole, fresh report before every start on a printer that reports changes.** A change
  never removes a slot, an AMS unit or a key, so the merged picture can keep a spool that is
  gone, and a connection can last days. So once the printer connector takes a delivery job
  for such a printer, it asks for a whole report, waits for one that arrives after the
  request, and checks the chosen filament source against it. A source not listed or empty
  ends the delivery job unstarted, with today's sentences ("The printer no longer reports the
  filament source chosen to print from." "Choose a filament source again, then send the
  print."). Meanwhile the page shows today's stage "Waiting for the printer". *Shown by:* a
  fast test and a scenario of the simulated printer, in the details.
- **Every request for a whole report passes one gate** that keeps the family's least gap
  between two requests (3 seconds on the X1, a believed 300 on the P1 and A1): the printer
  connector's waits, its connection check, the printer library's own requests and the new
  ones. *Shown by:* a fast test on a fake clock counting what a fake printer receives.
- **Rules read by what the report holds, never by the model;** a loaded source naming a slot
  the report does not list reads as nothing loaded. *Shown by:* a fast test for each rule.
- **The model's identity.** The printer's answer to the model question wins; the serial
  prefix, whose table rests on community lists, is used only without an answer. When both
  are known and disagree, the model is not known and a log line names both. *Shown by:* a
  fast test of each case.
- **The printer's answer to a start is read,** and a refusal for verification ends the
  delivery job at once ([When things fail](#when-things-fail)). *Shown by:* a scenario.
- **The H2S's start does not change** when the start becomes the printer connector's own
  message. *Shown by:* a fast test against the start recorded at the real H2S.
- **A calibration run changes rows, never code;** the guide page's list of models is
  checked against the relay's table.

## How a model moves from believed to seen

- **What is kept.** A printer's messages already reach the log bucket whole, as the H2S's
  do. For a believed model the printer connector's log also keeps its answer to the model
  question, the start command as sent (it carries no access code), the printer's answer to
  it, and, of the storage listing read after the upload, only the entry of the file sent.
- **Who learns of it.** At the first report of a printer whose model is not yet seen (a
  believed model, a slicing-only model, a model with two nozzles, or a model no table lists),
  the relay writes one line naming the model, its family and the printer. Sentry's design
  sends it as one Sentry error grouped by model, so the owner is mailed once for each such
  model: for a believed or slicing-only model a calibration run is waiting; for a model with
  two nozzles no calibration run is planned, and the mail records interest for the backlog
  entry [one nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer).
- **Who reads it.** An agent compares the messages with the family's rows and scenarios,
  corrects each row that differs, and marks each row shown as seen with the date, place and
  printer firmware. It cuts a scenario; a second agent confirms nothing in it identifies a
  person, the network or a machine. The owner is not a step.
- **When the standing changes.** A model becomes seen once a calibration run shows one whole
  print (sent, prepared, printed, ended, its file removed) read right from that model's own
  messages. The run corrects the family's rows and marks only that model seen. Stops, pauses
  and AMS cases stay believed row by row, as for the H2S, and a row seen on one firmware is
  believed on the next. A pull request and a deploy make the change.
- **A short guide page of first prints** lists the prints worth doing for a person who wants
  to help, says that PenguinSlicer developers read the messages of those prints, and that
  what PenguinSlicer shows about a print on such a model may be wrong until they have.

## When things fail

- **The printer refuses the upload, refuses the start, or never shows the print.** The
  delivery job ends as today, as a refused upload or a start not shown, or at once when the
  printer answers that it could not verify the command: "Shop P1S refused to start the
  print. It answered that it could not verify where the command came from." / "Check that
  LAN Only Mode and Developer Mode are on, then send again." with the link **How to check**,
  to the guide page's section for its family. Nothing is sent a second time.
- **A wrong reading on a believed model.** A print is never started twice: that rule rests
  on the main state, believed to take the same values on every model, and a print the
  printer connector cannot recognise as its own stays "start not shown", as today.
- **The model question goes unanswered** and the prefix is not in the table, or the two
  disagree: model not known, and the printer is not supported until its model is known.
- **After a deploy nothing changes on the page:** a printer's standing is worked out from the
  model kept in its printer record, so the relay's first answer gives every printer its
  standing, before its printer connector is heard from.

## What is kept where, and who sees it

Nothing new rests on the server beyond each printer's model and standing. A printer's
messages stay in the log bucket for 90 days, serial number included, as the owner decided for
calibration runs ([what is kept where](2026-12-15-several-printers-design.md#what-is-kept-where-and-who-can-see-it));
the printer connector's note of a believed model's answer to the model question is one of
them. The printer connector's entries for a believed model are never at a level Sentry takes.
The Sentry error names the model, its family, the printer's id and the name the Onshape group
gave it; never a whole serial number, an IP address or a message the printer sent.

## Older pages and the printer connector

The printer connector's changes ship in the one release that
[the design for several printers owns](2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release),
with its one restart and its rule for a printer connector of before. Until a running printer
connector restarts, the relay's refusals hold for its printers, and its merge and start are
the old ones; only the H2S exists today. A page of the previous version, open during a
deploy, still reads the plate's verdict: the new warning travels where that page does not
look, and refusals arrive in the error report's own sentences. *Shown by:* the previous
page's reading tested against the new examples.

## New entities and identifiers

No new durable entity and no new kind of identifier. Each printer in the printer object
gains its model's standing. The model's name, in the one form the design for several
printers fixes, keys the family table, data in the repository.

## Security

Every security rule stays: a printer's whole serial number, IP address and access code stay on
its printer connector and, but the access code, in the log bucket, and the log withholds the
access code. No outbound channel is added.
One rule that has held in practice is now written down: PenguinSlicer never signs a printer
command, never uses Bambu Lab's networking plugin or keys, and reaches a printer only in LAN
Only Mode with Developer Mode on, so a model needing signed commands even there cannot print.

## Risks and what is not known

- **Bambu Lab controls Developer Mode.** A firmware update could remove it, for every model
  and the H2S too. A printer in LAN Only Mode updates only when a person updates it
  (believed); after such an update the printer connector's checks report the mode off and
  prints stop. No other way to a printer is in this design.
- **The least gap for a whole report on a P1 or A1 is believed (300 seconds),** so in the
  worst case a send waits that long before it starts, until a calibration run settles it.
- **Serial prefixes.** A page found by a search gives 22E for the P2S; it was not opened, so
  22E does not enter the table. A printer whose serial prefix is not in the table depends on
  its answer to the model question, seen answered once by the H2S (Sun 2026-12-13, the hosted
  log) and by no other model.
- **Which models people will bring** is not known, so no calibration run can be planned.
- **Whose terms cover the fault sentences is unsettled.** The sentences are Bambu Lab's text.
  The seven tables come from Orca's repository at its tag v2.5.3, which says Orca is under the
  GNU Affero General Public License, version 3, with no licence of the tables' own in the
  listing read; whether Orca's licence or Bambu Lab's terms cover that text has not been read,
  for what PenguinSlicer already ships and for what it fetches. Bambu Lab's terms for its
  server have not been read either, nor whether it answers a program other than its own; if it
  does not, those families' codes show today's sentence. A reading of those terms settles
  whether the tables may stay in an MIT repository.

## What the owner must do

Nothing beyond approving this design: no choice is left here, nor in the other five designs.
For a calibration run sooner, the owner can ask someone with a P1S or A1 to add it.

## What this design needs from the others

- [Several printers](2026-12-15-several-printers-design.md): one form for a printer's model;
  this design's definition of supported linked, not restated; this design's rows in its table
  of states, a printer that is not supported kept to adding and the configuration area, the
  wait for the swap of nozzles on every model, and its lines in the Send step's order; the sentence and the
  guide page's link on the add-printer screen; the family's facts on each printer of a sync answer; the one
  release of the printer connector.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): the printer model
  in the sliced file's summary, as its change; the two-nozzle models left out of the catalog;
  the row for a model outside the catalog.
- [Sentry](2026-12-15-sentry-design.md): the first report of a printer of a model not yet seen
  as one Sentry error grouped by model, under its name there; the line for an unknown field
  grouped by model and field.

## Differences from the code as built

- The printer connector warns at pairing for any model but the H2S and refuses nothing. Its
  merge replaces a list whole and merges a report with the main state like any other; it
  already empties what it holds at each connection, tracks whether a report with the main
  state has arrived since, and asks the model question. It asks for a whole report every 10
  seconds while a delivery job waits on a quiet printer, its connection check and the printer
  library ask too, and nothing keeps a least gap or asks once a delivery job arrives.
- Every model gets the upload at the file store's root and the same start; no storage card
  or start answer is read. The relay sends to any model and compares only the nozzle; the
  sliced file's summary names no model; every warning names a source's place. There is no
  family table and no standing. A two-nozzle printer is paired and sent to like an H2S: the
  relay reads its first external spool and current extruder, which may not feed the nozzle
  that prints.
- Printer delivery's guides name only the H2S and call Developer Mode's cost "not yet
  known"; there is no guide page on getting a Bambu Lab printer ready, and no fault table for
  the X1, P1 or A1. This work replaces the backlog entry "Other Bambu Lab models"; the entry on
  two-nozzle printers is
  [one nozzle of a two-nozzle printer](../plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer).
- **From the text before the mockup rounds:** a printer whose reported nozzle
  PenguinSlicer did not slice for was not supported, and a printer whose nozzle is not known was greyed; the
  nozzle's refusal at Send is now the several printers design's wait for the swap.
