# Build record: the unit `documents`

The last unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md),
built Mon 2026-12-21 on `build/doc-documents`, from the integration branch with every other unit
merged (after [`join`](join.md)). It writes the documents that ship with the code and moves the
contracts' shapes out of "To be built". It touched no documentation source, rendered output,
help text or picture.

## What was done

- **The contract's shapes into its body.** In
  [the wizard and the front server](../../../../contracts/wizard-front-server.md): the four
  `/docs` routes in "The requests at a glance" with the phase `documentation`, and among the
  requests that need no sign-in; the section "To be built: the user documentation" is now "The
  user documentation" in the body, with the answers as built (the one-segment rule for the
  missing page, the trailing slash and deeper paths, the weak `If-None-Match`, `no-store` on an
  asset's `404`, the help lines' limits of 40 and 200 an hour, the page's budget of four a
  minute); the old section "`GET /guides/<guide>` — a guide page" removed; "The guide page the
  steps link to" renamed "The documentation page the steps link to" with the relative
  addresses. The two help-line examples moved from `examples/to-be-built/wizard-front/` to
  `examples/wizard-front/`, the folder emptied and its README's table left without rows;
  [contracts/README.md](../../../../contracts/README.md) says no contract has a "To be built".
- **The tests that read those sections:** `front/tests/test_rules.py` counts 59 rows (55 and the
  four routes), holds the rows of phase `documentation` equal to `BUILT_DOCS`, and reads the
  routes from the body (`as_built`) instead of "To be built"; `front/tests/test_reports.py` and
  `wizard/tests/reports.test.js` read the moved examples. Comments citing the old heading in
  `docs.py`, `guides.py`, `reports.py`, `test_docs.py` and `wizard/src/reports.js` updated.
- **The redirects' sentence** "which the front server reads at its start", untrue for the hosted
  image (the `serving` record's choice 1), now says the rows are written in the front server's
  code as well and held equal to `docs/user/redirects.json` by a test.
- **Components' documents:** `front/README.md` (a section "The documentation site", the deploy
  check's sentence, the phase list, the opening paragraph) and `front/README-details.md` ("Guide
  pages" replaced by "The documentation site", the help lines under the page's reports, the
  deploy check's step `docs`, "The user documentation" under "By phase", the opening list, the
  signed-in exceptions); `wizard/README.md` (a section "The help icon and the help overlay"
  beside the header, the view tips named apart, the help lines, the links in one place, the
  pictures command, the phase lists; every link to the pairing page on GitHub and to the guide
  pages moved) and `wizard/README-details.md` (the same section with the code's names, figures
  and tests, the help lines, `docs-pictures` among the targets, items 27 and 28 under "By
  phase", the opening list, every `PAIRING_GUIDE`-on-GitHub sentence corrected);
  `together/README.md` (the eighteenth test, the day's figures) and the comment of
  `together/Makefile`; `deploy/README.md` (the deploy check's step `docs`);
  [docs/user/README.md](../../../user/README.md) (how a page or help text is changed, rendered,
  checked and shipped; the pictures command; the documentation check's rules and sources as
  built; the build-time rule on `published.json` turned into the standing one).
- **CLAUDE.md:** the documentation check beside the contracts' five scripts; the rows of
  `front/`, `wizard/`, `together/` and `deploy/`; a row for `docs/user/`; under "Deploying and
  reading production" the documentation page's and the pictures' rules in place of the guide
  page's, and the owner's guides kept apart; eight gotchas (below).
- **The plan** ([penguin-slicer-plan.md](../../../plans/penguin-slicer-plan.md)): the user
  documentation built, not yet shipped, in the short answer, "Where things stand", "The
  documents" and the opening of "The phases"; backlog entries (below); links to the removed
  guides moved.
- **Links to removed guides** moved to the documentation sources (`docs/user/pages/*.md`) in
  `README.md`, `delivery/README.md`, `delivery/README-details.md`, `docs/architecture.md`,
  `docs/before-other-groups-overview.md`, `docs/guides/session-at-the-h2s.md` and the plan; the
  hosting guide's table of the deploy check gains `docs`.

## Choices settled

1. **The routes' phase is the word `documentation`** in the contract's table, as the stages use
   `stage 1`; the asset route's row is `/docs/assets/<file>`, the path Flask registers, with
   `<name>.<hash>.<ext>` said in its cell.
2. **The help lines stay in the contract's section "The user documentation"** with the routes,
   rather than under "The page's reports about itself", as stage 3's `config_file_chosen` stayed in
   its own section.
3. **Links to a documentation page from a project document go to its source**
   (`docs/user/pages/<page>.md#<anchor>`), a file in the repository that a Markdown viewer opens,
   at anchors that `published.json` or the stubs fixed.
4. **"Help lines"** is the name used everywhere for `screen_help_opened` and
   `screen_help_link_followed`, as the design names them, never "help notes".
5. **The review guides of earlier phases** (`docs/printer-review-guide.md`,
   `docs/phase-2-feedback-review-guide.md`, `docs/guides/printer-after-first-prints-review-guide.md`)
   and the dated plans are records of their day and were not rewritten; their links still resolve
   (`how-to-pair-a-printer.md` stays as the pointer).

## Backlog entries added to "Known future work"

- **The help overlay inside real Onshape's panel**, with the three log lines that will show it.
- **The documentation open to search engines** and **The documentation pages' look**, the owner's
  two choices with their backing from the design.
- **More pictures in the documentation**: the printer connector's window, the Connect page in
  Onshape's panel, the view tips' box open.
- **A plate's nozzle chosen before the printer's first report**, the page's fault `join` found
  behind the two failing printer walks, for the owner to decide.
- **The pictures' manifest served among the documentation's assets** (found here, below).
- **The suites past a few minutes** extended with the join's figures, no second entry.
- The entry on the printer connector's guide page renamed to its documentation page, its sentence
  "A wider documentation site ... is not asked for yet" removed.

## Gotchas promoted to CLAUDE.md

The container's global gitignore hiding `build/`; Chromium not keeping Tab inside a modal
dialog; `title` turned into `data-tip`; the hosted image holding only `front/`; the pictures to
retake after a header change and the render after them; the check's sources found by rule; the
bare "beside it"; the Markdown library pinned by `render.py` from the system Python.

## Found untrue or open

- **The front server serves the pictures command's `manifest.json`** at
  `/docs/assets/manifest.<hash>.json`: `docs._read` takes every file of `assets/pictures/` whose
  suffix is in `pages._KINDS`, `.json` among them, so `docs.load()` holds 43 assets, not 42. No
  page names it and it holds only sizes and hashes; recorded in the backlog, and
  `front/README-details.md` describes it as built. Not fixed: front server code is no file of this
  unit.
- `docs/user/Makefile`'s `export` target still carries the message "export.py is not built yet;
  the unit serving writes it", now dead; left, as the file is `join`'s.
- Anchors already missing before this unit, in `docs/printer-review-guide.md` (four into
  `session-at-the-h2s.md`, two into `delivery/README.md`): a review guide of its day, left.

## Suites run

On this branch, Mon 2026-12-21, the agent container shared with other sessions:

- `make -C front test`: 5,252 passed in 245.7 s. The join measured 58.4 s for the same count; the
  difference is believed to be the machine's load (other builds running), not this unit's change,
  which touched two tests' readings only. Not confirmed on a quiet machine.
- `make -C onshape test`: 103 passed; the five contract scripts ok.
- `make -C docs/user test`: 80 passed.
- `node --test` of `wizard/tests/reports.test.js` and `user-words.test.js`: 51 passed (the full
  wizard suite was not run: only these two read what this unit moved).
- `check_no_old_name.py`, `check_to_be_built.py`, `check_user_words.py`, `check_docs.py`: ok.
- A link check of every Markdown file this unit changed, this record included (each relative
  link's file, and for a `.md` target the heading's anchor or an `<a id>`): every link resolves.
  It was a script in the scratch folder, since removed.
