# Review of `feature/docs-polish` before it merges

**Verdict: ship after must-fixes.** Two must-fixes, both in the documentation site's stylesheet
(`CSS_BODY` in `docs/user/render.py`); every suite passes and the panel's pictures look right.

Reviewed at commit `4f4b9a6c` on Tue 2026-12-22, ending 09:59 PT, by an agent that did not write
the change. Nothing was fixed, committed, pushed or merged. The screenshots named below are in
`/tmp/claude-1000/review-docs-polish/shots/` and `/tmp/claude-1000/review-docs-polish/shots2/`,
taken in the pinned Chromium from the rendered pages of
`front/src/penguin_front/docs_pages/`, served under the front server's page policy.

The five points of the owner's feedback, as this review found them:

| Point | Finding |
|---|---|
| 1. Navigation structure | Met from 900 px up. Below 900 px it works only on pages with no wide table or code block (must-fix 1). |
| 2. Help overlay widens with the panel | Met: 427 px in a 640 px panel, held by the browser test. The 800 px cap has no test (should-fix 5). |
| 3. One set of type and spacing patterns | Met in the panel's pictures and on the site. Spacing is by hand, with no check, though `type.css` says a test holds it (should-fix 4). |
| 4. Table column widths | Not met on the generated settings tables at common window widths (must-fix 2). Met on the errors, limits and printer tables at 1440 px. |
| 5. The errors table's first column | Met: 250 of 260 first cells are a quoted message in the text's own type; the other 10 are descriptions, and the page has one code span left, a command. |

## Must-fix

### 1. Below 900 px the page scrolls sideways and its text is cut off

At a window under 900 px, a page that holds a table or a code block wider than the window becomes
as wide as that table, so every paragraph runs off the right edge and the whole page scrolls
sideways.

- **Where.** At 400 px: 15 of the 27 pages (`advanced-settings`, `built-in-profiles`, `errors`,
  `layout-step`, `limits`, `parts-step`, `preview-step`, `printer-connector`, `printer-status`,
  `printers-section`, `run-the-printer-connector`, `send-step`, `set-up-a-printer`,
  `settings-step`, `signing-in`). At 800 px: `advanced-settings` (document 991 px wide in an
  800 px window), `built-in-profiles` (817), `run-the-printer-connector` (992) and
  `set-up-a-printer` (918).
- **Evidence.** `shots/errors-400-0.png`: every line of the opening paragraphs ends mid-sentence
  at the window's edge. `shots/built-in-profiles-800-0.png`: the same at 800 px.
  `document.documentElement.scrollWidth` against `clientWidth`: 736 against 400 on `errors`.
- **Cause, confirmed.** `.site { align-items: start }` is written for the three-column grid and
  still applies when the rule under `@media (max-width: 899px)` turns `.site` into a flex column.
  A flex column's item that is not stretched takes the width of its content, so `<main>` is as
  wide as its widest table. Setting `align-items: stretch` on `.site` by script brought all four
  pages tried to `scrollWidth == clientWidth` (`cause.py`).
- **The same cause** leaves the navigation under the page 270 px wide in a 400 px window, its
  top rule stopping short of the right edge (`shots/not-found-400-0.png`).
- **No test sees it.** Nothing in `docs/user/tests/` or the front server's suite loads a page in
  a browser at a width; see should-fix 3.

### 2. The generated settings tables hide their main column at common window widths

On `advanced-settings`, the column "Orca Slicer's explanation" is cut off at the right of the
table and is read only by scrolling the table sideways, while the Setting and Values columns
beside it hold empty room.

- **How many.** Tables that scroll inside themselves, of the page's 54, by window width
  (`tablescroll.py`): 1 at 1920 px, 1 at 1536, 3 at 1440, **32 at 1280**, 19 at 1100, 34 at 1024,
  52 at 900. (1280 is worse than 1100 because the section list takes 224 px from 1240 px up.)
- **Evidence.** `shots2/advanced-settings-1280-table7.png`: "Quality: Walls and surfaces" at
  1280 px shows about two words a line of the explanation, 35 lines tall, cut at the right;
  "Walls printing order" sits in a 240 px column. `shots2/advanced-settings-1100-table7.png`
  and `shots2/advanced-settings-1440-table3.png` show the same at those widths.
- **Cause.** A column with any cell over 26 characters is a column of sentences, and
  `td.cell-text, th.cell-text { min-width: 14rem }` gives each such column 224 px at least. The
  settings tables have three (Setting, Values, the explanation) and two short ones, which need
  more than the page has. At 1440 px one table is laid as 240, 72, 240, 67 and 340 px in an
  872 px page, where its widest texts are 215, 56, 179, 51 and 340 px.
- **Related, smaller.** A header never wraps (`th { white-space: nowrap }`), so on
  `built-in-profiles` the header "Orca Slicer's print settings on the H2S's 0.6 mm nozzle" over
  values like "0.24mm Balanced Quality" pushes "The four profiles" past the page at 1100 px
  (`shots2/built-in-profiles-1100-table0.png`).

## Should-fix

3. **The site's layout has no test.** Changing `td.cell-short { white-space: nowrap }` to
   `normal` in `CSS_BODY` passed all 87 tests of `docs/user`; the render check would only ask
   for a render. Both must-fixes are of this kind. A test that loads a few rendered pages at
   400, 800, 1280 and 1440 px and holds `scrollWidth == clientWidth` would have caught must-fix 1.
4. **`wizard/src/css/type.css` claims a test that does not exist.** Its opening comment says it
   is "the one place a font size, a line height, a weight, a letter spacing or a spacing step is
   written" and that "a test fails a style sheet that writes its own". The test
   (`wizard/tests/type-scale.test.js`) reads only the six type properties. No panel style sheet
   uses a `--space-*` name (0 uses; 346 margins, paddings and gaps in raw pixels). The values are
   on the scale by hand today: the only margins off it centre a glyph (`.pick-chev`,
   `.tip-handle`, `.ls-thumb`). `CSS_BODY` likewise writes `48px` and `72px`, which are no step.
   `wizard/README-details.md` "Type and spacing" states it correctly.
5. **The help overlay's 800 px cap is untested.** `test_screen_help.py` runs at 320, 480 and
   640 px. Replacing the rule with `clamp(420px, 66.667cqw, 5000px)` passed all three.
6. **The current page's mark is often out of sight.** The navigation is 1016 px tall and scrolls
   inside itself. In a 1440 by 900 window the marked page is below its visible part on
   `built-in-profiles`, `errors`, `limits` and `glossary`; in a 720 px tall window on 8 pages
   (`navcheck.py`; `shots/errors-1440-1.png` shows the navigation with no page marked).
7. **Documents still stating the old facts:**
   - `wizard/README.md` line 463: "a sheet 420 px wide".
   - `wizard/README-details.md` lines 636 to 640: "`panel.css` untouched", "a 420 px sheet",
     "body 14 px / 1.45"; line 688: "420 px at the right edge from 480 px"; line 5641:
     "`css/panel.css` stays the mockup's".
   - `docs/specs/2026-12-21-documentation-design.md` line 204: "a reading column of about 76
     characters at a fixed left margin".
   - `CLAUDE.md` line 141: `assets/docs.css` "from the wizard's `panel.css`" (it is from
     `type.css` too).
8. **Save as profile's buttons are hidden in its picture.** In `save-as-profile.png` only a
   sliver of Save and Cancel shows under the dialog, at the top of the section list. On `main`
   half of each button showed; the dialog is now about 12 px taller. The page
   `advanced-settings` shows this picture.
9. **The units line touches the upload area.** In `parts-rows.png` and
   `printer-details-several.png`, "Read STL files in:" sits about 2 px under the dashed box,
   where every other block is 12 px from the next. It was so on `main`; the new spacing rules
   name no such step.

## Notes

- **Capital labels differ between the site and the panel.** The site sets them at small, 12/16
  (`.nav-label, .page-toc h2, th`); `type.css` says "Capital labels are micro", 11/16, and the
  panel does so.
- **One message, two styles across pages.** The printer connector's lines of the connection
  check are quoted in the text's type on `errors` and set as code on `printer-connector`
  (`shots2/printer-connector-1100-table1.png`). Each page is uniform in itself.
- **Two rows of the errors page give an example message without quotes**: "as in Shop is
  offline." and "as in Layout first: 23 instances are closer than 12 mm with supports on."
  Unchanged from `main`.
- **`nav_titles` is taken as it comes.** A page id that does not exist is ignored without a
  fault; a label of spaces renders an empty link ("1.    "); a list instead of an object ends
  the render with `AttributeError`, not a fault naming the file.
- **A code span that begins and ends with a quote is set as a quote whatever is between**:
  `` `"a" or "b"` `` loses its code type. No page holds one today.
- **The README says `docs.css` writes no font size of its own**; `code { font-size: 0.875em }`
  is one, and the test allows it.
- **The browser suite took 734 s** while this review's own Chromium runs shared the machine. Not
  confirmed on a quiet machine, so a finding to check, not a defect shown.
- **Three text columns round to 105 percent** (`w35` three times); browsers scale it down.

## What held under hostile input

Through `render.py` in throwaway trees built as `make_tree` builds them (`hostile.py`):

- A cell with `1 < 2 &amp; &lt;i&gt;`, an escaped pipe and a code span holding
  `<script>alert(1)</script>`: all escaped.
- An empty table body, a one-column table, a table inside a list, rows with too few and too many
  cells, thirty short columns: each rendered whole, wrapped, with one `<col>` a column.
- Code spans `""`, `"` and an unclosed quote stay code; `"a"` and a quoted span holding
  `<b>x</b> & <script>` become escaped text.
- Headings with a code span, `<`, `&`, bold and a link: the section list holds their text,
  escaped, with the heading's own anchor.
- `nav_titles` and a group name holding `<img src=x onerror=alert(1)>` and `<script>`: escaped
  in the navigation and in the line above the title.
- Raw HTML, a `javascript:` link, an `http://` link and an outside picture: refused by the
  dialect, as before.
- **The page policy.** No rendered page holds a script, a style element, a style attribute, an
  event attribute, a form or a frame; every `src` and stylesheet address is
  `/docs/assets/<name>.<12 hex>.<css or png>`; `docs.css` holds no `url(`, `@import` or
  `@font-face`. All 27 pages loaded in Chromium under the policy at four widths with no console
  message and no failed request.

## Claims checked against the code

True as written: `docs/user/README.md` "What the renderer writes" (the band, the navigation,
`aria-current`, `nav_titles`, the line above the title, the section list from two second-level
headings, 1240 and 900 px, 60 and 50 rem, the table rule's 26 characters, 5 percent steps and
14 rem, the quoted code span, `titles` in the recorded inputs); the spec's "Navigation"; the
details' "Layout" and "Type and spacing" (seven sizes, two weights, eight spacing steps, the
site's sizes) and the overlay's `clamp(420px, 66.667cqw, 800px)`; `CLAUDE.md`'s two edited
sentences on the mockup; `wizard/README-details.md` "Type and spacing". The exceptions are
should-fix 4 and 7 and the note on `0.875em`.

## Suites

Each run once, in the worktree, all passing:

| Suite | Result |
|---|---|
| `make -C docs/user test` | 87 passed, 2.4 s |
| `make -C wizard test` | Node 2,372 passed; tools 483 passed, 22.7 s |
| `make -C onshape test` | 103 passed, the five check scripts ok |
| `make -C front test` | 5,255 passed, 157 s |
| `make -C wizard test-browser` | 528 passed, 734 s |
| `make -C together test` | 18 passed, 68 s |
| `check_docs.py` and `--self-test` | ok, ok |
| `make -C docs/user render-check` | every output is current |
| `make -C wizard docs-pictures CHECK=1` | 41 taken, none differing |

The joined suite's environment was missing; `make -C together install` built it from the
caches with `UV_OFFLINE=1` and the main checkout's connector wheels, reaching no network. No
real Orca ran.

## Mutations

| Mutation | Caught by |
|---|---|
| `font-size: 13px` in `screen-help.css` | `type-scale.test.js`, naming file and line |
| `font-size: 13px` in `CSS_BODY` | `test_docs_css_names_type_only_through_the_type_scale` |
| `SHORT_CELL` 26 to 6 (a short column becomes text) | `test_a_table_lays_its_columns_by_what_they_hold` |
| `td.cell-short` no longer `nowrap` | **not caught** (should-fix 3) |
| The navigation omits each group's first page | two navigation tests |
| `recorded_inputs` ignores titles | `test_every_pages_title_is_an_input_of_every_page…` |
| Overlay width fixed at `420px` | `test_screen_help.py` at 640 px |
| Overlay cap 800 px raised to 5000 px | **not caught** (should-fix 5) |

Each was put back with `git checkout -- <file>`; `git status` was clean afterwards and the
wizard was built again from the clean sources.

## Not checked

- The help overlay above a 640 px panel, by eye or by test, and anything inside real Onshape.
- The site in a browser other than the pinned Chromium, and with a font other than this
  machine's (column widths depend on the font).
- 25 of the 41 pictures were not read; the 16 read were `save-as-profile`, `parts-rows`,
  `settings-step`, `advanced-settings-tabs`, `help-overlay`, `layout-step`, `preview-result`,
  `send-printer-choice`, `printer-screen`, `filament-section`, `profile-screen`,
  `printer-details-several`, `config-area-320`, `print-card-printing`, `profile-advanced` and
  `history-entries`. Apart from should-fix 8 and 9 they showed one title size, one section
  heading size, one label size and even spacing.
- The suites were not run a second time in another order beyond each run's own random seed.

## Left behind

- In the worktree, ignored by git: the environments `make -C together install` made
  (`together/.venv`, `together/.connector-wheels`, `slice/.venv`, the delivery projects'
  environments) and `wizard/dist/`. Not removed: the review was told to delete nothing outside
  its scratch folder.
- `/tmp/docs-pictures-check-rdphwd6o`, written by `docs-pictures CHECK=1`; the same reason.
- `/tmp/claude-1000/review-docs-polish/`: the scripts, screenshots and the two suite logs, kept
  as this review's evidence. The exported site, the copies of `main`'s pictures and the hostile
  trees there were removed.
