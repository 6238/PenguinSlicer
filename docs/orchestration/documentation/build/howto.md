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

## The content reviews' fixes (Mon 2026-12-21, branch `build/doc-fix-howto`)

Applied under [the rulings](../reviews/content-review-rulings.md) to the seven how-to pages and
the contents page, rendered; `check_docs.py` prints ok and `make -C docs/user test` passes (80).
Each blocking and must-fix finding that falls in these pages, and what was done:

| Finding | What was done |
|---|---|
| Cold B1, "Tell PenguinSlicer developers" with no way to do it | New section "Reporting a problem" (`#reporting-a-problem`) on When something goes wrong: what to send (what you were doing, the time, the exact message, the printer's name), to whoever gave you access. "Two kinds of failure" and the loop-guard paragraph link it. Page 5's "whoever looks after PenguinSlicer" became PenguinSlicer developers |
| Cold B2, "loses nothing" without its condition | Getting started, Print parts and When something goes wrong each give the two limits from the code: work unused 12 hours is dropped unless an open tab shows it (`PLATE_UNUSED_H`), and a different person signing in on that browser clears it |
| Cold B3, "the printer's screen" in two senses | The device is "the printer's touchscreen" throughout; the place in PenguinSlicer is "the printer's screen in the configuration area", then "its screen in PenguinSlicer". The quoted "Add its other nozzles on its screen." and "Stop it on the printer's screen." are each followed by a clause saying which is meant |
| Cold B4, printer type defined two ways, no route for the P2S | One meaning, the glossary's: a model with a nozzle size and flow. Set up a printer ends with the exact steps for a P2S (Printers, For download, Add a printer type for download, Model, Nozzle, Flow, Add). Print parts no longer defines it as download-only, and the Send step's "another type" became "another model, or one without the nozzle you sliced for" |
| Cold B5, the connection check's login sentence sends the reader to `pair` | Read the code: `cmd_pair` asks nothing; the access code is changed only in the Printers section (Change). Page 5 says so under the check, and page 7's step 5 says it is the only place. The product sentence itself is wrong (`connection_check.py`, the `login`/`access_code` text); reported below, not changed |
| Voice M1, robotics framing | Not in these pages |
| Voice M2, definitions written for a rule | The contents page's paragraph of six definitions removed; it now says the how-to pages explain terms as they need them and names the glossary. Bracketed definitions in these pages rewritten as clauses |
| Voice M3, "believed", "standing", "span", "bound", "simulated printer" | Every caveat kept, reworded as what was and was not tried ("nobody has yet …"). The ending's time forms reduced to the range example with a link to `printer-status#the-badge` |
| Voice M4, sentences with several subordinate ideas | print-parts (printer type, nozzle size and flow) and filaments-and-profiles (the catalog, Layers) rewritten as short sentences |

Should-fix and minor findings applied: the example's names (Shop is said to be the printer
connector; the two pictures with a second printer are explained), panel as one thing (Onshape's
right panel named so), no "wizard" (the contents' heading is "The five steps"), "plate" never the
user's work (quoted messages followed by a clause), instance no longer used in Onshape's sense,
the cards named (slicing card, the card listing what will be printed, print card, last-print
card), who sees the print card, "named after the stage", the badge (detail moved to the
reference), "code" always qualified and the start line's code and build time explained (the
sample now has the "built …" form `code_words` writes), the Mac's Local Network permission on
page 2, "printed on" against "not yet tried", Layers explained before use with how to choose,
Save as profile's example renamed Heavy (Strong was made twice), the repeated "what other users
see" on page 7 cut to a link, the gap with nothing under it, "whichever is later" for the sliced
file, a personal Onshape account (an Onshape group of one, from `front/README.md`), "The first
send" renamed "When the setup is done", the Download menu (it changes the button, does not act),
the view tips' places, the panel line named once and kept apart from the summary, the
"1 minute"/"2 minutes" figure (1 minute for the printer connector's cases, 2 for the printer's,
`outage-model.js`), nine against ten Not connected texts (ten), message colours on the Send step
(blue for a fact), "When it worked" replaced, section names as links on page 5, no "This page…"
openers or empty closers, the built-in PETG profiles' missing test print said once in Print
parts with the profile choice's cost, "good first print" and "in minutes" dropped, the stop-loop
message explained, Linux's terminal, the nozzle check before Download, the icon during Starting,
"simply" and the turned phrases.

Declined:
- **Voice N2, imperative headings on page 5.** "Bringing the printer connector up to date",
  "Moving the printer connector to another computer" and "After the computer restarts" are
  published anchors (`published.json`, `redirects.json`); renaming them needs redirect rows in
  files this unit does not own.
- **Cold S10 (who may Stop following)**, S13 (the printer connector's screen), S22, S23, S25 to
  S28, S30's reference side, S32 to S35 where they fall on reference pages or help texts: other
  writers' pages. These pages agree with the code on each.

For other writers and the orchestrator:
- **Product defect:** `delivery/connector/penguin_delivery_connector/connection_check.py`'s
  sentence for a refused access code tells the reader to type it again when running `pair`,
  which asks nothing. The reference pages quoting it (`printer-connector`, `errors`) should say
  where the access code is really changed, as page 5 does; the sentence itself needs a code
  change.
- The badge link targets `printer-status#the-badge`; that heading must stay.
