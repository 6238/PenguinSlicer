# Brief: the third mockup, the configuration area rebuilt on concept A

You are changing a clickable HTML mockup. Nothing else: no spec, plan or product code
changes. Work in place in the worktree
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (branch
`feature/before-other-groups-specs`). Do not create another worktree. Commit your work on
that branch in a few commits; do not push.

## Read first

1. The owner's feedback on the second mockup: section 9 of
   [owner-feedback.md](owner-feedback.md), all of it. The owner approved the design drawn
   in item 2 ("Let's go with what you have designed here") and asked for the prototype to
   show it all together.
2. The approved design, as pictures with its six rules:
   `docs/mockups/before-other-groups/navigation-concept-a.html` (open it in the browser at
   `http://127.0.0.1:6240/navigation-concept-a.html` and read its source). **This page is
   the authority for the configuration area's navigation, anatomy, colours and sizes.**
   Where it is silent, apply its six rules. `navigation-concepts.html` beside it is the
   earlier comparison and is background only.
3. The mockup as it is: [README](../../mockups/before-other-groups/README.md),
   `index.html`, `js/*.js`, `css/config.css`, and
   [the second round's report](mockup-round-2-report.md).

## What to build

Rebuild the configuration area of the mockup (`index.html` and its scripts and
`css/config.css`) so that every configuration screen follows the approved design, in all
three setups (No printer, One printer, Several printers) and at 320, 480 and 640 px.

### The six rules (from the approved page)

1. One band says where the user is: dark blue (`#0b3a66`), directly under the title, the
   same on every configuration screen, with the caption "Configuration · 6238 (Popcorn
   Penguins)" and **Close** at its right end. Close only leaves, asking first when a form
   has changes not saved. Nothing else on any screen says "Configuration", and nothing that
   navigates sits at the foot of a screen.
2. Sections are the one list: **Printers**, then under a small label "Filaments" each
   filament the Onshape group offers and **Add a filament**, then under a small label
   "Other" **Uploaded files** and **History**. From 480 px the list stands down the left
   side. Below 480 px it is the menu behind the current section's name in the band's
   second row (one row, never pills, never wrapping).
3. The way back from an opened item or task is a bordered button that names where it goes
   ("‹ PETG", "‹ Printers"), before the title; the same button at every width (in the
   band's second row below 480 px, at the head of the right column from 480 px).
4. Every item's title is followed by a line saying what it is and what it belongs to:
   "Profile of **PETG**", "Printer on **Shop**", "Printer connector of **6238 (Popcorn
   Penguins)**", and the like. Two filaments may each have a profile of the same name; make
   one such pair exist in the One printer and Several printers setups ("Structural" under
   PETG and under PA6-CF).
5. Every item's screen is one form with one foot: **Save** and **Revert** on the left,
   **Remove this …** on the right. Save is grey until something changed; "Changes not
   saved" shows beside it when something has. The printer's and the printer connector's
   screens work this way too.
6. Nothing opens below an item. A nozzle is added in a new row of the printer's nozzle
   list; the access code and the IP address are changed in their own fields ("Change",
   "Do not change"); all are saved by the printer's Save. After a Save that changed the
   access code, the field's note reads "Saved. Shop is trying the new access code on Shop
   H2S." and then the result. Confirmations (remove) open in place on the item's screen.

### What follows from them

- **There is no "Filaments" section and no "Profiles" section.** A filament's section
  shows its profiles first (with **Add a profile**), then "This filament" with its few
  values and its own Save, Revert and "Remove this filament". A profile is an item one
  step below its filament. Everything the old Filaments and Profiles screens held must
  have a home in the new shape; say in your report where each went.
- **Add a filament** (the catalog search) and **Add a printer connector** (pairing) and
  **Add a printer** are tasks: each opens in its section as an item does, titled by the
  task's name, with the task's one button at its foot. The back button reads as for any
  item ("‹ Printers").
- **Uploaded files** goes back to exactly what the first mockup had for it (see git
  history of the mockup before commit `44b4ca3`, and the configuration spec's row for
  "Uploaded files"): the owner asked that it not change. Only its place in the new
  navigation is new.
- **History** keeps its content and look.
- The design target is fewer than 10 filaments, most often fewer than 5; the One printer
  setup has three (PETG, TPU, PA6-CF), the Several printers setup may have four or five.
- At 320 px the band is two rows on every configuration screen; from 480 px it is one row
  and never changes height.
- Leaving a form with changes not saved (by the back button, by another section, by Close)
  shows the amber question at the top of the form: "<item> has changes that are not
  saved." with **Save**, **Leave without saving**, **Keep editing**.
- The wizard's steps, the Send step, the printer-status icon and its details, the three
  setups and the yellow bar's controls stay as the second round left them, except where a
  link or name pointed at a screen that no longer exists.
- Remove everything of the second round's navigation that the rules replace: the light
  band, the breadcrumb line, the pills, "Close configuration", the "‹ Section" text links,
  item titles repeated under the header.

## Words on the page

- "Onshape group", never bare "group". "Profile", "Print settings", "Printer type",
  "PenguinSlicer developers", "printer connector".
- Never "student", "mentor" or "team" in a sentence a user reads (the Onshape group's own
  name is fine). Never "plate" for the user's work in a new sentence. Never place the
  printer connector's computer by distance ("next to", "near", "by", "at" the printers):
  only by being on the same network as the printer.
- The page does not explain how Bambu Lab products work. Short sentences that sound like a
  person. Name the actor. Every value in a sentence must exist in that case.
- Only the last four characters of a serial number ever appear; never an IP address on a
  screen (the IP address field shows no stored value: it is kept only by the printer
  connector).
- Reword the No printer setup's Send step sentence "No printer of this Onshape group can be
  sent to." to "This Onshape group has no printer yet."

## Checking your work

- Use `playwright-cli` against `http://127.0.0.1:6240/index.html` (a server already serves
  the folder; do not start or stop one). Open every configuration screen and state in each
  setup it belongs to at 320, 480 and 640 px: no script error in the console,
  `document.documentElement.scrollWidth === clientWidth`, the band's height as the rules
  say, and look at a screenshot yourself beside the approved page's picture of the same
  state. Click through by script: from the wizard into configuration, through every
  section, into an item and back, through each task, a change then each of the three ways
  of leaving, and Close; no dead control, no screen without the band and Close.
- Check each of the six rules as a list at the end and say in your report how you checked
  each.
- Replace the pictures in `screens/` of the screens this round changed, named
  `<setup>-<screen>-<width>.png`, at 320 and 640 px; remove pictures of screens that no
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

Write `docs/orchestration/before-other-teams/mockup-round-3-report.md`: what changed;
where each thing of the old Filaments and Profiles screens went; each choice you made where
the approved page and this brief were silent, with the reason in a sentence; each place the
mockup now differs from a spec (spec file and section); how each of the six rules was
checked and what you saw; anything that does not work. Return a summary of at most 200
words.
