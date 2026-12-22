# Build record: the unit `help-texts`

The writing unit of the eighteen help texts, from
[the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md), built Mon
2026-12-21 on `build/doc-help-texts`.

## What was built

The eighteen sources under `docs/user/help/`, each replacing its stub, and the rendered module
`wizard/src/help/screen-help-texts.js`. Front matter, titles and links are the stubs' as
`skeleton` settled them; no help id, screen key or link changed. The render did not change
`published.json`, `order.json` or `redirects.json`.

Word counts, by the renderer's rule (the body's blocks, split on spaces; the budget is 140):

| Help id | Title | Words |
|---|---|---|
| `step-parts` | The Parts step | 136 |
| `step-settings` | The Settings step | 136 |
| `step-layout` | The Layout step | 140 |
| `step-preview` | The Preview step | 139 |
| `step-send` | The Send step | 138 |
| `advanced-settings` | Advanced settings | 129 |
| `config-printers` | Printers | 129 |
| `config-printer` | A printer | 137 |
| `config-connector` | A printer connector | 131 |
| `config-pair` | Add a printer connector | 117 |
| `config-add-printer` | Add a printer | 139 |
| `config-add-download` | Add a printer type for download | 111 |
| `config-filament` | A filament | 126 |
| `config-add-filament` | Add a filament | 118 |
| `config-profile` | A profile | 131 |
| `config-add-profile` | Add a profile | 127 |
| `config-profile-advanced` | A profile's advanced settings | 123 |
| `config-history` | History | 131 |

## Choices settled

1. **Shape.** One sentence of what the screen is for, a bullet list of what to do there, then one
   paragraph of what people get stuck on, as the details propose. A term the screen does not
   explain (printer connector, instance, profile) gets one clause where it first appears.
2. **Bold only for names that are string literals of the wizard's sentence sources** (rule 3 of
   the documentation check). The step names, Next, Back, the Profile menu and the quick changes
   (Infill, Walls, Supports, Brim) are written in `index.html` only, so they are plain text here.
3. **One quoted sentence only**, "Something went wrong inside PenguinSlicer." (the service's
   words, `wizard/src/service-words.js`). Other product sentences are paraphrased, so no quote
   depends on a pattern built from pieces.
4. **The view tips** are named as such in `step-layout` and `step-preview`, placed by the
   question-mark button, which is written without quotes (a quoted "?" would be read as a
   sentence and fail rule 2).
5. **Known limits in a clause where the user meets them:** the H2S's 0.8 mm nozzle in
   `step-settings`; the P2S sliced for and not sent to in `step-send`, `config-printers`,
   `config-add-printer` and `config-add-download`; the H2D not offered in
   `config-add-download`; profiles an Onshape group made not yet tried on a real print in
   `config-profile` and `config-add-profile`; Download and Put back from a file not yet tried
   inside Onshape's panel in `config-history`.
6. **"Plate"** appears only as the printer's own plate ("the printer's plate"), in
   `step-layout` and `step-send`. No "beside", "near" or "next to" anywhere.

## Checked, and how

- `make -C docs/user render`, then `render-check`: every output current.
- `make -C docs/user test`: 61 passed.
- `make -C wizard test`: Node 2,320 passed; tools 413 passed (after `make -C wizard install` in
  this fresh worktree, with `PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`; nothing was
  downloaded for the browser).
- `contracts/scripts/check_user_words.py` and `check_no_old_name.py`: ok (they read every file
  under `wizard/src`, the module included).
- `contracts/scripts/check_docs.py` is not on this branch yet (`check` unit), so it was not run.
  In its place a scratch script compared every bold name with the string literals of
  `wizard/src/**/*-sentences.js`, `sentences.js` and `service-words.js`, and the quote with them,
  and read the bodies for the words never used, contractions and "group" alone: all clean.

## Could not confirm

- **Whether `check_docs.py` accepts every bold name**, once merged: my scan of literals is my own
  reading of rule 3. Names it relies on include **Read STL files in:**, **Print from**,
  **Nozzles for this printer**, **Its printers**, **Where to find these on the printer's
  screen**, **Search by name, brand or material** and **Moving this printer connector to another
  computer**.
- **A P2S can be added as a printer** (it is then listed with its reason in amber): read from the
  sentence `SLICING_ONLY` and the wizard's guide, not seen in a run.
- **Green lines** after Pair and after Add printer: the help texts say "a green line", as the
  configuration area shows a save's result; not seen in a run for these two tasks.
- **"Instances need more room between them when Supports is on"**: the figures (5 mm and 12 mm in
  the wizard's guide) come from the configuration, so the help text gives none.
- **What it is for as the profile's tooltip on the Settings step** (`config-add-profile`): from the
  wizard's guide ("A profile's purpose is its option's tooltip").
- **The 0.8 mm remedy**, "a profile with supports off", is the details' wording; that such a
  profile slices there is not proven.

## Found for other units

- The step names, Next, Back, Profile and the quick changes are not string literals of any
  sentence source (they live in `index.html`). If `check_docs.py` reads rule 3 as written, a page
  that bolds them fails; either the writing units write them plain, as here, or `check` adds
  `index.html`'s labels to the names it accepts.
- Onshape's sentences ("Click a part in Onshape.", Connect) are in `onshape/src/`, outside rule
  2's sentence sources, so a page cannot quote them as the rule stands.

## Not finished

Nothing of the unit's list. The documentation check's own run on these sources waits for `check`
to merge.

## The content reviews' fixes (Mon 2026-12-21)

Applied on `build/doc-fix-help-texts`, under
[the rulings](../reviews/content-review-rulings.md), from
[the cold reader's review](../reviews/cold-reader-review.md) and
[the voice and audience review](../reviews/voice-and-audience-review.md):

- **The reader opens every text:** "Here you …" in all 18, where 12 opened with "This step",
  "This task" or "This screen".
- **List items are actions only.** "Read …" items became a sentence after the list (From
  PenguinSlicer's catalog, What it changes) or were dropped (Its printers). Link labels are no
  longer the subject of a sentence ("The link **How to run it** gives the commands").
- **Niche cases take one clause:** the H2S's 0.8 mm nozzle is one sentence at the end of
  `step-settings`, which now leads with the greyed printer and the cleared changes. The P2S is a
  clause in `step-send`, `config-add-printer`, `config-printers` and `config-add-download`.
- **One name per thing:** "the printer's touchscreen" for the device, "its screen in
  PenguinSlicer" for the place; "build plate" for the printer's plate; "Onshape's right panel";
  "pairing code"; "a printer of another model or nozzle" in `step-send`; "every profile
  PenguinSlicer ships" in place of the unexplained "built-in profile"; `config-add-download`
  defines a printer type as the glossary does.
- **Untested items in plain words:** "Nobody has yet tried …", "Nobody has yet printed with a
  profile made here".
- **Smaller fixes:** "whichever is later" for the two hours (S21); "Watch the slicing card until
  the result appears"; `config-connector` says to start the printer connector if it is not
  running, not to restart it; Save again and Revert named on `config-filament` and
  `config-profile`; one sentence on choosing Layers in `config-profile`; "When it worked" replaced.

Checked: `make -C docs/user render` (help texts' module written), `check_docs.py` whole: ok;
`make -C docs/user test`: 80 passed; `make -C wizard test`: Node 2,356 and tools 472 passed.

| Help id | Words |
|---|---|
| `step-parts` | 130 |
| `step-settings` | 132 |
| `step-layout` | 140 |
| `step-preview` | 140 |
| `step-send` | 135 |
| `advanced-settings` | 135 |
| `config-printers` | 128 |
| `config-printer` | 136 |
| `config-connector` | 135 |
| `config-pair` | 120 |
| `config-add-printer` | 136 |
| `config-add-download` | 116 |
| `config-filament` | 134 |
| `config-add-filament` | 117 |
| `config-profile` | 134 |
| `config-add-profile` | 120 |
| `config-profile-advanced` | 124 |
| `config-history` | 137 |

Not confirmed: the Layers sentence ("Thin layers give the truest outlines and take longest.
Thick layers suit a quick check.") follows the voice review's summary of the built-in profiles
page, not a measurement.
