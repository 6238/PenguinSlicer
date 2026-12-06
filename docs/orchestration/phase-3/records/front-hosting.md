# Phase 3, lane `front-hosting`: the front server running hosted

Built Sat 2026-12-05, about 16:40 to 18:10 PT, on branch `phase-3/front-hosting` from
`phase-3/hosting`. What the front server's documents say of it is in
[front/README-details.md](../../../../front/README-details.md) ("The bucket interface",
"Stopping", "Running hosted", "Secrets and settings", "The log", "By phase") and the guide
[front/README.md](../../../../front/README.md) ("How the host runs it", "A deploy that fails",
"Where it goes, and who reads it", "What is built in which phase").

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
  It assumes the mark is checked before the sign-in for an unsigned request.
- **The slice service's start line** has no version yet; the check matches its version only
  when the line names one, and asks for it only with `--slice`.
- **The previous release's records** are written by hand to the first release's form (no
  release exists to have written them).
- **`make -C front test` now runs `-q`** and prints its own seed: the suite grew past a
  hundred lines of output with pytest's per-file lines (`test-parallel` was already `-q`).
- **Scripts send their own user agents** (`penguinslicer-front/1` for R2 and the log reader,
  `penguinslicer-check-deploy/1`, `penguinslicer-measure/1`): Cloudflare refused Python's
  default with 403 / 1010 in the trial.

## Targets missed, and what could not be verified here

- **The image was never built**: this container has no docker daemon (`docker info`: no
  `/var/run/docker.sock`). `make -C front image-check-local` ran the Dockerfile's own `CMD`
  from the checkout against the fake of R2 over HTTP and the stand-in slice service, and passed
  every step (health over IPv4 and IPv6, page, asset, the started process being the front
  server, `SIGTERM` to status 0, start and stop lines in the R2 log bucket), Sat 2026-12-05
  17:54 PT. The image's build (uv sync from the lock in the image, the wizard stage), its user
  and process 1 under docker are unverified until the orchestrator builds it on Railway.
- **The calibration run against real R2 was not run**: it needs an empty throwaway bucket and
  the hosting owns Cloudflare. To run it: create an empty bucket, set `PENGUIN_R2_ENDPOINT`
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

- `contracts/wizard-front-server.md`: the `GET /health` row (phase 3), the sentence after the
  table, `/health` in "Signed in"'s list. No example file changed (the answer is one field).
- `CLAUDE.md` (root): the front row's "Other targets" cell.
- `docs/orchestration/phase-3/records/front-hosting.md`: this record.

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
