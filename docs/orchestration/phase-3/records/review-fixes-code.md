# Phase 3, lane review-fixes-code: the record

Built Sat 2026-12-05, evening, Pacific time, on the branch `phase-3/review-fixes-code` from
`origin/phase-3/hosting` at `742b11a`, with the branch `phase-3/review-fixes-background`
(findings 1, 4, 5 and 6 of the deploys review, built by a second agent in its own worktree)
merged into it. It fixes the code findings of phase 3's final review: the security lens
(`final-review-security.md`), the documents lens's M1, S1, S5 and S8, and the deploys lens,
under the orchestrator's rulings, and builds four later decisions of the owner's. The
documents this lane changes were first taken whole from `origin/phase-3/hosting` (the
documents lane's text, commit `dc8a713`), so that its changes to them are made on that text.

## Each finding, and what was done

### The security review

| Finding | Done |
|---|---|
| F1, the DNS guard took its names from the file it guards | The zone, the hosted address and its two DNS names are constants of `deploy/penguin_deploy/config.py` (`ZONE`, `HOST`, `ADDRESS`, `DNS_NAMES`); the loader refuses another zone or any address but `https://penguinslicer.popcornpenguins.com` exactly; the setup command refuses settings made by hand with either; the Cloudflare client itself guards every zone and record name, and every record name is checked before any is written. Tests in `deploy/tests/test_settings.py`, `test_setup.py`, `test_clients.py` |
| F2, the slice service's reachability check failed open | `setup._reachable_only_as_designed`: `domains` must be an object of two lists, the service's TCP proxies are asked (`Railway.tcp_proxies`, the query BELIEVED from Railway's public schema), and an answer of another shape fails (`Unsafe`); a TCP proxy on either service fails. The stand-in marks what is SEEN and BELIEVED |
| F3, the development identity started on an `https` address | Refused whenever `PENGUIN_BASE_URL` is `https` (`settings._not_hosted`), beside the Railway check; `deploy/settings.toml` may not hold `PENGUIN_DEV_IDENTITY` (nor `ONSHAPE_CLIENT_*`). Tests that need a hosted front server with a user plant the cookie the front server sets (`front_helpers.sign_in`) |
| F4, Onshape token exchanges without limit | Failed sign-ins counted by address and for the whole service in the front server's `RateLimit`s; past either, `front.sign_in_limited` (`429`, `Retry-After`) on the failed sign-in page, its `error` line, Onshape not asked. **Proposed figures, for the owner: 10 a minute from one address, 100 from all.** Contract rows added. `front/tests/test_signing_in_limits.py` |
| F5, any text as the cookie key | `PENGUIN_COOKIE_KEY` and `_PREVIOUS` held to 64 hexadecimal digits, refused naming the variable and the length. Every test key, `together/`'s, the image check's and the calibration's made key changed to that form |
| F6, variables added by hand not reported | The setup command lists each variable of the two services the settings file does not name (Railway's own `RAILWAY_*` aside) and leaves it |
| F7, the account id printed | A variable whose value holds the account id is said without its value; every Cloudflare refusal has the account replaced by `<account>` |
| F8 | A document matter: left, as ruled |
| F9, IPv6 counted whole | `address_key` (the front server's `ratelimit.py` and the relay's `limits.py`): an IPv6 address counted by its /64, an IPv4-mapped one as IPv4; used by every limit counted by address (the relay's offers, downloads, unverified syncs and telemetry; the failed sign-ins) |

### The documents review (the code part)

| Finding | Done |
|---|---|
| M1 | The front server reads `PENGUIN_ONSHAPE_CLIENT_ID` and `PENGUIN_ONSHAPE_CLIENT_SECRET` only; a test holds that no file under `front/`, `deploy/`, `wizard/`, `slice/`, `delivery/` reads the old names (but the files that name them to refuse them) and that set beside the new ones they are ignored. `deploy/` gives the front service the identifier from the settings file and the secret from `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`. The calibration run takes the same two, serves on port 6238 at `http://localhost:6238`, and stops with a plain message when the port is taken. Every current instruction naming the old variables changed; dated records already marked superseded by the documents lane, `access-for-the-agent.md` marked at its head |
| S1 | `python -m penguin_deploy r2-calibration`: a bucket `penguinslicer-calibration-<8 hex>` made with the agents' token, keys derived from it, `make -C front test-r2` run with them, the bucket deleted (only a bucket of that form can be). The owner's credential tried by `python -m penguin_front check-credentials` (a write and delete under `credential-check/` in each bucket), run by the setup command before anything is given to Railway, alone as `check-credentials` |
| S5, S8 | Each command checks at its start what it needs (each variable, Railway's tool for `deploy`, `front/.venv`) and stops naming it before anything; a missing `railway` is a plain `RailwayError`, no traceback. **Ruled: no check script inside the front container.** The front image's checks run with docker (`image-check`); at Railway the deploy check's report of the joints shows what only the running container can; the slice container's script checks users, capabilities and a real slice, which the front container has no counterpart of. Said in the front server's details and the hosting guide |

### The deploys review

| Finding | Done |
|---|---|
| 1 (must fix), a failed deploy silences the old front server | By the second agent: a front server claims only on traffic (its `/health` answering 2xx, or a request that is not a health check; `/health/*` never claims), does no background work before; the newest rewrites its record every round, and one stood down takes the work back when the record is unchanged for 6 rounds (about 30 s at the gathering's 5 s), writing only if still stale; the relay's `take_up()`. Tests of the reviewer's scenario, a claim then death, two claims at once. Figures *proposed* in the details |
| 2, a deploy cut short leaves the record wrong | The record of what runs is `PENGUIN_DEPLOYED_COMMIT`, written only once Railway reports success; `PENGUIN_RELEASE_COMMIT` is only the build's. Tests: an interrupt during the upload, the request floor met during the wait. **The services at Railway carry no `PENGUIN_DEPLOYED_COMMIT` yet, so the next deploy deploys both** |
| 3, changed paths misparsed | `git diff --name-only --no-renames -z`, split on NUL; a test with real git: a move, a deletion, a non-ASCII name, a name with a space |
| 4, 5 | By the second agent: the named stop test now fails when either halt is removed; the three surviving mutations each fail a test (the deploy check's `since` one became moot when the check stopped reading the log) |
| 6 | By the second agent: every join of the front server's stop bounded inside `PENGUIN_FRONT_STOP_S` (5 s a loop, `log.stop()` written whatever runs); the slice service's stop's end shares 8 s, 28 s in all, inside its 30 s draining time |
| 7 | Seeds printed by `make -C delivery test` and `make -C deploy test`; the two made keys set in one change (`variableCollectionUpsert`, BELIEVED), and a front service with neither and never deployed given both, so a run cut short is taken up; how a `settings.toml` change reaches the containers said in `deploy/README.md` and the hosting guide; the deploy check compares only the front server's own clock (below) |

## Later decisions built (Sat 2026-12-05)

- **No read-only credential.** The log is read with keys derived from the agents' Cloudflare
  token (`front/src/penguin_front/token_keys.py`: the id from Cloudflare's check of the token,
  the user's then the account's, BELIEVED for the account's; the secret its SHA-256). The cost
  is stated where the design says who can write. The credential check tries the front
  server's pair only.
- **The deploy check reads no bucket and holds no credential.** A new no-sign-in route,
  `GET /health/joints` (`front/src/penguin_front/joints.py`, in the contract), reports only
  versions, moments of the front server's own clock and yes or no: `reduced`, `background_work`,
  each bucket's last write and last answered write (noted by both bucket forms' `put`), the
  slice service's version from the newest line of its log read and when, when the log was
  last gathered and when a log file was last written. The check passes when the version is
  the front service's, the front server does the background work, the state bucket answered
  a write since the start, a log file was written since the start or is not yet due (150 s),
  the slice service's log was read in the last 60 s and its version of the commit expected
  heard in the last 300 s; it asks for up to 150 s and names each joint still broken.
  Deploying and checking need Railway's token alone.
- **The client identifier** `DGRQIKS4MU7OR7WQKI2OJAFE33FCK3M25FK3KYA=` in `deploy/settings.toml`;
  its closing `=` held by tests in `deploy/` (read whole) and the front server (`%3D` in the
  approval address, whole in HTTP Basic; the stand-in's made-up id now ends in `=`). The app's
  registered facts are in the hosting guide.
- **The reduced form.** Without the Onshape app's values, signing in is not set up
  (`front.sign_in_unavailable`, a failure of the service, `503`, Onshape never asked; a valid
  cookie works); without both R2 values, both buckets in their folder form under
  `/var/tmp/penguin-front/` on the container's disk. One `reduced_form` line each at every
  start, `reduced` in the report of the joints. **How it shows in the deploy check's report:**
  its first lines, before any step, are one `WARNING  reduced: <plain words>` line for each
  reduction (for example `WARNING  reduced: signing in with Onshape is not set up (the
  Onshape app's secret or identifier not given): nobody can sign in`), and the check passes;
  with `--whole` a last step `FAIL  whole: runs reduced, without: sign_in, buckets` fails it.
  The deploy command passes `--whole` whenever its environment holds the owner's three
  values. The setup command names each absent value with what the service will lack and goes
  on (`--allow-missing-secrets` is gone); half an R2 credential still stops it.

## Rulings the owner may want to overrule

- The failed sign-in figures, 10 a minute from an address and 100 from all.
- Variables named `RAILWAY_*` are not reported by the setup command as set by hand (some,
  like `RAILWAY_RUN_UID`, change how a container runs).
- A front server hosted on folders given by setting counts as reduced (`buckets`), as the
  front server cannot tell a volume from its own disk.
- No check script inside the front container.
- The figures of the deploy check: 150 s for the first log file, 60 s for the slice log's
  reading, 300 s for its version.
- Of the second agent: 6 stale rounds to take the work back; 5 s a loop at the stop; 8 s for
  the end of the slice service's stop.

## Not verified inside the container

Everything at Railway, Cloudflare, R2 and Onshape: `tcpProxies`, `variableCollectionUpsert`
and the account token's check are BELIEVED; the reduced form's folders writable in the image
(believed: `/var/tmp` is open to every user in the Debian base image; the image was never
built here); the first deploy without `PENGUIN_DEPLOYED_COMMIT` deploying both services.

## Files outside the lane's own folders

Contracts: `contracts/wizard-front-server.md` (`GET /health/joints`, `front.sign_in_limited`,
`front.sign_in_unavailable`), `contracts/error-report.md`; from the second agent,
`contracts/relay-caller.md` (`take_up()`). `wizard/src/slicing.js` and
`wizard/tests/fakes/front_server.js` (the two new codes); `together/joined/servers.py`,
`together/joined/onshape.py`, `together/tests/test_browser_sign_in.py`. Documents: the spec,
the architecture, the phase 3 plan, the hosting guide, the closing guide, the owner's steps,
the access guide, `CLAUDE.md`, and the front server's and printer delivery's guides and
details.

## Suites

Each in random order, its seed printed, Sat 2026-12-05 20:30 PT:

```
make -C front test      # 2,989 passed, 34 s; make -C front coverage: 100%
make -C delivery test   # 3,076 passed (2,845 subtests), 37 s
make -C deploy test     # 195 passed, 0.2 s; make -C deploy coverage: 100%
make -C slice test      # 2,232 passed, 29 s (`make -C slice sync` first)
make -C wizard test     # 1,541 on Node and 361 in pytest, passed
make -C together test   # 12 passed, 30 s (PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright)
python3 contracts/scripts/check_user_words.py; check_to_be_built.py; check_no_old_name.py  # ok
```

One flake found and fixed at its cause: the front suite's guard on sleeping failed a test
under coverage on a busy machine when the standard library's `subprocess` polled a slow git;
the guard now lets `subprocess`'s own wait through (`front/tests/conftest.py`).
