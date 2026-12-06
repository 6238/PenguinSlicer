# Phase 4: the record of the fixes after the review of the whole

Written Sun 2026-12-06, Pacific time, on the branch `phase-4/onshape-panel`, after the one
review of phase 4 as a finished whole (twelve findings: four important, eight minor). Each
finding was reproduced by a test written first and seen failing (or, for the two findings
about missing tests, by the review's own mutation applied again and seen caught), then fixed
at its cause with that test kept. No question was asked of the owner; each decision is
below. Nothing here called Onshape, Railway or Cloudflare; no fixed port was used; no
real-Orca suite was run. Every finding was fixed; none was left.

The records of the units are [FRONT](front.md), [BROWSER](browser.md) and [JOIN](join.md).

## Important findings

### 1. A secret in the body of an answer reached the line `onshape_answer`

Reproduced: `test_a_redirect_keeps_no_body_so_a_body_repeating_its_address_writes_no_signature`
(an export's `307` whose body repeats its `Location`, the signature noted as a secret) and
`test_a_kept_body_never_holds_the_users_tokens_or_an_addresss_query` (a `403` of the `kind`
call whose JSON repeats the request's `Authorization`), in `front/tests/test_pick_lines.py`.
Both failed under the suite's secret watch.

Fixed in `front/src/penguin_front/onshape.py`: `Answer.kept` keeps no body for a `3xx`
answer (its length only, with `location_host` and `location_path` as before), and every kept
body passes through `hidden`, which writes the request's access token as `[access token]`,
its renewal token as `[renewal token]`, and the query of every address (plain or with JSON's
escaped slashes) as `[query]`. `Onshape.ask` hands the request's tokens to it. The same path
serves the `groups` read of `/api/me`.

### 2. What is kept of Onshape's answers had no size limit and was not dropped when expired

Reproduced: three tests in `front/tests/test_pick_calls.py`, an expired entry still held
after another was kept, a table past its bytes, and a JSON answer past its limit read whole.

Fixed:

- `onshape.MAX_JSON_BYTES` (8 MiB, *proposed*) is the default limit of every call through
  `Onshape.ask`; the export names its own (`MAX_STL_BYTES`). Past it a pick refuses
  `onshape.pick_unreadable` ("answered more than 8,388,608 bytes; reading stopped"), and a
  sign-in's `call` refuses `OnshapeRefused`. The figure is the builder's: past the largest
  assembly definition expected of a robot, and small enough that four fit in a table's
  bound.
- `picks.Memory` counts each entry by the bytes of the answer it was read from, bounds each
  table by `KEPT_BYTES` (32 MiB, *proposed*) as well as by `KEPT_ENTRIES` (256), the oldest
  dropped first, keeps no single answer larger than the bound, and drops every entry past
  `KEPT_S` on each `put`. It holds a lock, since requests run on several threads.

### 3. No test held that the export's loop obeys `token_may_go`

Reproduced by the review's mutation (`authorised=True` in `Pick.export`) applied again with
the new test in place: the test failed; with the code restored it passes.

Fixed: `test_a_hop_to_a_host_outside_onshape_is_asked_without_the_token` in
`front/tests/test_pick_export.py`. The export is redirected to `https://files.example/...`;
the client's `ask` is replaced by a recorder for that one address (the suite reaches only
loopback) and the test asserts it was asked with `authorised` false, while the export's own
call carried the token.

### 4. `GET /api/me` naming a company had no limit on its calls to Onshape

Reproduced: `test_a_user_naming_many_companies_reads_again_only_so_often_an_hour` (twenty
companies named by one user) and `test_a_company_onshape_does_not_list_is_not_read_again_for_a_day`,
in `front/tests/test_groups_read_again.py`.

Fixed in `front/src/penguin_front/groups_again.py`, both of the finding's parts:

- `GROUPS_READS_PER_HOUR` (4, *proposed*): a `RateLimit` over an hour for the user. Past
  it, the answer is as the cookie has it, with no call, and `groups_read_again` has
  `calls` 0 and `failed` `too_often`. Four leaves room for a user opening documents of
  several companies in an hour, which the page's own memory already thins.
- `NotInCompany`: a company Onshape did not list for a user is not read again for
  `NOT_IN_COMPANY_S` (a day, as the page's memory), at most `NOT_IN_COMPANY_ENTRIES`
  (10,000) pairs, expired pairs dropped at each note, in memory only (a restart forgets,
  and costs at most one more read each). The line then has `failed` `not_in_company`.
- The remembered pair is checked first, so a remembered company spends nothing of the hour.

`front/tests/test_renewing_tokens.py` uses `/api/me` as its call to Onshape; its client now
has Onshape list the company named after the sign-in, so that no read leaves the company
remembered and answers the next request with no call.

## Minor findings

### 5. The two routes read the whole body before checking its size

Reproduced: a request with `Content-Length` 41,943,040 to each route, its body a stream
that counts what is read; the review's behaviour (the body read before the refusal) applied
as a mutation fails both tests.

Fixed: `answers.body_up_to(limit, what)` refuses a `Content-Length` over the limit before
anything is read, and reads a body without one to one byte past it, as `reports.py` does;
`POST /api/onshape/lines` and `POST /api/onshape/parts` both use it. Tests:
`test_a_body_whose_length_is_over_64_kb_is_refused_before_it_is_read` in
`test_panel_lines.py` and `test_pick_refusals.py`; `panel_helpers.CountingStream`.

### 6. Nothing at a deploy showed that the small scripts are served

Reproduced: the new cases of `front/tests/test_deploy_check.py` and
`test_hosted_a_folder_without_the_two_small_scripts_stops_the_start` in `test_pages.py`.

Fixed:

- The deploy check has a step `onshape`, after `file`: `GET /?in=onshape` with no sign-in
  answers `200`, the Connect page with its button `connect`, the version, and a policy whose
  `frame-ancestors` names Onshape; `GET /open/connect.js` and `/open/window-end.js` answer
  `200` (one line for the page, one for the two scripts). Its request writes one
  `panel_page` line at each deploy, under the check's own user agent.
- `pages.load_pages(..., require_open=)` refuses a folder whose `open/` lacks either script
  (`pages.OPEN_NEEDED`); the front server passes it when hosted. Decision: hosted only. On
  one machine a front server may serve a partial build in development and in tests, and the
  finding's harm is the hosted service answering a Connect page whose button does nothing.
  The tests' `make_dist` now writes the two scripts.

### 7. The Connect page sent Onshape's page no `applicationInit`

Reproduced: `the Connect page sends Onshape's page applicationInit at its start, as the
wizard does, and a message_sent line` in `onshape/tests/onshape-open-pages.test.js`.

Fixed in `onshape/src/open/connect-page.js`: in a frame, the page posts `applicationInit`
with the three ids as they arrived to `context.target.origin` at once, and writes its line
`message_sent` after `opened`. The front server keeps `message_sent` without a sign-in
(`panel_lines.UNSIGNED_KINDS`), counted under the same limits as the other kinds kept
without one; `test_without_a_sign_in_the_other_kinds_are_counted_and_dropped` now expects
the example's two `message_sent` lines kept. What Onshape does with a panel that stays
silent remains unknown; sending matches what PenguinCAM's panel is seen doing.

### 8. A redirect address the HTTP client cannot take answered `front.unexpected`

Reproduced: the review's two addresses through the stand-in (a backslash before `@`, and a
user part, each of which went on to a host outside loopback), and a `Location` httpx itself
refuses to read (`https://[::1/x`), which answered `onshape.unreachable`, through a
transport of httpx's own, since the stand-in's server cannot send such a header.

Fixed:

- `picks.takeable(url)`: an address is followed only when httpx reads it, its port is in
  range, it has a host, and it holds no control character, no backslash and no user part
  (readers disagree about each, so the host the token rule judges might not be the host
  asked). Otherwise `onshape.export_failed`, "redirected ... to an address that cannot be
  followed".
- `OnshapeUnreachable.bad_location`: httpx's own refusal of a `Location` is an answer, not
  a silence, and `Pick.ask` refuses it as `onshape.export_failed`.
- Tests in `front/tests/test_pick_export.py`; the addresses the stand-in's server cannot
  send are held at `takeable` directly.

### 9. The check of an instance's `documentVersion` had no test

Reproduced by the review's mutation (`isinstance(version, str)`) applied again: the new
case fails it. Fixed: a version `../v` with no microversion added to
`test_an_id_not_of_its_form_never_reaches_an_address` in `front/tests/test_pick_reading.py`.

### 10. A call's time limit bounded each read, not the call

Reproduced: `test_a_calls_time_limit_bounds_the_whole_answer_not_each_read` in
`front/tests/test_onshape.py`, an answer arriving in pieces on the fake clock through a
transport of httpx's own.

Fixed: `_read_up_to` raises `_TooSlow` (an `httpx.TimeoutException`, so a time-out as
before) when a further piece arrives once the call's own deadline on the client's clock has
passed. The first piece is left to httpx's own limit of a read. Decision: the check is
between pieces, not before the first, so that the suite's tests that move the fake clock
inside the stand-in's handler (a call that ends past the 60 seconds) still meet the
pick's bound after the call, as the contract's `onshape.took_too_long` says.

### 11. The guide's last section held code-level names

Fixed: the section "For the agent who reads the record" of
[the owner's guide](../../../guides/onshape-panel-setup.md) now says in plain words what
the record holds and links to
[the front server's details, "Reading a page's story"](../../../../front/README-details.md#reading-a-pages-story),
which took the commands and the table of believed readings. `CLAUDE.md`'s pointer to it
moved with it. The guide is not one of the served guide pages, so no page was rendered.

### 12. `CLAUDE.md`'s rows for `wizard/` and `front/` did not say phase 4 is built

Fixed: each row now lists phase 4's built items, as the `onshape/` and `together/` rows do,
and the `front/` row's phase 3 clause says "hosted since Sat 2026-12-05" in place of "not
yet hosted".

## The documents kept in agreement

- [The Onshape integration and the front server](../../../../contracts/onshape-front-server.md):
  the Connect page's `applicationInit`, `message_sent` kept without a sign-in, the
  `onshape_answer` body (no body for a redirect, tokens and queries replaced),
  `groups_read_again`'s `not_in_company` and `too_often`, and the refusals
  `onshape.export_failed` (an address that cannot be followed) and `onshape.pick_unreadable`
  (an answer past 8 MiB).
- [The wizard and the front server](../../../../contracts/wizard-front-server.md), `GET /api/me`:
  the server's own bound on the reads.
- `front/README.md` and `front/README-details.md`: the bounds on the reads, the memory's
  bound by bytes and its dropping, the JSON limit, the time limit of a whole answer, the
  addresses that cannot be followed, the kept body, the body read no further than its
  limit, the deploy check's `onshape` step and the hosted start's need of `open/`.
- `onshape/README.md` and `onshape/README-details.md`: the Connect page's `applicationInit`,
  five kinds kept without a sign-in.

## The suites

Each run in full on the finished tree, all passing:

| Suite | Result |
|---|---|
| `make -C front test` | 3,393 passed |
| `make -C wizard test` | 1,582 page tests and 370 tool tests passed |
| `make -C onshape test` | 78 passed, then the five check scripts ok |
| `make -C wizard test-browser` (with `PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`) | 401 passed |
| `make -C deploy test` | 269 passed |
| `make -C delivery test` | 3,076 passed |
| `make -C slice test` | 2,242 passed |
| The five contract scripts, and the two `--self-test`s | ok |
| `make -C together test` | 14 passed |
