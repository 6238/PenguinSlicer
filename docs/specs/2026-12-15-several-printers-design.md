# Several printers: design

An Onshape group gets several printers on several printer connectors, set up from the page,
and a user chooses the printer and its nozzle for each print: three entries of
[Known future work](../plans/penguin-slicer-plan.md#known-future-work). The builders' detail
is in [the details](2026-12-15-several-printers-design-details.md); the screens' look and
words are [the mockup's at its fourth round](../mockups/before-other-groups/README.md); where
a sentence quoted here differs, it stands over the mockup's.

**Terms.** An **Onshape group** is the Onshape company or classroom whose users share one
configuration and its printers. A **printer connector** is the small program an Onshape group
runs on a computer on the same network as its printers, which reaches them and talks to the
**relay**, the part of PenguinSlicer's server it talks to. A **printer** is one Bambu Lab
printer that one printer connector serves. A **nozzle** is a size and a **flow** (standard or
High Flow), with no name; a printer's **list of nozzles** is what PenguinSlicer keeps for it,
its **fitted** nozzle the one it last reported. A **printer type** is a Bambu Lab model as the
menus list it ("Bambu Lab H2S"); parts are sliced for a printer type and a nozzle
([the catalog's terms](2026-12-15-wider-profile-catalog-design.md#terms)), and a **printer type
for download** has no printer behind it. **Supported** is defined in
[other Bambu Lab models](2026-12-15-other-bambu-models-design.md#terms). The **printer choice**
lists the supported printers and the printer types for download; the **plate's target** is the
one the parts are laid out and sliced for, the **nozzle chosen** the nozzle they are sliced
for; a profile's **Layers** (Thin, Medium, Thick) is the profiles design's. **Not
connected**: its printer connector is offline or cannot reach it. A **last ending** is how its
last print ended; a **print stop**, a user stopping a print from the page. The **configuration
area**, its **sections**, **items** and **tasks**, and the **configuration's history** are
[the editing design's](2026-12-15-editing-a-groups-configuration-design.md#the-configuration-area).

## The problem

Today an Onshape group has one printer on one printer connector, typed in a terminal at that
computer, and a send names no printer. FRC Team 6238 has a printer at the shop (the owner's
house) and printers at other people's homes, whose computers are often off, and swaps nozzles
often (the owner's H2S has three). When the shop's printer is busy, a user wants to send the
same parts to a free printer elsewhere.

## What the work does

Several named printer connectors ("Shop", "Alex's house"), each serving several printers added
on the page, whose serial number, IP address and access code rest in its settings file. Each
printer has its own status, delivery job, print stop, last ending, error tracking and list of
nozzles. A user chooses printer and nozzle on the Settings step, and may change the printer at
the Send step, keeping parts, layout, profile and settings.

## What a user sees

### The steps from Settings on

**The summary at the top of every step from Settings on**, the same place and order at every
width: "5 parts, 16 instances", then "PETG · Structural" (with the chip "+2 changes"), then the
printer and the nozzle chosen, "Shop H2S · 0.6 mm High Flow nozzle" ("Bambu Lab X1 Carbon ·
0.4 mm standard nozzle" for a printer type). The Layout step's line keeps only the sizes, "340
× 320 mm, up to 340 mm tall, 12 mm apart"; the Preview step's slicing card and result add no
line of their own for the printer, which the summary above them names.

**The Settings step** asks, in this order:

1. **Filament**, alphabetically; one that does not fit the printer and nozzle is greyed with "Not
   for this printer" ([the catalog](2026-12-15-wider-profile-catalog-design.md#on-the-main-screen)).
2. **Printer**, a menu of the supported printers, each row with its state and "Has a 0.6 mm
   High Flow nozzle.", then under "For download" the printer types for download, each row
   the model alone ("Bambu Lab X1 Carbon"). **With one printer** and none for download, a
   plain line, "Shop H2S". **With no supported printer**, **Printer type**, every printer
   type PenguinSlicer slices for (the nine models), with "For a download. This Onshape group
   has no printer yet." (or, when its only printers are not supported, "For a download.
   PenguinSlicer cannot send to this Onshape group's printers yet.").
3. **Nozzle**, the printer's list of nozzles ("0.6 mm High Flow"), the fitted one marked "on
   Shop H2S now" in green ("last reported by Alex's X1C", grey, when not connected) and
   **preselected each time a printer is chosen**. With none reported, the first is chosen and
   "Shop P1S has not reported its nozzle yet." For a printer type for download, the catalog's
   sizes and flows, its entry's nozzle preselected.
4. **Profile**, then one quiet line naming the Orca print settings taken ("Print settings:
   Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, with Structural's changes."), by
   [the table of layers](2026-12-15-group-profiles-design.md#which-orca-print-settings-a-profile-slices-with);
   then Advanced settings, as built. A change of the profile PenguinSlicer does not allow on
   this printer type and nozzle is named, Next off ([profiles](2026-12-15-group-profiles-design.md#the-settings-step)).

A change of printer or nozzle redraws the Layout step, instances kept where they were
measured from the centre.

**For download** is how an Onshape group with printers slices for a printer type it has no
printer of. An entry is a printer type with the nozzle a plate starts with, at most one entry
for each printer type; with no supported printer, an entry only says where a new plate starts.

### Which printer a plate starts on

One rule picks a new plate's target, for every Onshape group; the first that holds wins, and a
printer PenguinSlicer does not support is skipped at every step: (1) the printer this user
last sent to in this Onshape group, if it is still there; (2) the Onshape group's first printer
by name that is connected; (3) its first printer by name; (4) the first printer type for
download, in the order the Printers section lists them; (5) the built-in default's, the H2S
with the 0.6 mm High Flow nozzle. The nozzle chosen starts as the target's fitted nozzle, else
the first of its list, else its entry's. A plate keeps its target until that target goes.

**When a plate's target goes** (removed, or no longer supported), the rule picks the next:
before a slice, "Sam Rivera removed Garage H2S. The parts are now laid out for Shop H2S." under
the Layout view; after one, "Sam Rivera removed Garage H2S. Shop H2S is chosen in its place.",
then as any [change of printer](#changing-the-printer-at-the-send-step). **With no supported
printer** the Send step reads "Sliced file cannot be sent directly to printer." / "This
Onshape group has no printer yet." / "To add one, press No printer at the top of the panel.",
with **Download the sliced file**; when its only printers are not supported, the last two are
"PenguinSlicer cannot send to this Onshape group's printers yet." / "Each printer's line in
the configuration says why." Nothing in the steps links into the configuration area.

### The printer choice at the Send step

The card's first row is **Printer**, a menu of the printer choice (with one choice, plain text),
the plate's target chosen; under it "Nozzle chosen: 0.6 mm High Flow" and "On Shop H2S now:
0.4 mm standard", amber when they differ (or "not reported yet"; for a printer that is not
connected, "Last reported by Alex's X1C: 0.6 mm High Flow"). Each row names its fitted
nozzle, or "Has a 0.4 mm standard nozzle, not the 0.6 mm High Flow chosen." The Send button
names the printer ("Send to Garage H2S").

**A printer's states**, with one printer or several; the words of a row for a model are the
owning design's. A printer not supported shows only when added and in the Printers section.

| State | In the printer choice | Its row reads | The line when chosen |
|---|---|---|---|
| Free | Can be chosen | "Garage H2S · Free" | None |
| Printing | Can be chosen; Send off, as built | "Shop H2S · Printing 61%, Alex Chen"; for a print not sent from PenguinSlicer "Shop H2S · Printing 61%" ("Waiting for a person" in amber) | The print card of that print, and "Shop H2S can take a new print once this one ends. PenguinSlicer does not queue prints." |
| Not connected | Can be chosen; Send off | "Alex's X1C · Not connected" | The four amber lines [below](#a-printer-that-is-not-connected) |
| Nozzle not known (supported) | Can be chosen; Send off | "Shop P1S · Nozzle not known" | [The nozzle at the Send step](#the-nozzle-at-the-send-step) |
| A believed model | Can be chosen, as any printer | Its state | None; [the first-prints line](2026-12-15-other-bambu-models-design.md#the-first-prints-line) shows on the printer's screen |
| Model not known, two nozzles, the P2S | Absent | — | On the printer's screen, [other Bambu Lab models' line](2026-12-15-other-bambu-models-design.md#the-words-for-the-printers-models) |
| Not a printer type PenguinSlicer slices for, or a fitted nozzle it cannot slice for | Absent, or (the nozzle) can be chosen with that nozzle not offered | — | On the printer's screen, [the catalog's line](2026-12-15-wider-profile-catalog-design.md#rows-for-the-printer-choice) |

**A printer type for download** reads "Bambu Lab X1 Carbon", with Download on and "Nozzle
chosen: 0.4 mm standard" under it. **A printer the plate's filament does not fit** is greyed
([below](#changing-the-printer-at-the-send-step)); no row is greyed for a profile.

### The nozzle at the Send step

Once the parts are sliced for the chosen printer, the nozzle chosen is checked against the
fitted one; the relay still refuses a send whose nozzle differs, as built.

- **Another nozzle fitted: wait for the swap.** Send is off, with the amber line "Shop H2S has
  a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle." and **Slice for the 0.4 mm
  standard nozzle instead**, which chooses the fitted nozzle and slices again on the Preview
  step (not offered for a nozzle PenguinSlicer cannot slice for, such as an A1 reporting High
  Flow). Send turns on by itself when the printer reports the nozzle chosen.
- **No nozzle reported yet:** "PenguinSlicer cannot check the nozzle until Shop H2S reports
  it." / "Send turns on when it does. You can download the file now.", Send off.
- **A printer that does not report its flow** is checked by size; one grey line under the
  plate-clear line says "Shop P1S does not report its nozzle flow. Check that it has a 0.4 mm
  standard nozzle."

### Changing the printer at the Send step

**When the chosen printer is busy or not connected** and another of the same printer type is
free, has the nozzle chosen fitted and holds the filament, one blue line says so: "Garage H2S
is free and can print these parts as they are laid out." with **Choose Garage H2S**. **The
nozzle chosen stays** across a change of printer, which does one of four things; each that
asks for work also offers **Go back to Shop H2S**, the printer chosen before:

| The other choice | What happens |
|---|---|
| Same printer type, nozzle chosen fitted | The same sliced file is sent. Nothing is sliced again. |
| A printer type with no such nozzle | "A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Alex's A1 on the Settings step." with **Change settings** |
| Another printer type, every instance fits | "Alex's X1C is a Bambu Lab X1 Carbon. The parts are sliced again for it." **Slice for Alex's X1C** opens the Preview step, which slices the same parts, layout, profile and settings; Next comes back to Send with it chosen |
| Another printer type, some instances do not fit as laid out | "3 of 16 instances do not fit on Alex's X1C (256 × 256 mm) as they are laid out." **Lay out for Alex's X1C** opens the Layout step for it ("Laid out for Alex's X1C, chosen on the Send step." with **Go back to Shop H2S**) |

A change PenguinSlicer does not allow on the other printer type and nozzle is named in the
Settings step's words ("Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab A1
takes at most 12000 mm/s². Choose another nozzle or profile."), with **Change settings**. A
filament with no filament profile there greys the row: "Garage A1 · Not for Black PPA", with
"Bambu PPA-CF cannot be printed on a Bambu Lab A1."; the filament is never changed. Each sliced
file is kept for its printer type and nozzle, so going back sends it with no new slice.

### A printer that is not connected

It can be chosen; Send is off, with the four built amber lines: "The printer connector Alex's
house is offline."; "Send is off until the printer connector is online again." (or "…until
the printer is connected."); "Open the printer details to see what to do."; and "Your sliced
plate is kept until 4:15 pm. You can download the file now.", with Download.

### The order of the Send step's lines

In this order: the nozzle's line and a refusal with Send off (a storage card missing or not
writable, sliced for another model); the chosen printer's line; the change line; the blue line;
the amber warning that a printer "may not take commands from PenguinSlicer"; the plate-clear
line, only while Send is on, with the nozzle's grey line under it. The plate-clear line keeps
its built words, which name the printer's own plate, and names the printer connector when
there are several: "Check that the plate of Alex's X1C (printer connector Alex's house) is
clear and PETG is loaded. Send starts the print at once."

### The printer-status icon

One glyph, dot and word at the right of the header, counting supported printers only (a
nozzle not yet known counts as not free). For one printer it is the built icon, with one more
word: "Nozzle not known", grey. With none it reads "No printer", its details' **How to pair a
printer** opening the task Add a printer connector (under "PenguinSlicer cannot send to this
Onshape group's printers yet." when its only printers are not supported). With several:

| Order | When | The icon says |
|---|---|---|
| 1 | A print of this user's own is going on any printer | That print's word and dot ("Printing 61%", "Waiting" in amber). With two, the one waiting for a person, else the latest sent |
| 2 | At least one printer is free | "2 of 3 free", green |
| 3 | None free, at least one connected | "None free", blue, or amber when a printer waits for a person |
| 4 | No printer is connected | "Not connected", grey |

The badge of a last ending shows while any printer's last ending is news to this user. **The
printer details** list every supported printer with its dot, word, one line ("Alex Chen, 1 h
10 min left") and badge; a row opens its details as built, headed "Bambu Lab H2S with a 0.6 mm
High Flow nozzle · Printer connector: Shop · Serial number ending 7Q2X".

### The Printers section, in the configuration area

**Printers** lists each printer connector ("Shop", "Printer connector · Online") with its
printers under it ("Shop H2S", "Bambu Lab H2S · Free · 3 nozzles"; one not supported with its
line in place of them) and "Add a printer to Shop"; then **Add a printer connector**; then
"For download", each entry "Bambu Lab X1 Carbon, 0.4 mm standard nozzle" with Remove, or
"None. Add a printer type to slice for a printer PenguinSlicer does not send to."; then **Add a
printer type for download**, off once all are there ("For download already holds every
printer type PenguinSlicer offers."). With no printer
connector: "No printer connector is paired yet." / "A printer connector is the program that
links PenguinSlicer to the printers on its network. Pair one, then add its printers."

#### A printer's screen

One form, by [the area's rules](2026-12-15-editing-a-groups-configuration-design.md#the-configuration-area),
under "Printer on Shop · Bambu Lab H2S · Free · Serial number ending 7Q2X" ("Printer on Alex's
house (offline since 9:12 am) · …" while its printer connector is offline), and the line of a
believed model or a printer not supported:

- **Name**, refused when taken: "Another printer of this Onshape group is named Garage H2S."
- **Serial number, IP address and Access code, whole,** fetched as the screen opens
  ([below](#the-three-values-on-a-printers-screen)), shown on no other screen. The serial
  number is read-only, the other two have **Change** and the note "Only Shop keeps it.";
  Change opens the field ("PenguinSlicer passes it to Shop and does not keep it.") with **Do
  not change**. Once they show, the line under the title drops "Serial number ending 7Q2X".
- **Nozzles for this printer:** rows of size and flow ("0.6 mm High Flow"), the fitted one
  marked "On Shop H2S now" ("Last reported by Alex's X1C" when not connected), each with
  Remove (off on the last: "A printer has at least one nozzle."); **Add a nozzle** adds a row
  with **Size** and **Flow** menus from Orca's catalog, refusing a nozzle the list holds.
  Above the rows: "Shop H2S reports a 0.4 mm standard nozzle fitted now. It is not in this
  list.", or [the catalog's line](2026-12-15-wider-profile-catalog-design.md#rows-for-the-printer-choice)
  for a fitted nozzle PenguinSlicer cannot slice for; the printer's row in the Printers
  section still reads its model, state and count of nozzles.
- **The foot:** Save, Revert, **Remove this printer**.

**One Save, a result in two parts.** Save writes the name and the nozzles added and removed at
once, each change a history entry ("Added a 0.4 mm standard nozzle to Shop H2S.", "Removed the
0.6 mm standard nozzle from Shop H2S."). A new IP address or access code passes through the
relay to the printer connector; its result arrives later under the field, in the built
change's words with the names: "Sending the new access code to Shop.", then "Shop H2S
accepted the new access code." (each result and refusal mapped in the details). **When the
first part is saved and the second refused,** the name and nozzles stay saved, the field keeps
what was typed with the sentence under it, and "Changes not saved" shows with Save on for that
field. A Save the page repeats after a lost answer is recognised and changes nothing twice. A
serial number is never changed: a different printer is removed and added.

**A printer's list of nozzles** is kept with the printer, never in the configuration, so Put
back leaves it alone. It starts with the nozzle the printer reports when added; a fitted
nozzle missing from it is still offered at the Settings step, marked. Its sizes and flows are
the catalog's for the printer type: four sizes, High Flow at 0.4, 0.6 and 0.8 mm but on the A1
and A1 mini (seen in Orca 2.4.2's files), a 0.2 mm nozzle standard only (read in Orca's
source, believed); whether a real P1S or X1 Carbon takes a High Flow nozzle is not known.

#### The three values on a printer's screen

The relay puts the page's request in the printer connector's next answer, and the printer
connector answers from its settings file at its next contact: about a second while idle, up to
about ten seconds while one of its printers prints (a contact every 10 seconds then, as built).
The screen shows "Asking Shop…", then the three values; not connected, "These cannot be shown
while Alex's house is not connected."; a printer connector started before PenguinSlicer's update,
at once, "Alex's house needs a restart to take PenguinSlicer's update. Restart it on its
computer, then try again."; with no answer in 15 seconds (a front server restarted,
a deploy's two relays each taking half the exchange), "Shop did not answer." with **Try again**. The request lives only in the relay's
memory and the server never retries it. The rest of the form works in every case.

#### A printer connector's screen and the tasks

**A printer connector** is one form: "Printer connector of 6238 (Popcorn Penguins) · Online",
"Runs on a Windows computer · Paired by Alex Chen on Tue Dec 15", **Name**, "Its printers" and
the quiet link "Moving this printer connector to another computer" to the guide page. **Add a
printer connector** gives two steps ("1. On a computer on the same network as the printer, run
the printer connector. How to run it"), **Code**, **Name for this printer connector**, **Pair**.
**Add a printer** ("A new printer on Shop") takes **Name**, **Serial number**, **IP address**
and **Access code** under the other-models design's sentence on LAN Only Mode and Developer
Mode, and adds the printer only once connected, its serial number checked: "Garage H2S is
added. Everyone in 6238 (Popcorn Penguins) can now send to it." Every refusal and outcome is in
the details. Two printers of one model and last four characters both carry a warning.

#### Removing, and moving a printer connector

**Removing a printer** is possible at any time, printing or not, online or offline: "Remove
Garage H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is added again." (with a
print going, "Alex Chen's print on it keeps printing, but PenguinSlicer stops following
it."). Its printer connector drops it, with its three values, at its next contact; a delivery
job on it ends with one of three print card endings (details). **Removing a printer
connector** asks "Remove the printer connector Alex's house and its 2 printers? If it will not
run again, delete its folder on that computer, which holds their access codes."; it loses its
access at once and clears that pairing's printers when it next reaches PenguinSlicer, never on
a mere refusal, since its settings file is the only copy of the access codes.

**Moving a printer connector to another computer** has no screen: the guide page says to stop
it, copy its settings file over, start it there and pair again, keeping its printers.

## When things fail

- **A printer connector goes offline:** its printers show Not connected; a print going keeps
  printing. **A printer it cannot reach** shows [the nine cases](../../wizard/README.md#a-printer-that-cannot-be-connected-to).
- **Two users at once:** each nozzle added or removed holds, each history line naming what that
  user did; of two renames the later wins. One printer added twice is added once, the second
  user reading "The printer connector Shop already has this printer, as Garage H2S."

**Adding and removing hold through restarts and a network that comes and goes:** one press
adds one printer, never half done; a removal is recorded once and completed by whichever
relay reads it; a printer connector forgets a printer only on an explicit word.

## What is kept where, and who can see it

| Where | What it holds about a printer |
|---|---|
| The printer connector's settings file | The serial number, IP address, access code and the printer's id. Readable by the computer's owner only |
| The state bucket | Id, name, printer connector, the last four characters of its serial number, the model and nozzle last reported, its list of nozzles, who added it and when, last ending, print stop, when last connected. No whole serial number, IP address or access code |
| The relay's memory | The printer's state, model, fitted nozzle and the last four characters of its serial number. A typed serial number, IP address or access code only while an addition or change passes through; the three values fetched for a printer's screen only while they pass to the page that asked |
| The log bucket in R2 | The printer's own messages whole, and the printer connector's lines about reaching a printer, which name the IP address tried: whole serial numbers and IP addresses. No access code. For a printer's screen, who asked for the three values, when and the outcome, never the values. Never printed to the service's log at Railway |
| Sentry | The printer's id, the last four characters of its serial number, the names the Onshape group gave, the printer's fault text. Never a whole serial number, an IP address, an access code, or the fetch's answer |
| The page | The last four characters of each serial number in the Printers section and the printer details. The three whole values on that printer's screen only, while it is open, in the tab's memory: never in storage, a report or a line. Typed values until the printer is added |

The log bucket is the one place on the server where a whole serial number or IP address rests,
and only inside the printer's own messages and the printer connector's lines about reaching a
printer (the owner's decision, confirmed Sat 2026-12-19): calibration runs need the messages as
the printer sent them, and the log bucket is PenguinSlicer's own, deleted under its control.
Every line PenguinSlicer writes of its own carries at most the last four characters of a serial
number; the printer connector's line about a printer's certificate reduces a serial number in
the issuer's name to them.

## Security

Every user of the Onshape group sees every printer, its state, who is printing and, on its
screen, its three values, and may pair, add, change, remove and send; nobody outside it sees
any of it. **New: a printer's whole serial number, IP address and access code reach the page
of any user of its Onshape group who opens that printer's screen,** through the relay's
memory only. Three things, named in the details, hold that they are never kept or written to
the log or Sentry: the log's withholding of both routes' bodies, Sentry's never list with the
values counted as in hand while they pass, and a test that plants values and finds none.

## New entities and identifiers

| Entity | Identifier | Lasts | Rename and end |
|---|---|---|---|
| Printer connector | Its id, made by the printer connector at its first start, kept in its settings file | Until removed; the record of its removal until it pairs again | Name the Onshape group's, 1 to 40 characters. Pairing again gives a new pairing under the same id |
| Printer | Made from the addition's id; a printer paired before this release keeps its id | From the addition until removed | Name 1 to 40 characters; the id never changes. Adding it again gives a new id |
| A nozzle of a printer | Its size and flow, unique in the printer's list | Until removed from the list or the printer removed | None |
| An addition | Made by the page at the press of Add printer, sent with every repeat | Until added, or 10 minutes after the press | None |
| A request for the three values | Made by the relay, held in its memory | Until answered, or 15 seconds | None |

## The moment this ships: one printer connector release

This design's and [other Bambu Lab models](2026-12-15-other-bambu-models-design.md)' changes to
the printer connector ship as one release with one restart, with no old and new together. At
the deploy the relay turns each paired printer into one printer connector ("Sam Rivera's
Windows computer") and one printer ("Bambu Lab H2S"), keeping its id, last ending and delivery
jobs, its list of nozzles starting with the nozzle last reported. Until that printer connector
restarts, its printer shows Not connected with "The printer connector Sam Rivera's Windows
computer needs a restart to take PenguinSlicer's update.", and a send not yet started ends
with "The print did not start, because the printer connector needs a restart…". A page opened
before the deploy sends to the only printer, or reads "Reload the page to choose a printer."
A rollback is not designed for: PenguinSlicer is in early development with one real user.

## Risks and what is not known

- **The settings file is the only copy** of an access code: a lost computer's printers are
  added again. **Model and nozzle come from the printer:** the H2S's answer to the model
  question is seen once (Sun 2026-12-13), its nozzle report and where its screen shows the
  three values are seen; a second print refused while one goes is believed.
- **The three values on the page:** any user of the Onshape group who opens a printer's screen
  sees its access code, which lets a person on the printer's network drive it.
- **The log's size:** the day's ceiling on printer messages counts per printer, in memory.

## What the owner must do

Restart the shop's printer connector after the deploy. No choice is left here.

## What this design needs from the others

[Editing](2026-12-15-editing-a-groups-configuration-design.md): the area's rules, history.
[The catalog](2026-12-15-wider-profile-catalog-design.md): each printer type's nozzles, plate
sizes and lines. [Profiles](2026-12-15-group-profiles-design.md): the table of layers, the
check of a profile's changes for a printer type and nozzle. [Other models](2026-12-15-other-bambu-models-design.md):
supported, its rows' words, its printer connector changes. [Sentry](2026-12-15-sentry-design.md),
built and not changed here: nothing of the never list, nor exception messages, from the routes
that add or change a printer or fetch its three values; a fetch's line carries who and when.

## Differences from the code as built

- Built in stage 2 of [the plan](../plans/2026-12-17-before-other-groups-plan.md) (Thu
  2026-12-17), not yet shipped, against fakes and the simulated printer. Where the code
  differs from this design, each settled in the unit's build record:
  - Before it restarts, a printer connector of before makes the page read its printer as
    offline ("<name> is offline." with the steps to check and start it): the page has no
    words for the case `connector_needs_restart`.
  - The printer details' steps for a printer that cannot be connected to still name
    "Change the access code", "Change the IP address" and "Unpair this printer" below them;
    those fields are on the printer's screen in the Printers section.
  - The page keeps a printer type's sliced file in the tab's memory only and does not use it
    again: going back to a printer type sliced for earlier slices again.
  - At the Send step a printer type of another plate size moves the instances at once, and
    the page may slice again by itself, before Lay out for or Slice for is pressed.
  - A printer type that lacks the nozzle chosen, picked at the Send step, is held there with
    Change settings and Go back, nothing sliced or stored until Change settings.
  - The question when removing a printer connector says "delete it from that computer", the
    word "folder" being refused in every sentence the page writes.
  - The printer connector of before keeps its token, so getting the printer back after the
    update is a restart alone.
- **Section 6 of the owner's feedback relaxed for one screen:** only the last four characters
  of a serial number on the page, and never an IP address there, now hold everywhere but a
  printer's own screen, which shows the three whole values (the owner, Wed 2026-12-16).
- **From the text before the mockup rounds:** the Layout step's menu of printers, a printer
  selecting what it is sliced for from its reported nozzle, Nozzle not known greyed, the Printers
  links, a Printers screen of buttons that act at once, the Settings step checking a change by
  the table's bounds alone, and several entries of one printer type for download are gone.
- The retirement of the route kept for pages of before is an entry of
  [Known future work](../plans/penguin-slicer-plan.md#retiring-the-shapes-kept-for-pages-of-before).
