# Phase 3, lane `walk`: the record

Built Sat 2026-12-05, about 19:45 to 21:00 PT, on the branch `phase-3/walk` from
`phase-3/hosting`, by an agent with no owner present. It builds the owner's decision of
Sat 2026-12-05: "I want you to build a walk command in deploy that actually does this. It
should be fast so make sure that the slice is a really small file but this will ensure that
every deploy actually has the basics working", with nobody testing production by hand and no
new credential for anyone to make or maintain. The design is in
[the hosting design](../../../specs/2026-12-05-phase-3-hosting-design.md#the-walk), its use
in [the hosting guide](../../../guides/hosting.md#reading-the-walks-report).

## What was built

1. **The test identity**, defined once in `front/src/penguin_front/walk_identity.py`: user
   id `penguinslicer-walk`, name "PenguinSlicer's deploy walk (a made-up user, not a
   person)", one group `penguinslicer-walk-group` ("The deploy walk's own group (made up)"),
   Onshape tokens made up and marked `NOT-AN-ONSHAPE-TOKEN`. `python -m
   penguin_front.walk_identity --hosted|--local` reads the cookie key on its standard input
   and prints the cookie sealed by the front server's own `CookieKey.seal_fitted`.
   `front/tests/test_walk_identity.py`: the cookie opens as the test identity in a real
   application, its ids are not of Onshape's form, the key is never printed.
2. **The log's reports** `errors`, `active`, `groups` and `hours` leave out the test
   identity's lines and say how many (`front/src/penguin_front/log_reading.py`,
   `front/tests/test_log_reading_walk.py`).
3. **The walk**, `deploy/penguin_deploy/walk.py`, on Python's standard library: fifteen steps
   (`key`, `cookie`, `me`, `configuration`, `settings-table`, `page`, `asset`, `part`,
   `submit`, `progress`, `summary`, `file`, `mark`, `sign-out`, `signed-out`), each timed;
   the tiny part made in code (`walk_part`, a 10 x 10 x 2 mm box of 12 triangles, 684
   bytes); bounds in `Limits`; a report of two lines when it passes and every step with
   what was expected and what came back when it fails; status 0, 1, or 3 for a busy slicer;
   every sentence cleaned of the key and the cookie.
4. **The commands:** `python -m penguin_deploy walk` (and `make -C deploy walk`), and the
   deploy command running the walk once the deploy check passes; a failed walk fails it as a
   failed check does, a busy slicer ends it with status 3.
5. **Tests.** `deploy/tests/test_walk.py` against `deploy/tests/front_standin.py`, a stand-in
   for the hosted front server on the loopback (each step failing, answers of the wrong
   shape, a held-back stream, a stream silent, cut off or dropped, a slice that hangs, fails
   or is cancelled, a busy slicer and one still queued, a missing key, a cookie the server
   refuses, a cookie written again, the key and the cookie never in the output, the front
   server's code failing to make the cookie, the commands); the walk whole against the real
   front server and slice service with the stand-in Orca, `together/tests/test_deploy_walk.py`,
   and with the real Orca, `together/tests_orca/test_real_orca_deploy_walk.py`.
6. **Documents:** the hosting design ("Terms", "Setting up, deploying, checking", "The walk",
   "Security invariants this design touches", "Short answer"), the hosting guide, the
   hosting plan's "Verification", the plan's phase 3 and joined suite, `deploy/README.md`,
   the front server's guide and details, `together/README.md` and `CLAUDE.md`.

## Rulings

- **The test identity lives in the front server's code, and `deploy/` reaches it by running
  it.** `deploy/` is standard library only and the cookie needs `cryptography`; so the walk
  runs `python -m penguin_front.walk_identity` in the front server's environment, as the
  deploy check already runs the front server's own check. It is a module, not a command of
  `penguin_front/__main__.py`, to leave that shared file alone. Nothing of it is served.
- **The test identity's ids** are `penguinslicer-walk` and `penguinslicer-walk-group`: letters
  past `f` and hyphens can never be Onshape's 24 hexadecimal digits (the stand-in's
  `5f1e0c2a9b3d4e6f7a8b9c0d`, the contract's examples, PenguinCAM's test bed).
- **The reports left out** are those of who uses the service: `errors`, `active`, `groups`,
  `hours`. `near-limit` and `onshape` are untouched (the walk makes no call to Onshape, and a
  tiny slice is never near a limit). Every line is still printed without a report.
- **The tiny part is made in code,** not a file: a 10 x 10 x 2 mm box, so its shape is read
  where it is used. Its file is 684 bytes, the size of the repository's smallest test part.
- **Held-back progress is judged only when it can be told.** The real Orca slices the tiny
  part so fast (its running reports after the stream opens span 0.03 to 0.07 s on an aarch64
  Linux machine; a 40 x 40 x 100 mm box took 0.37 s in all) that tens of milliseconds of the
  network's jitter would decide. The walk judges only reports spanning at least 0.2 s by the
  slice service's own clock, held when one was late by more than 1 s or 75 percent of the
  span, and otherwise says "too quick to tell". See "Targets missed".
- **Bounds:** three minutes for the walk's turn (a busy or stopping answer to the
  submission, retried every five seconds with the same submission, or a slice job still
  queued), two minutes for its slice once running, 30 s for one request, 45 s for a stream
  that carries nothing (the page's own figure). Only `slice.busy` and `slice.stopping` are
  waited for; every other refusal fails the walk at once.
- **Status 3 for a busy slicer,** for the walk and for the deploy command, so that a workflow
  tells it from a failure.
- **The walk runs only after the deploy check passes,** since a failed check already fails
  the command and the walk would add only noise.
- **The mark step is skipped on one machine,** where the front server checks no mark (it says
  "not checked"); hosted it is a request with the cookie, the group and the front server's
  own `Origin`, without the mark.
- **Signing out is shown as a browser sees it:** the walk keeps the cookie as a browser does
  and drops it when the answer removes it; the next `GET /api/me`, sent without it, must be
  "not signed in". The cookie itself stays valid for thirty days, as every cookie does, since
  the front server keeps no session; it lives only in the walk's memory.
- **The pages' header `X-PenguinSlicer-Page`** carries the front server's own version, read
  from its first answer, so that the walk is served as a page of the running release.
- **The Railway read** is the existing `variables` read of the front service; the stand-in's
  mark for it gains two BELIEVED behaviours: values come back whole, the made keys' among
  them, and a value set and not yet deployed is answered as set (which the `me` step's
  failure names as the likely cause of a refused cookie).
- **Names:** "the walk" and "the test identity" are the hosting design's terms. The joined
  suite already says "walk" of its end-to-end tests ("the three walks with the real Orca");
  in its documents this one is "the deploy command's walk". The owner may want one of the two
  renamed.

## Targets missed

- **The held-back check rarely judges.** The owner asked for a really small slice, and the
  real Orca slices it too fast to tell a held stream from jitter, so against production the
  `progress` step will usually say "too quick to tell held from unheld". Judging it every
  time needs a slice that runs for a second or more, which a simple box does not: a part with
  many more triangles (a larger file), or a slower profile. That is the owner's choice
  between the walk's speed and this check; until then the evidence for a long slice is
  `make -C wizard measure-progress-hosted`, run by hand.

## Not verified inside the container

- Everything against the hosted address: the walk has never run against production. The
  first run is `cd deploy && python3 -m penguin_deploy walk` with `RAILWAY_API_TOKEN` in the
  shell and `make -C front install` done. Its first run is the calibration of
  `deploy/tests/front_standin.py` (every behaviour of it BELIEVED for the hosted path) and of
  the two BELIEVED marks on the Railway stand-in's `variables`.
- That Cloudflare passes the walk's user agent `penguinslicer-walk/1` (believed from the
  deploy check's, which passed).
- The walk's time against production and with the slice container's Orca; the target is
  30 s.
- That the walk's lines reach the log bucket and are left out of the reports there (shown on
  the folder form only).

## Files outside the lane's own

New: `front/src/penguin_front/walk_identity.py`, `front/tests/test_walk_identity.py`,
`front/tests/test_log_reading_walk.py`, `together/tests/test_deploy_walk.py`,
`together/tests_orca/test_real_orca_deploy_walk.py`. Changed, small and local:
`front/src/penguin_front/log_reading.py` (the reports leave out the test identity),
`deploy/penguin_deploy/__main__.py` (the `walk` command, the walk after the deploy, status
3), `deploy/tests/test_deploy.py` (its `command` helper given a stand-in walk, one assertion),
`deploy/tests/fakes.py` (`variables`' marks), `deploy/Makefile`, `deploy/README.md`,
`docs/specs/2026-12-05-phase-3-hosting-design.md`, `docs/guides/hosting.md`,
`docs/plans/2026-12-05-phase-3-hosting-plan.md`, `docs/plans/penguin-slicer-plan.md`,
`front/README.md`, `front/README-details.md`, `together/README.md`, `CLAUDE.md`.

## After the merge of `review-fixes-code` (PR 134)

Merged `origin/phase-3/hosting` into this branch the same evening, both sides kept. The walk
now fits the commands as PR 134 left them: `NEEDS["walk"]` is Railway's token alone and
`TOOLS["walk"]` the front server's environment, so a missing one is named before anything
runs (PR 134's `missing_for`, in place of the walk's own); the deploy command runs the walk
after `deploy.deploy(...)` returns, that is after PR 134's deploy check (`check(commits)`,
`--whole` when the owner's values are given) passed; the walk names the front service by
`deploy.FRONT`. It never starts a sign-in, so it passes against the front server's **reduced
form** (no Onshape app's identifier or secret, the buckets as folders on the container's own
disk), which production runs tonight: the joined test now walks a real front server in that
form at an `https` address it believes it has (`PENGUIN_BASE_URL`), reached over loopback,
so the hosted cookie's name, the wizard's mark and the origin are all checked; the walk takes
the front server's own address as its `Origin` for that (`Walk(origin=...)`). The deploy
check already checks a changing request without the mark and a request with no cookie; the
walk's `mark` and `signed-out` steps make the same two requests with the test identity's
cookie and after signing out, which is what the owner asked of it, so both stay.

## Results (Sat 2026-12-05, an aarch64 Linux machine)

- `make -C deploy test`: 193 passed in about 1.2 s, random order, run five times; coverage
  100 percent. The walk's tests are 74 of them.
- `make -C front test`: 2,854 passed in 34 s.
- `make -C together test`: 13 passed in 29.8 s; the walk's joined test about 0.5 s with its
  share of the shared servers' start.
- The walk with the real Orca (`tests_orca/test_real_orca_deploy_walk.py`, under the lock):
  passed in 0.3 s, the slice 0.2 s, the sliced file 29,524 bytes.
- The contract scripts pass.

## Commands

```
make -C deploy install && make -C deploy test        # the walk's fast tests among the deploy suite
make -C deploy coverage                              # 100 percent
make -C front test                                   # the test identity and the log's reports
make -C together test TESTS=tests/test_deploy_walk.py   # the walk joined, stand-in Orca
make -C together test-orca                           # with the real Orca (takes the lock)
cd deploy && python3 -m penguin_deploy walk           # against production, by hand
```
