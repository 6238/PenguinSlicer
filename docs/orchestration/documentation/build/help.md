# Build record: the unit `help`

The unit `help` of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md):
the help icon and the help overlay in the wizard, the help lines' budget and family, `docs-links.js`
with every link moved to it, and the pointer that replaces "How to pair a printer". Built Mon
2026-12-21 on `build/doc-help`, test-first, against the stub help texts.

## What was built

- **The markup** (`wizard/src/index.html`): `#screen-help-open` in the header's `.brand-row` before
  `#pstat`, `#adv-screen-help-open` in `#adv-brand`, `#cfg-screen-help-open` in the configuration
  area's brand line, each a `button.screen-help-open` with `aria-haspopup="dialog"` and Material's
  "help outline" path; the dialog `#screen-help.screen-help-sheet` after `#config`, inside
  `#wizard`, with `.screen-help-kind`, `h2#screen-help-title`, `#screen-help-close`,
  `#screen-help-body` and `#screen-help-foot`. `css/screen-help.css` linked last.
- **`wizard/src/help/screen-help-overlay.js`**, `createScreenHelp({doc, store, reports, texts,
  inOnshape})`: the choice at each press, the dialog filled with `textContent` only (a paragraph,
  a list, `span` for a text run and `strong` for a bold run), `showModal()`, focus on ×, closing by
  ×, Escape and the backdrop, focus back to the opening icon, `screenHelpOpen` in the store, the
  link with `from=help` (`docsHrefOf`), the two lines once per help id per page load, the icons'
  accessible name "Help: <title>" kept in step, and Tab wrapped inside the dialog.
- **`wizard/src/help/screen-help-choice.js`**: `screenKeyOf(state)` and `screenHelpFor(state,
  texts)`, pure, the screen names imported (`PRINTERS_SCREENS`, `filamentIdOf`).
- **`wizard/src/sentences/screen-help-sentences.js`**: `SCREEN_HELP_TIP`, `SCREEN_HELP_NAME`,
  `SCREEN_HELP_KIND`, `SCREEN_HELP_CLOSE`, re-exported by `sentences.js`.
- **`wizard/src/css/screen-help.css`**: the 20 px glyph in `--accent` with `margin: -4px 0`, the
  32 px `::before`, the hover and focus; the dialog covering the panel below 480 px and a 420 px
  sheet at the right edge from 480 px (a container query on `wiz`), the backdrop
  `rgba(31, 35, 40, 0.35)`, body 14 px / 1.45, title 18 px, the body scrolling, the foot at the
  bottom. `panel.css` untouched.
- **The store** (`state.js`): `configScreen` and `screenHelpOpen`. **The area**
  (`config/area.js`) tells `configScreen` in `setFlags`, null once closed.
  **`config/printers/section.js`** exports `PRINTERS_SCREENS` and builds `screens` from it.
- **The reload's wait** (`reloading.js`): `screenHelpOpen` holds both moments as `configDirty`
  does; the idle moment counts from the moment neither holds.
- **The help lines** (`reports.js`): `screenHelpLine(what, fields)` and
  `SCREEN_HELP_LINES_PER_MIN` (4), a budget of their own apart from `take()`, a line over it
  dropped, the family `'screen help'` in `groupOf`.
- **`wizard/src/docs-links.js`**: `DOCS_LINKS` (ten addresses) and `FAMILY_LINKS` (five), each a
  whole `/docs/...` string literal. `outage-model.js`, `printer-model.js`, `send-choice.js`,
  `sending.js` and `config/printers/section.js` take their links from it. `CONNECTOR_GUIDE` is
  gone; `PAIRING_GUIDE` and `UPDATE_GUIDE` stay as names in `printer-model.js`, read from
  `DOCS_LINKS`.
- **`docs/guides/how-to-pair-a-printer.md`**: a pointer to `/docs/set-up-a-printer`, naming both
  Send step messages that led there, with its section "Bringing the printer connector up to date"
  kept for the anchor pages of before link to, pointing to
  `run-the-printer-connector#bringing-the-printer-connector-up-to-date`.
- **`main.js`**: `createScreenHelp` made after the configuration area.

## Choices the spec left open, and why

1. **The help lines' field forms on the page** follow the contract skeleton settled: `help`
   `^[a-z0-9-]{1,40}$`, `docs_page` `^[a-z0-9-]{1,64}$`, `in_onshape` a boolean. A line of another
   form is never sent, so a page bug cannot get a whole family refused.
2. **`SCREEN_HELP_LINES_PER_MIN` is 4**, the proposal. A line is also dropped when the page is not
   signed in, as every report is.
3. **A lost help line ends the family too**, not only a refused one: the page cannot tell a refusal
   from a lost answer, the rule the other page lines already follow.
4. **`createScreenHelp` takes `inOnshape`** beside the four arguments the details name: the line
   `screen_help_opened` needs it, and `main.js` already holds it.
5. **The page of the contents link is `index`** in `screen_help_link_followed` (the address
   `/docs`); no help text links there today.
6. **Tab is wrapped by the overlay itself.** The details say the browser keeps Tab inside a modal
   dialog; in Chromium it does not: from the last control Tab moves the focus out of the page
   (the browser test found `document.activeElement` outside the dialog). The overlay's `keydown`
   moves Tab from the last control to the first and Shift+Tab from the first to the last.
7. **The backdrop is a press whose target is the dialog and whose point is outside its box**, so a
   press on the dialog's own padding keeps it open.
8. **Before the area has read its configuration** `configScreen` names the screen it opens on
   (the first section's first screen); with the area open and no `configScreen`, the key is
   `config:printers/list`.
9. **The help texts are drawn with the overlay's own `textContent` nodes**, not `panel/telling.js`'s
   builders (the details name `telling.js`, which is at `src/panel/telling.js`): none of the six
   builders draws a run of text and bold. The rule the builders hold, text never markup, holds.
10. **The icons carry `title="Help"` and `aria-label="Help"` in the markup** and the overlay sets
    the name "Help: <title>" at once; the panel's tooltips adopt `title` as `data-tip`.
11. **The browser test is one test parametrized by width**: three page loads, as the details ask,
    each moving header, advanced settings, configuration area.

## What `join` and the other units must know

- **`help-texts`:** `screen-help-choice.test.js` fails unless every registered screen, `advanced`
  and every step is named by exactly one help text, and no help text names a key the panel cannot
  be on; `screen-help-overlay.test.js` opens every rendered help text and requires its link to be
  a relative `/docs` address; `screen-help-texts.test.js` fails when a source changed without a
  render.
- **Writing units:** `docs-links.test.js` and `printer-cases.test.js` read the anchors from the
  rendered `front/src/penguin_front/docs_pages/run-the-printer-connector.html` and
  `printer-models.html`; the stub anchors must stay (they must anyway).
- **`serving`:** `printer-cases.test.js` read `guide_pages/printer-connector.html`, which `serving`
  removes; it now reads `docs_pages/`, so the two merge in either order. Until `serving` merges, a
  real front server answers the help lines `400`, which ends only the help lines.
- **`join`:** the pictures now show the help icon in the header; retake them. `render-check` is
  clean on this branch: `docs-links.js` adds no address to `published.json`.
- **`documents`:** `wizard/README-details.md` still names `PAIRING_GUIDE` as the GitHub page
  (around its lines 4537, 5358 and 5698) and the guide pages' addresses; the help icon, the overlay,
  the help lines, `docs-links.js` and this record's choices go into the wizard's two documents, and
  the contract's table "The guide page the steps link to" takes the new addresses.

## Figures measured

On the agent container (aarch64 Linux, 8 CPUs by its cgroup, other units running), Mon
2026-12-21:
- The header's `.brand-row` and `#wiz-header`, and advanced settings' and the configuration
  area's brand lines: the same height with the icon as without it at 320, 480 and 640 px (the
  browser test measures both; a planted 28 px icon made the header line 28 px against 22 px, and the
  test failed).
- The dialog: the panel's whole width below 480 px; 420 px at the right edge at 480 and 640 px;
  the viewport's height at each.
- `make -C wizard test-browser`: 528 passed in 328.5 s, against about 230 s given for the suite
  before this unit. `test_screen_help.py` takes about 1.7 s of it (three tests, run alone); the
  rest of the difference is believed to be the load of the other units on the machine, not
  confirmed on a quiet one.
- `make -C wizard test`: Node 2,356 passed in about 7 s alone; tools 413 passed.

## Tests added or changed

- New: `wizard/tests/screen-help-choice.test.js` (6), `screen-help-overlay.test.js` (11),
  `screen-help-texts.test.js` (2), `docs-links.test.js` (4); `tests_browser/test_screen_help.py`
  (3 page loads).
- Added to: `reports.test.js` (9 tests of the help lines: fields, forms, a failure taken after four
  help lines, a help line taken after four failures, the budget dropping, the changeover refused and
  lost both ending only the help lines with `printer_chosen`, a failure and an ending line still
  sent, a refused printer line not ending the help lines, not signed in);
  `reloading-config.test.js` (3); `config-area-stage3.test.js` (2, `configScreen`).
- Changed: `page.test.js` (the eight ids), `sentences-rules.test.js` (the new sentence file),
  `printer-cases.test.js`, `printer-case-several.test.js`, `printer-connection-change.test.js`,
  `printer-status.test.js`, `send-choice.test.js`, `sending.test.js` (the two tests of the old pair
  page replaced by one of the pointer), `user-words.test.js` (the pointer's paragraph count),
  `tests_browser/test_send_printer.py` and `test_printer_icon.py` (the new addresses).

## Suites run on this branch

- `make -C wizard test`: 2,356 and 413 passed.
- `make -C onshape test`: 103 passed, the five contract scripts ok.
- `make -C docs/user test`: 61 passed; `render-check`: every output current.
- `make -C wizard test-browser` (in the browser slot): 528 passed in 328.5 s.
- `make -C front test` not run: no front server file changed.

## Found wrong in the spec or the plan

- **"The browser ... keeps Tab inside"** (details, "Behaviour") is not true of Chromium; choice 6.
- **`telling.js`** is `src/panel/telling.js`, and its builders do not fit a help text; choice 9.
- **The details' signature** `createScreenHelp({doc, store, reports, texts})` lacks the source of
  `in_onshape`; choice 4.
- **`printer-cases.test.js` read the old guide page's HTML**, which the plan has `serving` remove;
  the plan's merge-order note did not name it. Now it reads `docs_pages/`.

## Not finished

Nothing of the unit's list.
