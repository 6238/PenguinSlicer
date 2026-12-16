# Editing an Onshape group's configuration: design

The backlog entry is
[Edit screens for the configuration](../plans/penguin-slicer-plan.md#known-future-work), one
of the six designs in
[Before other Onshape groups use PenguinSlicer](../plans/2026-12-15-before-other-groups.md#editing-an-onshape-groups-configuration).
Names, shapes, figures and tests for the builders are in
[the details](2026-12-15-editing-a-groups-configuration-design-details.md), not needed for approval.

## The problem

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. Its **configuration** is what everyone in it shares: the filaments of the
Filament menu, each filament's profiles, and the units an uploaded file is read in. No
screen changes it, and a file placed by hand is a whole copy no later change to the built-in
default reaches. The other designs all add to the configuration, so they need one place to
edit it, one way to save it and one document with room for their data.

## What the work does

- **One button opens all configuration**, a small gear in the header. It opens the
  **configuration area**, a view that fills the panel, as advanced settings does.
- **Every user of an Onshape group may change its configuration;** no user has more rights than
  another. Every change, to the configuration or to printers, is kept with who made it and
  when, and the Onshape group can read that record and put back its own changes as they were
  after an earlier save.
- **One change, one save.** When another user saved first, the user is told who and when,
  from whichever screen saved.
- **The configuration stores an Onshape group's differences from the built-in default,** so
  what PenguinSlicer adds to the default reaches every Onshape group.
- **Someone else's change never throws away a slice;** the user is told one waits.
- **Text on the page says "Onshape group", never "group" alone.** A sentence that names the
  Onshape group uses its name ("6238 (Popcorn Penguins)"), or "your Onshape group" when the
  page does not know the name. This work rewords the built sentences that say "this group",
  "the group" or "your group", and the service's sentence that names "the PenguinSlicer team"
  ([Differences](#differences-from-the-code-as-built) lists them).

## Terms

As the [wider profile catalog](2026-12-15-wider-profile-catalog-design.md#terms) defines them:

- A **printer profile** is an **Orca printer profile** ("Bambu Lab H2S 0.6 nozzle")
  together with a nozzle flow, standard or High Flow, shown as "Bambu Lab H2S, 0.6 mm High
  Flow nozzle" and called a **printer type** where the page needs a word for it. A
  **printer** is a real machine, owned by the
  [several printers design](2026-12-15-several-printers-design.md). A **printer profile for
  download** is one an Onshape group enabled with no printer of its own behind it.
- A **catalog filament** is one row of Orca's filament page ("Bambu PETG HF"). A
  **filament** is an item of the Filament menu ("Black PETG"), each on one catalog filament.
- A **process profile** is Orca's print settings for one printer and nozzle (layer height,
  speeds, walls); the page calls it **print settings**. A **profile** is what a user picks on
  the Settings step's Profile menu ("Structural", "Draft"), the page's one use of the word:
  under one filament, it holds the process settings it changes, the filament settings it
  changes, and the process profile chosen for a printer profile
  ([Onshape group profiles](2026-12-15-group-profiles-design.md)).
- The **built-in default** is the configuration PenguinSlicer ships in each release. An
  **item** is one filament, one profile or one printer profile for download. An Onshape
  group's **differences** are the items it added to the built-in default, the built-in
  default's items it removed, and the fields of them it changed.
- The **configuration's history** is the record of changes, one **entry** for each. A
  **save** writes the configuration and makes one entry; a change to a printer makes one
  entry and saves nothing.

## The configuration button

The header's second line reads "Config: 6238 (Popcorn Penguins)" followed by the
**configuration button**: a gear, muted grey, small, so the header gains nothing. How strongly
it is drawn goes to the round of HTML mockups, since the mockup at version 8 shows another
glyph there ([Differences](#differences-from-the-code-as-built)). The header names the Onshape
group whether or not it ever saved.

It is on all five steps, in Onshape's panel and in a browser tab. At 320 px a long Onshape
group's name is cut with "…" before the gear, never the gear. For a user in several Onshape
groups outside Onshape, the name stays the button for the Onshape group details (the wizard's
box for choosing among them) and the gear sits beside it. Its tooltip is "Configuration"; a
screen reader hears "Configuration of 6238 (Popcorn Penguins)". Inside the area the header's
second line stays, without the gear.

The page reads the configuration again at every step move, on leaving the area, on the tab's
return and when the Filament or Profile menu opens.

## The configuration area

The gear opens the area over the step, filling the panel. **Its header** keeps the
line "PenguinSlicer" with the working printer-status icon; below it the title
"Configuration" and one muted line that always reads the same: "Shared by everyone in 6238
(Popcorn Penguins)." A section screen keeps that header, with the section's name as its title.

**Its body** is one column, at most 480 px wide, at the left, as advanced settings' setting
groups are; nothing scrolls sideways at 320 px. It lists five sections as white card rows,
each with its name, a muted summary (cut with "…", whole as tooltip) and a chevron; a press
opens the section's screen in place of the list. There are no other sections and no tabs
named like one.

| Section | What it holds | Summary | Screens designed by |
|---|---|---|---|
| Printers | Printer connectors and their printers; under each printer, the printer profile it selects; then the printer profiles for download | "Shop H2S · Garage X1C"; with no printer, "For download: Bambu Lab X1 Carbon, 0.4 mm standard nozzle"; with neither, "No printers yet" | [several printers](2026-12-15-several-printers-design.md), with the lines of the [wider profile catalog](2026-12-15-wider-profile-catalog-design.md) |
| Filaments | The Onshape group's filaments; Add a filament; rename, colour, place and remove | "PETG, PLA, G-Flex PETG" | this design; Add a filament opens the wider profile catalog's search |
| Profiles | The profiles under their filament: rename, remove, each one's print settings for each printer profile, and its filament settings for each nozzle flow | "6 profiles" ("1 profile") | [Onshape group profiles](2026-12-15-group-profiles-design.md) |
| Uploaded files | The units an uploaded file is read in: one menu, **Units**, Millimetres or Inches, and **Save** | "Read in millimetres" or "Read in inches" | this design |
| History | The configuration's history | "Last change by Alex Chen, 4:32 pm" ("by PenguinSlicer, Mon Dec 14"); with none, "No changes yet" | this design |

**Close configuration** is at the bottom of the list, **Back to configuration** at the bottom
of each section screen: the only ways out, as in advanced settings; Escape does nothing. The
plate is untouched while the area is open, a slice in progress keeps going, and the user
returns to the same step. The page never reloads itself while a change is unsaved.

**A confirmation** in the area, on every design's screens, shows in place of the screen's
buttons: the question, then two buttons, the first naming the action ("Remove", "Leave", "Put
back"), the second "Cancel". A screen holding an unsaved change asks before leaving: "Leave
without saving your change to Red PLA?"

**The area belongs to the Onshape group it was opened for.** In Onshape's panel the Onshape
group follows the document. If the current Onshape group changes while the area is open, the
area closes, asking first when a change is unsaved; a save always names the Onshape group the
area was opened for.

## The Filaments section

The screen lists the filaments in menu order: colour square, name and its catalog filament in
grey ("Bambu PETG HF"), with any line the wider profile catalog gives it under the name
("Standard nozzle values on a High Flow nozzle.", "No longer offered. It still slices." or its
lost line). A row opens the filament's screen: **Name**, **Colour** (the browser's own colour
chooser), **Place in the Filament menu** (a menu: "1st", "2nd", ...), its profiles' names with
the link **Change its profiles in Profiles**, then **Save** and **Remove this filament**.

**Add a filament**, at the bottom, opens the wider profile catalog's search of the catalog
filaments, the one way a filament is added. Each catalog filament ticked becomes a filament
under its own name, in grey (Orca gives its filaments no colour) and with one profile,
"Standard", which changes nothing; the filaments ticked in one visit are one save. A second
filament on the same catalog filament ("Black PETG" and "Orange PETG") is added again and
renamed here.

**Remove this filament** names what goes with it and asks once: "Remove Red PLA and its
profiles Structural and Draft? Everyone in 6238 (Popcorn Penguins) loses them." with
**Remove** and **Cancel**. Remove is off for the only filament, with "The configuration needs
at least one filament."

## Saving

Every section screen that changes the configuration has its own **Save**, which saves that
one change. While sending it reads "Saving…"; a slow server shows on the line at the top of
the panel that reports one, and is retried by PenguinSlicer's one retry policy. Once saved,
the list returns with a green message in the history's words, "Added the filament Red PLA.",
and the page takes the new configuration at once. Small saves mean two users lose little to
each other. The printers' screen changes printers, not the configuration, and has no Save.

**A screen prevents every refusal it can cause,** with the reason under the field and Save
off: "Another filament is already named PETG.", "A name has 1 to 40 characters.", "Red PLA
needs at least one profile.", and each limit ("The configuration holds at most 20
filaments."). A refusal that still arrives is shown as a failure of PenguinSlicer, with the
front server's reason under Details.

**A save that adds or changes a profile's changed settings or its chosen process profiles**
is first checked by the slice service, the only part that knows Orca's settings. While the
slice service cannot be reached, such a save is refused with the service's words and the
screen keeps the user's entries. Every other save needs no check and goes through: an added
filament (its one profile changes nothing), a rename, a colour, a removal among them.

## When another user saved first

One rule for every save, from every screen of every design. A save is written only if the
configuration has not changed since the screen read it. Otherwise nothing is merged
silently: the screen keeps the user's entries and shows an amber message above Save, naming
who saved and when, read from the newer configuration:

- Another item changed: "Alex Chen saved a change at 4:32 pm, after you opened this
  screen." / "Save again to add your change to theirs, or leave without saving." with **Save
  again** and **Leave without saving**.
- The same item changed: "Alex Chen changed Red PLA at 4:32 pm, after you opened this
  screen." / "Save again to replace their change with yours, or leave without saving." with
  **Save again** and **Leave without saving**.
- It was removed: "Alex Chen removed Red PLA at 4:32 pm, after you opened this screen." /
  "Go back to the configuration to see it as it is now." with **Back to configuration**.

**Save again** applies the user's one change to the configuration as it is now. Times read
"4:32 pm", with weekday and date on any other day ("Tue Dec 15, 4:32 pm").

## Differences from the built-in default

**The configuration stores an Onshape group's differences:** the items it added, the built-in
default's items it removed, and each field of a built-in default item it changed. A field is as
small as a user changes it: a name, a colour, a place in a menu, one setting a profile changes,
one printer profile's process profile. What a user sees, and what slices, is always the
built-in default as it is now with those differences over it. The rules:

- **An item PenguinSlicer adds to the built-in default** appears for every Onshape group that
  has not removed it ([The history](#the-history) says when it is an entry there).
- **What an Onshape group removed stays removed.** A field it changed keeps its value whatever
  the built-in default later does to that field; every other field follows the built-in
  default, the same profile's other settings and printer profiles included. A place in a menu
  is kept only once a user moved the item.
- **An item the built-in default drops** stays for an Onshape group whose differences use it
  (they change it or add a profile under it), or whom it would leave with no filament or a
  filament with no profile: it is marked "No longer offered" and still slices, by
  [the rule for an item no longer offered](2026-12-15-wider-profile-catalog-design.md#lost-and-no-longer-offered).
  For every other Onshape group it simply leaves, and an open plate on it moves as for a
  removed filament.
- **Two items of one name in one place** (the Filament menu, or one filament's profiles): the
  one holding the Onshape group's differences shows and the built-in default's is left out;
  when both hold differences, both show, the built-in default's named "Tough (PenguinSlicer)".
  An item holding an Onshape group's differences is never left out.
- **An Onshape group that never saved and one that has behave alike;** a first save, even of
  the units, changes nothing else it sees.

**Files, not a database.** Each Onshape group's differences are one file, written only if it
has not changed since it was read, so no lock is needed and two saves cannot both win. A
database earns its place when one change must span several files, or a question must span
Onshape groups.

## The history

The History screen lists the entries newest first: a muted line, "Alex Chen · Tue Dec 15,
4:32 pm", then one line per change, such as "Added the filament Red PLA.", "Renamed the
profile Draft of PETG to Quick.", "Changed the print settings of Structural for Bambu Lab X1
Carbon, 0.4 mm standard nozzle." (other print settings chosen), "Changed the settings of
Structural." or "Changed the units of uploaded files to inches." Other designs add lines;
anything else reads "Changed Profiles." (the section's name). The front server works the lines
out from the configuration before and after, so they always say what the save did. The save
that replaced an unusable configuration reads "Replaced the saved configuration that could not
be used." With no entry the screen reads "No changes yet."

**PenguinSlicer's own changes** to the built-in default are entries too, "PenguinSlicer · Mon
Dec 14" with "Added the filament G-Flex PETG.", shown to an Onshape group only where the change
appeared in its configuration, and only after its first entry. Where nothing changed for an
Onshape group (it removed the item, or its own item holds the name), it sees no entry. They
never name another Onshape group or a person, and count outside the 100. **Changes to
printers** are entries too, written by the several printers design: "Added the printer Garage
X1C to the printer connector Shop." All carry names only, never a serial number, an IP address
or an access code.

**Put back.** The newest 100 entries are kept, and each save's entry keeps the Onshape group's
differences after it. Every save's entry but the newest has **Put back** at the end of its
muted line; PenguinSlicer's entries and those for printers have none. It asks:

> Put back this Onshape group's changes as they were after Alex Chen's save of Tue Dec 15,
> 4:32 pm? Put back undoes later changes. The History keeps them.

When the built-in default changed since that save, the question adds "PenguinSlicer's own
changes since then stay." **Put back** and **Cancel**; Put back is a new save, whose entry reads
"Put back this Onshape group's changes as they were on Tue Dec 15, 4:32 pm." It restores the
Onshape group's differences of that entry over the built-in default as it is now: what
PenguinSlicer added since stays unless the Onshape group had removed it. It brings back or
removes what other users saved since, profiles and print settings among them, and never
changes printers. It is not checked by the slice service nor refused by a limit, since it
restores what was once accepted; an item the catalog has lost since, or a setting PenguinSlicer
no longer has, shows its mark as anywhere. If someone saves in between, the question shows
again under "Sam Rivera saved a change at 4:40 pm, after you opened the History."

## A new Onshape group with another printer

A new Onshape group with an X1 Carbon with a 0.4 mm standard nozzle pairs a printer connector
and adds the printer (eight presses and six typed fields), and saves nothing to the
configuration. The printer's model and nozzle then select its printer profile
([the catalog's rule](2026-12-15-wider-profile-catalog-design.md#which-printer-profile-a-printer-selects)),
the plate is laid out for it, and every profile slices there with the process profile that
rule gives it. An Onshape group with no printer adds one with the catalog's **Add a printer
type for download**, a save.

## A plate that is open when the configuration changes

- **No slice yet** (Parts, Settings, Layout, and Preview before submitting): a newer
  configuration is taken at once and the next slice uses it.
- **A slice running or finished** (Preview, the Send step): the page keeps the configuration
  the plate is sliced with, so the slice can still be sent; a running slice finishes with
  it. When a newer configuration waits, one muted line shows on the result and on the Send
  step: "The configuration changed after these parts were sliced." with **Slice again**. Slice
  again, or going back to an earlier step, takes the newer one.
- **The user's own save** is taken at once on any step: a sliced plate it changes is sliced
  again.

**A rename** only changes the name shown, since a plate finds its filament and profile by a
hidden identifier. **A removed filament or profile** is replaced by the first filament that
fits the plate's printer profile or the filament's first profile, with today's notification,
which this work does not change: "PETG is no longer in the configuration." / "The plate now
uses PLA · Standard." **A printer profile the Onshape group no longer slices for** is replaced
by the several printers design's rule for the plate's target: "This Onshape group no longer
slices for a Bambu Lab X1 Carbon with a 0.4 mm standard nozzle." / "The parts are now laid out
for Shop H2S." The Layout step checks the placement again.

## A saved configuration that cannot be used

A saved document that breaks the rules (written by hand, or damaged in storage) is left
untouched and logged, and the built-in default is served with no differences. The area's list
starts with an amber message: "The saved configuration of 6238 (Popcorn Penguins) cannot be
used." / "PenguinSlicer uses its default until a change is saved here.", the reason under the
folded **Details**. That save keeps the unusable file in the history.

## What is kept where and who can see it

- **The configuration** is one document per Onshape group in the state bucket (the front
  server's storage), read and written whole: its differences, the printer profiles for
  download, the units, and who saved it last and when. It lists no printer and holds no
  secret and no printer's serial number, IP address or access code.
- **The built-in default** is a file in the repository, with its list of changes, each with its
  date and its history lines.
- **The history** sits beside the configuration: for each entry, the user's name and Onshape
  id, the time and the lines; for each save, the differences after it and the built-in
  default's version it was made on.
- **Every user of the Onshape group sees both, and nobody else.** There is no second copy: the
  history covers a user's mistake, and losing the state bucket stays the item "A second copy
  of the state".

## New entities and identifiers

| Entity | Identifier | Durability | Rename story |
|---|---|---|---|
| A filament | A short random identifier made when it is added, never shown, unique among the filaments; the built-in default's are fixed in the repository, of a form the page never makes, and never reused | While it exists | Kept across a rename; a plate in a browser finds its filament by it |
| A profile | The same kind, unique within its filament | While it exists | The same |
| A save | A random identifier the page makes once for each press of Save and sends with every try, so a repeated try is recognised as done | Until its entry falls outside the newest 100 | Never renamed |
| A history entry | The save's identifier, or for a change to a printer one the front server makes | Until it falls outside the newest 100 | Never renamed |

## Limits

At most 20 filaments and 20 profiles of one filament, as today, counted in the configuration
a user sees (a filament PenguinSlicer adds may take an Onshape group past 20; it then adds
none until it removes one); process profiles chosen for one profile on at most 20 printer
profiles; 10 printer profiles for download; 256 kB for the document; 100 history entries, at
most about 27 MB for an Onshape group at every limit; 20 saves a minute by one user.

## Older pages, restarts and deploys

**The requirement.** No front server shows an Onshape group the built-in default, or a
configuration it cannot slice with, because of a document's form, even while two front
servers run during a deploy (up to about 48 seconds); no order of releases is relied on. The
differences are kept under a new name beside today's document, which is never written again.

- **The one configuration saved whole today** is turned into differences at each read until
  its first save: what matches a built-in default item by name and catalog filament becomes
  that item with its changed fields, the rest becomes added. A field equal to today's built-in
  default, which stays in the repository, is never a difference, and a built-in default item
  the old document lacks is not recorded as removed. Its G-Flex PETG, which names Polymaker's
  filament profile, becomes the built-in default's G-Flex PETG by its name, never an item of its
  own. A test turns today's default file and the contract's example into differences and checks
  that the configuration a user sees keeps every filament and profile of each.
- **A front server of before** reads today's document as it always has, or serves the
  built-in default to an Onshape group that has none, during the overlap of a deploy.
- **A page loaded before the deploy** is served today's document the same way and never
  saves; it reloads itself for the new version at its next quiet moment, as today. Serving it
  ends in the first release after the log shows no request from such a page for 7 days.
- **A new page whose request reaches a front server of before** gets an answer in today's
  shape, or a save refused for its shape, and retries quietly. A page that has heard from a
  newer front server ignores a configuration answer from an older one, so an item a release
  adds never comes and goes during the overlap.

## Security

Every user of an Onshape group may edit the configuration, as the architecture accepts. No
secret, no new outbound channel. A save's identifier comes from the page and names a history
entry, so the front server refuses one not of its exact form before reading anything.

## What this design needs from the others

[Several printers](2026-12-15-several-printers-design.md): the printers' screen, the rule for
the plate's target, the history's lines for printers. [Wider profile catalog](2026-12-15-wider-profile-catalog-design.md):
the search Add a filament opens, the lines on the printers' screen and the Filaments rows, the
rule for a process profile not chosen, a printer profile's name on screen, "No longer offered"
and lost. [Onshape group profiles](2026-12-15-group-profiles-design.md): the Profiles section,
writing through this design's save, conflict message and history, the copy into the built-in
default. [Sentry](2026-12-15-sentry-design.md): an unusable saved configuration and a history
entry that cannot be written are failures of the service.

## Risks and what is not known

- **Save again on the same item replaces the other user's change;** the message says so. A
  read at every step move and menu opening is believed cheap (a few kilobytes).
- **A history entry lost at a restart** between writing the configuration and its entry, with
  no repeat from the page, leaves a save that cannot be put back. Accepted.
- **A field an Onshape group changed** (one setting, one printer profile's process profile, a
  name) no longer follows the built-in default: a later improvement PenguinSlicer makes to that
  one field does not reach it.
- **Process profiles that fall back to Orca's default** print differently; how often the
  built-in default's profiles fall back on other printers is not counted.

## What the owner must do

Nothing beyond approving this design: no choice is left here.

## Differences from the code as built

- The header has a faint reload glyph, which becomes the gear, and reads "Config:
  PenguinSlicer default" for an Onshape group that never saved. The area and its screens, and
  the reads at step moves, on leaving the area, on the tab's return and on opening a menu, are
  new.
- Today's document is a whole copy, naming one printer, and one filament profile of it, in
  every profile, with no identifiers. The differences, under a new name, and the built-in
  default's fixed identifiers and list of changes are new.
- The save is used by no screen, writes no history, keeps no unusable document, has no rate
  limit of its own, does not record the saver and takes no save identifier.
- The plate keeps its choice by name; a newer configuration read on the Preview or Send step
  always makes a sliced plate slice again. The contract and guides describe a fixed set
  changed only by hand.
- Built sentences reworded: those that say "group" alone, to say "Onshape group" (the relay's
  "No printer is paired with this group yet." and two more, the front server's "You are not in
  that group.", the printer connector's, and the wizard's fallback "your group", which becomes
  "your Onshape group"); and the service's sentence for a failure of the service, "Tell the
  PenguinSlicer team what you were doing when it happened.", which becomes "Tell PenguinSlicer
  developers what you were doing when it happened." in every component and in the error
  report's contract. The details list each.
