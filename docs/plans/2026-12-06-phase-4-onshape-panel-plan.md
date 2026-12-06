# Phase 4: the plan for PenguinSlicer in Onshape's right panel

Written Sun 2026-12-06, Pacific time, for
[the design of phase 4](../specs/2026-12-06-phase-4-onshape-panel-design.md) (the design),
which it builds. The names and shapes are fixed in
[the Onshape integration and the front server](../../contracts/onshape-front-server.md)
(the new contract) and
[the wizard and the front server](../../contracts/wizard-front-server.md) (the page's
contract). The choices made while settling them are in
[the record of the settlement](../orchestration/phase-4/records/design-settlement.md).

The work is three units, cut so that the first two are built at the same time by builders
who do not talk: each builds against the two contracts and its own fake of the other
side. The third joins them.

```mermaid
flowchart TB
    C["The two contracts<br/>and their examples"]
    F["Unit FRONT<br/>front/"]
    B["Unit BROWSER<br/>onshape/ and wizard/"]
    J["Unit JOIN<br/>together/ and the documents"]
    C --> F
    C --> B
    F --> J
    B --> J
```

Each unit is built by a sub-agent or workflow of its own, which reads the contracts and
this plan for itself and returns a short summary; the session that runs them holds the
summaries and the records, not the code.

## Rules for every unit

- Nothing calls real Onshape, deploys, or reaches Railway or Cloudflare. No fixed port, no
  real-Orca suite. Work on the branch `phase-4/onshape-panel`; no pull request is opened
  by a unit.
- **No unit edits `contracts/`.** A builder who finds a shape that cannot be built as
  written builds the nearest reading, and writes the difference in its record under
  "Contract corrections"; unit JOIN applies them, with the examples, in one commit.
- Each unit keeps a record, `docs/orchestration/phase-4/records/<unit>.md`: what was
  built, each decision the contracts left to it, each contract correction, and what it
  could not show.
- Tests are written first and seen to fail. No sleep and no production timer: the clock is
  a seam the test moves. Each behaviour is tested once, at the lowest level that shows it.
  A passing run is quiet. Every refusal and error code has a test that produces it on
  purpose.
- Every behaviour of Onshape not seen in PenguinCAM's production code is marked BELIEVED,
  with where the belief comes from, in the fake and in each reading table of the code.
- A sentence a user reads never says "student", "mentor" or "team"; only the Onshape
  integration's sentences say "Onshape". A guide (`README.md`) holds no code-level name;
  `README-details.md` holds them.

## Unit FRONT

**Owns:** everything under `front/` (the code, the tests, `front/tests/onshape_standin.py`,
`README.md`, `README-details.md`, `Makefile`, `Dockerfile`), the line `folders` of the
front service in `deploy/settings.toml`, and `docs/orchestration/phase-4/records/front.md`.

**Must not touch:** `wizard/`, `onshape/`, `together/`, `contracts/`, any other file under
`deploy/` or `docs/`.

**Builds**, each from the contract section named:

1. `GET /` with `in=onshape`: the page id, the tags written into the page, the Connect
   page, the line `panel_page`
   ([the page id](../../contracts/onshape-front-server.md#the-page-id),
   [the Connect page](../../contracts/onshape-front-server.md#the-connect-page),
   [what the front server writes into a page](../../contracts/onshape-front-server.md#what-the-front-server-writes-into-a-page)).
2. `GET /open/<file>`, from the folder `open/` of the wizard's built files; a test builds
   that folder itself, from files of its own.
3. The small window: `window` and `page` on `/signin`, kept in the trip's cookie; the last
   page in place of every ending; the trip's lines
   ([the small window's last page](../../contracts/onshape-front-server.md#the-small-windows-last-page)).
4. The framing rule and the settings `PENGUIN_ONSHAPE_EXTRA_ORIGIN` (refused when hosted)
   and `PENGUIN_PANEL_LINES_S`.
5. The different person, and `GET /api/me` naming a company, with the company kept after
   the first group ([Inside Onshape's panel](../../contracts/wizard-front-server.md#inside-onshapes-panel)).
6. Renewing the tokens, with `front.sign_in_renewing`
   ([Renewing Onshape's tokens](../../contracts/wizard-front-server.md#renewing-onshapes-tokens)).
7. `POST /api/onshape/parts`: the reader's table for a pick, resolving in a Part Studio
   and in an Assembly, the units, the export as a second method of the client, the kept
   answers, the 60 second bound, the limit of 30 a minute, every code of
   [the refusals](../../contracts/onshape-front-server.md#the-refusals), and the lines
   `pick`, `onshape_call` and `onshape_answer`.
8. `POST /api/onshape/lines`, signed in and not, with its four limits.
9. The report `panel` of the command that reads the log, and the redirects' downloads
   counted apart in the year's count of calls.
10. The fake Onshape's interface in `front/tests/onshape_standin.py`, serving the files of
    `contracts/examples/onshape-interface/`, with a renewal that spends its token, a token
    that has run out, and each refusal, every behaviour marked SEEN or BELIEVED.
11. `front/README.md` and `front/README-details.md` brought to the design's "Differences";
    the sections that go ("Two requests renewing the tokens at once", the refusal under
    "What Onshape tells a panel") replaced by what is built; `COPY onshape/src` in the
    image and `onshape/src/` among the front service's folders.

**Takes from the contracts:** every path, header, field, status, code, sentence, limit and
line name. Proposed in its details file, and its own to settle: the rows of the reader's
table beyond those the design names, the sizes of the two memories of renewal tokens, how
the 60 seconds are divided among calls.

## Unit BROWSER

**Owns:** everything under `onshape/` (new: `onshape/src/`, `onshape/src/open/`,
`onshape/fake/`, `onshape/tests/`, `README.md`, `README-details.md`, `Makefile`),
everything under `wizard/` (the code, `build.py`, the tests, the fakes of the front
server, `README.md`, `README-details.md`), and
`docs/orchestration/phase-4/records/browser.md`.

**Must not touch:** `front/`, `together/`, `deploy/`, `contracts/`, any other file under
`docs/`.

**Builds:**

1. `onshape/`, a component of its own: plain JavaScript, no npm package, a `Makefile`
   whose `test` runs Node's own test runner through a quiet reporter and the contracts'
   five check scripts.
2. The browser half in `onshape/src/`, with the exports of
   [the browser half and the wizard](../../contracts/onshape-front-server.md#the-browser-half-and-the-wizard):
   the panel context, the rule for an Onshape host, the origin messages go to, the
   messages, picks sent one at a time with the 90 second attempt, the hash compared, the
   part set, the lines batched, the sentences.
3. `onshape/src/open/`: the trip by Connect (`connect-trip.js`), the Connect page's script,
   the small window's last page's script and their style sheet, against the two pages'
   markup in the contract.
4. The fake Onshape's page in `onshape/fake/`: static files, served by any file server.
   `index.html?panel=<the page's address, encoded>&kind=<partstudio or assembly>` embeds
   that address in a frame with the panel context's parameters added, `server` being its
   own origin. It answers `applicationInit` and `requestSelection` with the files
   `contracts/examples/onshape-front/selection-answer-*.json`, and holds one
   `button[data-fake-pick="<name>"]` for each pick it can play: `part`, `assembly-part`,
   `pending`, `no-part-id`, `other-origin`, and one for each believed name of the part id.
   It refuses a message without the three ids, writing the refusal into
   `#fake-refusals`.
5. The wizard's build taking `onshape/src/` as a third source and writing
   `wizard/dist/open/`, with a test that nothing of `onshape/fake/` is in `wizard/dist/`.
6. The wizard in Onshape's panel: the home beside the tab's (the trip by Connect, no Sign
   out link, the group chosen from `/api/me` before the stored plate is taken up, the
   24-hour memory, the loop guard), the headers on every request, the page id as the
   reports' `page`, the quiet retry of `front.sign_in_renewing`, `onshape.unreachable` and
   `onshape.asked_too_often`, the Parts step's prompt with no upload area, the arriving
   row in memory only and counted as arriving, the page opened without a document.
7. The wizard's fakes of the front server (`wizard/tests/fakes/front_server.js`,
   `wizard/tests_browser/fake_front_server.py`) answering the two new requests, `/open/`,
   the Connect page and the small window as the contracts have them.
8. `wizard/README.md`, `wizard/README-details.md` and `onshape/`'s two files brought to
   the design's "Differences".

**Takes from the contracts:** the same names as unit FRONT, from the other side, and the
markup of the two pages its scripts run in. Its own to settle: how the home is wired in
the wizard's entry point, the look of the Connect page's style sheet (the wizard's light
look), the names of the wizard's own new modules.

## Unit JOIN

Begins when both records say their fast suites pass.

**Owns:** `together/`, `contracts/` (corrections only), `deploy/` but the line unit FRONT
owns, `CLAUDE.md`, `README.md`, `docs/architecture.md`, `docs/plans/penguin-slicer-plan.md`,
`docs/guides/onshape-panel-setup.md`, and
`docs/orchestration/phase-4/records/join.md`.

**Must not touch:** the code of `front/`, `wizard/` or `onshape/`. A fault it finds there
goes back to the unit that owns the file.

**Builds:**

1. The contract corrections of both records, applied with their examples; where the two
   records disagree, the contract's text decides and the unit that departed is told.
2. The fake Onshape's interface for the joined suite: `together/joined/onshape.py`
   serving the files of `contracts/examples/onshape-interface/`, and a server of
   `onshape/fake/` on another port of the same loopback host.
3. One joined test, `together/tests/test_browser_onshape_panel.py`: the page in Chromium
   inside the fake Onshape's page, over the real front server (signing in with the
   stand-in, `PENGUIN_ONSHAPE_EXTRA_ORIGIN` naming the fake's page, `PENGUIN_PANEL_LINES_S`
   a small fraction of a second): the Connect page, Connect, the small window, the wizard,
   a click on a part, the part on the Parts step, and the story of the page in the front
   server's log folder. The sentence at the test says what it shows that no fast test can:
   that a real second window makes the trip and tells a real opener, and that a real
   message crosses two origins both ways.
4. [The owner's guide](../guides/onshape-panel-setup.md): adding the extension in
   Onshape's developer portal, the first use, and reading the story of a page.
5. The plan's phase 4 state and the Onshape integration's component; the entries of
   [Known future work](penguin-slicer-plan.md#known-future-work) the design lists under
   "Outside this phase"; the architecture's "To confirm before building on it" and its
   log section; `CLAUDE.md`'s row for `onshape/`, the new contract in its list, the count
   of joined tests, and how a page's story is read; the root `README.md`'s component list.

## Verification

Every guarantee the design states, with the test that shows it. The fake that stands for
Onshape is, for unit FRONT, `front/tests/onshape_standin.py`; for unit BROWSER, the fake
Onshape's page `onshape/fake/` and the wizard's fakes of the front server; for the joined
test, both. `make -C front test`, `make -C onshape test`, `make -C wizard test` and
`make -C together test` run them; a row names the file, under its component's tests.

| Guarantee | Test | Suite |
|---|---|---|
| Every load with `in=onshape` gets a page id and a `panel_page` line, whichever page is answered; without a cookie the Connect page, with exactly the contract's markup | `test_panel_page.py` | front |
| The small scripts are served with no sign-in, and no file of `/assets/` is | `test_open_files.py` | front |
| The small window ends in its last page for every ending, with the report escaped; the trip's lines carry the page id | `test_signin_window.py` | front |
| Framing allows Onshape's hosts and, by setting, one more origin; a hosted front server refuses that setting | `test_framing.py` | front |
| A different user is answered as not signed in and recorded by shape; an id in another form is ignored | `test_panel_user.py` | front |
| Only `/api/me` naming a company reads the groups again, once; the company is kept after the first group through the cut to 3,800 bytes | `test_groups_read_again.py` | front |
| A renewal before expiry and after a `401`; two requests with one spent token make one renewal; an answer that extends the cookie never writes an older pair, ordered on the fake clock; a refused renewal is `front.sign_in_renewing`, a second `front.not_signed_in` | `test_renewing_tokens.py` | front |
| The reader's table finds the part id and the path under each believed name | `test_pick_reading.py` | front |
| Resolving in a Part Studio and in an Assembly: a sub-assembly, the name without its number, the instance's own configuration, a part of another document with and without a version, and the link document | `test_pick_resolving.py` | front |
| The calls of a part are 4 the first time and 1 after, and a list is asked again once for a part it lacks | `test_pick_calls.py` | front |
| The export asks binary, the document's units, the two tolerances as sent and the `Accept` value on every hop; the part id is encoded; the token goes only to an Onshape host over `https`; at most three redirects; reading stops at 7.5 MB | `test_pick_export.py` | front |
| Inches give `in`; every other answer, an unreadable one and a failed call give `mm`, with the reason | `test_pick_units.py` | front |
| Each code of the refusals, produced on purpose, equal to its example but for the `detail`; `Retry-After` carried on a `429`; the 60 second bound on the fake clock; 30 picks a minute | `test_pick_refusals.py` | front |
| The `pick`, `onshape_call` and `onshape_answer` lines hold what the contract lists, the two hashes among it, and no token | `test_pick_lines.py`, `test_no_secrets.py` | front |
| The page's lines: every kind and field checked and cut; the reduced set with no sign-in; each of the four limits counted and dropped, with `panel_lines_dropped` | `test_panel_lines.py` | front |
| The story of a page, and a page whose code did not run; the downloads counted apart | `test_log_reading.py` | front |
| The fake's interface answers from the shared files and spends a renewal token | `test_onshape_standin.py` | front |
| The service's words on `onshape.allowance_spent`; no forbidden word in any other sentence | `test_words.py` | front |
| The panel context: each parameter's checked form, unfilled values, the three ids as they arrived, the configuration cut and marked unfilled | `onshape-context.test.js` | onshape |
| The origin messages go to: the embedding page's, else `server`, else any; a message is accepted only from the embedding window at an Onshape host; every message heard is a line | `onshape-origin.test.js` | onshape |
| `applicationInit` on start; `requestSelection` for one solid body on the Parts step and after every answer; `stopRequest` on leaving; a pending answer is no pick; every message carries the three ids | `onshape-messages.test.js` | onshape |
| Picks are sent one at a time in the order heard, with the 90 second attempt; a hash that differs sends once more; the part set of one part | `onshape-picks.test.js` | onshape |
| Lines are numbered, batched to 50 lines and 64 kB at most every 2 seconds on the fake clock, sent once, a repeated message counted | `onshape-lines.test.js` | onshape |
| The trip by Connect: the window opened before any request; blocked; the message; the window seen closed; the check at 180 seconds that declares no failure while the window is open | `onshape-connect-trip.test.js` | onshape |
| The two small scripts against the contract's markup | `onshape-open-pages.test.js` | onshape |
| The fake's page answers in the examples' shapes and refuses a message without the three ids | `onshape-fake.test.js` | onshape |
| The build takes `onshape/src/`, writes `dist/open/` unhashed, and nothing of `onshape/fake/` | `test_build.py` (the wizard's tools) | wizard |
| The headers of a page in Onshape's panel on every request; the company only on `/api/me` | `panel-headers.test.js` | wizard |
| The group: the company when the user is in it, else the group a tab would open in, chosen before the stored plate; the 24-hour memory | `panel-group.test.js` | wizard |
| The loop guard fires once, is kept thirty days, is used and is cleared | `panel-user-guard.test.js` | wizard |
| The arriving row: shown when a pick is heard, never stored, counted as arriving so that the Preview step waits, removed on a refusal with its notification, merged into a part already listed | `panel-parts-step.test.js` | wizard |
| The quiet retry of the three new codes; `onshape.took_too_long` shown and not sent again | `retry.test.js` | wizard |
| No sentence but the Onshape integration's names Onshape | `user-words.test.js` | wizard |
| A real second window makes the trip and tells a real opener; a real message crosses two origins both ways; a click becomes a part | `test_browser_onshape_panel.py` | together |

What no test shows, and the first hosted use will, from the log: each row of the design's
"What is believed, and what follows if it is wrong".
