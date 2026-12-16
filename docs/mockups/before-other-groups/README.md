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
from a network, system fonts. Every screen in the list below has its own address:
`index.html#s=<screen>`, and `&w=tab` opens it in the wide browser tab
(`index.html#s=send-menu&w=tab`).

Pictures of 45 main screens at both widths are in `screens/` (`<screen>-narrow.png` and
`<screen>-wide.png`, named as in the list below).

## The mockup's controls

The yellow bar above the panel is the mockup's, not PenguinSlicer's.

- **Start from** picks a starting scenario: no printer and nothing changed from the built-in
  default; one printer; several printers on two printer connectors; a printer not supported;
  another user saved first; a printer connector offline.
- **Width**: 320, 480 or 640 px inside a stand-in Onshape tab, or 800 px in a browser tab.
- **Printers' states** sets every printer's state at once, among them each of the
  printer-status icon's four rules for several printers.
- **Make it happen** makes another user's action or a printer's report happen now: a printer
  removed, a nozzle reported or changed, a storage card missing, the configuration changed,
  a printer connector going offline, the Filament tab failing, an unusable saved
  configuration.
- **Next save**, **Next Add printer**, **which reports** and **Next pairing** choose the
  outcome of the next press of Save (or Put back), Add printer and Pair.
- **Every screen and state** lists each screen below as a link.

You are Jordan Lee, in the Onshape group 6238 (Popcorn Penguins). The other people (Alex Chen,
Sam Rivera), the printer connectors "Shop" and "Alex's house", the printers and their serial
numbers are invented.

## Every screen, and how to reach it

Each item names the link in the bar's list (its address is `#s=` and the name in
brackets) and the clicks that reach it by hand.

### The main panel and the printer-status icon

- The gear in the header (`main`): every step's header, after "Config: 6238 (Popcorn Penguins)".
- One printer, the icon Free, Printing 61%, Waiting and Not connected, and the badge of a last
  ending (`icon-one-free`, `icon-one-printing`, `icon-one-waiting`, `icon-one-offline`,
  `icon-one-badge`): start from One printer, use Printers' states, click the icon.
- No printer (`icon-none`).
- Several printers, each of the icon's four rules (`icon-r1`, `icon-r1w`, `icon-r2`, `icon-r3`,
  `icon-r3w`, `icon-r4`): start from Several printers, use Printers' states.
- The printer details with a row opened, a printing printer, a printer whose printer
  connector is offline (`details-row`, `details-printing-row`, `details-offline-row`): click
  the icon, then a row. Opening a row with a last ending marks it seen and the badge goes.

### The Settings and Layout steps

- The grey line when a profile's print settings fall back, and the line of a profile set for
  one nozzle flow only (`settings-fallback`, `settings-flow`): choose Alex's X1C on the Layout
  step, then the profile Warm on the Settings step.
- A filament that does not fit the printer, greyed in the Filament menu (`settings-notfit`).
- A profile holding a setting PenguinSlicer no longer has (`settings-lost`): profile Low fan.
- The Layout step's line of figures with the printer choice, opened, redrawn for a smaller
  printer, as plain text with one item, for the built-in default, after a slice, and after
  another user removed the target (`layout-menu`, `layout-menu-open`, `layout-redrawn`,
  `layout-one`, `layout-default`, `layout-sliced`, `layout-removed`). Arrange packs the parts
  so that they fit a 256 mm printer.

### The Send step

- The printer choice opened with every row: free, printing with whose print, nozzle not
  known (greyed), not connected, a filament that does not fit (greyed), For download
  (`send-menu`, `send-filament`).
- A printer printing another user's print, with the blue line naming a free printer; a print
  started on the printer's screen; waiting for a person (`send-printing`, `send-screen`,
  `send-waiting`).
- A free printer with the plate-clear line naming the printer connector (`send-free`), and
  with one printer (`send-one-free`).
- Not connected, with the four amber lines (`send-notconn`).
- Switching printer: the same printer type sends the same slice (`send-same`); another printer
  type where every instance fits, with Slice for (`send-slice-again`); where instances do not
  fit, with Lay out for and then the Layout step with Go back (`send-lay-out`, `send-laid-out`);
  a changed setting the other printer does not allow, with Change settings (`send-settings`).
- A refusal: sliced for another nozzle (`send-refusal`); no storage card (`send-storage`); the
  amber warning that a printer may not take commands (`send-signed`).
- A printer type for download chosen (`send-download`); no printer (`send-none`).
- After Send, the print card naming the printer (`send-card`); then Make it happen, "Sam Rivera
  removes the printer your print is on", for the card's ending.
- The chosen printer removed by another user (`send-target-removed`); the configuration changed
  after slicing (`send-config-changed`).

### The configuration area

Opened by the gear; Close configuration at the bottom of the list, Back to configuration at
the bottom of each section.

- The area and its list (`area`), an Onshape group with nothing changed (`area-empty`), a
  saved configuration that cannot be used (`area-unusable`).
- Printers: the list (`printers`), none yet (`printers-empty`), a printer connector offline
  (`printers-offline`), printers not supported and a lost printer type for download
  (`printers-unsupported`).
- Pairing a printer connector: the form, a wrong code, paired (`pair`, `pair-wrong`, `pair-done`).
- Adding a printer: the form, the check running then added, a believed model, two nozzles,
  model not known, access code rejected, printer connector offline, not finished in time
  (`add`, `add-checking`, `add-believed`, `add-two`, `add-unknown`, `add-rejected`,
  `add-offline`, `add-timeout`). The other outcomes are in Next Add printer.
- One printer that may be on two printer connectors (`dup`).
- Rename with a taken name, change the access code, change the IP address (`rename`,
  `change-code`, `change-ip`).
- Removing a printer, free or printing, and what the page shows after (`remove-printer`,
  `remove-printing`, `removed-printer`); removing a printer connector online and offline, and
  after (`remove-conn`, `remove-conn-offline`, `removed-conn`).
- Printer types for download: add and remove (`download-add`, `download-remove`).
- Filaments: the list, a filament's screen, leaving with an unsaved change, removing
  (`filaments`, `filament`, `filament-leave`, `filament-remove`).
- Add a filament: the search, typed, All printers, nothing matching (`search`, `search-typed`,
  `search-all`, `search-empty`). Search and the menus filter as you type.
- Profiles: the list, a profile's print settings for each printer type, one field for each
  nozzle flow, the temperature ceiling's refusal and the range note, a setting no longer
  there with Drop this setting, G-Flex PETG's Standard, removing (`profiles`, `profile`,
  `profile-flow`, `profile-ceiling`, `profile-lost`, `profile-gflex`, `profile-remove`).
- Uploaded files (`files`).
- History, Put back's question and its result, no changes yet (`history`,
  `history-putback`, `history-putback-done`, `history-empty`).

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
