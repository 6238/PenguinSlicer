# The mockup of the new screens: build report

Built Wed 2026-12-16. The mockup is
[docs/mockups/before-other-groups](../../mockups/before-other-groups/index.html); how to open it,
its scenarios and every screen with how to reach it are in
[its README](../../mockups/before-other-groups/README.md).

## What was built

- **A copy of the print wizard mockup.** `docs/mockups/print-wizard/` was copied whole to
  `docs/mockups/before-other-groups/` and is unchanged. Of the copy, the panel's style sheet
  `css/panel.css` and the stand-in Onshape tab's `css/frame.css` stay; the built wizard's
  `wizard/src/css/wizard.css` was added unchanged, so the panel looks as the wizard does today.
  The copy's 3D scripts, three.js and `DECISIONS.md` were removed, since none of the new
  screens needs a 3D view and the old decisions belong to the old mockup. New files:
  `index.html`, `css/config.css` (only what the new screens need, from the panel's nearest
  pieces), and five classic scripts: `js/data.js` (the invented data), `js/core.js` (names,
  state, scenarios, the configuration as the built-in default with the Onshape group's changes
  over it), `js/wizard.js` (the header with the gear, the icon and the printer details, the
  five steps in their simplest form, the printer choice, advanced settings with the Filament
  tab and Save as profile), `js/config.js` (the configuration area, the one save and its
  outcomes, the history and Put back) and `js/frame.js` (the mockup bar, the widths, the index
  of screens).
- **The main panel.** The gear after the Onshape group's name on every step; the
  printer-status icon for one printer and for several with each of its four rules and the
  badge; the printer details as a list with a row that opens the printer's details as built.
  The Parts, Settings, Layout and Preview steps are faked in their simplest form (fixed
  parts, the plate drawn from above as an SVG, a short progress bar for the slice); the
  Settings step shows the catalog's and the profiles' grey lines and the Filament menu's
  greyed filaments. The Layout step's line of figures carries the printer choice. The Send
  step has every row of the states table and every line of its order, switching printers in
  all three ways of the table of changes with the way back, the plate-clear line naming the
  printer connector, Send and the print card with its endings when the printer is removed.
- **The configuration area.** Header, muted line, the five sections, Close configuration and
  Back to configuration, confirmations in place of buttons, the question before leaving
  an unsaved change. Printers: the printer connectors and printers, pairing, adding with the
  check running and every outcome of the spec and the details, believed models, printers not
  supported, the warning of one printer on two printer connectors, rename, change the access
  code and the IP address, removing a printer and a printer connector online and offline,
  printer types for download. Filaments with Add a filament's search, filters and counts.
  Profiles with print settings per printer type, per-flow fields, the ceiling's refusal, the
  range note and Drop this setting. Uploaded files. History with PenguinSlicer's entries,
  printers' entries and Put back. Every save goes through one function with the outcomes the
  bar's "Next save" chooses: through, another user saved first (three cases), refused by the
  slice service's check, the slice service not reachable.
- **State that changes.** Adding, renaming and removing change every list and the printer
  choice for the visit; search filters as typed; switching printer changes the Send step;
  Put back restores the configuration as it was after that save.
- **The mockup bar** (marked as not part of PenguinSlicer, above the panel): starting
  scenarios, the width (320, 480, 640 px in the stand-in Onshape tab, 800 px in a browser tab,
  the old mockup's widths), printers' states, events, the outcome of the next save, addition
  and pairing, and an index of 111 screens and states, each a link (`index.html#s=<screen>`).

## Choices where the specs were silent or disagreed

Each names the spec (S several printers, E editing an Onshape group's configuration, C the
wider profile catalog, G Onshape group profiles, O other Bambu Lab models) and its section.

### Look

1. **The gear's weight** (E "The configuration button", left to this round): a 13 px glyph in
   the muted grey at 70 % opacity, in a 20 px button with no edge until hovered, directly after
   the name. The name is cut with "…" before it; the gear never is.
2. **The printer choice and the Filament menu are drawn as menus of rows** (S "The printer
   choice at the Send step", C "On the main screen"): a box like the panel's menus that opens
   a list where each row has its name, its state in colour, and a greyed row its line under
   it. A browser's own menu cannot grey a row with a line under it.
3. **The printer details' title** reads "Printer" for one and "Printers" for several (S "The
   printer-status icon" gives none). A free printer's row line reads "Printer connector: Shop"
   (S gives lines only for a busy and an offline printer).
4. **"None free" in blue** (S rule 3): the icon's printing blue without the pulse.
5. **A confirmation** (E "The configuration area") is a small box in the confirmation's look
   in place of the item's buttons; the question before leaving takes the foot's place.
6. **The Layout step's line of figures** stands under the view, where the built wizard's
   figures line stands; with two or more items its name is a small menu (S "Which printer a
   plate starts on").
7. **Advanced settings' two tabs** (G "Advanced settings") are a plain tab strip under the
   header, the line "Based on …" under it, the rail or accordion as built.
8. **Add a filament's Add and Cancel** (C "In the configuration area") sit in a bar that stays
   at the bottom of the list while it scrolls; the foot keeps Back to configuration.
9. **A profile's screen saves one change at a time** (G "The Profiles section") with one Save
   under each line that can change: the name, what it is for, each per-flow setting, each
   printer type's print settings.

### Words the specs do not quote

10. History lines for changes no spec quotes, in the quoted lines' pattern: "Paired the printer
    connector Shop.", "Renamed the printer Garage H2S to Big H2S.", "Renamed the printer
    connector …", "Removed the printer Garage H2S from the printer connector Shop.", for a
    printer connector's removal "Removed the printer connector Alex's house." with one line per
    printer, "Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under For download.", "Removed
    … from For download.", "Renamed the filament PLA to White PLA.", "Changed the colour of
    PLA.", "Moved PLA to 2nd in the Filament menu.", "Removed the filament Red PLA.", "Changed
    what Low fan of PETG is for.", "Removed the profile Low fan of PETG.", and for Save as
    profile "Added the profile Warm of PETG." (G's line for the copy command). Each green
    message after a change on the printers' screen uses the history's words, as E's saves do.
11. **A save refused by the slice service's check** (E "Saving", G "When things fail" say only
    "with its sentence"): "Layer height 0.42 mm is more than Alex's X1C prints, at most 0.28
    mm." (S's sentence for a setting another printer does not allow) and "Change the value,
    then save again."
12. **Sliced for another nozzle** (C "Which printer profile a printer selects" says only that
    it is refused, as today): "These parts were sliced for a Bambu Lab H2S with a 0.6 mm High
    Flow nozzle, and Garage H2S now has a 0.4 mm standard nozzle. Slice them again for Garage
    H2S, then send.", in O's model sentence's pattern, with **Slice for Garage H2S** (S details).
13. **A saved setting no longer there**, on the profile's screen (G "The Profiles section"):
    "Pressure advance model 0.02 (filament): a setting PenguinSlicer no longer has." with
    **Drop this setting** beside it.
14. **A profile that changes nothing** reads "Nothing." under What it changes.
15. **Several filaments added in one save**: the green message lists one history line each.
16. **A new printer connector's system** after pairing reads "A Linux computer".
17. **A printer whose printer connector is online but cannot reach it** opens its four amber
    lines with the built case sentence "PenguinSlicer cannot connect to the printer." (S "A
    printer that is not connected" quotes the offline case only).

### Behaviour

18. **A printer type for download chosen at the Send step** (S: "Send off and Download on"):
    the footer's button becomes the built "Download the sliced file".
19. **One printer whose nozzle is not known** shows the printer's own state word on the icon
    (S: unchanged for one printer; "Nozzle not known" counts as not free only among several).
20. **The filament screen's Save** saves the name, colour and place together when several were
    changed, as one save with one line each (E "The Filaments section", "One change, one
    save").
21. **A printer added from the mockup** takes its model from the bar's "which reports" menu,
    not from the serial number; the addition's fields reopen with what was typed after a
    failure (S "Adding a printer").

### Where two statements disagreed

22. **The IP address after a change** (S "The printers' screen" says a change shows "the
    results a change shows in the printer details as built", whose success line names the
    address; S "What is kept where" says the page shows an IP address never otherwise, and the
    brief says never after it is typed). Both are S's; the mockup follows "What is kept where":
    "The printer is connected at the new IP address."
23. **The examples of Shop H2S's nozzle disagree** (S's printer details heading and Layout
    example give it a 0.6 mm High Flow nozzle, C's and G's fallback examples a 0.4 mm standard
    one). Shop H2S and Garage H2S both have the 0.6 mm High Flow nozzle, so the same sliced
    file goes to either; the fallback line and the per-flow line are shown on Alex's X1C
    (0.4 mm standard), with the specs' words and that printer's name.
24. **The rulings** ([rulings-after-review.md](rulings-after-review.md)) give each screen one
    owner; no screen's words disagreed between owners beyond the two above.

## What was not built, and why

- **The area closing when the Onshape group changes** (E "The configuration area"): the
  mockup has one Onshape group and no document to follow.
- **"None of this Onshape group's filaments fits Shop H2S."** (C "On the main screen"): no
  scenario leaves every filament unfit; it would need a scenario of its own.
- **A chosen process profile no longer offered or lost** on a profile's screen (C "Lost and
  no longer offered"): the lost filament, the lost printer type and the no-longer-offered
  printer type for download are drawn; the process profile's two lines are not.
- **The moment the one printer connector release ships** (S): a printer connector needing a
  restart, and "Reload the page to choose a printer." No screen was asked for.
- **The panel's own tooltips** (the built wizard's 150 ms tooltip): the mockup uses the
  browser's.
- **The Send step's "Print from"** (the filament source, as built): not part of the new
  screens, left out to keep the step short.
- **A failed slice for another printer with Go back** (S details): the mockup's slice never
  fails.

## The checks

Run on Wed 2026-12-16 against `python3 -m http.server 6241 --bind 127.0.0.1` serving the
folder, in Chromium driven by `playwright-cli`; the server was stopped after.

- **Every screen at both widths:** each of the 111 links of the index opened from a fresh page
  at 320 px (stand-in Onshape tab) and at 800 px (browser tab): no console error, no page
  error, no request to any host but the local server, and no element of the panel past its
  edges and no sideways scroll in the panel's body, the area's body, advanced settings, the
  header or the footer. The first run found the Send step's printer menu 30 px past the
  panel at 320 px; anchored to the right, the second run found nothing.
- **Clicks that change state** (a script of 15 checks, all passing): the gear opens the area
  and Close configuration leaves it; a rename reaches the printers' screen and the printer
  details; a removal drops the printer from the list and the icon recounts ("3 of 4 free");
  an addition appears after the check; the search filters as typed ("38 filaments fit your
  printers. 3 shown.") and Add lists the new filament; switching printer at the Send step
  changes its lines and the Send button's name, and Send shows the print card naming the
  printer; Save as profile saves and says so; Put back writes its entry; the Layout step's
  menu redraws the plate for a smaller printer and counts the instances that do not fit.
- **Pictures:** 90 pictures of 45 main screens at both widths are in
  `docs/mockups/before-other-groups/screens/` (`<screen>-narrow.png`, `<screen>-wide.png`). Looking at
  them found and fixed: the chosen printer's name cut to "S." by its state in the menu's box
  (now the state is cut instead), a printer whose nozzle is not known drawn green in the
  printer details, the Layout step's plate too tall in the wide tab to show the line of
  figures, a profile that changes only per-flow settings reading "Nothing.", and a jump that
  set the width after opening a screen and so redrew it without its message.
- **Words:** the folder's scripts, page and README searched for "next to", "beside", "near",
  "nearby", "student", "mentor", "team", "this group", "your group", "the group", bare
  "group", contractions and "plate". None in a sentence this work adds. "Plate" remains only
  in built sentences that keep their words (the plate-clear line, "Your sliced plate is kept
  until …", "The plate now uses PLA · Standard.", "Sliced file cannot be sent directly to
  printer.", the Layout step's "… do not fit on the plate." and "✓ All 16 instances fit the
  plate.") and in code names. The mockup's own note under the Layout view was reworded
  ("Seen from above, …"). The two style sheets taken over unchanged keep comments with
  "beside" about the layout of controls, never the printer connector's computer; they are
  left byte-identical to the built wizard's.
