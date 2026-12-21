# Build record: the unit `howto`

A unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md), built
Mon 2026-12-21 on `build/doc-howto`. It wrote the seven how-to pages, the contents page and the
missing-page page, rendered them, and removed `docs/guides/printer-connector.md`.

## What was built

| Page | Words | What it covers |
|---|---|---|
| `index` | 662 | What PenguinSlicer is and who the pages are for; six product terms defined with glossary links (the reference titles use them); the seven how-to pages with one line each; the reference pages in their five groups, one line each |
| `getting-started` | 1,218 | The five steps in a sentence each; Onshape's right panel and a Chrome tab; browsers (Chrome, Edge works, Safari refused, Firefox untested); work kept in the browser; signing in in a tab and by Connect; the Onshape group and what it shares; the header (help icon, printer-status icon, printer details, Config line and gear, step tabs, summary, Back and Next); the help icon, the view tips and these pages; skip to page 3 if a printer is set up |
| `set-up-a-printer` | 2,224 | Why a printer connector exists; what you need (models and their standing in prose, the P2S for download, the H2D not offered, a computer on the same network, the three values, the pairing code's 15 minutes); LAN Only Mode and Developer Mode, what they change, the H2S steps; installing uv, downloading and running `connector.py`, the pairing code line; Add a printer connector with its success and wrong-code answers; Add a printer with its success line and the three commonest refusals; the nozzles list and the H2S's 0.8 mm limit; what the finished setup looks like |
| `print-parts` | 1,943 | The worked example through Parts (clicks, STL and units, quantities, instances, limits), Settings (Filament, Printer, Nozzle, Profile, quick changes, advanced settings, the 0.8 mm limit), Layout (best lie on arrival, moving, laying on a face, Arrange, Auto-orient, the rules in one paragraph, view tips), Preview (slicing card, result, layer preview, the sliced file's two hours, failures in one line), Send (printer, Print from, the plate-clear line, Send, Download, the nozzle check), and what is kept if the tab closes |
| `watch-a-print` | 1,681 | The print card's stages and figures, waiting for a person, Cancel sending; the printer-status icon's words and the printer details while printing; Stop print and what follows; the ending's badge, the 12 hours, seen, the card of the last print and the last-print note, the time forms; coming back in the same and another browser; the sliced file kept two hours after a print; a print gone quiet and Stop following |
| `run-the-printer-connector` | 3,253 | The old guide `docs/guides/printer-connector.md` rewritten in task order with every redirect anchor kept: where it is, check, start, restart (and the Mac's Local Network), after the update, bringing it up to date, after the computer restarts, a computer that starts it by itself, moving it, commands that fail, its log. Links to GitHub's pairing page replaced by links to page 2 |
| `filaments-and-profiles` | 1,608 | A filament against a profile; the built-in default; Add a filament (search, menus, ticks, the "… 2" name, 20 at most); Add a profile (Name, What it is for, Start from) and a profile's screen (Layers, What it changes); a profile's advanced settings with a value per flow; Save as profile; what other users see after a save; putting back an earlier save from the History, Download and Put back from a file believed only inside Onshape's panel |
| `when-something-goes-wrong` | 2,400 | Message colours, Details, notifications, the line under the tabs with its 20 seconds and 5 minutes and why, the two kinds of failure and what to tell PenguinSlicer developers, slice failures and their buttons; the troubleshooting path for the printer connector in eight checks, each ending with what is seen when it worked; a print that fails at the printer; another user's change to the configuration; work kept across a reload |
| `not-found` | 17 | Unchanged from the stub: the details' sentence and a link to the contents |

Pictures used, all by their names in `pictures.json`: `parts-empty`, `header`, `printers-empty`,
`pair-task`, `add-printer-task`, `printer-screen`, `printers-rows`, `parts-rows`,
`settings-step`, `layout-step`, `preview-result`, `send-printer-choice`, `print-card-printing`,
`printer-details-printing`, `last-ending-note`, `add-filament-search`, `filament-section`,
`profile-screen`, `profile-advanced`, `save-as-profile`, `history-entries`,
`panel-line-retrying`, `preview-failure`, `printer-not-connected`, `configuration-changed`.
Every stub anchor of the unit's pages is kept; `published.json`, `order.json` and
`redirects.json` are unchanged by the render.

## Choices settled

1. **Bold only for strings the check can find.** The details' rule 3 holds a bold name to a
   string literal of the wizard's sentence sources. The step names (in `wizard/src/panel/steps.js`),
   Back and Next, the Profile menu, the quick changes Supports and Brim, the Connect button and
   the help icon's tooltip are not literals of those files, so they are written plain. Every
   bold name on these pages was looked up as a literal by hand.
2. **The printer connector's screen lines are in code blocks and code spans, never in double
   quotes.** They live in `delivery/connector/connector.py`, `__main__.py` and `run_loop.py`,
   which rule 2 does not list as sentence sources (it names `telling.py` and
   `connection_check.py`). The old guide quoted them; as code they are shown exactly and the
   check is not asked to find them.
3. **No quotes of Onshape's sentences** ("Click a part in Onshape.", "Arriving from Onshape…"):
   `onshape/src/open/open-sentences.js` is not a sentence source of rule 2, so the pages say
   them in their own words.
4. **No quote of a sentence the code builds from pieces or with fewer than three literal words**
   ("Asking Shop…", "Adding…", the plate-clear line, the ending's sentence, the Stop print and Put
   back questions with nested templates, "about 1 h 40 min"): described instead, as rule 2 asks.
5. **"Onshape group" is never split across a line break**, in case the word rule reads line by
   line.
6. **The contents page defines six terms with glossary links** before its list, since its link
   labels (the reference pages' titles) use enforced terms and rule 7 may read that page too.
7. **Getting started does not link page 3:** rule 8 forbids a link to a later how-to page, so it
   names "page 3, Print parts from Onshape" in words.
8. **The worked example** prints two brackets and a pulley, to match `parts-rows` (two parts, one
   with quantity 2); the details say "two brackets".
9. **`configuration-changed`** is shown on `when-something-goes-wrong` only, as `pictures.json`
   lists it, though `filaments-and-profiles` describes the same line.

## Facts not confirmed in the code, and how they are worded

- **How an Onshape group gets PenguinSlicer's icon into Onshape** (an app subscription or
  otherwise) is not in the code or the guides for users. Worded: "Whether the icon is in Onshape
  depends on PenguinSlicer having been added to your Onshape account", with the Chrome tab as the
  way round.
- **Signing in in a tab** is described as Onshape's trip and back, without naming a button,
  since the first visit's exact screen was not traced in the code.
- **The help icon and help overlay** are not built on this branch (unit `help`). Getting started
  describes them from the design: a question mark in a circle, about one screenful, its last line
  Read more opening a new tab, closed by ×, Escape or a click beside it. No sentence of theirs is
  quoted.
- **The ending's time forms:** the details say "at", "between" and "by"; the code
  (`printer-sentences.js`) writes "before" for a bound. The page uses "before".
- **What the printer does after a stop from the page** (idle or its failed state) is not yet
  seen, as the printer delivery guide says. Worded: the printer "ends the print as it does when
  stopped from its own screen".
- **The printer connector's search for a moved printer**, "a few minutes after losing it and then
  every half hour", is carried over from the old pairing guide and not checked in the
  connector's code.
- **Adding a printer from the Printers section** has been tried only against a simulated
  printer; the page says so where the reader adds one. The cases of a printer that cannot be
  connected to, a print that fails by itself, a stop while preparing or waiting, the ending's
  time forms, profiles an Onshape group made, the X1, P1 and A1 families and Download and Put
  back from a file inside Onshape's panel are each stated as unproven where the reader meets
  them.

## Found in the spec or the plan

- **The check's sentence sources leave out strings the how-to pages need:** `panel/steps.js`
  (the step names, for bold), `onshape/src/open/open-sentences.js` (Connect and the Parts step's
  prompt) and the printer connector's screen lines outside `telling.py`. The `check` unit may
  want to add them; until then these pages work round them as above.
- **Rule 2 and code:** `set-up-a-printer` and `run-the-printer-connector` hold double quotes
  inside code blocks and code spans (the PowerShell line for uv, `cd "C:\Users\Sam\Printer
  Connector"`, `uv run "connector (1).py" status`). Rule 1 says code is not read; rule 2 should
  skip code too.
- **Merge order:** removing `docs/guides/printer-connector.md` makes `front/tests/test_guides.py`
  fail on this branch alone; the plan's order (`serving` before `howto`) covers it. The front
  suite was not run here.
- `docs/guides/printer-connector.md` is still linked from `contracts/wizard-front-server.md`,
  `delivery/README.md`, `docs/architecture.md`, `docs/before-other-groups-overview.md`,
  `front/README-details.md` and `wizard/README.md`; those belong to `documents`.

## Pictures wished for

None is required. Two would help a newcomer: the help overlay open over a step (for Getting
started), and the Send step's plate-clear line with Send (for Print parts). Neither is in
`pictures.json`, so neither was added.

## Tests and suites

No test added (a writing unit). Run on the branch: `make -C docs/user test` (61 passed),
`make -C docs/user render-check` (every output is current), `check_no_old_name.py` and
`check_user_words.py` (ok). `check_docs.py` is not on this branch yet; a rough check of bold
names, quotes, words and first uses, written for the purpose in a scratch folder and since
removed, found nothing but strings its own JavaScript reading missed, each confirmed by hand.

## Not finished

Nothing of the unit's list. `check_docs.py --only` is still to run once `check` merges.
