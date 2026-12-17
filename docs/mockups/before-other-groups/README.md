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
    which keeps three nozzles (0.6 mm High Flow; 0.6 mm standard named TPU; 0.6 mm standard
    named PA6-CF only). The Onshape group has three filaments, PETG, TPU and PA6-CF, with two
    or three profiles each, spread across those nozzles. PETG and PA6-CF each have a profile
    named Structural.
  - **Several printers**: two printer connectors, "Shop" and "Alex's house", with five
    supported printers and one not supported (an H2D), on five filaments: the built-in
    default's PETG, PLA and G-Flex PETG, with the Onshape group's own profiles, and the
    Onshape group's Black PPA and PA6-CF. PETG and PA6-CF each have a profile named
    Structural.
- **Width**: 320, 480 or 640 px inside a stand-in Onshape tab, or 800 px in a browser tab.
- **Printers' states** sets every printer's state at once, among them each of the
  printer-status icon's four rules for several printers. It lists only the states of the
  chosen setup, and is off with No printer.
- **Make it happen** makes another user's action or a printer's report happen now: the
  chosen printer reports another nozzle (or none yet), a printer removed, a storage card
  missing, the configuration changed, a printer connector going offline, the Filament tab
  failing, an unusable saved configuration. It lists only what can happen in the chosen
  setup.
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

### The Settings and Layout steps

- The grey line under the Profile menu naming the nozzle the profile is for, and the kept
  nozzle it names (`settings-nozzle`, One printer): choose PA6-CF, profile Structural. Every
  profile shows this line.
- The line of a profile set for one nozzle flow only (`settings-flow`, Several printers):
  choose Alex's X1C on the Layout step, then the profile Warm on the Settings step.
- The grey line when a profile's print settings fall back (`settings-fallback`) is gone: with
  the nozzle following the profile, a profile's print settings are always for its own nozzle
  size, so no case is left in which they fall back.
- A filament that does not fit the printer, greyed in the Filament menu (`settings-notfit`).
- A profile holding a setting PenguinSlicer no longer has (`settings-lost`): profile Low fan.
- The Layout step's line of figures with the printer choice, opened, redrawn for a smaller
  printer, as plain text with one item, for the built-in default, after a slice, and after
  another user removed the target (`layout-menu`, `layout-menu-open`, `layout-redrawn`,
  `layout-one`, `layout-default`, `layout-sliced`, `layout-removed`). Arrange packs the parts
  so that they fit a 256 mm printer.

### The Send step

The printer choice has no "Printers" link at its foot, and nothing in the wizard's steps links
into the configuration from it.

- The printer choice opened with every row: free, printing with whose print, nozzle not
  known (now choosable, since the print follows the profile's nozzle), a printer whose
  fitted nozzle differs from the profile's (its line says so), not connected, a filament
  that does not fit (greyed), For download (`send-menu`, `send-filament`).
- The nozzle (each opens in One printer unless named): the printer reports another nozzle
  than the profile's, with Send off and Choose another profile (`send-one-mismatch`; and
  `send-refusal`, Several printers, where Garage H2S changes nozzle at the Send step); the
  profile names a kept nozzle the printer cannot confirm, with the one-line reminder
  (`send-one-named`); no nozzle reported yet, with Send off (`send-one-unknown`); a printer
  that does not report its flow (`send-flow-not-reported`, Several printers). By hand: use
  Make it happen, "The nozzle the chosen printer reports".
- A printer printing another user's print, with the blue line naming a free printer; a print
  started on the printer's screen; waiting for a person (`send-printing`, `send-screen`,
  `send-waiting`).
- A free printer with the plate-clear line naming the printer connector (`send-free`), and
  with one printer (`send-one-free`).
- Not connected, with the four amber lines (`send-notconn`).
- Switching printer: the same printer type sends the same slice (`send-same`); another printer
  type where every instance fits, with Slice for (`send-slice-again`); where instances do not
  fit, with Lay out for and then the Layout step with Go back (`send-lay-out`, `send-laid-out`);
  a changed setting the other printer does not allow (a bed temperature above the X1C's), with
  Change settings (`send-settings`).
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
  group and **Add a filament**; under "Other" Uploaded files and History. From 480 px the list
  stands down the left side; below 480 px it is the menu behind the section's name in the
  band.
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

Each screen, its link name in brackets:

- The area (`area`, any setup), the menu of sections below 480 px (`area-menu`, any setup),
  an Onshape group with nothing changed (`area-empty`), a saved configuration that cannot be
  used (`area-unusable`, any setup), shown at the top of each section.
- Printers: the section (`printers`, any setup), none yet with what a printer connector is
  (`printers-empty`), a printer connector offline (`printers-offline`), printers not supported
  and a lost printer type for download (`printers-unsupported`). Each printer connector and
  each printer is a row that opens its screen; "Add a printer to Shop", "Add a printer
  connector" and "Add a printer type for download" open their tasks.
- A printer (`printer`, One or Several printers): Name, Access code and IP address (each shown
  without its value, with **Change**; the IP address field never shows a stored value), and
  **Nozzles kept for this printer**, the one fitted now marked as the printer reports it. The
  fitted nozzle matching two kept nozzles (`printer-fitted-two`); no nozzle reported yet
  (`printer-fitted-unknown`); a printer not supported (`printer-unsupported`). By hand:
  Printers, then a printer.
- On a printer's form: a nozzle added as a new row (`nozzle-add`), a kept nozzle taken off
  the list (`nozzle-remove`), a name taken (`rename`), the access code typed in its field
  (`change-code`), after Save while the printer connector tries the new access code, then its
  answer (`change-code-saved`; with **Next Add printer** set to "access code rejected" the
  answer is a refusal), the IP address field open (`change-ip`);
  removing the printer, free or printing, and Printers after (`remove-printer`,
  `remove-printing`, `removed-printer`).
- A printer connector (`connector`): its name, its computer, who paired it, its printers;
  removing it online and offline, and Printers after (`remove-conn`, `remove-conn-offline`,
  `removed-conn`). By hand: Printers, then the printer connector's row.
- Add a printer connector: the task, a wrong code, paired (`pair`, `pair-wrong`, `pair-done`,
  any setup).
- Add a printer, from "Add a printer to Shop": the task, the check running then added, a
  believed model, two nozzles, model not known, access code rejected, printer connector
  offline, not finished in time (`add`, `add-checking`, `add-believed`, `add-two`,
  `add-unknown`, `add-rejected`, `add-offline`, `add-timeout`). The other outcomes are in Next
  Add printer. A printer added keeps the nozzle it reports.
- One printer that may be on two printer connectors (`dup`).
- Printer types for download: the task Add a printer type for download, and removing one,
  whose question opens in its own row (`download-add`, `download-remove`).
- A filament's section (`filament`, any setup): its profiles, each a row with what it is for
  and its nozzle, **Add a profile**, then "This filament" (Name, Colour, Place in the Filament
  menu, the catalog filament it comes from). Removing a filament (`filament-remove`).
- Leaving with changes not saved: a profile by its back button (`leave-back`), PETG for
  another section (`leave-section`), PETG by Close (`leave-close`). Any setup.
- Add a filament: the search, typed, All printers, nothing matching (`search`, `search-typed`,
  `search-all`, `search-empty`, any setup). Search and the menus filter as you type; the
  Printer menu names models.
- A profile (`profile`, any setup): Name, What it is for, its nozzle (Nozzle size, Flow and,
  where the Onshape group keeps named nozzles of that size and flow, Kept nozzle), What it
  changes, its filament values for each nozzle flow, and its print settings for each printer
  type, which follow the nozzle. Two profiles named Structural, under PETG and under PA6-CF
  (`profile`, `profile-same-name`, One or Several printers); a profile for a kept nozzle
  (`profile-nozzle`, One printer); one field for each nozzle flow, the temperature ceiling's
  refusal and the range note, a setting no longer there with Drop this setting, G-Flex PETG's
  Standard, removing (`profile-flow`, `profile-ceiling`, `profile-lost`, `profile-gflex`,
  `profile-remove`).
- Add a profile, from a filament's section (`add-profile`, any setup): Name, What it is for,
  and the profile of the same filament it starts from.
- Uploaded files (`files`, any setup): the Units menu and Save, as the first mockup had them.
- History, Put back's question and its result, no changes yet (`history`,
  `history-putback`, `history-putback-done`, `history-empty`). Adding and removing a kept
  nozzle is a printers' entry, as adding a printer is.

### Advanced settings and saving

- The two tabs, a filament change for one nozzle flow with the range note, the ceiling's
  refusal, G-Flex PETG's "Also set by Standard", the Filament tab failing (`adv`,
  `adv-filament`, `adv-ceiling`, `adv-gflex`, `adv-fail`).
- Save as profile, and a taken name (`adv-save`, `adv-save-taken`); save it to see the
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
- The nozzle a printer reports fitted comes from Make it happen. The nozzles kept for a printer
  live with the printers, not in the saved configuration, so Put back does not change them.
- The guide links ("How to start it.", "What this changes on the printer", "How to check")
  go nowhere, as in the first mockup.
