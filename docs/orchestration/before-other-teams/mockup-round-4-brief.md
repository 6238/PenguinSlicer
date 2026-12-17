# Brief: the fourth mockup: nozzles chosen in the wizard, profiles free of nozzles

You are changing a clickable HTML mockup. Nothing else: no spec, plan or product code
changes. Work in place in the worktree
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (branch
`feature/before-other-groups-specs`). Do not create another worktree. Commit your work on
that branch in a few commits; do not push.

## Read first

1. The owner's feedback on the third mockup: section 10 of
   [owner-feedback.md](owner-feedback.md), all of it, with the owner's answers at its end.
   That section is the reason for this work.
2. [What Orca does with presets and nozzles](orca-presets-and-nozzles-brief.md): its short
   answer. Use its real names and layer heights in the mockup's sample data.
3. The mockup as it is: [README](../../mockups/before-other-groups/README.md),
   `index.html`, `js/*.js`, `css/config.css`, and
   [the third round's report](mockup-round-3-report.md). The configuration area's
   navigation (the dark band, the one list of sections, the named back button, the line
   under an item's title, one form with one foot) was approved by the owner and **stays**;
   its six rules are in `docs/mockups/before-other-groups/navigation-concept-a.html`.

## The model the mockup now shows

- **A nozzle** is a size and a flow (standard or High Flow). Nothing else: no names.
  A printer has a short list of the nozzles the Onshape group has for it, and reports the
  one fitted now. The sizes and whether a printer type has High Flow come from Orca's
  catalog (0.2, 0.4, 0.6, 0.8 mm; the A1 has no High Flow).
- **A profile** belongs to a filament and is **not tied to a nozzle or a printer type**. It
  holds a name, what it is for, a quality in words (Draft, Standard, Fine) and its changes
  (for example "6 walls, 40% infill"). One profile serves every printer and nozzle.
- **At the Settings step the user chooses, in this order: the filament, the printer, the
  nozzle, the profile.** PenguinSlicer takes Orca's print settings for that printer type,
  nozzle size and quality (for example "0.30mm Standard @BBL H2S 0.6 nozzle") and applies
  the profile's changes. The page shows the Orca print settings it took, in one quiet line.
  Where a nozzle size has only one layer height in Orca (0.2, 0.6 and 0.8 mm on the H2S),
  the quality word changes nothing there, and the line says which was taken.

## What to change

### The wizard's steps

1. **Settings step.** Controls in order: **Filament**, **Printer**, **Nozzle**,
   **Profile**, then the way into advanced settings as today.
   - Printer: the Onshape group's supported printers by name (in the One printer setup it
     is a plain line, not a menu; in the No printer setup it is **Printer type**, for a
     download).
   - Nozzle: a menu of the chosen printer's nozzles, each as "0.6 mm High Flow", with the
     one the printer reports marked "on Shop H2S now". The fitted one is preselected. When
     the printer has not reported a nozzle, none is marked and the first is preselected. In
     the No printer setup the menu lists the printer type's sizes and flows from the catalog.
   - Profile: the chosen filament's profiles.
   - Under them one quiet line: the Orca print settings taken.
2. **Layout and Preview steps.** One line shows the chosen printer and nozzle ("Shop H2S ·
   0.6 mm High Flow nozzle"), in the place the Layout step's line of figures already names
   the printer. It does not link into configuration.
3. **Send step.**
   - The printer's line shows the nozzle chosen and the nozzle the printer reports.
   - **A different nozzle fitted:** Send is off, with one line: "Shop H2S has a 0.4 mm
     standard nozzle. Fit the 0.6 mm High Flow nozzle." Send turns on by itself when the
     printer reports the chosen nozzle (the yellow bar's "Make it happen" gets an entry for
     the printer reporting the chosen nozzle, so the owner can see it turn on). Beside the
     line, a second choice: **Slice for the 0.4 mm standard nozzle instead**, which goes back
     through slicing with the fitted nozzle chosen.
   - The printer choice at Send, where a setup has several printers, shows each printer's
     fitted nozzle, and a printer with another nozzle fitted says so in one short line.
   - Nozzle not known: keep a state for it, in the new model.
4. **Uploading a file outside Onshape** goes back to the built page's sticky checkbox on
   that one screen (see `docs/mockups/print-wizard` and the first mockup). There is no
   "Uploaded files" anywhere in configuration.

### The configuration area

5. **Sections:** Printers, the filaments in alphabetical order under "Filaments", Add a
   filament, and History. The label "Other" goes if History is alone under it; choose what
   reads best and say so.
6. **A filament's screen:** its profiles, then "This filament" with its name and the catalog
   filament it comes from. No colour. No place in a menu. Filaments are alphabetical
   everywhere they are listed, the wizard's Filament menu included.
7. **A profile's screen:** name, what it is for, quality (Draft, Standard, Fine), and
   **What it changes**: the list of its changes, with the button **Edit advanced settings**.
   No nozzle size, no flow, no "Kept nozzle", no print-settings menu tied to a printer. A
   quiet example line may show what the profile becomes on one of the Onshape group's
   printers and nozzles.
8. **Advanced settings of a profile.** "Edit advanced settings" opens a screen that takes
   over the configuration area's content, built on the wizard's own advanced settings
   screens (`adv`, `adv-filament` and the rest): the same settings, tabs and controls.
   - The dark band stays, with Close. The back button reads "‹ Structural" (the profile),
     the title is "Advanced settings", and the line under it "Profile **Structural** of
     **PETG**".
   - From 480 px the left side lists the groups of settings of advanced settings (its tabs
     and their groups) in place of the sections; below 480 px the same list is the menu in
     the band's second row. This is the one place the left list is not the sections; the
     back button is the way out of it.
   - It is part of the profile's form: Save and Revert at its foot act on the profile, and
     going back to the profile with changes not saved keeps them (the profile's own foot
     then shows "Changes not saved"). Values that differ from Orca's are marked as the
     wizard's advanced settings mark a changed value.
   - A value that Orca gives per flow (a filament temperature for standard and for High
     Flow) keeps the two-value form the earlier mockup had.
9. **A printer's screen.** When it opens, the page asks the printer's connector and shows
   three read-only-until-changed fields with their whole values: **Serial number**,
   **IP address**, **Access code**. Draw three states: asking ("Asking Shop…"), shown, and
   the printer connector not connected ("Shop is not connected, so these cannot be shown.").
   The access code is shown in full on this screen with no mask; the IP address and access
   code keep "Change" / "Do not change" as today. These three whole values appear on no
   other screen: everywhere else only the last four characters of the serial, and no IP
   address. Use invented values (a documentation-range address such as 192.0.2.41).
   - **Nozzles for this printer:** rows of size and flow only, the fitted one marked "On
     Shop H2S now", Add a nozzle as a new row with two menus, Remove. No names, no tags.
10. **A printer connector's screen** gets one quiet line with a link to the guide: "Moving
    this printer connector to another computer". The link goes to the guide page (which
    does not exist in the mockup; keep it a dead link like the other guide links). No new
    screen.
11. **History.** Each entry gains **Download**, which saves that entry's configuration as a
    file (in the mockup, show the line the page would show after it: "Saved
    penguinslicer-6238-2026-12-15.json to this computer."). At the top of History, **Put
    back from a file**: choosing a file shows what it holds and when it was saved, then the
    same question Put back asks, with **Put back** and **Cancel**; it is a new save and a
    new entry. Draw a file that is not a PenguinSlicer configuration as a refusal in one
    sentence. Put back stays as it is.
12. **Every dropdown:** a larger, wider arrow. The owner found them too small and too
    narrow. Make it one shared style and use it for every menu in the mockup, the wizard's
    included (the mockup's own style sheet, not `panel.css` or `wizard.css`).

### Sample data

- One printer setup: the Shop H2S with three nozzles: 0.6 mm High Flow (fitted), 0.6 mm
  standard, 0.4 mm standard. Filaments PA6-CF, PETG, TPU (alphabetical), two or three
  profiles each, "Structural" under both PETG and PA6-CF.
- Several printers setup: three printer types among the supported printers, each with two
  or three nozzles, so the owner can see one profile serving all of them.

## Words on the page

- "Onshape group", never bare "group". "Profile", "Print settings", "Printer type",
  "PenguinSlicer developers", "printer connector".
- Never "student", "mentor" or "team" in a sentence a user reads (the Onshape group's own
  name is fine). Never "plate" for the user's work in a new sentence. Never place the
  printer connector's computer by distance ("next to", "near", "by", "at" the printers):
  only by being on the same network as the printer.
- The page does not explain how Bambu Lab products work. Short sentences that sound like a
  person. Name the actor. Every value in a sentence must exist in that case.

## Checking your work

- Use `playwright-cli` against `http://127.0.0.1:6240/index.html` (a server already serves
  the folder; do not start or stop one). Open every changed screen and state in each setup
  it belongs to at 320, 480 and 640 px: no script error in the console,
  `document.documentElement.scrollWidth === clientWidth`, and look at a screenshot
  yourself. Click through by script in each setup: the wizard from Settings to Send with
  each nozzle case, the swap turning Send on, slicing for the fitted nozzle instead; in
  configuration every section, a profile into advanced settings and back with and without
  changes, a printer's three states, History's download and put back from a file. No dead
  control but the guide links; no configuration screen without the band and Close.
- Search the mockup's scripts for what must be gone and report the counts: "Kept nozzle",
  nozzle names and tags, "Uploaded files" in configuration, the filament's colour and
  place, a profile's nozzle fields.
- Replace the pictures in `screens/` of the screens this round changed
  (`<setup>-<screen>-<width>.png`, at 320 and 640 px); remove pictures of screens that no
  longer exist (`git rm` with literal paths).
- Update the README (controls, the list of screens and how to reach them).

## Rules for commands

- Edit files only with the Edit and Write tools. No file rewrites through an interpreter,
  `sed -i` or a heredoc.
- One plain command per call, with absolute paths. No `cd … && …` chains. No `rm` on a
  path built from a variable. No `eval`, no loops that build command or variable names.
- Do not use `pkill` by name. Touch nothing outside `docs/mockups/before-other-groups/`
  and `docs/orchestration/before-other-teams/`, and do not edit the two
  `navigation-concept*.html` pages. Reach nothing outside this container.

## Your report

Write `docs/orchestration/before-other-teams/mockup-round-4-report.md`: what changed, by
the twelve numbered items; each choice you made where this brief was silent, with the
reason in a sentence; each place the mockup now differs from a spec (spec file and
section); what you checked and saw; anything that does not work. Return a summary of at
most 200 words.
