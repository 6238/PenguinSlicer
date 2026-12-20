# Editing an Onshape group's configuration: design

The backlog entry
[Edit screens for the configuration](../plans/penguin-slicer-plan.md#known-future-work), one
of [the six designs](../plans/2026-12-15-before-other-groups.md#editing-an-onshape-groups-configuration).
The builders' names, shapes and tests are in
[the details](2026-12-15-editing-a-groups-configuration-design-details.md). The screens' look,
order and words at 320, 480 and 640 px are
[the mockup's at its fourth round](../mockups/before-other-groups/README.md); where a sentence
quoted here differs, it stands over the mockup's.

## The problem

An **Onshape group** is the Onshape company or classroom whose users share one configuration
and its printers. Its **configuration** is what everyone in it shares: its filaments, each
filament's profiles and its printer types for download. No screen changes it, and a file
placed by hand is a whole copy no later change to the built-in default reaches. The other
designs all add to it, so they need one place to edit it and one way to save it.

## What the work does

- **One button opens all configuration**, a small gear in the header, into the
  **configuration area**, a view that fills the panel, as advanced settings does.
- **Every user of an Onshape group may change its configuration;** every change, to the
  configuration or to printers, is kept with who made it and when, and any entry can be saved
  as a file and put back. **One form, one save;** when another user saved first, the user is
  told who and when. Someone else's change never throws away a slice.
- **The configuration stores an Onshape group's differences from the built-in default,** so
  what PenguinSlicer adds to the default reaches every Onshape group.
- **Text on the page says "Onshape group", never "group" alone**, naming it ("6238 (Popcorn
  Penguins)") or "your Onshape group"; built sentences are reworded.

## Terms

- A **printer type** is a Bambu Lab model as the Settings step lists it ("Bambu Lab H2S");
  parts are sliced for a printer type and a **nozzle**, a size and a flow
  ([the catalog's terms](2026-12-15-wider-profile-catalog-design.md#terms)). A **printer** is
  a real machine, reached by a **printer connector**
  ([several printers](2026-12-15-several-printers-design.md)); a **printer type for download**
  has no printer behind it.
- A **catalog filament** is one row of Orca's filament page ("Bambu PETG HF"); a
  **filament** is what the Filament menu lists ("Black PETG"), each on one catalog filament.
- **Orca print settings** are Orca's named set of settings for one model and nozzle size
  ("0.30mm Standard @BBL H2S 0.6 nozzle"). A **profile** is what the Settings step's Profile
  menu lists: under one filament, a name, what it is for, its **Layers** in a word (Thin,
  Medium or Thick) and its **changes**, serving every printer type and nozzle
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
step move, on leaving the area, on the tab's return and when a Filament or Profile menu opens.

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
   has no title of its own: the list, or the menu's button, names it. The list and the menu
   are designed for fewer than 10 filaments, most often fewer than 5; up to the limit of 20
   each scrolls within its own place.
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
saved." with **Save**, **Leave without saving** and **Keep editing**. **A task, and the
section Add a filament, ask before leaving once a box is ticked or a word typed:** "Leave Add
a printer? What you typed is not kept." with **Leave** and **Keep going**; nothing there can
be saved half done. Escape closes the menu of sections only. A slice in progress keeps going,
and the user returns to the same step. The page never reloads itself while a form has changes
not saved.

| Section | What it holds | Screens designed by |
|---|---|---|
| Printers | Printer connectors with their printers under them, the tasks to add each, then the printer types for download | [several printers](2026-12-15-several-printers-design.md#the-printers-section-in-the-configuration-area), with the catalog's lines |
| A filament (one section each) | Its profiles, each opening its screen, the task Add a profile, then "This filament" | [A filament's section](#a-filaments-section); profiles by [Onshape group profiles](2026-12-15-group-profiles-design.md#a-profiles-screen-and-its-advanced-settings) |
| Add a filament | The search of the catalog filaments | [the wider profile catalog](2026-12-15-wider-profile-catalog-design.md#in-the-configuration-area) |
| History | The configuration's history | [The history](#the-history) |

**Uploaded files are not configured here:** the Parts step's switch "Read STL files in:
inches / millimetres" stays as built. **The area belongs to the Onshape group it was opened
for:** if the current Onshape group changes, the area closes, asking first as above.

## A filament's section

A filament's section lists its profiles first, in the Profile menu's order, each a row with
its name, what it is for and its Layers ("Strong parts: 6 walls, 40% infill · Medium"); a row
opens the profile's screen. **Add a profile** follows, a task. Then "This filament":
**Name**, and **From PenguinSlicer's catalog**, the catalog filament it is on, read-only, with
any line the wider profile catalog gives it ("Standard nozzle values on a High Flow nozzle.",
"No longer offered. It still slices." or its lost line). Its foot: Save, Revert and **Remove
this filament**. A filament has no colour and no place in a menu: filaments are listed
alphabetically everywhere, the Filament menu included.

**Add a filament** opens the wider profile catalog's search, the one way a filament is added.
Each catalog filament ticked becomes a filament under its own name with one profile,
"Standard", its Layers Medium and no changes; one visit is one save, and the first opens
its section. A second filament on one catalog filament is added again and renamed.

**Remove this filament** asks once: "Remove PETG and its profiles Structural, Pulley and
Draft? Everyone in 6238 (Popcorn Penguins) loses them." It is off for the only filament, with
"The configuration needs at least one filament."

## Saving

Every form that changes the configuration has its own **Save**, reading "Saving…" while it
sends, retried by PenguinSlicer's one retry policy. Once saved, a green message in the
history's words shows at the top ("Renamed the filament PETG to Black PETG."), and the page
takes the new configuration at once. A printer's form saves printers, not the configuration.
**A form prevents every refusal it can cause,** with the reason under the field and Save off
("Another filament is already named PETG.", "A name has 1 to 40 characters.", "The
configuration holds at most 20 filaments."); one that still arrives is shown as a failure of
PenguinSlicer, the front server's reason under Details. **A save that adds or changes a
profile's changes** is checked by the slice service for values outside the table of settings'
bounds, never for a printer's or a nozzle's limit (the Settings step's); while it cannot be
reached, the save is refused with the service's words and the form keeps its entries.

## When another user saved first

One rule for every save of every design: a save is written only if the configuration has not
changed since the screen read it. Otherwise nothing is merged silently: the form keeps the
user's entries and shows an amber message naming who saved and when. In the area:

- Something else changed: "Alex Chen saved a change at 4:32 pm, after you opened this screen."
  / "Save again to add your change to theirs, or Revert to see theirs." with **Save again**
  and **Revert**.
- The same filament or profile changed: "Alex Chen changed Structural of PETG at 4:32 pm,
  after you opened this screen." / "Save again to replace their change with yours, or Revert
  to see theirs."
- It was removed: "Alex Chen removed Structural of PETG at 4:32 pm, after you opened this
  screen." / "Your change is not saved. The button at the top goes back." (on a section's own
  form, "Your change is not saved. Choose another section."), with no button.

In the dialog Save as profile the second button is **Leave without saving**, and the remedies
end "or leave without saving." **Save again** applies the user's one change to the
configuration as it is now. Times read "4:32 pm", or "Tue Dec 15, 4:32 pm" on another day.

## Differences from the built-in default

A field of the differences is as small as a user changes it: a name, what a profile is for,
its Layers, one setting it changes. What a user sees, and what slices, is always the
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
below), then one line per change: "Added the filament Generic PETG, with the profile
Standard.", "Renamed the profile Draft of PETG to Quick.", "Changed the layers of Structural
of PETG to Thin.", "Changed what
Structural of PETG is for.", "Changed the settings of Structural of PETG." (naming the
filament, over the mockup's "…of Low fan."), "Added Bambu Lab X1 Carbon, 0.4 mm standard
nozzle under For download." Other designs add lines; anything else reads "Changed
<section>." The front server works the lines out from the configuration before and after. The
save that replaced an unusable configuration reads "Replaced the saved configuration that
could not be used." With no entry the section reads "No changes yet."

**PenguinSlicer's own changes** to the built-in default are entries too ("PenguinSlicer · Mon
Dec 14", "Added the filament G-Flex PETG, with the profile Standard."), shown only where the
change reached the Onshape group's configuration and after its first entry, not counted among
the 100 entries kept.
**Changes to printers** are entries written by the several printers design ("Added a 0.4 mm
standard nozzle to Shop H2S."). All carry names only, never a serial number, an IP address or
an access code.

**Download**, on every entry, saves the configuration as it was after that entry (the
differences of the newest save at or before it, for an entry that is not a save) as a file
through the browser, and the entry shows "Saved penguinslicer-6238-2026-12-15.json to this
computer." The file names the Onshape group, who saved and when, and never holds a printer: a
user's own protection against another user's changes.

**Put back.** The newest 100 entries are kept, and each save's entry keeps the Onshape group's
differences after it. Every save's entry but the newest has **Put back**; PenguinSlicer's
entries and those for printers have none. It asks, in place under the entry:

> Put back this Onshape group's changes as they were after Alex Chen's save of Tue Dec 15,
> 4:32 pm? Put back undoes later changes. The History keeps them.

When the built-in default changed since that save, the question adds "PenguinSlicer's own
changes since then stay." **Put back** and **Cancel**; Put back is a new save, whose entry reads
"Put back this Onshape group's changes as they were on Tue Dec 15, 4:32 pm." It restores that
entry's differences over the built-in default as it is now, never printers, unchecked since it
restores what was once accepted. If someone saves in between, the question shows again under
"Sam Rivera saved a change at 4:40 pm, after you opened the History."

**Put back from a file** opens the browser's file chooser and takes any PenguinSlicer
configuration file, another Onshape group's included. It must be a PenguinSlicer
configuration of a form the front server reads, its configuration at most 256 kB as a saved
one is, breaking none of the configuration's rules; its changes are checked by the slice
service as a save's are, since a file may be edited by hand. Then the page says what the file
holds (the filaments and profiles worked out from its differences, never from its own
summary) and asks; these words stand over the mockup's, which name no Onshape group:

> penguinslicer-6238-2026-12-15.json holds the configuration of 6238 (Popcorn Penguins) after
> Alex Chen's change of Tue Dec 15, 4:32 pm: the filaments PA6-CF, PETG and TPU, with 9
> profiles. Put back this Onshape group's changes as they were in this file? Put back undoes
> later changes. The History keeps them.

For another Onshape group's file the question says what is replaced:

> penguinslicer-northside-2026-12-10.json holds the configuration of Northside Makers after
> Jo Park's change of Thu Dec 10, 9:05 am: the filaments PETG and PLA, with 4 profiles.
> Replace the filaments and profiles of 6238 (Popcorn Penguins) with those in this file?
> Printers stay as they are. The History keeps what is replaced.

Either is a new save, its button **Put back** or **Replace**, its entry "Put back this Onshape
group's changes from the file penguinslicer-6238-2026-12-15.json." or "Replaced this Onshape
group's filaments and profiles with those of Northside Makers, from the file
penguinslicer-northside-2026-12-10.json." A file that is not one reads "notes.txt is not a
PenguinSlicer configuration, so nothing was put back."; one the check refuses, "…json holds a
value PenguinSlicer does not accept, so nothing was put back." over the check's sentence
("Structural of PETG: Nozzle temperature must be at most 350, not 2400.").

## A plate that is open when the configuration changes

- **No slice yet:** a newer configuration is taken at once and the next slice uses it.
- **A slice running or finished:** the page keeps the configuration the parts are sliced
  with, so the slice can still be sent. When a newer one waits, one muted line shows on the
  result and on the Send step: "The configuration changed after these parts were sliced."
  with **Slice again**, which takes it. The user's own save is taken at once.

**A rename** only changes the name shown: the parts find their filament and profile by a
hidden identifier. **A removed filament or profile** is replaced by the first filament that
fits the printer type and nozzle, or the filament's first profile: "PETG is no longer in the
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
- **A downloaded file** rests on the user's computer; of a file put back only its save is
  kept. **Every user of the Onshape group sees both, and nobody else.** No second copy is on
  the server ("A second copy of the state" stays open in the plan).

## New entities and identifiers

| Entity | Identifier | Durability | Rename story |
|---|---|---|---|
| A filament | A short random identifier made when it is added, never shown, unique among the filaments; the built-in default's are fixed in the repository, of a form the page never makes, and never reused | While it exists | Kept across a rename; parts in a browser find their filament by it |
| A profile | The same kind, unique within its filament | While it exists | The same |
| A save | A random identifier the page makes once for each press of Save (or Put back) and sends with every try, so a repeated try is recognised as done | Until its entry falls outside the newest 100 | Never renamed |
| A history entry | The save's identifier, or for a change to a printer one the relay makes in the same form | Until it falls outside the newest 100 | Never renamed |
| A configuration file | Its name, "penguinslicer-", the Onshape group's id and the entry's date; inside, the Onshape group and the save it came from | On the user's computer | Never renamed by PenguinSlicer |

## Limits

At most 20 filaments and 20 profiles of one filament, as today, counted in the configuration
a user sees (one PenguinSlicer adds may take an Onshape group past 20); 10 printer types for
download, a bound of the document only (each is there once; the catalog offers nine); 256 kB
for the document and a file's configuration, 300 kB for the file; 100 history entries, at
most about 27 MB for an Onshape group at every limit; 20 saves a minute by one user.

## Older pages, restarts and deploys

**The requirement.** No front server shows an Onshape group the built-in default, or a
configuration it cannot slice with, because of a document's form, even while two front
servers run during a deploy (up to about 48 seconds). The differences are kept under a new
name beside today's document, which is never written again.

- **A configuration saved before this work is converted when first read,** and the
  differences written then; there is no way back (the owner's decision for early
  development). What matches a built-in default filament by name and catalog filament becomes
  that filament with its changed fields, the rest becomes added; a field equal to today's
  built-in default is never a difference. **A profile that named Orca print settings** takes
  the Layers word whose Orca print settings those are on its printer type and nozzle, else
  the word nearest in layer height, and keeps as changes every other value in which the two
  differ. **The requirement, without exception:** every built-in default profile, Pulley
  included, slices to the same result as before on the printer type and nozzle it was made
  for (a test compares each one's sliced output before and after), and every filament and
  profile of today's default file and of the contract's example is kept. An Onshape group's
  own saved profile converts by the same rule; a document the conversion cannot read is
  served as unusable.
- **During a deploy's overlap** a front server of before, and a page loaded before, read
  today's document as they always have; such a page never saves and reloads itself at its
  next quiet moment, and serving it ends in the first release after 7 days with no request
  from one. A new page ignores an answer older than one it has already had.

## Security

Every user of an Onshape group may edit the configuration, as the architecture accepts. No
secret, no new outbound channel. A save's identifier not of its exact form is refused before
anything is read. **A file put back is hostile input:** read only as the configuration's form,
its changes pass the slice service's check, its names are held to the rule every name follows,
and what the question says it holds is worked out from it, not taken from its words.

## What this design needs from the others

[Several printers](2026-12-15-several-printers-design.md): the section Printers, the plate's
target, the history's lines for printers.
[Wider profile catalog](2026-12-15-wider-profile-catalog-design.md): the search, the lines of
a filament and a printer type, "No longer offered" and lost.
[Onshape group profiles](2026-12-15-group-profiles-design.md): a profile's screen and advanced
settings, the table of layers, the conversion's rule, the copy into the built-in default.
[Sentry](2026-12-15-sentry-design.md): an unusable saved configuration and a lost history
entry are failures of the service; a refused file is a user's error, never logged or sent.

## Risks and what is not known

- **Save again on the same item replaces the other user's change;** the message says so. **A
  history entry lost at a restart** leaves a save that cannot be put back. Accepted.
- **A field an Onshape group changed** no longer follows the built-in default's later
  improvements to that field. **An Onshape group's own profile at a layer height no Layers
  word reaches** prints at the nearest word's once converted (no built-in profile is one).
- **Inside Onshape's panel,** Download works as the sliced file's download does (seen); the
  file chooser of Put back from a file is believed, tried during the build, and if it fails
  there a user puts a file back from PenguinSlicer in a browser tab.

## What the owner must do

Nothing beyond approving this design: no choice is left here.

## Differences from the code as built

- Built in stage 1 of [the plan](../plans/2026-12-17-before-other-groups-plan.md) (Thu
  2026-12-17), under the screens: the differences, the conversion, profiles with Layers, the
  built-in default's identifiers and changes, the save with its identifier, limit and
  history, the history and file routes, the page's read by id and "The parts now use …", and
  the reworded sentences. Built in stage 2 (Thu 2026-12-17): the gear, the
  area with its band, list, menu and named back button, one form at a time with its guard,
  the save with its identifier, retries and three conflict messages, and For download with
  its task. Shipped: stage 1 Thu 2026-12-17, stage 2 Sat 2026-12-19. Built in stage 3 (Sun
  2026-12-20), not yet shipped: a section for each filament, Add a filament, the History with
  Download, Put back and Put back from a file, and a plate open when the configuration changes.
  A save while the slice service cannot be reached shows "Saving…" through the quiet retries and
  then the panel line, not a refusal on the form. The upload switch stays. The choices of stage
  3 that differ from this text: a second filament made from one catalog filament is named with
  the next free number ("Generic PETG 2"); a filament's or profile's name taken is compared with
  capitals and small letters counted alike; Add a filament's reason past 20 filaments is its
  tooltip, and a Save again that would pass 20 is not offered; Put back is offered only on a
  save whose document is kept; Slice again after a configuration change slices only when the
  change touches what the parts are sliced with; and the waiting configuration is also taken
  when the slice it waited for fails or expires. No line records a Download of an entry's file,
  so its first use inside Onshape's panel is not recorded.
- **From the text before the mockup rounds:** the header, card rows, "Close configuration" and
  "Back to configuration" became the band, the list and the named back button; one section per
  filament replaced Filaments and Profiles; Uploaded files, a filament's colour and place, a
  profile's Orca print settings per printer type and a save checked against printers' limits
  are gone; every item is one form; History gained Download and Put back from a file.
