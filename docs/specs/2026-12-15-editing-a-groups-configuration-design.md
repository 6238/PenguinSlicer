# Editing an Onshape group's configuration: design

The backlog entry
[Edit screens for the configuration](../plans/penguin-slicer-plan.md#known-future-work), one
of [the six designs](../plans/2026-12-15-before-other-groups.md#editing-an-onshape-groups-configuration).
The builders' names, shapes and tests are in
[the details](2026-12-15-editing-a-groups-configuration-design-details.md). The screens' look,
order and words at 320, 480 and 640 px are
[the mockup's at its fourth round](../mockups/before-other-groups/README.md).

## The problem

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. Its **configuration** is what everyone in it shares: its filaments, each
filament's profiles and the printer types it slices for with no printer. No screen changes
it, and a file placed by hand is a whole copy no later change to the built-in default
reaches. The other designs all add to the configuration, so they need one place to edit it,
one way to save it and one document with room for their data.

## What the work does

- **One button opens all configuration**, a small gear in the header, into the
  **configuration area**, a view that fills the panel, as advanced settings does.
- **Every user of an Onshape group may change its configuration;** no user has more rights than
  another. Every change, to the configuration or to printers, is kept with who made it and
  when; the Onshape group reads that record, saves any entry of it as a file, and puts back
  its own changes from an entry or from such a file.
- **One form, one save.** When another user saved first, the user is told who and when.
- **The configuration stores an Onshape group's differences from the built-in default,** so
  what PenguinSlicer adds to the default reaches every Onshape group.
- **Someone else's change never throws away a slice;** the user is told one waits.
- **Text on the page says "Onshape group", never "group" alone**, naming it ("6238 (Popcorn
  Penguins)") or, when the page does not know the name, "your Onshape group"; built
  sentences are reworded ([Differences](#differences-from-the-code-as-built)).

## Terms

- A **printer type** is what PenguinSlicer slices for, a Bambu Lab model with one nozzle
  ("Bambu Lab H2S, 0.6 mm High Flow nozzle",
  [the catalog's terms](2026-12-15-wider-profile-catalog-design.md#terms)); a **nozzle** is a
  size and a flow, standard or High Flow. A **printer** is a real machine
  ([several printers](2026-12-15-several-printers-design.md)); a **printer type for
  download** is one an Onshape group added with no printer behind it.
- A **catalog filament** is one row of Orca's filament page ("Bambu PETG HF"); a
  **filament** is what the Filament menu lists ("Black PETG"), each on one catalog filament.
- **Print settings** are Orca's named settings for one printer type ("0.30mm Standard @BBL
  H2S 0.6 nozzle"). A **profile** is what the Settings step's Profile menu lists: under one
  filament, a name, what it is for, a **quality** in words (Draft, Standard or Fine) and its
  **changes**, serving every printer type
  ([Onshape group profiles](2026-12-15-group-profiles-design.md#terms)).
- The **built-in default** is the configuration PenguinSlicer ships. An Onshape group's
  **differences** are the filaments, profiles and printer types for download it added to the
  built-in default, those it removed, and the fields of them it changed.
- The **configuration's history** is the record of changes, one **entry** for each. A
  **save** writes the configuration and makes one entry; a change to a printer makes one
  entry and saves nothing.
- In the configuration area: the **band** is its one navigation line; a **section** is one
  place of its one list (Printers, each filament, Add a filament, History); an **item** opens
  one step below a section with a screen of its own (a printer, a printer connector, a
  profile); a **task** is a screen that makes a new item (Add a printer connector, Add a
  printer, Add a printer type for download, Add a profile).

## The configuration button

The header's second line reads "Config: 6238 (Popcorn Penguins)", whether or not the Onshape
group ever saved, followed by the **configuration button**: a gear, muted grey and small, on
all five steps, in Onshape's panel and in a browser tab. At 320 px a long name is cut with "…"
before the gear, never the gear. Its tooltip is "Configuration"; a screen reader hears
"Configuration of 6238 (Popcorn Penguins)". The page reads the configuration again at every
step move, on leaving the area, on the tab's return and when the Filament or Profile menu
opens.

## The configuration area

The gear opens the area over the step, on Printers. Six rules make its navigation, the same
on every screen and at every width:

1. **One band says where the user is.** Directly under the line "PenguinSlicer" with the
   working printer-status icon, one dark blue band reads "Configuration · 6238 (Popcorn
   Penguins)", with **Close** at its right end. Close only leaves, asking first when a form
   has changes not saved. Nothing that navigates sits anywhere else.
2. **The sections are one list:** Printers; under the small label "Filaments" each filament of
   the Onshape group, alphabetically, then **Add a filament**; then, below a thin line,
   History. From 480 px the list stands down the left side; below 480 px it is the menu
   behind the current section's name, which the band shows in a second row with ▾. A section
   has no title of its own: the list, or the menu's button, names it.
3. **The way back is a button that names where it goes.** An item or a task opens one step
   below its section, with a bordered button before its title, "‹ Printers" or "‹ PETG": in
   the band's second row below 480 px, at the head of the right column from 480 px. Nothing
   opens deeper, but a profile's advanced settings
   ([Onshape group profiles](2026-12-15-group-profiles-design.md#a-profiles-screen-and-its-advanced-settings)),
   whose back button reads "‹ Structural" and whose groups of settings stand in the list's
   place.
4. **Every item's title is followed by a line saying what it is and what it belongs to:**
   "Profile of PETG", "Printer on Shop · Bambu Lab H2S · Free · Serial number ending 7Q2X",
   "Printer connector of 6238 (Popcorn Penguins) · Online". A task's line says what it makes:
   "A new printer on Shop", "A new profile of PETG".
5. **Every item's screen is one form with one foot:** **Save** and **Revert** at the left,
   **Remove this …** at the right ("Remove this profile"). Save is grey until something
   changed, and "Changes not saved" shows beside it when something has. A filament's own
   values work the same way. A task has its one button at its foot (Pair, Add printer, Add,
   Add profile).
6. **Nothing opens below an item.** A confirmation opens in place of the foot: the question,
   then the action's verb ("Remove", "Put back") and **Cancel**.

**Leaving a form with changes not saved**, by the back button, another section or Close,
shows an amber question at the top of the form: "Structural of PETG has changes that are not
saved." with **Save**, **Leave without saving** and **Keep editing**. **A task asks before
leaving once something was typed in it:** "Leave Add a printer? What you typed is not
kept." with **Leave** and **Keep going**. Escape closes the menu of sections only. A slice in
progress keeps going, and the user returns to the same step. The page never reloads itself
while a form has changes not saved.

| Section | What it holds | Screens designed by |
|---|---|---|
| Printers | Printer connectors with their printers under them, the tasks to add each, then the printer types for download | [several printers](2026-12-15-several-printers-design.md#the-printers-screen-in-the-configuration-area), with the catalog's lines |
| A filament (one section each) | Its profiles, each opening its screen, the task Add a profile, then "This filament" | [A filament's section](#a-filaments-section); profiles by [Onshape group profiles](2026-12-15-group-profiles-design.md#a-profiles-screen-and-its-advanced-settings) |
| Add a filament | The search of the catalog filaments | [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md#in-the-configuration-area) |
| History | The configuration's history | [The history](#the-history) |

**Uploaded files are not configured here:** the Parts step's switch "Read STL files in:
inches / millimetres" stays as built, kept by the browser.

**The area belongs to the Onshape group it was opened for:** if the current Onshape group
changes (in Onshape's panel it follows the document), the area closes, asking first when a
form has changes not saved.

## A filament's section

A filament's section lists its profiles first, in the Profile menu's order, each a row with
its name, what it is for and its quality ("Strong parts: 6 walls, 40% infill · Standard");
a row opens the profile's screen. **Add a profile** follows, a task. Then "This filament":
**Name**, and **From PenguinSlicer's catalog**, the catalog filament it is on, read-only, with
any line the wider profile catalog gives it ("Standard nozzle values on a High Flow nozzle.",
"No longer offered. It still slices." or its lost line). Its foot: Save, Revert and **Remove
this filament**. A filament has no colour and no place in a menu: filaments are listed
alphabetically everywhere, the Filament menu included.

**Add a filament** opens the wider profile catalog's search, the one way a filament is added.
Each catalog filament ticked becomes a filament under its own name with one profile,
"Standard", its quality Standard and no changes; one visit is one save, and the first opens
its section. A second filament on one catalog filament is added again and renamed.

**Remove this filament** names what goes with it and asks once: "Remove PETG and its profiles
Structural, Pulley and Draft? Everyone in 6238 (Popcorn Penguins) loses them." with
**Remove** and **Cancel**. It is off for the only filament, with "The configuration needs at
least one filament."

## Saving

Every form that changes the configuration has its own **Save**, reading "Saving…" while it
sends, retried by PenguinSlicer's one retry policy. Once saved, a green message in the
history's words shows at the top ("Renamed the filament PETG to Black PETG."), and the page
takes the new configuration at once. A printer's and a printer connector's forms save
printers, not the configuration ([several printers](2026-12-15-several-printers-design.md#a-printers-screen)).
**A form prevents every refusal it can cause,** with the reason under the field and Save off
("Another filament is already named PETG.", "A name has 1 to 40 characters.", "The
configuration holds at most 20 filaments."); one that still arrives is shown as a failure of
PenguinSlicer, the front server's reason under Details. **A save that adds or changes a
profile's changes** is first checked by the slice service, the only part that knows Orca's
settings; while it cannot be reached such a save is refused with the service's words and the
form keeps its entries. Every other save needs no check.

## When another user saved first

One rule for every save of every design: a save is written only if the configuration has not
changed since the screen read it. Otherwise nothing is merged silently: the form keeps the
user's entries and shows an amber message naming who saved and when. In the area:

- Another item changed: "Alex Chen saved a change at 4:32 pm, after you opened this screen."
  / "Save again to add your change to theirs, or Revert to see theirs." with **Save again**
  and **Revert**.
- The same item changed: "Alex Chen changed Structural of PETG at 4:32 pm, after you opened
  this screen." / "Save again to replace their change with yours, or Revert to see theirs."
- It was removed: "Alex Chen removed Structural of PETG at 4:32 pm, after you opened this
  screen." / "Your change is not saved. The button at the top goes back." (on a section's own
  form, "Your change is not saved. Choose another section."), with no button.

In the dialog Save as profile the second button is **Leave without saving**, and the remedies
end "or leave without saving." **Save again** applies the user's one change to the
configuration as it is now. Times read "4:32 pm", or "Tue Dec 15, 4:32 pm" on another day.

## Differences from the built-in default

A field of the differences is as small as a user changes it: a name, what a profile is for,
its quality, one setting it changes. What a user sees, and what slices, is always the
built-in default as it is now with the differences over it:

- **A filament or profile PenguinSlicer adds to the built-in default** appears for every
  Onshape group that has not removed it. **What an Onshape group removed stays removed;** a
  field it changed keeps its value, and every other field follows the built-in default.
- **A filament or profile the built-in default drops** stays, marked "No longer offered" and
  still slicing
  ([the catalog's rule](2026-12-15-wider-profile-catalog-design.md#lost-and-no-longer-offered)),
  for an Onshape group whose differences use it or whom it would leave with no filament or a
  filament with no profile; for every other Onshape group it leaves.
- **Two of one name in one place:** the one holding the Onshape group's differences shows and
  the built-in default's is left out; when both hold differences, both show, the built-in
  default's named "Tough (PenguinSlicer)".
- **An Onshape group that never saved and one that has behave alike.** Each Onshape group's
  differences are one file, written only if it has not changed since it was read.

## The history

The section History has **Put back from a file** at the top, then the entries newest first: a
muted line, "Alex Chen · Tue Dec 15, 4:32 pm", with **Download** at its end (and **Put back**,
below), then one line per change: "Added the filament Generic PETG.", "Renamed the profile
Draft of PETG to Quick.", "Changed the quality of Structural of PETG to Fine.", "Changed what
Structural of PETG is for.", "Changed the settings of Structural of PETG.", "Added Bambu Lab
X1 Carbon, 0.4 mm standard nozzle under For download." Other designs add lines; anything else
reads "Changed <section>." The front server works the lines out from the configuration before
and after, so they always say what the save did. The save that replaced an unusable
configuration reads "Replaced the saved configuration that could not be used." With no entry
the section reads "No changes yet."

**PenguinSlicer's own changes** to the built-in default are entries too ("PenguinSlicer · Mon
Dec 14", "Added the filament G-Flex PETG."), shown only where the change reached the Onshape
group's configuration and after its first entry, outside the 100. **Changes to printers** are
entries written by the several printers design ("Added a 0.4 mm standard nozzle to Shop
H2S."). All carry names only, never a serial number, an IP address or an access code.

**Download** saves that entry's configuration (the differences as they were after it) as a
file through the browser, and the entry shows "Saved penguinslicer-6238-2026-12-15.json to
this computer." The file names the Onshape group, who saved and when, and never holds a
printer: a user's own protection against another user's changes.

**Put back.** The newest 100 entries are kept, and each save's entry keeps the Onshape group's
differences after it. Every save's entry but the newest has **Put back**; PenguinSlicer's
entries and those for printers have none. It asks, in place under the entry:

> Put back this Onshape group's changes as they were after Alex Chen's save of Tue Dec 15,
> 4:32 pm? Put back undoes later changes. The History keeps them.

When the built-in default changed since that save, the question adds "PenguinSlicer's own
changes since then stay." **Put back** and **Cancel**; Put back is a new save, whose entry reads
"Put back this Onshape group's changes as they were on Tue Dec 15, 4:32 pm." It restores that
entry's differences over the built-in default as it is now, and never changes printers or
their nozzles. It is not checked by the slice service nor refused by a limit, since it
restores what was once accepted; what the catalog has lost since shows its mark. If someone
saves in between, the question shows again under "Sam Rivera saved a change at 4:40 pm,
after you opened the History."

**Put back from a file** opens the browser's file chooser and takes any PenguinSlicer
configuration file, another Onshape group's included. It must be a PenguinSlicer
configuration of a form the front server reads, at most 256 kB, breaking none of the
configuration's rules; its changes are checked by the slice service as a save's are, since a
file may be edited by hand. Then the page says what the file holds and asks:

> penguinslicer-6238-2026-12-15.json holds the configuration of 6238 (Popcorn Penguins) after
> Alex Chen's change of Tue Dec 15, 4:32 pm: the filaments PA6-CF, PETG and TPU, with 9
> profiles. Put back this Onshape group's changes as they were in this file? Put back undoes
> later changes. The History keeps them.

**Put back** is a new save, whose entry reads "Put back this Onshape group's changes from the
file penguinslicer-6238-2026-12-15.json."; printers are never touched. A file that is not
one reads "notes.txt is not a PenguinSlicer configuration, so nothing was put back." A file
whose changes the slice service refuses reads as any save it refuses.

## A plate that is open when the configuration changes

- **No slice yet:** a newer configuration is taken at once and the next slice uses it.
- **A slice running or finished:** the page keeps the configuration the parts are sliced
  with, so the slice can still be sent. When a newer one waits, one muted line shows on the
  result and on the Send step: "The configuration changed after these parts were sliced."
  with **Slice again**, which takes it, as going back to an earlier step does. The user's own
  save is taken at once.

**A rename** only changes the name shown: the parts find their filament and profile by a
hidden identifier. **A removed filament or profile** is replaced by the first filament that
fits the printer type, or the filament's first profile: "PETG is no longer in the
configuration." / "The parts now use PLA · Structural." A removed printer type for download
that is the plate's target goes by the several printers design's rule.

## A saved configuration that cannot be used

A saved document that breaks the rules is left untouched and logged, and the built-in default
is served. Each section starts with "The saved configuration of 6238 (Popcorn Penguins)
cannot be used." / "PenguinSlicer uses its default until a change is saved here.", in amber,
the reason under **Details**; that save keeps the unusable file in the history.

## What is kept where and who can see it

- **The configuration** is one document per Onshape group in the state bucket (the front
  server's storage), read and written whole: its differences, the printer types for download,
  the units an uploaded file starts in (as built, changed by no screen), and who saved it last
  and when. It lists no printer and no nozzle, and holds no secret and no printer's serial
  number, IP address or access code.
- **The built-in default** is a file in the repository, with its dated list of changes.
- **The history** sits beside the configuration: for each entry, the user's name and Onshape
  id, the time and the lines; for each save, the differences after it and the built-in
  default's version it was made on.
- **A downloaded file** rests on the user's computer; of a file put back only its save is kept.
- **Every user of the Onshape group sees both, and nobody else.** No second copy is on the
  server; losing the state bucket stays the item "A second copy of the state".

## New entities and identifiers

| Entity | Identifier | Durability | Rename story |
|---|---|---|---|
| A filament | A short random identifier made when it is added, never shown, unique among the filaments; the built-in default's are fixed in the repository, of a form the page never makes, and never reused | While it exists | Kept across a rename; parts in a browser find their filament by it |
| A profile | The same kind, unique within its filament | While it exists | The same |
| A save | A random identifier the page makes once for each press of Save (or Put back) and sends with every try, so a repeated try is recognised as done | Until its entry falls outside the newest 100 | Never renamed |
| A history entry | The save's identifier, or for a change to a printer one the front server makes | Until it falls outside the newest 100 | Never renamed |
| A configuration file | Its name, "penguinslicer-", the Onshape group's id and the entry's date; inside, the Onshape group and the save it came from | On the user's computer | Never renamed by PenguinSlicer |

## Limits

At most 20 filaments and 20 profiles of one filament, as today, counted in the configuration
a user sees (a filament PenguinSlicer adds may take an Onshape group past 20; it then adds
none until it removes one); 10 printer types for download; 256 kB for the document and for a
file put back; 100 history entries, at most about 27 MB for an Onshape group at every limit;
20 saves a minute by one user.

## Older pages, restarts and deploys

**The requirement.** No front server shows an Onshape group the built-in default, or a
configuration it cannot slice with, because of a document's form, even while two front
servers run during a deploy (up to about 48 seconds). The differences are kept under a new
name beside today's document, which is never written again.

- **A configuration saved before this work is converted when first read,** and the
  differences written then; there is no way back (the owner's decision for early
  development). What matches a built-in default filament by name and catalog filament becomes
  that filament with its changed fields, the rest becomes added; a field equal to today's
  built-in default is never a difference. **A profile that named print settings** takes Fine
  where their layer height is finer than Orca's Standard for that printer type, Draft where
  coarser, else Standard, and keeps that layer height as a change where it differs; nothing
  else of the named print settings is carried over. A test converts today's default file
  and the contract's example and checks that every filament and profile is kept.
- **During a deploy's overlap** a front server of before, and a page loaded before, read
  today's document as they always have; such a page never saves and reloads itself at its
  next quiet moment, and serving it ends in the first release after 7 days with no request
  from one. A new page ignores an answer older than one it has already had.

## Security

Every user of an Onshape group may edit the configuration, as the architecture accepts. No
secret, no new outbound channel. A save's identifier names a history entry, so one not of its
exact form is refused before anything is read. **A file put back is hostile input:** read
only as the configuration's form and refused otherwise, its changes pass the slice service's
check, so it reaches Orca only as a checked save can.

## What this design needs from the others

[Several printers](2026-12-15-several-printers-design.md): the section Printers and its forms,
the rule for the plate's target, the history's lines for printers and nozzles. [Wider profile
catalog](2026-12-15-wider-profile-catalog-design.md): the search Add a filament opens, the
lines of a filament and of a printer type, "No longer offered" and lost. [Onshape group
profiles](2026-12-15-group-profiles-design.md): a profile's screen and its advanced settings,
the quality's rule, writing through this design's save, conflict message and history, the
copy into the built-in default. [Sentry](2026-12-15-sentry-design.md): an unusable saved
configuration and a history entry that cannot be written are failures of the service; a
refused file is a user's error, and its contents never go to the log or Sentry.

## Decided while aligning with the mockup

Proposed by the agent and approved by the owner on Wed 2026-12-16; each can be overruled
here. **A task asks before leaving once something was typed** (it has nothing to save, so it
offers Leave and Keep going). **A configuration saved before this work is converted when
first read, with no way back.** **The mockup at its fourth round is the reference for the
look** of the configuration area and the new wizard screens, at 320, 480 and 640 px.

## Risks and what is not known

- **Save again on the same item replaces the other user's change;** the message says so.
  Reading at every step move and menu opening is believed cheap (a few kilobytes).
- **A history entry lost at a restart** before it is written, with no repeat from the page,
  leaves a save that cannot be put back. Accepted.
- **A field an Onshape group changed** no longer follows the built-in default's later
  improvements to that field. **A converted profile prints differently** from the print
  settings it named, but for the layer height; how much is known only from test prints.

## What the owner must do

Nothing beyond approving this design: no choice is left here.

## Differences from the code as built

- The header's faint reload glyph becomes the gear; it reads "Config: PenguinSlicer default"
  for an Onshape group that never saved. The area, its screens and the extra reads are new.
- Today's document is a whole copy naming one printer, and one filament profile and one set
  of print settings in every profile, with a colour for each filament and no identifiers. The
  differences under a new name, profiles with a quality, and the built-in default's fixed
  identifiers and list of changes are new. The save is used by no screen, writes no history,
  takes no save identifier and has no rate limit; Download and Put back from a file are new.
- The plate keeps its choice by name; a newer configuration read on the Preview or Send step
  always slices again; the notification reads "The plate now uses PLA · Standard.". The
  contract and guides describe a fixed set changed by hand. The wizard's guide leaves open
  whether the upload switch stays: it stays.
- Built sentences reworded to say "Onshape group" (the relay's "No printer is paired with this
  group yet." and two more, the front server's "You are not in that group.", the printer
  connector's, and the wizard's "your group"); and the service's "Tell the PenguinSlicer team
  what you were doing when it happened." becomes "Tell PenguinSlicer developers what you were
  doing when it happened." everywhere. The details list each.
- **From the text before the mockup rounds:** the header, card rows, "Close configuration" and
  "Back to configuration" became the band, the one list and the named back button; one
  section per filament replaced Filaments and Profiles; Uploaded files, a filament's colour
  and place, and a profile's print settings per printer type are gone; every item is one form
  with Save and Revert; the conflict's second button is Revert; History gained Download and
  Put back from a file.
