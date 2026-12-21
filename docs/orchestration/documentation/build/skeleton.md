# Build record: the unit `skeleton`

The first unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md),
built Mon 2026-12-21 directly on the integration branch `feature/docs-site`, alone. Everything a
later unit reads about the formats, the marks and the commands is in
[docs/user/README.md](../../../user/README.md); this record says what was built, what was
settled, and what each later unit must know.

## What was built

- **The `docs/user/` project:** `pyproject.toml`, `uv.lock` (the test tools only), `Makefile`
  with `install`, `test`, `render`, `render-check`, `stub-pictures` and `export` (which says
  `export.py` is not built yet and exits 1 until `serving` writes it).
- **`docs/user/render.py`, whole:** the page dialect and the help text dialect with every
  refusal, the anchors plugin's ids, the generated table of settings, the recorded inputs, the
  asset addresses by hash, `docs.css` from `panel.css`, the help texts' module, `published.json`
  only growing, the render check, removal of a removed source's page, and grey stub pictures.
- **The shared data files:** `order.json`, `redirects.json`, `published.json` (seeded with the
  33 addresses of the details' tables), `pictures.json` (39 pictures, `reach` empty).
- **26 page stubs** (`docs/user/pages/*.md`) and **18 help text stubs** (`docs/user/help/*.md`),
  all rendered: `front/src/penguin_front/docs_pages/*.html`, `assets/docs.css`,
  `assets/pictures/*.png` (39 grey stubs), `wizard/src/help/screen-help-texts.js`.
- **`docs/user/README.md`.**
- **The contracts:** "To be built: the user documentation" at the end of
  `contracts/wizard-front-server.md` (the `/docs` routes, the asset route, the four redirects,
  the page the steps link to, the two help lines), the examples
  `contracts/examples/to-be-built/wizard-front/report-failure-screen-help-opened.json` and
  `report-failure-screen-help-link-followed.json` with their rows in
  `contracts/examples/to-be-built/README.md` and a paragraph in `contracts/README.md`; and the
  two rows `delivery.already_paired` and `delivery.unpair_while_printing` in
  `contracts/error-report.md` with the Note "Never shown: no relay of now sends it ...".

## Choices settled that the spec or plan left open

1. **The Markdown library is pinned by the renderer, not by `uv.lock`.** mdit-py-plugins is not
   in the shared uv cache and markdown-it-py's cached wheel was not usable by `uv sync
   --offline`, so installing either would have reached the package index, which the brief
   forbids. The agent container's system Python 3.12 carries markdown-it-py 3.0.0 and
   mdit-py-plugins 0.4.0 (Debian's packages), so `make install` makes `.venv` with the system
   packages visible and `render.py` refuses to parse with any other version (`PINNED`,
   `check_versions`). The anchors plugin itself is used, as the design asks.
2. **Anchors on `#`, `##` and `###` headings** (`anchors_plugin(min_level=1, max_level=3)`); the
   default slug of the plugin, the one the old guide pages' anchors were made with.
3. **Asset addresses are flat:** `/docs/assets/<name>.<hash12>.<ext>` for both `docs.css`
   (folder `assets/`) and each picture (folder `assets/pictures/`); a picture is never named
   `docs`. Identical stub pictures share one hash, which is harmless: the hash rule is per name.
4. **The recorded inputs' formula** (README, "What the renderer writes"), with one part beyond
   the design's list: `next`, the next how-to page's title line, since that title is printed on
   the page's last line. Its one definition is `render.recorded_inputs(root, page)`, standard
   library only.
5. **"Read more:" names the page's title without a how-to page's number**
   ("Read more: Set up a printer"), and the renderer refuses other words.
6. **A help text's link** is checked against the target page's anchors, and its address is
   added to `published.json` as `<page>` or `<page>#<anchor>`.
7. **`docs-links.js`'s address form:** each address is a string literal `/docs/<page>` or
   `/docs/<page>#<anchor>` (or `/docs`); the renderer reads exactly those into
   `published.json`. The seeded addresses cover every link the details' table moves, among them
   `set-up-a-printer` (no anchor) for "How to pair a printer" and
   `run-the-printer-connector#bringing-the-printer-connector-up-to-date` for "How to update it".
8. **`redirects.json`'s shape:** `guides` rows `{from, to, anchors}`; `docs` rows `{from, to}` as
   `<page>` or `<page>#<anchor>` (none yet). A page row of `docs` is one the front server
   answers with a redirect; an anchor row only resolves a published address.
9. **`order.json` also holds `glossary_terms`** (the 27 terms), so the check's glossary rule has
   its list in the one file.
10. **The generated settings table:** a `###` heading `<section>: <group>` per section and group
    (ids such as `quality-layer-height`), columns Setting (the `full_label` where the table has
    one), Unit (`%` for the percent form), Values ("0 to 1000, whole numbers", "0 or more",
    "more than 0", ", or a percentage", ", or <nil label>", or the choices' labels), Nozzle
    ("Follows the nozzle", "Set per flow"), and the explanation after "Orca Slicer:". Orca's text
    is spliced in as Markdown with every ASCII punctuation character escaped, so a pipe or a tag
    in it is drawn as itself.
11. **Coverage marks and figure comments stay in the rendered page as HTML comments**, so the
    check may read them from either the source or the page.
12. **The stubs carry a heading for every section the details name for their page**, and README
    makes those anchors the agreed ones across units: a writing unit keeps every anchor of its
    stub and links into another unit's page only at a stub's anchor or its top. Without this the
    renderer, which refuses an anchor the target lacks, would block every cross-unit link.
13. **The stubs carry their pictures** as `pictures.json` lists them, so "every picture used
    exists and every picture is used" holds from the start. `pictures.json`'s `pages` is not
    enforced by the renderer (it reads `name` and `width` only).
14. **The figure keys** of the limits page: `max_instances`, `max_parts`, `part_bytes`,
    `sliced_file_bytes`, `sliced_file_kept_h`, `filaments_max`, `profiles_max`, `name_chars`,
    `nozzles_max`, `printers_per_connector`, `connectors_max`, `history_kept`, `news_window_h`,
    `part_wait_h`. Constants seen while choosing them, for `check`'s `FIGURES` (not confirmed for
    every row): `MAX_INSTANCES` (wizard/src/geometry/constants.js), `FILAMENTS_MAX` and
    `NAME_MAX` (wizard/src/config/filaments/filament-model.js), `NOZZLES_MAX`
    (wizard/src/config/printers/printers-model.js), `NEWS_WINDOW_H` and `SLICED_FILE_KEEP_S`
    (wizard/src/page-constants.js), `PLATE_UNUSED_H` (wizard/src/storage.js), `KEPT_ENTRIES`
    (front/src/penguin_front/configuration_history.py), `MAX_FILAMENTS = MAX_PROFILES = 20` and
    `MAX_NAME_CHARS` (front/src/penguin_front/configuration_formats.py).
15. **The error report's "Never shown" note is in the body table, not under "To be built"**: it
    describes the code as built (no relay of now sends those two codes, as the paragraph above
    the table already said), so it is no shape to build, and the check can read it at once.
16. **The help lines' field forms** in the contract: `help` lower-case letters, digits and
    hyphens, at most 40 characters; `docs_page` a page id without anchor, at most 64; the front
    server checks the form, not a list of ids, so a new help text needs no front server change.
17. **The missing-page page's title** is "Page not found", its sentence the details' "There is
    no documentation page at this address." with a link to the contents.

## What later units must know

- **Everyone:** the agent container's global gitignore ignores every `build/` folder, so a build
  record is committed with `git add -f docs/orchestration/documentation/build/<unit>.md`
  (`git status` does not show it otherwise).
- **Everyone:** run `make -C ROOT/docs/user install`, then `render` and `render-check`. The
  renderer prints every fault at once as `<file>:<line>: <what>` and writes nothing on a fault.
  Render touches every page's output, but only the files whose bytes changed are written, so a
  unit's diff holds only its own pages unless it changed something shared (stop then).
- **`serving`:** pages are `front/src/penguin_front/docs_pages/<page>.html`; assets
  `docs_pages/assets/docs.css` and `docs_pages/assets/pictures/<name>.png`, both addressed flat
  under `/docs/assets/`. The address hash is `hashlib.sha256(bytes).hexdigest()[:12]`. The meta
  is `<meta name="penguin-docs-inputs" content="<64 hex>">`; load `docs/user/render.py` by path
  (`importlib.util.spec_from_file_location`) and call `render.recorded_inputs(CHECKOUT, page)`;
  it needs only the standard library. `redirects.json`'s `guides` rows are the four redirects;
  `index` and `not-found` are page ids served only as `/docs` and the 404 body. The models list
  is under `## Which models PenguinSlicer sends to` of `docs/user/pages/printer-models.md`, the
  same lines as the old guide, and the family headings are the old `###` headings.
- **`help`:** `wizard/src/help/screen-help-texts.js` exports `SCREEN_HELP_TEXTS` as README says;
  `href` is `/docs/<page>` or `/docs/<page>#<anchor>`, with no query, so the overlay adds
  `from=help` before the fragment. Write `docs-links.js`'s addresses as `/docs/...` string
  literals; every address the details' table moves is already in `published.json`, so a render
  after `docs-links.js` lands changes nothing, unless a link names an address not in that table
  (then stop and report).
- **`pictures`:** `pictures.json` is `{about, pictures: [{name, shows, width, pages, reach}]}`;
  fill `reach` only. The stubs are 960x600 (480 wide) and 640x400 (320 wide) grey PNGs.
  Do not render the pages; merge last (the plan's "Order").
- **`check`:** the 18 help texts' screen keys are distinct and cover every screen the details
  list; coverage marks are not in the stubs yet (the writing units add them). `order.json`
  carries `glossary_terms` and `enforced_terms`; the glossary stub has a `##` heading for each
  term (ids such as `printer-status-icon`, `high-flow`). The two pairing codes' rows begin
  "Never shown".
- **The writing units:** keep each stub heading's anchor; link to other units' pages only at
  stub anchors. `advanced-settings` already holds the generated part under
  `## Every setting you can change`.

## Figures measured

On the agent container (aarch64 Linux), Mon 2026-12-21:
- `render.py --check` over the whole tree: 0.31 s, 32 MB peak.
- The rendered stubs: 26 pages, the largest `advanced-settings.html` at 142,952 bytes (the
  generated table: 54 `###` headings, 435 settings); the help texts' module 8,938 bytes; the 39
  stub pictures 50,983 bytes together (1,321 bytes each at 480 wide).

## Tests added, and the suites run

- `docs/user/tests/test_render.py`: 61 tests (with parameters), each over a tree of its own
  under `tmp_path`: headings' ids made unique, links rewritten, pictures as sized `<img>` at
  their hashed address, tables and code, the how-to number with first and last lines, the
  contents page's title, marks kept as comments, no script, the generated table and its
  escaping, 17 refusals of the page dialect each naming its line, a picture not taken, a
  redirect's missing anchor, every fault at once, the help module's runs and link, no markup in
  runs, 16 refusals of the help dialect and budget, recorded inputs (pictures, the settings
  table, the next title), `docs.css` from `panel.css` and its refusal, `published.json` growing
  and not rewritten, the render check, a removed source's page, a faulty run writing nothing,
  stub pictures, the version pin.
- `make -C docs/user test`: 61 passed in 0.56 s.
- `make -C front test`: 5,020 passed in 55.2 s.
- `make -C wizard test`: Node 2,320 passed, tools 413 passed.
- `make -C onshape test`: 103 passed, and the five contract scripts ok.
- The contract scripts by hand: `check_user_words.py`, `check_to_be_built.py`,
  `check_no_old_name.py` and their `--self-test`, `make_nesting_plates.py --check`,
  `make_settings_bounds.py --check`: all ok.

## Found wrong in the spec or the plan

- **The plan's pin in `pyproject.toml`** could not be met without the package index (choice 1);
  the plan's sentence now points to the README's "The environment".
- **Merge order** the plan did not state: `serving` must merge before `howto` and `ref-more`
  (the old guide tests read the guides they remove), and `pictures` must merge last with a
  render at once, since new pictures make every page that shows one stale against `serving`'s
  recorded-inputs test, and `pictures` may not render pages it does not own. Added to the plan's
  "Order".
- **Owners table gaps, not two writers:** `contracts/README.md` and
  `contracts/examples/to-be-built/README.md` had no owner (added to the contracts row), and
  `front/tests/test_deploy_check.py`, which Verification gives `serving`, was missing from
  `serving`'s Files (added). No shared file had two writers.
- **Cross-unit anchors** were unowned: a writing unit's link into another unit's page would be
  refused by the renderer until both merged. Settled by choice 12.

## Not finished

Nothing of the unit's list. `make -C wizard install` ran its `install-browser` step, which found
the pinned Chromium already present and downloaded nothing.
