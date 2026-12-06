# Phase 3, lane `hosting`: the record

Built Sat 2026-12-05, about 17:30 to 19:30 PT, on the branch `phase-3/hosting-build` (the lane
name's branch, `phase-3/hosting`, is the integration branch), from `phase-3/hosting`, by an
agent with no owner present, with three helpers on branches merged into it
(`phase-3/hosting-slice`, `phase-3/hosting-frontcheck`, `phase-3/hosting-twofront`). It
builds [the hosting design](../../../specs/2026-12-05-phase-3-hosting-design.md) by
[its plan](../../../plans/2026-12-05-phase-3-hosting-plan.md), whose "Verification" maps each
guarantee to its test.

## What was built

1. **The front server's client of the slice service** gives up its connections and tries
   once more on a new one after a stopping answer or a failed connection, for requests safe
   to repeat; a progress stream still open on the old connections is never cut by it
   (`front/src/penguin_front/slice_client.py`, `tests/test_slice_client.py`).
2. **A stopping front server starts no background work** (followings, collecting, gathering,
   the sweep halted at the stop's start, joined at its end), and **the log's position is
   written only if unchanged** (`gathering.py`); with the helper `twofront`: only the newest
   front server does background work, a stored record never replaced by lost, the refused
   gatherer's lines thrown away, the relay reading the bucket for what it does not know
   (`delivery/relay/`), a slice job submitted through the old front server followed by the
   new one; `front/tests/test_two_front_servers.py`.
3. **The slice service's stop bound** `PENGUIN_SLICE_STOP_S` (20 hosted), ending the stop as a
   second stop does; with the helper `slice`: `GET /health`, the version on its start and
   once-a-minute lines, no wait to be gathered when the bound is set, the contract and
   documents.
4. **With the helper `frontcheck`:** the `__Host-` prefix of both cookies when hosted, the
   deploy check given each service's commit (`--expect`, `--expect-slice`), the front image's
   version from `PENGUIN_RELEASE_COMMIT`.
5. **`deploy/`:** `settings.toml`, the commands `setup`, `deploy`, `check`
   (`python -m penguin_deploy`), stand-ins for Railway and Cloudflare marked SEEN or BELIEVED,
   119 tests, coverage 100%. The Onshape app's client identifier is the setting
   `ONSHAPE_CLIENT_ID` there, empty until the owner gives it (the owner's ruling: not a
   secret); while empty, the setup command stops naming it. *(Superseded by the final
   review's fixes, Sat 2026-12-05: the front server's settings are `PENGUIN_ONSHAPE_CLIENT_ID`
   and `PENGUIN_ONSHAPE_CLIENT_SECRET`, and nothing of PenguinSlicer's reads
   `ONSHAPE_CLIENT_ID` or `ONSHAPE_CLIENT_SECRET`.)*
6. **Documents:** [the hosting guide](../../../guides/hosting.md); the design brought to one
   hosted environment (the owner's decision of Sat 2026-12-05 evening); the architecture, the
   plan, the access guide, the decision map (D373 to D378) and `CLAUDE.md`.

## What exists at Railway and Cloudflare now (Sat 2026-12-05 19:00 PT)

- **Cloudflare:** buckets `penguinslicer-state` (rule: `sliced/` after 259,200 s) and
  `penguinslicer-log` (rule: every file after 7,776,000 s); DNS `penguinslicer.popcornpenguins.com`
  (CNAME, proxied, to Railway's target) and `_railway-verify.penguinslicer.popcornpenguins.com`
  (TXT). Railway reads the domain verified, certificate valid.
- **Railway, project "Popcorn Penguins", environment `production`:**
  - `penguinslicer-slice` (id `65907c4b-0bed-4744-9349-2a65b8e5693f`): deployed from
    `880191a`, SUCCESS, region `us-west2`, health check `/health` (300 s), draining 30 s,
    `PORT` 8640, `PENGUIN_SLICE_STOP_S` 20, no public domain. Its checks passed inside the
    container from `railway ssh` at 18:55 PT, the health route answering
    `20261206T025835Z-880191a` (so a service variable reaches the build as a build argument:
    SEEN).
  - `penguinslicer-front`: its settings and variables, the cookie key and the relay's secret
    key (made at random, never shown), the custom domain. Its image built at Railway from
    `880191a` and started; the front server refused to start with
    `start_refused` `setting="ONSHAPE_CLIENT_ID"`, restarted by the policy, the health check
    failed and the deployment was marked FAILED: the expected end until the owner's secrets
    exist. Nothing serves at the hosted address yet (Railway's 404).
- **Staging, removed** at the owner's decision: the staging DNS records and buckets
  (`penguinslicer-staging-state`, `-log`, created earlier that evening) deleted; the staging
  custom domain deleted; every variable set on the two services' staging instances deleted;
  the slice service's staging deployment removed. **The two services' staging instances
  remain, empty:** a Railway service is one object across the project's environments, and
  `serviceDelete`, with or without the environment, answered "Not Authorized" to the owner's
  token. They hold no deployment, domain or variable of ours.

## What is left for the moment the secrets exist

The owner stores `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, `PENGUINSLICER_R2_ACCESS_KEY_ID`,
`PENGUINSLICER_R2_SECRET_ACCESS_KEY`, `PENGUINSLICER_LOG_R2_ACCESS_KEY_ID` and
`PENGUINSLICER_LOG_R2_SECRET_ACCESS_KEY`, and gives the Onshape app's client identifier
([the owner's steps](../owner-steps.md)). An agent writes the identifier into
`deploy/settings.toml` (`ONSHAPE_CLIENT_ID`, by the owner's ruling a setting, not a secret;
*`PENGUIN_ONSHAPE_CLIENT_ID` since the final review's fixes*),
and in a new shell:

```
make -C front install
cd deploy && python3 -m penguin_deploy setup && python3 -m penguin_deploy deploy --commit <commit> --every-service
```

(`--allow-unmerged` while the commit is not yet on `main`.)

Then the first real sign-in ([the guide](../../../guides/hosting.md#the-first-real-sign-in))
and `make -C front test-r2` against an empty throwaway bucket.

## Rulings (the owner may overrule)

- **Where the running commit is recorded:** the variable `PENGUIN_RELEASE_COMMIT` on each
  service at Railway, set before `railway up` (so the build reads it), set back to the
  previous commit when the deploy fails, empty when there was none.
- **`--allow-unmerged`**: the deploy command refuses a commit not on `main` unless given it;
  used to bring the hosting up from this branch before any merge.
- **`--allow-missing-secrets`** on the setup command: does everything else, then names the
  missing secrets and fails; without it, the command checks the secrets first and changes
  nothing.
- **The settings file is TOML** (`tomllib`), the commands standard library only; the
  Cloudflare account's id is read from the environment, not written in the public
  repository.
- **Settings at Railway**: the draining time and the Dockerfile's path as Railway's
  variables (`RAILWAY_DEPLOYMENT_DRAINING_SECONDS`, `RAILWAY_DOCKERFILE_PATH`, seen working);
  the health check, timeout 300 s, restart policy, serverless off and region through
  `serviceInstanceUpdate`, sent on every run since the region cannot be read back but from a
  deployment's manifest.
- **The health check's timeout is 300 s** for both services.
- **The slice service's health check reaches it on 8640** by the variable `PORT=8640`
  (Railway's health check asks on `PORT`; the slice service ignores it).
- **The front service's `PORT` is pinned to 8080**, the custom domain's target port.
- **A front-of-the-stop halt** (`halt()` on the follower, collector, gatherer and sweeper)
  rather than moving their `stop()` calls: a following in progress still ends at the stop as
  before, so its progress stream closes as `stopping`.
- **The commands' floor of Railway requests left in the hour is 100**; the deploy command
  asks a deploy's state every 10 s for at most 20 minutes.

## What could not be verified here

- Real Onshape (the calibration run), real R2 through the front server's credential
  (`make -C front test-r2`), and the deploy check against the hosted service: all need the
  owner's secrets.
- A deploy of the front service while a user works, and a deploy of the slice service while
  a slice runs (the old process's bound at 20 s), at Railway.
- That `environmentPatchCommit` gives an instance with every default Railway gives a service
  created there: the slice service's production instance, made so, deployed and passed its
  checks.

## Commands

```
make -C deploy install && make -C deploy test      # 119 passed in about 1 s, coverage 100%
make -C front test                                   # 2,846 passed in about 31 s, coverage 100%
make -C slice test                                   # 2,228 passed in about 28 s
make -C delivery test                                # 3,067 passed in about 28 s
make -C wizard test                                  # the tools 361 passed
PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright make -C together test   # 12 passed in about 29 s
```

Run Sat 2026-12-05 about 19:40 PT, after the helpers' branches were merged; the contract
scripts pass.
