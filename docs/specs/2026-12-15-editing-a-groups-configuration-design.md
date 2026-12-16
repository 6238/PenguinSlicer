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
screen changes it. Every new Onshape group gets the built-in default (three filaments, sliced for
the Bambu Lab H2S with the 0.6 mm High Flow nozzle); the only other way is a file the owner
places by hand. The save is built, and refuses the second of two saves made at once, but
nothing uses it. The other designs all add to the configuration, so they need one place to
edit it, one way to save it and one document with room for their data.

## What the work does

- **One button opens all configuration**, a small gear in the header. It opens the
  **configuration area**, a view that fills the panel, as advanced settings does.
- **Every user of an Onshape group may change its configuration;** no user has more rights than
  another. Every change, to the configuration or to printers, is kept with who made it and
  when, and the Onshape group can read that record.
- **One change, one save.** When another user saved first, the user is told who and when,
  from whichever screen saved.
- **The document takes one new shape** with room for what the other designs need.
- **Someone else's change never throws away a plate's slice;** the user is told one waits.

## Terms

As the [wider profile catalog](2026-12-15-wider-profile-catalog-design.md#terms) defines them:

- A **printer profile** is an **Orca printer profile** ("Bambu Lab H2S 0.6 nozzle")
  together with a nozzle flow, standard or High Flow, shown as "Bambu Lab H2S, 0.6 mm High
  Flow nozzle". A **printer** is a real machine, owned by the
  [several printers design](2026-12-15-several-printers-design.md). A **printer profile for
  download** is one an Onshape group enabled with no printer of its own behind it.
- A **catalog filament** is one row of Orca's filament page ("Bambu PETG HF"). A
  **filament** is an entry of the Filament menu ("Black PETG"), each on one catalog filament.
  An **Onshape group's filament profile** is a catalog filament with filament settings the
  Onshape group replaced ([Onshape group profiles](2026-12-15-group-profiles-design.md)).
- A **process profile** is one of Orca's; screens call them "print settings". A
  **configuration profile** is an entry of the Profile menu ("Structural", "Draft").
- The **configuration's history** is the record of changes, one **entry** for each. A
  **save** writes the configuration and makes one entry; a change to a printer makes one
  entry and saves nothing.

## The configuration button

The header's second line reads "Config: 6238 (Popcorn Penguins)" followed by the
**configuration button**: a gear, muted grey, small, so the header gains nothing. The gear is
decided; how strongly it is drawn goes to the round of HTML mockups, since the mockup at
version 8 shows another glyph there ([Differences](#differences-from-the-code-as-built)).

It is on all five steps, in Onshape's panel and in a browser tab. At 320 px a long Onshape group's
name is cut with "…" before the gear, never the gear. For a user in several Onshape groups outside
Onshape, the name stays the button for the group details (the wizard's box for choosing among them) and the gear sits beside it. Its
tooltip is "Configuration"; a screen reader hears "Configuration of 6238 (Popcorn Penguins)".

The page reads the configuration again at every step move, on coming back from the area, when
the tab comes back into view, and when the Filament or Profile menu opens; when it changed, the
page also reads again its catalog entries and, when it lacks a printer profile's part, the
table of settings.

## The configuration area

The gear opens the area over the step, filling the panel. **Its header** keeps the
line "PenguinSlicer" with the working printer-status icon; below it the title
"Configuration" and one muted line, "Shared by everyone in 6238 (Popcorn Penguins).", or on
the built-in default "6238 (Popcorn Penguins) uses the PenguinSlicer default. The first
change saved here gives it a configuration of its own."

**Its body** is one column, at most 480 px wide, at the left, as advanced settings' setting
groups are; nothing scrolls sideways at 320 px. It lists five sections as white card rows,
each with its name, a muted summary (cut with "…", whole as tooltip) and a chevron; a press
opens the section's screen in place of the list. There are no other sections and no tabs
named like one.

| Section | What it holds | Example summary | Screens designed by |
|---|---|---|---|
| Printers | Printer connectors and their printers; under each printer, the printer profile it selects; then the printer profiles for download | "Shop H2S · Garage X1C" | [several printers](2026-12-15-several-printers-design.md), with the lines of the [wider profile catalog](2026-12-15-wider-profile-catalog-design.md) |
| Filaments | The Onshape group's filaments, with the Onshape group's filament profiles under their filament; Add a filament; rename, colour, place and remove | "PETG, PLA, G-Flex PETG" | this design; Add a filament opens the wider profile catalog's search |
| Profiles | The configuration profiles under their filament: rename, remove, and each one's print settings for each printer profile | "7 profiles" | [Onshape group profiles](2026-12-15-group-profiles-design.md) |
| Uploaded files | The units an uploaded file is read in | "Read in millimetres" | this design: one menu, Millimetres or Inches, and Save |
| History | The configuration's history | "Last saved by Alex Chen, 4:32 pm" | this design |

**Close configuration** is at the bottom of the list, **Back to configuration** at the bottom
of each section screen. As in advanced settings these are the only ways out, and Escape
does nothing, so a stray key cannot drop an unsaved change. The plate is untouched while the
area is open: parts, layout, settings and any slice stay, a slice in progress keeps going,
and the user returns to the same step. The page never reloads itself for a new version while
a change is unsaved.

**A confirmation** in the area, on every design's screens, has two buttons: the first names
the action ("Remove", "Leave", "Put back"), the second reads "Cancel". A screen holding an
unsaved change asks before leaving: "Leave without saving your change to Red PLA?"

**The area belongs to the Onshape group it was opened for.** In Onshape's panel the Onshape group follows
the document. If the current Onshape group changes while the area is open, the area closes, asking
first when a change is unsaved; a save always names the Onshape group the area was opened for.

## The Filaments section

The screen lists the filaments in menu order: colour square, name, its catalog filament in
grey ("Bambu PETG HF") and the Onshape group's filament profiles its profiles use ("PETG Low fan").
A row opens the filament's screen: **Name**, **Colour**, **Place in the Filament menu**
("1st", "2nd", ...), its profiles' names with **Change its profiles in Profiles**, and each
Onshape group's filament profile those profiles use with **Rename**, which changes only the name
shown.

**Add a filament**, at the bottom, opens the wider profile catalog's search of the catalog
filaments, the one way a filament is added. Each catalog filament ticked becomes a filament
under its own name, in grey (Orca gives its filaments no colour) and with one configuration
profile, "Standard", which replaces nothing; the filaments ticked in one visit are one save.
A second filament on the same catalog filament ("Black PETG" and "Orange PETG") is added
again and renamed here.

**Remove this filament** names what goes with it and asks once: "Remove Red PLA and its
profiles Structural and Draft? Everyone in 6238 (Popcorn Penguins) loses them." with
**Remove** and **Cancel**. Where the Onshape group profiles design removes an Onshape group's filament
profile with its last profile, the sentence names it too. Remove is off for the only
filament, with "The configuration needs at least one filament."

## Saving

Every section screen has its own **Save**, which saves that one change. While sending it
reads "Saving…"; a slow server shows on the line at the top of the panel that reports one,
and is retried by PenguinSlicer's one retry policy. Once saved, the list returns with a
green message in the history's words, "Saved: Added the filament Red PLA.", and the page
takes the new configuration at once. Small saves mean two users lose little to each other.

**A screen prevents every refusal it can cause,** with the reason under the field and Save
off: "Another filament is already named PETG.", "A name has 1 to 40 characters.", "Red PLA
needs at least one profile.", and each limit ("The configuration holds at most 20
filaments."). A refusal that still arrives is shown as a failure of PenguinSlicer, with the
front server's reason under Details.

**A save that adds or changes an Onshape group's filament profile, a profile's replaced settings or
its chosen process profiles** is first checked by the slice service, the only part that
knows Orca's settings. While the slice service cannot be reached, such a save is refused
with the service's words and the screen keeps the user's entries. Every other save, a
rename, a colour, a removal among them, needs no check and goes through.

## When another user saved first

One rule for every save, from every screen of every design. A save is written only if the
configuration has not changed since the screen read it. Otherwise nothing is merged
silently: the screen keeps the user's entries and shows an amber message above Save, naming
who saved and when, read from the newer configuration:

- Another item changed: "Alex Chen saved a change to the configuration at 4:32 pm, after you
  opened this screen. Your change is not saved." / "Save again to add your change to theirs,
  or leave without saving." with **Save again** and **Leave without saving**.
- The same item changed: "Alex Chen changed Red PLA at 4:32 pm, after you opened this
  screen. Your change is not saved." / "Save again to replace their change with yours, or
  leave without saving."
- It was removed: "Alex Chen removed Red PLA from the configuration at 4:32 pm, after you
  opened this screen." / "Go back to the configuration to see it as it is now." with **Back
  to configuration**.

**Save again** applies the user's one change to the configuration as it is now. Times read
"4:32 pm", with weekday and date on any other day ("Tue Dec 15, 4:32 pm"). The other designs
use these sentences with their own item names.

## The history

The History screen lists the entries newest first: a muted line, "Alex Chen · Tue Dec 15,
4:32 pm", then one line per change, such as "Added the filament Red PLA.", "Renamed the
profile Draft of PETG to Quick.", "Changed the print settings of Structural for Bambu Lab X1
Carbon, 0.4 mm nozzle.", "Changed the units of uploaded files to inches." or "Started a
configuration of its own from the PenguinSlicer default." Other designs add lines; anything
else reads "Changed Profiles." (the section's name). The front server works the lines out
from the configuration before and after, so they always say what the save did.

**Changes to printers** are entries too, written by the several printers design: "Added the
printer Garage X1C to the printer connector Shop." They carry names only, never a serial
number, an IP address or an access code, and are never put back.

The newest 100 entries are kept, and the whole configuration after each of the newest 20
saves. Whether those 20 offer **Put back** is [the owner's choice](#the-owners-choice-put-back).

## A new Onshape group

An Onshape group that has never saved gets the built-in default and slices at once; the header says
"Config: PenguinSlicer default". Its first save, even of the units, makes a copy of the
default the Onshape group's own, and the header then names the Onshape group. From then on **a
later change to the built-in default does not reach the Onshape group**: a filament added to it, as G-Flex PETG
was on Mon 2026-12-14, is added by the Onshape group with Add a filament.

## A new Onshape group with another printer

A new Onshape group with an X1 Carbon with a 0.4 mm nozzle reaches a plate laid out for it without
touching a filament or a profile:

1. The gear, **Printers**, **Add a printer connector**; on a computer on the same network as
   the printer, which can reach it there, the user starts the printer connector, as the guide
   page explains, and types the pairing code it shows and a name ("Garage"), then **Pair**.
2. **Add a printer**: a name ("Garage X1C") and the serial number, IP address and access code
   read from the printer's screen, then **Add printer**. It is added once the printer
   connector has connected to it.
3. **Back to configuration**, then **Close configuration**.

That is eight presses and six typed fields, plus starting the printer connector and reading
three values from the printer's screen, all on the several printers design's screens.
Nothing is saved to the configuration (adding a printer writes only its history entry), so
the header still reads "Config: PenguinSlicer default". Then, with no further step:

- The printer's model and nozzle select its printer profile, by the
  [wider profile catalog's rule](2026-12-15-wider-profile-catalog-design.md#which-printer-profile-a-printer-selects),
  and the plate is laid out and sliced for that printer by
  [the several printers design's rule](2026-12-15-several-printers-design.md#which-printer-a-plate-starts-on)
  for the plate's target.
- The default's filaments are catalog filaments, so each slices with its filament profile
  for the X1 Carbon where it has one. Generic PETG and Generic PLA do; G-Flex PETG fits only
  the H2S and is greyed "Not for this printer", as the wider profile catalog describes.
- Each profile slices with the print settings the wider profile catalog's rule gives it on
  that printer profile: the process profile of the same name where one fits, else Orca's
  default for it, keeping the settings the profile replaces. When it falls back to the
  default, the Settings step says so in one line. Other print settings are chosen under
  Profiles.

An Onshape group with no printer adds its printer profile on the printers' screen with the wider profile
catalog's **Add a printer profile for download**, which is a save.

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
by the several printers design's rule for the plate's target: "This group no longer slices for
a Bambu Lab X1 Carbon with a 0.4 mm nozzle." / "The parts are now laid out for Shop H2S." The
Layout step checks the placement again.

## A saved configuration that cannot be used

As today, a saved document that breaks the rules (written by hand, or damaged in storage) is
left untouched, logged, and the default served; the header names the default. The area's
list starts with an amber message: "The saved configuration of 6238 (Popcorn Penguins)
cannot be used, so PenguinSlicer uses its default. The first change saved here replaces
it.", the reason under Details. That save keeps the unusable file in the history.

## What is kept where and who can see it

The **state bucket** is the storage the front server keeps its records in.

- **The configuration** is one document per Onshape group, read and written whole: the filaments,
  each on a catalog filament; under each, its configuration profiles, each with its name,
  purpose, the settings it replaces and the print settings a user chose for a printer
  profile; the Onshape group's filament profiles; the printer profiles for download; the units; and
  who saved it last and when. It lists no printer and no printer profile a printer selects,
  and holds no secret and no printer's serial number, IP address or access code.
- **The history** sits beside it: for each entry, the user's name and Onshape id, the time
  and the lines; for the newest 20 saves, the whole configuration after it.
- **Every user of the Onshape group sees both, and nobody else,** by today's check of the current Onshape group; users
  already see each other's names on the printer-status icon. There is no second copy: the
  history covers a user's mistake, and losing the state bucket stays the item "A second copy
  of the state".

## New entities and identifiers

| Entity | Identifier | Durability | Rename story |
|---|---|---|---|
| A filament | A short random identifier made when it is added, never shown, unique among the filaments | While it exists | Kept across a rename; a plate in a browser finds its filament by it |
| A configuration profile | The same kind, unique within its filament | While it exists | The same |
| An Onshape group's filament profile | The same kind, unique among them | While it exists | The same; a profile names it by this identifier |
| A save | A random identifier the page makes once for each press of Save and sends with every try of it | Until its entry falls outside the newest 100 | Never renamed |
| A history entry | The save's identifier, or for a change to a printer one the front server makes | Until it falls outside the newest 100 | Never renamed |

The save's identifier is written into the configuration it saves, so no two saves of an Onshape
group leave the same stored configuration: a Put back, or a change made and undone, is a new save,
never an earlier one repeated. A try repeated because its answer was lost carries the same
identifier and is recognised as done.

## Limits

At most 20 filaments and 20 configuration profiles of one filament, as today; print
settings chosen for one profile on at most 20 printer profiles; 40 Onshape group's filament
profiles; 10 printer profiles for download; 256 kB for the document, as today (three printer
profiles and ten filaments of four profiles each is about 40 kB); 100 history entries with 20
whole configurations, at most about 7 MB for an Onshape group; 20 saves a minute by one user, far
above a person's pace, which bounds how often one user writes to the state bucket.

## Older pages, restarts and deploys

**The requirement.** At no moment does a front server show an Onshape group the built-in default, or
a configuration it cannot slice with, because a document was written in a form it does not
read, not even while two front servers run at once during a deploy (up to about 48 seconds).
Nothing depends on a person remembering an order of releases or deploying twice.

**How the design meets it.** The new shape is kept under a new name beside today's document,
which is never written again and is read only to start an Onshape group's new one.

- **A front server of before** reads today's document as it always has, or serves the
  built-in default to an Onshape group that has none, during the overlap of a deploy.
- **A page loaded before the deploy** is served today's document the same way and never
  saves; it reloads itself for the new version at its next quiet moment, as today. Serving it
  ends in the first release after the log shows no request from such a page for 7 days, the
  rule the several printers design uses.
- **A new page whose request reaches a front server of before** gets an answer in today's
  shape, or a save refused for its shape, and retries quietly.

## Security

The design touches one stated rule, who may do what, and conforms: every user of an Onshape group may
edit the configuration, as the architecture accepts. No secret, no new outbound channel.
The log's line for every save carries the history's lines, and one line is added when an
entry cannot be written. Names in the history leave with their entry; removing one user's
names everywhere, the history included, stays the item "Removing one user's lines from the
log". A save's identifier comes from the page and names a history entry, so the front
server refuses any identifier not of its exact form before reading anything.

## What this design needs from the others

- **[Several printers](2026-12-15-several-printers-design.md):** the printers' screen; its
  one rule for the plate's target; the history's lines
  for changes to printers, written through this design's record.
- **[Wider profile catalog](2026-12-15-wider-profile-catalog-design.md):** the search Add a
  filament opens, its ticks saved once; the lines on the printers' screen; the rule for a profile's
  print settings where none is chosen, with its sentence; a printer profile's name on
  screen; a configuration naming an entry the catalog has lost.
- **[Onshape group profiles](2026-12-15-group-profiles-design.md):** the Profiles section;
  what an Onshape group's filament profile holds beyond its identifier, name and catalog filament; writing
  into this document's shape through this design's save, conflict message and history.
- **[Sentry](2026-12-15-sentry-design.md):** an unusable saved configuration and a history
  entry that cannot be written are failures of the service, to be listed.

## Risks and what is not known

- **Save again on the same item replaces the other user's change.** The message says so;
  there is no finer merge.
- **A read at every step move and menu opening** is believed cheap (a few kilobytes, with who
  saved last inside the document), not measured.
- **A history entry lost at a restart:** a front server stopped between writing the
  configuration and its entry, with no repeat from the page, leaves a save with no entry,
  which cannot be put back. Accepted.
- **A frozen default** surprises an Onshape group months later, when the default gains something.
- **Print settings that fall back to Orca's default** print differently from the profile's
  own; how often the default's profiles fall back on other printers is not counted yet.

## What the owner must do

Decide [the choice below](#the-owners-choice-put-back). The move to the new shape needs no
step and no order of releases.

## The owner's choice: Put back

**What it is.** A button on each of the newest 20 saves that puts the configuration back as
it was after that save, as a new save ("Put back the configuration as it was on Tue Dec 15,
4:32 pm."), after a confirmation: "Put the configuration back as it was after Alex Chen's
save of Tue Dec 15, 4:32 pm? Later changes are undone, and the history keeps them." with
**Put back** and **Cancel**. It replaces the whole configuration, so it also brings back or
removes what other users saved since, their Onshape group's filament profiles and print settings
among them. It never changes printers. If someone saves in between, the confirmation is
asked again, naming the newer save.

**Today** there is no history, and an overwritten configuration is lost (an accepted risk).
Either way the history keeps the newest 20 configurations, so Put back costs only a button,
a confirmation and one field on the save.

| Option | Cost | What a user sees |
|---|---|---|
| Put back on each of the newest 20 saves | A button, a confirmation, a few tests | A user who removed a filament with four tuned profiles restores it in two presses |
| No Put back | Nothing more | The history shows what was lost; the user rebuilds it by hand or asks the people who run PenguinSlicer, who can read the kept configuration |

**Recommendation:** Put back. Anyone in the Onshape group can edit and nobody reviews a change, so
undoing a mistake should need nobody else; it is cheap and sits on the History screen.

**Not known:** how often Onshape groups will use it. A put-back configuration may name an entry the
profile catalog has lost since; it is then handled as the wider profile catalog describes.

## Differences from the code as built

- The header has a faint reload glyph, which reads the configuration again (and the table of
  settings when it lacks the configuration's printer profile) for a user told that a filament
  or profile was added; it becomes the gear, and the configuration is read at step moves, on
  leaving the area, on the tab's return and on opening a menu. The area and its screens are new.
- Today's document names one printer, and one filament profile of it, in every profile, with
  no identifiers. The new shape, under a new name, and its start from today's are new.
- The save is used by no screen, writes no history, keeps no unusable document, has no rate
  limit of its own, does not record the saver and takes no save identifier.
- The plate keeps its choice by name; a newer configuration read on the Preview or Send step
  always makes a sliced plate slice again. The contract and guides describe a fixed set
  changed only by hand; those passages are rewritten.
