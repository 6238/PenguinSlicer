# Several printers: design

An Onshape group gets several printers, on several printer connectors, each added and changed
from the page, and a user chooses the printer when sending: three backlog entries of
[Known future work](../plans/penguin-slicer-plan.md#known-future-work), on the owner's direction
([the owner's feedback](../orchestration/before-other-teams/owner-feedback.md), section 1).
Names, shapes, figures and tests for the builders are in
[the details](2026-12-15-several-printers-design-details.md), not needed to approve it.

**Terms.** An **Onshape group** is the Onshape company or classroom whose users share one
configuration and its printers. A **printer connector** is the small program an Onshape group
runs on a computer on the same network as its printers, which reaches them there and talks to
PenguinSlicer. A **printer** is one Bambu Lab printer that one printer connector serves. The
**relay** is the part of PenguinSlicer's server that printer connectors talk to; it keeps what
it hears in memory and its records in the state bucket. A **printer profile** is an Orca
printer profile with a nozzle flow, standard or High Flow, as
[the wider profile catalog](2026-12-15-wider-profile-catalog-design.md) defines it; each
printer selects one from the model and nozzle it reports. A printer profile **for download**
is one an Onshape group enabled with no printer behind it. Whether a printer is **supported**
is defined once, in [other Bambu Lab models](2026-12-15-other-bambu-models-design.md#terms),
which owns which models PenguinSlicer sends to; a printer whose nozzle is not yet known is
supported. This design owns [where a printer that is not supported shows](#a-printer-penguinslicer-does-not-support).
The **printer choice** is the list of supported printers and printer profiles for download a
user picks from; the **plate's target** is the entry a plate is laid out and sliced for. A
printer is **not connected** when its printer connector is offline or cannot reach it. A
**last ending** is how a printer's last print ended; a **print stop** is a user stopping a
print from the page. The **configuration area**, where all configuration is reached, and the
**configuration's history**, its record of changes, belong to
[the design for editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md).

## The problem

Today an Onshape group has one printer on one printer connector, typed in a terminal at that
computer; a second pairing is refused, and a send names no printer. FRC Team 6238 already has
more: a printer at the shop (the owner's house) and printers at the homes of other people of
the Onshape group, whose computers are often off. When the shop's printer is busy, a user wants
to send the same plate to a free printer elsewhere without doing the work again.

## What the work does

- An Onshape group has several printer connectors, each named by a user ("Shop", "Alex's
  house"), each serving several printers. A printer connector's own computer only pairs it.
- A user adds a printer on the page with its serial number, IP address and access code, read
  from the printer's screen; they rest in its printer connector's settings file.
- Each printer has its own status, delivery job, print stop, last ending and error tracking.
- A user chooses the plate's target on the Layout step or at the Send step, and can change it
  at the Send step keeping the parts, layout, profile and settings.
- Printers are set up in the configuration area, and every change to them is in its history.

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
"Shop H2S: 340 × 320 mm, up to 340 mm tall, 12 mm apart", and the target's name is a small menu
with the printer choice's entries and states. A change before any slice redraws the plate for
the new target, instances kept at their places measured from the centre, so a user who knows
where the parts will print lays them out once. After a slice the Send step changes it.

**When a plate's target goes** (removed, or no longer supported after a nozzle change), the rule
picks the next at once. Before a slice the Layout step redraws the plate: "Sam Rivera removed
Garage H2S. The parts are now laid out for Shop H2S." (or "PenguinSlicer cannot send to Garage
H2S with the nozzle it now reports. ..."). A sliced plate at the Send step keeps its slice; the
choice moves on with "Sam Rivera removed Garage H2S. Shop H2S is chosen in its place." and goes
as any [change of printer](#changing-the-printer-at-the-send-step). **With no supported
printer** the icon and the Send step read as with no printer, linking to the printers' screen.

### The printer choice at the Send step

The first row of the card "What will be printed" is **Printer**: with two or more entries a
menu of each supported printer of the Onshape group, by name, with its state, then under "For
download" the printer profiles enabled for download ("Bambu Lab X1 Carbon, 0.4 mm nozzle");
with one entry, the name as plain text. The plate's target is chosen at first. The Send button
names the chosen printer ("Send to Garage H2S"); for a printer profile for download, Send is
off and Download stays.

**A printer's states**, one table, the same whether the Onshape group has one printer or
several. The words of the model rows are [other Bambu Lab models](2026-12-15-other-bambu-models-design.md)'
and the catalog's, and that design's table of models has the same rows.

| State | In the printer choice | Its row reads | The line when chosen (under the row when greyed) |
|---|---|---|---|
| Free | Can be chosen | "Garage H2S · Free" | None |
| Printing | Can be chosen | "Shop H2S · Printing 61%, Alex Chen" ("Waiting for a person" in amber) | The print card of that print, and "Shop H2S can take a new print once this one ends. PenguinSlicer does not queue prints." |
| Not connected | Can be chosen | "Alex's X1C · Not connected" | The four amber lines [below](#a-printer-that-is-not-connected) |
| Nozzle not known (supported) | Greyed | "Alex's X1C · Nozzle not known" | "PenguinSlicer reads this printer's nozzle when its printer connector reaches it." |
| A believed model (not yet printed on) | Can be chosen, as any printer | Its state | None at the Send step; the other-models design's first-prints paragraph shows when it is added and on the printers' screen |
| Model not known | Absent | — | On the printers' screen: "Garage printer has not told PenguinSlicer which Bambu Lab model it is.", or when the printer's answer and its serial number disagree, "PenguinSlicer cannot tell which Bambu Lab model Garage printer is." |
| No printer profile: outside the profile catalog, or not offered | Absent | — | On the printers' screen, the catalog design's line: "PenguinSlicer cannot slice for a Bambu Lab H2C." |
| Two nozzles | Absent | — | On the printers' screen, the other-models design's line for two nozzles |
| The P2S | Absent | — | On the printers' screen, the other-models design's line for the P2S |

**Nozzle not known** holds while a printer's reports have named no nozzle (the printer carried
over at [the moment this ships](#the-moment-this-ships-one-printer-connector-release), until its
printer connector reports, or a model whose report carries none). No row is greyed because of
a profile: the catalog design's rule gives every profile a form for every printer profile.

### A printer PenguinSlicer does not support

A printer whose state is absent in the table appears only when it is added, with its line, and
on the printers' screen with that line under it; never in either step's printer choice, the
printer-status icon's counts or the printer details. Configuration stays off the main screens,
so a user who slices and sends never meets a printer that cannot be used.

### Changing the printer at the Send step

**When the chosen printer is busy or not connected** and another printer is free and takes
the plate as it is, one blue line says so: "Garage H2S is free and can print these parts as
they are laid out." with the link **Choose Garage H2S**. A printer takes a plate as it is when
it selects the plate's printer profile and refuses nothing for it (the nozzle, a source holding
the plate's filament).

**Changing to another entry** does one of three things:

| The other entry | What happens |
|---|---|
| Same printer profile | The same sliced plate is sent. Nothing is sliced again. |
| Another printer profile, every instance fits | "Alex's X1C is a Bambu Lab X1 Carbon with a 0.4 mm nozzle. The parts are sliced again for it." **Slice for Alex's X1C** opens the Preview step, which slices the same parts, layout, profile and settings for it; Next comes back to Send with it chosen. |
| Another printer profile, some instances do not fit as laid out | "3 of 5 instances do not fit on Alex's X1C (256 × 256 mm) as they are laid out." **Lay out for Alex's X1C** opens the Layout step for that printer, with the usual messages and Arrange. Instances keep their places measured from the centre, so a few parts in the middle usually fit a smaller printer untouched. |

- **Settings the user changed** are kept where the other printer profile allows them. Each it
  does not allow is named under the menu ("Layer height 0.42 mm is more than Alex's X1C
  prints, at most 0.28 mm."), and the button becomes **Change settings**, opening the Settings
  step.
- **A filament with no filament profile for the other printer profile** (G-Flex PETG fits
  only the H2S): that printer's row cannot be chosen for this plate and reads "Alex's X1C ·
  Not for G-Flex PETG", with the catalog design's line under it: "G-Flex PETG has no profile
  for a Bambu Lab X1 Carbon with a 0.4 mm nozzle." The page never changes the filament.
- **The way back.** Each printer profile's sliced plate is kept, so going back sends it with no
  new slice; after Lay out for or a failed slice, **Go back to Shop H2S** returns (details).

### A printer that is not connected

It can be chosen; Send is off, with four amber lines: the case's first sentence ("The printer
connector "Alex's house" is offline."); "Send is off until the printer connector is online
again." (or "until the printer is connected"); "Open the printer details to see what to do.";
and how long the sliced file is kept, with Download. Nothing queues.

### The order of the Send step's lines

All that apply show under the card, in this order: a refusal with Send off (sliced for another
model or nozzle, a storage card missing or not writable); the chosen entry's line; the change
line; the blue line; the amber warning that a printer takes commands only from Bambu Lab's
apps; and the plate-clear line, only while Send is on. The plate-clear line keeps its built
words, which name the printer's own plate, and names the printer connector when there are
several: "Check that the plate of Alex's X1C at "Alex's house" is clear and PETG is loaded."
Any user may send to a printer at someone's home, and that line names the place at the press,
where a slip would happen. The print card names the printer ("16 instances, on Garage H2S").

### The printer-status icon

One glyph, one dot and one word at the right of the header, unchanged for one printer. It
counts supported printers only; a printer whose nozzle is not yet known counts as not free.
With several, the first rule that holds decides:

| Order | When | The icon says |
|---|---|---|
| 1 | A print of this user's own is going on any printer | That print's word and dot ("Printing 61%", "Waiting" in amber). With two, the one waiting for a person, else the latest sent |
| 2 | At least one printer is free | "2 of 3 free", green |
| 3 | None free, at least one connected | "None free", blue, or amber when a printer waits for a person |
| 4 | No printer is connected | "Not connected", grey |

The badge of a last ending shows while any printer's last ending is news to this user. **The
printer details** list every supported printer: its dot, word, one line ("Alex Chen, 1 h 10 min
left"; "printer connector "Alex's house" offline since 9:12 am") and badge. A row opens its
details under "Bambu Lab H2S, 0.6 mm High Flow nozzle · Printer connector: Shop · Serial number
ending 7Q2X". A quiet link at the foot, **Printers**, opens the printers' screen.

### The printers' screen, in the configuration area

The **printers' screen** is the section **Printers** of the configuration area. It lists the
printer connectors with their printers under them (under each printer, the catalog design's
line of its printer profile, or for one PenguinSlicer does not support, its line; at the end,
the printer profiles for download), and **Add a printer connector** at the top.

- **A printer connector:** its name, "Online" or "Offline since 9:12 am", its computer's system
  ("a Windows computer"), who paired it and when; **Add a printer**, **Rename**, **Remove**.
- **A printer:** its name, model and nozzle as reported, "Serial number ending 7Q2X" to tell
  printers apart, and state; **Rename**, **Change the access code**, **Change the IP address**,
  **Remove**. No IP address and never the whole serial number: the printer's own screen shows
  both, and the printer connector's screen shows the IP address.
- **A printer that may be on two printer connectors:** when two printers of the Onshape group
  report the same model and the same last four characters, both carry an amber line: "Garage
  H2S and Shop H2S are both Bambu Lab H2S printers with serial numbers ending 7Q2X. If they are
  one printer, remove one of them.", also after "Added" once the model is known. A warning,
  never a refusal: two printers can share four characters.

**Adding a printer connector.** "1. On a computer on the same network as the printers, start
the printer connector. How to start it." (a link to the guide page) "2. It shows a pairing
code. Type it here, with a name that says where the printer connector is." Fields **Pairing
code** and **Name**, and **Pair**; then "The printer connector "Alex's house" is paired. Add
its printers next." Its own screen says "Paired with PenguinSlicer as "Alex's house"." and
lists each printer by name with its IP address; nothing else is done at that computer.

**Adding a printer.** Under a printer connector: **Name** ("Garage H2S"), **Serial number**,
**IP address**, **Access code**, with the other-models design's paragraph on Developer Mode
above. Beside them: "On the printer's screen: Settings, then LAN Only for the IP address and
the access code. Settings, then Device for the serial number. LAN Only Mode and Developer Mode
must both be on." Meanwhile: "The printer connector "Shop" is connecting to the printer." It is
added only once connected, the serial number checked against the printer's own certificate,
then the access code accepted, so a typing mistake is caught at the printer's screen.

| Outcome | What the screen says |
|---|---|
| Added | "Garage H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it." For a believed model, the other-models design's first-prints paragraph follows; for a printer PenguinSlicer does not support, its line in place of the second sentence |
| Access code rejected | "The printer rejected the access code. Check the access code on the printer's screen, then press Add printer again." |
| Not finished in time | "The printer connector "Shop" did not finish adding Garage H2S within 10 minutes. Press Add printer again." |

The other outcomes are in the details. The fields keep what was typed, in the tab's memory
only, until the printer is added or the tab closes. **Renaming** opens the name in place;
**Change the access code** and **Change the IP address** open one field each. A serial number
is never changed: a different printer is removed and added.

**Removing a printer** is possible at any time, printing or not, its printer connector online
or offline; Remove is never off. It asks "Remove Garage H2S? Nobody in 6238 (Popcorn Penguins)
can send to it until it is added again.", adding "Alex Chen's print on it keeps printing, and
PenguinSlicer stops following it." when a print is going, with **Remove** and **Cancel**. Once
the server has answered, the printer leaves the page: the printer choice, the icon, the printer
details and the printers' screen. Its printer connector drops it, with its serial number, IP
address and access code, at its next contact, at once when online. The sender of a delivery job
on it reads one of three endings on the print card, by how far the job had gone:

| How far | The print card reads |
|---|---|
| The print had not been started at the printer | "Sam Rivera removed Garage H2S before the print started. Choose another printer, then send again." |
| The start was sent and not yet seen | "Sam Rivera removed Garage H2S as the print was starting. Check the printer's screen to see whether it started." |
| The print is going | "Sam Rivera removed Garage H2S. PenguinSlicer no longer follows this print. Check the printer's screen to see how it ends." |

A user whose print stop had not reached the printer reads "Sam Rivera removed Garage H2S before
the stop reached it. Stop the print on the printer's screen." A send from a tab that still
lists the printer is refused with "Sam Rivera removed Garage H2S. Choose another printer, then
send.", and that tab's menu drops it at once. Files already on the printer stay there.

**Removing a printer connector** is possible at any time, online or offline. It asks "Remove
the printer connector "Alex's house" and its 2 printers? Nobody in 6238 (Popcorn Penguins) can
send to them until they are added again. If the printer connector on that computer will not
run again, delete its folder there: it holds these printers' access codes.", with a sentence
for each print going. Its printers leave the page, their jobs end as above, and it loses its
access at once. When it next reaches PenguinSlicer, or is paired again, it is told its pairing
was removed and clears that pairing's printers (the server keeps the record of the removal
until then). It never clears printers on a mere refusal, since its settings file is the only
copy of the access codes: one that never reaches PenguinSlicer again, or whose record the
server lost, keeps them until someone deletes its folder on that computer.

**Pairing the same computer again** gives a new pairing under the same id. While its record is
still paired, it keeps its printers; after a removal the server records, it starts with none;
when the server holds no record of its earlier pairing, it keeps its printers as unknown to
PenguinSlicer, says so on its own screen, and the page shows nothing for them.

**The history.** Each pairing, addition, rename and removal is one entry in the configuration's
history, written once however often the change is repeated, by name ("Added the printer Garage
H2S to the printer connector Shop."), never with a serial number, IP address or access code,
and with no Put back. Removing a printer connector is one entry naming it and its printers.

## When things fail

- **A printer connector goes offline.** Its printers show Not connected, naming it; a print
  going keeps printing, its card quiet until the printer connector returns.
- **A printer its printer connector cannot reach:** the nine cases of
  [a printer that cannot be connected to](../../wizard/README.md#a-printer-that-cannot-be-connected-to),
  for that printer alone, naming no IP address and no serial number.
- **Two users at once.** Two renames: the later wins, both are in the history, and each page
  shows the name the server answers. A taken name: "Another printer of this group is named
  Garage H2S." One printer added twice to one printer connector is added once; the second user
  reads "The printer connector "Shop" already has this printer, as Garage H2S."

### Adding and removing hold through restarts and a network that comes and goes

The relay restarts at every deploy, when two front servers run, each with its own relay; a
printer connector at a home may lose its network for a moment or a day. The requirements:

- **One press of Add printer adds one printer,** however often the page's request or its
  answer is lost or repeated: the page names the addition, so a repeat is known as the same.
- **An addition ends added or not added, in the relay's records and the settings file alike,**
  never half done: not added, with the sentence above, when nobody completes it within 10
  minutes of the press (the tab that asked was closed before the printer connector took it).
  Its expiry and its completion cannot both win.
- **A removal is one decision, recorded once.** Everything that follows from it (its printers'
  records, their delivery jobs ending, the history entry, the word to the printer connector) is
  completed from that record by whichever relay next reads it, and repeating any step is safe,
  so a restart between any two writes leaves nothing half done. A removal asked once always
  completes and its record settles, whatever the order of a printer connector restart, a front
  server restart (a deploy), two relays alive at once, a lost request, a lost answer, a
  repeated request and a reconnect.
- **An addition in flight never writes an access code after a removal.** An addition collected
  by the printer connector, waiting or being checked at the printer, when its printer is
  removed or the printer connector is told its pairing was removed, is abandoned.
- **No start after a removal.** Once the removal is written, no relay lets a delivery job on
  that printer start, and a printer connector told of it starts none. A start sent before goes
  on unfollowed, with the matching ending above.
- **A removal never undoes a later addition or pairing.** The same printer added again gets a
  new id. A repeat of an old removal, or a refusal meant for an earlier pairing of a printer
  connector, changes nothing that came after it.
- **A printer connector forgets a printer only on an explicit word** naming that printer, or
  naming its own pairing as removed. No refusal, lost record, restored state bucket, deploy
  overlap or changed key ever clears a printer: when in doubt, it keeps.

**How it is verified.** These requirements and the details' table of required orderings are
the fixed part: the build is held to them, not to particular messages. Tests put the events in
each listed order, with fakes that hold, drop or repeat every request and answer, on a clock
the test moves. Each ends with the printer in both the relay's records and the settings file,
in neither, or kept as unknown where this spec says so; no record left removing once its
printer connector was heard from or removed; the true result on the page; no start after it.

## What is kept where, and who can see it

| Where | What it holds about a printer |
|---|---|
| The printer connector's settings file | The serial number, IP address, access code and the printer's id. Readable by the computer's owner only |
| The state bucket | Id, name, printer connector, the last four characters of its serial number, the model and nozzle last reported, who added it and when, last ending, print stop, when last connected, who last changed its IP address from the page and when. No whole serial number, IP address or access code |
| The relay's memory | The printer's state, model, nozzle and the last four characters of its serial number. A typed serial number, IP address or access code only while an addition or change passes through to the printer connector |
| The log bucket in R2 | The printer's own messages whole, and the printer connector's lines about reaching a printer, which name the IP address tried: whole serial numbers and IP addresses, beside the printer's id. No access code: the printer connector replaces it first. These lines are never printed to the service's own log at Railway |
| Sentry | The printer's id and the names the Onshape group gave, which nothing checks. Never any part of a serial number, an IP address or an access code |
| The page | The last four characters of each printer's serial number, in the printers' screen and the printer details. The typed values, in the tab's memory until the printer is added; never in storage, a report or a line. Never an IP address otherwise |

**The log bucket is the one place on the server where a whole serial number or IP address
rests, by the owner's decision:** everything may go to R2 for calibration runs, where the owner
controls when and how it is deleted (section 4 of the owner's feedback, and the backlog entry
"Keeping fewer printer messages"). The history, Sentry, the state bucket, the relay's records
and the page hold no whole serial number, IP address or access code. That rule is about the
printer's IP address on its own network; the relay's lines keep, as today, the public address
each printer connector's request came from. The access code is never logged, never stored.

Every user of the Onshape group sees every printer, its state and who is printing, and may
pair, add, change, remove and send; nobody outside it sees any of it. A user can make a
printer connector at another person's home try any IP address there, and nothing guards it.

## New entities and identifiers

| Entity | Identifier | Lasts | Rename and end |
|---|---|---|---|
| Printer connector | Its id, made by the printer connector at its first start | Until removed; the record of its removal until that computer pairs again | Name the Onshape group's, 1 to 40 characters. Pairing the same computer again gives a new pairing under the same id |
| Printer | Made from the addition's id; a printer paired before this release keeps its id | From the addition until removed | Name the Onshape group's, 1 to 40 characters; the id never changes. Adding it again gives a new id |
| An addition | Made by the page at the press of Add printer, sent with every repeat | Until added, or 10 minutes after the press | None |

## The moment this ships: one printer connector release

This design's and [other Bambu Lab models](2026-12-15-other-bambu-models-design.md)' changes to
the printer connector ship as one release with one restart, with no old and new together
([Sentry](2026-12-15-sentry-design.md) changes nothing in it). At the deploy the relay turns
each paired printer into one printer connector, named after who paired it and its system ("Sam
Rivera's Windows computer"), and one printer named after its model ("Bambu Lab H2S"), keeping
its id, last ending and delivery jobs; no name carries any part of a serial number. Until that
printer connector restarts, its printer shows Not connected with "The printer connector "Sam
Rivera's Windows computer" needs a restart to take PenguinSlicer's update.", and a send not yet
started ends with "The print did not start. The printer connector needs a restart to take
PenguinSlicer's update. Send it again once it has restarted." A print going is followed to its
end after the restart. A page opened before the deploy sends to the only printer, or reads
"Reload the page to choose a printer." A rollback is not designed for: PenguinSlicer is in
early development and the owner is its one real user.

## Risks and what is not known

- **The settings file is the only copy** of an access code: a lost computer's printers are added
  again. So nothing clears it on doubt, and a removed printer connector that never reaches
  PenguinSlicer again, or whose record was lost, keeps the values until its folder is deleted.
- **Model and nozzle come from the printer.** The H2S answering the question of its model is
  seen once (Sun 2026-12-13, in the hosted log); its nozzle report is seen. Where the H2S's
  screen shows its serial number, IP address and access code is seen.
- **One printer on two printer connectors** is warned of only as a possibility. That a printer
  refuses a second print while one goes is believed, not seen.
- **The log's size.** The day's ceiling on printer messages counts per printer, shown by a test
  and an hourly line per printer; the count is in the relay's memory, so it starts again at each
  deploy, and the line says since when it counts.

## What the owner must do

Start the shop's printer connector once after the deploy; add a printer at someone's home while
that computer and printer are on.

## What this design needs from the others

[Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
the section Printers and history entries for printers. [The wider profile catalog](2026-12-15-wider-profile-catalog-design.md):
the printer profile a model and nozzle select, its plate's size, the printer profiles for
download and the rule that fills a profile's form. [Other Bambu Lab models](2026-12-15-other-bambu-models-design.md):
the definition of supported, its rows' words and its printer connector changes in this
release. [Sentry](2026-12-15-sentry-design.md): no part of a serial number, and no request
body or frame variable of the routes that add or change a printer, in anything it sends.

## Differences from the code as built

- One paired-printer record per Onshape group, holding the serial number, becomes a record per
  printer connector and per printer, holding its last four characters. The printer connector
  asks for one printer at its computer; it asks nothing and holds a list. The relay keys by
  printer connector and shows part of the serial number and the IP address; it keys by printer
  and shows the last four characters only. The day's ceiling counts per printer.
- The page holds one printer, shows every model and names it as the printer does; it holds all,
  shows supported printers only, with the Onshape group's names. Pairing, Unpair (refused while
  a print goes) and the connection fields move to the printers' screen. A printer connector
  stops on a refusal that names no removal; it keeps trying, its printers kept.
- Known future work gains the retirement of the route kept for pages of before.
