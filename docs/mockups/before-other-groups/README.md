# Mockup: before other Onshape groups use PenguinSlicer

A clickable mockup of the screens the specs of Tue 2026-12-15 add to the panel: the printer
choice and several printers, the configuration area with its sections, the wider profile
catalog's search, profiles an Onshape group makes, and printers PenguinSlicer does not
support. The specs are the authority for what each screen holds and its words; this mockup
is for trying them in a browser. Where the specs were silent, or disagreed, the choices made
are listed in
[the build report](../../orchestration/before-other-teams/mockup-build-report.md).

It was made by copying [the print wizard mockup](../print-wizard/index.html) (which is not
changed) and taking the built wizard's own style sheet, so it looks like the wizard as built
today: `css/panel.css` and `css/wizard.css` are the built wizard's, unchanged, and
`css/config.css` adds only what the new screens need, in the same look.

## Opening it

Serve this folder with any static file server and open `index.html`, for example:

```
python3 -m http.server 6241 --directory docs/mockups/before-other-groups
```

then `http://localhost:6241/`. Plain files, classic scripts, no build step, nothing loaded
from a network, system fonts. Every screen in the list below has its own address,
`index.html#setup=<setup>&s=<screen>`, where the setup is `none`, `one` or `several`; a
screen that exists in only one setup opens in that one whatever the address says. `&w=tab`
opens it in the wide browser tab (`index.html#setup=several&s=send-menu&w=tab`), and
`index.html#setup=one` alone opens a setup at its first screen.

Pictures of the screens this round changed or added are in `screens/`, at 320 and 640 px,
named `<setup>-<screen>-<width>.png` as in the list below.

## The mockup's controls

The yellow bar above the panel is the mockup's, not PenguinSlicer's.

- **Setup**, first in the bar, holds across every screen (the wizard's steps, the Send step,
  the printer-status icon, the whole configuration area):
  - **No printer**: the Onshape group has no printer connector and no printer, and nothing
    changed from the built-in default. The wizard still slices and the file still downloads.
  - **One printer**: one printer connector, "Shop", with one printer, the H2S "Shop H2S",
    with three nozzles: 0.6 mm High Flow (fitted), 0.6 mm standard and 0.4 mm standard. The
    Onshape group has three filaments, PA6-CF, PETG and TPU, with two or three profiles each.
    PETG and PA6-CF each have a profile named Structural.
  - **Several printers**: two printer connectors, "Shop" and "Alex's house", with five
    supported printers of four printer types (two H2S, a P1S, an X1 Carbon, an A1), each with
    two or three nozzles, and one printer not supported (an H2D), on five filaments: Black
    PPA, G-Flex PETG, PA6-CF, PETG and PLA. PETG and PA6-CF each have a profile named
    Structural. One profile serves every printer and nozzle.
- **Width**: 320, 480 or 640 px inside a stand-in Onshape tab, or 800 px in a browser tab
  (where the Parts step shows the upload area).
- **Printers' states** sets every printer's state at once, among them each of the
  printer-status icon's four rules for several printers. It lists only the states of the
  chosen setup, and is off with No printer.
- **Make it happen** makes another user's action or a printer's report happen now: the
  chosen printer reports the nozzle chosen (Send turns on by itself), another nozzle, or none
  yet; a printer removed, a storage card missing, the configuration changed, a printer
  connector going offline, the Filament tab failing, an unusable saved configuration. It
  lists only what can happen in the chosen setup.
- **Next save**, **Next Add printer**, **which reports** and **Next pairing** choose the
  outcome of the next press of Save (or Put back), Add printer and Pair, in every setup.
- **Start again** starts the chosen setup again.
- **Every screen and state** lists each screen below as a link. A link opens its screen in
  the chosen setup where the screen exists there; otherwise the setup it opens in is named
  after it.

You are Jordan Lee, in the Onshape group 6238 (Popcorn Penguins). The other people (Alex Chen,
Sam Rivera), the printer connectors "Shop" and "Alex's house", the printers and their serial
numbers are invented.

## Every screen, and how to reach it

Each item names the link in the bar's list (its address is `#setup=…&s=` and the name in
brackets), the setup it opens in, and the clicks that reach it by hand. A screen marked "any
setup" opens in whichever setup is chosen.

### The main panel and the printer-status icon

- The gear in the header (`main`, any setup): every step's header, after "Config: 6238 (Popcorn
  Penguins)".
- One printer, the icon Free, Printing 61%, Waiting and Not connected, and the badge of a last
  ending (`icon-one-free`, `icon-one-printing`, `icon-one-waiting`, `icon-one-offline`,
  `icon-one-badge`): Setup One printer, use Printers' states, click the icon.
- No printer (`icon-none`), and its link "How to pair a printer", which opens the
  configuration's Printers with the form to add a printer connector open
  (`icon-none-pair`): Setup No printer, click the icon. This is the way from No printer to a
  printer connector; the printer details no longer end with a "Printers" link.
- Several printers, each of the icon's four rules (`icon-r1`, `icon-r1w`, `icon-r2`, `icon-r3`,
  `icon-r3w`, `icon-r4`): Setup Several printers, use Printers' states.
- The printer details with a row opened, a printing printer, a printer whose printer
  connector is offline (`details-row`, `details-printing-row`, `details-offline-row`): click
  the icon, then a row. Opening a row with a last ending marks it seen and the badge goes.

### The Parts, Settings, Layout and Preview steps

**The summary at the top of every step from Settings on** (Settings, Layout, Preview with its
slicing card, and Send) is three short lines in the same place and form at every width: "5
parts, 16 instances"; the filament and the profile, "PETG · Structural" (with the amber chip of
changes from advanced settings when there are any); then the printer and the nozzle, "Shop H2S ·
0.6 mm High Flow nozzle". With no printer the printer is the printer type, "Bambu Lab H2S · 0.6
mm High Flow nozzle"; with no nozzle chosen the nozzle reads "Nozzle not known". It follows every
choice as it is made, on the Settings step and in the printer choice of the Send step. No other
line of these steps repeats the printer and the nozzle as a status line; the Settings step's
menus and the Send step's "Nozzle chosen" and "On Shop H2S now" lines stay, since they compare.

- In a browser tab (Width 800 px), the Parts step's upload area with the switch "Read STL
  files in: inches / millimetres", kept by the browser, as the built page has it
  (`parts-upload`, any setup). Inside Onshape the prompt stands in its place.
- The Settings step (`settings`, any setup): **Filament** (alphabetical), **Printer** (the
  supported printers by name; a plain line with one printer; **Printer type**, for a
  download, with no printer), **Nozzle** (the chosen printer's nozzles, "0.6 mm High Flow",
  the one it reports marked "on Shop H2S now" ("last reported by Alex's X1C", grey, when not
  connected) and chosen first; with no printer, the printer
  type's sizes and flows from Orca's catalog), **Profile**, then one quiet line naming the
  Orca print settings taken ("Print settings: Orca's 0.24mm Balanced Quality @BBL H2S 0.6
  nozzle, with Structural's changes."), then Advanced settings.
- The Printer menu opened, each printer's fitted nozzle (`settings-printer-open`); the Nozzle
  menu opened (`settings-nozzle-open`); a printer that has not reported its nozzle, none
  marked and the first chosen (`settings-nozzle-unknown`, Shop P1S); the Nozzle menu of a
  printer type with no printer (`settings-none`).
- The layers: a profile's Layers (Thin, Medium or Thick) takes Orca's print settings of that
  layer height for the nozzle. Pulley, Thin, on a 0.4 mm nozzle takes Orca's 0.16mm Standard
  @BBL H2S (`settings-fine`); on a 0.2 mm nozzle Orca has nothing thinner, so the line adds
  "Orca has nothing thinner for a 0.2 mm nozzle, so Thin prints as Medium here."
  (`settings-only`, No printer, the printer type's 0.2 mm nozzle). Choose Pulley of PETG and
  change the nozzle.
- A profile that sets a value for one nozzle flow only (`settings-flow`, Warm on a standard
  nozzle); a filament that does not fit the printer, greyed (`settings-notfit`); a profile
  holding a setting PenguinSlicer no longer has (`settings-lost`, Low fan).
- The Layout step's line of figures under the view holds only the sizes, "340 × 320 mm, up to
  340 mm tall, 12 mm apart"; the printer and the nozzle are in the summary (`layout-line`, any
  setup); redrawn for a smaller printer, for the built-in default, and after another user
  removed the target (`layout-redrawn`, `layout-default`, `layout-removed`). The printer is
  chosen at the Settings and Send steps, not here. Arrange packs the parts so that they fit a
  256 mm printer.
- The Preview step's slicing card reads "Slicing" with its share, and its result shows the
  figures; the printer and the nozzle are in the summary (`preview-line`, any setup).

### The Send step

The printer choice has no "Printers" link at its foot, and nothing in the wizard's steps links
into the configuration from it.

- The printer's line in the card shows the nozzle chosen at the Settings step and the nozzle
  the printer reports ("Nozzle chosen: 0.6 mm High Flow", "On Shop H2S now: 0.4 mm
  standard", in amber when they differ; for a printer not connected, "Last reported by
  Alex's X1C: 0.6 mm High Flow").
- The printer choice opened with every row: each printer's fitted nozzle, and a printer with
  another nozzle fitted saying so in one line ("Has a 0.4 mm standard nozzle, not the 0.6 mm
  High Flow chosen."); printing with whose print, nozzle not known, not connected, a
  filament that does not fit (greyed), For download (`send-menu`, `send-filament`).
- The nozzle (each opens in One printer unless named): a different nozzle fitted, with Send
  off, the line "Shop H2S has a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle." and
  **Slice for the 0.4 mm standard nozzle instead** (`send-one-mismatch`; and `send-refusal`,
  Several printers); the printer then reporting the nozzle chosen, Send on by itself
  (`send-one-swapped`); Slice for the fitted nozzle instead, back through the Preview step
  (`send-one-instead`); no nozzle reported yet, with Send off (`send-one-unknown`); a printer
  that does not report its flow (`send-flow-not-reported`, Several printers); a High Flow
  nozzle chosen and another printer type with no High Flow chosen at Send (`send-no-hf`,
  Alex's A1). By hand: Make it happen, "The nozzle the chosen printer reports", then "reports
  the nozzle chosen".
- A printer printing another user's print, with the blue line naming a free printer; a print
  started on the printer's screen; waiting for a person (`send-printing`, `send-screen`,
  `send-waiting`).
- A free printer with the plate-clear line naming the printer connector ("Check that the plate
  of Garage H2S (printer connector Shop) is clear and PETG is loaded.", `send-free`), and with
  one printer (`send-one-free`).
- Not connected, with the four amber lines (`send-notconn`).
- Switching printer: the same printer type sends the same slice (`send-same`); another printer
  type where every instance fits, with Slice for (`send-slice-again`); where instances do not
  fit, with Lay out for and then the Layout step with Go back (`send-lay-out`, `send-laid-out`);
  a change the other printer type does not allow, in the slice service's check's words
  ("Structural sets Outer wall acceleration to 20000 mm/s². A Bambu Lab A1 takes at most 12000
  mm/s². Choose another nozzle or profile."), with Change settings (`send-settings`, Alex's
  A1 chosen with a 0.4 mm standard nozzle).
- A refusal: no storage card (`send-storage`); the amber warning that a printer may not take
  commands (`send-signed`).
- A printer type for download chosen (`send-download`); no printer, with Download on and the
  line that says how to add one (`send-none`, No printer).
- After Send, the print card naming the printer (`send-card`); then Make it happen, "Sam Rivera
  removes the printer your print is on", for the card's ending.
- The chosen printer removed by another user (`send-target-removed`); the configuration changed
  after slicing (`send-config-changed`).

### The configuration area

Built on [the approved design](navigation-concept-a.html) and its six rules. The gear opens
the area on Printers.

- **The band.** One dark blue band directly under the "PenguinSlicer" line, the same on every
  configuration screen: "Configuration · 6238 (Popcorn Penguins)" and **Close** at its right
  end. Close only leaves, asking first when a form has changes not saved. From 480 px the band
  is one row; below 480 px it has a second row, holding the current section's name with ▾
  (the menu of sections) or, on an item or a task, the way back and the title.
- **The sections** are one list: Printers; under "Filaments" each filament of the Onshape
  group, alphabetically, and **Add a filament**; then, below a thin line, History. From
  480 px the list stands down the left side; below 480 px it is the menu behind the section's
  name in the band. The one exception is a profile's advanced settings, where the same place
  lists its groups of settings and the back button is the way out.
- **Items and tasks** open one step below their section: a printer, a printer connector and
  the tasks Add a printer connector, Add a printer and Add a printer type for download below
  Printers; a profile and the task Add a profile below their filament. Each has a bordered
  button before its title naming where it goes back to ("‹ Printers", "‹ PETG"): in the
  band's second row below 480 px, at the head of the right column from 480 px. Each item's
  title is followed by a line saying what it is and what it belongs to ("Profile of PETG",
  "Printer on Shop · …", "Printer connector of 6238 (Popcorn Penguins) · Online").
- **Every item is one form with one foot:** Save and Revert at the left, **Remove this …** at
  the right; Save is grey until something changed, and "Changes not saved" shows beside it
  when something has. A filament's own values ("This filament", under its profiles) work the
  same way. A task has its one button at its foot (Pair, Add printer, Add profile, Add).
  Remove asks its question in place of the foot.
- **Leaving a form with changes not saved** (by the back button, by another section, by
  Close) shows the amber question at the top of the form: "Structural of PETG has changes that
  are not saved." with Save, Leave without saving and Keep editing.
- **Leaving a task once something was typed in it** (Add a printer connector, Add a printer,
  Add a filament, Add a profile; by the back button, by another section, by Close) shows the
  same amber question at the top of the task: "Leave Add a printer connector? What you typed
  is not kept." with **Leave** and **Keep going**. Keep going stays with what was typed. A task
  with nothing typed leaves at once. In Add a filament, words in the search or a filament
  ticked count as typed; the three menus do not. Below 480 px a task has no list of sections,
  so it is left by the back button or Close.

Each screen, its link name in brackets:

- The area (`area`, any setup), the menu of sections below 480 px (`area-menu`, any setup),
  an Onshape group with nothing changed (`area-empty`), a saved configuration that cannot be
  used (`area-unusable`, any setup), shown at the top of each section.
- Printers: the section (`printers`, any setup), none yet with what a printer connector is
  (`printers-empty`), a printer connector offline (`printers-offline`), printers not supported
  and a lost printer type for download (`printers-unsupported`). There "Shop A1" and "Old P1P"
  are supported printers whose fitted nozzle the catalog does not hold: their rows read like
  any other, and the catalog's line stands above the nozzles on each printer's screen. Add a
  printer type for download is off once every printer type is there, with "For download
  already holds every printer type PenguinSlicer offers." Each printer connector and
  each printer is a row that opens its screen; "Add a printer to Shop", "Add a printer
  connector" and "Add a printer type for download" open their tasks.
- A printer (One or Several printers): as it opens, the page asks the printer connector, "Asking
  Shop…" (`printer`), then shows **Serial number**, **IP address** and **Access code** whole,
  read-only, the IP address and the access code with **Change** (`printer-shown`); with the
  printer connector not connected, "Alex's house is not connected, so these cannot be shown."
  (`printer-offline`, Several printers with Alex's house offline). These three whole values
  appear on no other screen. Then **Nozzles for this printer**: rows of size and flow, the
  fitted one marked "On Shop H2S now" ("Last reported by Alex's X1C" when not connected). No nozzle reported yet (`printer-fitted-unknown`); a
  printer not supported (`printer-unsupported`). By hand: Printers, then a printer.
- On a printer's form: a nozzle added as a new row with a Size and a Flow menu (`nozzle-add`),
  one the printer already has, refused (`nozzle-add-taken`), a nozzle taken off the list
  (`nozzle-remove`), a name taken (`rename`), the access code typed in its field
  (`change-code`), after Save while the printer connector tries the new access code, then its
  answer (`change-code-saved`; with **Next Add printer** set to "access code rejected" the
  answer is a refusal), the IP address field open (`change-ip`);
  removing the printer, free or printing, and Printers after (`remove-printer`,
  `remove-printing`, `removed-printer`).
- A printer connector (`connector`): its name, its computer, who paired it, its printers, and
  the quiet link "Moving this printer connector to another computer" (to the guide, which
  the mockup does not have); removing it online and offline, and Printers after (`remove-conn`, `remove-conn-offline`,
  `removed-conn`). By hand: Printers, then the printer connector's row.
- Add a printer connector: the task, a wrong code, paired (`pair`, `pair-wrong`, `pair-done`,
  any setup).
- Add a printer, from "Add a printer to Shop": the task, the check running then added, a
  believed model, two nozzles, model not known, access code rejected, printer connector
  offline, not finished in time (`add`, `add-checking`, `add-believed`, `add-two`,
  `add-unknown`, `add-rejected`, `add-offline`, `add-timeout`). The other outcomes are in Next
  Add printer. A printer added has the nozzle it reports in its list.
- One printer that may be on two printer connectors (`dup`).
- Printer types for download: the task Add a printer type for download, and removing one,
  whose question opens in its own row (`download-add`, `download-remove`). A printer type
  already there, whatever its nozzle, is refused: "Bambu Lab X1 Carbon is already under For
  download."
- A filament's section (`filament`, any setup): its profiles, each a row with what it is for
  and its layers ("Strong parts: 6 walls, 40% infill · Medium"), **Add a profile**, then "This filament" (its Name and the catalog filament
  it comes from). Removing a filament (`filament-remove`).
- Leaving with changes not saved: a profile by its back button (`leave-back`), PETG for
  another section (`leave-section`), PETG by Close (`leave-close`). Any setup. Leaving the task
  Add a printer connector with a code typed, by Close (`leave-task`, any setup).
- Add a filament: the search, typed, All printers, nothing matching (`search`, `search-typed`,
  `search-all`, `search-empty`, any setup). Search and the menus filter as you type; the
  Printer menu names models.
- A profile (`profile`, any setup): Name, What it is for, **Layers** (Thin, Medium, Thick),
  and **What it changes**, the list of its changes, with **Edit advanced settings**,
  and a quiet example line of what it becomes on the Onshape group's first printer and its
  nozzle. A profile is tied to no nozzle and no printer type. Two profiles named Structural,
  under PETG and under PA6-CF (`profile-same-name`); a setting no longer there with Drop this
  setting, G-Flex PETG's Standard, removing (`profile-lost`, `profile-gflex`,
  `profile-remove`).
- **A profile's advanced settings**, opened by Edit advanced settings (any setup): the band
  stays with Close, the back button reads "‹ Structural", the title "Advanced settings", the
  line under it "Profile Structural of PETG". The wizard's two tabs and its rows; the groups
  of settings stand on the left from 480 px (`profile-adv`; the Print settings tab reads
  "Based on Orca's print settings for this profile's layers on the printer and nozzle
  chosen.") and are the band's menu below
  480 px (`profile-adv-menu`). A value set for each nozzle flow (`profile-adv-flow`, Warm);
  a value changed from Orca's, marked as the wizard marks it, with Changes not saved
  (`profile-adv-changed`); back to the profile with the changes kept and its foot saying so
  (`profile-adv-back`); a temperature past the ceiling refused (`profile-ceiling`). Save
  and Revert at its foot act on the profile.
- Add a profile, from a filament's section (`add-profile`, any setup): Name, What it is for,
  and the profile of the same filament it starts from ("The new profile starts with the layers
  and changes of Structural. Change them on its screen.").
- History (`history`, One or Several printers): **Put back from a file** at the top, and on
  each entry **Download**, which saves that entry's configuration as a file and shows "Saved
  penguinslicer-6238-2026-12-15.json to this computer." (`history-download`). Choosing a file
  shows what it holds, worked out from its differences, and asks in the editing design's words
  ("penguinslicer-6238-2026-12-15.json holds the configuration of 6238 (Popcorn Penguins) after
  Alex Chen's change of Tue Dec 15, 4:32 pm: the filaments …, with … profiles. Put back this
  Onshape group's changes as they were in this file? …"; for another Onshape group's file,
  "Replace the filaments and profiles of 6238 (Popcorn Penguins) with those in this file?
  Printers stay as they are. The History keeps what is replaced.", with **Replace**)
  (`history-file`); Put
  back makes a new entry (`history-file-done`); a file that is not a PenguinSlicer
  configuration is refused in one sentence (`history-file-refused`). Put back's question and
  its result, and no changes yet (`history-putback`, `history-putback-done`,
  `history-empty`). Download really saves a small file, so it can be chosen again with Put
  back from a file. Adding and removing a nozzle is a printers' entry, as adding a printer
  is.

### Advanced settings and saving

- The two tabs, a filament change for one nozzle flow with the range note, the ceiling's
  refusal, G-Flex PETG's "Also set by Standard", the Filament tab failing (`adv`,
  `adv-filament`, `adv-ceiling`, `adv-gflex`, `adv-fail`).
- Save as profile ("It takes Structural's layers, Medium, and serves every printer and
  nozzle."; with a layer height changed, "Layer height and line widths are not saved. They
  follow the nozzle and the layers."), and a taken name (`adv-save`, `adv-save-taken`); save it to see the
  message and the new profile in the Profile menu and in Profiles.
- Another user saved first, on another item, on the same item, or removed it
  (`conflict-other`, `conflict-same`, `conflict-removed`), and in Save as profile
  (`save-as-conflict`); a save refused by the slice service's check (`save-refused`); the
  slice service not reachable (`save-unreachable`).

## What is faked

- Everything: no server, no slicing, no Onshape, no printer. Nothing is kept after a reload.
- The configuration is the built-in default with the Onshape group's changes over it, held in
  memory, so adding, renaming, removing and Put back change what every screen shows for the
  rest of the visit.
- The parts are five fixed parts with 16 instances; the Layout step draws the parts from above
  in place of the 3D view, and the Preview step's slice is a short progress bar. The Parts
  step's quantities cannot be changed.
- The catalog of filaments is a sample of about forty of Orca's 233 catalog filaments, so the
  search's counts are the sample's. Print settings, settings and their values are samples.
- Times are invented, on Wed Dec 16 around 2:40 pm.
- A printer's model when it is added comes from the bar's "which reports" menu, not from the
  serial number typed.
- The nozzle a printer reports fitted comes from Make it happen. A printer's nozzles live with
  the printers, not in the saved configuration, so Put back does not change them.
- Orca's print settings for Thin, Medium and Thick are the table of layers on the H2S as the
  specs give it from Orca 2.4.2's files (0.2 mm nozzle: Medium 0.10mm Standard, Thick 0.12mm
  Balanced Quality, Thin as Medium; 0.4 mm: 0.16, 0.20 and 0.24mm Standard; 0.6 mm: 0.18mm
  and 0.24mm Balanced Quality, 0.30mm Standard; 0.8 mm: 0.24mm and 0.32mm Balanced Quality,
  0.40mm Standard). Other models use the same layer heights with their own model code, but
  the X1 Carbon family's 0.4 mm nozzle, which takes 0.16mm Optimal, 0.20mm Standard and
  0.24mm Draft @BBL X1C; all of these are samples. The values advanced settings shows as
  Orca's are samples, and so are the printer types' limits on the outer wall acceleration
  (but the A1's 12000 mm/s², seen in Orca's files).
- A printer's serial number, IP address and access code are invented (documentation-range
  addresses such as 192.0.2.41), and the printer connector's answer takes about a second.
- Put back from a file reads the files this mockup's Download saves. A file of a change made
  in an earlier visit (not in the setup's own History) is shown, but cannot be put back.
- The guide links ("How to start it.", "What this changes on the printer", "How to check",
  "Moving this printer connector to another computer") go nowhere, as in the first mockup.
