# Build record: the unit `serving`

A parallel unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md),
built Mon 2026-12-21 on `build/doc-serving`, from the integration branch at `b59042ca` (the
skeleton). It serves the documentation site from the front server, turns the old guide pages into
redirects, gives the help lines their own limit, adds the deploy check's docs step and writes the
export.

## What was built

- **`front/src/penguin_front/docs.py`** (new): `GET /docs`, `GET /docs/` (`308` to `/docs`),
  `GET /docs/<page>` and `GET /docs/assets/<name>.<hash>.<ext>`.
  - The folder `docs_pages/` is read once per process (`docs.load`, a module-level cache keyed
    by the folder's resolved path), pages and assets into memory (26 pages and 40 assets,
    53 kB with the stub pictures); every application of a process shares it.
  - A folder without `index.html` or `not-found.html`, a missing folder, or two assets of one
    plain name stop the start with `DocsUnusable` (a `SettingError`, setting `docs_pages`),
    naming the folder: the start's `start_refused` line says it.
  - Every answer: `nosniff`, `Referrer-Policy: no-referrer`; no sign-in read, no cookie set
    (the cookie is never opened, so a cookie due to be extended is not extended here).
  - A page: `text/html; charset=utf-8`, the page policy `docs.CSP`, `Cache-Control: no-cache`,
    a strong `ETag` (first 32 hexadecimal characters of the page's SHA-256), `304` to a
    matching `If-None-Match` (weak comparison, a list, or `*`), through `page_file`.
  - An asset: only under the first 12 hexadecimal characters of its file's SHA-256 in this
    release, kind from `pages._KINDS`, `Cache-Control: public, max-age=31536000, immutable`;
    every other hash, case, kind, bare name, `..`, `%2e` or deeper path `404`
    `front.no_such_request` with `no-store`.
  - A missing page: `404` with `not-found.html` (policy, `no-cache`, no `ETag`) and one line
    `docs_not_found` (`asked`: the name with each character outside `[a-z0-9-]` as `?`, cut
    at 64). `/docs/index` and `/docs/not-found` are missing pages. Not an `error` line.
  - `docs_page` (`page`, `from`: `help` only for the exact query value `from=help`, else
    null) for each page answered `200` or `304`. Assets and redirects write no line.
  - `DocsLines`: `docs_page` and `docs_not_found` together at most `DOCS_LINES_PER_HOUR`
    (600) per hour of the clock; the rest counted; one `docs_lines_dropped` (`count`) when the
    hour has ended, written by the round (`Every`, `DOCS_LINES_ROUND_S` 60 s, in
    `ctx["loops"]`, named `docs_lines`) or by the next line, and at the stop
    (`ctx["at_drain_end"]`).
  - `MOVED`: the pages moved inside `/docs` (`redirects.json`'s `docs` page rows, none yet),
    answered `301` with a day's cache.
- **`guides.py`**: only the four redirects (`REDIRECTS`), `301`, `Location` exactly the row's,
  `Cache-Control: public, max-age=86400`, `nosniff`, `no-referrer`; any other name `404`
  `front.no_such_request`.
- **`app.py`**: the per-`create_app` read of the guide pages removed; `docs` registered before
  `guides`.
- **`reports.py`**: `screen_help_opened` (`help`, `in_onshape`) and
  `screen_help_link_followed` (`help`, `docs_page`) in `WHAT`, `WHAT_KINDS` as notes, their
  fields checked (`help` `[a-z0-9-]{1,40}`; `docs_page` a page name of at most 64), and their
  own family of limits: `SCREEN_HELP_LINES_PER_PAGE_PER_HOUR` 40 and
  `SCREEN_HELP_LINES_PER_USER_PER_HOUR` 200, sliding over an hour, a refused line not counted,
  the page's use given back when the user's limit refuses. Refusal `429`
  `front.too_many_reports`, detail "more than 40 help lines from page … in an hour".
- **`requests_timing.py` and `sentry.py`**: `docs` among `FIXED_PREFIXES` (`guides` kept, for the
  redirects); `docs_page`, `docs_not_found` and `docs_lines_dropped` routed `NONE`.
- **`deploy_check.py`**: the step `docs` after `signed-out`, before `joints`.
- **Removed:** `front/scripts/render_guide.py`, `front/src/penguin_front/guide_pages/`,
  `front/tests/test_guides.py`, `front/tests/test_guide_models.py`.
- **`docs/user/export.py`** (new), with `docs/user/tests/test_export.py`.

## Choices settled that the spec or plan left open

1. **The redirect rows are written in the front server's code as well as in
   `redirects.json`** (`guides.REDIRECTS`, `docs.MOVED`), and `test_docs.py` holds them equal.
   The front server's image copies only `front/` (and the relay, the connector and the
   wizard's build), so a front server reading `docs/user/redirects.json` at start would fail
   hosted; adding a `COPY` to `front/Dockerfile` (not this unit's file, and an image that
   cannot be built here) was the alternative. The contract's sentence "which the front server
   reads at its start" needs `documents` to say this instead.
2. **The ETag** is the first 32 hexadecimal characters of the page's SHA-256, strong; `304`
   uses the weak comparison of `If-None-Match`, as the HTTP rules give it.
3. **Only one path segment is a missing page.** `/docs/<name>` answers the HTML missing page;
   `/docs/a/b` and `/docs/print-parts/` (trailing slash) answer the front server's ordinary
   `404` `front.no_such_request` JSON, as any other path no route matches.
4. **The hour of the lines' limit is the clock's hour** (`floor(now / 3600)`), not a sliding
   hour: one count, one `docs_lines_dropped` per hour at most, and the round only looks
   whether the hour changed.
5. **The help lines' refusal** is `429` `front.too_many_reports`, the reports' own code, which
   the page already drops.
6. **The deploy check's docs step** reads the first `href` or `src` under `/docs/assets/` of
   the contents page (its stylesheet, as rendered) and asks it. It fails on a status other
   than `200`, a policy other than `docs.CSP`, a page of another version, no asset named, or
   an asset without the year-long cache.
7. **The export leaves out the missing-page page**: it is not in the contents or the reading
   order, and a cold reader would meet a page that says nothing. It creates `OUT` when absent,
   and refuses an existing folder that is not empty, or any page whose address cannot be
   rewritten (an asset under a hash that is not its file's, a page not exported, an address
   neither `/docs` nor `https://`), naming each, before anything is written.
8. **`help-texts.txt`'s form:** for each help id in sorted order, `<help id> (screens: <keys>)`,
   the title, each paragraph, each bullet as `- …`, then `<link text> (<href>)`.

## What `join` and the orchestrator must know

- **The export:** `make -C docs/user export OUT=<folder>` (the skeleton's target, calling
  `export.py --out`). It writes `index.html`, the 24 other pages, `assets/docs.css` and every
  picture under `assets/` by its plain name, `READING-ORDER.txt` and `help-texts.txt`. For the
  cold reader, remove `help-texts.txt` from the copy. `test_export.py` fails if any exported
  page holds `github.com/6238`, an absolute path of the checkout or `docs/specs`: a writing
  unit linking the repository will see `make -C docs/user test` fail (the design: "no address
  of the repository").
- **The deploy check's new step prints**, when well:
  `ok    docs: GET /docs answered 200 under the page policy; GET /docs/assets/docs.<hash>.css answered 200 with a year's cache`.
  Failing, for example: `FAIL  docs: GET /docs answered 200, its policy not the page policy,
  expected 200, the contents page under the page policy`. The check now makes 12 requests
  where it made 10 (plus the joints' askings).
- **Merge order:** `pictures`' new pictures make every page that shows one stale against
  `test_each_page_is_made_from_its_sources_as_they_stand` until the pages are rendered again
  (as the plan's "Order" says).
- **The wizard's suite fails on the merged branch until `help` lands:**
  `wizard/tests/printer-cases.test.js` (test "each link to the guide page resolves to a
  heading of the page the front server serves") reads
  `front/src/penguin_front/guide_pages/printer-connector.html`, which this unit removes. The
  file is `help`'s; its change must read `docs_pages/run-the-printer-connector.html`. Merge
  `help` before or with `serving`, or expect that one failure between the two merges.
- **`documents`** must, besides the plan's list: replace `front/README-details.md`'s "Guide
  pages" (it names `guide_pages/` and `render_guide.py`) and `CLAUDE.md`'s bullet "A guide
  page" (it names `render_guide.py`); and, when it moves the `/docs` routes into the
  contract's body, change `front/tests/test_rules.py`: `test_the_documentation_sites_routes_
  are_the_contracts` reads them from "To be built: the user documentation", and
  `test_the_contracts_table_is_read_whole` counts 55 rows, so `BUILT_DOCS` joins the counted
  rows.
- **A file no unit owned:** `front/tests/test_seams.py` lists the loops and drain-end calls of
  an application exactly; it now names `docs_lines` and `docs_lines.stop` first. No other unit
  edits it.

## Figures measured

On the agent container (aarch64 Linux, 8 CPUs by the cgroup's quota, shared with the other
units of the build), Mon 2026-12-21, `make -C front test`:

| When | Before (`b59042ca`, the integration branch) | After (`f6c94fee`) |
|---|---|---|
| Machine quieter (load about 2) | 5,020 passed in 55.3 s | 5,248 passed in 52.0 s and 53.9 s |
| Busy, run back to back (load 5 to 7) | 74.8 s, 74.0 s | 77.6 s, 59.5 s, 79.2 s |

The run-to-run noise (15 s) is larger than any difference; the change adds no measurable time.
The new tests themselves: `test_docs.py`'s 208 tests in about 0.4 s, the export's 19 in under
0.5 s. `docs.load()` of the whole folder, imports included: 0.09 s, once per process.

`make -C front test` prints 79 lines when passing.

## Tests added

- `front/tests/test_docs.py` (208 with parameters): every page served without a sign-in byte for
  byte with its headers and ETag; no cookie for a signed-in browser whose cookie is due; `304`
  for four forms of `If-None-Match`, `200` for another tag; `/docs/` `308`; `HEAD`; no script,
  form, handler or style in any page; hosted: pages and assets with no wizard's mark, a `POST`
  `404`; each asset with its kind and year's cache; every asset a page names served; 15 other
  hashes and names `404` with `no-store`; a changed stylesheet's old address `404` (own
  folder); the missing page and its line for ten names, cut and cleaned, no `error` line;
  deeper paths `404`; `MOVED`'s redirect and its equality with `redirects.json`; `docs_page`
  with `from` for six queries, the contents page and a `304`; the hour's limit with the real
  600 on a fake clock, the count before a new hour's line, at the stop, and once only; the
  application's wiring of the limit, its loop and its stop; the three lines routed nowhere;
  the `docs` prefix; the folder read once for two applications; a folder without its pages or
  with two assets of one name refused, naming it; page file names; recorded inputs of every
  source; pictures shown equal pictures taken; the picture budgets; the models list and the
  family sections (from `test_guide_models.py`); `guides.REDIRECTS` equal to
  `redirects.json`; each row's `301`, cache, `Location` and anchors; every old address
  (17 listed, plus every `/guides/` literal in the wizard's, front server's, printer
  delivery's code and the contracts) landing on an id of its page; any other guide name `404`.
- `front/tests/test_reports.py` (+31): the two help lines with exactly their fields (seven
  bodies), 19 refusals of a bad form, their fields dropped beside another `what`, counted
  apart from the reports both ways, the user's 200, a refused line not counted, the page's use
  given back.
- `front/tests/test_deploy_check.py` (+12): the docs step in the local front server's run and in
  the stand-in's healthy run, seven failing answers, five exact failure lines, the request
  count.
- `front/tests/test_rules.py`: `BUILT_DOCS` among the routes offered, the routes read from the
  contract's section, the page files' marking; `test_identity.py`: the four paths without a
  sign-in.
- `docs/user/tests/test_export.py` (19): the files and nothing else, assets byte for byte,
  every link resolving with its anchor, pages differing only in links, the reading order, the
  help texts, no source or checkout path, a non-empty folder refused, empty and new folders,
  a small tree exported exactly, six addresses refused with nothing written, the command's
  three exits.

## Suites run, in random order

- `make -C front test`: 5,248 passed (five runs, each its own seed).
- `make -C deploy test`: 483 passed.
- `make -C docs/user test`: 80 passed; `make -C docs/user render-check`: every output current.
- `node --test wizard/tests/printer-cases.test.js`: the one failure above, expected until `help`.

## Found wrong in the spec or the plan

- The contract's "`docs/user/redirects.json`, which the front server reads at its start" cannot
  hold for the hosted image (choice 1).
- The plan's `serving` files did not list `front/tests/test_seams.py`, which any new loop of the
  front server's changes.
- The task's "tested against the stand-in for the hosted front server": the deploy check is the
  front server's (`deploy_check.py`), run by the deploy command as a process; its tests are in
  `front/tests/test_deploy_check.py`, against the httpx stand-in there (`answers()`) and a real
  local front server. `deploy/tests/front_standin.py` serves the walk only and was not changed.

## Not finished

Nothing of the unit's list.
