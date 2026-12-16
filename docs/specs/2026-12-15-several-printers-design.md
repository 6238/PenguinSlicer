# Several printers: design

An Onshape group gets several printers, on several printer connectors, each added and changed
from the page, and a user chooses the printer when sending: three backlog entries of
[Known future work](../plans/penguin-slicer-plan.md#known-future-work), by the owner's decision.
Names, shapes, figures and tests for the builders are in
[the details](2026-12-15-several-printers-design-details.md), not needed to approve it.

**Terms.** An **Onshape group** is the Onshape company or classroom whose users share one
configuration and its printers. A **printer connector** is the small program an Onshape group
runs on a computer on the same network as its printers, which reaches them there and talks to
PenguinSlicer. A **printer** is one Bambu Lab printer that one printer connector serves. The
**relay** is the part of PenguinSlicer's server that printer connectors talk to. A **printer profile** is an Orca
printer profile with a nozzle flow, standard or High Flow, as
[the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) defines it and names on
screen; each printer selects one from the model and nozzle it reports. A printer profile **for
download** is one an Onshape group enabled with no printer behind it. Whether a printer is
**supported** is defined once, in [other Bambu Lab models](2026-12-15-other-bambu-models-design.md#terms);
a printer whose nozzle is not yet known is supported. The **printer choice** is the list of
supported printers and printer profiles for download a user picks from; the **plate's target**
is the item of that list a plate is laid out and sliced for. A printer is **not connected**
when its printer connector is offline or cannot reach it. A **last ending** is how a printer's
last print ended; a **print stop** is a user stopping a print from the page. The
**configuration area** and the **configuration's history** belong to
[the design for editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md).

## The problem

Today an Onshape group has one printer on one printer connector, typed in a terminal at that
computer; a second pairing is refused, and a send names no printer. FRC Team 6238 already has
more: a printer at the shop (the owner's house) and printers at the homes of other people of
the Onshape group, whose computers are often off. When the shop's printer is busy, a user wants
to send the same plate to a free printer elsewhere without doing the work again.

## What the work does

- An Onshape group has several printer connectors, each named ("Shop", "Alex's house"), each
  serving several printers, each added on the page with its serial number, IP address and
  access code, which rest in the printer connector's settings file.
- Each printer has its own status, delivery job, print stop, last ending and error tracking.
- A user chooses the plate's target on the Layout step or at the Send step, keeping the parts,
  layout, profile and settings. Printers are set up in the configuration area.

## What a user sees

### Which printer a plate starts on

One rule picks a new plate's target, for every Onshape group, with printers or without; the
first that holds wins, and a printer PenguinSlicer does not support is skipped at every step:
(1) the printer this user last sent to in this Onshape group, if it is still there; (2) the
Onshape group's first printer by name that is connected; (3) its first printer by name; (4) the
first printer profile enabled for download, in the order the printers' screen lists them; (5)
the built-in default's printer profile, the H2S with the 0.6 mm High Flow nozzle. A plate keeps
its target once it has one, until that target goes.

**The Layout step names the target and lets a user change it.** Its line of figures reads
"Shop H2S: 340 × 320 mm, up to 340 mm tall, 12 mm apart", or for a printer profile with no
printer "Bambu Lab X1 Carbon, 0.4 mm standard nozzle: 256 × 256 mm, …". With two or more items
the name is a small menu of the printer choice's items and states; with one it is plain text.
A change before any slice redraws the plate for the new target, instances kept at their places
measured from the centre, so a user who knows where the parts will print lays them out once.
Once a slice is accepted the name is plain text, and the Send step changes the target.

**When a plate's target goes** (removed, or no longer supported after a nozzle change), the rule
picks the next at once. Before a slice the Layout step redraws the plate and says so in its
messages under the view: "Sam Rivera removed Garage H2S. The parts are now laid out for Shop
H2S." or "PenguinSlicer cannot send to Garage H2S with the nozzle it now reports. The parts are
now laid out for Shop H2S." A sliced plate at the Send step keeps its slice; the choice moves
on with "Sam Rivera removed Garage H2S. Shop H2S is chosen in its place." and goes as any
[change of printer](#changing-the-printer-at-the-send-step). **With no supported printer** the
icon and the Send step read as built with no printer, and the Send step adds "No printer of
this Onshape group can be sent to." with the link **Printers** to the printers' screen.

### The printer choice at the Send step

The first row of the card "What will be printed" is **Printer**: with two or more items a
menu of each supported printer of the Onshape group, by name, with its state, then under "For
download" the printer profiles enabled for download; with one item, its name as plain text.
The plate's target is chosen at first. The Send button names the chosen printer ("Send to
Garage H2S").

**A printer's states**, one table, the same whether the Onshape group has one printer or
several. The words of the model rows are [other Bambu Lab models](2026-12-15-other-bambu-models-design.md)'
and the catalog's, and that design's table of models has the same rows.

| State | In the printer choice | Its row reads | The line when chosen (under the row when greyed) |
|---|---|---|---|
| Free | Can be chosen | "Garage H2S · Free" | None |
| Printing | Can be chosen; Send off, as built | "Shop H2S · Printing 61%, Alex Chen"; for a print not sent from PenguinSlicer, which has no sender, "Shop H2S · Printing 61%" ("Waiting for a person" in amber) | The print card of that print, and "Shop H2S can take a new print once this one ends. PenguinSlicer does not queue prints." |
| Not connected | Can be chosen; Send off | "Alex's X1C · Not connected" | The four amber lines [below](#a-printer-that-is-not-connected) |
| Nozzle not known (supported) | Greyed | "Alex's X1C · Nozzle not known" | "PenguinSlicer reads this printer's nozzle when its printer connector reaches it." |
| A believed model (not yet printed on) | Can be chosen, as any printer | Its state | None at the Send step; the other-models design's first-prints line shows when it is added and on the printers' screen |
| Model not known | Absent | — | On the printers' screen: "Garage printer has not told PenguinSlicer which Bambu Lab model it is.", or when the printer's answer and its serial number disagree, "PenguinSlicer cannot tell which Bambu Lab model Garage printer is." |
| No printer profile: outside the profile catalog, or not offered | Absent | — | On the printers' screen, the catalog design's line: "PenguinSlicer cannot slice for a Bambu Lab H2C." |
| Two nozzles | Absent | — | On the printers' screen: "PenguinSlicer cannot slice for or send to a printer with two nozzles yet." |
| The P2S | Absent | — | On the printers' screen: "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." |

Two more kinds of item: **a printer profile for download** reads "Bambu Lab X1 Carbon, 0.4 mm
standard nozzle" under "For download" and can be chosen, with Send off and Download on; one
the catalog has lost is absent, its line on the printers' screen. **A printer the plate's
filament does not fit** is greyed for this plate ([below](#changing-the-printer-at-the-send-step)).
**Nozzle not known** holds while a printer's reports have named no nozzle (the printer carried
over at [the moment this ships](#the-moment-this-ships-one-printer-connector-release), until its
printer connector reports, or a model whose report carries none). No row is greyed because of
a profile: the catalog design's rule gives every profile a form for every printer profile.

### A printer PenguinSlicer does not support

A printer whose state is absent in the table appears only when it is added, with its line, and
on the printers' screen with that line under it; never in either step's printer choice, the
printer-status icon's counts or the printer details.

### Changing the printer at the Send step

**When the chosen printer is busy or not connected** and another printer is free and takes
the plate as it is, one blue line says so: "Garage H2S is free and can print these parts as
they are laid out." with the link **Choose Garage H2S**. A printer takes a plate as it is when
it selects the plate's printer profile and refuses nothing for it (the nozzle, a source holding
the plate's filament).

**Changing to another item** does one of three things:

| The other item | What happens |
|---|---|
| Same printer profile | The same sliced plate is sent. Nothing is sliced again. |
| Another printer profile, every instance fits | "Alex's X1C is a Bambu Lab X1 Carbon with a 0.4 mm standard nozzle. The parts are sliced again for it." **Slice for Alex's X1C** opens the Preview step, which slices the same parts, layout, profile and settings for it; Next comes back to Send with it chosen. |
| Another printer profile, some instances do not fit as laid out | "3 of 5 instances do not fit on Alex's X1C (256 × 256 mm) as they are laid out." **Lay out for Alex's X1C** opens the Layout step for that printer, with the usual messages and Arrange. Instances keep their places measured from the centre, so a few parts in the middle usually fit a smaller printer untouched. |

- **Settings the user changed** are kept where the other printer profile allows them. Each it
  does not allow is named under the menu ("Layer height 0.42 mm is more than Alex's X1C
  prints, at most 0.28 mm."), and the button becomes **Change settings**, opening the Settings
  step.
- **A filament with no filament profile for the other printer profile** (Bambu PPA-CF has
  none for the A1): that printer's row cannot be chosen for this plate and reads, with the
  Onshape group's name for the filament, "Garage A1 · Not for Black PPA", with the catalog
  design's line under it, which names the catalog filament: "Bambu PPA-CF cannot be printed on
  a Bambu Lab A1 with a 0.4 mm standard nozzle." The page never changes the filament.
- **The way back.** Each printer profile's sliced plate is kept, so going back sends it with no
  new slice; after Lay out for or a failed slice, **Go back to Shop H2S** returns (details).

### A printer that is not connected

It can be chosen; Send is off, with four amber lines, as built: the case's first sentence ("The
printer connector "Alex's house" is offline."); "Send is off until the printer connector is
online again." (or "Send is off until the printer is connected."); "Open the printer details
to see what to do."; and the built "Your sliced plate is kept until 4:15 pm. You can download
the file now.", with Download, which this work does not change. Nothing queues.

### The order of the Send step's lines

All that apply show under the card, in this order: a refusal with Send off (sliced for another
model or nozzle, a storage card missing or not writable); the chosen item's line; the change
line; the blue line; the amber warning that a printer "may not take commands from
PenguinSlicer"; and the plate-clear line, only while Send is on. The plate-clear line keeps its
built words, which name the printer's own plate, and names the printer connector when there are
several: "Check that the plate of Alex's X1C at "Alex's house" is clear and PETG is loaded."
Any user may send to a printer at someone's home, and that line names the place at the press,
where a slip would happen. The print card names the printer ("16 instances, on Garage H2S").

### The printer-status icon

One glyph, one dot and one word at the right of the header, unchanged for one printer. It
counts supported printers only; a printer whose nozzle is not yet known counts as not free.
With no supported printer it reads as built with no printer. With several, the first rule that
holds decides:

| Order | When | The icon says |
|---|---|---|
| 1 | A print of this user's own is going on any printer | That print's word and dot ("Printing 61%", "Waiting" in amber). With two, the one waiting for a person, else the latest sent |
| 2 | At least one printer is free | "2 of 3 free", green |
| 3 | None free, at least one connected | "None free", blue, or amber when a printer waits for a person |
| 4 | No printer is connected | "Not connected", grey |

The badge of a last ending shows while any printer's last ending is news to this user. **The
printer details** list every supported printer, one printer as a list of one: its dot, word, one
line ("Alex Chen, 1 h 10 min left"; "printer connector "Alex's house" offline since 9:12 am")
and badge. A row opens under it the printer's details as built (its troubleshooting and last
ending), headed "Bambu Lab H2S, 0.6 mm High Flow nozzle · Printer connector: Shop · Serial
number ending 7Q2X". A quiet link at the foot, **Printers**, opens the printers' screen.

### The printers' screen, in the configuration area

The **printers' screen** is the section **Printers** of the configuration area. It lists the
printer connectors with their printers under them, then the printer profiles for download, and
**Add a printer connector** at the top; with none yet it reads "No printer connector is paired
yet." It has no Save: each change on it takes effect when its button is pressed.

- **A printer connector:** its name, "Online" or "Offline since 9:12 am", its computer's system
  ("a Windows computer"), "Paired by Alex Chen on Tue Dec 15"; **Add a printer**, **Rename**,
  **Remove**.
- **A printer:** its name, the catalog design's line of its printer profile ("Bambu Lab H2S,
  0.6 mm High Flow nozzle"), "Serial number ending 7Q2X" to tell printers apart, and its state
  in the printer choice's words; **Rename**, **Change the access code**, **Change the IP
  address**, **Remove**. A printer PenguinSlicer does not support shows its line in place of
  its printer profile's and no state. No IP address and never the whole serial number: the
  printer's own screen shows both, and the printer connector's screen shows the IP address.
- **A printer that may be on two printer connectors:** when two printers of the Onshape group
  report the same model and the same last four characters, both carry an amber line: "Garage
  H2S and Shop H2S are both Bambu Lab H2S printers with serial numbers ending 7Q2X. If they are
  one printer, remove one of them.", also after "Added" once the model is known. A warning,
  never a refusal: two printers can share four characters.

**Adding a printer connector** opens a form in place at the top. "1. On a computer on the same
network as the printers, start the printer connector. How to start it." (a link to the guide
page) "2. It shows a pairing code. Type it here, with a name that says where the printer
connector is." Fields **Pairing code** and **Name**, then **Pair** and **Cancel**; then "The
printer connector "Alex's house" is paired. Add its printers next." A wrong code reads, as
built, "No printer connector is showing that code right now." / "Check the code and try again
in a moment."; the other refusals (a taken name, too many) are in the details. Its own screen
says "Paired with PenguinSlicer as "Alex's house"." and lists each printer by name with its IP
address; nothing else is done at that computer.

**Adding a printer.** **Add a printer** opens a form in place under its printer connector:
**Name** ("Garage H2S"), **Serial number**, **IP address**, **Access code**, with the
other-models design's sentence on LAN Only Mode and Developer Mode above them and, beside them,
its link to where each value is on the printer's screen; then **Add printer** and **Cancel**.
Meanwhile: "The printer connector "Shop" is connecting to the printer." It is added only once
connected, the serial number checked against the printer's own certificate, then the access
code accepted, so a typing mistake is caught at the printer's screen.

| Outcome | What the screen says |
|---|---|
| Added | "Garage H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it." For a believed model, the other-models design's first-prints line follows. For a printer PenguinSlicer does not support, its line replaces the second sentence: "Garage H2D is added. PenguinSlicer cannot slice for or send to a printer with two nozzles yet." |
| Access code rejected | "The printer rejected the access code. Check the access code on the printer's screen, then press Add printer again." |
| The printer connector offline | "The printer connector "Shop" is offline. Start it, then press Add printer again." |
| Not finished in time | "The printer connector "Shop" did not finish adding Garage H2S within 10 minutes. Press Add printer again." |

The other outcomes are in the details. The fields keep what was typed, in the tab's memory
only, until the printer is added or the tab closes. **Rename** opens the name as a field in
place, with **Save** and **Cancel**; a taken name shows under it: "Another printer of this
Onshape group is named Garage H2S." **Change the access code** and **Change the IP address**
open one field each, with **Change** and **Cancel**, and show the results a change shows in the
printer details as built. A serial number is never changed: a different printer is removed and
added.

**Removing a printer** is possible at any time, printing or not, its printer connector online
or offline; Remove is never off. It asks "Remove Garage H2S? Nobody in 6238 (Popcorn Penguins)
can send to it until it is added again.", with **Remove** and **Cancel**. When a print is going
the second sentence is "Alex Chen's print on it keeps printing, but PenguinSlicer stops
following it.", or for a print not sent from PenguinSlicer "The print on it keeps printing, but
PenguinSlicer stops following it." Once the server has answered, the screen shows "Removed the
printer Garage H2S." and the printer leaves the page: the printer choice, the icon, the printer
details and the printers' screen. Its printer connector drops it, with its serial number, IP
address and access code, at its next contact, at once when online. The sender of a delivery job
on it reads one of three endings on the print card, by how far the job had gone:

| How far | The print card reads |
|---|---|
| The print had not been started at the printer | "Sam Rivera removed Garage H2S before the print started. Choose another printer, then send again." |
| The start was sent and not yet seen | "Sam Rivera removed Garage H2S as the print was starting. Check the printer's screen to see whether it started." |
| The print is going | "Sam Rivera removed Garage H2S, and PenguinSlicer no longer follows this print. Check the printer's screen to see how it ends." |

A user whose print stop had not reached the printer reads "Sam Rivera removed Garage H2S before
the stop reached it. Stop the print on the printer's screen." A send from a tab that still
lists the printer is refused with "Sam Rivera removed Garage H2S. Choose another printer, then
send.", and that tab's menu drops it at once. Files already on the printer stay there.

**Removing a printer connector** is possible at any time, online or offline. It asks "Remove
the printer connector "Alex's house" and its 2 printers? If it will not run again, delete its
folder on that computer, which holds their access codes.", with **Remove** and **Cancel** and
one line under it for each print going, in the two forms above ("Alex Chen's print on Garage
H2S keeps printing, but PenguinSlicer stops following it."). Once removed the screen shows
"Removed the printer connector "Alex's house" and its 2 printers."; its printers leave the
page, their jobs end as above, and it loses its access at once. When it next reaches
PenguinSlicer, or is paired again, it is told its pairing was removed and clears that
pairing's printers (the server keeps the record of the removal until then). It never clears
printers on a mere refusal, since its settings file is the only copy of the access codes: one
that never reaches PenguinSlicer again, or whose record the server lost, keeps them until
someone deletes its folder on that computer.

**Pairing the same computer again** gives a new pairing under the same id: it keeps its
printers while its record is still paired, starts with none after a recorded removal, and with
no record keeps them as unknown to PenguinSlicer, which the page does not show.

**The history.** Each pairing, addition, rename and removal is one entry in the configuration's
history, written once, by name ("Added the printer Garage H2S to the printer connector Shop."),
with no Put back; removing a printer connector is one entry naming it and its printers.

## When things fail

- **A printer connector goes offline.** Its printers show Not connected, naming it; a print
  going keeps printing, its card quiet until the printer connector returns. **A printer it
  cannot reach** shows the nine cases of
  [a printer that cannot be connected to](../../wizard/README.md#a-printer-that-cannot-be-connected-to),
  for that printer alone.
- **Two users at once.** Of two renames the later wins, both in the history. One printer added
  twice to one printer connector is added once; the second user reads "The printer connector
  "Shop" already has this printer, as Garage H2S."

### Adding and removing hold through restarts and a network that comes and goes

The relay restarts at every deploy, when two front servers run, each with its own relay; a
printer connector at a home may lose its network for a moment or a day. The requirements:

- **One press of Add printer adds one printer,** however often the page's request or its
  answer is lost or repeated: the page names the addition, so a repeat is known as the same.
- **An addition ends added or not added, in the relay's records and the settings file alike,**
  never half done: not added when nobody completes it within 10 minutes of the press. Its
  expiry and its completion cannot both win.
- **A removal is one decision, recorded once.** Everything that follows from it is completed
  from that record by whichever relay next reads it, each step safe to repeat, so a removal
  asked once always completes, whatever the order of a printer connector restart, a deploy,
  two relays alive at once, a lost request, a lost answer, a repeated request and a reconnect.
- **An addition in flight never writes an access code after a removal** of its printer or of
  its printer connector's pairing; it is abandoned.
- **No start after a removal.** A start sent before goes on unfollowed, with the matching
  ending above.
- **A removal never undoes a later addition or pairing:** the same printer added again gets a
  new id. **A printer connector forgets a printer only on an explicit word** naming that printer, or
  naming its own pairing as removed. No refusal, lost record, restored state bucket, deploy
  overlap or changed key ever clears a printer: when in doubt, it keeps.

**How it is verified.** These requirements and the details' table of required orderings are
the fixed part. Tests put the events in each listed order, with fakes that hold, drop or
repeat every request and answer, on a clock the test moves; each ends with the printer in both
places or in neither, the true result on the page, and no start after a removal.

## What is kept where, and who can see it

| Where | What it holds about a printer |
|---|---|
| The printer connector's settings file | The serial number, IP address, access code and the printer's id. Readable by the computer's owner only |
| The state bucket | Id, name, printer connector, the last four characters of its serial number, the model and nozzle last reported, who added it and when, last ending, print stop, when last connected, who last changed its IP address from the page and when. No whole serial number, IP address or access code |
| The relay's memory | The printer's state, model, nozzle and the last four characters of its serial number. A typed serial number, IP address or access code only while an addition or change passes through to the printer connector |
| The log bucket in R2 | The printer's own messages whole, and the printer connector's lines about reaching a printer, which name the IP address tried: whole serial numbers and IP addresses, beside the printer's id. No access code: the printer connector replaces it first. Never printed to the service's own log at Railway |
| Sentry | The printer's id, the last four characters of its serial number, the names the Onshape group gave, which nothing checks, and the printer's fault text. Never a whole serial number, an IP address or an access code |
| The page | The last four characters of each printer's serial number, in the printers' screen and the printer details. The typed values, in the tab's memory until the printer is added; never in storage, a report or a line. Never an IP address otherwise |

**The log bucket is the one place on the server where a whole serial number or IP address
rests, by the owner's decision:** everything may go to R2 for calibration runs, where the owner
controls its deletion (the backlog entry "Keeping fewer printer messages"). The relay's lines
keep, as today, the public address each printer connector's request came from. Every user of
the Onshape group sees every printer, its state and who is printing, and may pair, add, change,
remove and send; nobody outside it sees any of it. A user can make a printer connector at
another person's home try any IP address there, and nothing guards it.

## New entities and identifiers

| Entity | Identifier | Lasts | Rename and end |
|---|---|---|---|
| Printer connector | Its id, made by the printer connector at its first start | Until removed; the record of its removal until that computer pairs again | Name the Onshape group's, 1 to 40 characters. Pairing the same computer again gives a new pairing under the same id |
| Printer | Made from the addition's id; a printer paired before this release keeps its id | From the addition until removed | Name the Onshape group's, 1 to 40 characters; the id never changes. Adding it again gives a new id |
| An addition | Made by the page at the press of Add printer, sent with every repeat | Until added, or 10 minutes after the press | None |

## The moment this ships: one printer connector release

This design's and [other Bambu Lab models](2026-12-15-other-bambu-models-design.md)' changes to
the printer connector ship as one release with one restart, with no old and new together. At
the deploy the relay turns
each paired printer into one printer connector, named after who paired it and its system ("Sam
Rivera's Windows computer"), and one printer named after its model ("Bambu Lab H2S"), keeping
its id, last ending and delivery jobs; no name carries any part of a serial number. Until that
printer connector restarts, its printer shows Not connected with "The printer connector "Sam
Rivera's Windows computer" needs a restart to take PenguinSlicer's update.", and a send not yet
started ends with "The print did not start, because the printer connector needs a restart to
take PenguinSlicer's update. Send it again once it has restarted." A print going is followed to its
end after the restart. A page opened before the deploy sends to the only printer, or reads
"Reload the page to choose a printer." A rollback is not designed for: PenguinSlicer is in
early development and the owner is its one real user.

## Risks and what is not known

- **The settings file is the only copy** of an access code: a lost computer's printers are
  added again, and nothing clears it on doubt.
- **Model and nozzle come from the printer.** The H2S answering the question of its model is
  seen once (Sun 2026-12-13, in the hosted log); its nozzle report, and where its screen shows
  the three values, are seen. That a printer refuses a second print while one goes is believed.
- **The log's size.** The day's ceiling on printer messages counts per printer, shown by a test
  and an hourly line per printer saying since when it counts (the count is in the relay's
  memory and starts again at each deploy).

## What the owner must do

Start the shop's printer connector once after the deploy; add a printer at someone's home while
that computer and printer are on. No choice is left here.

## What this design needs from the others

[Editing](2026-12-15-editing-a-groups-configuration-design.md): the section Printers and
history entries. [The catalog](2026-12-15-wider-profile-catalog-design.md): the printer profile
a model and nozzle select, its plate's size, the printer profiles for download, the rule that
fills a profile's form. [Other models](2026-12-15-other-bambu-models-design.md): supported, its
rows' words, its printer connector changes. [Sentry](2026-12-15-sentry-design.md): nothing of
the never list from the routes that add or change a printer, nor their exception messages.

## Differences from the code as built

- Today one paired-printer record per Onshape group holds the serial number; with this design
  a record per printer connector and per printer holds its last four characters. Today the
  printer connector asks for one printer at its computer; with this design it asks nothing and
  holds a list. Today the relay keys by printer connector and shows part of the serial number
  and the IP address; with this design it keys by printer and shows the last four characters
  only, and the day's ceiling counts per printer.
- Today the page holds one printer, shows every model and names it as the printer does; with
  this design it holds all, shows supported printers only, with the Onshape group's names.
  Pairing, Unpair (refused while a print goes) and the connection fields move to the printers'
  screen. Today a printer connector stops on a refusal that names no removal; with this design
  it keeps trying, its printers kept.
- Known future work gains the retirement of the route kept for pages of before, by the editing
  design's 7-day rule.
