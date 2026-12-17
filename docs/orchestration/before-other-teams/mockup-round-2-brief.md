# Brief: the second mockup, after the owner's first look

You are changing a clickable HTML mockup. Nothing else: no spec, plan or product code
changes. Work in place in the worktree
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (branch
`feature/before-other-groups-specs`). Do not create another worktree. Commit your work on
that branch in a few commits; do not push (the orchestrator pushes).

## Read first

1. The owner's feedback, section 8 of
   [owner-feedback.md](owner-feedback.md), with the agent's readings under it. That section
   is the reason for this work.
2. The mockup: [README](../../mockups/before-other-groups/README.md), `index.html`,
   `js/*.js`, `css/config.css` in `docs/mockups/before-other-groups/`, and
   [the first build report](mockup-build-report.md).
3. For words and what each screen holds, the specs in `docs/specs/2026-12-15-*-design.md`.
   Read only the parts you need. Where this brief differs from a spec, this brief wins for
   the mockup, and you list the difference in your report (the specs are changed later, on
   the owner's word).
4. The repository's `CLAUDE.md` rules on text a user reads.

## What the owner must be able to do when you finish

Open `http://127.0.0.1:6240/index.html` (a server already serves the mockup folder from this
worktree; do not start or stop one) and try each of the following.

### 1. Three setups, switched in the mockup's yellow bar, holding across every screen

Make one clear control, first in the bar, named "Setup", with these three, each reaching
every screen (the wizard's steps, the Send step, the printer-status icon, the whole
configuration area):

- **No printer**: the Onshape group has no printer connector and no printer. Show what the
  Send step, the printer-status icon and the configuration area's printers screen show, and
  how the person gets from there to adding a printer connector. The wizard still slices and
  the file can still be downloaded.
- **One printer**: one printer connector with one printer (the H2S). No printer choice
  where a choice of one is no choice. Even here the Onshape group has three filaments
  (PETG, TPU, PA6-CF) with two or three profiles each, so the profile choice and the
  profiles screen are shown at a real size.
- **Several printers**: the complex case the mockup already has (two printer connectors,
  several printers, one not supported, one connector offline, and so on).

The other controls in the bar (printers' states, make it happen, next save and the rest)
stay, and apply within the chosen setup where they make sense; hide or disable the ones
that make no sense in a setup. The setup is part of the address (`#setup=one&s=<screen>`)
so a link opens a screen in a setup.

### 2. The printer choice at the Send step

Remove the "Printers" link at the foot of the list. Nothing in the wizard's steps links
into configuration from a list of this kind.

### 3. The configuration area: one level of sections, always in view

The owner found "Back to configuration" confusing, because a section opened from the
configuration's first screen is two levels deep and the button goes back one. Redesign the
configuration area so that:

- Its sections (printers, profiles, print settings, history, and whatever the mockup has
  today) are siblings, always in view while the user is in configuration. There is no
  first screen that is only a menu of sections.
- At 320 px the sections are one compact row at the top of the configuration area (it may
  scroll sideways inside itself, or wrap; choose what reads best and say why). From 480 px
  up they are a list down the left side, with the section's content to the right. Design
  for 480 and 640 px first, then make 320 px work. The page itself never scrolls sideways
  at any width.
- One line always says where the user is, for example "Configuration, 6238 (Popcorn
  Penguins) › Profiles › G-Flex PETG".
- An opened item (one profile, one printer, one printer connector) is one step below its
  section. Its return button is named for where it goes ("‹ Profiles"), never "Back to
  configuration". Nothing goes deeper than section then item. Where the first mockup had a
  third level, bring it up into the item's screen or make it a part of that screen that
  opens in place.
- The configuration area looks different from the wizard at a glance, so nobody mistakes
  which they are in: for example a header band of its own with the Onshape group's name,
  and one way out, "Close configuration", in the same place on every configuration
  screen. Stay inside the wizard's look (light, PenguinCAM sizes, the built style sheets
  `panel.css` and `wizard.css` unchanged); add only to `config.css`.
- Unsaved changes: if leaving a section or item with changes not saved, the mockup shows
  what the page does (keep the first mockup's rule if it had one).
- The History screen keeps its content and look; the owner liked it.

### 4. A nozzle is not part of the printer

Today the mockup ties one nozzle to each printer. A nozzle is easy to swap: the owner's H2S
has three, a High Flow nozzle used mostly for PETG, another for TPU, and one kept only for
PA6-CF because that filament wears a nozzle. Change the mockup so that:

- A printer's screen in configuration lists **the nozzles kept for that printer**: size,
  flow (standard or High Flow), and an optional name the Onshape group gives ("PA6-CF
  only"). Nozzles can be added and removed there. The one fitted now is shown as the
  printer reports it (size and flow; a printer cannot tell two nozzles of the same size
  and flow apart, so the mockup does not claim to know which named nozzle is fitted when
  two match).
- A profile names the nozzle it is made for (size and flow), and may carry the name of a
  kept nozzle to use ("PA6-CF only").
- In the wizard the nozzle a print is made for follows the profile chosen, not the
  printer. At the Send step, when the printer reports a different nozzle from the one the
  print was made for, the page says so in one short sentence with what to do (change the
  nozzle on the printer, or go back and choose a profile for the fitted nozzle). When the
  sizes and flows match but the profile names a kept nozzle the printer cannot confirm,
  one short line reminds the user ("This profile is for the nozzle named PA6-CF only.").
- In the "One printer" setup the H2S has the three nozzles above, and the filaments'
  profiles are spread across them.
- "Nozzle not known" and the other nozzle states the first mockup had still exist where
  they make sense, under the new model.

### 5. Everything else stays

Screens not named above keep their content. Every screen in the README's list still opens
by its link, or the README says what replaced it.

## Words on the page

- "Onshape group", never bare "group". "Profile", "Print settings", "Printer type",
  "PenguinSlicer developers", "Close configuration", "printer connector".
- Never "student", "mentor" or "team" in a sentence a user reads (the Onshape group's own
  name "6238 (Popcorn Penguins)" is fine).
- Never "plate" for the user's work in a new sentence. Never place the printer connector's
  computer by distance ("next to the printers", "near"); what matters is that it reaches
  the printer on the same network.
- The page does not explain how Bambu Lab products work.
- Short sentences that sound like a person. Name the actor. Every value in a sentence must
  exist in that case.
- Only the last four characters of a serial number ever appear; never an IP address.
- Printers that are not supported appear only when adding a printer and in the
  configuration area, never in the wizard's steps.
- Run `python3 contracts/scripts/check_user_words.py` if it covers the mockup's files; if
  it does not, read your new sentences against the rules above yourself.

## Checking your work

- Use `playwright-cli` against `http://127.0.0.1:6240/index.html` to open every changed
  screen in each setup at 320, 480 and 640 px. For each: no script error in the console,
  `document.documentElement.scrollWidth === clientWidth`, and look at a screenshot yourself.
  Click through the configuration area by hand (by script) from the wizard and back in
  each setup; no dead button, no screen without a way out.
- The pictures in `screens/` from the first mockup are now stale. Delete that folder with
  `git rm -r -q docs/mockups/before-other-groups/screens` and make new pictures only of
  the screens this round changed or added, named `<setup>-<screen>-<width>.png`, at 320
  and 640 px.
- Update the README (controls, the list of screens and how to reach them) so it matches.

## Rules for commands

- Edit files only with the Edit and Write tools. No file rewrites through an interpreter,
  `sed -i` or a heredoc.
- One plain command per call, with absolute paths. No `cd … && …` chains. No `rm` on a
  path built from a variable. No `eval`, no loops that build command or variable names.
- Do not use `pkill` by name. Do not touch anything outside
  `docs/mockups/before-other-groups/` and `docs/orchestration/before-other-teams/`.
- Reach nothing outside this container.

## Your report

Write `docs/orchestration/before-other-teams/mockup-round-2-report.md`: what changed, by
the five headings above; each choice you made where this brief and the specs were silent,
with the reason in a sentence; each place the mockup now differs from a spec (spec file and
section), as the list of what the specs would need if the owner approves; what you checked
and what you saw; anything that does not work. Return a summary of at most 200 words.
