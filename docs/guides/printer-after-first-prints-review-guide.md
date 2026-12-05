# Printer delivery after the first prints: the guide for the owner's review

This guide is for the owner's review of the whole of
[the design of printer delivery after the first prints](../specs/2026-12-03-printer-after-first-prints-design.md),
built by [its implementation plan](../plans/2026-12-04-printer-after-first-prints-plan.md) in
fifteen pull requests, the last four of them together. It says what a user can now do, how
to try each new thing, what the build believes of the H2S without having seen it, which
choices were made where the design was silent, and what was left. Everything here was built
and tested on one machine against the simulated printer; none of it has met the real H2S
since the first evening's setup. Every suite passed on the merged code on Sat 2026-12-05,
the slice service's suite against the real Orca Slicer among them, which holds the sliced
file's summary to the material and the nozzle Orca wrote.

## Contents

- [What a user can now do](#what-a-user-can-now-do)
- [Trying it, in the order of "What it is for"](#trying-it-in-the-order-of-what-it-is-for)
- [What the build rests on, seen or believed](#what-the-build-rests-on-seen-or-believed)
- [Choices made where the design was silent](#choices-made-where-the-design-was-silent)
- [The security test rewritten for "any address accepted"](#the-security-test-rewritten-for-any-address-accepted)
- [The design's table, row by row](#the-designs-table-row-by-row)
- [What was left, and why](#what-was-left-and-why)

## What a user can now do

Before this work, setting up the program that talks to the printer meant installing it from
the source code, it showed one sentence for every kind of failure, and once a print started
PenguinSlicer could only watch. Now:

- **Set up with a download and two short commands.** The printer connector is one file,
  downloaded with no sign-in from whatever address PenguinSlicer is reached at (when hosted,
  always its own secure address), and run with a small free tool.
  It fetches its newest code from PenguinSlicer each time it starts, and runs the copy it has
  when it cannot. Any address is accepted, plain or secure.
- **Pair in seconds.** The printer's state shows in PenguinSlicer a few seconds after the code
  is typed, where it used to take up to half a minute.
- **Know what is wrong when the connector cannot reach the printer.** A connection check finds
  the first thing in the way (the network, the computer's own system, the secure connection,
  the access code, the printer's silence, the file port) and says that one thing.
- **Read a calm screen.** The connector's window holds a few dated lines a person needs; every
  other step goes to its own log file and to PenguinSlicer's log.
- **See only this print's figures.** The print card no longer shows the previous print's
  layer or time left at the start of a new one, and ticks only the stages that happened.
- **Read the printer's own words for a fault**, with its code, taken from the same tables
  Bambu's slicer uses, when a print waits for a person or fails.
- **Stop a print from PenguinSlicer**, from any user of the group, once its start is allowed;
  a print stopped at the printer's screen is told as a stop, not as a failure.
- **Every user of the group sees the print card**, not only the one who sent it.
- **Printed files are removed from the printer** once their print has ended, so the printer's
  storage does not fill up with old plates.
- **A plate sliced for another nozzle is refused**, with a sentence naming both nozzles, and
  Send is off before the user even tries.
- **Choose which spool to print from.** The Send step lists the external spool and each slot
  of the AMS with its material, colour and name; the right one is preselected; a warning
  shows when the chosen spool's material is not the plate's or the printer has not
  identified it; an empty slot cannot be chosen. If the chosen slot is found empty just
  before the print starts, nothing starts and the card says why.

## Trying it, in the order of "What it is for"

The design is done when the owner repeats the first evening's walk (set up, pair, send, a
print that waits for a person, a stop, a second send) with each fault of that evening gone,
and when a plate has been printed from a chosen slot of the AMS. The steps below are that
walk; [the session at the H2S](session-at-the-h2s.md) is the full checklist, with the cases
that turn what is believed into what is seen.

1. **Set up.** On the computer that will run the printer connector, install the small tool
   the page "How to pair a printer" names, then download the connector's file from
   PenguinSlicer's address followed by "/connector.py" into any folder. Run its pair
   command; it asks for the printer's address and access code and shows a pairing code. Run
   its run command and leave it running. [How to pair a printer](how-to-pair-a-printer.md)
   gives the exact lines for Windows, macOS and Linux.
2. **Pair.** In PenguinSlicer, open the printer details from the printer-status icon and type
   the code. The icon should turn within a few seconds.
3. **Send.** Slice a plate, go to the Send step. You should see "Print from" with the
   external spool and each AMS slot; one is preselected. Send. The card shows no figure of
   the previous print and ticks no stage that has not happened.
4. **A print that waits for a person.** Leave the build plate out and send: the card quotes
   the printer's own message with its code, and says to fix it at the printer or stop the
   print.
5. **A stop.** Press Stop print on the card, while the printer heats and again while it
   prints. The print stops, the card reads that you stopped it, and the icon reads Free.
6. **A second send.** After the first print has ended, look at the printer's storage from its
   screen: the first print's file is gone, and nothing else was removed.
7. **The nozzle.** With the 0.6 mm high-flow nozzle fitted, a plate sliced for the 0.6 mm
   printer profile (the default) is allowed; a plate sliced for a profile of another
   diameter is refused with the sentence naming both; if a standard nozzle is fitted, Send
   is off for every plate.
8. **A plate from a chosen slot.** Choose an AMS slot holding the plate's material and send:
   the printer draws from that slot. Choose a slot of another material: a warning names both
   materials and Send stays on. Choose a slot, send, and pull that spool out before the print
   starts: nothing starts, and the card says the slot was empty.

## What the build rests on, seen or believed

The first evening's log kept none of the printer's own messages, and the log folder of the
copy the owner's connector talks to held none on Sat 2026-12-05 either. So most of what the
build reads from the printer is **believed**, from the source code of Bambu's open-source
slicer and of the printer library. Every such reading is written as a table in PenguinSlicer's
server, not in the connector, so a **calibration run** (the owner's prints at the H2S, read
back from the log and compared with what the simulated printer plays) corrects data, never
code. The right-hand column is what to do at the printer to turn each into seen.

| Behaviour of the printer | Seen or believed | What turns it into seen |
|---|---|---|
| The upload of a sliced file over a secure connection (TLS 1.2) | Seen, Thu 2026-12-03 | |
| A start command taken in LAN-only mode with Developer Mode on, from the finished state | Seen, Thu 2026-12-03 | |
| A print shown within two seconds of the start | Seen, Thu 2026-12-03 | |
| The status after a start still shows the previous print's layer and time left | Seen, Thu 2026-12-03 | |
| A pause when the plate is not in place, its words on the screen matching the slicer's table for code 0500-8061 | Seen on the screen, Thu 2026-12-03, never in a message | A print with the plate left out, with the connector running |
| macOS refuses a program the local network until allowed | Seen, Thu 2026-12-03 | |
| A sliced file lists exactly one filament, and says its nozzle is 0.6 mm high flow | Seen in a sliced file PenguinSlicer wrote, Sat 2026-12-05 | |
| The printer's message carries the fault code its screen shows, in its field for an error of the print | Believed | A print with the plate left out |
| The printer's stage numbers, which mean heating, levelling, printing and the stages that wait for a person | Believed | Any ordinary print, start to end |
| What tells this print's figures from the previous print's | Believed | A print stopped partway, then a new print |
| A stop at the printer's screen sets a code the slicer's table words as a cancelling | Believed (the stop of Thu 2026-12-03 ended as a failure) | A stop at the screen, of a print going and of one waiting |
| The printer stops a print on the printer library's plain stop message | Believed | Stop print from PenguinSlicer, while heating and while printing |
| The printer lets a file be removed just after its print, and loses nothing by it | Believed, from nothing | Two prints in a row, then look at the printer's storage |
| The printer reports its nozzle in two plain fields or in a nested list | Believed | Any connection: its first whole report holds the nozzle |
| The nozzle's type names whether it is standard or high flow | Believed | The same report, with each nozzle fitted |
| The printer reports its filament sources in a list for the AMS and one for the external spool, with a field naming the loaded one, sometimes in parts | Believed | The printer idle with the AMS loaded |
| Whether a slot holds a spool is in one field for an AMS and another for an AMS HT unit | Believed | Take a spool out of a slot, wait, put it back |
| An empty slot carries no material | Believed | The same |
| A print starts from the slot the start command names, and from the external spool when it names none | Believed | A print from a chosen AMS slot, and one from the external spool with the AMS loaded |
| What the printer loads when a start names a slot, as the simulated printer plays it | Believed | The same two prints |
| What Windows does to a program that reaches for the local network | Not known | Pair and run on the Windows computer |

## Choices made where the design was silent

The important ones. Each was built the first way; the second is the other way, still open to
the owner. The full list is
[the decisions taken while building](../plans/2026-12-04-printer-after-first-prints/decisions-while-building.md)
and the plan's [decisions](../plans/2026-12-04-printer-after-first-prints-plan.md#decisions-taken-where-the-spec-is-silent).

- **The connector's code travels in clear over a plain address.** Built: nothing stops it; the
  guides say a plain address is for a network trusted end to end, such as a tailnet, since
  whoever can change the connection can change the code the connector runs at its next start.
  The other way: fetch new code over a plain address only from the same machine or a tailnet
  address, and otherwise run the copy it has, which would leave a person on a plain home
  network without updates and without knowing why.
- **Only the access code is withheld inside a printer's message in the log.** The connector
  replaces the access code wherever it appears; other keys such as one named "token" are kept
  as the printer sent them. The other way: withhold every key the log withholds elsewhere,
  which would change the printer's messages as kept.
- **Bringing the connector up to date needs the public package index and a recent version of
  the tool that runs it.** On a network that blocks the index, the connector runs its copy and
  the reason goes to the server. The other way would be shipping the connector's packages
  from PenguinSlicer too.
- **The day's limit on a connector's printer messages starts again at each deploy.** The count
  is in memory; the bound that always holds is the log folder's size. The other way: keep the
  count in the store, one more write a minute for each connector.
- **A printer with a standard nozzle is refused every send** until profiles exist for it,
  since every printer of the catalog is sliced for a high-flow nozzle. This follows the
  owner's decision of Thu 2026-12-03. The other way: warn rather than refuse.
- **The external spool can always be named**, even when the printer reports none or the
  connector cannot start from a chosen source, since printing from it is what no choice has
  always meant. The other way: refuse it when the printer does not list it.
- **A chosen spool that goes away is forgotten**, and the preselection stands even if it comes
  back, so the choice never moves by itself under a user. The other way: bring the choice
  back with its spool.
- **The words for where a source is** ("External spool", "AMS 1, slot 3", "AMS HT 1") are
  proposed, not fixed by the design.
- **A file is named for removal for a day after its print ends,** since the record of a print
  is kept a day; a file not removed in that day stays on the printer. The other way: keep the
  name longer than the record.
- **The connector names the file on the printer from the first byte of its upload**, so a
  broken upload's file can be removed too; most such removals find nothing. The other way:
  only after a whole upload, which leaves broken uploads on the printer.
- **When the printer draws from another source than the one chosen**, the print goes on and
  only the log says so, once for each print. The design's fallback (the Send step saying
  which source will be used) waits for a calibration run to show the H2S ignores the slot.
- **A connector that stops being able to start from a chosen source between a send and the
  handing on of its delivery job** (one of an older version started in its place) is given
  the job without the source, so a plate sent for an AMS slot prints from the external
  spool, with no error report. This is the one stated choice where the print draws from a
  source the user did not choose. The other way: the server ends the delivery job with the
  refusal that the source cannot be named, instead of handing it on without the source.
- **The status and the send give different reasons for one slot.** When a slot is both
  empty and of a unit a start cannot name (or the connector cannot start from a chosen
  source), the printer's status says the printer connector cannot start from it, while a
  send naming it is refused as an empty slot. The other way: check the two in the same
  order in both places.
- **The joined tests.** The plan named five more tests of the whole chain of real programs;
  each behaviour is instead tested once at the lowest level that shows it, both halves of
  printer delivery together on a fake clock, and the existing test of a whole print now also
  sees its file removed from the simulated printer. The other way costs seconds of real
  programs for what the fast tests show.

## The security test rewritten for "any address accepted"

One test guarded that a connector's new pass, given after the server's secret key is
replaced, is handed only over a secure connection. The design accepts plain connections ("any
address accepted": the pass and the sliced files travel in clear over a plain address, which
the owner accepted for a trusted network). So the test was rewritten to hold that the new
pass is handed over the connection the connector chose, secure or plain, and still that a
connector holding a pass under the old key is given a new one. Nothing else about passes or
keys was loosened. Over a plain address, whoever can read the connection can read the pass;
the guides say so in one sentence.

## The design's table, row by row

The design's section "What this changes" lists 25 rows. Each was read against the code and
the living documents.

| Row | Built or left |
|---|---|
| The name, everywhere | Built: "the printer connector" in what a user reads, "connector" in the code; a standing check keeps the old name out of the tree but for dated records |
| Cancellation, and stopping a print | Built: a print can be stopped from PenguinSlicer after its start is allowed |
| Who may act on a print | Built: any user of the group may cancel a send or stop a print, and sees the card |
| The printer's text reaches a user through the server's tables | Built |
| The sliced file says what the plate needs | Built: the material, the nozzle's diameter and its flow |
| Printed files left on the printer | Built: removed once the print has ended |
| The connector's meanings moved to the server, the slicer's fault tables, a stop as an ending | Built |
| The print card and the busy card | Built |
| The printer's status and the send request | Built: the nozzle, the filament sources, the source chosen, the verdict; but the nozzle's material, listed in the design among what the printer reports, is not read or shown |
| The ways a delivery job ends, "Stopped" added | Built |
| The connector's start command names the chosen source | Built |
| The pair and status commands: the connection check, no address typed, any address | Built |
| The connector's screen | Built |
| The offer of the pairing code every six seconds | Built |
| The page asks every second after a pairing | Built |
| The connector installed as one file from PenguinSlicer | Built |
| The front server serves the connector | Built |
| The words a user reads | Built |
| A stage's label renamed | Built |
| Abilities in place of one version number | Built: both halves list all five |
| The command that saved the printer's status | Built: removed; the printer's messages go to the server |
| Telemetry's limits raised for a paired connector | Built |
| The log on one machine kept to ninety days and a size | Built |
| The walk for the session at the H2S | Built: [the checklist](session-at-the-h2s.md) replaces it |
| The record of the first setup, items 1 to 14 | Built, each: the connection check (1), files removed (2), pairing in seconds (3), short commands (4), the words (5 to 7), only this print's figures (8), the nozzle and the filament source (9), a print waiting for a person (10), the print stop (11), a stop told as a stop (12), the printer's own words (13), the screen (14) |

**Not in this design**, and not built: a printer other than the owner's (no profiles for
another nozzle), a way to bring the connector up to date other than restarting it, pairing
faster than an offer every six seconds, thinning the printer's messages, and Windows as a
condition of done.

## What was left, and why

- **The session at the H2S.** Only the owner can do it; its checklist is
  [the session at the H2S](session-at-the-h2s.md). Every believed row above waits for it.
- **The nozzle's material.** The design lists it among what the printer reports; nothing
  decides on it, so it is not yet read or shown.
- **Profiles for a standard nozzle.** Outside this design; until then such a printer is
  refused every send.
- **The Send step saying which source will be used**, if the H2S turns out to ignore the
  chosen slot: the owner's to ask for once the log shows it.
- **Windows.** The next system to try, on the owner's checklist; not a condition of done.
- **A connector on another computer, and the hosted service.** Phase 3's work.
