# User documentation: the build plan

This plan builds [the user documentation's design](../specs/2026-12-21-documentation-design.md)
with [its details](../specs/2026-12-21-documentation-design-details.md), written on Mon
2026-12-21. Its [adversarial review](../orchestration/documentation/reviews/spec-review.md) is
folded in. The owner gave no gate: the build runs once this plan is written. The spec and its
details hold every page, help text, picture, rule and figure. This plan does five things:
- cuts the work into units;
- says which unit owns each shared file;
- maps each guarantee to its test and command;
- names the reviews;
- says how the work ships.

Every unit agent reads [the unit brief](2026-12-21-documentation-unit-brief.md).

## Terms of this plan

The spec's terms hold, among them: documentation site, documentation page, how-to page,
reference page, documentation source, help icon, help overlay, help text, help id, view tips,
picture, pictures command, renderer, documentation check. In addition:

- The **integration branch** is `feature/docs-site`, in the worktree
  `/repos/popcornpenguins/penguin-slicer/.worktrees/docs-site`. Units branch from it, and the
  orchestrator merges each unit back into it.
- A **unit** is the work one agent can hold. Two units are separate when each can be done
  without the other's result.
- **ROOT** is a unit's own worktree, `/repos/popcornpenguins/penguin-slicer/.worktrees/doc-<unit>`,
  on the branch `build/doc-<unit>`.
- The **browser slot** is the one Chromium run allowed at a time across the build: a browser
  suite, the pictures command or the joined suite.
- A **stub** is a placeholder the skeleton unit lands so that the parallel units can build and
  test against the agreed shapes before the real content exists: a page source holding its
  title and its required headings, a help text holding its front matter and link, a grey
  picture of the listed size.

## Units

| Unit | Delivers | Runs |
|---|---|---|
| `skeleton` | What passes between units: the `docs/user/` project, the renderer, the sources' format, every page id and help id as stubs, the picture names, the shapes the contracts gain | First, alone |
| `serving` | The front server's `/docs` routes, the redirects, the help lines' limit, the per-process read, the export, the deploy check's docs step | Parallel |
| `help` | The help icon and help overlay in the wizard, the help lines' budget and family, `docs-links.js` and every link moved to it | Parallel |
| `pictures` | The pictures command, its scene, the check of each picture's text, and the first set of real pictures | Parallel |
| `check` | `contracts/scripts/check_docs.py`, its fixture tree and `--self-test` | Parallel |
| `howto` | The seven how-to pages, the contents page and the missing-page page | Parallel |
| `ref-steps` | Eight reference pages: signing in, the five steps, advanced settings, the printer-status icon | Parallel |
| `ref-more` | Nine reference pages: the configuration area, printers section, filaments section, printer connector, printer models, built-in profiles, errors, limits, glossary | Parallel |
| `help-texts` | The eighteen help texts | Parallel |
| `join` | The pictures retaken over the whole, every page rendered again, the full check turned on in the suite, the joined test, every suite on the merged branch | After every parallel unit |
| `documents` | The documents that ship with the code, and the contracts' shapes moved out of "To be built" | After `join` |

**Order.**
- `skeleton` runs first and alone, because every other unit builds on what it settles.
- The eight parallel units then run together, up to the orchestrator's slots. None of them
  needs another's result, and none edits a file another edits ([Shared files and their
  owners](#shared-files-and-their-owners)).
- `help` and `pictures` each need the browser slot near their end; they take it in turn.
- **Merge order on the integration branch** (found by `skeleton`): `serving` before `howto` and
  `ref-more`, since `front/tests/test_guides.py` and `test_guide_models.py`, which `serving`
  removes, read the guides those two units remove; and `pictures` last of the eight, then a
  render at once (or `join`'s render first), since new pictures change the recorded inputs of
  every page that shows one, which `serving`'s test of recorded inputs then finds stale.
  `pictures` never renders the pages itself: their outputs belong to the writing units.
- `join` starts once all eight are merged, and `documents` starts after `join`.

**Risk among the parallel units, riskiest first,** so the orchestrator starts them in this order
when slots are short:

1. `pictures`. The scene must answer every request a pictured screen makes. The 3D views need
   the WebGL recipe. Four look targets it might have reused are recorded as broken.
2. `check`. Matching quoted sentences against real code may refuse true quotes or pass false
   ones, and it has a time target.
3. `help`. The help icon must fit the 320 px header without changing its height. The help lines
   touch the reports' budget, where a mistake silences failure reports.
4. `serving`. Known patterns, with a hostile-input surface.
5. The four writing units. Their technical risk is low; their content risk is what the two
   content reviews catch.

### `skeleton`: what passes between units

**Builds**, test-first:

- **The `docs/user/` project** (`pyproject.toml`, with markdown-it-py and mdit-py-plugins pinned
  by `render.py` itself, as `docs/user/README.md` says under "The environment", `uv.lock`, `Makefile` with `install`, `test`, `render`, `render-check` and `export`). The
  `export` target calls `export.py`, which `serving` writes; until then it says so and exits 1.
- **`render.py`, whole**, as the details' "The renderer" says:
  - the page dialect and the help text dialect, with every refusal;
  - the recorded inputs, the asset addresses by hash, and `docs.css` read from `panel.css`'s
    custom properties;
  - the help texts' module `wizard/src/help/screen-help-texts.js`;
  - growth of `published.json`.

  Its tests are in `docs/user/tests/test_render.py`.
- **The shared data files.**
  - `order.json`: every page id, the reading order, the contents' groups and the enforced
    terms.
  - `redirects.json`: the four `/guides/` rows with their anchors.
  - `published.json`: seeded with every address the help texts and `docs-links.js` will link,
    from the details' tables, so no later unit's render changes it.
  - `pictures.json`: every picture name, its width and its pages, with `reach` left empty.
- **A stub for every documentation page**: the title, plus each heading whose anchor a redirect,
  a help text or `docs-links.js` needs. `printer-models` carries the list "Which models
  PenguinSlicer sends to" as the old guide page has it, so the models test can hold it from the
  start.
- **A stub for every help text**: front matter with its `screens`, a title, one sentence, and its
  link.
- **A grey stub PNG for every picture** in `front/src/penguin_front/docs_pages/assets/pictures/`.
  All of these are rendered and committed.
- **`docs/user/README.md`**: the formats, the commands, the coverage marks and figure keys, the
  check's command line (`python3 contracts/scripts/check_docs.py [--only <page or help id> …]
  [--self-test]`, exit 1 with each fault as `<file>:<line>: <rule>: <what>`), and the rule that a
  unit whose render changes `published.json`, `order.json` or `redirects.json` stops and reports.
- **The contracts, under "To be built"**:
  - in [the wizard and the front server](../../contracts/wizard-front-server.md): the routes
    `GET /docs`, `GET /docs/<page>` and `GET /docs/assets/<name>.<hash>.<ext>`, the redirects,
    and the page lines `screen_help_opened` and `screen_help_link_followed`, with their
    examples under `contracts/examples/to-be-built/wizard-front/`;
  - the "Never shown" note on the two pairing codes in
    [the error report](../../contracts/error-report.md).

**Settles for everyone:** the page ids, the help ids and their screen keys, the picture names and
widths, the Markdown dialects and the marks, the renderer's command and outputs, the line names
and fields, and the check's command line.

**Files:** `docs/user/**`, `wizard/src/help/screen-help-texts.js`,
`front/src/penguin_front/docs_pages/**`, the two contract files and the new examples.

### `serving`: the front server's half and the export

**Builds**, test-first, against the stub pages:

- `docs.py`, with routes, headers, ETag, the hash rule for assets, the missing page, the lines
  and their hourly limit, and the per-process read.
- `guides.py` as redirects read from `redirects.json`.
- `app.py`'s load replaced.
- `reports.py`: the two help lines and their own limits.
- `requests_timing.py` and `sentry.py` (prefixes; the three docs lines routed nowhere).
- The deploy check, `deploy_check.py` (`make -C front test-hosted`), gains a step: `GET /docs`
  answers `200` with the page policy, and one asset of the contents page answers `200`.
- The tests: `test_docs.py` whole, as the details' Tests table says, with the models list and
  the guide tests folded in; additions to `test_reports.py`, `test_rules.py` and
  `test_identity.py`.
- `front/scripts/render_guide.py` and `front/src/penguin_front/guide_pages/` removed.
- `docs/user/export.py` and `docs/user/tests/test_export.py`.

It measures `make -C front test`'s time on the integration branch before its change and on its
branch after, and writes both figures in its build record.

**Files:** `front/src/penguin_front/docs.py`, `guides.py`, `app.py`, `reports.py`,
`requests_timing.py`, `sentry.py`, `deploy_check.py`; `front/tests/test_docs.py`,
`test_reports.py`, `test_rules.py`, `test_identity.py`, `test_deploy_check.py`, and the removal of `test_guides.py` and
`test_guide_models.py`; the removals above; `docs/user/export.py` and
`docs/user/tests/test_export.py`.

### `help`: the help icon and the help overlay

**Builds**, test-first, against the stub help texts:

- The three icons and the dialog in `index.html`.
- `screen-help-overlay.js`, `screen-help-choice.js`, `screen-help-sentences.js` and
  `screen-help.css`.
- The store's `configScreen` and `screenHelpOpen`, and the area telling its screen.
- `PRINTERS_SCREENS` exported.
- The reload's wait.
- `reports.js`'s help lines with their own budget and family.
- `docs-links.js`, with every link moved to it (`outage-model.js`, `printer-model.js`,
  `send-choice.js`, `sending.js`, `config/printers/section.js`).
- `docs/guides/how-to-pair-a-printer.md` turned into its pointer, and `user-words.test.js` changed
  to match.
- The wizard tests that pin addresses changed.
- The Node tests and `tests_browser/test_screen_help.py`, as the details' Tests table says.

Its browser run is one run of the new file and one of `test_printer_icon.py`, taken in the
browser slot.

**Files:** every wizard file the details' Files table gives the help icon, the help lines and the
links, including `main.js` and `state.js`; `docs/guides/how-to-pair-a-printer.md`. Not
`screen-help-texts.js`, which the renderer writes.

### `pictures`: the pictures command

**Builds**:

- `tests_browser/docs_scene.py`, which answers every request a pictured screen makes from made-up
  data and fails on any other.
- `tests_browser/docs_pictures.py`, with each picture's reach, the check of each picture's text,
  the size budget, `CHECK=1` into a scratch folder, and writing only changed files.
- The `docs-pictures` target in `wizard/Makefile`.
- The `reach` column of `pictures.json`.
- A first set of real pictures, which replaces the stubs. They are taken before the help icon
  exists; `join` retakes them over the whole.

Its fast tests (pytest in the wizard's tools suite) cover:
- the scene's answers for every route it serves;
- the text check refusing each planted bad text;
- the budget refusing an oversize file;
- `CHECK=1` writing nothing in the checkout.

**Files:** `wizard/tests_browser/docs_pictures.py`, `docs_scene.py`, their tests under
`wizard/tests/python/`, `wizard/Makefile`, `docs/user/pictures.json`, and
`front/src/penguin_front/docs_pages/assets/pictures/**`.

### `check`: the documentation check

**Builds**, test-first:

- `contracts/scripts/check_docs.py`, with its ten rules as the details give them.
- `--only`, which keeps the faults of the named sources but still reads the whole tree.
- `--self-test` over `contracts/scripts/fixtures/docs/`.
- `front/tests/test_docs_check.py`, which runs `--self-test` only and prints its time. `join`
  adds the full run.

It imports what the details name from `check_user_words.py` and never copies it. Its target is
about two seconds for a full run; it records the figure on the integration branch's stubs.

**Files:** `contracts/scripts/check_docs.py`, `contracts/scripts/fixtures/docs/**`,
`front/tests/test_docs_check.py`.

### The writing units: `howto`, `ref-steps`, `ref-more`, `help-texts`

Each writes its sources from the spec's page descriptions, the code as built and the documents
the details name, to [the writers' brief](../specs/2026-12-21-documentation-design-details.md#the-writers-brief).
Each one:
- renders its own pages with `make -C ROOT/docs/user render`, and commits sources and outputs;
- runs `python3 ROOT/contracts/scripts/check_docs.py --only <its ids>` once `check` is merged,
  and fixes its own faults. Until then it runs the renderer's refusals only.

Pictures are referenced by name; the stubs stand until `pictures` lands. The writing units need
the formats and the picture names, and none of the other code.

- **`howto`.** The pages `index`, `getting-started`, `set-up-a-printer`, `print-parts`,
  `watch-a-print`, `run-the-printer-connector`, `filaments-and-profiles`,
  `when-something-goes-wrong` and `not-found`. It removes `docs/guides/printer-connector.md`, whose
  content now lives in `run-the-printer-connector` and in `ref-more`'s `printer-connector`.
  `ref-more` reads that file from the integration branch, where it stays until `howto` merges.
- **`ref-steps`.** The pages `signing-in`, `parts-step`, `settings-step`, `advanced-settings`
  (with the generated part), `layout-step`, `preview-step`, `send-step` and `printer-status`, with
  their coverage marks (`screens` for the steps and advanced settings, `states` on
  `printer-status`).
- **`ref-more`.** The pages `configuration-area`, `printers-section`, `filaments-section`,
  `printer-connector`, `printer-models`, `built-in-profiles`, `errors`, `limits` and `glossary`,
  with their coverage marks (`codes`, `service-codes`, `cases` and `standings` on `errors`;
  `screens` for the configuration screens) and figure keys. It removes
  `docs/guides/bambu-lab-printer-ready.md`, `first-prints-on-a-new-model.md` and
  `petg-profiles.md`.
- **`help-texts`.** The eighteen help texts, each within its budget. It renders the help texts'
  module.

**Files:** each unit owns its own sources under `docs/user/pages/` or `docs/user/help/`, their
rendered outputs, and the old documents it removes. `help-texts` owns
`wizard/src/help/screen-help-texts.js` after `skeleton`.

### `join`

Once every parallel unit is merged:

1. Retakes every picture with `make -C wizard docs-pictures`, now with the help icon in the
   header.
2. Renders every page again and commits.
3. Runs the full check. Faults in a page go back to that page's writing unit by message, or are
   fixed here when they are one-line fixes.
4. Adds the full run to `front/tests/test_docs_check.py`.
5. Writes `together/tests/test_browser_docs.py`.
6. Runs, on the merged branch: every fast suite in random order, `make -C wizard test-browser`
   and `make -C together test`.
7. Exports the documentation into a scratch folder outside the checkout, for the content
   reviews.

**Files:** every rendered output and picture (by now no other unit runs),
`front/tests/test_docs_check.py`, `together/tests/test_browser_docs.py`.

### `documents`

Writes [Documents that ship with the code](#documents-that-ship-with-the-code), and moves the
contracts' new shapes and examples out of "To be built". It runs after `join`, and after the
content reviews' fixes, so the documents describe what ships.

## Shared files and their owners

Each file has one owning unit at a time. A unit that finds it must edit a file it does not own
stops and says so in its final message.

| File | Owner |
|---|---|
| `docs/user/pyproject.toml`, `uv.lock`, `Makefile`, `render.py`, `tests/test_render.py`, `README.md` | `skeleton`; then `join` for fixes |
| `docs/user/order.json`, `redirects.json`, `published.json` | `skeleton`; no parallel unit edits them |
| `docs/user/pictures.json` | `skeleton`, then `pictures` (the `reach` column) |
| `docs/user/export.py`, `tests/test_export.py` | `serving` |
| `docs/user/pages/<page>.md` and `docs_pages/<page>.html` | `skeleton` (stubs), then the writing unit that owns the page, then `join` |
| `docs/user/help/*.md`, `wizard/src/help/screen-help-texts.js` | `skeleton` (stubs), then `help-texts`, then `join` |
| `front/src/penguin_front/docs_pages/assets/docs.css` | `skeleton`, then `join` |
| `front/src/penguin_front/docs_pages/assets/pictures/**` | `skeleton` (stubs), then `pictures`, then `join` |
| `front/src/penguin_front/*.py` and `front/tests/*` the serving unit lists | `serving` |
| `front/tests/test_docs_check.py` | `check`, then `join` |
| `contracts/scripts/check_docs.py`, `fixtures/docs/**` | `check` |
| `contracts/wizard-front-server.md`, `error-report.md`, their examples, `contracts/README.md`, `contracts/examples/to-be-built/README.md` | `skeleton`, then `documents` |
| `wizard/src/main.js`, `state.js`, `index.html`, `reports.js`, `reloading.js`, `config/area.js`, `config/printers/section.js` and the link files | `help` |
| `wizard/Makefile`, `wizard/tests_browser/docs_*.py` | `pictures` |
| `docs/guides/how-to-pair-a-printer.md`, `wizard/tests/user-words.test.js` | `help` |
| `docs/guides/printer-connector.md` (removal) | `howto` |
| `docs/guides/bambu-lab-printer-ready.md`, `first-prints-on-a-new-model.md`, `petg-profiles.md` (removals) | `ref-more` |
| `together/tests/test_browser_docs.py` | `join` |
| Component guides and details, `CLAUDE.md`, `docs/architecture.md`, `docs/plans/penguin-slicer-plan.md`, `docs/guides/hosting.md` | `documents` |

Each unit writes its build record, `docs/orchestration/documentation/build/<unit>.md`. Records
are separate files, so they never collide.

## Verification

Each guarantee of the spec maps to one test, at the lowest level that shows it. ROOT is the
worktree where it runs.

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| Pages served without signing in, with policy, `nosniff`, `no-referrer`, `no-cache`, ETag and `304` | `front/tests/test_docs.py` | `make -C ROOT/front test` | `serving` |
| An asset answers only under this release's hash; any other answers `404` | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| A missing page answers `404` HTML and writes `docs_not_found`; `/docs/index` answers `404` | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| `docs_page` with `from`; the hourly limit and `docs_lines_dropped`, on a fake clock | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| Each `/guides/` redirect: `301`, its `Location` without a stray fragment, its anchors present | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| The documentation folder is read once per process | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| Each page's recorded inputs equal its sources | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| Picture budgets (300 KB each, 8 MB in all); every picture used exists and every one is used | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| The models list equals `MODEL_FAMILIES` | `test_docs.py` | `make -C ROOT/front test` | `serving` |
| The help lines accepted with exactly their fields, as notes, on their own limit | `front/tests/test_reports.py` | `make -C ROOT/front test` | `serving` |
| The deploy check reads `/docs` and an asset | `front/tests/test_deploy_check.py` (additions) | `make -C ROOT/front test` | `serving` |
| The renderer: every construct, every refusal, anchors, recorded inputs, `published.json` only growing, help texts carrying no markup | `docs/user/tests/test_render.py` | `make -C ROOT/docs/user test` | `skeleton` |
| The renderer's outputs are current | the render check | `make -C ROOT/docs/user render-check` | every writing unit, `join` |
| The export: every page, links resolving, reading order, refusal of a non-empty folder | `docs/user/tests/test_export.py` | `make -C ROOT/docs/user test` | `serving` |
| Words, quoted sentences, bold names, links and anchors, published addresses, coverage of codes, cases, standings, states and screens, figures, glossary, reading order, help text budgets, the scene | `contracts/scripts/check_docs.py` | `python3 ROOT/contracts/scripts/check_docs.py`, and through `make -C ROOT/front test` once `join` adds it | `check`, `join` |
| The check finds every planted fault | `--self-test` in `front/tests/test_docs_check.py` | `make -C ROOT/front test` | `check` |
| The help texts' module equals its sources | `wizard/tests/screen-help-texts.test.js` | `make -C ROOT/wizard test` | `help` |
| Every registered screen, advanced settings and every step has a help text, and the key follows the state | `wizard/tests/screen-help-choice.test.js` | `make -C ROOT/wizard test` | `help` |
| Text drawn as text, links only to `/docs`, `from=help`, each line once per help id, `screenHelpOpen` | `wizard/tests/screen-help-overlay.test.js` | `make -C ROOT/wizard test` | `help` |
| A failure report still taken after four help lines; a refused help line leaves `printer_chosen` sendable; a help line over budget dropped | `wizard/tests/reports.test.js` | `make -C ROOT/wizard test` | `help` |
| No reload while help is open | `wizard/tests/reloading-config.test.js` | `make -C ROOT/wizard test` | `help` |
| The icon's place on three surfaces at 320, 480 and 640 px; header height unchanged; no sideways scroll; dialog width; opening, closing, focus, Tab; one wiring case each | `wizard/tests_browser/test_screen_help.py` | `DISPLAY=:99 make -C ROOT/wizard test-browser`, in the browser slot | `help` |
| The printer icon's 320 px checks still pass with the help icon | `wizard/tests_browser/test_printer_icon.py` | the same, in the browser slot | `help` |
| The scene answers its routes and fails on others; the picture text check refuses planted bad texts; the budget; `CHECK=1` writes nothing in the checkout | `wizard/tests/python/test_docs_pictures.py` | `make -C ROOT/wizard test` | `pictures` |
| Each picture's text clean as it is taken | the pictures command's own refusal | `DISPLAY=:99 make -C ROOT/wizard docs-pictures` | `pictures`, `join` |
| The help link opens the real page in a new tab, its stylesheet and a picture loading under its policy, and `docs_page` with `from` `help` written | `together/tests/test_browser_docs.py` | `DISPLAY=:99 make -C ROOT/together test` | `join` |
| The contracts' other five checks still pass | the existing scripts | through every fast suite | every unit |

### The required reviews, in order

These three reviews and no others.

1. **Voice and audience**, on the finished content after `join`. A reviewer who did not write the
   pages reads every documentation page and every help text (the export's `help-texts.txt`). They
   check each against:
   - the owner's writing prompt: active voice, specific, simple sentences, not sounding like AI,
     no hype or filler;
   - the audience: has 3D printed, knows Onshape, is learning PenguinSlicer and how it handles
     problems;
   - the words never used;
   - the writers' brief's list of what is unproven.

   They write numbered findings, each with its page and paragraph, to
   `docs/orchestration/documentation/reviews/voice-review.md`. The writing units, or `join`, fix
   them.
2. **Cold reader**, after the voice review's fixes, on a fresh export copied into a scratch folder
   outside the checkout with `help-texts.txt` removed. The reviewer knows nothing of
   PenguinSlicer. They get only the folder's path and the audience sentence, and are forbidden to
   read anything else. They read `READING-ORDER.txt`, the how-to pages in order, then the
   reference pages. They check that:
   - every term is explained before it is used;
   - the exposition makes sense read in order, and each page follows from the one before;
   - the reader always knows why they are being told something and what comes next;
   - nothing depends on a later page;
   - the how-to pages together tell one story, from a first print to recovering from a problem.

   They return numbered findings, each with its page and paragraph, which the orchestrator saves
   to `docs/orchestration/documentation/reviews/cold-reader-review.md`. After the fixes, one
   second pass reads the changed pages only.
3. **The review of the whole build**, before the integration branch merges, by someone who wrote
   none of it, to the quality bar's standard:
   - the suites rerun in random order;
   - the riskiest checks mutated by hand: the hash rule for assets, the help lines' budget and
     family, the coverage rule, the picture text check;
   - hostile inputs on `/docs/<page>`, `/docs/assets/<file>` and `/guides/<guide>`;
   - the front suite's time before and after, from `serving`'s record;
   - `make -C wizard docs-pictures CHECK=1`, run in the agent container with the pinned Chromium,
     as an item of its checklist.

## Documents that ship with the code

Written by `documents`, from the build records:

- **Front server.**
  - `front/README.md`: the documentation site in plain words, in place of the guide pages.
  - `front/README-details.md`: the section "Guide pages" replaced by "The documentation site"
    (routes, headers, caching, the hash rule, the lines and their limit, the redirects, the
    per-process read, the deploy check's docs step, the tests); the help lines under the page's
    reports; an entry under "By phase"; the opening paragraph's list of built sections.
- **Wizard.** `wizard/README.md` and `README-details.md`: the help icon and help overlay beside the
  header's description, the view tips named as such, the help lines, `docs-links.js`, the
  pictures command among the targets, and the opening paragraph's list.
- **The `docs/user/` project.** `docs/user/README.md` updated to what was built.
- **The contracts.** The shapes and examples moved out of "To be built" in
  `contracts/wizard-front-server.md`. Its table of the page the steps link to names the new
  addresses.
- **`CLAUDE.md`.**
  - The bullets "A guide for a person" and "A guide page" replaced by the documentation site's
    rules (where the sources are, how to render, the check, the pictures).
  - The front server's row: the documentation site in place of "the guide page
    `/guides/printer-connector`".
  - The wizard's row: the help icon and `docs-pictures`.
  - A new row for `docs/user`, with `make -C docs/user test` and its targets.
  - The fast suites now running `check_docs.py`.
  - Any gotcha the build records name.
- **`docs/architecture.md`.** Its two links to moved guides point to the documentation pages.
- **The plan's backlog** (`docs/plans/penguin-slicer-plan.md`, "Known future work"): an entry for
  each deferred item the build records name, and "Where things stand" updated.
- **The hosting guide** (`docs/guides/hosting.md`): the deploy check's new docs step, in its
  section on the check after each deploy.

## What cannot be proven here

- **The help overlay and the new tab inside real Onshape's right panel.** No agent reaches real
  Onshape. The log will show it at first use: `screen_help_opened` with `in_onshape` true, then
  `screen_help_link_followed` for that help id, then `docs_page` for its page with `from` `help`
  (`make -C front log ARGS="--report panel --since 2h"` and
  `--event docs_page`).
- **How the pages look to readers outside the project.** The cold reader is the nearest stand-in.
- **Firefox.** Untested, as for the rest of the wizard.
- **Cloudflare's caching of the assets.** It is believed to follow the answers' headers. The hash
  rule keeps a wrong file from being cached either way.

## Shipping

1. The orchestrator opens a pull request from `feature/docs-site` to `main` in `6238/PenguinSlicer`
   once the whole-build review's findings are fixed and every suite passes on the branch. Its
   description names the spec, the reviews and the owner's two choices, built as recommended. The
   agent merges it itself, as the workspace's rules allow for this repository.
2. Deploy both services from the merge commit, with Railway's tool on the path:
   `export PATH=/repos/popcornpenguins/.tools:$PATH`, then
   `make -C deploy deploy COMMIT=<merge commit> ARGS="--every-service"`. The command ends with the
   deploy check (now including its docs step), the walk and the month's Sentry use.
3. Read `/docs` live.

**What the orchestrator checks after the deploy**, against `https://penguinslicer.popcornpenguins.com`,
reaching nothing but the hosted address and the project's own log and Sentry:

- `GET /docs` and every page of `order.json` answer `200` with the page policy and `no-cache`. A
  second request with the ETag answers `304`.
- One picture under its hash answers `200` with the year-long cache. The same name under another
  hash answers `404`.
- `GET /guides/printer-connector` answers `301` to `/docs/run-the-printer-connector`.
  `GET /docs/no-such-page` answers `404` with the missing-page page.
- The log shows the `docs_page` lines of those requests, and the `docs_not_found` line:
  `make -C front log ARGS="--event docs_page --since 30m"`.
- Sentry shows no new error since the deploy: `make -C deploy sentry-recent MIN=60`.
- The worktrees, branches and scratch folders of every unit are removed once their merge is
  verified, as the brief says, and the removal is reported.

The orchestrator reports to the owner: the pages live, the two owner's choices as built, and that
the help icon inside Onshape awaits its first use, which the log will show.
