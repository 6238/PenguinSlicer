# Phase 3, lane front-signin: the record

Built Sat 2026-12-05 (Pacific time) on the branch `phase-3/front-signin`, from
`phase-3/hosting`. The lane covers, within the front server, everything to do with who the
user is. The design it builds is the front server's details file,
[front/README-details.md](../../../../front/README-details.md), sections "Signing in", "The
cookie" with "Two cookie keys, and replacing one", "Signing out", "Calls to Onshape" with
the new "The calibration run", "Requests from other sites", "Serving the wizard's pages" (the
Safari page) and "The development identity"; its guide,
[front/README.md](../../../../front/README.md); and
[the contract between the wizard and the front server](../../../../contracts/wizard-front-server.md),
which this lane did not change.

**Superseded in part (marked Sat 2026-12-05, evening):** ruling 4 and item 3 of "What real Onshape
must still confirm" by [the joining in lane front-hosting's record](front-hosting.md#joining)
(the default addresses are `cad.onshape.com`); ruling 8's `Path=/signin` by
[the contract](../../../../contracts/wizard-front-server.md) (hosted, the trip's cookie is
`__Host-penguinslicer_trip` at `Path=/`); and "What the owner does for the calibration run"
by [the owner's steps](../owner-steps.md) and the front server's details, "The calibration
run" (the Onshape app's settings are `PENGUIN_ONSHAPE_CLIENT_ID` and
`PENGUIN_ONSHAPE_CLIENT_SECRET`, the port is 6238). Each is marked where it stands.

## What was built

All of it against the stand-in for Onshape only. Nothing here has met real Onshape.

- **Signing in with Onshape outside Onshape.** `GET /signin` makes a random value of 256
  bits, seals it with the `return` path and the trip's start under the cookie key into the
  trip's own cookie (`penguinslicer_trip`, `Path=/signin`, ten minutes), and sends the
  browser to Onshape's approval page asking `OAuth2ReadPII OAuth2Read`. `GET /signin/callback`
  checks the value in constant time, exchanges the code for the two tokens, calls
  `/users/sessioninfo` and `/companies?activeOnly=true&includeAll=false` (the only two calls),
  makes the group of one for a user in no company or classroom, sets the cookie (groups
  capped by its 3,800 bytes as before, the two tokens and their end kept in it), writes
  `sign_in` with `onshape_calls`, `cookie_bytes` and `groups_kept`, removes the trip's cookie
  (which spends the value) and answers `302` to `return`.
- **The failed sign-in page** for `front.sign_in_refused`, `front.sign_in_failed` and
  `front.onshape_unreachable`, each produced on purpose by a test, with the guide's two
  sentences around the report's own and one link, Sign in with Onshape, back to the same
  `return`.
- **Every call to Onshape logged and counted**: one `onshape_call` line per call to the
  interface, whatever the answer, and one `onshape_token` line per token exchange, which is
  not a call of the allowance.
- **Signing out** (`POST /api/signout`) and **the signed-out page** (`GET /signed-out`).
- **The second cookie key**: `PENGUIN_COOKIE_KEY_PREVIOUS`, read only; a cookie only it reads
  is written again with the current key in the same answer and the use logged
  (`cookie_previous_key`); the written procedure for replacing the cookie key and the Onshape
  app's secret, in the details file.
- **The defences against requests from other sites**, hosted: the wizard's mark and the
  origin (or `Sec-Fetch-Site: same-origin`) on every changing request, `front.not_from_wizard`
  with a `refused` line; no `Access-Control-*` header on any answer, a preflight included;
  `frame-ancestors https://cad.onshape.com` on every page answer, the plain pages included.
- **The plain page for Safari**, signed in or not, in a tab or the panel.
- **The refusal to start with the development identity on Railway**, and the test that no
  hosted start command in the repository sets it.
- **The current group for a user in several, the front server's side**: nothing new was
  needed. `/api/me` gives the groups in Onshape's order and the check accepts any listed one
  (built in phase 2); a sign-in now fills them from Onshape.
- **The stand-in for Onshape as a model** ([front/tests/onshape_standin.py](../../../../front/tests/onshape_standin.py)),
  each behaviour marked SEEN or BELIEVED with its source, and **the calibration run**
  (`make -C front onshape-calibration`), below.

## Rulings, each with its reason

The owner may want to overrule the first three.

1. **The wizard's mark and the origin are checked hosted only** (an `https`
   `PENGUIN_BASE_URL`). The guide says the defences are "built in phase 3, with the sign-in:
   on one machine there is no other site and no real cookie to protect", and the contract
   says the front server checks them "from phase 3". On one machine the address a browser
   uses (`localhost`, a forwarded port such as the owner's 6238-range) need not be
   `PENGUIN_BASE_URL`, so the origin check would refuse every honest request there; the
   mark alone on one machine would have touched about a hundred phase 2 tests for no
   protection. Cost: the joined suite, which runs over plain HTTP, does not catch a wizard
   that forgets the mark; the wizard's own tests do.
2. **An Onshape app's credentials are not a reason for the development identity to refuse to
   start.** The details file said it should refuse when `ONSHAPE_CLIENT_ID` or
   `ONSHAPE_CLIENT_SECRET` is set. This agent container, and the owner's shells, carry
   PenguinCAM's development app's credentials under exactly those names, so that rule would
   have stopped every one-machine start, the owner's running copy and the joined suite
   included, at their next restart. The refusal is on Railway's own variables alone, and with
   the development identity on the credentials are never read. The guide and the details
   file say so now.
3. **The tokens stay in the cookie**, as the owner's addition of Sat 2026-12-05 asks (phase 4
   follows soon). The guide's fallback, taking them out until phase 4, is not built. If the
   calibration run shows tokens near 1,000 characters, a user's cookie keeps few groups (the
   test with 1,200-character tokens and forty 80-character groups keeps a handful), and a
   first group that alone passes the line writes `cookie_large`.
4. *Superseded by [the joining](front-hosting.md#joining), item 1: the defaults are
   `https://cad.onshape.com/oauth/...`, where PenguinCAM's sign-in is seen working, and the
   documented addresses are what the two settings switch to.* **The authorize and token
   addresses are Onshape's documented ones**
   (`https://oauth.onshape.com/oauth/...`, the owner's ruling), each replaceable by a setting;
   **the client authenticates at the token exchange with HTTP Basic**, as PenguinCAM's working
   code does at `cad.onshape.com`, and gives `redirect_uri` again as Onshape's guide asks. That
   pairing (Basic at the `oauth.onshape.com` host) is seen nowhere; the guide's own example
   for a refresh puts the credentials in the form instead.
5. **The interface is `https://cad.onshape.com/api/v13`**, PenguinCAM's working version, though
   Onshape's OpenAPI description now names `v17` as current; a setting replaces it.
6. **A group of one only for a user in no company or classroom.** The details file's
   *proposed* "with a group of one last" could be read as always adding it; the guide and the
   contract say a user who belongs to none is a group of one, which is what is built.
7. **`429` and `5xx` from Onshape, and no answer within 10 s (`ONSHAPE_TIMEOUT_S`, proposed),
   are `front.onshape_unreachable`;** every other answer outside `2xx`, an exchange without an
   access token, an answer that is not JSON and a session with no `id` are
   `front.sign_in_failed`.
8. **The trip's cookie is sealed with the cookie key** (either key opens it), so the `return`
   path rides in it unaltered and nothing of a trip is kept on the server; it has the
   cookie's own attributes (one decision, `identity.cookie_attributes`), so hosted it is
   `Secure; SameSite=None`, the embedded kind phase 4's window needs, with `Path=/signin`.
   *(`Path=/signin` superseded: hosted, the trip's cookie is `__Host-penguinslicer_trip` at
   `Path=/`, as [the contract](../../../../contracts/wizard-front-server.md) says.)*
9. **A cookie read with the previous key is renewed at once**, whatever the day's rule for
   moving the thirty days on, so the replacement finishes at each user's first request.
10. **The sentences of the three new reports never say "Onshape"** (the details file's rule
    for the front server's own sentences, held by `tests/test_words.py`): "Your CAD program
    did not answer…" and the like. The failed sign-in page around them says "PenguinSlicer
    could not sign you in with Onshape." as the wizard's guide gives it.
11. **The settings are checked in the order cookie key, relay key, Onshape credentials**, so
    the phase 5 tests of a missing relay key still see their own refusal first.
12. **A session with no name is named by its id;** a company with no name by its id.
13. **`/signin/callback` with the development identity on answers `404`
    `front.no_such_request`:** no trip is made, so nothing comes back.
14. **`front.not_from_wizard` comes before the sign-in check**, and a request not offered is
    `404` before it.
15. **Railway's variables** are `RAILWAY_PROJECT_ID`, `RAILWAY_ENVIRONMENT_ID`,
    `RAILWAY_ENVIRONMENT_NAME`, `RAILWAY_SERVICE_ID`, `RAILWAY_DEPLOYMENT_ID` and
    `RAILWAY_REPLICA_ID`, every one of which Railway's reference
    (docs.railway.com/variables/reference, read Sat 2026-12-05) says it gives every deployment.
    `RAILWAY_API_TOKEN`, present in this container, is not among them.

## Targets missed

- **The plain pages are not in the wizard's look.** The wizard's guide asks for the failed
  sign-in page, the signed-out page and the Safari page "in the wizard's look". The content
  security policy forbids inline style, the wizard's style sheets are sent only to a
  signed-in browser, and no request of the contract serves a style sheet without a sign-in.
  They are plain HTML with the heading "PenguinSlicer". Making them look right needs either a
  request for one small style sheet without a sign-in (a contract change) or the wizard's
  build making a sign-in-free sheet; it is left for the wizard and the front server to settle.
- **The test of the hosted start command holds vacuously** until lane front-hosting commits
  the front server's image: it reads every tracked `Dockerfile*`, `*.dockerfile`,
  `railway.json`/`railway.toml`, `Procfile`, `nixpacks.toml` and `start*.sh`, and finds none
  today. It bites on the merge.
- **The year's total of calls** is the log-reading command's to report (lane front-hosting);
  this lane writes the `onshape_call` lines it counts.
- **The joined suite was not run** in this worktree: nothing it drives changed (the
  development identity's trip, the cookie and the page are as before), and installing its
  browser here was not attempted.

## What could not be verified in the container

Everything that needs real Onshape, which nothing here calls; listed below, most doubtful
first. The calibration run is how each is learned.

## What real Onshape must still confirm, most doubtful first

**Seen since, Sat 2026-12-05 ([the approval-page trial](../trials/onshape.md)), and so no
longer to confirm:** an Integrated cloud app's sign-in starts from outside Onshape; the
approval page at `cad.onshape.com/oauth/authorize` accepts the app's client identifier (its
`=` as `%3D`), the two scopes and a return address of `http://localhost:6238`; the code comes
back as 24 letters and digits, and the `state` unchanged. The stand-in's marks say so.

1. **Whether an account outside the owner's can approve the app before it is in Onshape's
   App Store.** Onshape's documentation does not say; one forum reply says it works. If not,
   nobody but the owner's own accounts can sign in until the app is public. The calibration
   run should be made once with the owner's account and once with an account of another
   person.
2. **How long the tokens are**, which decides how many groups fit in the cookie. The stand-in
   issues 22 characters by default, a guess.
3. *Superseded by [the joining](front-hosting.md#joining): the default is
   `cad.onshape.com`, so what is to confirm is the documented host, should the settings ever
   switch to it.* **That the token exchange works at `https://oauth.onshape.com/oauth/token` with HTTP Basic
   client authentication**, and that the approval page there accepts the `redirect_uri` of a
   web app; PenguinCAM proves both at `cad.onshape.com` only. A failure here shows as
   `front.sign_in_failed` with `onshape_token` status `400` or `401`, and the remedy is the
   settings `PENGUIN_ONSHAPE_AUTHORIZE_URL` and `PENGUIN_ONSHAPE_TOKEN_URL` set to
   `https://cad.onshape.com/oauth/...`.
4. **What `/companies` answers for an account in no company or classroom**: built and tested
   as an empty `items`; a `403` or another shape would make such a user's sign-in fail.
5. **That `/companies` lists classrooms as well as companies.** PenguinCAM's working code reads
   it as the list of classrooms, which is strong evidence but not a recorded answer.
6. **That `/users/sessioninfo` gives `id` and `name` under the two scopes asked.** The OpenAPI
   description says what it returns "depends on caller's `OAuth2ReadPII` scope".
7. **Whether the token exchange counts against the yearly allowance** (believed not: it is
   not a call to the interface). Onshape's usage view after the calibration run shows it: two
   calls if not, three if so.
8. **How a refusal comes back**: built as `error=access_denied` with the `state`, OAuth 2's
   rule; Onshape's guide only names a denied grant.
9. **How long Onshape's code is good for**, against the trip's ten minutes.
10. **Whether a sign-in fails between Onshape making a new secret and the front server having
    it** (in the procedure for replacing the Onshape app's secret).
11. **Accounts of an Onshape Enterprise**, which sign in at their own address: not built for.

## What the owner does for the calibration run

*Superseded: the app is registered by [the owner's steps](../owner-steps.md) with the
redirect address `http://localhost:6238/signin/callback`; its identifier is a setting,
`PENGUIN_ONSHAPE_CLIENT_ID`, never stored in the Keychain; its secret reaches the front
server as `PENGUIN_ONSHAPE_CLIENT_SECRET`, never under PenguinCAM's names; and the run is
made on port 6238, as the front server's details, "The calibration run", say. The steps
below are kept as the record of the first plan.*

Once, when the PenguinSlicer Onshape app exists:

1. **Register the app** on the owner's Onshape account (Onshape's developer portal, "Create new
   OAuth application"; the steps are in
   [the Onshape brief](../research/onshape-docs-brief.md#click-by-click-for-the-owner)) with
   the permissions "Read profile information" and "Read documents" only, and two redirect
   addresses: `https://penguinslicer.popcornpenguins.com/signin/callback` and
   `http://localhost:6241/signin/callback` (any port of 6230 to 6249 that nothing on the Mac
   uses; check with `curl -sI http://localhost:6241/` that nothing answers, and use the same
   port below).
2. **Put the client id and secret where the container gets them**: the Keychain on the Mac,
   then a new shell into the container. They must reach the command as `ONSHAPE_CLIENT_ID`
   and `ONSHAPE_CLIENT_SECRET`, **the same names PenguinCAM's development app uses in this
   container**. Either scope them so that a shell for PenguinSlicer holds PenguinSlicer's, or
   give them on the command line for this one run. Run the command with PenguinCAM's by
   mistake and Onshape refuses the redirect address on its approval page; nothing else
   happens.
3. **In the container**, from the worktree or the main checkout once merged:

   ```
   PENGUIN_BASE_URL=http://localhost:6241 make -C front onshape-calibration PORT=6241
   ```

   It prints `onshape-calibration: open http://localhost:6241/signin in a browser…`.
4. **In Chrome on the Mac**, open that address, sign in to Onshape if asked, and allow the
   app. The browser comes back to the command's front server, which writes the record and
   stops (the browser may then show that the page cannot be reached; that is expected).
5. The command says `signed_in; the record is in …/docs/orchestration/phase-3/trials/onshape-calibration.json`
   (status 0), or the failure's code (status 1). Hand that file to an agent, which compares
   it with the stand-in, corrects the stand-in, marks SEEN what it shows, and commits both.
   The file holds no token, code, secret, name, address or id; the agent checks that before
   committing, as with every recorded answer.
6. If possible, once more with an account of someone outside the owner's (item 1 above), to
   `--out` a second file. Each run spends two calls of the year's 2,500.

## What phase 4 will need to change

- **The small window's ending.** `/signin?window=1` must be carried in the trip's sealed
  cookie, and the callback's two endings (`signing_in._signed_in` and `_failed`) answer the
  small self-closing page that posts `signed_in` or `sign_in_failed` to its opener at the
  front server's own address, in place of the `302` and the failed page. Nothing else of the
  trip changes.
- **The Connect page** for `GET /?in=onshape` without a sign-in (`pages.page`, after the
  Safari check).
- **Renewing the tokens**: a method beside `Onshape.exchange` with `grant_type=refresh_token`,
  writing its line as a call until it is known whether it counts, and the design of two
  requests renewing at once. The tokens' `expires_at` is already in the cookie.
- **The document calls** for the Onshape integration: methods over `Onshape.call`, which
  already logs and counts each one.
- **Reading the groups again** when the panel names a company the cookie does not list:
  `Onshape.groups` already does the reading; phase 4 adds the trigger and writes the fresh
  cookie with `identity.set_cookie_for`.
- **The cookie's attributes** need no change: hosted they are already `Secure;
  SameSite=None` (`identity.cookie_attributes`), as PenguinCAM's `EMBED_COOKIES` makes them.
  `frame-ancestors` already names Onshape.
- **The checks of a page in the panel**: requests from the panel come from the front server's
  own origin inside Onshape's frame, so the origin check holds as built; confirm in Chrome.

## Files outside the lane's own modules

Changed small and local, for the orchestrator's merge with lane front-hosting:

- `front/src/penguin_front/settings.py`: the new settings and the Railway refusal.
- `front/src/penguin_front/app.py`: the client for Onshape in the context, the cookie's two
  keys, `signing_in` and `from_wizard` registered.
- `front/src/penguin_front/pages.py`: `policy(settings)` (was `_policy()`) and the Safari
  check at the top of `page()`.
- `front/src/penguin_front/errors.py`: four codes added.
- `front/Makefile`: the target `onshape-calibration`.
- `front/tests/conftest.py`, `front/tests/front_helpers.py` (`ONSHAPE_MADE_UP` in every
  test's settings), and the tests whose settings turn the development identity off:
  `test_settings.py`, `test_relay_start.py`, `test_reachable.py`; `test_rules.py` (`BUILT`
  and the phase 3 rows), `test_identity.py`, `test_pages.py`, `test_no_secrets.py`.
- [front/README-details.md](../../../../front/README-details.md): its opening paragraph, "By
  phase" > "Phase 3", the settings' table and "Secrets and settings", besides this lane's own
  sections. [front/README.md](../../../../front/README.md): "The development identity",
  "Requests from other sites", "Whether the cookie fits" and a "Built of phase 3" list.
- Not changed, for the orchestrator: the front server's row of the table in
  [CLAUDE.md](../../../../CLAUDE.md),
  which could name phase 3's sign-in as built and the target `onshape-calibration`.

The contract was not changed.

## The suites

```
make -C front install            # once, in a fresh worktree
make -C front test               # the fast suite, random order
make -C front test-parallel      # on two workers
make -C front coverage           # branch coverage, 100%
python3 contracts/scripts/check_user_words.py
python3 contracts/scripts/check_to_be_built.py
python3 contracts/scripts/check_no_old_name.py
```

At the lane's end, Sat 2026-12-05 about 17:40 Pacific time: `make -C front test` passed
2,573 tests in 21.3 s on one worker, the run 100 lines long; branch coverage 100%; the three
contract scripts passed. Two mutants were tried by hand and each caught: the state comparison
switched off (`test_a_value_other_than_the_one_sent_out_is_refused` failed) and the
`Sec-Fetch-Site` rule loosened to refuse only `cross-site` (two cases of
`test_each_changing_request_refuses_one_not_from_the_wizard` failed).
