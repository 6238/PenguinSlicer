# Phase 3, lane `front-hosting`: the front server running hosted

Built Sat 2026-12-05, about 16:40 to 18:10 PT, on branch `phase-3/front-hosting` from
`phase-3/hosting`. What the front server's documents say of it is in
[front/README-details.md](../../../../front/README-details.md) ("The bucket interface",
"Stopping", "Running hosted", "Secrets and settings", "The log", "By phase") and the guide
[front/README.md](../../../../front/README.md) ("How the host runs it", "A deploy that fails",
"Where it goes, and who reads it", "What is built in which phase").

**Superseded in part (marked Sat 2026-12-05, evening):** the ruling on the slice service's start line
(the check's `--slice`) by [lane hosting's record](hosting.md), item 4 (the deploy check is
given each service's commit, `--expect` and `--expect-slice`, and the slice service's lines
carry its version); "The image was never built" by the same record (both images built at
Railway on Sat 2026-12-05); and the R2 calibration run's bucket by the final review's fixes
(an agent's throwaway bucket of its own, made with the agents' Cloudflare token). Each is
marked where it stands.

## What was built

1. **The R2 form of the bucket interface** (`front/src/penguin_front/r2.py`): five S3 calls,
   signed with AWS Signature Version 4 written on the standard library and sent with `httpx`
   (already a dependency; no new one). The signer reproduces AWS's two published examples
   exactly. Marker = the ETag without quotes; `If-Match` / `If-None-Match: *`; `412` and
   `409` are `ConditionFailed`. A write is spooled (memory up to one piece, then disk) and sent
   as one PutObject, so a failing source writes nothing and **`remove_abandoned` has nothing to
   remove** (no multipart upload is ever begun): this settles the details' "to be checked when
   it is built". The interface's tests moved to `front/tests/bucket_interface.py`, run in the
   fast suite against the folder form and against `front/tests/r2_fake.py` (each behaviour
   marked SEEN / DOCUMENTED / BELIEVED), and by the calibration run
   `make -C front test-r2` (`front/calibration/test_real_r2.py`) against a real, empty bucket.
2. **Each bucket's form from the settings**: a folder when its folder is set; otherwise R2
   when hosted (`PENGUIN_BASE_URL` https) or any R2 setting is given; otherwise the folder of
   one machine. A missing R2 setting stops the start naming it.
3. **Finishing work in flight at a stop** (`server._end`, `_finish_requests`): the listening
   socket closes first; no request begun after the stop is read; uploads and downloads in
   progress finish for `FINISH_REQUESTS_S` (30 s) or what is left of `PENGUIN_FRONT_STOP_S`;
   past it `stop_requests_cut` and the busy connections are closed at once.
4. **Listening hosted**: `GET /health` (no checks, reads nothing, version), added to
   [the contract](../../../../contracts/wizard-front-server.md) as a phase 3 row and to its list
   of requests needing no sign-in; `--host ::` makes one socket of both families (Railway's edge
   comes over IPv4, its health check over IPv6, SEEN in the Railway trial).
5. **The client's address**: `PENGUIN_BEHIND_RAILWAY_EDGE=1` makes `client_of` take
   `X-Real-IP` (Railway's own); `CF-Connecting-IP` is never read (the coordinator's ruling from
   the Railway trial, sections C and D, replacing the first build on `CF-Connecting-IP`). Hosted,
   the scheme is `https` (waitress's `url_scheme` too).
6. **The image** (`front/Dockerfile`, repository root as context): wizard built by its own
   stdlib script in a first stage; `uv sync --frozen` of front with the relay in the checkout's
   layout; version `<build UTC>-<RAILWAY_GIT_COMMIT_SHA[:7]>`, `0000000` as the stand-in; user
   `penguin` (uid 10001); exec-form `CMD` whose shell `exec`s the front server.
   `make -C front image`, `image-check`, `image-check-local`. No `.dockerignore` (named folders
   only are copied).
7. **The command that reads the log bucket** (`python -m penguin_front log`, `make -C front
   log ARGS=`), with the six reports, Pacific times, filters, `--folder` for tests.
8. **The check after each deploy** (`python -m penguin_front check-deploy`, `make -C front
   test-hosted URL= EXPECT= [SINCE=] [SLICE=1]`): six steps, exit 0 / 1 / 2.
9. **The previous release's records**: `front/tests/previous_release/state/` and
   `tests/test_previous_records.py`.
10. **The measurements** as commands (`front/scripts/measure_hosted.py`,
    `make -C front measure-hosted ARGS=`): `upload`, `download`, `stream`, `memory`.

## Rulings (the owner may want to overrule these)

- **No signing library**: SigV4 written here (about 40 lines, held to AWS's examples) rather
  than `boto3` or `aiobotocore`; `httpx` was already a dependency.
- **One machine keeps its folders** unless an R2 setting is given; R2 is chosen by "hosted or
  any R2 setting", not by the development identity.
- **Folder buckets and R2 may be mixed** (one folder, one at R2); only the bucket at R2 needs
  its name.
- **`FINISH_REQUESTS_S` = 30 s** (*proposed*), after the storings, under the one deadline.
  So the stop's own waits can reach 5 + 10 + 30 s, plus the relay's 10 and waitress's 5:
  `PENGUIN_FRONT_STOP_S` and Railway's draining time must be set together (hosting's).
- **Health path `/health`**, JSON `{"version": ...}`; no 503 "not ready" state, since the
  web server reads no request before the start ends.
- **The client address setting is named `PENGUIN_BEHIND_RAILWAY_EDGE`** (the coordinator's
  ruling; it was first `PENGUIN_BEHIND_CLOUDFLARE` with `CF-Connecting-IP`).
- **The image check signs in with the development identity** on this machine only, to fetch
  the wizard's page and an asset; the hosted `CMD` never sets it.
- **The post-deploy check's "one of its files"**: the contract forbids the wizard's code to a
  browser not signed in, so the check holds `GET /assets/...` to `401 front.not_signed_in`
  and checks `GET /connector.py` (served with no sign-in, naming the public address) as the
  file served.
- **The check's `mark` step needs the defences against requests from other sites**, which
  are lane `front-signin`'s: on this branch alone it fails (`401` instead of `403`), and its
  test asks the application which answer to expect, so it passes before and after the merge.
  It assumes the mark is checked before the sign-in for an unsigned request. (Made exact at
  the joining, below: sign-in's ruling 14 checks the mark first.)
- *Superseded by [lane hosting's record](hosting.md), item 4: the deploy check is given each
  service's commit (`--expect`, `--expect-slice`), and the slice service's start and
  once-a-minute lines carry its version.* **The slice service's start line** has no version
  yet; the check matches its version only when the line names one, and asks for it only
  with `--slice`.
- **The previous release's records** are written by hand to the first release's form (no
  release exists to have written them).
- **`make -C front test` now runs `-q`** and prints its own seed: the suite grew past a
  hundred lines of output with pytest's per-file lines (`test-parallel` was already `-q`).
- **Scripts send their own user agents** (`penguinslicer-front/1` for R2 and the log reader,
  `penguinslicer-check-deploy/1`, `penguinslicer-measure/1`): Cloudflare refused Python's
  default with 403 / 1010 in the trial.

## Targets missed, and what could not be verified here

- *Superseded by [lane hosting's record](hosting.md): the image was built at Railway on Sat
  2026-12-05 and started there, refusing to start until the owner's secrets exist; no check
  has yet run inside its running container.* **The image was never built**: this container
  has no docker daemon (`docker info`: no
  `/var/run/docker.sock`). `make -C front image-check-local` ran the Dockerfile's own `CMD`
  from the checkout against the fake of R2 over HTTP and the stand-in slice service, and passed
  every step (health over IPv4 and IPv6, page, asset, the started process being the front
  server, `SIGTERM` to status 0, start and stop lines in the R2 log bucket), Sat 2026-12-05
  17:54 PT. The image's build (uv sync from the lock in the image, the wizard stage), its user
  and process 1 under docker are unverified until the orchestrator builds it on Railway.
- **The calibration run against real R2 was not run**: it needs an empty throwaway bucket and
  the hosting owns Cloudflare. *(The bucket and its credential are an agent's own, made with
  the agents' Cloudflare token, never the owner's: the final review's fixes, Sat
  2026-12-05.)* To run it: create an empty bucket, set `PENGUIN_R2_ENDPOINT`
  (`https://<account>.r2.cloudflarestorage.com`), `PENGUIN_R2_ACCESS_KEY_ID`,
  `PENGUIN_R2_SECRET_ACCESS_KEY`, `PENGUIN_R2_CALIBRATION_BUCKET`, then `make -C front
  test-r2`. Expect one possible difference: the race of eight conditional writers may meet
  R2's one write a second to one key (`429`), which the fake does not play by default.
- **The check after each deploy and the log reader against the hosted service**, and the four
  **measurements**, were not run (no hosted service yet). They were run only against local
  servers (the measurements' `upload` and `stream` smoke-tested by hand against a local front
  server).
- **`make -C front coverage`** is at 100%.

## Files touched outside `front/`

- [contracts/wizard-front-server.md](../../../../contracts/wizard-front-server.md): the
  `GET /health` row (phase 3), the sentence after the table, `/health` in "Signed in"'s list.
  No example file changed (the answer is one field).
- [CLAUDE.md](../../../../CLAUDE.md) (root): the front row's "Other targets" cell.
- [This record](front-hosting.md).

Shared files inside `front/` that lane `front-signin` also touches: `src/penguin_front/app.py`
(the blueprint list and the default state bucket), `src/penguin_front/settings.py` (the R2
settings, `behind_railway_edge`, a `hosted` property), `src/penguin_front/__main__.py` (two
commands), `tests/test_rules.py` (`BUILT`, the count 31), `tests/test_identity.py`
(`NO_SIGN_IN` gains `/health`), `tests/test_reachable.py` (the stand-in for waitress drops
the socket made for `::`), `front/Makefile`, and the details' "By phase".

## Commands

```
make -C front install
make -C front test            # 2,618 tests, about 21 s on one worker (Sat 2026-12-05 18:00 PT)
make -C front test-parallel   # about 13 s on two
make -C front coverage        # 100% branch coverage
make -C front image-check-local
python3 contracts/scripts/check_user_words.py && python3 contracts/scripts/check_to_be_built.py \
  && python3 contracts/scripts/check_no_old_name.py
```

## Joining

Sat 2026-12-05, about 18:00 to 18:20 PT: `origin/phase-3/hosting`, holding the lanes `wizard`
(PR 126), `front-signin` (PR 127) and `slice` (PR 128), merged into this branch.

**What conflicted, and how each was resolved** (both lanes' behaviour kept in each):

- `front/Makefile`: the `.PHONY` line; both lanes' targets listed.
- `front/src/penguin_front/__main__.py`: the docstring and the subcommands; `onshape-calibration`
  beside `log` and `check-deploy`.
- `front/src/penguin_front/app.py`: the imports and the blueprints; `signing_in` and
  `from_wizard` beside `hosting`, the state bucket from `hosting.state_bucket`.
- `front/src/penguin_front/settings.py`: the dataclass fields (the R2 settings, `hosted`,
  `behind_railway_edge`, beside the cookie's previous key and Onshape's settings) and the
  helpers (`_buckets` beside `_not_on_railway` and `_url`).
- `front/tests/test_identity.py`: `NO_SIGN_IN`'s offered set is sign-in's four and `/health`.
- `front/tests/test_rules.py`: `BUILT` and `BUILT_PHASE_3` hold sign-in's rows and `/health`.
- `front/README-details.md`: the opening paragraph (both lanes' phase 3 lists), "Secrets and
  settings" (sign-in's settings, then which form each bucket takes; the stale phase 2 sentence
  about the folders dropped) and "By phase" (both lanes' "built").

**The coordinator's items:**

1. **Onshape's addresses**: the defaults are now `https://cad.onshape.com/oauth/authorize`
   and `/oauth/token` (`onshape.AUTHORIZE_URL`, `TOKEN_URL`), where PenguinCAM's integration
   is seen working, with the credentials in HTTP Basic as PenguinCAM sends them (the exchange
   was already so). The documented `https://oauth.onshape.com/oauth/...` are
   `onshape.DOCUMENTED_AUTHORIZE_URL` and `DOCUMENTED_TOKEN_URL`, what the two settings switch
   to. The stand-in's marks say SEEN at `cad.onshape.com`, BELIEVED at the documented host;
   `tests/test_onshape.py` holds both; both documents changed ("Signing in" in the details, a
   paragraph "Which of Onshape's addresses" in the guide). `front-signin`'s record, a dated
   record, still says the documented host is the default (its rulings 4 and item 3 of what
   Onshape must confirm); this section supersedes them.
2. **The post-deploy check's `mark` step is exact**: its test runs the local front server with
   an `https` `PENGUIN_BASE_URL` (the defences are hosted only, sign-in's ruling 1) and asserts
   every step `ok`, in order. The `file` step now looks for the address's host and port in
   `connector.py` (hosted, the address checked is `PENGUIN_BASE_URL`, so nothing loosened
   there). **`front-signin`'s start-command test** now asserts `front/Dockerfile` is among the
   start files read, and a new test runs the Dockerfile's own `CMD` with the image's paths
   taken to a test folder and a stand-in `python`: no `PENGUIN_DEV_IDENTITY` reaches it, the
   version is read from the build's file, the arguments are `serve --host :: --port 8080`, and
   the shell replaced itself (`exec`: the same process id).
3. **The slice lane's `.dockerignore` and `: keep-alive`**: the ignore file keeps every folder
   the front image copies (`front/`, `delivery/`, `wizard/`); it excludes `.git`, so the image's
   printer connector serves **build time not known** (`connector_build_time` `null`). Ruled to
   leave it so: the connector's code id identifies the code, and the front server's version
   its release; Railway gives the commit's SHA, not the connector's last change, so a build
   argument could give only the build's moment, which would make an unchanged connector look
   new at each deploy. Written in the details' image paragraph. The keep-alive comment line
   needed nothing of this lane (the front server already passed comment lines over).
4. **The suites**, run after the merge and the fixes:
   - `make -C front test`: 2,776 passed in 23.3 s on one worker; coverage 100%; the three
     contract scripts pass.
   - `make -C slice test`: 2,203 passed in 25.9 s.
   - `make -C wizard test`: the Node suite 1,541 passed in 8.1 s; the tools 360 passed in
     18.1 s.
   - `make -C together test`: 12 passed in 25.2 s (`PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`).

**What the joining found, each fixed at its cause:**

- **`front/tests/test_rules.py`, the version and marking of every request**, failed in about
  one random order in three after the merge: it signed in once and walked the offered
  requests in set order, and sign-in's new `POST /api/signout`, met before the page files,
  removed the cookie, so `/assets/<file>` answered `401` with `no-store`. It now signs in
  before each request.
- **The wizard's Sign out was cut short and signed the user straight back in**, found by the
  new joined test (about one run in three): a request of the page's in flight as the cookie
  went (the printer's status) was answered `front.not_signed_in`, the page set off on the
  trip, which aborted the navigation to `/signed-out`, and with a user signed in to Onshape
  the trip signed them in again. Fixed in the wizard: `createSignOut` tells the sign-in trip
  it is leaving before its request (`signIn.signingOut()`), so no trip starts meanwhile, and
  undoes it on a refusal; two Node tests (`tests/signing-out.test.js`) hold it, and the
  wizard's details and guide say so. Ten runs of the joined test in a row passed after.
- **The joined test of signing in** (`together/tests/test_browser_onshape_sign_in.py`, with
  `together/joined/onshape.py`, a stand-in for Onshape on the standard library's HTTP
  server): items 2, 3 and the sign-in of 1 of the wizard's record's "What the joined test
  should walk". What it shows that no fast test can is written at the test: Chromium follows
  the real redirects across two origins and keeps the trip's cookie by its real rules. Not
  joined: item 4 (the mark and the origin, hosted only, so off over plain HTTP; the front
  server's fast tests hold them), item 5 (a user removed from a company, which needs the
  stand-in to change its companies between two sign-ins: left, with no fault seen) and item 6
  (the measurement command against loopback).

**Files outside this lane's folders changed by the joining:** `wizard/src/signing-in.js`,
`wizard/src/signing-out.js`, `wizard/src/main.js`, `wizard/tests/signing-out.test.js`,
`wizard/README-details.md`, `wizard/README.md`; `together/joined/onshape.py`,
`together/tests/test_browser_onshape_sign_in.py`, `together/README.md`; the root `CLAUDE.md`
(the `front/`, `wizard/` and `together/` rows) and the plan's "Where things stand".
