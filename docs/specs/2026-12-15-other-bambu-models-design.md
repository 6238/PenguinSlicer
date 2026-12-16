# Sending to other Bambu Lab models: design

The backlog entry is
[Other Bambu Lab models](../plans/penguin-slicer-plan.md#known-future-work), and the
direction is the section "Sending to other Bambu Lab models" of
[Before other groups use PenguinSlicer](../plans/2026-12-15-before-other-groups.md#sending-to-other-bambu-lab-models).
What the agents who build it need (code-level names, contract changes, tests, fakes, the
family table cell by cell, every source with its date and mark) is in
[the details](2026-12-15-other-bambu-models-design-details.md), which is not needed for approval.

## Terms

A **model** is a Bambu Lab printer model as Bambu Lab names it (P1S, A1 mini). A **model
family** is a set of models that report, store and start a print the same way, as far as
the sources say (the X1 family is the X1 Carbon, X1 and X1E); the **family table** holds one
row of the facts that differ for each family. A fact is **seen** when a calibration run at a
printer of that model showed it, and **believed** when it rests only on a source (Orca's
source, Bambu Lab's posts, a community library or page). A **calibration run** compares what
a printer really sent, kept whole in the log bucket, with PenguinSlicer's tables and the
simulated printer's scenarios, and corrects them where they differ. A model's **standing**
says what PenguinSlicer does with it: **seen**, **believed**, **slicing only**, **outside the
profile catalog** or **model not known**. Standing belongs to a model, never to its family; a
**believed model** is one whose standing is believed. The **main state** is the one word a
printer reports for what it is doing (idle, running, finished, failed). The **AMS** is Bambu
Lab's unit of four filament slots. The **serial prefix** is the first three characters of a
serial number, which name the model. The **model question** is the printer connector's
request, at each connection, for the printer's model.

## The problem

Printer delivery has read one printer, FRC Team 6238's H2S. People in the group own other
Bambu Lab printers, and other groups will too. Today any Bambu Lab printer can be paired
and sent to: the printer connector warns that only the H2S is supported, and then nothing
refuses. A P1S, by the sources, sends only what changed, and the printer connector's merge
replaces a list whole, so a change to one AMS slot would erase its picture of the rest. A P1S
without a storage card cannot take the file, and its user would see no reason. Nobody would
be told the model is new to PenguinSlicer, or read its first messages.

## What the work does

- **Every model the profile catalog can slice for is offered for slicing,** and those within
  reach for sending, as the table below says.
- **One reading for every model.** The merge never drops what it holds on a belief, and
  before every start on a printer that reports only changes, the printer connector reads a
  whole, fresh report, so a slot emptied since is never printed from. Rules read each form by
  what the report holds, never by the model's name.
- **What comes from where.** Orca's code is never copied (Orca is AGPL, PenguinSlicer MIT);
  facts are read from Orca's source, Bambu Lab's posts and community sources. Two data sets
  are taken whole from Orca's repository by a command: the table of settings, and the fault
  tables ([their licence position](#the-owners-choice-fault-sentences-for-the-x1-p1-and-a1)).
  The printer connector never uses Bambu Lab's closed networking plugin, which Orca needs.
- **Whether a believed model may be sent to is the owner's choice,**
  [below](#the-owners-choice-sending-to-a-believed-model); the screens give the words under
  each option. Either way, the first printer of a model becomes its calibration run, and the
  owner is mailed once for each such model.
- **Users are told what Developer Mode costs before they add a printer.**

## Which models, and what each rests on

The profile catalog reaches the twelve Bambu Lab models Orca 2.4.2 ships profiles for. The
H2C, the A2L and later models are **outside the profile catalog** until Orca 2.5.x is taken.

| Model | Family | Standing | What sending rests on |
|---|---|---|---|
| H2S | H2 | seen | Printed from PenguinSlicer on Sat 2026-12-05 and Sun 2026-12-13 |
| X1 Carbon, X1 | X1 | believed | Bambu Lab's post of Mon 2025-01-20 names Developer Mode for the "X1, P1, A1, and A1 Mini"; a third-party guide gives firmware 01.08.03.00 |
| X1E | X1 | believed | Orca's profile puts it with the X1. No source read says it has Developer Mode; one community library says it does not know |
| P1P, P1S | P1 | believed | The same post; firmware 01.08.02.00. Needs a storage card (Orca's source) |
| A1, A1 mini | A1 | believed | The same post; firmware 01.05.00.00. Needs a storage card (Orca's source) |
| P2S | P2S | slicing only | A third-party guide says it shipped with Developer Mode. Nothing read says how it reports a print, starts one, or shows idle |
| H2D, H2D Pro, X2D | two-nozzle | slicing only | Two nozzles: [the owner's choice](#the-owners-choice-two-nozzle-models) |

**The P2S is slicing only until its reports are read.** Every cell of its row that decides
a send would be "not known", and no fake could be written for it. A P2S that is added sends
its messages to the log bucket like any printer; a calibration run that reads them fills its
row, and the P2S then takes the standing the other believed models have.

**No source read says a model in the catalog lacks Developer Mode;** Bambu Lab's own page
refused an automated fetch on Tue 2026-12-15. A printer without the switch is told apart by
its answer, not its model ([When things fail](#when-things-fail)). What differs by family
(reports whole or as changes, a storage card, the start, the screen's places, the fault
table, how often a whole report may be asked for) is believed in every cell but the H2S's.

## What a user sees

Printer names ("Shop P1S") are examples. Adding, naming and choosing printers, and where
every line below is placed, belong to
[the design for several printers](2026-12-15-several-printers-design.md).

### Before adding a printer: what Developer Mode costs

On the screen for adding a printer, above the fields:

> PenguinSlicer reaches a printer only when LAN Only Mode and Developer Mode are both on.
> In that mode the printer does not connect to Bambu Lab's cloud, so the Bambu Handy app and
> printing from Bambu Studio over the internet stop working for it, and the printer no
> longer gets firmware updates by itself. Turning LAN Only Mode off brings them back, and
> PenguinSlicer then cannot reach the printer.

The firmware sentence (a third-party guide) and the last are believed; the last, and
whether the printer must then sign in again, can be seen at the H2S. The line beside the
fields adds the link **Where to find these on other Bambu Lab models**, to the guide page's
section naming the screen for each family. That page also says Bambu Lab gives no customer
support for Developer Mode, as its post of Mon 2025-01-20 says.

### The words for the printer's states

The design for several printers holds one table of a printer's states in the printer choice
and places each row. These are this design's rows; it places none of them.

| State | Can be chosen | The row's state word | The line shown |
|---|---|---|---|
| A model not yet seen: a believed model (options 1 and 3) | yes | as any printer: "Free", "Printing 61%" | The first-prints line below |
| A model not yet seen: a believed model (option 2) | yes, for download | "Send not available" | "PenguinSlicer can slice for a Bambu Lab P1S but does not send to it until the people who run PenguinSlicer have checked a print on one. Download the sliced file and print it another way." |
| Cannot be sent to: two nozzles | yes, for download | "Send not available" | "PenguinSlicer can slice for a Bambu Lab H2D but cannot send to it yet, because the H2D has two nozzles. Download the sliced file and print it another way." |
| Cannot be sent to: the P2S | yes, for download | "Send not available" | "PenguinSlicer can slice for a Bambu Lab P2S but cannot send to it yet, because it has not yet read how a P2S reports a print. Download the sliced file and print it another way." |
| Model not known | no | "Model not known" | "Alex's printer has not told PenguinSlicer which Bambu Lab model it is. PenguinSlicer asks again each time the printer connector reaches it." |

A model outside the profile catalog, including a model the printer names that no table of
PenguinSlicer's lists, takes the row and sentence of
[the wider profile catalog](2026-12-15-wider-profile-catalog-design.md), with the model as
the printer names it. So does a two-nozzle model for which that design selects no printer
profile.

### The first-prints paragraph

When a printer of a believed model is added, the "Added" sentence of the design for several
printers is followed by:

> Shop P1S is a Bambu Lab P1S, a model PenguinSlicer has not printed on yet. You can send
> to it. Until the people who run PenguinSlicer have checked its first prints, what
> PenguinSlicer shows about a print on it may be wrong, so watch the printer's own screen.
> PenguinSlicer keeps the messages this printer sends, to check them.

Under option 2, "You can send to it." reads "You can slice for it and download the file."
The printer's details carry the same paragraph. Under options 1 and 3, the Send step shows
the first-prints line: "PenguinSlicer has not printed on a Bambu Lab P1S yet. Watch the
printer's screen during this print." Both go once the model is seen; a print on a P1P never
makes a P1S seen.

### Refusals and warnings at Send

The design for several printers orders these among the Send step's lines.

| When | What the user reads | Send |
|---|---|---|
| The plate was sliced for another model | "This plate was sliced for a Bambu Lab H2S, and Shop P1S is a Bambu Lab P1S. Slice it again for Shop P1S, then send it." | off |
| A model that needs a storage card reports none | "Shop P1S has no storage card in it, and a P1S prints only from its card. Put a microSD card in the printer, then send again." | off |
| The printer reports a problem with its card | "Shop P1S reports a problem with its storage card. Check the card in the printer, then send again." | off |
| The printer's report suggests it takes only signed commands | Amber: "Shop P1S may be set to take commands only from Bambu Lab's own apps. If the print does not start, open Settings, then WLAN, on the printer's screen and check that LAN Only Mode and Developer Mode are on." | on |

The first refusal guards the several printers design's slice again for another model, and
catches a plate sliced before the printer's model was known. The amber line says "may"
because its reading rests on one community library and was seen only clear, on the H2S.

### What PenguinSlicer cannot read

Today's words stay for a status the tables do not understand. For a believed model the
printer details add: "PenguinSlicer has not printed on a Bambu Lab P1S before. The people
who run PenguinSlicer read these messages to add this status." A field the tables do not
know reads as not known, never as a guess, and one line goes to the log. Faults with no
sentence: [the owner's choice](#the-owners-choice-fault-sentences-for-the-x1-p1-and-a1).

## One reading for every model

Each item is a requirement with how it is shown. The technique is the builder's.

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
  delivery job at once with the Developer Mode steps. *Shown by:* a scenario.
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
  believed model, a slicing-only model, or a model no table lists), the relay writes one
  line naming the model, its family and the printer. Sentry's design sends it as one Sentry
  error grouped by model, so the owner is mailed once for each such model: a calibration run
  is waiting.
- **Who reads it.** An agent compares the messages with the family's rows and scenarios,
  corrects each row that differs, and marks each row shown as seen with the date, place and
  printer firmware. It cuts a scenario; a second agent confirms nothing in it identifies a
  person, the network or a machine. The owner is not a step.
- **When the standing changes.** A model becomes seen once a calibration run shows one whole
  print (sent, prepared, printed, ended, its file removed) read right from that model's own
  messages. The run corrects the family's rows and marks only that model seen. Stops, pauses
  and AMS cases stay believed row by row, as for the H2S, and a row seen on one firmware is
  believed on the next. A pull request and a deploy make the change.
- **A short guide page** lists the first prints worth doing for a person who wants to help.

## When things fail

- **The printer refuses the upload, refuses the start, or never shows the print.** The
  delivery job ends as today, as a refused upload or a start not shown, or at once when the
  printer answers that it could not verify the command: "Shop P1S refused to start the
  print. It answered that it could not verify where the command came from." The steps add
  the Developer Mode switches at that family's place. Nothing is sent a second time.
- **A wrong reading on a believed model.** A print is never started twice: that rule rests
  on the main state, believed to take the same values on every model, and a print the
  printer connector cannot recognise as its own stays "start not shown", as today.
- **The model question goes unanswered** and the prefix is not in the table, or the two
  disagree: model not known, and the printer cannot be chosen.
- **After a deploy,** until the relay hears from a printer connector, its printers' standing
  is not known and the page offers no Send to them, for those seconds only.

## What is kept where, and who sees it

Nothing new rests on the server beyond each printer's model and standing. A printer's
messages stay in the log bucket for 90 days, serial number included, as the owner directed
for calibration runs. The printer connector's entries for a believed model are never at a
level Sentry takes. The Sentry error names the model, its family, the printer's id and the
name the group gave it; never a serial number, an address or anything the printer sent.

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

Every security rule stays: a printer's serial number, address and access code stay on its
printer connector, and the log withholds the access code. No outbound channel is added. One
rule that has held in practice is now written down: PenguinSlicer never signs a printer
command, never uses Bambu Lab's networking plugin or keys, and reaches a printer only in LAN
Only Mode with Developer Mode on, so a model needing signed commands even there cannot print.

## Risks and what is not known

- **Bambu Lab controls Developer Mode.** A firmware update could remove it, for every model
  and the H2S too. A printer in LAN Only Mode updates only when a person updates it
  (believed); after such an update the printer connector's checks report the mode off and
  prints stop. No other way to a printer is in this design.
- **The least gap for a whole report on a P1 or A1 is believed (300 seconds),** so in the
  worst case a send waits that long before it starts, until a calibration run settles it.
- **Serial prefixes.** Pages found by a search give 22E for the P2S and 239 for the H2D Pro;
  they were not opened, so neither enters the table. Without the printer's announcement those
  models depend on the model question, never yet seen answered, not even by the H2S.
- **Which models people will bring** is not known, so no calibration run can be planned.

## What the owner must do

Decide the three choices below:
[two-nozzle models](#the-owners-choice-two-nozzle-models),
[sending to a believed model](#the-owners-choice-sending-to-a-believed-model) and
[fault sentences for the X1, P1 and A1](#the-owners-choice-fault-sentences-for-the-x1-p1-and-a1).
For a calibration run sooner, the owner can ask someone with a P1S or A1 to add it.

## The owner's choice: two-nozzle models

**What it is.** The H2D, H2D Pro and X2D, three of the twelve models, have two nozzles.
Their reports describe two extruders, two external spools and which nozzle each AMS feeds,
and a one-filament plate must start on the right nozzle.

**Today.** Any of them can be paired and sent to like an H2S: the relay reads the first
external spool and the current extruder, so its user sees sources that may not feed the
nozzle that prints.

**Options.**

1. **Slicing only.** Plates are sliced and downloaded. Cost: nothing beyond this design. A
   user sees "Send not available" and its line. It holds only where the wider profile
   catalog offers a printer profile for the model; that design leaves out a profile whose
   test slice does not name its nozzle, so an H2D may be outside the catalog altogether.
2. **Send to the right nozzle.** Cost: a second reading of nozzle and sources, a new start
   form naming the nozzle and new Send step rows, all believed, with no such printer in
   reach for a calibration run. A user sees the sources listed by nozzle.

**Recommendation:** option 1, with a backlog entry that waits for a group with a two-nozzle
printer. **Not known:** whether anyone in the group owns one.

## The owner's choice: sending to a believed model

**What it is.** Whether a believed model may be sent to before its calibration run. Seven
of the twelve models are believed (X1 Carbon, X1, X1E, P1P, P1S, A1, A1 mini), and the P2S
joins them once its reports are read.

**Today.** Nothing refuses any model: the printer connector warns at pairing that only the
H2S is supported, then sends. By the sources, a P1S user meets a start at the wrong
address, a picture of the AMS that loses slots, and no word about a missing card.

**Options.**

1. **Send, with the first-prints paragraph.** The first printer of each model becomes its
   calibration run through normal use. Cost: until that run, what the page shows about a
   print, a stop from PenguinSlicer, the screen's places and the card's reading may be
   wrong. A source is never stale at the start, and a refused start says so at once. A user
   sees the paragraph and prints.
2. **Download only until seen.** Cost: no printer becomes a calibration run through normal
   use; each model needs a session arranged by hand. A user sees "Send not available" on a
   printer that would most likely print.
3. **Send once the printer's person agrees.** The first send to each printer of a believed
   model asks once: "PenguinSlicer has not printed on a Bambu Lab P1S yet, so what it shows
   about this print may be wrong. Send to Shop P1S?", with the configuration area's pair of
   buttons for a confirmation. The answer is kept with the printer and written to the
   History. Cost: one stored answer and one question for each printer, one History entry,
   and option 1's risks once agreed.

**Recommendation:** option 1. Every user of a group is an administrator, the paragraph
already says what option 3 asks, and the faults that made sending risky (a stale slot, a
silent refusal, a plate for another model) are guarded under every option. **Not known:**
how wrong a P1's reading will be before its calibration run.

## The owner's choice: fault sentences for the X1, P1 and A1

**What it is.** The printer's own sentence for a fault code ("No print plate detected.").

**Today.** PenguinSlicer holds seven fault tables (prefixes 093, 094, 20P, 22E, 239, 26A,
31B), data files taken whole, not code, from Orca's repository at its tag v2.5.3 by a
command. Orca's repository says Orca is published under the GNU Affero General Public
License, version 3; the tables' folder carries no licence of its own in the listing read.
The sentences are Bambu Lab's text, which Orca redistributes. Whether Orca's licence or Bambu
Lab's own terms cover that text has not been read: believed and unsettled, for what
PenguinSlicer already ships. None of the seven covers the X1, P1 or A1 families; Orca
fetches theirs from Bambu Lab's server at run time, through its networking plugin.

**Options.**

1. **The code alone,** with today's sentence. Cost: none. A user searches the code; that
   Bambu Lab's wiki explains each code is believed (the wiki was not read).
2. **Take those families' tables from Bambu Lab's server,** once, with the command that
   takes the fault tables today. Cost: a small change to that command. Bambu Lab's terms for
   that server have not been read, nor whether it answers a program other than its own.

**Recommendation:** option 1 now, and a reading of the terms covering Bambu Lab's fault
sentences, through Orca and from its server, before option 2. **Not known:** what that
reading says, which settles whether today's seven tables may stay in an MIT repository and
whether option 2 is open; and which families people will bring, which sets what option 1
costs (the P1S and A1 are believed common, not counted).

## What this design needs from the others

- [Several printers](2026-12-15-several-printers-design.md): one form for a printer's model;
  this design's rows in its table of states and its lines in the Send step's order; the cost
  paragraph and link on the add-printer screen; the family's facts on each printer of a sync
  answer; the one release of the printer connector.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): the printer model
  in the sliced file's summary, as its change; the row for a model outside the catalog.
- [Sentry](2026-12-15-sentry-design.md): the first report of a printer of a believed model
  as one Sentry error grouped by model, under its name there; the line for an unknown field
  grouped by model and field.
- [Editing a group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
  under option 3, the History entry and the confirmation's pair of buttons.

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
  family table and no standing.
- Printer delivery's guides name only the H2S and call Developer Mode's cost "not yet
  known". This work replaces the backlog entry "Other Bambu Lab models", leaving one for
  two-nozzle models under option 1.
