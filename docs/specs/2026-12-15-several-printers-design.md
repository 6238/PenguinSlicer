# Several printers: design

A group gets several printers, on several printer connectors, each added and changed from
the page, and a user chooses the printer when sending. This is the design of three backlog
entries of the plan's [Known future work](../plans/penguin-slicer-plan.md#known-future-work):
"More than one printer for a group", "One printer connector serving several printers, each
added and changed from the page" and "Several printers for a group, some reachable only some
of the time". The owner's direction is section 1 of
[the owner's feedback](../orchestration/before-other-teams/owner-feedback.md). Names, shapes,
figures and tests for the builders are in
[the design's details](2026-12-15-several-printers-design-details.md), not needed to approve it.

**Terms.** A **printer connector** is the small program a group runs on a computer beside its
printers, talking to them and to PenguinSlicer. A **printer** is one Bambu Lab printer that
one printer connector serves. A **group** shares one configuration and its printers. The
**relay** is the part of PenguinSlicer's server that printer connectors talk to; it keeps what
it hears in memory and its records in the state bucket. A **printer profile** is an Orca
printer profile with a nozzle flow, standard or High Flow, as
[the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) defines it; each
printer selects one from the model and nozzle it reports. A printer profile **for download**
is one a group enabled with no printer behind it. The **printer choice** is the list of
printers and printer profiles for download a user picks from; the **plate's target** is the
entry a plate is laid out and sliced for. A printer is **not connected** when its printer
connector is offline or cannot reach it. A **last ending** is how a printer's last print
ended; a **print stop** is a user stopping a print from the page. The **configuration area**,
where all configuration is reached, and the **configuration's history**, its record of
changes, belong to
[the design for editing a group's configuration](2026-12-15-editing-a-groups-configuration-design.md).

## The problem

Today a group has one printer on one printer connector; a second pairing is refused. The
printer's serial number, IP address and access code are typed in a terminal at the printer
connector's computer. The page holds one printer's status, and a send names no printer.

FRC Team 6238 already has more: a printer at the shop (the owner's house) and printers at the
homes of other people of the group. A computer at someone's home is often off, so its printers
come and go. When the shop's printer is busy, a user wants to send the same plate to a free
printer elsewhere without doing the work again.

## What the work does

- A group has several printer connectors, each named by a user ("Shop", "Alex's house"), each
  serving several printers. A printer connector's own computer only pairs it to the group.
- A user adds a printer on the page with its serial number, IP address and access code, read
  from the printer's screen. They rest in its printer connector's settings file
  ([what the server keeps](#what-is-kept-where-and-who-can-see-it)).
- Each printer has its own status, delivery job, print stop, last ending and error tracking
  (its faults, its cases of not being connected, its own lines in the log and in Sentry).
- A user can change the printer keeping the parts, layout, profile and settings.
- Printers are set up in the configuration area, and every change to them is in its history.

## What a user sees

### Which printer a plate starts on

One rule picks a new plate's target, for every group, with printers or without; the first
that holds wins: (1) the printer this user last sent to in this group, if it is still there;
(2) the group's first printer by name that is connected; (3) its first printer by name; (4)
the first printer profile enabled for download, in the order the Printers section lists them;
(5) the built-in default's printer profile, the H2S with the 0.6 mm High Flow nozzle. A plate
keeps its target once it has one. The Layout step draws the target's plate and its line of
figures names it: "Shop H2S: plate 340 × 320 mm, up to 340 mm tall, 12 mm apart". Whether the
target can also be changed there is
[an owner's choice](#the-owners-choice-where-the-plates-printer-is-chosen).

### The printer choice at the Send step

The first row of the card "What will be printed" is **Printer**. With two or more entries it
is a menu: the group's printers by name, each with its state, then under "For download" the
printer profiles enabled for download ("Bambu Lab X1 Carbon, 0.4 mm nozzle"). With one entry
it is the name as plain text. The plate's target is chosen at first. The Send button names
the chosen printer ("Send to Garage H2S"). A printer profile for download can be chosen; Send
is then off and Download stays.

**A printer's states**, one table for a group with one printer and with several. The words of
the model rows are [other Bambu Lab models](2026-12-15-other-bambu-models-design.md)' and the
catalog's.

| State | Chosen | Its row reads | The line when chosen (under the row when greyed) |
|---|---|---|---|
| Free | Yes | "Garage H2S · Free" | None |
| Printing | Yes | "Shop H2S · Printing 61%, Alex Chen" ("Waiting for a person" in amber) | The print card of that print, and "Send comes back when the printer is free; nothing queues." |
| Not connected | Yes | "Alex's X1C · Not connected" | The four amber lines [below](#a-printer-that-is-not-connected) |
| Nozzle not known | No, greyed | "Alex's X1C · Nozzle not known" | "PenguinSlicer reads this printer's nozzle when its printer connector reaches it." |
| Model not known | No, greyed | "Garage printer · Model not known" | "Garage printer has not told PenguinSlicer which Bambu Lab model it is. PenguinSlicer asks again each time the printer connector reaches it." |
| Cannot be sliced for: a model or nozzle outside the profile catalog, or a printer profile not offered | No, greyed | "Shop H2C · Cannot be sliced for" | The catalog design's line for the case: "PenguinSlicer cannot slice for a Bambu Lab H2C." |
| Cannot be sent to: two nozzles, a P2S, or a model not yet seen under option 2 of the other-models design's choice | For download | "Shop H2D · Send not available" | The other-models design's line for the case: "PenguinSlicer can slice for a Bambu Lab H2D but cannot send to it yet, because the H2D has two nozzles. Download the sliced file and print it another way." |
| A model not yet seen | Yes | Its state, as any printer | Under Send, in grey: "PenguinSlicer has not printed on a Bambu Lab P1S yet. Watch the printer's screen during this print." |

No row is greyed because of a profile: every profile has a form for every printer profile
(the catalog design's rule fills one where none was chosen, and the Settings step says so).

**When the chosen printer is busy or not connected** and another printer is free and takes
the plate as it is, one blue line says so: "Garage H2S is free and takes this plate as it
is." with the link **Choose Garage H2S**. A printer takes a plate as it is when it selects
the plate's printer profile and refuses nothing for it (the nozzle, a source holding the
plate's filament).

**Changing to another entry** does one of three things:

| The other entry | What happens |
|---|---|
| Same printer profile | The same sliced plate is sent. Nothing is sliced again. |
| Another printer profile, every instance fits | "Alex's X1C is a Bambu Lab X1 Carbon with a 0.4 mm nozzle. The plate is sliced again for it." **Slice for Alex's X1C** opens the Preview step, which slices the same parts, layout, profile and settings for it; Next comes back to Send with it chosen. |
| Another printer profile, some instances do not fit as laid out | "3 of 5 instances do not fit the plate of Alex's X1C (256 × 256 mm) as they are laid out." **Lay out for Alex's X1C** opens the Layout step on that plate, with the usual messages and Arrange. Instances keep their places measured from the plate's centre, so a few parts in the middle of a large plate usually fit a smaller one untouched. |

- **Settings the user changed** are kept where the other printer profile allows them. Each it
  does not allow is named under the menu ("Layer height 0.42 mm is more than Alex's X1C
  prints, at most 0.28 mm."), and the button becomes **Change settings**, opening the Settings
  step.
- **A filament with no filament profile for the other printer profile** (G-Flex PETG fits
  only the H2S): that printer's row cannot be chosen for this plate and reads "Alex's X1C ·
  Not for this printer", with the catalog design's line under it: "G-Flex PETG has no profile
  for a Bambu Lab X1 Carbon with a 0.4 mm nozzle." The page never changes the filament for the
  user.
- **The configuration** is read again before the slice, as at every entry to the Preview step.
- **The way back.** The page keeps the sliced plate of each printer profile it sliced this
  plate for, each for its own keeping time, so going back to a printer already sliced for
  sends that plate with no new slice. After Lay out for, the Layout step's status line adds
  "Laid out for Alex's X1C, chosen on the Send step." and **Go back to Shop H2S**, which stays
  until the plate is sliced. A slice that fails for the other printer shows the Preview step's
  failure with the same **Go back to Shop H2S**.
- **A send refused because the printer's nozzle changed** since the slice: the printer now
  selects another printer profile, so the menu offers **Slice for Shop H2S** at once.

### A printer that is not connected

It can be chosen. Send is off, and four amber lines show: the case's first sentence ("The
printer connector "Alex's house" is offline."); "Send is off until the printer connector is
online again." (or "until the printer is connected"); "Open the printer details to see what to
do."; and how long the sliced plate is kept, with Download. Nothing queues (a queue is its own
backlog entry).

### The order of the Send step's lines

All that apply show under the card, in this order: a refusal with Send off (a plate sliced for
another model or nozzle, a storage card missing or not writable); the chosen entry's line; the
change line; the blue line; the amber warning that a printer takes commands only from Bambu
Lab's apps; the plate-clear line, only while Send is on; under Send, the grey line of a model
not yet seen. The plate-clear line names the printer connector when the group has more than
one: "Check that the plate of Alex's X1C at "Alex's house" is clear and PETG is loaded." then
"Send starts the print at once." After Send the print card names the printer ("16 instances,
on Garage H2S"). A user with a print on one printer may send another plate to another at once.

### The printer-status icon

One glyph, one dot and one word at the right of the header, unchanged for one printer. With
several, the first rule that holds decides:

| Order | When | The icon says |
|---|---|---|
| 1 | A print of this user's own is going on any printer | That print's word and dot ("Printing 61%", "Waiting" in amber). With two, the one waiting for a person, else the latest sent |
| 2 | At least one printer is free | "2 of 3 free", green |
| 3 | None free, at least one connected | "None free", blue, or amber when a printer waits for a person |
| 4 | No printer is connected | "Not connected", grey |

The badge of a last ending shows while any printer's last ending is news to this user. **The
printer details** list every printer: its dot, word and one line ("Alex Chen, 1 h 10 min
left"; "printer connector "Alex's house" offline since 9:12 am"), and its badge. A row opens
that printer's details under "Bambu Lab H2S, 0.6 mm High Flow nozzle · Printer connector:
Shop". At the foot a quiet link, **Printers**, opens the printers' screen.

### The printers' screen, in the configuration area

The section **Printers** lists the printer connectors with their printers under them (under
each printer, the catalog design's line of its printer profile; at the end, its printer
profiles for download), and **Add a printer connector** at the top.

- **A printer connector:** its name, "Online" or "Offline since 9:12 am", its computer's system
  ("a Windows computer"), who paired it and when; **Add a printer**, **Rename**, **Remove**.
- **A printer:** its name, model and nozzle as reported, and state; **Rename**, **Change the
  access code**, **Change the IP address**, **Remove**. No serial number or IP address: the
  state bucket and the relay's records hold neither, and both are on the printer's and its
  printer connector's screens.

**Adding a printer connector.** "1. On a computer next to the printers, start the printer
connector. How to start it." (a link to the guide page) "2. It shows a pairing code. Type it
here, with a name that says where the printer connector is." Fields **Pairing code** and
**Name**, and **Pair**. Then: "The printer connector "Alex's house" is paired. Add its printers
next." The printer connector's own screen says "Paired with PenguinSlicer as "Alex's house"."
and asks nothing about printers; it lists each by the group's name with its IP address.
Nothing else is done at that computer but starting it again after the computer restarts.

**Adding a printer.** Under a printer connector: **Name** ("Garage H2S"), **Serial number**,
**IP address**, **Access code**, with the other-models design's paragraph on Developer Mode
above. Beside them: "On the printer's screen: Settings, then LAN Only for the IP address and
the access code. Settings, then Device for the serial number. LAN Only Mode and Developer Mode
must both be on." While the printer connector checks: "The printer connector "Shop" is
connecting to the printer." The printer is added only once the printer connector has connected
to it, the serial number checked against the printer's own certificate, then the access code
accepted. So the printer must be on, and a typing mistake is caught while the person stands
at the printer's screen.

| Outcome | What the screen says |
|---|---|
| Added | "Garage H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it." |
| Access code rejected | "The printer rejected the access code. Check the access code on the printer's screen, then press Add printer again." |
| Nothing answered | "Nothing answered at that IP address within 15 seconds. Check the IP address on the printer's screen, and that the printer is on." |
| Printer connector offline | "The printer connector "Shop" is offline. Start it, then press Add printer again." |

The other outcomes are in the details. The fields keep what was typed, in the tab's memory
only, until the printer is added or the tab closes.

**Renaming** opens the name in place with **Save**. **Change the access code** and **Change
the IP address** open one field each; the troubleshooting steps link to them. A serial number
is never changed: a different printer is removed and added. **Removing a printer** asks
"Remove Garage H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is added again."
with **Remove** and **Cancel**. **Removing a printer connector** asks "Remove the printer
connector "Alex's house" and its 2 printers? It forgets their access codes." The printer
connector then forgets its pairing and its printers' values, says on its screen that it was
removed, and shows a new pairing code.

**The history.** Each pairing, addition, rename and removal is an entry in the configuration's
history, by name ("Added the printer Garage H2S to the printer connector Shop.", under the
user's name), never with a serial number, address or access code, and with no Put back:
printers are not in the configuration.

## When things fail

- **A printer connector goes offline.** Its printers show Not connected, naming it; others are
  untouched. A print going keeps printing; its card goes quiet until the printer connector
  returns. A switched-off home turns the icon grey only when no printer is connected.
- **A printer its printer connector cannot reach:** the nine cases of
  [a printer that cannot be connected to](../../wizard/README.md#a-printer-that-cannot-be-connected-to),
  for that printer alone. Their sentences name no IP address and no serial number.
- **Removing while a print is going.** Remove is off while a delivery job on that printer (or
  any printer of that printer connector) has not ended: "Garage H2S is printing. Remove it when
  the print has ended." When the printer connector has been offline for that job's whole last
  hour, Remove asks instead: "Alex's X1C was printing when "Alex's house" went offline. Remove
  it anyway? PenguinSlicer will not learn how that print ended." A printer removed while its
  printer connector is offline leaves the group at once; the printer connector forgets it at
  its next contact.
- **Two users at once.** Nothing merges silently. A second rename: "Sam Rivera renamed Garage
  H2S a moment ago.", with the new name shown. A taken name: "Another printer of this group is
  named Garage H2S." One printer added twice to one printer connector is added once; the second
  user reads "The printer connector "Shop" already has this printer, as Garage H2S."

### Adding and removing survive a restart at any moment

The relay restarts at every deploy, and during a deploy two front servers run, each with its
own relay. The settings file is the only copy of a printer's access code, so a restart must
never lose a printer or tell a person something false:

- **A printer the printer connector has added is never lost to a restart.** The group's record
  of the printer is written before the printer connector is asked to add it, and the printer
  connector's report of the printer completes the record, whichever relay hears it.
- **One addition sent twice adds the printer once** and answers "added", never "already has
  this printer". The tab sends it again while it is open when the relay has lost it; the check
  at the printer then runs again.
- **A printer connector forgets a printer only on an explicit word:** that printer, or the
  printer connector itself, named as removed. An answer leaving a printer out, a relay that
  has not read its records, a failed write or a rollback changes nothing in the settings file.
- **A removal is written before it is passed on,** so a restart before the printer connector's
  next contact still reaches it.
- **An addition nobody completes ends** after 10 minutes, and the printers' screen says
  "Garage H2S was not added. Add it again."

## What is kept where, and who can see it

| Where | What it holds about a printer |
|---|---|
| The printer connector's settings file | The serial number, IP address, access code and the printer's id. Readable by the computer's owner only |
| The state bucket | Id, name, printer connector, the model and nozzle last reported, who added it and when, last ending, print stop, when last connected, who last entered its IP address from the page. No serial number, IP address or access code |
| The relay's memory | The printer's state, model and nozzle as last reported. A typed serial number, IP address or access code only while an addition or change passes through to the printer connector; otherwise no part of a serial number and no address |
| The log bucket in R2 | The printer's own messages whole and the printer connector's lines, so serial numbers and IP addresses, beside the printer's id: the owner decided everything may go to R2 for calibration runs, where deletion is under control. No access code: the printer connector replaces it first |
| Sentry | The printer's id and the names the group gave. Never a serial number, address or access code |
| The page | The typed values, in the tab's memory until the printer is added; never in storage, a report or a line |

Every user of the group sees every printer, its state and who is printing; nobody outside the
group sees any of it. A user can make a printer connector at another person's home try any IP
address there; that is a user of the same group, so nothing guards against it.

**Security rules this touches.** "What never rests on the server" grows: the serial number and
IP address leave the state bucket and the relay's records, and pass through the relay's memory
only; the log bucket is the stated exception. The access code stays never logged, never
stored. Who may do what is unchanged: every user may pair, add, change, remove and send.

## New entities and identifiers

| Entity | Identifier | Lasts | Rename and end |
|---|---|---|---|
| Printer connector | Its id, made by the printer connector at its first start | Until removed | Name the group's, 1 to 40 characters. Pairing the same computer again gives a new pairing under the same id |
| Printer | A new id made by the relay when the addition is asked for; a printer paired before this release keeps its id | From the addition until removed | Name the group's, 1 to 40 characters; the id never changes. Adding it again gives a new id |
| An addition | A connection change carrying a serial number, under the printer's id | Until added, or 10 minutes | None |

## The moment this ships: one printer connector release

This design and [other Bambu Lab models](2026-12-15-other-bambu-models-design.md) change the
printer connector; [Sentry](2026-12-15-sentry-design.md) changes nothing in it and reads the
printer's id this design adds to its reports. The changes ship as one release with one
restart, described here, with no old and new together; the other two link to this section.
At the deploy the relay turns each group's paired printer into one printer connector, named
after who paired it and its system ("Sam Rivera's Windows computer"), and one printer named
after its model ("Bambu Lab H2S"), keeping its id, last ending and delivery jobs. No name carries any part of a serial number.

The running printer connector keeps its old code until started again; meanwhile its printer
shows Not connected with "The printer connector "Sam Rivera's Windows computer" needs a
restart to take PenguinSlicer's update." A send not yet started at the printer ends with "The
print did not start: the printer connector needs a restart to take PenguinSlicer's update.
Send it again once it has restarted." A print already going keeps printing, and the restarted
printer connector follows it to its end. A page opened before the deploy sends to the only
printer, or reads "Reload the page to choose a printer." when there are several. A rollback
leaves the group without a printer until the next deploy forward; no settings file loses data.

## Risks and what is not known

- **The settings file is the only copy** of an access code. A lost or wiped computer means its
  printers are added again, with the values read from each printer's screen.
- **Model and nozzle come from the printer.** The H2S answering the question of its model is
  believed, never seen; its nozzle report is seen. The three values' places are seen on the H2S.
- **One printer on two printer connectors** cannot be seen by a server holding no serial
  number. That the printer refuses a second print while one goes is believed, not seen.
- **The log's size.** The day's ceiling on printer messages counts per printer, so one chatty
  printer never cuts another's evidence; more printers, more kept in R2 (the backlog entry
  "Keeping fewer printer messages").

## What the owner must do

Decide the two choices below:
[where the plate's printer is chosen](#the-owners-choice-where-the-plates-printer-is-chosen)
and [who may send to a printer at someone's home](#the-owners-choice-who-may-send-to-a-printer-at-someones-home).
Start the shop's printer connector again once after the deploy; rename it and its printer if
wanted ("Shop", "Shop H2S"). A printer at someone's home is added while that home's computer
and printer are on, since the printer connector must reach it. An agent does the rest.

## The owner's choice: where the plate's printer is chosen

**What it is.** Whether the plate's target can be changed before a slice, or only at Send.

**Today.** One printer, nothing to choose. The H2S's plate is 340 × 320 mm, an X1 Carbon's
256 × 256 mm, about 60% of the area. Slice times on such plates are not measured here.

**Options.** (1) **Only at the Send step**, as the owner's feedback says ("Sending a print is
where a user says which printer"). Cost: nothing more to build. A user who knows the target
but whose plate starts on another lays out and slices once for the wrong printer, then changes
at Send and slices or lays out again; a group with no printer and two printer profiles for
download slices once for the first before it can pick the other. (2) **Also on the Layout
step's line of figures:** the target's name there becomes a small menu with the printer
choice's entries and states; a change before a slice redraws the plate, instances kept from
the centre. Cost: one control on the main screen, on a line already there; no slice wasted.

**Recommendation.** Option 2: the line already names the printer, so the menu adds little
weight, and it saves a slice for the wrong plate in the very case the owner designs for. Once
a plate is sliced, the Send step stays where the printer is changed.

**Not known.** How often a user knows the target before laying out.

## The owner's choice: who may send to a printer at someone's home

**What it is.** Every user is an administrator, so any user may send a print to a printer in
another person's home, and it starts at once whether or not anyone there cleared the plate.

**Today.** One printer, at the shop; any user may send, stop and unpair; the plate-clear line
is the only guard. No send onto an uncleared plate is recorded.

**Options.** (1) **No limit; the place is named at the press**, in the plate-clear line. Cost:
the wording; a careless user can still start a print in someone's empty house. (2) **A printer
may be marked "Only I send to it"** on the printers' screen; others see it greyed with "Alex
Chen keeps Alex's X1C to themselves.". Cost: one setting, one more state in the printer choice
and the icon, a rule for when that user leaves; anyone may clear the mark, so it guards against
a slip, not a person. (3) **Permissions inside a group:** its own backlog entry.

**Recommendation.** Option 1: the slip happens at the press, where the place is now named;
option 2 can be added later without changing anything here.

**Not known.** How the group's people will share printers at homes in practice.

## What this design needs from the others

- [Editing a group's configuration](2026-12-15-editing-a-groups-configuration-design.md): the
  section Printers; history entries for printers, with no Put back; a link to this design's
  rule for the plate's target in place of its own.
- [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md): the printer profile a
  printer's model and nozzle select, its plate's size and height, its list of printer profiles
  for download on the printers' screen, and the rule that fills a profile's form.
- [Other Bambu Lab models](2026-12-15-other-bambu-models-design.md) and
  [Sentry](2026-12-15-sentry-design.md): (other Bambu Lab models) its words for the rows above
  and its printer connector changes in this design's one release; (Sentry) no request body or
  frame variable of the routes that add or change a printer, tested with a planted access code.

## Differences from the code as built

- One paired-printer record per group, holding the serial number, becomes a record per printer
  connector and per printer, holding none. A second pairing is no longer refused.
- The printer connector asks for the printer, serial number and access code at its computer,
  and holds one printer. It asks nothing and holds a list.
- The relay keys a printer by group and printer connector, with one delivery job, print stop
  and last ending per group. It keys it by printer id, one of each per printer.
- The relay keeps part of the serial number and the IP address in memory and shows both on the
  page. It keeps neither; it reads the model from the printer connector's report, and the
  troubleshooting sentences and printer details name no address and no serial number.
- The page holds one printer's status and a send names no printer. It holds all, and a send
  names one. The pairing form, Unpair and the connection fields move to the printers' screen.
- The printer's name comes from the printer; it is the group's. The Layout step's line of
  figures names the plate's target (not built). The day's ceiling counts per printer.
- The plan's Known future work gains an entry: retire the route kept for pages of before once
  the log shows none of its requests for 7 days. Guides to rewrite are listed in the details.
