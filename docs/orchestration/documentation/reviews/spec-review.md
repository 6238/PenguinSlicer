# Adversarial review: user documentation design

This reviews [the design](../../../specs/2026-12-21-documentation-design.md) and
[the builder's details](../../../specs/2026-12-21-documentation-design-details.md) against
the code in this worktree, read on Mon 2026-12-21. Line numbers are those files' lines
("design" and "details" below). Every finding was checked against the code named. No suite
was run and no server was started.

Counts: **5 must-fix before building, 19 should-fix, 14 notes.**

## Must-fix before building

### M1. Help's page lines can stop the failure reports from being sent

- **Spec:** design 194–197 ("each is sent at most once per help id per page load, so help
  cannot use up the page's small budget of reports"); details 468–473 ("the page's six
  reports a minute … are never reached by help").
- **Code:** `wizard/src/reports.js:13` sets `REPORTS_PER_MIN = 4`, not six. `pageLine`
  (`reports.js:212–223`) waits in `waitForLimit` and then counts against the same budget
  through `take()` (`reports.js:84–90`, `125–130`). `failure()` (`reports.js:143`) does not
  wait. It returns `false` and drops the report when `take()` refuses. With 18 help ids and
  two lines each, one page load may queue up to 36 help lines. A user who opens help on
  three screens and follows one link in a minute takes the whole budget. A `page_failed`,
  `layout_failed` or `storage_refused` in that minute is then lost. Those reports are the
  page's only error evidence.
- **Fix:** keep help lines out of the failure budget. Either give them a budget of their own
  in `reports.js` and leave `take()` to the failure reports, or send at most one `help_opened`
  per page load, plus a count kept in memory and sent with the next allowed line. Add a test
  in `tests/reports.test.js`: after four help lines in a minute, a `failure('page_failed')`
  is still taken. Correct the figure in the details.

### M2. A front server of before that refuses a help line ends the printer lines

- **Spec:** details 468–473. The help lines use `reports.pageLine`, and "a refused line ends
  the lines of its family".
- **Code:** `reports.js:121`: `groupOf = (what) => (what === 'config_file_chosen' ||
  what === 'config_history_downloaded' ? what : 'several printers')`. Any new `what` falls into
  the family `'several printers'`. A front server of the release before knows no
  `help_opened` in `WHAT_KINDS` (`front/src/penguin_front/reports.py:106–120`) and answers
  `400 front.bad_request`. The page then adds `'several printers'` to `refusedLines`. For the
  rest of that page load, `printer_chosen`, `catalog_lost_shown` and `printer_type_none` are
  never sent. This happens during a deploy's overlap, which the project treats as normal.
- **Fix:** give `help_opened` and `help_link_followed` a family of their own in `groupOf`.
  Add a test: a 400 on `help_opened` leaves `printer_chosen` sendable. Say this in the
  deploy reasoning under "The page lines".

### M3. Pictures can show "6238", "FRC 1678", a real-looking part name and a private address

- **Spec:** design 203–210 and 258–261 ("the check holds the scene's strings to that");
  details 521–527 and rule 10 at 631–632. Only the strings of
  `tests_browser/docs_scene.py` are checked.
- **Code:** most of what the wizard draws comes from the fake front server's defaults and
  the contract examples, not from the scene file:
  - `contracts/examples/wizard-front/me.json`: the groups `"6238 (Popcorn Penguins)"` and
    `"FRC 1678"`, which the group menu and the "Config:" line show.
  - `wizard/tests_browser/fake_front_server.py:234`: `new_answer(..., name="6238 (Popcorn
    Penguins)")`. Line 166: `part_answer(name="Shooter Hood Rib")`.
  - Four printer examples carry `"address": "192.168.1.40"`, which is not in a documentation
    range.
  - `"Alex's house"` and `"Alex Chen's Windows computer"` are printer connector names.

  A scene that overrides only the configuration's name still leaves these in reach of a
  picture. The check would pass, because it never reads them. The pages are public.
- **Fix:** hold the pictures themselves, not only the scene file. As each picture is taken,
  `docs_pictures.py` reads the panel's text (`innerText` plus `title`, `aria-label` and
  `value` attributes) and refuses the picture on any word from rule 1, any IPv4 address
  outside the three documentation ranges, or any serial that is not in the scene. The scene
  also answers `/api/me` and every printer list from its own data. State in the details which
  fake answers the scene replaces.

### M4. A wrong asset version can stay cached for a year

- **Spec:** details 369–370 (assets referenced as `/docs/assets/<file>?v=<hash>`), 391–392
  (`public, max-age=31536000, immutable`) and 404–405 ("an address with an older `?v=` gets
  the newer file, which is harmless").
- **Code:** the wizard's own assets cannot be mixed up this way. `pages.asset`
  (`front/src/penguin_front/pages.py:214–224`) serves only the names of its own release and
  answers `404` ("this release has no such file") to any other. The docs design ignores the
  query. The reverse of the harmless case is not harmless. During a deploy's overlap, a page
  from the new front server can ask `docs.css?v=NEW` of the old one. The old server answers
  its old bytes under the new address, marked `public` and `immutable` for a year. The
  browser keeps them, and a shared cache in front of the service (the hosted address runs
  through Cloudflare) may keep them too.
- **Fix:** answer `404` when `v` is not this release's hash for the file, or put the hash in
  the file's name as the wizard's build does. Add a hostile-input test to `test_docs.py`.

### M5. The writers' brief tells writers untrue things and leaves out known limits

- **Spec:** design 252–254; details 685–687 ("Firefox and Safari are not tested").
- **Code and records:**
  - Safari is refused, not untested. `front/src/penguin_front/plain_pages.py:30` says "It does
    not work in Safari. Open this address in Chrome; Edge works …", and `pages.py:199` serves
    that page to every Safari user.
  - The 0.8 mm nozzle on the H2S makes every built-in profile fail at the Preview step
    (`docs/before-other-groups-overview.md:160–170`). The page list never says so. A user
    who chooses that nozzle meets this failure and finds no explanation in the documentation.
  - The brief does not carry the other rows of `docs/before-other-groups-overview.md:135–144`
    ("What is not proven"):
    - no send to the H2S through the new printer connector since stage 2;
    - a profile an Onshape group made, G-Flex PETG's among them, never printed;
    - Download and Put back from a file inside Onshape's panel only believed.
  - It also leaves out what [the H2S checklist](../../../guides/session-at-the-h2s.md) still
    lists as unseen:
    - a stop while the printer prepares or waits for a person;
    - a print that fails by itself;
    - an AMS beyond slot 1;
    - every case of a printer that cannot be connected to, and the last ending's forms,
      never seen at the H2S.

    Guides 4 and 7 (details 78–86, 107–125) describe these as facts.
- **Fix:**
  - Replace the brief's line with: Safari is refused with its own page, Chrome and Edge are
    the browsers, Firefox is untested.
  - Add the 0.8 mm limitation to `printer-models`, `settings-step` and `errors`.
  - Put the "What is not proven" table, and the checklist's unseen items, into the brief.
    Writers then describe what the product is designed to do, and do not promise what a
    printer was seen doing.

## Should-fix

### S1. Loading the pictures on every app start slows the whole front suite

- **Spec:** details 386 ("The pages and assets are read once at start, as the guide pages
  are").
- **Code:** `app.py:121` runs `guides.load()` inside `create_app`. The front suite builds an
  application for most of its about 2,230 tests (`front/tests/front_helpers.py:171`, `front`).
  The guide pages are 552 KB today. With up to 8 MB of pictures and 25 pages, every
  application build reads about 9 MB. Across the suite that is on the order of 18 GB of reads
  and allocation, probably far more than a few seconds. The suites are already past the
  owner's standard.
- **Fix:** read the folder once per process, kept by the module and keyed by folder, or read
  only an index at start and serve each file's bytes from a cache filled on first request.
  Measure the suite before and after, and record both figures in the build record.

### S2. A 32 px target makes the header taller than the mockup's

- **Spec:** design 161–166; details 420–421 ("a 32 by 32 px target").
- **Code:** the "PenguinSlicer" line is `display:flex; align-items:center`
  (`wizard/src/css/panel.css:25`). Its tallest item is `.pstat`, about 22 px (`panel.css:73`:
  a 16 px line, 2 px padding and a 1 px border). A 32 px button makes the line, and so
  `#wiz-header`, about 10 px taller. Everything under it moves away from the version 8
  mockup. The browser tests read the header's height
  (`tests_browser/test_layout_holds.py:185`, `look_printer.py:107`). The gear avoids this
  with negative margins (`css/config.css:13`, 20 px with `margin:-2px`).
- **Fix:** keep the line's height. Use a glyph of about 20 px with negative block margins, or
  a 32 px hit area drawn by a pseudo-element. Add a test in `test_help.py` that
  `#wiz-header`'s height is unchanged. At 320 px the line is tight: "PenguinSlicer", the
  "Not connected" word with the badge, and the icon need about 283 of the 292 px. Keep
  `test_printer_icon.py`'s 320 px checks (`clear`, `oneLine`) passing with the icon present.

### S3. "Help" already names two other things on the page

- **Spec:** design 26–30 and 159–199 (the terms "help icon", "help overlay", "help text").
- **Code:** the Layout and Preview steps already have question-mark buttons:
  - `#btn-layout-help` and `#btn-preview-help`, with class `help-btn` (`index.html:117`,
    `191`; `panel.css:254–260`);
  - popovers `.help-pop` (`#layout-help`, `#preview-help`);
  - the sentences `HELP` in `layout-sentences.js:30` and `result-sentences.js:26`.

  The design never mentions them. On the Layout step a user would see two "?" buttons with
  different jobs, and the code would hold `help-btn` beside `help-open` and `help-pop` beside
  `help-sheet`.
- **Fix:** name the existing ones (for example "the view's gesture tips") in the design and
  the code, and say how they relate to the new icon. Then either keep both on purpose, with
  `step-layout` and `step-preview` naming the gestures, or retire the old ones.

### S4. "Guide" names three different things

- **Spec:** design 20–24 (a **guide** is a documentation page of one kind).
- **Code and docs:**
  - `docs/guides/` still holds project guides: hosting, the session at the H2S, the Onshape
    panel setup, the review guides (design 337–338).
  - `CLAUDE.md` calls each component's `README.md` "its guide".
  - `CLAUDE.md` has a bullet "A guide for a person".

  After this change, "guide" means a kind of documentation page, a project document and a
  component's README.
- **Fix:** give the documentation page kind a name of its own (for example "task page"), or
  rename the project guides' folder. Either way, update `CLAUDE.md`'s two bullets.

### S5. The design invents `advancedOpen`, but the store already has `advanced`

- **Spec:** details 443–445 ("advanced settings sets `advancedOpen`") and 462.
- **Code:** the store's `advanced` is already set by `settings.js:423`, `settings.js:533` and
  `main.js:195`, where `step()` returns `'advanced'`. `configOpen` exists too
  (`config/area.js:24`, `132`).
- **Fix:** read `advanced`; add only `configScreen`. Make `help-choice.js` import the screen
  names (`FILAMENT_SCREENS`, `ADD_FILAMENT_SCREENS`, `HISTORY_SCREENS`, `ADD_DOWNLOAD_SCREEN`,
  `filamentIdOf` from `config/sections.js` and `config/for-download.js`) rather than writing
  `'profile_advanced'` and the others as literals.

### S6. A Node test cannot read the navigation test's lists

- **Spec:** details 723 (`help-choice.test.js`: "every screen of `sections.js` and of the
  navigation test's lists").
- **Code:** the navigation test's lists are Python:
  `tests_browser/test_config_area_navigation.py:341–350` and
  `tests_browser/config_screens_stage3.py:23–…`. The printers section's screens are
  `{list, printer, connector, pair, add}` (`config/printers/section.js:386`) plus
  `add_download`, which is added only for `printers` (`config/area.js:65`).
- **Fix:** hold the help table to the screens the code registers. Import the sections'
  `screens` keys in Node, through the section factories or an exported list, so there is one
  source. Or put the check in the wizard's pytest tools suite, which can read both. Do not
  parse Python from Node.

### S7. The documentation check would keep a second copy of the renderer's anchor rule

- **Spec:** details 372–375 ("The documentation check repeats these as checks so the suite
  holds them without the viewer") and rule 4 at 604–607 ("the anchor rule of the renderer").
- **Code:** the renderer is the owner's viewer, `/usr/local/bin/viewer-http`, whose
  `render_markdown` uses markdown-it with `mdit_py_plugins.anchors`
  (`viewer-http:111–140`). That plugin has its own slug and duplicate-numbering rules. A
  standard-library re-implementation is a second copy that will drift.
- **Fix:** have the check read anchors from the committed rendered pages (`id="…"` in
  `docs_pages/*.html`). The suite already holds those pages equal to their sources, so there
  is one rule, the renderer's. The same goes for links: resolve them against rendered ids.

### S8. The list of codes never shown would be a second copy of the contract

- **Spec:** details 609–613 (the codes never shown, "listed in the script with their
  reasons").
- **Code:** `contracts/error-report.md` already says this in its Note column:
  - line 152: `slice.cancelled`, "Never shown";
  - line 186: `front.too_many_reports`, "Never shown";
  - line 200: `onshape.still_reading`, "… never shows it";
  - line 237: the pairing codes.

  Two of the three named codes are "The service's" kind, so they fall outside "Can act on"
  anyway.
- **Fix:** derive the exclusions from the contract's Note column, a cell that begins "Never
  shown" or "Nothing:". Add one note for the pairing codes in the same form, so the contract
  is the only list.

### S9. Quoted sentences would match docstrings and log text

- **Spec:** details 593–602 (any string literal of six source trees, Python strings
  included).
- **Code:** Python docstrings are string literals, and so are log `why` strings and test-only
  text. `check_user_words.py:122–127` names the same six trees. A quote copied from a
  docstring ("A guide page is a document for people …", `guides.py:4`) would pass as "a
  sentence the product shows".
- **Fix:** take sentence patterns from the sentence sources only:
  - `wizard/src/**/*-sentences.js`, `sentences.js`, `service-words.js`;
  - the error modules' `message` and `remedy`, plus `plain_pages.py`;
  - the connector's screen lines;
  - the contracts.

  Drop docstrings (`ast.get_docstring`) and the first argument of any `log.write`. State the
  list in the details.

### S10. The check has no time figure, and its self-test plants faults in a copy

- **Spec:** details 583–586 ("`--self-test` plants one fault of each kind below in a copy";
  "it costs the whole suite one run").
- **Code:** the six trees hold 4.4 MB of `.py` and `.js`. Parsing all of them with `ast`,
  plus a JavaScript string scanner, takes seconds. Ten self-test kinds, each over a copy of
  the inputs, multiply that.
- **Fix:**
  - Self-test on a small fixture tree under `contracts/scripts/fixtures/docs/`, not on a copy
    of the repository.
  - Extract the sentence patterns once per run.
  - State a target, a second or two, and have `test_docs_check.py` print the check's time so
    drift is seen.
  - JavaScript strings: reuse the scanner `check_user_words.py` already has (around
    `_JS_WORD_RE`, line 468) rather than writing a second one.

### S11. The glossary rule will fire on ordinary words

- **Spec:** details 260–265 (terms include "step", "slice", "model", "filament", "profile",
  "instance", "configuration") and rule 7 at 624–625 (the first use of each term on every
  page links to the glossary).
- **Code:** none yet. "Step" ("each step"), "model" (an Onshape model) and "slice" (a verb)
  are common words, and a mechanical first-use rule would link them where they mean
  something else.
- **Fix:** match only the glossary's capitalised or multi-word terms, or require a link only
  where the writer marks the term. List the terms the rule enforces separately from the
  glossary's headings, and say which.

### S12. The narrative and test sweep is incomplete

- **Spec:** design 329–352; details 693–712 (Files).
- **Code:** places that must change and are not listed:
  - `wizard/src/sending.js:16`, `95`: imports and uses `PAIRING_GUIDE`.
  - `wizard/tests/user-words.test.js:279–285`: reads `docs/guides/how-to-pair-a-printer.md`
    and asserts `paragraphs.length > 30`. A "short pointer" fails it.
  - Wizard tests that pin guide addresses: `tests/printer-cases.test.js`,
    `printer-case-several.test.js`, `printer-connection-change.test.js`, `sending.test.js`,
    `send-choice.test.js`, `printer-status.test.js`, and
    `tests_browser/test_send_printer.py:385`.
  - `front/tests/test_rules.py:22–67` (`BUILT`, `BUILT_PHASE_3`, and `PAGE_FILES`, which must
    gain the `/docs` routes or the `no-store` test fails) and `:164` (the contract table's
    count, 55).
  - `front/tests/test_identity.py:120–150` (`NO_SIGN_IN` and the exact set it asserts).
  - `front/src/penguin_front/requests_timing.py:54` and `sentry.py:858` (`FIXED_PREFIXES`
    lack `docs`).
  - Sentry's routing table (`sentry.py`, `row_of` at 1069). The rows for `docs_page`,
    `docs_not_found` and `docs_lines_dropped` should send nothing.
  - `docs/architecture.md:458`, `805`, which link the moved guides.
  - `CLAUDE.md`'s bullet "A guide page" and the front row's "the guide page
    `/guides/printer-connector`".
- **Fix:** add these to the Files table and to design 329–352.

### S13. A renamed documentation page has no redirect story

- **Spec:** design 311–327 (New entities). Page ids are taken from titles.
- **Code:** an open tab keeps its wizard, with its help texts and `docs-links.js`, for as long
  as it runs (`reloading.js` reloads only at a quiet moment). A later rename of a page or
  heading sends those tabs, and any shared link, to a `404` or to the top of a page.
- **Fix:** state the rule in New entities. A page id or a linked anchor that is renamed gets a
  row in `REDIRECTS` (`docs.py`) for at least one release. The check fails when an id in the
  previous release's `docs-links.js` and help texts no longer resolves. This needs that
  release's file, kept as the slice service's `previous-release` target keeps its examples.

### S14. The pictures reuse look targets known to be broken

- **Spec:** details 577–579 (each picture's reach is "a reach of the existing look lists").
- **Code:** `CLAUDE.md` (wizard row) records:
  - `look-preview-step` and `look-final-fixes` "each stops before its last picture, cause not
    found";
  - `look-settings-step` and `look-panel-feedback` "still choose the filament as a list box
    and are believed broken".

  The pictures `slicing-card`, `preview-failure`, `settings-step` and `change-details` depend
  on those reaches.
- **Fix:** make fixing or replacing those reaches part of the build before the pictures are
  taken. Prefer the reaches of the passing walks (`test_stage3_walk.py`, `look-printer`,
  `look-configuration`).

### S15. Nothing says how the cold reader is kept from the repository

- **Spec:** design 295–303; details 639–645.
- **Gap:** an agent in this container can read the whole checkout, so "with no code, specs or
  repository" is not enforced. The design also does not say what the reviewer returns or
  what happens after fixes.
- **Fix:**
  - Copy the export into a scratch folder outside the checkout.
  - Brief the reviewer with only that path, forbidding reads elsewhere, and give it the
    audience sentence (has 3D printed, knows Onshape, new to PenguinSlicer).
  - Have it write numbered findings, each with page and paragraph.
  - After the fixes, run one second pass on the changed pages only, not an open loop.

### S16. The pages render from a file outside the repository, and the front's script writes the wizard's module

- **Spec:** details 352–365.
- **Code:** `render_guide.py:69–70` loads `/usr/local/bin/viewer-http` and
  `/usr/local/share/viewer`, so only a machine with the owner's viewer can render.
  `render_docs.py` in `front/scripts/` would also write `wizard/src/help/help-texts.js`. That
  is one component's script writing another component's source, while each component depends
  only on the contracts (`CLAUDE.md`, first paragraph).
- **Fix:**
  - Put the renderer beside the sources (`docs/user/render.py`) or in `contracts/scripts/`,
    and have it write both outputs.
  - Pin `markdown-it-py` and its plugins in a project's `pyproject.toml`, so the page HTML
    does not depend on the viewer.
  - Under the light look the viewer's head and stylesheet are not used anyway. Keep the viewer
    only for the dark choice.

### S17. The `petg-profiles` rewrite meets the words check head-on

- **Spec:** details 229–233 (rewritten, "keeping its anchors") and 298 (every anchor of the
  old page's headings).
- **Code:** `docs/guides/petg-profiles.md` rests on FRC evidence:
  - lines 3–12: "FRC Team 6238", "the team's Bambu Lab H2S", "across FRC";
  - a source link whose address is `…what-filaments-does-your-team-use-and-why/…` (line 12);
  - a defined evidence kind, "a **team's report**" (line 61).

  Rule 1 refuses "team" and "FRC" as whole words. A hyphen is a word boundary, so the URL
  fails too. The page has about 30 headings, and every anchor must survive the rewrite.
- **Fix:**
  - Say in the details how the evidence is described ("reports from robotics groups") and
    that link addresses are outside rule 1.
  - Or keep the citation's page title out of the address and link through the source's own
    short address.
  - Name which of the 30 anchors are kept (only those any link uses, which today is none),
    rather than all.

### S18. A claimed guarantee has no check behind it

- **Spec:** design 235–236 ("Every screen the configuration area's navigation test walks,
  and every step, has a help text and a section of a reference page").
- **Gap:** rule 9 (details 629–630) checks help texts only. No rule checks "a section of a
  reference page".
- **Fix:** add a coverage kind `screens` that reads the same registered screens as S6, or
  drop the claim from the design.

### S19. Tests: the browser and joined additions need bounds

- **Spec:** design 284–285; details 726–727.
- **Gap:** `test_help.py`'s list covers:
  - 3 widths × 3 surfaces;
  - press, Enter and Space;
  - Escape, × and the backdrop;
  - focus, Tab, and the help text of each step and of a configuration screen.

  Written as separate tests, that is dozens of page loads in a suite already past the
  standard. The help text of each step is the fast `help-choice.test.js`'s to show.

  The joined test's redirect half tests the browser's handling of a fragment over a `301`,
  not this code. A fast test that `Location` has no fragment shows what is ours.
- **Fix:**
  - Run `test_help.py` on one page per width and move between surfaces in it.
  - Check only one wiring case of the chosen text in the browser.
  - Drop the redirect from `together/tests/test_browser_docs.py`.
  - State each new browser test's expected added time.

## Notes

- **N1.** Details 417–418 say the list of ids not in the mockup "gains these six". The new ids
  are eight: `help-open`, `adv-help-open`, `cfg-help-open`, `help`, `help-title`,
  `help-close`, `help-body`, `help-foot` (`tests/page.test.js:96–97`).
- **N2.** `GET /docs/index` serves the contents page under a second address (details 382–384).
  Answer `404` or `308` to `/docs` so the page has one address.
- **N3.** `/guides/first-prints-on-a-new-model` redirects with its own fragment (details 297).
  A browser then drops an old link's fragment, so `#prints-that-help-the-most` and the other
  old anchors land at the section's top. No link in the code uses them today.
- **N4.** `MAX_FILAMENTS = MAX_PROFILES = 20` (`configuration_formats.py:43`) is a chained
  assignment. A rule-6 pattern of the form `MAX_FILAMENTS = (\d+)` matches nothing, which the
  check reports, as designed. Write the pattern for this form.
- **N5.** Name where the check reads the standings: `delivery/relay/penguin_delivery_relay/
  model_families.py:31`, `STANDINGS`. Name also the states "of before": `OF_BEFORE` in
  `wizard/src/printer-model.js:23`. The details say "every `model_standing`" and "those of
  before" without a source.
- **N6.** The contract examples make Alex Chen the signed-in user (`me.json`, "Alex Chen
  (you)" in the printer examples), while the scene makes Sam Rivera the user. Either swap the
  examples in the scene or make Alex Chen the worked example's user.
- **N7.** "Riverside Makers" is likely the name of real maker groups. Search for it before
  publishing, or choose a name less likely to belong to an existing organisation.
- **N8.** `make -C wizard docs-pictures CHECK=1` compares bytes. Chromium's version, the fonts
  and SwiftShader's 3D output differ between machines, so run on another machine it lists
  every picture. Say that CHECK must run with the pinned Chromium in the agent container, or
  compare with a small per-pixel tolerance. Also name who runs it: the one review of the whole
  change, as an item of its checklist (design 212–216 leaves it as a remembered step).
- **N9.** `docs.css` "taken from the wizard's palette" (details 359–360) copies the colours.
  Have the renderer read `panel.css`'s `#wizard` custom properties (`panel.css:7–11`) when it
  writes the stylesheet.
- **N10.** The help overlay is a top-layer `<dialog>`. Its widths come from the `@container
  wiz` queries (`panel.css:17`, `wizard.css:91`). `#wizard` fills the viewport
  (`inset: 0`), so the panel's width and the viewport's are the same, and `test_help.py` will
  show whether the container query applies in the top layer. Keep that width check in the
  test.
- **N11.** No help text covers the printer details (`#pstat-pop`), the Onshape group menu
  (`#group-pop`), or the state before sign-in. Pressing the icon with the printer details open
  shows the step's text. Say that this is intended.
- **N12.** A link with `from=help` that someone shares counts as "from help" in `docs_page`.
  This is acceptable for the purpose; say so where the line is defined.
- **N13.** Each full retake rewrites up to 8 MB of PNGs into git history, and the front image
  grows by about 8 MB. Both are acceptable at the stated budget. Writing only changed files
  (details 516–517) keeps history growth to the screens that changed.
- **N14.** "A help text … at most 180 words" against a dialog 420 px wide at 14 px holds about
  900 characters in its first screenful. 180 words overflow the first screen at 320 px. The
  body scrolls (details 426), so this is only a mismatch with "one screenful".

## Verified and found sound

- **Public access.** `/guides/<guide>` is served without sign-in today (`guides.py`). The
  framework's no-sign-in exceptions are a list a test holds (`test_identity.py`), so `/docs`
  can join it. `from_wizard.check` (`from_wizard.py:38–60`) checks only methods other than
  `GET` and `HEAD`, so `GET /docs` needs no mark. `not_offered` (`app.py:206–218`) refuses a
  doubled slash and `%2f` before any docs handler runs. `every_answer` (`app.py:243–249`)
  sets `no-store` unless `penguin_page_file` is set (`answers.py:16`), so the docs routes can
  set their own caching. `identity.extend_cookie` sets a cookie only after
  `identity_or_none` ran, which a docs handler never calls, so "sets no cookie" holds.
- **The framing rule.** The wizard's policy (`pages.py:40–45`) lets Onshape frame the wizard.
  Docs pages would carry their own `frame-ancestors 'none'`, as the guide pages do
  (`guides.py:25–27`). Opening in a new tab is how the existing links already work
  (`config/printers/dom.js:21–22`, `printer-icon.js:163`, `send-step.js:171`). It is believed,
  not seen, inside Onshape, as the design says (design 305–309).
- **Old links.** Every link the code uses today resolves under the redirect table:
  - `outage-model.js:30–34` (absolute hosted address, three anchors);
  - `config/printers/section.js:31–37` (start, moving, two `bambu-lab-printer-ready`
    anchors);
  - `send-choice.js:223–233` (five family anchors and `which-models-penguinslicer-sends-to`);
  - `printer-model.js:29–30` (GitHub, how to pair, and the update anchor).

  Every anchor is in the details' table at 295–296. The printer connector prints no guide
  address (`delivery/connector/penguin_delivery_connector`: no URL but the server's own), so
  a running connector is unaffected.
- **Asset base names.** `help-overlay.js`, `help-choice.js`, `help-texts.js`,
  `docs-links.js`, `help-sentences.js` and `help.css` collide with no file under
  `wizard/src`. No existing export named `HELP_TIP`, `HELP_CLOSE`, `HELP_KIND` or `HELP_NAME`
  enters `sentences.js`'s `export *`. The existing `HELP` and `HELP_LABEL` live in files that
  are not star-exported.
- **Where the icon goes.** `#wiz-header .brand-row` (`index.html:27–29`) holds the brand
  (`flex:1; min-width:0`) and `#pstat`. Advanced settings and the configuration area each have
  their own `.brand-row.adv-brand` (`index.html:231`, `247`). None of them is the
  configuration area's band (`#cfg-band`, line 248) or the gear's line (`#config-status`),
  so the icon does not collide with the gear or the band. `panel.css` stays untouched if the
  icon's style goes in `help.css`.
- **What the check reads.** Each of these is readable where the details say:
  - the contract's "Every code and its kind" tables (`error-report.md:119–290`);
  - `CASES` and `NEEDS_RESTART` (`outage-model.js:16–23`);
  - `PRINTER_STATES` (`printer-model.js:19–22`);
  - `MAX_INSTANCES` (`geometry/constants.js:9`);
  - `FILAMENTS_MAX` (`filament-model.js:32`);
  - `NOZZLES_MAX` (`printers-model.js:18`);
  - `NEWS_WINDOW_H` (`page-constants.js:91`);
  - `CONTRACTION_RE`, `RETIRED_PHRASES`, `NOT_THE_CONNECTORS_WORDS` and `GROUP_RE`, exported
    by `check_user_words.py` (lines 83, 96, 115, 129).

## Per-lens dispositions

1. **Identity and entities.** Findings: S13 (page ids and anchors come from titles, and there
   is no rename story). The design's "New entities and identifiers" section exists and lists
   routes, page ids, help ids and lines. Help ids and line names are internal and durable
   enough. No new id grammar beyond the page-name pattern, which reuses the guide pages'
   `NAME`.
2. **Single source of knowledge.** Findings:
   - S7: the anchor rule copied into the check;
   - S8: the never-shown codes copied from the contract;
   - S5: screen ids written as literals;
   - S6: the navigation lists read across languages;
   - N9: the palette copied into the stylesheet.

   The reading order, the glossary list, `REDIRECTS`, the help texts' hashes and the model
   families held to `MODEL_FAMILIES` are single-sourced or derived and guarded.
3. **State and caching.** Findings: M4 (a cache poisoned during the overlap) and N8 (picture
   staleness is a remembered step). `helpOpen` and `configScreen` are in-memory page state,
   tolerant of loss. The docs line limiter is per process and tolerant. Pages are derived
   from committed sources, guarded by recorded hashes. No concurrency issue: every page is
   read-only.
4. **Config, secrets and environment.** Pass with one note. No new secret, environment
   variable or setting outside code. `DOCS_LINES_PER_HOUR` is a constant. Relative links
   replace the hard-coded hosted address in `outage-model.js`, which removes a
   site-describing fact from code. `robots.txt` is unchanged.
5. **Layering and placement.** Findings: S16 (the front's script writes the wizard's module,
   and the renderer depends on a file outside the repository). The trust boundary is stated:
   `/docs` is deliberately outside sign-in, as `/guides` was. The design demands no outside
   system be configured; the new tab inside Onshape is stated as believed.
6. **Succession.** Findings: S12 (the sweep misses code, tests and documents), S17 (the
   rewrite's anchors). The old routes are retired into redirects, and `render_guide.py` and
   `guide_pages/` are removed. The redirects have no sunset condition. That is acceptable
   for public addresses, but say it.
7. **Vocabulary and naming.** Findings:
   - S3: "help" already names the view's popovers;
   - S4: "guide" names three things;
   - S5: `advancedOpen` against the existing `advanced`.

   User-facing words otherwise reuse the code's: Onshape group, printer connector,
   configuration area, printer details.
8. **Security invariants.** Touches the stated posture; no invariant is broken once M3 is
   fixed.
   - M3: a public page could carry identifying text from the fakes.
   - The pages run no script and set no cookie.
   - The policy has `frame-ancestors 'none'`, `nosniff` and `no-referrer`.
   - The help overlay draws text only, through `telling.js`.
   - The new lines hold no address, user or cookie.

   No careless serialisation, error passthrough or new outbound channel (the lines go to the
   existing log and route nowhere in Sentry once S12's rows are added). The owner should see
   that `/docs` is a new public surface, the second after `/guides`.
9. **Proportionality.**
   - Real but cheap to fix: M1, M2, M4.
   - The quoted-sentence check (S9, S10) is the costliest mechanism. Keep it, but restricted
     to the sentence sources, with a fixture-based self-test and a time figure.
   - The hourly cap on docs lines is cheap and stops a crawler from flooding the log; keep it.
   - The ETag and recorded-input machinery is cheap; keep it.
   - Costs the owner should see: one remembered step (CHECK=1 at review, N8); the renderer
     needing the viewer or a pinned Markdown library (S16); the joined test's added seconds
     and the browser tests' (S19); and two content reviews, which the owner asked for.
   - No mechanism here defends against a principal.
