# The third mockup, the configuration area rebuilt on concept A: report

Built Thu 2026-12-17 from [the brief](mockup-round-3-brief.md), for the owner's feedback in
section 9 of [owner-feedback.md](owner-feedback.md), which approved the third drawing of
concept A ([navigation-concept-a.html](../../mockups/before-other-groups/navigation-concept-a.html),
not edited). The mockup is
[docs/mockups/before-other-groups](../../mockups/before-other-groups/index.html); its
[README](../../mockups/before-other-groups/README.md) lists the controls and every screen with
its address. Only the mockup changed: `index.html`, `css/config.css`, `js/config.js`,
`js/frame.js`, `js/core.js` (data) and three sentences of `js/wizard.js`; no spec, plan or
product code was edited.

## What changed

### The frame of every configuration screen

- **The band** (rule 1). Directly under the "PenguinSlicer" line with the printer-status
  icon, one dark blue band (`#0b3a66`) on every configuration screen: the caption
  "Configuration · 6238 (Popcorn Penguins)" in the approved page's small capitals, and
  **Close** at its right end. From 480 px it is one row and never changes height; below
  480 px it is always two rows, the second holding either the current section's name with ▾
  or, on an item or a task, the way back and the title, with Close at the right of that row as
  the approved pictures draw it. The light band, the location line, the pills, "Close
  configuration", the "‹ Section" text links and the yellow strip at the bottom are gone.
- **The sections** (rule 2): Printers; under the small label "Filaments" each filament of the
  Onshape group, then **Add a filament** in blue; under "Other" Uploaded files and History.
  From 480 px a white list 156 px wide down the left, the current entry in solid blue; below
  480 px a white menu that opens from the section's name in the band (one row, never wrapping;
  it closes on a choice, a click elsewhere or Escape).
- **The way back** (rule 3): a bordered button naming where it goes ("‹ Printers", "‹ PETG"),
  before the title, in the band's second row below 480 px and at the head of the right column
  from 480 px. Sections have no title under the band: the list (or the menu's button) names
  them.
- **What an item is** (rule 4): every item's first line says what it is and what it belongs
  to: "Printer on **Shop** · Bambu Lab H2S · Free · Serial number ending 7Q2X", "Printer
  connector of **6238 (Popcorn Penguins)** · Online", "Profile of **PETG**". Tasks say the
  same of what they make: "A new printer connector for **6238 (Popcorn Penguins)**", "A new
  printer on **Shop**", "A new profile of **PETG**".
- **One form, one foot** (rule 5): every item is one form, its foot Save and Revert at the
  left, "Changes not saved" beside them when something changed, **Remove this …** in red at the
  right. Save is grey until something changed (and while a field is refused). The printer's and
  the printer connector's screens work this way.
- **Nothing opens below an item** (rule 6): a nozzle is added as a new row of the printer's
  list (Size, Flow, and "Name, if this nozzle is kept for one use" with Remove inside the
  field); a kept nozzle's Remove takes its row off the list until Save; the access code and the
  IP address change in their own fields ("Change", "Do not change"); all are saved by the
  printer's Save. After a Save that changed the access code the field's note reads "Saved.
  Shop is trying the new access code on Shop H2S.", then after a moment "Shop H2S accepted the
  new access code." (or, with Next Add printer at "access code rejected", the refusal). Every
  Remove asks its question in place of the foot.
- **Leaving with changes not saved** (by the back button, by another section, by Close) shows
  the amber question at the top of the form: "Structural of PETG has changes that are not
  saved." with **Save**, **Leave without saving**, **Keep editing**.

### The sections and items

- **Printers**: each printer connector is a row ("Shop", "Printer connector · Online") that
  opens its item; its printers are rows under it, indented, each opening its item; "Add a
  printer to Shop" and "Add a printer connector" open their tasks; then "For download", its
  printer types as rows with Remove, and "Add a printer type for download", a task.
- **A filament's section** (PETG, TPU, …): its profiles first, each a row with what it is for
  and its nozzle, then **Add a profile**, then "This filament" with Name, Colour, Place in the
  Filament menu and the catalog filament it comes from, and its own foot (Save, Revert, Remove
  this filament).
- **A profile**, one step below its filament: Name, What it is for, its nozzle (Nozzle size,
  Flow, Kept nozzle), What it changes, its filament values for each nozzle flow, a setting no
  longer there with Drop this setting, Also set by (G-Flex PETG), and Print settings, one menu
  for each printer type; all saved by its one Save.
- **The tasks** Add a printer connector (pairing), Add a printer, Add a printer type for
  download and Add a profile open in their section as an item does, titled by the task's name,
  with the task's one button at the foot (Pair, Add printer, Add, Add profile). Add a filament
  is an entry of the list itself and opens as a section.
- **Uploaded files** is back to the first mockup's content: the Units menu and Save, with no
  extra line (the second round had added "Uploaded files are read in millimetres.").
- **History** keeps its content and look; Put back's question still opens in its entry.
- **Two profiles named Structural**: in One printer, PA6-CF's first profile, "Strong", is now
  "Structural" (for the nozzle named PA6-CF only), beside PETG's Structural; in Several
  printers a fifth filament, PA6-CF, with one profile "Structural" for a 0.4 mm standard
  nozzle, added by Sam Rivera on Mon Dec 14 as its History says.
- **Words**: the No printer setup's Send step reads "This Onshape group has no printer yet."
  The wizard's two lines that sent the user to "Profiles" now name the profile's screen in the
  configuration. "How to pair a printer" opens the task Add a printer connector below Printers.
- **The index of screens** in the yellow bar follows the new shape: `filaments`, `profiles`
  and the three `filament-leave*` links are gone; `area-menu`, `change-code-saved`,
  `profile-same-name`, `add-profile`, `leave-back`, `leave-section` and `leave-close` are new;
  the others open their screen in its new form.

## Where each thing of the old Filaments and Profiles screens went

| Old place | New place |
|---|---|
| Filaments: the list of filaments (colour, name, catalog filament, lines) | The list of sections, under "Filaments", by name; the catalog filament and its lines in the filament's section, under "From PenguinSlicer's catalog"; the colour in its Colour field |
| Filaments: **Add a filament** | The entry **Add a filament** at the end of the filaments in the list; the search unchanged |
| Filaments: at most 20 filaments | Add a filament's Add button off, with the tooltip |
| A filament's screen: Name, Colour, Place in the Filament menu, Save | "This filament" in the filament's section, with Save and Revert |
| A filament's screen: its profiles' names and "Change its profiles in Profiles" | The filament's section lists its profiles first, each opening its screen |
| A filament's screen: Remove this filament, and "The configuration needs at least one filament." | The foot's Remove this filament; off with that tooltip when it is the only filament |
| Profiles: profiles under a heading per filament, each with what it is for, its nozzle, a lost-setting line | The same rows, in each filament's section |
| Profiles: "A new profile is made in advanced settings, with Save as profile." | The task **Add a profile** (Save as profile in advanced settings stays as it was) |
| A profile's screen: the title "Structural of PETG" | The title "Structural", the line "Profile of PETG" |
| A profile's screen: Name, What it is for, Nozzle, each filament value for each flow, each printer type's print settings, each with its own Save | One form with one Save and Revert |
| A profile's screen: Drop this setting (saved at once) | Drop this setting marks it for the form's Save ("Pressure advance model is dropped when you save. Keep it") |
| A profile's screen: What it changes, Also set by | The same, as read-only fields |
| A profile's screen: Remove this profile, the only profile's tooltip | The foot's Remove this profile, the same tooltip |

## Choices where the approved page and the brief were silent

- **Add a filament opens as a section, with no back button.** It is an entry of the one list,
  not something below another section, so it is lit in the list (or named in the band's menu
  button) like any section; a back button would have nowhere to go.
- **Add a profile is a task of the filament's section** ("‹ PETG"), with Name, What it is for
  and the profile of the same filament it starts from; the new profile opens at once. The
  brief names "Add a profile" but not its content; starting from a profile of the filament
  gives the new profile a nozzle and settings without a second way of choosing them.
- **A task does not ask before leaving.** Its one button is an action, not a save, so the
  question's Save would have nothing to save; leaving a half-typed task loses what was typed.
- **Sections have no title.** The list from 480 px, or the menu's button below 480 px, names
  the section; a title under the band would say it a second time.
- **Printer connectors are rows of Printers**, their printers indented under them, so a
  printer connector is opened like a printer and the section stays one list of rows.
- **A printer type for download is a row with Remove, whose question opens in that row.** It
  has nothing to edit, so a screen of its own would be a form with no fields; the confirmation
  stays in place, as rule 6 allows.
- **The IP address field shows no value**, only "Change", with the same note as the access
  code, "Only Shop keeps it.", since only the printer connector keeps it.
- **A nozzle row taken off the list stays off until Save or Revert**, and the last kept nozzle
  cannot be taken off (its Remove is grey, "A printer keeps at least one nozzle.").
- **The fitted nozzle** is marked on its kept row, "Fitted now, as Shop H2S reports it", as the
  approved picture draws; when it matches two kept rows both read "May be the one fitted now.
  Shop H2S cannot tell nozzles of the same size and flow apart."; when it matches none, or is
  not reported yet, one line above the rows says so.
- **After a printer's Save** with a new IP address the note reads "Saved. Shop is trying the
  new IP address for Shop H2S.", then "Shop H2S is connected at the new IP address."; with the
  printer connector offline, "Saved. Shop is offline. PenguinSlicer keeps trying to pass the
  new access code to Shop for 10 minutes."
- **A save that another user overtook** keeps its choice on the form: Save again, or Revert
  (to theirs); a save whose item another user removed leaves the message and no button. The
  second round's "Leave without saving" and "‹ Section" at the foot would have been navigation
  at the foot of a screen.
- **Removing a filament** goes to the first remaining filament's section, with the message;
  removing a profile goes back to its filament's section.
- **Revert looks pressable at all times**, as the approved pictures draw it; with nothing
  changed it does nothing.
- **Printers' saves are not subject to Next save**: a printer and a printer connector are
  printers' data, not the configuration, as in the second round.

## Where the mockup now differs from the specs

The list of what the specs would need if the owner approves:

- [Editing an Onshape group's configuration](../../specs/2026-12-15-editing-a-groups-configuration-design.md):
  - "The configuration area": the header (title "Configuration", the muted line "Shared by
    everyone in 6238 (Popcorn Penguins)."), the list of five sections as card rows with
    summaries, Close configuration at the bottom of the list and Back to configuration at the
    bottom of each section become the dark band with "Configuration · 6238 (Popcorn Penguins)"
    and Close, and one list of sections: Printers, each filament, Add a filament, Uploaded
    files, History (down the left from 480 px, a menu in the band below 480 px). The table's
    Filaments and Profiles rows become one section per filament; the summaries are gone.
  - "The configuration area", **A confirmation**: it opens in place of the item's foot; the
    question before leaving reads "<item> has changes that are not saved." with Save, Leave
    without saving and Keep editing, at the top of the form, and also guards moving to another
    section.
  - "The Filaments section": a filament's screen is its section: its profiles first with Add a
    profile, then its values with Save, Revert and Remove this filament; the link "Change its
    profiles in Profiles" is gone; Add a filament is an entry of the list.
  - "Saving": every item is one form with one Save and a Revert, not one Save per change; the
    printers' screen has a Save too ("The printers' screen changes printers, not the
    configuration, and has no Save" no longer holds for a printer or a printer connector).
  - "When another user saved first": in the configuration area the two buttons are Save again
    and Revert; a removed item leaves no button.
- [Onshape group profiles](../../specs/2026-12-15-group-profiles-design.md), "The Profiles
  section of the configuration area": there is no Profiles section; a profile opens from its
  filament's section, titled by its name with "Profile of PETG" under it, and saves all its
  fields with one Save; Drop this setting is saved by that Save; a new profile is also made by
  the task Add a profile, not only by Save as profile ("New settings are changed where they
  were made" still holds for settings).
- [Several printers](../../specs/2026-12-15-several-printers-design.md), "The printers' screen,
  in the configuration area": printer connectors and printers are rows that open items;
  pairing, Add a printer and Add a printer type for download are tasks one step below
  Printers; a printer's rename, access code, IP address and kept nozzles are one form with one
  Save, the printer connector's answer about a new access code or IP address shown in the
  field's note after Save; remove asks in place of the foot.
- [Several printers](../../specs/2026-12-15-several-printers-design.md), "Which printer a plate
  starts on" (the no-printer paragraph): "No printer of this Onshape group can be sent to."
  reads "This Onshape group has no printer yet."
- [The wider profile catalog](../../specs/2026-12-15-wider-profile-catalog-design.md), "In the
  configuration area": Add a filament is reached from the list of sections, and a filament
  added opens its own section.

## How each of the six rules was checked, and what was seen

Three scripts ran in `playwright-cli` against `http://127.0.0.1:6240/index.html`:

- **Every opening.** Each link of the index's configuration and saving groups, in every setup
  it opens in, at 320, 480 and 640 px: 357 openings, all passing. On each: no script error, the
  setup asked for in force, the configuration area open,
  `document.documentElement.scrollWidth === clientWidth`, nothing overflowing sideways in the
  band or the right column, Close visible, the band's height, and how many times the word
  "configuration" is on the screen.
- **A walk by real clicks**, in each setup at each width: the gear; every entry of the list
  (through the band's menu at 320 px, the list on the left from 480 px); a printer and back, a
  printer connector and back; the tasks Add a printer, Add a printer connector and Add a
  printer type for download and back; PETG, a profile and back, Add a profile and back; Add a
  filament; then a change to a profile and the back button (the question; Keep editing stays;
  the back button again and Leave without saving goes back), a change to PETG and another
  section (the question; Leave without saving goes there), a change to PETG and Close (the
  question; its Save saves and closes, and the saved name is in the list when the area opens
  again), and Close. All nine runs passed with no script error; every screen on the way had
  the band and Close, and every control pressed answered.
- **Pictures**: 94 in `screens/` (47 states at 320 and 640 px), and others at 480 px, looked
  at beside the approved page's pictures.

Rule by rule:

1. **One band.** Seen on every opening and every step of the walk: the band is 62 px at 320 px
   on every screen (two rows) and 42 px at 480 and 640 px on every screen (one row), with Close
   visible at its right end. The word "configuration" appears once on every screen (the
   caption) but on the screens that say the saved configuration cannot be used, where the
   warning's own sentence says it. Close with a change not saved asked first in the walk.
   Pictures: the band's colour, caption and Close match the approved page's. No foot holds a
   control that navigates: the tasks' buttons act; a save another user overtook now offers
   Save again and Revert, not "Leave without saving" or "‹ Section".
2. **The one list.** The walk pressed every entry of the list in every setup at every width
   and saw it named (in the menu's button at 320 px, lit in the list from 480 px). Pictures:
   at 320 px the band's second row is one row, the section's name with ▾, never pills, never
   wrapping; the menu (`area-menu`) lists the entries with the two small labels; from 480 px the
   list stands on the left as the approved page draws it.
3. **The way back.** The walk read the back button's words on every item and task ("‹
   Printers", "‹ PETG") and pressed it. Pictures: the same bordered button before the title,
   in the band's second row at 320 px and at the head of the right column from 480 px.
4. **What it is and what it belongs to.** The walk read the first line of the printer
   ("Printer on …"), the printer connector ("Printer connector of …") and the profile
   ("Profile of PETG"). Pictures: `one-profile` and `one-profile-nozzle` (Structural of PETG
   and Structural of PA6-CF), and `several-profile-same-name`.
5. **One form, one foot.** The walk saw Save off and no "Changes not saved" on an item as
   opened, then Save on and "Changes not saved" after a change. Pictures: the printer's, the
   printer connector's, the profile's and the filament's feet, Save grey, Revert, Remove in red
   at the right; the questions to remove in place of the foot.
6. **Nothing opens below an item.** Pictures: `nozzle-add` (a new row in the list, its Save
   on), `nozzle-remove` (the row gone, Save on), `change-code` (the field edited, "Do not
   change"), `change-code-saved` (the amber "Saved. Shop is trying the new access code on Shop
   H2S."), and the answer after it; `change-ip` (the field open, no value shown); the remove
   questions in place of the foot, and For download's in its own row.

## What does not work

Nothing found broken. Known limits:

- Below 480 px an item's band row holds the way back, not the menu, so moving from an item to
  another section takes the back button first; from 480 px the list is always at hand. This
  follows rule 3's pictures.
- Only one new nozzle row at a time, as the approved picture draws it ("Add a nozzle" returns
  after Save or after the row's Remove).
- The tasks Add a printer and its outcomes show what the user typed, a whole serial number and
  an IP address, in their fields (`add-rejected`); no stored value is ever shown.
- As before: the guide links ("How to run it", "What this changes on the printer", "Where to
  find these") go nowhere; nothing is kept after a reload; a link of the index opened in a
  setup it is not marked for opens in its own setup.
