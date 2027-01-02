# deploy: PenguinSlicer's hosting commands

The settings of the hosted service that are not secret, in [settings.toml](settings.toml),
and the commands that bring Railway and Cloudflare to them, release a pull request
([the release command](#the-release-command)), deploy a commit, check it and
walk it, run from this folder: `python -m penguin_deploy release --pr <number>`, `setup`, `deploy --commit <commit>`,
`check`, `check-credentials` (the owner's R2 credential tried on the two buckets, which
`setup` also does before it gives Railway anything), `r2-calibration` (an agent's calibration
run of the fake of R2, on a throwaway bucket of its own) and `walk`, and the Sentry commands
([Sentry](#sentry)). How and when to use them,
and what to do when something fails, is [the hosting guide](../docs/guides/hosting.md); why
it is built this way is [the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md).

Each command first checks that everything it needs is present (each variable, Railway's
command-line tool for `deploy`, the front server's environment `front/.venv` for the checks
and the walk) and stops, naming what is missing, before it changes anything. The deploy check
and the walk need Railway's token alone, and so does a deploy, but for a new connector version
([The connector version](#the-connector-version)): the check asks the front server's
report of its joints (`GET /health/joints`) and holds no credential, and the walk reads the
cookie key with that token. The deploy check is the front server's own
(`make -C front test-hosted`, [its steps](../front/README-details.md#running-hosted)), run by the
deploy command as a process; its step `docs` reads the documentation site's contents page and
one of its assets, so a deploy that lost the documentation fails there.

**A change to `settings.toml` reaches the running containers only with a deploy of every
service.** The setup command sets variables without a deploy, and the deploy command builds
only the services whose folders changed, which `deploy/` is not one of. After a merged change
to the settings file the release command does both. By hand it is `python -m penguin_deploy setup`,
then `python -m penguin_deploy deploy --commit <the commit that runs> --every-service`.

The DNS zone, the hosted address and its two records are constants of the code
(`config.ZONE`, `config.HOST`, `config.DNS_NAMES`), which the settings file may only repeat.
The record of the commit each service runs is `PENGUIN_DEPLOYED_COMMIT`, written only once
Railway reports that deploy succeeded.

The commands use Python's standard library only. Their fast suite, `make -C deploy test`
(random order, its seed printed), runs them against stand-ins for Railway and Cloudflare
(`tests/fakes.py`) and for the hosted front server as the walk meets it
(`tests/front_standin.py`), each behaviour of a stand-in marked as seen at the real service,
with where, or believed.

## The release command

`make -C deploy release PR=<number>` takes one open pull request to a verified running release. **It
is the only way to release.** `ARGS=--dry-run` looks at everything and changes nothing.

It ends in one line, with status 0 or 1 (`make` turns any failure into its own 2):

- `release: ok ...`
- `release: STOPPED at <step>: <why>; <merged or not, deployed or not>; <what to do>`

Run the same command again after any stop. It keeps no file of its own: each run reads from GitHub,
Railway and the hosted address where the release is, and goes on from there.

1. **Everything it needs, before anything changes:** the tools and credentials, by name; the pull
   request open, into `main` and mergeable; its checks; a clean checkout of `main` with nothing
   GitHub's lacks; no deploy under way; nobody slicing, sending or printing; Sentry answering. All
   that is not ready is said, and the last line names the first.
   - Who slices, sends or prints is read from the last ten minutes of the log, where the slice
     service and each printer say their state once a minute (a printer of an Onshape group whose
     record is reduced at each change and every five minutes, in `printer_state`). The log runs a minute or two behind. It
     is read again just before the deploy.
2. **The checks** (`penguin_deploy/checks.py`), waited for at most 90 minutes. The end of the wait is
   a stop.
   - Only GitHub's conclusion `success` on the head commit is a pass. Every check on it must pass, and
     those the changed paths call for must be there.
   - Jobs skipped by design are named in `SKIPPED_BY_DESIGN` there: `attest`, which runs for `main` alone.
   - A job GitHub gave up on because no computer was free is asked for again, at most three times. A
     job a person cancelled is not.
   - **When only Mac jobs had no computer** (the workflow Connector's two, and `pack` skipped for want of
     them), they are asked for again at most twice, and the release goes on without them. A Mac job that
     ran and failed stops it as any other does. A dry run stops here and says what lacks.
3. **The merge,** of the head whose checks passed and no other.
4. **The checkout moved forward to `main`,** and the command started again from the code it then holds,
   so a release is deployed and checked by its own code. `make -C front install` follows.
5. **The setup command,** when the pull request changed `settings.toml` or a service runs with
   other settings than the file gives it. In the second case both services are deployed.
6. **The connector's programs,** waited for at most 90 minutes when their code changed since the ones
   offered now, their build asked for again as in step 2. They are then put up for the owner's signature, and
   **the release does not wait for it:** it ships the signed ones offered already, and its last line says
   `WAITS FOR A SIGNATURE` with the code id. When their code did not change, or was built earlier than what is
   offered, nothing is put up, and the last line says why. `NOT_CODE` in `penguin_deploy/git.py` lists what
   is no code: Markdown files, `tests/`, `Makefile`, `.gitignore` and `rustfmt.toml`. Anything else in
   the folder is code. The code id is still of the whole folder.
   - When GitHub has no Mac free for `main`'s build either, it is asked for once more, for at most 45
     minutes. Then the release goes on without the new programs, and the last line says so. **To bring them
     out, run the same command again later.**
7. **The deploy,** by the deploy command's own code, of `main`'s newest commit, with the deploy check and
   the walk. When `main` holds other pull requests not deployed yet, they go with it: the line
   `ships along:` names each, before the merge and in a dry run too. Their checks are not looked at.
8. **What runs:** both services answer as the commit recorded for each; the programs offered were
   each fetched and held to their SHA-256 by the deploy check; of the paired printer connectors
   heard in the ten minutes before the front server's start, at least one is heard again within ten. One not
   heard three minutes on, while another is, is named in a `WARNING` line and in the last line, and stops
   nothing: users' computers sleep. No issue at Sentry is
   new or came back since the deploy. An issue marked resolved, and the deploy command's own errors,
   do not count.

Its tests (`tests/test_release.py`) run the whole command against the stand-ins, each stop among them.
As of Tue 2026-12-29 its reading steps have met the real services; the merge, asking for a job again, and
the deploy as part of this command have not.

## The connector version

Built Wed 2026-12-23 against stand-ins. That day a pull request's real build was fetched by hand with
this code, matched its digest and its report, and was refused as a pull request's; the bucket and a
build of `main` have not been met yet. The Rust printer
connector's programs are built by GitHub Actions, never here. A deploy finds the **connector
version** of its commit, keeps it in the bucket `penguinslicer-connector`, and puts its files into
`front/connector-version/` of the files it sends to Railway (`penguin_deploy/connector_version.py`,
[the design](../docs/specs/2026-12-22-rust-connector-design.md),
[the files](../contracts/connector-relay.md#a-connector-version)).

- **Two are shipped.** The one **offered** is signed by the owner, and is what downloads and updates give. The
  commit's own **waits for a signature** in the folder's `waiting/` while it is newer than that, until the owner
  has signed it ([below](#signing-a-connector-version)). When it replaces another that waits, that one goes too, in
  `waited/`: its signature may come while the deploy runs, and the new front server then offers it. One that
  the bucket holds with its signature is offered at once.
- **Which one is the commit's own.** Its code id is the first twelve digits of git's hash of
  `delivery/connector-rust/` at the commit, and its build time that of the last commit that changed the folder.
  In the bucket it is named by both, so code that comes back by undoing a change is another connector version. It is put
  up only when it was built later than the one offered, of another code id, with a change in a file of its code. A commit
  without that folder ships none.
- **What is offered now, and what waits,** is read from `/connector/current` and `/connector/waiting` at the hosted
  address. An answer that is lost, or that does not carry the front server's `X-PenguinSlicer-Version`, says
  nothing: it is asked for again after 2, 5 and 10 s. When nothing changes about either and the front server is not
  deployed, neither GitHub nor R2 is asked anything.
- **Where the files of the one offered come from:** the bucket, else its own download addresses, held to its
  signature by the front server's command `connector-bucket check`; a signature the bucket lacks is stored there.
  When neither has it, or what is offered could not be read, the signed one of the bucket built last takes its
  place. Before the first signature, the one served now goes on being offered, held to the SHA-256 at the addresses.
- **Where the commit's own come from:** the bucket, else the build GitHub made of the commit that last
  changed the folder on `main` (`git log --first-parent`), checked and then stored. Files that
  cannot be stored are not shipped.
- **Which build is accepted** (`penguin_deploy/github.py`): a run of
  [the workflow](../.github/workflows/connector.yml) from this repository's own `main`, started by a
  push or by a request; it succeeded; it ran at the commit that last changed the folder, or at a later one of `main`
  with the same folder; the results
  match the digest GitHub gives; the report names the commit the run was at, the code id and the build time; every file has the
  report's size and SHA-256, and each program carries that code id and no other. When several runs
  are of the commit, an accepted one is taken, else the newest speaks for them.
- **When the commit's own cannot be had**, the front server ships with the one offered now, and the one that waits
  goes on waiting. The deploy says why and ends with status 4. When only
  the connector changed, the front server is not deployed. Only when nothing signed can be had at all does the
  front server ship with none to offer, which a line beginning `WARNING` says.
- **`--require-connector`** stops with status 1, before either service is touched, unless the
  commit's own can be had. It waits at most 30 minutes for a build that is running, asking every
  30 seconds, and asks GitHub for a build once when there is none or its results are gone. Such a build is of
  `main`'s newest commit, since the workflow builds only the commit it runs at; when that one holds a later
  printer connector, none is asked for. A build
  that failed only because GitHub had no computer free for a job is asked for again, at most three
  times. Any other failed build is not asked for again: run it again at GitHub, then deploy again.
- **Without a Mac.** A build for which GitHub had no Mac free is never used in part. With `--require-connector` the
  Mac's build is asked for again, once. When GitHub no longer keeps the results for Windows and Linux, which is a
  day, a new build of all three is asked for in its place.
- **Clearing up.** After a deploy that shipped one, all but the newest 50 and those shipped are
  deleted from the bucket. A failure there is said and stops nothing.

It uses `GH_TOKEN` and the agents' Cloudflare token, from which the bucket's keys are derived for the
front server's command `connector-bucket` alone. Without either, a deploy goes on as above, and
so it does after any error of this step, an unexpected one among them, whose kind alone is said. Each call
waits at most 10 s for an answer. The addresses GitHub sends a download on to are given no token.

## Signing a connector version

Printer connectors install only what the owner signed
([the design](../docs/specs/2026-12-22-rust-connector-design.md#signing-an-update)). The owner signs on
a Mac with one script, [sign-connector.sh](sign-connector.sh), which is kept there and run with no
arguments:

```
~/sign-connector.sh
```

It says which connector version waits, or that none does; has GitHub confirm that `connector.yml` built this on `main`, and
at which commit; refuses one that names another commit, or a build time still to come; prints the
build time and the address of all changes since the one signed last, those to the workflow among them; lets minisign ask for the
password; sends the signature, and prints PenguinSlicer's one-line answer. The password and the key are seen
by minisign alone. It keeps the commit it signed last in `~/.minisign/penguinslicer-last-signed`.

**Once, on the Mac:**

```
brew install minisign gh
gh auth login
mkdir -p ~/.minisign
minisign -G -E -p ~/.minisign/penguinslicer.pub -s ~/.minisign/penguinslicer.key
tail -1 ~/.minisign/penguinslicer.pub
curl -fsSo ~/sign-connector.sh https://raw.githubusercontent.com/6238/PenguinSlicer/main/deploy/sign-connector.sh
chmod +x ~/sign-connector.sh
```

`-E` is needed: without it minisign 2.0.1 makes a key of another kind, which the printer connector cannot check.
The line `tail` prints, which begins `RW`, is the public key. It goes into
`delivery/connector-rust/public-keys.txt`, and no connector version can be built for release before it is there.
Keep a backup of the key file, and the password, where neither will be lost: nobody else has them
([changing the key](../delivery/connector-rust/README.md#the-signature-of-an-update)).

Its test (`tests/test_sign_connector.py`) has stand-ins for minisign, `gh`, `curl` and macOS's `date`. On Sat
2027-01-02 it was also run by hand with the real minisign 2.0.1 against a real front server on one Linux machine.
It has not yet run on a Mac, nor met a real attestation of this workflow. What it asks of `gh` was tried that day on an
attested file of another public repository.

## Sentry

The front server and the slice service send their errors and the lines of their long work to
one Sentry project, `penguinslicer`, in the Sentry organisation the statbotics mirror also
uses ([the design](../docs/specs/2026-12-15-sentry-design.md)). The deploy command is the
third sender: it sends its own run lines and the error of a failed step. Everything about
Sentry's side is made and read by the commands here, with `SENTRY_AUTH_TOKEN`, which only
these commands read and which no service holds.

**The calibration run reached step 3 on Wed 2026-12-16**
([its record](../docs/orchestration/sentry/records/2026-12-16-calibration.md),
[the plan's section](../docs/plans/2026-12-16-sentry-plan.md#the-calibration-run)): every
sender's test error and line were sent and read back. The stand-in for Sentry, `FakeSentry`
in `tests/fakes.py`, marks each behaviour SEEN (at the mirror, or at that run, against the
real Sentry) or BELIEVED, as the stand-ins for Railway and Cloudflare do; a statement below
about how Sentry answers is believed unless its mark there says seen. What the run corrected:
one error read whole carries `fingerprints`, `tags` as a list of key and value, the sent
extra under `context`, `title` and `groupID`; an issue's title follows its newest error; an
error on a resolved issue reopens it (whether that mails is not known: no command reads the
alert's fire history,
[the backlog's entry](../docs/plans/penguin-slicer-plan.md#reading-the-alerts-fire-history)); and the
month's use lags what Sentry accepted, so `sentry-usage` and the deploy's last line say so
and nothing waits on the count. The suite cannot reach the real Sentry: `tests/conftest.py` removes
`SENTRY_AUTH_TOKEN` and every `PENGUIN_SENTRY_*` variable from each test's environment and
makes the default opener raise (`tests/test_no_real_sentry.py`).

**The organisation and the host.** `settings.toml` leaves `[sentry] org` and `host` empty,
because the repository is public; `project` is `penguinslicer`. Each Sentry command finds
the organisation's slug in `SENTRY_ORG` and the interface's host in `SENTRY_HOST` when they
are set, and otherwise in what `SENTRY_AUTH_TOKEN` itself names, when it is an organisation
token (`config.token_names`; BELIEVED, never tried against a real one). A user token
(`sntryu_`) names nothing (SEEN, Wed 2026-12-16): a command that reads Sentry then asks
`GET https://sentry.io/api/0/organizations/` once (`sentry.organisation_of`) and takes the
`slug` and `links.regionUrl` of the one organisation listed. None or several listed, or the
call failing, stops the command before it changes anything, saying how many and that
`SENTRY_ORG` and `SENTRY_HOST` settle it; the deploy instead goes on without its Sentry
lines. A value of the wrong form is not taken. Without the token a command stops naming
the token and whichever of the two is missing. The owner supplies nothing new.

**The commands**, each `make -C deploy <target>` (or `python3 -m penguin_deploy <command>`),
all outside every suite, every time printed in Pacific time with its weekday and date:

| Target | What it does |
|---|---|
| `sentry-setup [ARGS=--new-key]` | Brings the project to what the design says: created with platform `python` and no default alert rules, `scrubIPAddresses` true, spike protection found on, and the mail workflow `penguinslicer: mail on a new issue` (a new issue, a resolved issue back, an issue reappearing; frequency 0; mailing the organisation's one member; linked to the project's issue stream). Prints `found`, `created`, `changed`, `not created` or `refused` for each item. It refuses to create, change or delete anything whose slug does not begin `penguinslicer`, refuses to go on when the organisation has more than one member, and creates no monitor. `--new-key` makes a new client key |
| `sentry-repeating HOURS=` | Faults with repeat lines in the span, by sender: the fingerprint, its issue, when it was first sent, its repeats, when last seen |
| `sentry-recent MIN=` | PenguinSlicer's issues with an error in the span, new or reopened, and each open issue with an error after the last deploy marked `reopened after deploy, not resolved` |
| `sentry-logs MIN= [QUERY=]` | PenguinSlicer's log lines in the span, by the most accurate search. Every line carries `kind`, so `QUERY=kind:early_warning` gives the early warnings |
| `runs HOURS=` | The run lines by work (slice jobs, delivery jobs, sweeps, deploys): finishes by outcome, the slowest, starts with no finish; slice jobs past 0.8 of their time or memory; failed slice jobs by code |
| `requests HOURS=` | The summary lines by request type, then the twenty slowest requests |
| `failures HOURS=` | The failures users could act on, by component and code |
| `sentry-usage` | The billing month's errors (the month starts on the 14th): PenguinSlicer's, the organisation's other projects as one figure, and the total of 5,000; the log bytes of 5 GB; and that Sentry counts late, so errors sent recently may not be in the figures yet |
| `sentry-resolve ISSUE=` | Marks one issue of `penguinslicer` resolved; refuses an issue of another project |
| `sentry-test MARK=` | Sends the deploy command's own test error and line, then reads back the marked error and line of each sender and the release's first summary line, for up to 300 s; exits 1 naming anything not read back, or any planted value that arrived. The planted values are every sender's DSN's key and the values each service's own `sentry-test` plants, listed in [contracts/examples/sentry-test-planted.json](../contracts/examples/sentry-test-planted.json) (`sentry_read.PLANTED`, held to that table by the suite, as are the senders' own values by theirs); each is matched exactly, with its letter case, in every item read back, and the word "planted" in a test send's own text is none of them |
| `sentry-hosted-test MARK=` | Runs each service's own `sentry-test` in its container through `railway ssh`. It needs an `ssh-agent` holding a key registered at Railway: `railway ssh keys add` names a key the agent holds by its comment or fingerprint, with `SSH_AUTH_SOCK` set; given a path to a `.pub` file (`--key <path>`) it answers `Key not found` (seen Wed 2026-12-16). Each service's output comes with two extra lines from `railway ssh`, the agent's key named and, at first contact, the known-hosts warning |
| `sentry-workfolder-check` | Whether the slice service's work folder survives a restart at Railway: refuses while a slice job is listed, writes a marker in `/work`, kills the slice service process once, and looks for the marker once it serves again |
| `sentry-key-disable`, `sentry-key-enable` | Mark the project's client keys inactive, which stops every send at once, and active again |
| `sentry-revoke-key KEY=` | Revokes one old client key, never the one stored at Railway (it reads that with `RAILWAY_API_TOKEN`) |
| `sentry-calibration` | The calibration run's read-only calls, saved as shapes in `tests/data/sentry/`: key paths, types, status codes and counts, and no value but the slug `penguinslicer`. An agent who did not record them reads every file before it is committed |

`MIN` defaults to 60 and `HOURS` to 24. The token and the DSN print as `[removed]` in every
line, and every call has a timeout.

**The DSN and `setup`.** `setup` reads the project's DSN with the token and, for each service
marked `sentry_dsn = true` in `settings.toml`, writes `PENGUIN_SENTRY_DSN` first and
`PENGUIN_SENTRY_REQUIRED` (`"1"` in the settings file) only once the service holds a DSN, read
now or stored before. So no service ever holds the requirement without the DSN, and a
deploy never fails for want of it. When Sentry does not give the DSN, `setup` prints
`sentry: DSN not read, left as it was`, leaves a stored DSN alone, and, after everything else
is set, exits 1 naming each marked service that still holds none. The DSN is never printed.

**The off state.** Under both services in `settings.toml`, by pull request: `sentry_dsn =
false`, and `PENGUIN_SENTRY_REQUIRED = "0"` in each `variables` table. Then `setup` writes the
requirement `0` first and removes `PENGUIN_SENTRY_DSN`, and a deploy with `--every-service`
gives the containers the change. Neither service sends, and both start. The deploy command
never writes these variables, so a later `setup` or deploy keeps the state. To stop at once,
before that deploy, `sentry-key-disable`: the senders' sends are then refused, and they count
them as drops; `sentry-key-enable` undoes it.

**A new key.** `sentry-setup ARGS=--new-key`, then `setup` (it writes the new DSN to both
services), then a deploy with `--every-service`, then `sentry-revoke-key KEY=<the old key>`.
A leaked DSN is replaced this way; the owner revokes nothing.

**The deploy command's own lines.** When it can read the DSN, `deploy` sends a run line at its
start, one every 60 s, and one at its finish, sharing one trace, with the services, commits,
steps, the check and the walk. A failed step sends one error holding the step's name, exit
code, time and line number, never a line of its output. At its end it prints the month's use,
PenguinSlicer's and the organisation's together, with a warning past 2,500. Sentry not
answering never stops a deploy or changes a step's status: it prints `sentry: not sent: no
DSN` or `sentry: month's use not read` and goes on.

## The printer connector's debug mode

**Temporary**, for [the camera's calibration](../docs/specs/2026-12-22-printer-camera-design.md#the-debug-mode),
and taken out when it ends. Both commands read the cookie key at Railway, as the walk does, and
give it on standard input to the front server's own code (`penguin_front.connector_debug`),
which signs; the key is never printed. They reach a printer connector only while the person at
its computer has started it with `--debug-mode`.

- `make -C deploy connector-debug` lists the printer connectors in debug mode.
- `make -C deploy connector-debug ARGS="--script <file> --out <folder>"` sends a test script,
  prints its output and writes its files. `--script` may be given again (the files are joined in
  their order); `--name`, `--time-limit` (120 s, at most 300), `--connector` and `--printer` too.
- `make -C deploy camera-calibration OUT=<folder>` sends the camera's series
  (`delivery/scripts/camera/`).

The folder must be outside the checkout: pictures never go into the repository. A script is
held to what the calibration needs, camera reads and the light
([debug_child.py](../delivery/connector/penguin_delivery_connector/debug_child.py)); anything else
that would be sent to the printer needs the owner's word first.

## The walk

After every deploy, once the deploy check passes, the deploy command runs **the walk**
(`penguin_deploy/walk.py`; `python -m penguin_deploy walk` or `make -C deploy walk` runs it
alone): the hosted service used as a signed-in user would, from who is signed in to a slice
of a tiny part downloaded and signing out, as **the test identity**, a made-up user defined
once in `front/src/penguin_front/walk_identity.py`. It reads the cookie key from the front
service's variables at Railway (one request) and has the front server's own code seal the
cookie, so it needs `make -C front install` and nothing else: no Onshape sign-in, no new
credential. The key and the cookie are never printed. It never starts a sign-in, so it
passes against the front server's reduced form (no Onshape app's identifier or secret, the
buckets on the container's own disk), where a cookie already made still signs in and
signing out and "not signed in" work as ever.

- **Target:** under 30 seconds against the hosted address when the slicer is free
  (`walk.TARGET_S`); most of it is the slice. Against the real front server and slice service
  on one machine it takes about 0.3 s with the slice service's stand-in for Orca and with the
  real Orca alike (an aarch64 Linux machine, Sat 2026-12-05), the real Orca slicing the tiny
  part in about 0.2 s. A passing walk prints two lines, its total and its three slowest steps
  among them; a walk over its target passes and says so. Nothing fails on time alone but the
  bounds against a hang.
- **Bounds** (`walk.Limits`): three minutes for its turn at the slicer (then "the slicer was
  busy", status 3, not a failure), two minutes for its slice once running, 30 s for a
  request, 45 s for a progress stream that carries nothing.
- **Statuses** of the commands: 0 done; 1 failed (a deploy, the deploy check or the walk);
  2 refused; 3 the walk not finished because the slicer was busy; 4 everything passed, and the
  front server does not serve the connector version of the commit deployed.

Its tests: `tests/test_walk.py` in the fast suite (each step failing, a held-back stream, a
busy slicer, a missing key, a cookie the server refuses, the key never in any output); the
walk whole against a real front server in the reduced hosted form and the real slice service
with the stand-in Orca in the joined suite (`together/tests/test_deploy_walk.py`), and with
the real Orca (`together/tests_orca/test_real_orca_deploy_walk.py`, in
`make -C together test-orca`).
