# Slice service

**This is the builder's document for the slice service.** The guide beside it,
[README.md](README.md), is what the owner reads and decides from. This file holds what a
builder needs that the guide leaves out: the code-level names (routes, settings, error
codes, constants and tests), every measurement in full, and what is to be built, in order.
Where the two differ, the guide is right and this file is to be corrected. The names and
shapes that pass between components are fixed by [the contracts](../contracts/README.md),
which win over this file for those. Everything in this file outside the section
[To be built](#to-be-built) is true of the code as built; a difference there between this
file and the guide is reported to the owner, not corrected in either file.

Takes a [plate configuration](../contracts/plate-configuration.md) (the parts, each named by
the hash of an STL file uploaded before it into the part store, where each instance of a
part sits on the plate and how it is turned, the printer, filament and process profiles
with setting overrides), runs Orca Slicer headless, and returns a
[sliced file](../contracts/sliced-file.md) (`.gcode.3mf`) with its summary. Slicing one
plate configuration is one slice job. Every failure becomes an
[error report](../contracts/error-report.md); a running slice job sends
[progress reports](../contracts/progress-report.md). It knows nothing of Onshape, users,
web sessions or printers.

## Where it stands

The phases named here are those of [the plan](../docs/plans/penguin-slicer-plan.md).

**Built and tested** (on `main` on Sat 2026-11-28, at the end of phase 2): the HTTP
interface, the checks on every part before Orca runs, slicing with the pinned Orca 2.4.2, Orca's own stages and
percentage as progress, ending a slice job early and cleanup that leave no Orca and no
files, the memory watchdog at a 2,000 MB memory ceiling, Orca's reasons read from its
`result.json` and its debug log, one log line per slice job transition, and
`make upgrade-orca` with the upstream check. The fast suite covers every branch of the
package. The real-Orca suite slices 100 spacers in a 10 by 10 grid and the eight real
parts of the Popcorn Penguins' robot, alone and on mixed plates. The other reference
plates (a plate of several different functional parts, a full plate of small instances,
one, two and three large organic parts, and those with supports on) were measured with
`scripts/measure_plate.py` (see [Plate limits](#plate-limits)). Of phase 2, the shared set of
plates for the two placement checks is built (see
[Shared plates for the placement checks](#shared-plates-for-the-placement-checks)), and so
are items 1 to 4: the user key on every request, one part uploaded by itself into the part
store, its units beside it, and the plate configuration in its phase 2 form, parts named by
hash and an instance turned by a rotation (see
[The user key, the part store, units and the plate configuration](#the-user-key-the-part-store-units-and-the-plate-configuration));
the shared plates now go through `POST /slices` after their parts are uploaded. Items 5 and
6 are built too: the table of settings, generated from Orca 2.4.2's source with every
process setting classified and served by `GET /settings-table`, and every setting of it
accepted in `overrides` under Orca's own name (see
[The table of settings](#the-table-of-settings)). Items 7 to 9 are built as well: a plate's
later slice job replaces its earlier one and a repeated submission is answered with its
first attempt's slice job (see
[A plate's slice jobs: repeats, replacement and the places](#a-plates-slice-jobs-repeats-replacement-and-the-places)),
every waiting slice job's report says how many are ahead and every slice job ended early
says why, and a slice job goes on without its page (see
[Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)). Items 10 to 13
are built: a slice job remembered for two hours and its sliced file deleted once the front
server has stored it, and the route that lists the slice jobs (both under
[Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)); a sliced file of
at most 50 MB (see [Plate limits](#plate-limits)); and Orca's own sentence on the two
failures about a gap (see [Orca Slicer](#orca-slicer)). Items 14 to 18 finish phase 2: a
stop that finishes the running slice (see [Asked to stop](#asked-to-stop)), "print the rest
later" in the sentences (see [Error codes](#error-codes)), the log the front server collects (under
[Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)), the shared plates
through the HTTP interface (item 17), and the slice service's half of each row of the restart
table (see
[The slice service's half of each row of the restart table](#the-slice-services-half-of-each-row-of-the-restart-table)).
Everything phase 2 asks of the slice service is built; a part laid on a face of its convex
hull that bridges a hollow, so that it touches the plate only along edges, is refused by the
pinned Orca unless supports and a raft are on, and the slice service says so
(`slice.rests_on_an_edge`).

**The owner's feedback on the phase 2 review** (built Wed 2026-12-02): four slice jobs
waiting behind the running one (item 18, see
[The places](#a-plates-slice-jobs-repeats-replacement-and-the-places)); a stop that goes on
answering until the front server has gathered every log line, at most 10 s, which since
phase 3 holds on one machine only (item 19, see [Asked to stop](#asked-to-stop), steps 5
and 6); a part of at most 7,864,320 bytes and 157,284
triangles, and every size a user reads in megabytes of 1,048,576 bytes (item 20, see
[Plate limits](#plate-limits)); the error reports' messages and remedies as the error
report's contract gives them, the inside detail in the log line only (item 21, see
[Error codes](#error-codes)); the four text settings neither offered nor accepted (item 27,
see [The table of settings](#the-table-of-settings)); the seconds expected kept in every
progress report and log line (item 15, under
[Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)); and the spacing
rule measured between shadows, so that parts nested by hand pass (item 14, see
[Shadows](#shadows) under [Plate limits](#plate-limits)).

**Phase 3, hosted on Railway** (built Sat 2026-12-05, the lane `slice` of phase 3, tested in
the fast suite and, for the image, by the slice container's checks, which passed on Railway
the same day; [its record](../docs/orchestration/phase-3/records/slice.md) and
[the slice-image record](../docs/orchestration/phase-3/records/slice-image.md)): the time limit and
the places as settings, the hosted memory ceiling of 6,000 MB as the slice container's
setting, the command that measures plates of rising weight on the slice container (see
[Settings](#settings) and [Measuring on the slice container](#measuring-on-the-slice-container));
the comment line on a quiet progress stream and the three new kinds of log line (under
[Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)); Orca as a Unix
user of its own ([Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)); the
slice container's image, its start command, listening on Railway's private network over
both IPv4 and IPv6, and a new Orca version as a new image
([The slice container](#the-slice-container)); and the previous release's examples kept
in the fast suite ([Two versions side by side at a deploy](#two-versions-side-by-side-at-a-deploy)).
Of the hosting design ([the phase 3 hosting spec](../docs/specs/2026-12-05-phase-3-hosting-design.md),
built Sat 2026-12-05 in the fast suite; the image's part is checked in the running slice
container): the health route `GET /health` for Railway's health check
([The HTTP interface](#the-http-interface)), the slice service's version on its health
route and its start and load lines, written by the image's build from the commit the deploy
command gives it ([The slice container](#the-slice-container)), and the stop's own bound,
under which a stop at a deploy ends before Railway's draining time and does not wait for its
lines to be gathered ([Asked to stop](#asked-to-stop), step 6, and [Settings](#settings)).
One series of measurements was made on the slice container on Railway on Sat 2026-12-05,
eleven plates up to 2,562 MB and 29.8 s ([Measuring on the slice container](#measuring-on-the-slice-container));
it keeps the memory ceiling at 6,000 MB, the time limit at 240 s and the places at one and
four, and leaves a plate between 2,600 MB and the ceiling to measure
([To be built](#phase-3-hosted-on-railway)).

**Errors and long work in Sentry** (of [the Sentry plan](../docs/plans/2026-12-16-sentry-plan.md),
built Wed 2026-12-16, from [the design](../docs/specs/2026-12-15-sentry-design.md) and
[its details](../docs/specs/2026-12-15-sentry-design-details.md)): the slice service's own
Sentry sender, made before the settings are read, with its gate, its routing through
`SafeLog`'s hooks, its records in `<work>/sentry/`, its excepthooks, its error at a failure at
start and at a restart without a stop, its day's ceilings, its flush at the stop and
`python -m penguin_slice sentry-test` ([The slice service's Sentry sender](#the-slice-services-sentry-sender));
the slice job's start figures, its progress line every `PENGUIN_SLICE_SENTRY_PROGRESS_S` and
its finish figures (`stage_s`, `failed_stage`, `exit_code`, `signal`, `orca_sentence`,
`memory_share`, `time_share`; [The slice job's lines for Sentry](#the-slice-jobs-lines-for-sentry));
and the four settings ([Settings](#settings)). Tested in the fast suite against the fake
sender and a fake ingest on loopback, and tried against the real Sentry on Wed 2026-12-16
in the calibration run ([the plan](../docs/plans/2026-12-16-sentry-plan.md#the-calibration-run),
[the record](../docs/orchestration/sentry/records/2026-12-16-calibration.md)): step 3 sent
`python -m penguin_slice sentry-test`'s error and line from the slice container and read
both back, and step 4 (`make -C deploy sentry-workfolder-check`) killed the slice service
process at Railway, found its marker still in `/work` when it served again, and saw the
error "Slice service restarted without a stop". What real Sentry does beyond what that run
read is believed.

**Stage 1 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)**
(built Thu 2026-12-17 by its units 1A, 1B, 1C and 1J, tested in the fast suite and, where
named, with the real Orca under the real-Orca lock; shipped that day; the build records are
[1A](../docs/orchestration/before-other-teams/build/1A.md),
[1B](../docs/orchestration/before-other-teams/build/1B.md),
[1C](../docs/orchestration/before-other-teams/build/1C.md) and
[1J](../docs/orchestration/before-other-teams/build/1J.md)): the wider profile catalog
(every single-nozzle Bambu Lab printer type, its flows, the grouped files and `index.json`,
the offered list, the table of layers, the catalog loaded once at start, `nozzle_flow` and
`printer_model`; [Profiles](#profiles)); the one-off slice per printer type and nozzle
([The one-off slice](#the-one-off-slice-per-printer-type-and-nozzle)); the stored table of
settings in format 2 with the filament settings, `default`, `follows_nozzle` and the format 1
copy kept ([The table of settings](#the-table-of-settings)); a plate's `filament_overrides`
checked and written into the slice job's own filament profile, the one check of a profile's
changes with `PRINTER_LIMITS`, and the four new routes
([Filament settings and the one check](#filament-settings-and-the-one-check)); the three
new codes ([Error codes](#error-codes)); and the start's figures with the whole catalog
([The start with the whole catalog](#the-start-with-the-whole-catalog)). The words of the
service's failures, "Tell PenguinSlicer developers what you were doing when it happened.",
changed in the same stage (1A).

**Not built or not known:**

- Orca 2.5.x cannot be taken yet (see
  [Taking a new upstream version](#taking-a-new-upstream-version)).
- A part whose first layer is empty gets only the general sentence, since the pinned Orca
  writes its reason to no file; only a patch to Orca could surface it, and there is none.
- Parts that intersect themselves are not detected before slicing; the expected time is
  only within about a factor of two; the peak in the log can be under Orca's true peak for
  an Orca that fails between two of the watchdog's samples.
- Not measured: the disk held by the part store and by finished slice jobs, which keep
  their sliced file until the front server has stored it, or for two hours when nothing
  collects it; how many slices a host can run at once. Every measurement is
  from aarch64 Linux machines (almost all from one with 4 CPUs, and nine plates of the
  memory model's fit from another) but the eleven plates measured on the slice container
  at Railway on Sat 2026-12-05, with Orca's processor time
  ([Measuring on the slice container](#measuring-on-the-slice-container)); no plate between
  2,600 MB and the hosted ceiling has been measured anywhere. The slice service's start and
  memory with the whole profile catalog are measured on an aarch64 Linux machine only, not at
  Railway ([The start with the whole catalog](#the-start-with-the-whole-catalog)).
- The built-in default's profiles are refused by Orca on the H2S's 0.8 mm nozzle, an open
  finding no check holds ([Filament settings and the one check](#filament-settings-and-the-one-check)).

**What the phases still need from it** is in [To be built](#to-be-built), by phase. No
sentence of its error reports names a role or "the print server" (see "Plain words" under
[Error codes](#error-codes)).

## To be built

This section holds what [the guide](README.md) requires of the slice service that the code
as built does not yet do, by the phase of [the plan](../docs/plans/penguin-slicer-plan.md)
that builds it: phase 2 ran everything on one machine and is built, phase 3 hosts it on Railway.
Phases 4 (inside Onshape) and 5 (the real printer) change nothing here: parts from Onshape
arrive as any part does, and printing does not pass through the slice service. Each item
links the guide's section and the contract's request or shape it implements, and says what
it builds, its names and figures, what it replaces in the code as built, the error reports
it produces and the tests it needs. When an item is built, its text moves into the body of
this file and out of this section, and [README.md](README.md) is updated to match. The ids
in brackets name decisions in
[the map of the hosted architecture's decisions](../docs/orchestration/hosted-architecture/decision-map.md).

**Names.** A name a contract fixes is written here as the contract writes it, with no
mark: the fields of [the plate configuration](../contracts/plate-configuration.md#the-form-built-in-phase-2),
[the table of settings](../contracts/settings-table.md#fields),
[the error report](../contracts/error-report.md#fields) and
[the progress report](../contracts/progress-report.md#fields); the constant
`MAX_PLATE_CONFIGURATION_BYTES`; the shape of an uploaded part's record; and the codes
`slice.part_missing` with `missing_parts`, `slice.bad_units` and `slice.stopping`, which
[the contract between the wizard and the front server](../contracts/wizard-front-server.md)
names; and everything of the slice service's own HTTP interface in phase 2, which
[its contract](../contracts/slice-http-interface.md) fixes for this builder and the front
server's alike: every route, the header `X-Penguin-User-Key`, every answer's shape and status,
the list of slice jobs, the log's route, and the codes `slice.no_user_key`,
`slice.bad_request`, `slice.bad_units`, `slice.stopping`, `slice.output_too_large`,
`slice.file_gone`, `slice.not_ready` and `slice.unknown_job`. Only the slice service's own
settings, constants, file names and test names are marked *proposed*; the builder settles
those while building.

**Tests.** Every failure a caller can see is an error report with a test in the fast suite
that produces it on purpose, through the code that really raises it, and states its
sentence, remedy, action, retryable flag and evidence (`tests/test_errors.py`). No test
sleeps or waits a number of seconds: time passes through a fake clock the test moves, the
time limit's timer is `slicer.TIMER` replaced, Orca is `tests/fake_orca.py`, and where
events race or cross a connection (a stream and a stop, a replacement and a running Orca,
a restart and a fetch) fakes put them in an exact order and the test waits on an event,
never on a duration.

**Open items.** Each item the guide still lists as undecided or unmeasured is named below
where it bears on the work, in one line with a link to it in the guide. Nothing is built
past such an item; where the work cannot wait, the line says which reading to build.

### Terms used below

- The **front server** is everything behind the address the browser talks to (in
  `front/`, see [its guide](../front/README.md)). It is the only caller of the slice
  service: it passes parts and plate configurations through with the user key, follows
  every unfinished slice job, fetches and stores each sliced file and collects the slice
  service's log lines. The **wizard** is the code in the browser; "the page" is the wizard
  open in one browser tab. In phase 2 the front server is a process on the one machine;
  hosted, it has a container of its own.
- The **slice container** is the container on Railway that runs one slice service process
  and nothing else.
- The **user key** is the signed-in user's Onshape id, which the front server passes with
  every request about a part or a slice job to say whose it is. The slice service compares
  user keys and never interprets them.
- The **part store** is the slice service's folder of uploaded parts, each kept under its
  user key, the SHA-256 hash of its bytes and its units label, for two hours after it was
  last used. It is a cache: the browser's storage is the record of a user's parts.
- The **plate's id** (`plate_id`) and the **submission's value** (`submission_id`) are the
  two values the page makes and every plate configuration carries
  ([The plate and the submission](../contracts/plate-configuration.md#the-plate-and-the-submission)).
- A slice job **ended early** is one whose final progress report has the state
  `cancelled` and a `cancel_reason`; the code calls ending it early cancelling it.
- A **follower** of a slice job is a connection that follows its progress stream.
- A **progress stream** is the connection of server-sent events on which a slice job is
  followed: as built, `GET /slices/<job>/events`.
- The **table of settings** describes every setting a plate configuration may replace,
  with, in format 2, the catalog's printer types and nozzles ([its contract](../contracts/settings-table.md)).
- The **state bucket** is the store where the front server keeps what must outlast a
  restart, the sliced files among it; the **log bucket** holds the log as files. The slice
  service holds no credential for either.

### What the other documents decide

These are decided and explained elsewhere; the slice service is built to fit them.

- **Who reaches the slice service.** The browser talks only to the front server, which
  calls the slice service over Railway's private network, so the HTTP interface is not
  reachable from the internet and the browser never makes a cross-origin request.
  See [the architecture, The shape](../docs/architecture.md#the-shape). [D33]
- **Why a container of its own.** Orca reads files strangers upload, so the slice
  container holds no credentials: a flaw in Orca reaches no sign-in secret and no bucket.
  The split makes the front server pass parts and plate configurations through, fetch each
  sliced file and fetch the slice service's log lines from a route of the slice service.
  See [the architecture, The shape](../docs/architecture.md#the-shape). [D34, D36]
- **The slice container's size.** Its own memory limit is set in Railway, in the slice
  service's settings there (Railway's Hobby plan allows one service up to 48 GB by its plan
  table, [the Railway brief](../docs/orchestration/phase-3/research/railway-docs-brief.md),
  section 8); the slice service is not designed around any platform figure. The memory
  ceiling starts at 6,000 MB, and the container's limit is set above the ceiling plus what
  the slice service needs beside Orca (6,902 MB by the calculation under
  [Plate limits](#plate-limits), "Sizing the host"). See
  [the architecture, The shape](../docs/architecture.md#the-shape). [D39]
- **Only the front server calls it, with the user key.** The front server sets the user
  key from the sign-in cookie (the browser cannot name one) and passes it with each part
  and each plate configuration, so a user reaches only their own parts, slice jobs and
  sliced files. See [the guide, Security](README.md#security). [D26, D71, D249, D252]
- **Parts named by hash, with their units.** A plate configuration names each part by the
  SHA-256 hash of its bytes and its units label and carries no files; an error report lists
  the parts missing from the part store.
  See [the plate configuration contract](../contracts/plate-configuration.md#the-form-built-in-phase-2). [D25, D73, D293]
- **The front server follows and collects.** It follows every unfinished slice job's
  progress stream itself, whether or not a page is open; when it starts it asks the slice
  service for its slice jobs, follows the unfinished ones and collects each finished one it
  has not yet stored. See
  [the front server's guide](../front/README.md#the-front-server-follows-every-slice-job-itself). [D62, D88]
- **Everyone shares the places.** Nothing limits the slice jobs or the parts of one user
  key. A user with a plate in each of several tabs may have a slice of each running or
  waiting, and one user can hold every place, which is accepted. The part store's limit on
  disk bounds all users' parts together. The front server limits how fast one user may
  upload parts and submit plate configurations (`front.too_many_requests`). See
  [the guide, Security](README.md#security).
- **The plan's standing requirements change.** The requirement Cleanup is amended for
  slice jobs: a slice job goes on when its page goes away, bounded by the time limit. How
  many slices run at once and how many may wait become settings in phase 3, starting at
  one and four. See [the plan](../docs/plans/penguin-slicer-plan.md#standing-requirements). [D282, D290]
- **What every component logs.** Every error a user is shown, with its code, the user key
  and the job; every exception with its stack trace; every refusal; and once a minute a
  line with the memory held and the slices running and waiting. The front server fetches
  the slice service's lines every 5 seconds (on one machine a stopping slice service waits
  for them to be fetched before it exits, at most 10 s; hosted it does not, and its last
  lines stay in Railway's own log view), and writes them, with every other component's, into one file
  each minute, adding the Onshape group; every line carries the component that wrote it. See
  [the architecture, Reading what happened](../docs/architecture.md#reading-what-happened)
  and [the front server's guide](../front/README.md#the-log). [D182, D183, D184, D191, D196]
- **Measured before users rely on it.** Every measurement so far is from plates under
  2,600 MB: on aarch64 Linux, and eleven plates on the slice container at Railway (Sat
  2026-12-05). Plates of rising weight up to the hosted ceiling's starting figure of
  6,000 MB are sliced on the slice container before users rely on it, and set the memory
  ceiling, the time limit and the estimates. See
  [the architecture, To confirm before building on it](../docs/architecture.md#to-confirm-before-building-on-it). [D350]

### Phase 2: one machine

Nothing is left to build in phase 2. Its eighteen items are built, and each is described in
the body of this file, where [Where it stands](#where-it-stands) says which section holds
it. Nothing is left to build of stage 1 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
either: every item is in the body, as [Where it stands](#where-it-stands) lists.

### Phase 3: hosted on Railway

The slice service runs alone in the slice container, and the front server in a container
of its own. The guide lists what this phase adds under
[What is built and what is not](README.md#what-is-built-and-what-is-not). Of its nine
items, all the code is built and described in the body (see
[Where it stands](#where-it-stands)), the image was built and its checks passed on Railway,
and the measurement series was run there once (Sat 2026-12-05,
[The slice container's checks](#the-slice-containers-checks) and
[Measuring on the slice container](#measuring-on-the-slice-container)). What is left:

**Setting the figures from the measurements** ([Unmeasured](README.md#unmeasured)). The
rows measured on Railway set the memory ceiling (confirmed at 6,000 MB or changed, with the
slice container's own limit in Railway above it), the time limit (a few times the slowest
plate that finishes, with the start of a new slice service under the wizard's 300 seconds),
the two counts of places, and the memory and time models' constants, refitted with
`scripts/measure_plate.py --fit` (the fast suite's tests of the models follow the new
constants). The series reached 2,562 MB at most, so a plate between that and the ceiling is
still to be measured, with plates heavier than the series has. Until then the hosted service
runs at 6,000 MB, 240 s, one running and four waiting, which the series supports: the
slowest plate took 29.8 s, an eighth of the limit; the container's limit at Railway is
8,000,000,000 bytes, above the 6,902 MB the ceiling needs; Orca used at most 3.7 of the
8 processors, but two Orcas at the ceiling would not fit that limit
([the slice-image record](../docs/orchestration/phase-3/records/slice-image.md#what-the-figures-say-proposed-for-the-orchestrator-no-limit-was-changed)).
[D44, D46, D47, D48, D49, D50, D350]

The front server reaches the slice service at
`penguinslicer-slice.railway.internal:8640` in `production`, seen at every deploy since Sat
2026-12-05 by the deploy check's report of the joints, which hears the slice service's
version over the private network.

## Use

The HTTP interface is the slice service's one way in. Nobody slices by hand: to try
something, start the service and write a throwaway script against its routes.

```
make -C slice install        # the Python environment, and Orca Slicer into slice/tools/orca
make -C slice test           # the fast suite
```

Start the service, then upload the example's two parts and submit a plate configuration
that names them with `curl`, follow its progress reports, and fetch the sliced file and its
summary. Every request but the three for the whole slice service carries the user key; any
string will do by hand:

```
uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice --port 8640

K='X-Penguin-User-Key: me'
curl -s -H "$K" --data-binary @contracts/examples/parts/bracket.stl \
     -H 'Content-Type: application/octet-stream' 'http://127.0.0.1:8640/parts?units=mm'    # 201: the record
curl -s -H "$K" --data-binary @contracts/examples/parts/spacer.stl \
     -H 'Content-Type: application/octet-stream' 'http://127.0.0.1:8640/parts?units=mm'
curl -s -H "$K" -H 'Content-Type: application/json' --data-binary @plate.json \
     http://127.0.0.1:8640/slices                                 # 202: {"job": "j...", "progress": ...}
curl -sN -H "$K" http://127.0.0.1:8640/slices/<job>/events         # progress reports until the final one
curl -s  -H "$K" http://127.0.0.1:8640/slices/<job>/summary        # the sliced file's summary, as JSON
curl -s -OJ -H "$K" http://127.0.0.1:8640/slices/<job>/file        # the sliced file itself
```

`plate.json` is [the phase 2 example](../contracts/examples/plate-configuration-phase-2.json)
without its fourth instance. That instance lays the
bracket by a `rotation` on a face of its convex hull that is no face of the part, so the
bracket touches the plate along two edges only: the checks accept it, and the pinned Orca
fails the slice for its empty first layer (`slice.rests_on_an_edge`, see
[Error codes](#error-codes)) unless supports and a raft are on. With the first three
instances the plate slices.

`serve` writes one JSON log line per slice job transition, and one for each of its own
(`slice_service_started` with the host, the port it listens on, which with `--port 0` the
system chooses, its process id and its `version`, `PENGUIN_VERSION` or `null`;
`slice_service_stopping`; `slice_service_stopped`), on
stderr, and no access line once it listens: werkzeug's access line for each request is
dropped, since every refusal writes a line of its own (an answer of 400 or more that wrote
none, such as a path not offered or a slice job that does not exist, gets
`slice_http_refused` from the HTTP interface, see [The log](#progress-cancellation-and-cleanup)), and any louder message of
the web server's own (a failure inside the server itself) becomes a JSON line
`http_server_message` with its `level` and its `message`, cut to
`HTTP_SERVER_MESSAGE_CHARS` (2,000; *proposed*), through the same log, so the front server
gathers it too (`__main__._ToTheLog`; tests: `tests/test_serve_stop.py`
`test_the_output_is_json_lines_only_with_no_access_lines`, `tests/test_cli.py`
`TestTheWebServersOwnMessages`). The two lines it writes when it refuses to start, below,
are plain text, before any JSON line. Ctrl-C and SIGTERM (what a container host sends) ask it to stop, as
[Asked to stop](#asked-to-stop) says: the first lets the running slice job finish and waits
for its sliced file to be collected (no longer than the stop's own bound, when that is set),
the second ends it too. By hand, with no front server
to collect a sliced file, a slice service that has sliced anything waits for the second
Ctrl-C. A setting it refuses (see Settings) stops it before it listens, with a message
naming the setting and exit status 2; an address it cannot listen on (one already taken),
with "cannot listen on <host>:<port>: ..." and exit status 1.

**One slice service process holds its slice jobs.** A running slice service is a slice
service process: one process, whose slice jobs live in its memory (`jobs.JobPool`).
Several slice service processes may run, on one machine or several; a client must keep
talking to the slice service process that accepted its slice job, because no other
process knows it. A server that starts several worker processes behind one address
(several Gunicorn workers, for example) loses slice jobs: a request that reaches another
worker gets `slice.unknown_job`. `serve` runs werkzeug's threaded server
(`werkzeug.serving.make_server`, Flask's own) in one process, on a thread of its own, so
that the main thread is free to take the stop signals.

### Asked to stop

Built in phase 2
([What a user sees while the slice service stops](README.md#what-a-user-sees-while-the-slice-service-stops);
the stopping answer of [Submitting a plate configuration](../contracts/wizard-front-server.md#submitting-a-plate-configuration)).
[D230, D306] When `serve` receives SIGTERM or Ctrl-C (its handler only puts a stop into a
`queue.SimpleQueue`, the one queue safe to put into from a signal handler, and
`__main__.run_until_stopped` acts on it in the main thread; every wait of the main thread on
that queue lasts at most `SIGNAL_CHECK_S`, 0.2 s, before it waits again (`_next`), since a
signal arriving in the instant before an unbounded wait blocks has its handler run only when
the main thread next runs Python, which such a wait never let it do: two tests of
`test_serve_stop.py` hung that way on a busy machine, and `test_cli.py`'s
`TestAStopsSignalIsNeverLost` holds it):

1. **The first stop** (`JobPool.stop`) ends each waiting slice job early with `cancel_reason`
   `shutdown`, so that its page submits the plate again by itself, and lets the running slice
   job run to its end, bounded by the time limit. The HTTP interface keeps answering every
   request. `serve` exits 0 once the pool is drained (`JobPool.drained`,
   `JobPool.wait_drained`): nothing waits or runs and no done slice job still holds a sliced
   file the front server has not deleted with `DELETE /slices/<job>/file`. A running slice
   that fails ends as any failure and holds nothing. A done slice job from before the stop
   holds the stop as the running one does, until its file is collected or its record expires
   (two hours). On one machine with no front server running nothing collects a sliced file,
   and `serve` waits for it until a second stop.
2. **While stopping,** each new plate configuration is answered `503` `slice.stopping`
   (retryable, exactly [the contract's example](../contracts/examples/slice-http/stopping.json)),
   never `slice.busy`, which a user is shown. `POST /slices` looks for a repeat first, so a
   repeat of a remembered submission is still answered `202` with its slice job; the stop is
   then answered before any check (a plate that the checks would refuse is answered
   `slice.stopping` too, since the page will submit it again to the new slice service, which
   checks it). A stop that arrives while a plate configuration is being checked is caught
   under the pool's lock (`jobs.Stopping`), and its folder is removed; one whose slice job
   meets the executor already shut down by a second stop (the executor is called outside the
   lock) is ended early with `shutdown` and answered `slice.stopping` too, never a 500. An upload of a part,
   and every request about a slice job, the list, the table of settings and the log, are
   answered as usual.
3. **A second stop** shuts the pool down (`JobPool.shutdown`): the running slice job is ended
   early with `cancel_reason` `shutdown`, reported only once Orca and every child are gone,
   and `serve` exits 0 at once after, without waiting for any done slice job's sliced file to
   be collected; such a file is lost with the process (`files_lost` in the last log line), and
   its slice runs again when its page submits again. A third stop changes nothing.

4. **Before its last line,** after either way of stopping, `serve` waits for the answers
   being written to finish, at most `STOP_ANSWERS_S` (10 s, *proposed*), and only then
   writes `slice_service_stopped` (`run_until_stopped(..., before_stopped=...)`): above all
   the answer to
   the `DELETE /slices/<job>/file` that drained it, which tells the front server its copy is
   deleted; without it, the front server would ask again until a new slice service answered.
   The count is
   kept by the web server's request handler (`__main__.InFlight.handler`), from a
   connection's acceptance to the end of its handling, since the development server closes
   each connection after one answer and skips the app's `close` when its client has gone
   away. The wait ends when the last answer ends, woken by the handler, not at the bound.
   Answers still being written at the bound are cut, with a line
   `slice_service_answers_cut` naming them (`answering`, `waited_s`). Tests:
   `tests/test_serve_stop.py`, the answer that drains it (with the bound set far beyond
   the test's backstop, so a wait that only the bound ends fails, and no
   `slice_service_answers_cut` line) and the answer cut at the bound.
5. **Gathered before it exits, on one machine** (built Wed 2026-12-02, the owner's feedback
   on the phase 2 review, item 19;
   [the contract](../contracts/slice-http-interface.md#gathered-before-it-exits)). With no
   stop's own bound set (step 6), after a drained stop, `serve` goes on answering every request as while stopping until the front
   server has received every line it wrote (`__main__.wait_until_gathered`): the receipt is a
   `GET /log` whose `after` reaches the last line and is no greater than a line this process
   has handed out (`LogBuffer.gathered`), and a line written
   while it waits (a refusal of a submission, for one) moves the last line on, so the wait
   goes on until a receipt covers it. It then waits once more for the answers being written,
   so that the receipt's own answer is written, and exits. The wait is bounded at
   `GATHER_BOUND_S` (10 s, the contract's figure: the front server's interval of 5 s and 5 s
   of margin), timed by `__main__.TIMER` (`threading.Timer`; the fast suite replaces it) from
   the moment `slice_service_stopped` is written; past it, the line
   `slice_service_lines_not_gathered` with `last_line` (the last line's `n`) and `received`
   (the highest line a receipt reached, 0 for none) is written, and it exits. A second stop
   ends the wait at once with `slice_service_stopped`, `how` `second_stop`. Every line already
   received when the wait would start means no wait at all; under `serve` that cannot happen,
   since `slice_service_stopped` is always a new line. A stop that is a second stop before
   the drain exits as before, without this wait. Tests: `tests/test_cli.py`
   `TestGatheredBeforeItExits` (the receipt ends the wait and cancels the bound; a line
   written during the wait must be gathered too, a stale wake-up and the drain's late
   wake-up checked again; never gathered, the bound and its line, with what was received and
   with nothing received; a second stop; nothing to gather and no timer made; the bound is
   10 s), and `tests/test_serve_stop.py`
   `test_once_stopped_it_answers_until_every_line_is_gathered_then_exits` (the real `serve`:
   after `slice_service_stopped` it still answers, a refused submission's line is the last
   gathered, every answer says `stopping`, and it exits on the receipt with the bound
   cancelled), `test_never_gathered_it_exits_at_the_bound_and_says_so` and
   `test_the_answer_that_is_the_receipt_of_the_last_line_is_written_before_serve_returns`
   (the receipt's answer held until `serve` waits the second time, with the bound of that
   wait set far beyond the test's backstop, so a `serve` that returns without the wait, or
   whose wait only its bound ends, fails). The other tests
   of `serve` either gather the way the front server does (`gather`) or meet a bound that has
   passed at once (`helpers.PassedBoundTimer`).
6. **The stop's own bound, and a stop at a deploy** (built Sat 2026-12-05, phase 3;
   [the hosting spec, "The slice service at Railway"](../docs/specs/2026-12-05-phase-3-hosting-design.md#the-slice-service-at-railway)).
   `PENGUIN_SLICE_STOP_S` ([Settings](#settings); `limits.stop_bound_s`), unset on one
   machine, is set at Railway to 20 s, under the slice service's draining time of 30 s
   (Railway's `RAILWAY_DEPLOYMENT_DRAINING_SECONDS`, the time it gives a container between
   telling it to stop and killing it; both figures are in the deploy command's settings file,
   not in code). Set, it does two things. A first stop that is not drained by the bound stops
   there as at a second stop (`run_until_stopped(..., stop_bound_s=...)`, its timer
   `__main__.TIMER`): the line `slice_service_stopping` with `stop` `"bound"` and `bound_s`,
   the running slice job ended early with `cancel_reason` `shutdown` once Orca is gone, and
   `slice_service_stopped` with `how` `stop_bound` and `files_lost`; a drain before the bound
   cancels it. And a drained stop does not wait for its lines to be gathered (step 5): it
   writes `slice_service_stopped`, waits for the answers being written (step 4) and exits.
   **The whole stop fits inside the draining time.** With the bound set, the end of the stop
   after the wait for the drain, however that wait ended, is held to `STOP_END_S` (8 s,
   *proposed*): the wait for Orca to go (`JobPool.shutdown`: SIGTERM, `slicer.STOP_GRACE_S`
   of 5 s, then SIGKILL) runs on a thread of its own and is waited for at most that long,
   past which the line `slice_service_orca_not_gone` (`waited_s`) is written and the shutdown
   is left running; the wait for the answers being written (step 4) is then given what is
   left of the 8 s, at most `STOP_ANSWERS_S`. Hosted, a stop so takes at most 20 + 8 = 28 s,
   inside the draining time of 30 s, its last line written; what is still running then ends
   with the process, every line already written. Without the bound (one machine) the
   shutdown is waited for as long as it takes and the answers for `STOP_ANSWERS_S`. The
   remaining time is read on `__main__.MONOTONIC` (`time.monotonic`), which the fast suite
   replaces. **The Sentry sender's one flush** comes after `slice_service_stopped`
   (`run_until_stopped(..., flush=sentry.flush)`), at most `sentry.SENTRY_FLUSH_S` (1 s), so
   that line and every line before it leave for Sentry before the process exits. With the
   bound, that second is taken out of `STOP_END_S`: the shutdown is waited for at most 7 s,
   the answers get what is left of the 7 s, and the flush what is left of the 8 s, so the
   whole stop still fits 28 s. Without the bound the flush is given its whole second after
   the answers. On one machine a second stop that ends the wait of step 5 flushes once more,
   for `slice_service_stopped` with `how` `second_stop`. A Sentry that does not answer costs
   the stop that second and nothing more; the last lines then stay in the log alone. Tests
   (`tests/test_serve_stop.py`): `test_one_flush_of_at_most_a_second_follows_the_stopped_line`
   (and the record of running marked stopped),
   `test_a_second_stop_while_waiting_for_the_lines_to_be_gathered_flushes_once_more` and
   `test_with_the_stops_own_bound_the_flush_is_taken_out_of_the_end_of_the_stop` (7 s for the
   shutdown, the flush its 1 s, on `__main__.MONOTONIC` replaced).
   The reason is Railway's order at a deploy: the new slice container starts, answers its
   health check (`GET /health`), takes the slice service's name, and only then is the old one
   told to stop, so nothing can count on reaching the old process, and the front server's
   next request goes to the new one. The running slice at a deploy is therefore ended at the
   bound and runs again in the new container when its page submits it again (the
   architecture's row "A slice was waiting or running"); the old process's last lines (that it
   is stopping, that it stopped, and any the front server had not gathered) stay in its
   standard error, which Railway keeps in its own log view for seven days, and are not in
   the log bucket. Seen on Railway, Sat 2026-12-05: the replaced deployment logged
   `slice_service_stopping` and `slice_service_stopped` two seconds after the new one started
   ([The slice container](#the-slice-container)). Tests: `tests/test_cli.py`
   `TestRunUntilStopped` `test_the_stops_own_bound_stops_as_a_second_stop_does` and
   `test_a_drain_before_the_bound_cancels_it`,
   `test_with_the_bound_a_shutdown_that_never_ends_and_the_answers_share_the_end_of_the_stop`
   (a pool whose shutdown never returns: the stopped line written, the answers given what is
   left), `test_with_the_bound_the_answers_get_what_is_left_of_the_end_at_most_their_own_figure`,
   `test_a_shutdown_that_fails_within_the_end_raises` and
   `test_without_the_bound_the_answers_get_their_own_figure`,
   `test_with_the_stops_own_bound_it_exits_without_waiting_for_its_lines_to_be_gathered` (the
   real `serve`, a drained stop: no gathering's line, no timer made) and
   `test_serve_refuses_a_bad_place_or_time_limit_at_start` (0 and a word refused at start).

The log lines: `slice_service_stopping` with `stop` 1, the ids of the waiting slice jobs it
ended (`waiting_ended`) and whether the pool was drained at once; `slice_service_stopping`
with `stop` 2 at a second stop, or `stop` `"bound"` with `bound_s` at the stop's own bound;
`slice_service_stopped` with `how` (`drained`, `second_stop` or `stop_bound`) and
`files_lost`, the last line but those of step 5; `slice_service_answers_cut` when answers are
cut; `slice_service_orca_not_gone` when, with the bound, Orca was not gone within the end of
the stop; and `slice_service_lines_not_gathered` at the bound of step 5. Past the draining time
Railway kills the process and Orca dies with it (`PR_SET_PDEATHSIG`); with the stop's own
bound under the draining time, a stop ends by itself first, saying what it lost. How long a
new slice service takes to start at Railway is not measured beyond the one deploy above
([Unmeasured](README.md#unmeasured)). Tests: `tests/test_jobs.py`
`TestAskedToStop` (the pool, with a worker the test releases), `tests/test_web.py`
`TestWhileStopping` (the HTTP interface), `tests/test_cli.py` `TestRunUntilStopped` (the
order of the stops and the drain, with a fake pool) and `tests/test_serve_stop.py`, which runs
`serve` itself on a loopback port the system chooses with the fake Orca in its mode `gate`
(it waits until the test writes into its FIFO, `helpers.open_gate`) and sends the stops to
its own process: a stop while Orca runs ends that slice job `done`, `serve` keeps answering
and exits only after its sliced file is deleted; a waiting slice job ends `cancelled` with
`shutdown`; a submission after the stop gets `slice.stopping`; a repeat gets its slice job; a
second stop ends the running slice job with `shutdown` once Orca is gone; a second stop while
a done slice job's sliced file is uncollected makes `serve` exit at once.

### The start-up slice

Built Thu 2026-12-17
([A new release proves it can slice before it serves](README.md#a-new-release-proves-it-can-slice-before-it-serves);
[the health route's contract](../contracts/slice-http-interface.md#get-health)). That day the
release of `183890e5` started, answered its health check and passed the deploy check, which
never slices, then crashed on the first real slice in the slice container
([Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)); it served users until it
was put back by hand three minutes later. So `serve` slices one built-in plate as it starts,
before `GET /health` answers healthy (`start_slice.py`, `StartSlice`, started by
`__main__.start_up` once the server listens and `slice_service_started` is written).

**The plate** (`start_slice.PLATE`, `plate_configuration`): the sample part
(`slicer.SAMPLE_STL`), one instance at (150, 150) on `+z`, on the built-in default's printer
type and nozzle, `Bambu Lab H2S 0.6 nozzle` with `nozzle_flow` `high_flow`, with the
filament profile of its first filament's catalog filament (`Generic PETG @BBL H2S`) and the
Orca print settings the table of layers gives its first profile's Layers, Medium
(`0.24mm Balanced Quality @BBL H2S 0.6 nozzle`), no overrides and no filament changes: the
smallest plate that still has Orca read an assembled printer profile, a filament profile and
a process and write the sliced file. `container/smoke_slice.py`'s plate is the same.

**The same path as a slice job.** The sample part is uploaded into a part store of its own
(`service.upload_part`) and the plate read as a plate configuration
(`service.read_plate_configuration`, so the catalog assembles its profiles and the checks
run), its part held in a slice job's own folder (`service.make_scratch` with the label
`start-`, `PartStore.hold` into its `parts/`), and sliced by the pool's own worker
(`web.slice_worker`, then `service.slice_plate_configuration` and
`plate_configuration.run_plate_configuration`), so Orca runs exactly as for a job: as
`PENGUIN_SLICE_ORCA_USER` in the slice container, every file it reads copied into the job's
scratch folder, under the memory ceiling, with its progress pipe and its debug log. Its time
limit is `START_SLICE_TIME_LIMIT_S`, 60 s (*proposed*: the slice takes about 0.2 s; the
bound only ends a hang, far inside Railway's 300 s, `health_timeout_s` in
`deploy/settings.toml`), in place of the time limit a job takes.

**One of the pool's places for an Orca, and no job.** It runs as `JobPool.run_beside`: on the
pool's executor, one of its `max_running` threads, ahead of every job submitted after it, so
it never runs beside a user's slice more Orcas than the limit allows (with one place, a slice
job submitted meanwhile waits for it). It is listed nowhere, sends no progress report, holds
none of the places a job counts, and its two folders (`slice-<pid>-<start>-start-parts-…`, its
part store, and `slice-<pid>-<start>-start-…`, its job folder) are removed whatever happened,
so nothing is left in the work folder and nothing reaches the sliced-files store. A process
killed outright leaves them to the next process's `service.clean_stale_scratch`, as any slice
job's folder.

**The answers and the lines.** Until it ends, `GET /health` answers `503`
`{"version", "state": "starting", "reason": "the start-up slice has not ended yet"}`. It ends:

| How | `GET /health` from then on | The line |
|---|---|---|
| Sliced | `200` `{"version": ...}` | `slice_service_start_slice` `outcome` `ok`, `start_slice_s`, `orca_wall_s`, `orca_cpu_s`, `peak_rss_kb`, `sliced_bytes` |
| Failed | `503` `state` `failed`, `reason` "the start-up slice failed with <code>: <Orca's reason on one line>", at most 500 characters, for as long as the process lives | `slice_service_start_failed`, `what` `start_slice`, `error_code`, `error_detail`, `orca_reason` (Orca's reason, else the report's detail; each at most 2,000 characters), `exit_code` or `signal` when Orca ended so, `start_slice_s` |
| Stopped | `503` `state` `stopped` | `slice_service_start_slice` `outcome` `stopped`, `start_slice_s` |

A failure is any failure a slice job can meet, reported by the same `errors.error_report`:
Orca missing (`slice.orca_missing`), Orca exiting non-zero (`slice.orca_failed` and the
others by Orca's code), Orca unable to read a profile (on Thu 2026-12-17 a SIGABRT,
`slice.orca_crashed`, its words in the reason), the slice past its time (`slice.timeout`), a
work folder where its folders cannot be made (`slice.scratch_unwritable`), or a bug
(`slice.unexpected`). The failure's line is the one line with Orca's reason, and the Sentry
sender sends it as the failure at start
([The slice service's Sentry sender](#the-slice-services-sentry-sender)). The process stays
not healthy and keeps running: Railway never moves the name to it, keeps the previous release,
and marks the deploy failed once its health check's time has passed, which stops the deploy
command ([the hosting guide](../docs/guides/hosting.md#deploying)). It is not tried again.

**A stop.** The pool's `stop()` and `shutdown()` set its stop (`StartSlice.stop_signal`, a
`slicer.Stop`), so a SIGTERM during it ends Orca as a cancel does (SIGTERM, `STOP_GRACE_S`,
SIGKILL) and `serve`'s stop waits for it as for a running slice job (the executor's shutdown);
a stop before it began starts no Orca. Its folders are removed before its line is written.

**The setting.** `PENGUIN_SLICE_START_SLICE` ([Settings](#settings)): `1`, empty or unset (the
default, so the slice container, which does not set it, slices at every start) or `0` (none:
`GET /health` answers healthy at once and no line is written). The fast suite's `conftest.py`
sets `0` for every test (`no_start_up_slice`), so its tests of `serve` hold what they held,
and the joined suite's `SliceService` sets `0` with the stand-in Orca, whose mode a test sets
for its own slices; with the real Orca (`make -C together test-orca`) it is on.

**Its relation to the slice container's checks.** `container/check-container.sh` and
`container/smoke_slice.py` stay, run by hand in the deployed container
([The slice container's checks](#the-slice-containers-checks)): they slice the same plate and
also show what the start-up slice cannot, the confinement of Orca's user, the users and
capabilities, both address families and the stop. The start-up slice is the part of them that
runs by itself at every start, before any user's slice. The image's build still runs
`smoke_slice.py` as root, before Orca has a user, so it shows only that Orca runs on the
build's architecture.

Tests: `tests/test_start_slice.py` (the plate through `web.slice_worker` with the built-in
default's profiles, healthy after it, nothing left; each failure on purpose with the stand-in
Orca: `exit_bare`, `profile_denied`, Orca missing, `hang` past the limit with the timer the
test fires and its interval 60 s, the work folder read-only, a bug; a stop while Orca runs and
before it begins; the setting and its refusals; `JobPool.run_beside` holding the one place
ahead of a user's slice job, listed nowhere and counting against no place, and stopped by
`stop()` and `shutdown()`; through `serve`: `503` `starting` while the stand-in waits at its
gate, then `200` with no `start-` folder left and no line for the `503`; a failure staying
`503` and sent to Sentry as `Slice service failed at start: start_slice (slice service)`; a
SIGTERM during it ending it, exit 0, nothing left; the setting `0` healthy at once with no
slice; a bad value refused at start, exit 2) and `tests_orca/test_start_slice_real_orca.py`
(the real `serve` with the real Orca: the start-up slice `ok`, `GET /health` `200`, nothing
left, and the start's times printed: on an aarch64 Linux machine on Thu 2026-12-17, listening
0.31 s after launch, healthy 0.50 s after launch, the start-up slice 0.19 s, Orca 0.17 s and
86 MB at its peak). Not yet seen at Railway.

### The slice service's half of each row of the restart table

Built in phase 2
([What a restart does](README.md#what-a-restart-does),
[the architecture](../docs/architecture.md#keeping-it-true)). `tests/test_restarts.py` holds a
test for each row of the table "The slice container restarts" of
[the architecture](../docs/architecture.md#what-a-restart-does), of what the slice service
itself does in it, through its HTTP interface, with the fake Orca (mode `gate` for a slice
that must still be running at the restart) and a clock of the test's. A restart there is the
old slice service process ended (its pool shut down, which ends its slice jobs and its Orca)
and a new one started on the same work folder, with its own pool, part store and log:

| Row | What the slice service does, as the test asserts it |
|---|---|
| A slice was waiting or running | The new process answers the earlier slice job `404` `slice.unknown_job` at `GET /slices/<job>` and its progress stream, lists no slice job, holds no part, and answers the page's new submission of the same plate `422` `slice.part_missing` listing every part (`refresh_parts`); once the parts are uploaded again it accepts the plate and its progress starts again, to `done`. A slice still waiting when the old process is asked to stop ends `cancelled` with `cancel_reason` `shutdown`, with no error report, while the running one goes on to `done` |
| A user submits a plate while the slice service is stopping | `503` `slice.stopping`, retryable, at every attempt; nothing is started or remembered, so the new process takes the same `submission_id`, lists the missing parts and accepts the plate once they are back |
| A slice had finished | Once the front server has fetched the sliced file and deleted the slice service's copy, a stop finds nothing to wait for, and the new process knows nothing of the slice job; its log answers a new `process`, so the front server starts again from 0 |
| A print was being sent or was printing | Nothing of the slice service's: printer delivery does not pass through it |

What the front server and the page do in each row is asserted in their own suites against
their stand-ins, and the whole row, all three together, in the joined suite.

### Two versions side by side at a deploy

Built in phase 3
([What a user sees while the slice service stops](README.md#what-a-user-sees-while-the-slice-service-stops),
[the plate configuration contract](../contracts/plate-configuration.md#old-and-new-versions-together)).
A deploy replaces one container and not the other, so a new front server meets the previous
slice service and the reverse. A change to
[the plate configuration contract](../contracts/plate-configuration.md) or to the HTTP
interface is made so that the previous front server still works against the new slice
service, and the previous slice service against the new front server: a field added to the
plate configuration after phase 2 is optional, with a meaning when it is left out, and no
field is removed or given a new meaning while a previous front server may still send it.

The fast suite holds the slice service to the previous release: `tests/fixtures/previous-release/`
keeps the previous release's examples of the HTTP interface (its requests: the phase 2
plate configuration and its two parts; its answers: the part's record, the slice job
accepted, the list, the progress stream, the log, the file deleted, the parts missing, the
user key missing and the stopping answer), and `tests/test_previous_release.py` sends those
requests to the new slice service and checks that every answer has every field of the
previous one, each of the same kind (an added field is new and optional for the previous
front server), and that the progress stream holds nothing the previous front server's
reader does not take. The copy is made from `contracts/examples/` by `make previous-release`,
which names the files it copies: the requests and answers the front server makes and reads,
and not `health.json`, since the health route's only caller is Railway's health check, which
reads only the status (and the previous release, of phase 2, has no health route);
a change to the HTTP interface leaves it as it is, so the test holds the new code to what the
deployed front server expects, and the change after it, once it is deployed, copies them
again. The copy made Sat 2026-12-05 is of the examples on `main` at the end of phase 2's
printer work (`cf0afac`), before phase 3 changed the progress stream's quiet line.

## The HTTP interface

`penguin_slice.web.create_app(work_dir)` is a Flask app factory, built to
[the contract](../contracts/slice-http-interface.md), every route of which it answers:

| Request | Answer |
|---|---|
| `POST /parts?units=mm` or `?units=in`, one binary STL as the body | 201 with the part's record (see [The part store](#the-part-store)) |
| `POST /slices`, a phase 2 plate configuration as a JSON body | 202 with `job`, `plate_id`, `submission_id`, the latest progress report when the answer is made (`progress`: its first, `queued` with `ahead`, unless the slice has already started, as it does at once when nothing is ahead of it) and the `part_warnings`, each naming its part; for a repeat, the same with the latest report (see [A plate's slice jobs: repeats, replacement and the places](#a-plates-slice-jobs-repeats-replacement-and-the-places)) |
| `GET /slices` | `{"slices": [...]}`, every slice job this slice service process remembers, of every user key, in the order accepted; the user key is not looked at (see "The list of slice jobs" under [Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)) |
| `GET /slices/<job>` | The latest progress report |
| `GET /slices/<job>/events` | The progress reports as `text/event-stream`, the latest first, ending with the final one |
| `DELETE /slices/<job>` | Cancel: `{"cancel": "cancelled" \| "cancelling" \| "finished"}`, its `cancelled` report with `cancel_reason` `requested`; kept as built and sent by no component of PenguinSlicer |
| `GET /slices/<job>/file` | The sliced file of a done slice job, and nothing else |
| `GET /slices/<job>/summary` | The sliced file's summary ([sliced-file.md](../contracts/sliced-file.md), "Summary") as a JSON body |
| `DELETE /slices/<job>/file` | The front server has stored the sliced file: `{"job", "file": "deleted"}`, the slice service's copy deleted at once and the record kept until it expires (see "Remembered for two hours" under [Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)) |
| `GET /settings-table` | The table of settings whole in format 1, the kept copy; `?format=2` the format 2 table; `gzip`-encoded when the request accepts it; any other format `400 slice.bad_request`; the user key is not looked at (see [The table of settings](#the-table-of-settings)) |
| `POST /catalog/entries` | Stage 1: the catalog's entries for one configuration's printer types and nozzles, catalog filaments and named Orca print settings; the user key is not looked at (see [The catalog's routes](#the-catalogs-routes)) |
| `GET /catalog/offered` | Stage 1: every offered catalog filament, `gzip`-encoded when accepted; the user key is not looked at (see [The catalog's routes](#the-catalogs-routes)) |
| `POST /profiles/check` | Stage 1: the one check of profiles' changes, `{"problems": [...]}`; the user key is not looked at (see [Filament settings and the one check](#filament-settings-and-the-one-check)) |
| `GET /filament-values?alias=&printer=&nozzle_flow=` | Stage 1: one catalog filament's values on one printer type and nozzle; the user key is not looked at (see [Filament settings and the one check](#filament-settings-and-the-one-check)) |
| `GET /log?after=<n>` | `{process, lines, dropped, more}`, the log lines after the line numbered `n`; the user key is not looked at (see "The log the front server collects" under [Progress, cancellation and cleanup](#progress-cancellation-and-cleanup)) |
| `GET /health` | Phase 3: `{"version": ...}`, the slice service's version (`limits.release_version`, `PENGUIN_VERSION`) or `null`, for Railway's health check, once the start-up slice has sliced; `503` with its `state` and `reason` before; the user key is not looked at (below) |

**The health route** (built Sat 2026-12-05, phase 3; its `503` built Thu 2026-12-17;
[the contract](../contracts/slice-http-interface.md#get-health)). Railway asks it of a new
slice container before it moves the slice service's name there, so a release that cannot
start, or cannot slice, never takes over. Its answer is the one `start_slice.StartSlice` holds
(`health()`), made from the version read at start and replaced whole when the start-up slice
ends ([The start-up slice](#the-start-up-slice)): `200` `{"version": ...}` at once for an app
made without `start_up_slice` (the fast suite's `create_app`) or with
`PENGUIN_SLICE_START_SLICE` `0`, and otherwise `503` until the start-up slice has succeeded.
The route (`web.create_app`'s `healthy`) reads that one attribute and nothing else, takes no
lock (neither the pool's nor the log buffer's) and writes no line, not even
`slice_http_refused` for its `503` (it marks the request's line written). Tests:
`tests/test_web.py` `TestHealth` (the contract's example with the version set; `null` unset
and empty; an answer while the pool and the log buffer are locked and the slice service stops,
with no line; another method refused `405`) and `tests/test_start_slice.py` (the `503`
answers equal to or of the shape of the contract's examples, and no line for them under
`serve`).

**The user key.** Every one of these requests but `GET /slices`, `GET /settings-table`, `GET /log`, `GET /health` and the four routes of stage 1 (`POST /catalog/entries`, `GET /catalog/offered`, `POST /profiles/check`, `GET /filament-values`), each the same for every user, carries the user key in the header
`X-Penguin-User-Key` (`web.USER_KEY_HEADER`). One without it, or with an empty one, is
refused with `slice.no_user_key` (HTTP 400; [the contract's example](../contracts/examples/slice-http/no-user-key.json)),
whose detail names the method, the path and whether the header was missing or empty. The
slice service compares user keys and never interprets them. A part is kept, and a slice job
held (`JobPool.submit(user_key=...)`, `JobPool.owned_by`), under the user key that sent it.
A request about another user key's slice job is answered exactly as one about an unknown
slice job (`slice.unknown_job`, HTTP 404) and logged as a refusal, so nobody learns that the
slice job exists. A path the interface does not offer, or a method a path does not take,
answers `slice.bad_request` before the user key is looked at.

Every answer carries `Cache-Control: no-store`. Every other answer is an error report: 400
for a request without the user key, an upload without its units (`slice.bad_units`) or
without a Content-Length (`slice.bad_request`), or a body that is not a plate configuration;
404 for an unknown slice job (`slice.unknown_job`) or a path the interface does not offer
(`slice.bad_request`, also 405 for a method a path does not take); 409 for a sliced file or
summary that is not there (the slice job's own error report, `slice.cancelled` or
`slice.not_ready`), and for a delete of the sliced file of a slice job not ended
(`slice.not_ready`); 410 for a sliced file gone from the disk or deleted once stored
(`slice.file_gone`, for the summary too); 413 for an upload over `MAX_PART_BYTES` or a plate configuration over
`MAX_PLATE_CONFIGURATION_BYTES`, each refused from its Content-Length before its body is
read, and for an upload over `MAX_PART_TRIANGLES`; 422 for a part or plate configuration a
check refused, and for parts missing from the part store; 500 for the server's own failure
(`slice.scratch_unwritable` when the work folder or the part store cannot be written, a full
disk for one, `slice.unexpected` for a bug, logged with its traceback); 503 when the queue is
full (`slice.busy`) or the slice service has been asked to stop (`slice.stopping`); 400 for a
`GET /log` whose `after` is not a whole number (`slice.bad_request`); and a `failed` report's `slice.output_too_large` for a sliced file over 50 MB
(see [Plate limits](#plate-limits)). The file and summary routes answer alike for a slice job that is unknown, failed,
cancelled or not finished. A part is checked when it is uploaded and a plate configuration
when it arrives, before a slice job is queued for it, so a refusal comes back at once.

Flask reads no body past `web.MAX_BODY_BYTES` (`MAX_PART_BYTES`): a plate configuration
sent without a Content-Length is read that far and refused for its size. Each slice job's
files live in `<work>/slice-<pid>-<start>-<random>/`: its hold on each of its parts
(`parts/<sha256>-<units>.stl`, a hard link into the part store, or a copy where hard links
fail), given up as soon as the plate is sliced, its scratch, and its sliced file, deleted
once the front server has stored it; the folder is removed when the slice job ends failed
or cancelled, or when its record expires (`RECORD_TTL_S`, two hours after its final report).
Instances of one part share that part's one file. The part store is its own folder,
`<work>/slice-<pid>-<start>-parts-<random>/`, new in each process, so the scratch of a
process that is gone and its part store are removed alike at the next start.

### The user key, the part store, units and the plate configuration

Built in phase 2: what follows is the code. [D72,
D73, D74, D76, D77, D78, D80, D81, D82, D83, D291, D292, D293, D294, D295]

#### The part store

([Check a part when it arrives](README.md#check-a-part-when-it-arrives),
[Keep each part once: the part store](README.md#keep-each-part-once-the-part-store);
the front server's [upload of one part](../contracts/wizard-front-server.md#parts), which
passes this route's answer to the page unchanged.)
[`POST /parts?units=mm` or `?units=in`](../contracts/slice-http-interface.md#post-partsunits--upload-one-part)
takes one part, its binary STL as the body exactly as the browser read it, with
`Content-Length`. It runs the checks of [Checks on every part](#checks-on-every-part) at
once, on the part scaled to its units, so a part that cannot be sliced is refused on the
wizard's Parts step as a notification and is not added
([the wizard's guide](../wizard/README.md#a-part-that-cannot-be-used)). The fit test
(`slice.part_too_large`) runs here against the largest printer of the profile catalog
(`service.largest_plate`: the widest, deepest and tallest of the default printer and every
printer of the catalog, 340 x 320 x 340 mm as built), and again against the plate's own
printer when a plate configuration names the part. Answers, in the order they are tested:

| Status | When | Body |
|---|---|---|
| 400 | No user key | `slice.no_user_key` |
| 400 | No units label, or one that is neither `mm` nor `in` | `slice.bad_units` |
| 400 | No `Content-Length` | `slice.bad_request` |
| 413 | A `Content-Length` over `MAX_PART_BYTES` (7,864,320 bytes, 7.5 MB), refused before the body is read, exactly [examples/error-report-part-over-size.json](../contracts/examples/error-report-part-over-size.json) ("This part is too detailed to print here: it is larger than 7.5 MB."); or over `MAX_PART_TRIANGLES` (157,284) | `slice.part_too_detailed` |
| 422 | A check refuses the part | `slice.part_unreadable`, `slice.part_not_binary`, `slice.part_too_small`, `slice.part_no_volume`, `slice.part_too_large` |
| 500 | The part store cannot be written (a full disk, for one) | `slice.scratch_unwritable` |
| 201 | The part passes and is kept in the part store | The part's record |

Open: Railway's limit on the body of a request is not known
([Railway's limit on the body of a request](README.md#unmeasured), the front server's
item); the 7.5 MB limit is what is built.

An upload carries no part name, so the sentences of its refusals and warnings say "This
part" (`service.UPLOAD_NAME`, capitalised where it starts a sentence), and a refusal's
`where` names no part. The part's record is the contract's: `sha256` (64 lowercase
hexadecimal characters), `units` (the label it was kept under), `measurements`
(`triangles`; `size_mm`, the bounding box in millimetres after the scale; `volume_mm3`, or
`null` for a surface that is not closed) and `warnings`, in the shape of the sliced file's
`part_warnings` without `where` (`slice.part_not_watertight`, `slice.part_inside_out`,
`slice.part_maybe_inches`). The same bytes sent again by the same user key under the same
units answer the same record, are not checked again, and count as a use.

The part store's rules (`part_store.PartStore`):

- **Where.** One folder per user key, named `part_store.user_folder(user_key)`: the SHA-256
  hash of all the user key's UTF-8 bytes, 64 lowercase hexadecimal characters. A user key is an
  arbitrary string from outside, so it never names a path itself: a hash holds no `/` or
  `..`, is never empty or too long, two different user keys never share a folder (that would
  take a collision of SHA-256), and the same user key gets the same folder in every process
  with no table to lose at a restart. Each part is `<sha256>-<units>.stl` in its user key's
  folder, its bytes exactly as they arrived, written under a temporary name and renamed so a
  part's file is always whole. The whole user key is hashed, however long (a lone surrogate
  as `surrogatepass` writes it). Two first uploads of the same bytes under one user key at
  once both run the checks; the second finds the first's entry and keeps it, as a use, so a
  slice job that found the first can still hold it.
- **Found only under all three.** A part is found only under its user key, its hash and its
  units together, so two users who upload the same file each have their own entry, nobody
  can learn whether someone else uploaded a given file, and one file under `mm` and `in` is
  two entries with different records.
- **Two hours.** A part stays 7,200 s (`part_store.PART_STORE_TTL_S`) after it was last
  used; its upload is a use, and so is each slice job that names it, when it is accepted.
  The job pool's sweeper (`SWEEP_INTERVAL_S`, 10 s) sweeps the part store too
  (`JobPool.start_sweeper(also=...)`).
- **No count of parts for one user key.** `MAX_PARTS` (25) stays what it is in
  [the contract](../contracts/plate-configuration.md#limits-in-phase-2): the different
  parts one plate may use, not a bound on the part store.
- **A limit on disk.** The parts of every user key together take at most the setting
  `PENGUIN_SLICE_PART_STORE_MAX_MB` (see [Settings](#settings); 1,024 MB by default, the
  starting figure for one machine). Past it, the least recently used parts of any user key
  are removed, never the part just added, and those users' pages upload them again without
  their being told. Open: the disk was never measured ([Disk](README.md#unmeasured)); the
  slice container's figure is set from that measurement before phase 3.
- **Empty at start.** The part store's folder is new in each slice service process, and
  `service.clean_stale_scratch` removes the folder of a process no longer running, so the
  slice service starts with an empty part store.
- **A slice job's own hold.** When a slice job is accepted it takes its own hold on each
  part's file (`PartStore.hold`: a hard link into its folder, a copy where the file system
  has none), under the part store's lock, so removing a part never touches a slice job
  already accepted. A part removed between the checks and the hold makes it missing
  (`slice.part_missing` with `missing_parts`), and nothing is held.

#### Units

([Units](README.md#units); [A part in phase 2](../contracts/plate-configuration.md#a-part-in-phase-2).)
The units label travels with the upload (`units`) and in each part of the plate
configuration (`units`, `"mm"` or `"in"`). Only the slice service applies the scale
(`part_store.UNITS`): a part in inches is multiplied by 25.4 about the STL's own origin,
before anything else (`mesh.read_binary_stl(scale=...)`), in the mesh the checks measure
and in the model written for Orca (`plate_3mf.write_plate_3mf`, each part's `scale`); an
instance's `x` and `y` stay millimetres on the plate whatever the part's units. The checks on
arrival run on the scaled mesh: `MIN_PART_EXTENT_MM`, the fit on the largest printer, and
`slice.part_maybe_inches` (`MAYBE_INCHES_MM`, 5 mm), which is not raised for a part labelled
`in`. The slice service never guesses units: an upload without a label, or with another
value, is `slice.bad_units` (HTTP 400); a part of a plate configuration without `units`, or
with another value, is `slice.bad_plate_configuration`. A plate configuration that names a
hash under units it was not uploaded with gets `slice.part_missing`.

#### The plate configuration in its phase 2 form

([Check a plate before it is sliced](README.md#check-a-plate-before-it-is-sliced);
[Fields in phase 2](../contracts/plate-configuration.md#fields-in-phase-2),
[Checks in phase 2](../contracts/plate-configuration.md#checks-in-phase-2),
[Parts missing from the part store](../contracts/plate-configuration.md#parts-missing-from-the-part-store),
[Limits in phase 2](../contracts/plate-configuration.md#limits-in-phase-2).)
[`POST /slices`](../contracts/slice-http-interface.md#post-slices--submit-a-plate-configuration)
takes the plate configuration as a JSON body with the fields `plate_id`, `submission_id`,
`parts` (each `name`, `sha256`, `units`), `instances` (each with `orientation` or
`rotation`), `printer`, `filament`, `process`, `overrides` and `local_time`, and no files
(`service.PLATE_CONFIGURATION_FIELDS`, `PART_FIELDS`, `INSTANCE_FIELDS`). Slicing again
uploads nothing. Since stage 1 it also takes two optional fields, and since Fri 2027-01-01 a third, `build_plate`
([Profiles](#profiles), "The build plate")
([the plate configuration's contract](../contracts/plate-configuration.md#the-nozzles-flow-and-the-filaments-changes)),
accepted beside those by `plate_configuration.FORM_ONLY_FIELDS` and their form checked in
step 1 by `plate_configuration.form_only_problem` (`slice.bad_plate_configuration`):
`nozzle_flow`, `"standard"` or `"high_flow"` (`NOZZLE_FLOW_WORDS`), only beside a
`printer`, which with it names the printer type and nozzle (`print_config.choose_profiles`,
[Profiles](#profiles)); and `filament_overrides`, an object of texts, checked in step 3
against the table's filament settings (`profile_check.plate_filament_overrides`,
`slice.bad_filament_overrides` at its first problem) and kept on the `PlateConfiguration`
(`filament_overrides`, empty by default), from which the slice job writes its own filament
profile ([Filament settings and the one check](#filament-settings-and-the-one-check)). A
plate configuration of before, with neither, slices as it did
(`tests/test_previous_release.py`).

- A body whose Content-Length is over `MAX_PLATE_CONFIGURATION_BYTES` (1,048,576 bytes; the
  guide's figure, chosen without a measurement) is refused with
  `slice.bad_plate_configuration` (HTTP 413) before it is read, with the report of
  [examples/error-report-plate-configuration-over-size.json](../contracts/examples/error-report-plate-configuration-over-size.json);
  one sent without a Content-Length is refused the same way once it is read past the
  limit. A multipart body is refused with the same code (HTTP 400), and so is a body that
  is not JSON.
- **An instance's rotation**
  ([An instance in phase 2](../contracts/plate-configuration.md#an-instance-in-phase-2)).
  An instance carries exactly one of `orientation` and `rotation`, a unit quaternion
  `[w, x, y, z]` of 4 finite numbers within 1e-6 (`service.ROTATION_TOLERANCE`) of length 1,
  divided by its length before use. Step 1 refuses both, neither, or a bad quaternion with
  `slice.bad_plate_configuration`. `plate.quaternion_matrix` is the contract's matrix;
  `plate.turn_of(instance)` is an instance's turn (its orientation's name, or its rotation as
  a tuple), under which its part's footprint is kept (`mesh.turned_footprint` for a
  rotation, the part's file read once in its units), so the footprint, its centre, the
  lowest point and the placement check use the rotation's matrix in place of
  `ORIENTATION_MATRICES[orientation]`; `plate_3mf.py` writes the same transform into the
  plate it gives Orca; the log line records the rotation beside the orientation.
- Step 1 also refuses a plate configuration without `plate_id` or `submission_id` (each 1
  to 64 letters, digits, `-` or `_`), or a part without `sha256` (64 lowercase hexadecimal
  characters) or `units`.
- Step 4 finds every part an instance names in the part store under the request's user
  key, its `sha256` and its `units`. When any is missing it answers one report, starting
  nothing (`service.parts_missing`): `slice.part_missing`, HTTP 422, `where` with `stage`
  `checking` and `missing_parts`, one object (`key`, `sha256`, `units`) for each missing
  part in the order of `parts`; the message "2 of this plate's parts must be sent again."
  ("One of this plate's parts must be sent again." for one); `action` `refresh_parts`;
  `retryable` false; `detail` the hashes and units
  ([the contract's example](../contracts/examples/error-report-parts-missing.json)). The
  page uploads them again and submits again with the same `submission_id`; the user sees
  nothing. An instance whose `ref` names no key of `parts` keeps `slice.part_missing` with
  no `missing_parts`, tested first: a fault of the page, so a failure of the service (see
  [Error codes](#error-codes)). Each found part is then tested against the plate's own
  printer (`slice.part_too_large`, naming the part); the other checks on a part are not
  repeated, since what they found is kept with the part in the part store.
- The answer is 202, `{job, plate_id, submission_id, progress, part_warnings}`
  ([the contract's slice job](../contracts/slice-http-interface.md#post-slices--submit-a-plate-configuration),
  [its example](../contracts/examples/slice-http/slice-accepted.json)), the warnings now
  naming their part; the front server makes its own answer from it
  ([Submitting a plate configuration](../contracts/wizard-front-server.md#submitting-a-plate-configuration)).
  Its progress report is the slice job's first, `queued` with `ahead`; a repeat and a
  replacement are under [A plate's slice jobs: repeats, replacement and the places](#a-plates-slice-jobs-repeats-replacement-and-the-places).

The `overrides` are checked against the table of settings in step 3
([Settings a plate configuration may replace](#settings-a-plate-configuration-may-replace)),
so the contract's phase 2 example is accepted as it is.

**Found with the real Orca.** The contract example's `rotation` lays the bracket on the face
of its convex hull across the L's open corner, which is no face of the part: the bracket then
touches the plate along two edges, its first layer (sliced at 0.1 mm) is two strips about
0.2 mm wide, narrower than a line Orca lays down, and the pinned Orca fails the slice with
-100. Its reason, read in its source (`GCode::collect_layers_to_print`), is "One object has an
empty first layer and can't be printed. Please Cut the bottom or enable supports.", thrown
inside a `SlicingErrors` whose own text, "Errors", is all it prints, and written to no file;
its debug log adds "It seems object Bracket #1 has floating regions" with supports off. It
fails so with supports off and with tree or normal supports on, and slices with supports and
a raft. With a raft alone Orca says something else, since the raft's layers come first: an empty
layer just above the raft, which would read as `slice.empty_layers` and send the user to repair a
sound part. `plate_configuration._explain_an_edge_on_a_raft` therefore gives such a gap, starting
no higher than [the raft lift](#rafts) under an instance that rests on no face of its own, as
`slice.rests_on_an_edge` too. Its remedy names only what is missing: `REST_REMEDY` both, or
`REST_REMEDY_SUPPORTS` with supports on (the raft), or `REST_REMEDY_RAFT` with a raft (supports).
Lowering the part into the
plate changes nothing, since Orca puts every object's lowest point on the plate. The placement
check accepts such a plate, since its footprint is sound, and the wizard's agrees; the slice
service explains Orca's failure instead (`slice.rests_on_an_edge`: on a -100 failure with no
reason it recognises, `plate_configuration.resting_on_no_face` reads each part again and
names the instances that meet two conditions. Their own faces on the plate,
`mesh.contact_area_mm2` within `mesh.ON_THE_PLATE_MM` (0.001 mm) of the lowest point, add
up to less than `plate_configuration.REST_AREA_MM2`, 0.01 mm². And their section at the
middle of the first layer, `mesh.first_layer_section` at half the process's
`initial_layer_print_height`, is empty once shrunk by half its `initial_layer_line_width`,
so no line of the first layer fits anywhere in it; both values are read from the slice
job's process with its overrides, and one that is missing or no length in millimetres (0,
a percentage) is the default process's, `FIRST_LAYER_MM` 0.3 and `FIRST_LINE_MM` 0.62. The
second condition keeps curved parts out: a ball of radius 20 mm on its pole and a tube of
radius 10 mm lying on a line of its vertices have no face on the plate, but at 0.15 mm up
they are 4.6 mm and 3.3 mm across and print, while the bracket on its hull face is 0.33 mm
across there and a box on an edge 0.30 mm. A part that cannot be read again leaves
`slice.orca_failed`, and so does a debug log whose warnings
(`plate_configuration.LOGGED_OBJECT_RE` over the detail's "orca debug log warning" lines)
name instances none of which is so named: Orca's evidence then points elsewhere, and the
general sentence keeps its warnings. The fast suite holds both conditions
(`tests/test_errors.py`, `TestRestsOnAnEdge`; `tests/test_mesh.py`,
`TestFirstLayerSection`), and the rule's figures with cases near its threshold through the
fake Orca's general failure: the box on its edge is named under a 0.4 mm line and under a
0.4 mm first layer and not under a 0.25 mm line; a process file of its own, with no
overrides, decides by its own first layer (0.25 mm line or 0.8 mm first layer: not named;
0.9 mm line under 0.8 mm: named); and the contract example's bracket on its hull face is
named under the default process. The face-area condition has its own case: the block on a
stem (`helpers.block_on_a_stem_stl`, a stem 0.4 mm across standing on its own 0.16 mm²
face) keeps `slice.orca_failed` alone, and beside the box on its edge only the box is
named. The upstream check pins it
(`test_a_part_resting_on_an_edge_has_no_first_layer_unless_supported_on_a_raft`). The
upstream check slices a bracket laid by a `rotation` on a face of the part itself
(`test_a_rotation_and_a_part_in_inches_slice_where_the_checks_place_them`): Orca's first
layer of it is within 0.6 mm of the slice service's footprint, and that of a 1 x 1 x 0.5 inch
block within 0.4 mm.

**Tests.** `tests/test_part_store.py` (the user keys' folders, finding, the two hours, the
limit on disk, the hold, writing), `tests/test_web.py` (`TestUserKey`, `TestUpload`,
`TestSubmit`, `TestRefusals`: every route, answer and code through the HTTP interface, with
the contract's examples), `tests/test_service.py` (`TestRead`, `TestCheckPart`: the phase 2
fields, rotations, missing parts, units), `tests/test_mesh.py`, `tests/test_plate.py` and
`tests/test_plate_3mf.py` (the scale, the rotation's matrix and its transform in the plate
written for Orca), `tests/test_errors.py` (`slice.no_user_key` and `slice.bad_units`
produced on purpose), `tests/test_contracts.py`
`test_every_current_plate_configuration_example_is_read_by_the_real_reader` (every plate
configuration under `contracts/examples/` presented as current, 14 files, every one but the
file named for the form before phase 2, read by `service.read_plate_configuration` once its
parts are uploaded: accepted, or a shared plate refused with the code its `expected` names),
and in the upstream check the test above.

Underneath, the interface calls `service.slice_plate_configuration`, and that calls
`slicer.slice_plate`; they are code the HTTP interface and the tests call, not ways in.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `PENGUIN_SLICE_MAX_PEAK_MB` | 2000 | The memory ceiling (see "Plate limits"). Unset or empty: the default. Otherwise 1 to 6 plain digits `0` to `9`, not 0; anything else (`²`, `٣`, `1e3`, a space, 30 digits) is refused at start with a message that names the setting. |
| `PENGUIN_SLICE_PART_STORE_MAX_MB` | 1024 | The limit on the disk the part store may take in all, in MB (see [The part store](#the-part-store)): the starting figure for one machine, since the disk was never measured. Unset or empty: the default. Otherwise 1 to 7 plain digits `0` to `9`, at least 8 (room for the largest part); anything else is refused at start with a message that names the setting. |
| `PENGUIN_SLICE_TIME_LIMIT_S` | 240 | The time limit, the longest one Orca may run on a plate before it is stopped (`slice.timeout`; `limits.time_limit_s`, its default `limits.PLATE_SLICE_TIMEOUT_S`). Unset or empty: the default. Otherwise a whole number from 1 to 86,400 in the digits `0` to `9`; anything else is refused at start with a message that names the setting. |
| `PENGUIN_SLICE_MAX_RUNNING` | 1 | How many Orcas run at once (`limits.max_running`, `limits.DEFAULT_MAX_RUNNING`): 1 to 16. Never more than fit in the slice container's memory with each at the memory ceiling ([Run one slice at a time, and let a few wait](README.md#run-one-slice-at-a-time-and-let-a-few-wait)); the slice service does not check that rule. Refused at start like the time limit. |
| `PENGUIN_SLICE_MAX_WAITING` | 4 | How many slice jobs may wait behind them (`limits.max_waiting`, `limits.DEFAULT_MAX_WAITING`): 0 to 100. Refused at start like the time limit. |
| `PENGUIN_SLICE_ORCA_USER` | (unset) | The Unix user Orca runs as (`slicer.orca_user`; see [Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)). Unset or empty: Orca runs as the slice service's own user, as on one machine. Refused at start, naming it, for a user the machine does not know, the slice service's own user, a user whose group the slice service is not a member of, or when the slice service lacks `CAP_SETUID`, `CAP_SETGID` or `CAP_KILL` (`slicer.check_orca_user`). |
| `PENGUIN_SLICE_STOP_S` | (unset) | The stop's own bound, in seconds (`limits.stop_bound_s`; see [Asked to stop](#asked-to-stop), step 6). Unset or empty: no bound, as on one machine, where a stop waits for the running slice and its collection as long as they take, and then for its lines to be gathered. Set: a first stop not drained by then stops as at a second stop, and a stop does not wait for its lines to be gathered. A whole number from 1 to 86,400 in the digits `0` to `9`; anything else is refused at start, naming it. At Railway, 20 (the deploy command's settings file), under the slice service's draining time of 30 s. |
| `PENGUIN_SLICE_START_SLICE` | 1 | Whether `serve` slices its start-up plate before `GET /health` answers healthy (`limits.start_slice`; see [The start-up slice](#the-start-up-slice)). `1`, empty or unset: it does, as in the slice container, which does not set it. `0`: it does not, for the suites that start the service without Orca. Anything else is refused at start, naming it. |
| `PENGUIN_VERSION` | (unset) | The slice service's version (`limits.release_version`), `<build moment in UTC, YYYYMMDDTHHMMSSZ>-<first 7 characters of the commit>`, given by `GET /health` and on the lines `slice_service_started` and `slice_service_load`. Unset or empty: `null`, as on one machine. Never refused. The slice container's start command sets it from the version file its build wrote, unless it is already set ([The slice container](#the-slice-container)). |
| `PENGUIN_SENTRY_DSN` | (unset) | The DSN of the Sentry project `penguinslicer`, the slice service's one secret (`limits.sentry_settings`, `SentrySettings.dsn`, never in its `repr`; never printed, never quoted in a message, which gives only its length). Unset or empty: nothing is sent, and the gate, the records, the ceilings and the counts run all the same ([The slice service's Sentry sender](#the-slice-services-sentry-sender)). Two forms (`limits.dsn_form`): hosted, `https://<32 lowercase hex>@<host that is not loopback>/<digits>`; and loopback, `http://<32 lowercase hex>@<127.x.x.x, localhost or [::1]>:<port>/<digits>`, for a test's fake ingest. With `PENGUIN_SENTRY_REQUIRED` `1` only the hosted form is taken. A value of neither form with the requirement off sends nothing and prints `sentry: DSN not of its form, nothing sent` once (`dsn_refused`). Written at Railway by the deploy command's `setup`. |
| `PENGUIN_SENTRY_REQUIRED` | (unset) | `1`: a DSN that is absent or not of the hosted form refuses the start, exit status 2, with a message naming `PENGUIN_SENTRY_DSN`. `0`, empty or unset: not required. Any other value refuses the start, naming `PENGUIN_SENTRY_REQUIRED`. At Railway `1`, from the deploy command's settings file, which `setup` writes only once the service holds the DSN. |
| `PENGUIN_SENTRY_LOG_FLUSH_S` | 5.0 | How long the library's batcher of log lines waits before it sends (`LogBatcher.FLUSH_WAIT_TIME`, set by `sentry.init_sdk`). Seconds above 0 and at most 60 (`limits.SENTRY_LOG_FLUSH_MOST_S`), up to six digits with up to three decimals; anything else is refused at start, naming it. The subprocess tests set a small fraction of a second, so they wait on no production timer. |
| `PENGUIN_SLICE_SENTRY_PROGRESS_S` | 5 | How often a running slice job writes `slice_job_progress` (`SentrySettings.progress_s`, `limits.DEFAULT_SENTRY_PROGRESS_S`). A whole number from 1 to 3,600 (`limits.SENTRY_PROGRESS_RANGE`); anything else is refused at start, naming it. `web.create_app` reads it and hands it to the pool (`JobPool(progress_s=...)`); the pool reads no environment ([The slice job's lines for Sentry](#the-slice-jobs-lines-for-sentry)). |
| `PENGUIN_RELEASE_COMMIT` | (unset) | Sentry's `release` on every error and line (`sentry.RELEASE_ENV`), all 40 characters of the commit, which the deploy command sets on each service. Unset: `null`. Never refused. `version` (`PENGUIN_VERSION`) is carried beside it. |
| `PENGUIN_SLICE_ORCA` | `slice/tools/orca/orca-slicer` | The Orca wrapper the service runs. |
| `PENGUIN_SLICE_ORCA_DEST`, `PENGUIN_SLICE_ORCA_CACHE` | | For `scripts/install-orca.sh` only (see below). |

The slice container sets `PENGUIN_SLICE_MAX_PEAK_MB` to 6,000, `PENGUIN_SLICE_ORCA_USER` to
`orca` and `PENGUIN_SLICE_ORCA` to its Orca (`slice/Dockerfile`), its start command sets
`PENGUIN_VERSION`, and the slice service at Railway is given `PENGUIN_SLICE_STOP_S` 20 as a
variable of the service, from the deploy command's settings file; the others stay at their
defaults: 240 s, one running and four waiting, 1,024 MB of parts. The 6,000 MB is the
figure to start from on the hosted service, chosen without a measurement there and the
owner's to change; the default in the code stays 2,000 MB, for one machine. The slice
container's own memory limit is set in Railway, above the ceiling plus what the slice
service needs beside Orca (6,902 MB by the calculation under "Sizing the host" in
[Plate limits](#plate-limits)), so that the ceiling ends one slice before Railway would
end the container and every waiting slice job with it. Any of these is changed in the slice
service's variables in Railway, which redeploys it. In the Railway project, where it was
first deployed on Sat 2026-12-05 (for the trials, in the project's `staging` environment;
the service runs in `production`), the slice container's limit, never set by hand, read
8,000,000,000 bytes (`memory.max`, and Railway's `serviceInstanceLimits`: 8 GB, 8 vCPU),
above the 6,902 MB.

**Sentry's settings are read first.** `serve` reads the four Sentry settings
(`limits.sentry_settings`) before any other, makes the sender from them, and only then
calls `create_app`, which reads the rest: so every other refused setting is sent to Sentry
as an error before the process exits ([The slice service's Sentry sender](#the-slice-services-sentry-sender),
"A failure at start"). A refused Sentry setting itself is printed and exits 2 unsent, since
the DSN may be the setting refused. `create_app` reads them again beside the others, so an
application made without `serve` (the fast suite's) refuses them the same way. At Railway
the slice service holds `PENGUIN_SENTRY_DSN` (written by `setup`) and
`PENGUIN_SENTRY_REQUIRED` `1`; the other two stay at their defaults. The one state in which
it sends nothing at Railway, and keeps sending nothing across the next `setup` and deploy, is
the plan's [off state](../docs/plans/2026-12-16-sentry-plan.md#the-off-state):
`PENGUIN_SENTRY_REQUIRED` `0` and no DSN.

## The slice container

Built in phase 3 ([Security](README.md#security),
[Taking a new Orca version](README.md#taking-a-new-orca-version)). [D33, D42, D253, D305]
The slice container runs one slice service process and the pinned Orca, from the image
`slice/Dockerfile`, built with the repository's root as its context (Railway is given the
root and the Dockerfile's path). `.dockerignore` at the root keeps out what is made on one
machine (every `.venv`, `slice/tools`, the slice service's tests, `.git`) and keeps
`front/`, `delivery/`, `wizard/` and `contracts/` whole for the front server's image.

**The image.** `python:3.12-slim-trixie` (Debian 13, glibc 2.41: Orca's Ubuntu 24.04
AppImage needs 2.38 or newer), published for x86_64 and aarch64, with the distribution's
packages of [Orca Slicer](#orca-slicer), `tini` and `curl`. Orca is installed by
`scripts/install-orca.sh`, so the version and its checksums are stated there alone; run as
root, the script stops on a library Orca's binary cannot find, so the image's build fails
on an unresolved library, and it runs Orca's `--help`. The environment is `uv sync
--frozen --no-dev` into `/app/slice/.venv`, and the build ends by slicing the sample part
with the real Orca (`container/smoke_slice.py`), which shows Orca runs on the build's
architecture. The image's build does not run the upstream check, which takes minutes and a
gigabyte or two at every deploy; the upstream check is run when the pin moves
(`make upgrade-orca`), as below.

**A new Orca version is a new image.** The version moves with `make upgrade-orca
VERSION=x.y.z` and the upstream check on a development machine (see
[Taking a new upstream version](#taking-a-new-upstream-version)); the pull request that
changes the pin in `scripts/install-orca.sh` is deployed like any other change, and the
image built from it carries the new Orca.

**Two users.** `orca` (uid and gid 10002), whom Orca runs as, and `penguin` (10001), the
slice service, also a member of the group `orca` so that it reads and removes what Orca
writes. Neither has a home or a shell. Every folder and file of the image writable by every
user loses that (`/tmp` and `/var/tmp` become `penguin`'s alone, mode 1770), and `/app` is
writable by root only. The work folder `/work` is `penguin`'s, passed through (not listed)
by the group `orca` (0710).

**The start command.** `container/as-the-service.sh`, the image's entry point (in exec
form, so Railway's SIGTERM reaches PID 1), starts as root only to switch at once with
`setpriv` to `penguin`, keeping `CAP_KILL`, `CAP_SETGID` and `CAP_SETUID` as ambient
capabilities, with the bounding set cut to those three, and the umask 077; nothing runs as
root after it. It then execs `tini -s`, which passes SIGTERM and SIGINT on to its one
child and reaps what Orca leaves behind, and under it the one slice service process:
`python -m penguin_slice serve --work /work --host :: --port 8640`. Under docker `tini` is
PID 1; on Railway, with a draining time set, Railway's own init (`rlwy-init`, root) is
PID 1, `tini` PID 2 and the slice service PID 4 (seen Sat 2026-12-05), so `tini` registers
as a subreaper (`-s`) to still reap what Orca leaves, and Railway's SIGTERM reaches it
through that init: the replaced deployment logged `slice_service_stopping` and
`slice_service_stopped` (`how` `drained`) two seconds after the new one started. The three capabilities
are what starting Orca as another user and stopping it need; `CAP_SETUID` lets the slice
service become any user, so it guards against a flaw that writes where it should not, not
against code run inside the slice service (see [Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)).
A SIGTERM at a deploy then does what [Asked to stop](#asked-to-stop) says, bounded by the
stop's own bound (`PENGUIN_SLICE_STOP_S`, 20 s at Railway, step 6), which ends it before
Railway's draining time (30 s) does.

**The version.** The image's last step writes the slice service's version into
`/app/release-version` with `container/write-version.sh`: `<the build moment in UTC,
YYYYMMDDTHHMMSSZ>-<the first 7 characters of the commit>`, the commit from the build argument
`PENGUIN_RELEASE_COMMIT` (the Dockerfile declares it, and Railway passes the service's
variable of that name, which the deploy command sets to the full commit it deploys, to a build
that declares it: *believed*, from Railway's documentation), failing that
`RAILWAY_GIT_COMMIT_SHA` (which Railway gives a build it makes from GitHub itself), failing
both, or for a value that is not at least 7 hexadecimal digits, `0000000`. It is the image's
last step so that a new commit builds no earlier layer again. The start command exports
`PENGUIN_VERSION` from that file unless the environment already sets it, for every command
it runs, so the slice service gives the version on `GET /health` and on its lines
`slice_service_started` and `slice_service_load`. Tests: `tests/test_version_file.py` runs
the script with each kind of commit (the deploy command's, Railway's own, none, capitals,
too short, not hexadecimal) and holds the Dockerfile, the start command and the container's
check to it; neither the build nor the start command can run here (no docker; the start
command needs root), so the container's check compares the health route's version with the
file.

**Reached only over the private network.** `--host ::` listens on every address of both
families on one socket (`__main__._Server` clears `IPV6_V6ONLY` before it binds), since
Railway's private name resolves to IPv6 and IPv4 in environments made after Thu 2025-10-16
and to IPv6 only before ([the Railway brief](../docs/orchestration/phase-3/research/railway-docs-brief.md),
section 7). The port is 8640, fixed; the front server reaches the slice service at
`http://<the slice service's name in Railway>.railway.internal:8640`. The slice service
is given no public domain in Railway, so it has no address on the internet; nothing in a
request proves that it comes from the front server, and the private network is the only
guard, which is accepted. On one machine `serve` listens on the loopback address by
default, as before. Test: `tests/test_cli.py`
`test_on_the_ipv6_any_address_serve_answers_ipv4_and_ipv6`.

### The slice container's checks

They are not part of the fast suite: they need the running image. The checks of a running
container are one script, `container/check-container.sh`, run as root inside the slice
container beside its idle slice service; the stop is seen from outside. The project's
agents have no docker, so the checks are run on Railway itself, from a shell `railway ssh`
opens in the deployed slice container (Railway builds the image from `railway up` of the
repository's root, or from a push):

```
railway ssh --project <project id> --environment <environment> --service <slice service> \
    -- /app/slice/container/check-container.sh
```

It prints one line per check and `check-container: every check passed`, exit status 0, or
`FAILED: ...` lines and exit status 1. Run it while nothing slices (the checks start Orcas as
the slice service's user, and the sweep after each can kill another). `railway ssh` needs an
SSH key registered with Railway (`railway ssh keys add`) and the host's key accepted. The
stop is read from the log of the deployment a new deploy replaces (`railway up` again, or
`railway redeploy --service <slice service> --environment <environment>`):

```
railway logs --deployment --project <project id> --environment <environment> \
    --service <slice service> --lines 20 <the replaced deployment's id>
```

where `slice_service_stopping` and then `slice_service_stopped` must appear within the
draining time. On a machine with docker, `make -C slice image-check` (after `make -C slice
image`; `container/check-image.sh`) runs the same script in a container of the image and
then stops it with `docker stop`. All passed on Railway, x86_64, on Sat 2026-12-05 (the
[slice-image record](../docs/orchestration/phase-3/records/slice-image.md)).

| Check | What it shows that no faster test can |
|---|---|
| It answers | The image's own start command runs a slice service that answers on port 8640 over IPv4 and IPv6: on loopback of each family, and on Railway over the private name (`RAILWAY_PRIVATE_DOMAIN`) with `curl -4` and `curl -6` |
| Its version | `GET /health` answers `{"version": ...}` with exactly what `/app/release-version` holds: the build wrote the file and the start command exported it (added Sat 2026-12-05; seen on Railway at 18:55 PT that day, the health route answering `20261206T025835Z-880191a`) |
| No public domain | On Railway, `RAILWAY_PUBLIC_DOMAIN` is unset in the container, which Railway sets for a service with a public domain |
| The processes (`container/check_confinement.py`) | `tini` (PID 1 under docker, the child of Railway's init on Railway) and the one slice service process under it; both run as `penguin`, the slice service holding exactly `CAP_KILL`, `CAP_SETGID` and `CAP_SETUID` |
| Orca confined (the same) | A stand-in Orca run by the slice service's own code (`container/escaping_orca.py`) runs as `orca` and its group, with no supplementary group, no capability in any set (inheritable included) and no way to gain one, its umask 007; it writes its own output folder and home, and is refused writing into the slice service's code, the work folder, another slice job's folder, the part store, `/tmp`, `/var/tmp` and the folder above its own; it cannot read another slice job's file or signal the slice service; it finds no folder to write in but its own and those the container runtime mounts for every process (`/dev/shm`, `/dev/mqueue`); what it wrote is removed afterwards |
| The real Orca slices (`container/smoke_slice.py`) | The pinned Orca slices the sample part as `orca`, with only its scratch folder to write in (`smoke_slice`); and a plate of the sample part on the catalog's H2S 0.6 mm High Flow nozzle with Generic PETG, read and sliced by the slice service's own code for a plate configuration, so Orca is given the catalog's assembled printer and filament profiles as a slice job gives them (`smoke_slice_plate`, added after Thu 2026-12-17, when a release that handed Orca those files from `/tmp` crashed every slice on Railway while every suite passed; [Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)). The image's build runs both as root before Orca has a user, so only the check in the running container runs them as two users |
| It stops | A SIGTERM at a deploy (or `docker stop`) reaches the slice service through `tini`: it writes `slice_service_stopping` and `slice_service_stopped`, and under docker the container exits 0 |

`smoke_slice.py` is held to the slice service's code by `tests/test_container_smoke.py` (the
fake Orca: both lines, nothing left behind, a crash as exit status 1 with its code) and
`tests_orca/test_smoke_slice_real_orca.py` (both slices with the pinned Orca, on a machine of
one user). Only the check in the slice container shows the plate sliced as `orca`.

`make -C slice image PLATFORM=linux/amd64` builds Railway's architecture on another machine
(docker buildx with QEMU); by default the image is built for the machine that builds it.

**On Railway** (seen Sat 2026-12-05, the [slice-image record](../docs/orchestration/phase-3/records/slice-image.md)):
the build from a fresh cache takes about a minute (the archive's arrival to the image
pushed: 57 s, of which the distribution's packages 22 s and Orca's download and extraction
2 s), and about 20 s when only the code changed; a deployed container answers about 6 s after
its image is pushed. The service needs these settings in Railway and no secret, all written
in the deploy command's settings file: `RAILWAY_DOCKERFILE_PATH` `slice/Dockerfile`;
`RAILWAY_DEPLOYMENT_DRAINING_SECONDS` 30 (the trial ran at 300; nothing can count on reaching
the old process once the name has moved, so a longer time protects nothing, and a short one
frees the old container's memory sooner; Railway took about 45 s in practice);
`PENGUIN_SLICE_STOP_S` 20; `PENGUIN_RELEASE_COMMIT`, set by the deploy command; and the
health check's path, `/health`. The image sets the rest. Railway's own `PORT` (8080) is
ignored.

## Orca Slicer

The slice service runs the Orca wrapper named by the environment variable
`PENGUIN_SLICE_ORCA`, or else `slice/tools/orca/orca-slicer`. It looks when a slice starts,
so the fast suite runs without Orca. `scripts/install-orca.sh` installs the pinned release
there (`PENGUIN_SLICE_ORCA_DEST` installs elsewhere, `PENGUIN_SLICE_ORCA_CACHE` keeps and
reuses each verified download). Its `ORCA_VERSION` line, with the three checksums below
it, is the only place the Orca version is stated; the tests read it from there.
Idempotent, the script exits at once when `tools/orca/VERSION` already records this
version for this platform. Linux x86_64, Linux aarch64 and macOS arm64 only.

On Linux the AppImage is extracted (no FUSE needed) and the wrapper runs the binary
directly with its own library path. When the host lacks Orca's runtime libraries and the
script is not running as root, it unpacks the missing Ubuntu 24.04 packages into
`tools/orca/hostlibs/`, verified against the archive's SHA-256 index. As root it stops
instead; install the distribution's packages:

```
libopengl0 libegl1 libgl1 libglx0 libglu1-mesa libgtk-3-0t64 libgdk-pixbuf-2.0-0
libatk1.0-0t64 libcairo2 libcairo-gobject2 libpango-1.0-0 libpangocairo-1.0-0
libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 libglib2.0-0t64 libdbus-1-3
libgstreamer1.0-0 libgstreamer-plugins-base1.0-0 libwebkit2gtk-4.1-0
libjavascriptcoregtk-4.1-0 libsoup-3.0-0 libsecret-1-0 libwayland-client0 libwayland-egl1
libwayland-server0 libxkbcommon0 libx11-6 libxext6 libsm6 libice6 libstdc++6 libexpat1
liblzma5 libmspack0t64 zlib1g
```

`slicer.py` is the one module that runs Orca and reads what Orca writes: the command
lines, the environment, Orca's return codes (`ORCA_RETURN_CODES`, the only table of them),
its reasons in `result.json`, its debug log (`orca_log_warnings`, `orca_log_conflicts`), its progress messages
(`ORCA_STAGES`), and the sliced file's entries. A change in a new Orca is absorbed there.

**How Orca is run.** With an allowlisted environment (`PATH`, `TMPDIR`, `LANG`, `USER`,
`LOGNAME`) and its own `HOME`, `XDG_CONFIG_HOME`, `XDG_RUNTIME_DIR` and `--datadir` in the
slice's scratch folder, so secrets never reach it and two slices never share state; in a
session of its own, so Orca and every child it starts form one process group; on Linux
with `PR_SET_PDEATHSIG`, so Orca dies with the thread that started it even when the
service is killed outright; with stdout and stderr read as they arrive into a tail of the
last 200 lines (a line is cut at 4 kB), so megabytes of output neither block Orca nor sit
in memory; with `--debug 3 --logfile <scratch>/orca.log`, its debug log (about 12 kB for a
small plate, removed with the scratch folder). A plate is sliced with
`--arrange 0 --orient 0`: Orca keeps every instance where the plate configuration put it.
The plate 3MF lists its objects grouped by part and its build items in instance order, so
the right placement rests on Orca pairing each build item with its object by `objectid`;
the real-Orca suite slices nine interleaved instances of three parts and holds each named
object's first layer to its own instance within 0.25 mm
(`test_interleaved_parts_each_land_where_their_own_instance_is_placed`). Before Orca starts, whatever an earlier run left in its folder that the service reads (the
sliced file and its temporary name, `result.json`, the debug log) is removed, so a stop
before Orca writes anything is never handed an old file.

**Stopping Orca.** A cancel or the timeout sends SIGTERM to the process group, waits
`STOP_GRACE_S` (5 s) for Orca to go, then sends SIGKILL. Whatever is left of the group is
killed once Orca has exited, and only then is Orca reaped, so the group's id cannot be
reused under the service. A cancel is reported only after all of this, and a cancel always
discards the sliced file.

### Orca as a Unix user of its own

Built in phase 3 ([Security](README.md#security)). [D253, D305] With
`PENGUIN_SLICE_ORCA_USER` set (the slice container sets `orca`), the slice service starts
Orca as that user, so a flaw in Orca cannot alter the slice service or reach another slice
job's files; unset, as on one machine, Orca runs as the slice service's own user. In
`slicer._run_orca`, for each run:

- **Shared with Orca's group, and nothing more** (`slicer.share_with_orca`): Orca's output
  folder is made the group's, read, written and passed through, its new entries the
  group's (mode 2770); each file Orca reads gets the group's read; every folder above them
  that the slice service owns gets the group's pass-through only, never its listing. Every
  file Orca reads for a plate is the slice job's own, in its scratch folder under the work
  folder (`plate_configuration.run_plate_configuration`): the plate 3MF, the printer profile
  (`printer.json`, a copy), the filament profile (`filament.json`, a copy, or built with the
  plate's filament changes) and the process (`process.json`, with the overrides). The
  pass-through stops at the first folder the slice service does not own, so a file elsewhere
  is reachable only when every folder above it already lets other users through: `/app`
  does, `/tmp` does not (it is the slice service's alone, 1770), and the catalog's assembled
  profiles live in a folder the slice service alone may read (`catalog._assembled_file`; then
  in `/tmp`, now in the work folder). Seen Thu 2026-12-17 05:45 PT: the release of `183890e5` handed Orca the assembled
  printer and filament profiles from that folder, and on Railway every slice failed with
  `slice.orca_crashed`, Orca ending on SIGABRT after `boost::filesystem::status: Permission
  denied` on `/tmp/penguin-slice-profiles-…/printer-….json`, while every suite on a machine
  of one user passed; `6f717fb5` was put back. The slice job's own copies are the fix, and
  `tests/test_plate_configuration.py`
  `test_every_file_orca_is_given_is_inside_the_slice_jobs_scratch_folder` holds the rule.
  The slice service's umask is 077 in the slice container, so another slice job's folder,
  the part store and the parts a slice job holds stay the slice service's alone. Orca's
  home and XDG folders are the group's (2770), its `TMPDIR` a folder of its own beside them
  (`slicer.orca_env(shared=True)`), and the progress pipe the group's to write (0660).
- **Started as that user** (`slicer._as_user`): Popen's `user`, `group`, `extra_groups=[]`
  and `umask=0o007`, so Orca has its user and group and no other, and what it writes its
  group may read, write and remove; then the child set-up (`slicer._child_setup`) clears
  the ambient capabilities, so the program it execs holds none of the slice service's, sets
  `no_new_privs`, and sets the parent-death signal (after the switch, which would clear it).
- **Swept after** (`slicer.sweep_after_orca`, `slicer.ORCA_SWEEP`): once Orca is gone, a
  shell run as Orca's user kills every process of that user left over (a process a flaw
  started in a session of its own escapes the group's stop), but only when no other Orca of
  this slice service process runs (`slicer._ORCAS`; the kill and the count are under one
  lock, so no Orca starts in between), and makes everything in the output folder the
  group's to read, write and remove whatever Orca did to its modes. The sweep never
  changes how the slice ended. At start, with an Orca user, the slice service sweeps its
  whole work folder the same way, for what a slice service process that died left.
- **The sliced file delivered is the slice service's** (`service.slice_plate_configuration`):
  a sliced file Orca's user wrote is first copied into a file of the slice service's own,
  so no later Orca can alter a sliced file waiting to be collected.

Starting Orca as another user and stopping it need `CAP_SETUID`, `CAP_SETGID` and
`CAP_KILL`, which the slice container's start command gives the slice service
([The slice container](#the-slice-container)); without them the slice service refuses to
start, naming `PENGUIN_SLICE_ORCA_USER` (`slicer.check_orca_user`, reading `CapEff` from
`/proc/self/status`), rather than run Orca it could not stop. If Railway's runtime does not
grant them, unsetting `PENGUIN_SLICE_ORCA_USER` in Railway runs Orca as the slice service
again, without this confinement, until it does. An Orca that cannot be started as its user
is `slice.orca_unstartable`, its detail naming the user. Not confined: what the container
runtime mounts writable for every process (`/dev/shm`, `/dev/mqueue`), and the slice
container's network; the measurement run beside the slice service
([Measuring on the slice container](#measuring-on-the-slice-container)) is a second slice
service process, whose sweep can kill the slice service's Orca and the reverse, so it is
run while nobody slices.

Tests: `tests/test_orca_user.py` (the setting and its refusals; the check of the
capabilities at start; Popen's arguments name the user, group, no other group and the umask;
a switch this unprivileged process may not make is `slice.orca_unstartable`; what is shared
and its modes; the sweep's command, its kill only when alone, and the sweep's shell making a
locked folder the group's), `tests/test_service.py`
`test_a_sliced_file_of_orcas_own_user_is_delivered_as_a_copy_of_the_services`,
`tests/test_plate_configuration.py`
`test_every_file_orca_is_given_is_inside_the_slice_jobs_scratch_folder` (with the catalog's
assembled profiles, with and without filament changes); and the image's checks, which alone
run two users. A machine of one user cannot show a file Orca's user cannot reach: there the
slice service and Orca are one user, and `/tmp` lets everyone through. What the fast suite
holds is the rule; that the rule is the container's is *believed* from the image's modes
until the image's checks slice a plate of assembled profiles in the slice container
([The slice container's checks](#the-slice-containers-checks)).

**What Orca reports while slicing.** Found by experiment with the pinned 2.4.2, headless on
aarch64 Linux: stdout carries almost nothing (one line on failure, `run found error,
return -100, exit...`, and at most a harmless Wayland socket warning). `--pipe <path>` is
the progress channel: Orca opens the path (a FIFO the service makes) and writes one JSON
object per line, `{"message", "plate_count", "plate_index", "plate_percent",
"total_percent"}`, at each of its stages: "Start to load files" (1%), "Loading files
finished" (2), "Prepare slicing" (3), "Slicing begins" (6), "Slicing mesh" (7),
"Generating walls" (16), "Generating infill regions" (25), "Generating infill toolpath"
(34), "Checking support necessity" (48), "Detect overhangs for auto-lift" (66),
"Optimizing toolpath" (70), "Generating G-code" (75), "Slicing finished" (93), "Generate
thumbnails" (94), "Exporting 3mf" (97), "All done, Success" (100). The slice service maps
each message to a stage (`slicer.ORCA_STAGES`) and reports Orca's own `total_percent` as
the fraction; it invents none between messages. On a small plate the first messages can
arrive together. Generating G-code takes most of the time on a large plate, so the
fraction sits at 0.75 longest. Orca's command line starts its warning reports only when
`--pipe` is given.

**What Orca says when it fails.** Its return code is in `result.json` (`return_code`)
and in the exit status as a byte (-100 is exit 156). Its general reason is
`error_string`; the specific one, when it gives one, is `sliced_plates[].warning_message`,
for example "Object can't be printed for empty layer between 9.9 and 11.34.\nObject: Tower
#1\nMaybe parts of the object at these height are too thin, or the object has faulty
mesh". Both are read before the scratch folder is removed and kept in the detail.

**Orca's own sentence in an error report.** Built in phase 2
([Orca's own sentence in an error report](README.md#orcas-own-sentence-in-an-error-report);
[the error report's `orca_sentence`](../contracts/error-report.md#fields)). The reports of
`slice.empty_layers` and `slice.empty_layers_with_supports` (`errors.ORCA_SENTENCE_CODES`)
carry `orca_sentence`: the line of Orca's `warning_message` that names the empty layer
(`slicer._gap_sentence`, the line `EMPTY_LAYER_RE` matched, which is its first line with
the pinned Orca), exactly as Orca wrote it but for the spaces around it, such as "Object
can't be printed for empty layer between 9.9 and 11.34.". A line over 300 characters
(`slicer.ORCA_SENTENCE_MAX_CHARS`) is left out rather than cut, since a cut quotation would
no longer be Orca's words; so is a sentence Orca did not write. `errors.error_report` adds
the field on those two codes only, so no other code's report ever carries it, whatever its
exception holds. With supports on the pinned Orca names other heights for the same part
(9.9 and 10.62 for the corpus' `slivers_and_lattice` part). Tests: `tests/test_slicer.py`
(the sentence kept, the line found wherever it is in the warning, 300 characters kept and
301 left out, no other failure keeping one), `tests/test_errors.py` (each of the two codes
carries it from the fake Orca's message, every other code's report has none, a gap failure
without one leaves it out, and
[the error report's example](../contracts/examples/error-report-orca-sentence.json) equals
what the code produces), and the upstream check `test_orcas_empty_layer_sentence_is_pinned`,
which pins the wording with supports off and on.

A setting Orca refuses before it slices, one the table of settings accepts (the table
gives `initial_layer_print_height` a least value and no greatest, so a 9 mm first layer
passes it), makes Orca return -51 with the general `error_string` "There are some incorrect
slicing parameters in the 3mf. Please verify the slicing of all plates in Orca Slicer before
uploading."; its reason is on stdout and in its debug log, "got error when validate: Layer
height cannot exceed nozzle diameter." (`slicer.LOG_VALIDATE_RE`,
`slicer.orca_log_validate_error`). The slice service answers `slice.bad_overrides` with its
own sentence naming the settings the plate changes (see [Error codes](#error-codes)); the
upstream check `test_a_setting_orca_refuses_before_slicing_names_the_changed_settings` pins
the code and the log's line, and `tests/test_errors.py` `TestSettingsOrcaRefuses` the report
from the fake Orca's `refuse_settings`.

For a
plate with nothing to slice Orca returns -100 with only the general `error_string`, and
says why on stdout: "No layers were detected. You might want to repair your STL file(s) or
check their size or thickness and retry." (an open 100 mm box, a box with half its
triangles, a tilted flat sheet) or "The print is empty. The model is not printable with
current print settings." (a 0.15 mm cube, a 0.15 mm needle); the service reads those lines
(`ORCA_OUTPUT_REASONS`) into `slice.no_layers` and `slice.print_empty`, and into the log's
Orca reason. An Orca that cannot load a shared library exits 127 with the loader's words
and no `result.json` (`slice.orca_unstartable`). Under an address-space limit Orca prints
`std::bad_alloc` and returns -100 (1 GB), or aborts with SIGABRT after "terminate called
recursively" (500 MB, reported as a crash: the words do not say memory).

**Orca's debug log.** Every warning Orca reported while slicing is in its debug log; its
`result.json` holds at most one of them, and on a plate of several warned instances which
one changes from run to run (the Popcorn Penguins' mixed plate warned of four blocks and the pulley,
and `result.json` named the Elevator Block Top in one slice and the Elevator Block Carriage
in the next). The service reads the log in one place, `slicer._log_lines` (each line read as
at most 4 kB, at most 64 MB of the log), for two things. `slicer.orca_log_warnings` takes
the lines matching `LOG_WARNING_RE`, `cli_status_callback: percent=-1, warning_step=7,
message=..., message_type=2, flag=32`. `slicer.orca_log_conflicts` takes the line Orca
writes when it refuses a plate with -101, `gcode path conflicts found between
Elevator_Block_Top #2 and Elevator_Block_Top #1` (`LOG_CONFLICT_RE`), the one place that
names the two instances (`result.json` says only "G-code conflicts detected after slicing
... try moving the wipe tower"). A warning from either source goes through one normaliser
(stripped, cut to 300 characters), so the same warning in `result.json` and the log is one
warning. Warnings and pairs are kept each once and sorted with the runs of digits in them
read as numbers, `#2` before `#10`, without converting them (a run of 5,000 digits is
fine), ties broken on the text itself (`007` before `07` before `7`), so the order never
depends on Orca's threads; the whole log is read and the first of that order kept, so a
plate with more warnings than are kept keeps the same ones every time. After a good slice
the sliced file's summary carries every warning with `result.json`'s, the first 300
(`slicer.plate_warnings`).
When Orca fails with only its general reason (`slice.orca_failed`), the first 5 go into
the `detail`, each as a line `orca debug log warning: <Orca's words>`, and never into the
sentence, which stays "The slicer could not slice this plate.": Orca's words reach a user
on the two failures about a gap only ([the contract's rules](../contracts/error-report.md#rules);
the owner's feedback on the phase 2 review, item 21). The log cannot say which warning, if
any, is why the slice failed: a part that slices soundly warns too, so on a plate where
another part fails its warning is beside the point. For a 20 x 20 x 5 mm block on a stem
0.4 mm across (re-oriented, it prints) the detail reads "orca debug log warning: It seems
object Block #1 has floating regions. Please re-orient the object or enable support
generation.". The limit, measured: a mushroom (a 20 mm cap on a 3 mm stem) slices alone
with the warning "It seems object Mushroom #1 has floating cantilever"; beside a needle that
fails, the slice fails because of the needle, the needle is named nowhere, and the
mushroom's warning is the only one the detail holds (the real-Orca suite holds both
plates). The service never states a reason of Orca's the log does not give. Some reasons reach no file at all. A part
whose first layer is empty (a needle 0.3 mm across and 300 mm tall, thinner than the
nozzle prints) fails as an error that the pinned Orca collects and loses (it prints
`Errors` on stderr): neither `result.json` nor the debug log, even at `--debug 5`, holds
the reason, so that part gets the general sentence. The one exception is the slice
service's own finding, `slice.rests_on_an_edge`: an instance resting on no face of its own,
measured from the part itself and never from a reason Orca did not give
([The plate configuration in its phase 2 form](#the-plate-configuration-in-its-phase-2-form)
has its rule; a needle stands on a face
and keeps the general sentence). The debug log's format is Orca's and
can change at an upgrade: the upstream check slices the block on a stem and fails when the
reason is no longer found (see "Taking a new upstream version").

## Profiles

`src/penguin_slice/profiles/` holds the default set, three self-contained Orca profiles
flattened from the BBL vendor tree inside the installed Orca:

| File | Source profile |
|---|---|
| `printer.json` | `machine/Bambu Lab H2S 0.6 nozzle` |
| `filament.json` | `filament/Generic PETG @BBL H2S` |
| `process.json` | `process/0.24mm Balanced Quality @BBL H2S 0.6 nozzle` |

A Bambu Lab H2S with the 0.6 mm High Flow hardened steel nozzle, Generic PETG and the
Textured PEI Plate. The nozzle variant and the plate are in no vendor profile, so the
flattening script writes `nozzle_volume_type` and `curr_bed_type` into the default set's
printer profile, and the catalog writes them into every printer profile it assembles
(below); without them Orca's command line falls back to the Standard nozzle and the smooth
plate, silently.

### The profile catalog

Built in stage 1 ([Offer profiles: the profile catalog](README.md#offer-profiles-the-profile-catalog);
[the wider profile catalog's details](../docs/specs/2026-12-15-wider-profile-catalog-design-details.md)).
`scripts/flatten_orca_profiles.py` builds it from the installed Orca's BBL tree and filament
library (`build_catalog`), and `src/penguin_slice/catalog.py` reads it.

**What the build takes.** Every instantiable machine profile of the BBL tree but those of
`TWO_NOZZLE_MODELS` (Bambu Lab H2D, H2D Pro, X2D; skipped with the reason "a model with two
nozzles"), each with its flows: a flow is in when "<main extruder's type> <flow>" (the main
extruder is `master_extruder_id`) is in its `printer_extruder_variant`, but a 0.2 mm nozzle is
standard only (`catalog.STANDARD_ONLY_MM`, within `DIAMETER_TOLERANCE_MM` 0.01; Orca's
`Plater.cpp` at v2.4.2, read on the web, believed). Every instantiable filament profile and
set of Orca print settings whose `compatible_printers` names one of them, with its **fits**,
the pairs (`printer`, `nozzle_flow`) it may be sliced with: a filament profile fits each flow
of each machine profile it names, marked `no_high_flow_form` where its
`filament_extruder_variant` lacks the High Flow string; a set of Orca print settings fits a
flow only where its `print_extruder_variant` holds that flow's string. The names of left-out
machines are dropped from `compatible_printers`; every left-out profile is listed in the
index's `skipped` (`kind`, `name`, `reason`).

**Printers of other makers** (`OTHER_PRINTERS`, `add_other_printers`; built Tue 2026-12-29,
[the design](../docs/specs/2026-12-29-prusa-filaments-and-models-filaments.md)). One row a nozzle and flow, 50 rows
of eight Prusa models: the vendor's tree of the installed Orca (`vendor`), its machine profile (`profile`), the
`name` and `model` (`printer_model`) the catalog gives it, its `flow`, `printer_file`, and the machine profile whose
filament profiles it takes (`filaments_of`: the CORE One's for the CORE One L, which Orca lists in two only). A High
Flow nozzle is a printer profile of its own under the standard one's `model`, with `nozzle_flows`
`["high_flow"]`: `Prusa MK4S HF 0.4 nozzle`. It keeps Orca's `printer_notes`, by which the CORE One's start G-code states
`F1`. `extruder_type` is `Direct Drive`, and each kind's variant list holds the row's flow. `printer_file` (`"gcode"`) is
in the printer's entry of `index.json`, and in no Bambu Lab printer's; the summary holds it after `file` only when the
entry does (`service.py`), and printer delivery reads it to send G-code. `START_LINES` holds the lines Orca's one-tool
XL profile lacks (`M862.5 P2`, `M862.6 P"Input shaper"`) and the line they follow; the build fails when that line is not
there once or the check already is.

- **What fits** is Orca's rule (`Preset.cpp`, v2.4.2): a non-empty `compatible_printers` decides alone, else
  `compatible_printers_condition` (`condition_holds`: `printer_notes=~/…/`, `!~`, `nozzle_diameter[0]==`,
  `single_extruder_multi_material` and `and`; any other form fails the build), and a profile with neither fits every
  printer. For a printer that any set of Orca print settings names, the sets that name it are the only ones.
- **Orca print settings.** Never those of `OTHER_LEFT_OUT` (the soluble families and `High Flow`, without case). Of the
  rest the catalog keeps those a row of the table of layers or a `default_process` names, 138 of 255: no page can
  reach the others. A `default_process` that does not fit or does not exist is replaced by the fitting set of the
  nearest height in its name, of the same family where there is one. A set that a standard and a High Flow
  printer profile share lists both variants; the G-code is the same as with either (seen, the record of
  Tue 2026-12-29).
- **Old names and values** (`in_todays_names`), as Orca's `PrintConfigDef::handle_legacy` reads them:
  `wall_infill_order` as `wall_sequence`, with `precise_outer_wall` `0` for the outer wall first, which Orca ignores for that
  order while warning at each slice that it does (the same moves either way, seen on Tue 2026-12-29); a percentage in one of
  `NO_PERCENT` dropped, Orca's default holding; the pattern `zig-zag` as `rectilinear`; `sparse_infill_anchor` as
  `infill_anchor`; `chamber_temperatures` as `chamber_temperature`. A bare text where the library holds a list is
  a list of one.
- **Parents** are found as Orca does it (`PresetBundle.cpp`, `load_vendor_configs_from_json`, read): a library profile's in the
  library alone; one of the maker's in the maker's tree, else in the library, with everything above it from there. Nine bases
  such as `fdm_filament_pla` are in both trees. The Bambu Lab part still looks every name up in the Bambu Lab tree first,
  which is wrong for 156 profiles of 26 filaments
  ([the plan](../docs/plans/penguin-slicer-plan.md#bambu-lab-filaments-on-the-wrong-bases)).
- **Filament profiles.** The maker's own win over the library's of the same catalog filament. `Prusa Generic X` is
  `Generic X`, `Prusa Generic FLEX` is `Generic TPU` (`SAME_FILAMENT`), a `… HF` one is left out, and of two of one
  catalog filament the one named for the printer wins. The names: `<alias> @<our printer profile>`, one a printer
  profile, for the maker's own; `<alias> @<the end of the maker's profile it takes values from>` for the library's,
  or `<alias> @System` where there is none of the same plastic. A library profile takes `TAKEN` (the start G-code,
  pressure advance, and the chamber's and the idle nozzle's temperature where the maker's has them) and the lower
  `filament_max_volumetric_speed`; its High Flow fits are marked `no_high_flow_form`.
- **On each of them**: `textured_plate_temp` and `textured_plate_temp_initial_layer` are the `hot_plate_temp` ones;
  `filament_type` is `plastic_word`'s, one of the 14 words of Prusa's firmware 9.2.0 or Orca's own where it has none;
  `filament_id` is that of the catalog filament's Bambu Lab form, else the library's, else none.

Tests: `tests/test_catalog_other_printers.py` (a made-up maker's tree beside the made-up BBL tree, and what the
checked-in catalog holds for each model), `tests/test_profile_check.py` (its limits),
`tests/test_print_config_flows.py`, `tests/test_contracts.py` (the summary); with the real Orca,
`tests_orca/test_prusa.py` and `tests_orca/test_prusa_filament_values.py`, which compares every filament of every Prusa
nozzle with Orca's own files, resolved by code of its own.

**As built from Orca 2.4.2** (Tue 2026-12-29): 17 printer types, 86 printer profiles, 107
printer types and nozzles (57 of Bambu Lab, 50 of Prusa), 389 catalog filaments (388 of Orca's and the own G-Flex one)
with 7,783 filament profiles (1 own, 6,315 for Prusa printers), 288 sets of Orca print settings (150 of Bambu Lab);
skipped: 12 printer profiles, 530 filament profiles, 48 sets. 832 files, 11,577,764 bytes; the largest
`index.json`, 257,229 bytes of the 524,288 a file may have (its `skipped` list and the fits of the sets), then
`other/Generic_PETG.json`, 120,910, and `other/Generic_ABS.json`, 115,187; `layers-table.json` 19,553 bytes.
The Bambu Lab files are those of before the first Prusa, byte for byte.

**How it is stored** (`profiles/catalog/`). Grouped files, JSON indented by one with sorted
keys: one per printer type in `printer/` (`format`, `model`, `shared`, `profiles`: each
printer profile's name to its own settings), one per catalog filament in `filament/` (the
part of a filament profile's name before " @", `catalog.alias_of`: `format`, `alias`,
`vendor`, `material`, `shared`, `profiles`: each name to its `fits` and `settings`), and one
flattened file per set of Orca print settings in `process/` (indented by four, as before).
The filament profiles for printers of other makers are in files of their own, for in the Bambu Lab ones they would
leave little to share (21 MB in a trial): one per catalog filament in `other/`, of the same fields but that a
profile leaves out its `name` and `compatible_printers`, which the reader makes from its key and `fits`, and names by
`with` the values it took from one of the maker's own profiles, held once in `other-with.json` under that profile's
name in Orca. Read (`catalog._catalog_filaments`), a catalog filament holds the profiles of both files, each the
`parts` it is assembled from, and `Catalog.filament_material(name)` is the plastic a user reads for one of the
second kind.
`index.json`: `format` 1, `orca_version`, `printers` (`name`, `model`, `nozzle_diameter_mm`,
`nozzle_flows`, `usable_area` as corners, `usable_height`, `default_process`, `file`, and for a Bambu Lab one
`build_plates`, the words of those its model's file does not name in `not_support_bed_type`),
`aliases` (`alias`, `file`, `other_file`; `file` left out for a catalog filament no Bambu Lab printer has), `processes` (`name`, `layer_height`, `fits`,
`standard_speeds_on_high_flow`, `file`) and `skipped`. `standard_speeds_on_high_flow` marks a
set holding two different values for the standard and High Flow variants of a setting whose
name ends in "speed", which Orca 2.4.2 slices at the first (the H2S's 5 of 16 sets, the P2S's
8; see "Found with the real Orca" under [The table of settings](#the-table-of-settings)).

**How it is read.** `catalog.load_catalog()` reads every file, the offered list and the table
of layers once per process (`Catalog.load`, cached), when `catalog_routes.register` runs at
the start; a file that cannot be read, or an offered list that breaks its rules, raises
`catalog.CatalogError` and the slice service does not start. A printer profile is assembled
for one printer type and nozzle (`Catalog.printer_profile(name, flow, build_plate)`: its type's `shared`
settings, its own, `nozzle_volume_type` written for every extruder as the flow's word,
`FLOW_VARIANT_WORDS`, and the build plate, `curr_bed_type` Orca's name of it ("Textured PEI Plate" when
none is given) and `default_bed_type` its number, "4"), and a filament profile from its catalog filament's
file (`shared` with its own `settings`). Orca reads each from a file this process writes
once (`Catalog.profile_path`, `_assembled_file`): into a folder of its own
(`penguin-slice-profiles-<pid>-<start time>-*`, made by `scratch.make_scratch`), named by its
content's hash, written again if removed, the folder removed when the process ends. `serve`
puts the folder in its work folder (`catalog.assemble_under`), any other use in the temporary
folder. A process ended by SIGKILL removes nothing, so its folder goes at the next service's
start on that work folder (`clean_stale_scratch`), or when the next process makes its own
folder beside it. A set of Orca print settings is read from its catalog file. So
`slicer.SliceProfiles` stays three paths. The folder is its maker's alone (0700), so only the
slice service reads it; a slice job hands Orca its own copies in its scratch folder
([Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own), which also says what
happened on Thu 2026-12-17 when it did not).

**Which printer type and nozzle.** `print_config.choose_profiles(printer, filament, process,
catalog=None, nozzle_flow=None)`: `printer` `None` is the default set (which may name only its
own filament and process). Otherwise (`printer`, `nozzle_flow`) must be a pair of the catalog
(`Catalog.has_pair`), `nozzle_flow` `None` meaning `Catalog.default_flow`: High Flow, but standard where
the catalog holds no High Flow for the printer, which is what a plate configuration of before slices for. A
printer the catalog lacks is `slice.unknown_printer` with the sentence "The printer '…' is
not one the slicer knows." and the detail "printer '…' is not in the catalog"; a pair it
lacks the same sentence with "printer '…' with nozzle_flow '…' is not in the catalog". A
filament profile or set of Orca print settings that the catalog lacks or that does not fit
the pair (`Catalog.fits`) is `slice.profiles_not_offered` ("This plate's filament or print
settings cannot be used with this printer."), its detail naming which: "filament '…' and
process '…' not offered for printer '…' with nozzle_flow '…'". The slice job's log line
carries `printer_profile` and `nozzle_flow`. Tests: `tests/test_print_config_flows.py`.

**The build plate** ([the design](../docs/specs/2027-01-01-build-plate-design.md)). `build_plates.py` holds the
six: each word, Orca's name and number, the label a printer model's `not_support_bed_type` uses, and the
filament setting of its temperature. `choose_profiles(…, build_plate=None)` refuses one the printer does
not take (`Catalog.build_plates(name)`, None for a Prusa) with `BUILD_PLATE_NOT_TAKEN_MESSAGE`, and
`check_build_plate(profiles, filament_overrides)` one the filament with its changes does not support
(`build_plates.supported`) with `BUILD_PLATE_NOT_SUPPORTED_MESSAGE`; both are
`slice.profiles_not_offered` with the remedy `BUILD_PLATE_REMEDY`. Orca itself refuses only a temperature of 0
(exit code 195, "Plate 1: Cool Plate does not support filament 1"); where the profile states none it
heats to its own default, which is taken here as not supported. Textured PEI needs no statement, since
"Bambu ASA @BBL X1 0.6 nozzle" holds the letter V as its first layer's temperature there. The summary's `build_plate` is read
back from the printer profile's `curr_bed_type` (`print_config.build_plate_of`). Tests:
`tests/test_build_plates.py`, and with the real Orca `tests_orca/test_build_plate.py` (the bed temperature, the
`G29.1` height correction and Orca's `bed_type` for a P1P and an H2S).

**The offered list** (`profiles/offered.json`): `format` 1, `not_offered` and `removed`,
each a list of entries naming one of three kinds by their fields (`catalog.OFFERED_KINDS`:
a printer type and nozzle by `printer` and `nozzle_flow`, a catalog filament by `alias`, a
set of Orca print settings by `process`) with a `reason`. `catalog.offered_problems`, run by
the build and at every load, refuses a field not listed, a `format` other than 1, an empty
reason (a missing `reason` reads as empty), a name the catalog (before `removed`) does not
hold, an entry twice, and an entry in both lists. The build leaves `removed` entries out of
the catalog. An entry of `not_offered` is answered `offered: false` and left out of
`GET /catalog/offered` and of the table of layers' candidates. As built: `not_offered`
holds `{"alias": "Polymaker G-Flex PETG", "reason": "kept for pages of before only"}`;
`removed` is empty. Tests: `tests/test_offered_list.py` (on the made-up tree
`tests/catalog_tree.py`).

**The table of layers** (`profiles/layers-table.json`, `catalog.LAYERS`): `{"orca_version",
"rows"}`, one row for each printer profile, `{"thin", "medium", "thick", "thin_as_medium",
"thick_as_medium"}`, written by the build's `layers_table` by
[the profiles design's rule](../docs/specs/2026-12-15-group-profiles-design-details.md#the-table-of-layers);
the rule itself is not changed. As built (37 rows): the four H2S rows equal the design's.
Rows whose Medium is not Orca's `default_print_profile`: the A1's 0.6 mm nozzle (its default
"0.30mm Strength @BBL A1 0.6 nozzle" is no candidate; Medium is "0.30mm Standard @BBL A1 0.6
nozzle", the candidate at its height) and, by the rule of three, the H2S's and the P2S's 0.6
and 0.8 mm nozzles. Rows with a word as Medium: Thin on the H2S's and the P2S's 0.2 mm
nozzles. Every row's three sets fit every flow of their printer profile. Tests:
`tests/test_layers_table_rule.py` (the rule on the made-up tree), `tests/test_layers_table.py`
(the file); with the real Orca, `tests_orca/test_layers_rows_slice.py` slices the sample part
with each row's three sets on one nozzle of each printer type.

**What the plate needs.** `print_config.plate_needs(profiles)` reads the summary's six
fields of what the plate needs ([the sliced file](../contracts/sliced-file.md#summary),
[the printer type sliced for](../contracts/sliced-file.md#the-printer-type-sliced-for)) from
the profiles Orca was given, read in `plate_configuration.run_plate_configuration` before the
scratch folder is removed (`SliceResult.plate_needs`; the service falls back to the chosen
profiles only for a result that has none), so a plate with filament changes reads its
`filament_id` from the slice job's own filament profile: `printer_model` is the printer
profile's `printer_model` text (`service.SUMMARY_FIELDS` holds it after `nozzle_flow`);
`material` is the filament profile's
`filament_type[0]` as written, but for a printer of another maker, whose profile holds the printer's word (FLEX), the
catalog filament's `material` (`Catalog.filament_material`: TPU); `filament_id` its `filament_id` (`GFG99`), a non-blank text;
`filament_profile` its `name` cut before ` @` (`PROFILE_PRINTER_PART`: `Generic PETG @BBL
H2S` is `Generic PETG`; printer delivery compares materials only, so
`test_every_filled_petg_profile_reports_a_material_other_than_petg` holds that every carbon-
or glass-filled PETG of the catalog's Bambu Lab profiles names a material of its own: Bambu PETG-CF and Generic
PETG-CF say `PETG-CF`, and the catalog holds no glass-filled PETG); `nozzle_diameter_mm` the printer profile's
`nozzle_diameter[0]`, a number or a text wholly a positive finite number, as a number;
`nozzle_flow` the printer profile's `nozzle_volume_type[0]` through `NOZZLE_FLOWS`
(`Standard` is `standard`, `High Flow` is `high_flow`). A file that does not read, a key
missing, a value that is not a non-empty list, or any other value gives `null`, never a
failure. Since the catalog writes `nozzle_volume_type` for the flow sliced for, the flow
reads back the plate configuration's `nozzle_flow` (or its default): "high flow" means the
profile's High Flow variant was selected, a value the slice service writes, not one Orca
chose. `printer_model`, as a non-blank text, or `null`.
`test_every_catalog_printer_has_a_nozzle_diameter_and_a_volume_type` and
`test_every_catalog_filament_has_a_type` hold that the catalog gives all three for every printer and filament. With the real Orca,
`tests_orca/test_catalog_nozzles.py` slices the H2S's 0.4 mm standard nozzle and the A1's
0.4 mm nozzle and holds the summary's diameter, flow and model. A sliced file the
pinned Orca wrote for the H2S 0.6 mm printer (read on Sat 2026-12-05) agrees: its
`Metadata/slice_info.config` names the nozzle `nozzle_diameter="0.6"` with
`volume_type="High Flow"`, and its `Metadata/project_settings.config` lists exactly one
filament, so the start command's mapping of one entry fits.

**Building it again.** Orca's command line does not resolve `inherits` and the desktop app
exports only differences, so the default set, the catalog and the table of layers are
regenerated after an Orca upgrade (`make upgrade-orca` does it) and after an own filament
profile or the offered list is changed:

```
uv run --project slice python slice/scripts/flatten_orca_profiles.py
uv run --project slice python slice/scripts/flatten_orca_profiles.py --audit-only   # resolved values and their sources
uv run --project slice python slice/scripts/write_filament_profile_names.py   # the contract's table of filament profile names
make -C slice catalog-calibration   # the one-off slice of every printer type and nozzle, under the real-Orca lock
```

The front server's reduced log keeps the catalog's names by a pattern of their brands and printers
(`front/src/penguin_front/reduced_log.py`, `_CATALOG`): a new brand is added there, or its name is left out of the log.

Then copy `contracts/examples/filament-profile-names.json` (the ids of the filaments for Bambu Lab printers, 233 and
`PMPE20`) over the relay's `delivery/relay/penguin_delivery_relay/filament_profile_names.json`;
the slice service's and printer delivery's fast suites fail until both are done. The table
of settings reads nothing of the catalog, so `make settings-table` is needed only when the
Orca version moves. Tests of the build: `tests/test_catalog_build.py` and
`tests/test_flatten_orca_profiles.py` on the made-up tree `tests/catalog_tree.py`;
`tests_orca/test_orca.py`'s catalog check holds the checked-in grouped files and the table of
layers to what the build writes from the installed Orca.

### The one-off slice per printer type and nozzle

A calibration run of the catalog against the real Orca, never part of a suite, run by the
agent who builds a catalog: `make -C slice catalog-calibration [OUT=<record>]`
(`scripts/catalog_calibration.py`), under the real-Orca lock and the limits of
`make test-orca-locked` ([Tests](#tests)). For each printer type and nozzle it slices the
sample part through the HTTP interface with the printer profile's `default_process` and the
filament profile of `Generic PLA High Speed` that fits it, and records the verdict: done with
the summary's nozzle diameter and flow (a summary naming another nozzle is a failure), or the
failure's code and sentence. It then slices `Generic PLA` on `Bambu Lab P1S 0.4 nozzle` High
Flow, a filament with no form for that nozzle, and records whether Orca sliced with its
standard values (`STANDARD_VALUES`, read from the sliced file's project settings). For the printers of other
makers it slices each set of the row of the table of layers in `OTHER_MAKERS_FILAMENTS`, and on each 0.4 mm nozzle
every profile of the built-in default (605 slices in all, about a minute and a half, on Tue 2026-12-29). The
record, under `docs/orchestration/catalog/records/`, holds each pair, the verdict and the
sentence only: no time, memory, path, host or user name; an agent who did not make it reads
it for those before it is committed. A pair that fails goes into `offered.json`'s
`not_offered` with the record's words. Run on Thu 2026-12-17
([the record](../docs/orchestration/catalog/records/2026-12-17-one-off-slice.md)): 57 of 57
slice, each summary naming its nozzle, flow and printer type; Generic PLA on the P1S's
0.4 mm High Flow nozzle sliced with its standard values (`nozzle_temperature` 220,
`nozzle_temperature_initial_layer` 220, `filament_flow_ratio` 0.98,
`filament_max_volumetric_speed` 12), so `not_offered` gained nothing and the
`no_high_flow_form` fits stay. Tests: `tests/test_catalog_calibration.py` (the script with a
fake slice service). The streamed reports' keep-alive comment (`: keep-alive`) is skipped by
the script and by the real-Orca helper `through_the_http_interface`, since under load a slice
says nothing new for long enough that the stream sends one.

### The start with the whole catalog

Measured on an aarch64 Linux machine with 8 CPUs, three starts of
`python -m penguin_slice serve` until `GET /health` answered, then the cached routes asked.
Unit 1B (Thu 2026-12-17, the catalog alone): 0.32 s, 0.37 s and 0.32 s, `VmHWM` 81,020 kB,
81,052 kB and 81,028 kB (79 MB); the catalog's load and every answer worked out at start
take about 0.25 s of it. Unit 1J (the same day, the merged stage with the filament settings,
on a quiet machine, the format 2 table, the offered list and the built-in default's entries
asked): 1.01 s, 0.30 s and 0.28 s, `VmHWM` 81,064 kB, 80,992 kB and 80,988 kB. The gate:
`VmHWM` under 3,000 MB (half the slice container's 6,000 MB ceiling) and a start under 150 s
(half Railway's health check wait, `deploy/settings.toml` `health_timeout_s` 300), met by
far. `tests/test_catalog_memory.py` holds the loaded process under 3,000 MB and the catalog
loaded once however many requests ask, and reports the load's time as a test property, never
failing on it. Not seen at Railway: the deploy check's health step and the slice service's
`slice_service_started` and `slice_service_load` lines after the stage 1 deploy show it
([Unmeasured](README.md#unmeasured)). Sizes served: the format 2 table 196,070 bytes, the
offered answer 277,945 bytes (10,165 gzipped), the entries answer for the built-in default
40,484 bytes.

### Own filament profiles and the built-in default's profiles

**Own filament profiles.** An own filament profile is a filament profile PenguinSlicer
writes itself: an Orca filament profile of the catalog, its parent, with some settings
replaced. Each is one hand-written JSON file in `src/penguin_slice/profiles/own/filament/`
(`flatten_orca_profiles.OWN_FILAMENT_DIR`), kept apart from the generated `catalog/` and
never read by the running service, with exactly five fields:

| Field | Holds |
|---|---|
| `name` | its name, in Orca's form (`<filament> @BBL H2S`) |
| `parent` | an Orca filament profile of the catalog |
| `compatible_printers` | the printers it fits, each one its parent fits in the catalog (after the variant drops) |
| `settings` | the settings it replaces, each in the parent's own form: a text where the parent holds a text (`filament_id`), otherwise a list of as many texts as the parent's (`["230", "245"]`, the standard nozzle's value first and the High Flow nozzle's second) |
| `source` | where its figures come from, a link and a date, for the reader of the file |

`build_catalog(..., own_filaments=<folder>)` (the script's `--own-filaments`, by default
that folder; `None`, the default of the function, gives none, so a test that builds a
catalog from a made-up tree gives its own folder or none) writes each into the catalog as
its parent's flattened profile with `settings`, `name` and `compatible_printers` written
over it, as a catalog filament of its own (its alias, the name before " @") listed in
`index.json`'s `aliases` beside Orca's, in name order. The build stops with a `ValueError` naming the file, the profile and the fault
(`own_filament_profile`) on:

- a file that is not JSON, or not a JSON object;
- a field missing or not known;
- a field of the wrong type: `name`, `parent` and `source` must be texts, `settings` an
  object, `compatible_printers` a list of texts;
- an empty `name` (or one of spaces only);
- an empty `compatible_printers`, or one naming a printer twice;
- an empty `filament_id` (or one of spaces only), replaced or the parent's;
- `inherits`, `from` or `type` among the replaced settings (`BUILD_WRITTEN`): the build writes
  them into every flattened profile;
- a replaced setting the parent's flattened profile does not hold ("'<setting>' is not a
  setting of its parent '<parent>'"): the pinned Orca ignores a setting it does not know
  without a word (seen Sun 2026-12-13), so it would otherwise be a silent misspelling;
- `name` or `compatible_printers` among the replaced settings: they are written from the
  file's own fields;
- a value of another form or length than the parent's ("must be a list of 2 texts, as in its
  parent");
- a value equal to the parent's: the file holds differences only;
- a name of a filament profile anywhere in Orca's tree, or a `filament_id` (replaced or left
  as the parent's) equal to an Orca filament profile's of the catalog after trimming and
  upper-casing both, as the relay compares a plate's id with a spool's (`_same_id`). The rule is "not an
  Orca filament profile's id", not "unique": the catalog already holds one id in several
  files;
- a parent that is not a filament profile of the catalog;
- a printer the parent does not fit;
- two own filament profiles of one name.

The one own filament profile is `Polymaker G-Flex PETG @BBL H2S`
(`Polymaker_G-Flex_PETG__BBL_H2S.json`): parent `Generic PETG @BBL H2S`, fitting the
H2S 0.4 and 0.6 mm nozzles, with the 29 replaced settings of
[the design](../docs/specs/2026-12-13-g-flex-petg-filament-design.md#the-g-flex-filament-profile),
id `PMPE20`. Its flow limit, `fan_max_speed` and `slow_down_min_speed` stay the parent's. Its
catalog filament, "Polymaker G-Flex PETG", fits only the H2S's 0.4 and 0.6 mm High Flow
nozzles and is listed in `offered.json`'s `not_offered` ("kept for pages of before only"):
a plate configuration of before names it and slices on it
(`tests/test_previous_release.py::test_a_g_flex_plate_of_before_slices_on_its_own_filament_profile`),
and it goes in the release after the retirement of those shapes
([the plan's Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work),
"Retiring the shapes kept for pages of before").
`tests/test_flatten_orca_profiles.py` builds a catalog with an own filament profile on the
made-up tree, plants each refusal, and holds every own filament profile checked in to its
parent's catalog file with the own file written over it, derived from the files with no value
typed again; `tests_orca/test_orca.py`'s check of the checked-in catalog covers the own
filament profiles with the rest, and `tests_orca/test_configuration_profiles.py` asserts that
the built-in default's G-Flex PETG profile slices a file whose hottest nozzle temperature is
245 °C and whose settings block records 245 °C for the first layer
(`nozzle_temperature_initial_layer`) and for the other layers (`nozzle_temperature`).

**G-Flex PETG in the built-in default** (the configuration's format 2,
[the profiles design](../docs/specs/2026-12-15-group-profiles-design-details.md#g-flex-petg-as-an-entry-of-the-built-in-default)):
the catalog filament Generic PETG with G-Flex's 29 values as the profile's
`filament_overrides`, resolved for the flow by the page; the plate's own filament profile
then carries `filament_id` `PMPE20`. `tests_orca/test_filament_changes.py::test_gflex_as_the_entry_slices_as_its_own_filament_profile`
holds that it and the own filament profile give G-code equal but for the lines that name the
filament profile (and Orca's time line). The summary then reads `filament_id` `PMPE20`,
`material` `PETG` and `filament_profile` "Generic PETG", where a plate of before, on the own
filament profile, reads "Polymaker G-Flex PETG". The relay matches a spool by `filament_id`,
so a send is unchanged; the `send` line's plate filament profile and the front server's
report `sends` read "Generic PETG" for such a plate.

**The comparison with `main`, Thu 2026-12-17** (unit 1J, the real Orca 2.4.2 under the
real-Orca lock): every built-in default profile on the H2S's 0.6 mm High Flow nozzle with the
sample part, sliced by `main`'s slice service as format 1 names it and by stage 1 as
converted (the row of layers' set, the catalog filament's profile, the `overrides` and the
`filament_overrides` resolved for the flow, as
`tests_orca/test_converted_default_profiles_slice_as_before.py` builds it), the G-code
compared without the lines that name profiles or a date (that test's `NAMING`):

| Profile | G-code | Summary |
|---|---|---|
| PETG · Structural | equal | `printer_model` added |
| PETG · Pulley | equal | `printer_model` added |
| PETG · Mount | equal | `printer_model` added |
| PETG · Draft | equal | `printer_model` added |
| PLA · Standard | equal | `printer_model` added |
| G-Flex PETG · Standard | equal | `printer_model` added; `filament_profile` "Generic PETG" where `main` says "Polymaker G-Flex PETG" (the same `filament_id` `PMPE20`, `material` `PETG`) |

**The configurations' profiles against the catalog.** The front server checks a
configuration's form only; the Orca names and the overrides of its profiles are this
service's to check ([the configuration](../contracts/configuration.md#when-a-document-is-invalid)).
`tests/test_configuration_profiles.py` holds the contracts' format 1 configuration examples to them:
every profile's three names pass `choose_profiles` and its overrides pass
`validate_overrides`; `tests/test_default_profiles_meet_the_check.py` holds every profile of
the built-in default to the one check ([Filament settings and the one check](#filament-settings-and-the-one-check))
on every printer type and nozzle its catalog filament fits (107, all of them), with no problem; and every profile of the built-in default slices with supports on
(`supports_on`), of an automatic `support_type`, with neither `support_on_build_plate_only`
nor `support_critical_regions_only` turned on, the owner's condition of Sat 2026-12-05,
with a test that plants each of those faults and sees it found.
`tests_orca/test_configuration_profiles.py` slices the Pulley v3 alone with each profile of
the built-in default through the HTTP interface and holds that Orca sliced with every
override and laid supports.

**Comparing profiles on the real parts.** `scripts/compare_profiles.py` slices real parts
(`contracts/examples/parts/real/`) with a configuration's profiles for one filament and
with each stock process profile they start from (supports on, nothing else), through the
HTTP interface, and prints for each the print time, filament, walls, infill and the share of
the filament in supports; `--out` appends one JSON line per slice and `--keep` keeps the
sliced files. A measurement for people, outside every suite, under the real-Orca lock:

```
flock /var/tmp/penguin-locks/real-orca.lock uv run --project slice python slice/scripts/compare_profiles.py \
    --filament PETG --part pulley-v3 --part elevator-block-bottom-inner --out results.jsonl
```

The figures of Sun 2026-12-06 are in
[the research on print profiles](../docs/research/2026-12-05-print-profiles-for-robot-parts.md#what-each-profile-does-to-the-real-parts).

## The table of settings

Built in phase 2
([How the list of accepted settings is made](README.md#how-the-list-of-accepted-settings-is-made),
[Where the wizard gets the list of settings and the profile catalog's names](README.md#where-the-wizard-gets-the-list-of-settings-and-the-profile-catalogs-names),
[Accept settings](README.md#accept-settings),
[Taking a new Orca version](README.md#taking-a-new-orca-version);
[the table of settings](../contracts/settings-table.md),
[Settings in phase 2](../contracts/plate-configuration.md#settings-in-phase-2), passed on by
the front server's [request for it](../contracts/wizard-front-server.md#the-table-of-settings));
format 2, the filament settings, `default` and `follows_nozzle` built in stage 1
([the table's format 2](../contracts/settings-table.md#format-2)). The stored table,
`src/penguin_slice/settings/table.json`, is generated, never written by hand, and checked in:
`format` 2, `orca_version` `2.4.2` (from `classification.json`), `settings` (334, none of the
kind `text`) and `filament_settings` (101), and nothing else: no process values and no
catalog, which the slice service works out at its start (`catalog.process_values`,
[The profile catalog](#the-profile-catalog)); 223,487 bytes. Beside it,
`settings/table-format-1.json` is a byte-for-byte copy of the table as it was before stage 1
(`format` 1, the 16 H2S process profiles' values and the H2S catalog's names; 374,754 bytes),
kept for pages of before (`settings_table.load_format_1`, `FORMAT_1_PATH`) until the
retirement of those shapes.

**The source.** `SHA_SOURCE` in `scripts/install-orca.sh`, beside `ORCA_VERSION`, pins the
SHA-256 of GitHub's archive of the version's tag
(`https://github.com/OrcaSlicer/OrcaSlicer/archive/refs/tags/v<version>.tar.gz`, 131 MB for
2.4.2); `install-orca.sh` itself does not download it. `scripts/fetch_orca_source.py`
(`make orca-source`) downloads the archive, verifies it, and keeps only the four files the
generator reads (`make_settings_table.SOURCE_FILES`: `src/libslic3r/Preset.cpp`,
`src/libslic3r/PrintConfig.cpp`, `src/libslic3r/PrintConfig.hpp`, `src/slic3r/GUI/Tab.cpp`, 1.3 MB) in `tools/orca-source/`
with a `VERSION` stamp of the version and the checksum. It is idempotent: a stamp that
records the pin, its version and its checksum both, with every file there, downloads nothing; a stamp of the same
version with another checksum is fetched and verified again. A wrong checksum, an archive
that is not a `.tar.gz` or that lacks one of the four files keeps nothing new and leaves an
earlier source as it was; the earlier source is moved aside and removed only once the new
one is in place, so a failed move leaves it as it was too;
the members are read by name and written by the script, never extracted, so no path in the
archive is followed. `PENGUIN_SLICE_ORCA_CACHE` keeps each verified archive as
`OrcaSlicer-<version>.tar.gz` and reuses it, verified against the pin like a download: a
cached archive that has changed is refused by name, nothing is kept, and it stays in the
cache until removed (`test_a_changed_archive_in_the_cache_is_refused_and_named`); an
archive that fails its checksum is never cached. `make test-upstream` runs `make orca-source`
first. GitHub publishes no checksum of a tag's archive, so `make upgrade-orca` fetches the
new version's archive trusting the download and pins the checksum of what it received
([Taking a new upstream version](#taking-a-new-upstream-version)); every later fetch is
verified against that pin.

**The generator.** `scripts/make_settings_table.py` (`make settings-table`; `--check`
compares with the checked-in table instead of writing it, and exits 1 when they differ)
reads Orca's source as data, with regular expressions over the C++ text with its comments
removed; no code of Orca's is copied into PenguinSlicer (Orca is AGPL, PenguinSlicer MIT).
From `Preset.cpp` it takes the process settings, in Orca's order, from
`s_Preset_print_options` (355 at 2.4.2). From `PrintConfig.cpp` it takes each setting's
definition, the lines from its `def = this->add("<name>", <type>)` to the next assignment
of `def`: `label` (or `full_label` when there is no `label`), `tooltip` (the
`explanation`), `sidetext` (the `unit`), `min` and `max` (a literal or a named constant of
the file, `max_temp`), the `enum_values` and `enum_labels` of a choice (pushed one by one,
given as a braced list, or taken over from another definition through its variable,
`def_top_fill_pattern->enum_values`), and the default given to `set_default_value`, an
enum's default turned into its key through the file's `s_keys_map_<Type>` tables. A
setting without a `min` or `max` line has no bound in the table. Which settings Orca
keeps for each extruder variant comes from `print_options_with_variant`. From `Tab.cpp`
it takes the page (`section`) and setting group of each setting from `TabPrint::build`, in
the order Orca shows them, which is the table's order. Orca's type gives the kind:
`coFloat` a number in `decimal` form, `coInt` `integer`, `coPercent` `percent`,
`coFloatOrPercent` `decimal_or_percent`, `coBool` a choice of `"0"` and `"1"` labelled
"Off" and "On", `coEnum` a choice, `coString` a text; a list type is the same kind for a
setting kept for each variant and is refused otherwise. Every entry carries `default`,
Orca's default written as Orca writes it in a profile (a number as an ostream writes it, six
significant digits; a percentage with its `%`; on and off as `"0"` and `"1"`), but where that
default is a named constant of a header not fetched (`layer_height`, `reduce_crossing_wall`,
`raft_layers`): those take theirs from the kept format 1 copy's process values
(`catalog.setting_defaults`). A text setting's `max_length` is its default's length, and never
less than 1. The settings that follow the nozzle carry `follows_nozzle` true
(`classification.json`'s `follows_nozzle`, 13 with their reasons: `layer_height`, the eleven
`*line_width`, since Orca computes a percentage over the nozzle's diameter so a width in mm
fits one nozzle, and `infill_combination_max_layer_height`, which its explanation bounds by
the nozzle's diameter; no built-in default profile changes one).

**The filament settings** (stage 1; [the classification](../docs/specs/2026-12-15-group-profiles-design-details.md#which-filament-settings-are-offered-the-classification)).
From `Preset.cpp` the generator also reads `s_Preset_filament_options` and
`filament_options_with_variant`; from `PrintConfig.cpp` `filament_extruder_override_keys`
(the 16 retraction overrides Orca makes in a loop take the printer setting's definition and
are nullable); from `Tab.cpp` `TabFilament::build` with `add_filament_overrides_page` inlined
where it is called. A filament list setting takes its element type as its kind (`coEnums`
too). `classification.json`'s `filament` object: `programmatic` (3:
`filament_start_gcode`, `filament_end_gcode`, `filament_change_extrusion_role_gcode`),
`not_offered` (22, each with its reason: the text settings, the two temperature-range
settings that only feed Orca's warnings and the page's note, and those on no page),
`parameters` (101, the table's `filament_settings`) and `bounds` (21 added bounds, each no
looser than Orca's and with its reason: `filament_diameter` least value 1, since Orca's own
`validate` refuses below 1, seen with 0.01 and 0.99; `filament_flow_ratio` above 0,
`min_exclusive`; `filament_max_volumetric_speed` above 0). A filament entry also carries
`full_label` where Orca's differs from the label ("Nozzle temperature" where the label is
"Other layers"), `nil_allowed` and `nil_label` (only on the "Setting Overrides" page: its
Retraction group leaves the printer's value, `nil_label` `printer`, its Ironing group the
print settings', `process`; the other nullable settings, `filament_flow_ratio`,
`filament_adaptive_volumetric_speed`, `long_retractions_when_ec`,
`retraction_distances_when_ec`, take no `nil`, since Orca shows no "use another's value" box
for them), and `min_exclusive`. The generator also stops on a filament setting classified
nowhere, twice, or not Orca's; a filament text setting offered; one on no page; a name that
is a parameter of one list and a setting of the other (`compatible_printers`,
`compatible_printers_condition` and `inherits` are in both lists and are refused only as a
parameter of either); an added bound looser than Orca's or without a reason;
`follows_nozzle` naming a non-parameter or without a reason; a nullable setting on an
overrides group it does not know; and a choice whose default is none of its values. It
reads nothing of the profile catalog. For the process settings, the generator stops with a message naming the setting or the file
(`TableError`) when the source is missing, when a process setting is classified nowhere,
classified twice, or classified but not one of this Orca's, when a programmatic or not
offered setting has no reason, and when a parameter has no definition, is on no page, has
choices whose labels do not pair up, a default or a line it cannot read, or a type the
table cannot hold. A line it cannot read in a definition no parameter needs is no error.

**The classification.** `src/penguin_slice/settings/classification.json` classifies every
process setting of the pinned Orca by hand, in one of three lists: `parameters` (334, the
table's settings), `programmatic` (3) and `not_offered` (18), each of the last two with its
reason, which the refusal's `detail` carries ("override '<name>' is <list>: <reason>").
Programmatic: `post_process` (runs a program), `filename_format`
(names a file on the server: the sliced file's name, which the slice service sets) and
`process_change_extrusion_role_gcode` (custom G-code). The other custom G-code
(`machine_start_gcode`, `before_layer_change_gcode` and the rest) and every other setting
of the filament and printer profiles are no process setting, so they are in no list and
refused as such. Not offered: the 13 process settings Orca shows on no page of its process
settings (`travel_speed_z`, `enforce_support_layers`, `raft_expansion`,
`support_interface_loop_pattern`, `prime_tower_flat_ironing`, `wiping_volumes_extruders`,
`calib_flowrate_topinfill_special_order`, `ironing_expansion`, and the profile's own
bookkeeping: `print_extruder_id`, `print_extruder_variant`, `compatible_printers`,
`compatible_printers_condition`, `inherits`), which have no page or group to be shown
under; `small_area_infill_flow_compensation_model`, a list of figures no kind of entry
can describe; and the four settings that hold text in a form of Orca's own, which no entry
can check, left out by the owner on Wed 2026-12-02 (the feedback on the phase 2 review,
item 27): `notes` (free text kept with the profile), `extra_solid_infills` (a list of
layers), `sparse_infill_rotate_template` and `solid_infill_rotate_template` (templates of
angles). The kind `text` stays in the generator and the checks for a setting a later Orca
adds. The agent taking a new Orca version classifies every new setting before the
work is finished.

**The route.** [`GET /settings-table`](../contracts/slice-http-interface.md#get-settings-table),
in `catalog_routes.py` (moved there from `web.py` in stage 1, since Flask answers the first
route registered for a path): with no `format` or `format=1`, the kept copy's bytes whole
(`settings_table.load_format_1`); with `format=2`
([the contract](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)), the
format 2 table (`catalog.format_2_table`: the stored `settings` and `filament_settings`
as they are, `default` among their fields, and `catalog.printers`, every printer type and nozzle sorted by name
then flow, standard first, each with `name`, `nozzle_flow`, `model`, `nozzle_diameter_mm`,
`usable_area`, `usable_height`, `default_process` and `offered`), made compact once per
process at the start (`catalog_routes.served`); any other format `400 slice.bad_request`
("The table of settings has no format …"). Each is `application/json`, with
`Content-Encoding: gzip` (compressed once per process) when the request's `Accept-Encoding`
allows `gzip` with a quality above 0 (or `*`), and `Vary: Accept-Encoding`. It answers for
the whole slice service, so the user key is not looked at. A table that is missing or not a
table answers 500 with `slice.profile_unreadable` ("The slicer could not read its table of
settings."), logged; the slice service still starts then, and the catalog's routes answer
the same 500. The front server passes the table to the wizard unchanged and keeps no copy
from one start to the next.

**The process values** (`catalog.process_values`, worked out once per process at the start):
for every set of Orca print settings of the catalog (288) and every setting of the table,
the set's own value (a list's first: Orca 2.4.2 reads a setting held for each variant as one
value, and no table setting is `per_variant` at 2.4.2, `print_options_with_variant` holding
none), else Orca's default (`catalog.setting_defaults`: the entry's `default`, else the kept
format 1 copy's); a setting a set leaves out with no default known raises `CatalogError`
and stops the start. They are answered by `POST /catalog/entries` for the sets a
configuration can use, and read by `plate_configuration._name_the_changed_settings`.

### Settings a plate configuration may replace

`overrides` holds settings under Orca's own names, each value a string as Orca writes it,
and every setting of the table may appear (`settings_table.validate_overrides`, step 3 of
the checks). Each value is checked against its entry before Orca runs:

- a value that is not a string is refused;
- a choice must be one of its `choices`' values (`"0"` or `"1"` for an on-and-off setting);
- a number must be of its `number_form`, written as Orca writes it, in the digits 0 to 9
  only (another script's digits are refused): `integer` `-?[0-9]+`, and within a C++ int;
  `decimal` `-?[0-9]+(\.[0-9]+)?`, no sign `+`, no space, no exponent, no `nan`, no `.5`;
  `percent` a decimal with `%`; `decimal_or_percent` either; at most 40 characters
  (`MAX_NUMBER_CHARS`); then
  within `min` and `max` where the entry has them, a percentage's figure in percent;
- a text, of a setting of the kind `text` that a later Orca may add (none at the pinned
  Orca), must be no longer than its `max_length`, hold no control character (`\x00` to
  `\x1f`, `\x7f`) and no lone surrogate (U+D800 to U+DFFF, which a JSON `\ud800` escape
  can carry and UTF-8 cannot write): "<label> (<page>, <group>) cannot hold a character
  that is not valid text." (tested on a table given one such setting,
  `tests/test_settings_table.py`'s `text_table`).

Every process profile's own value of every setting passes these checks. A setting the
table does not hold, or a value that does not fit, refuses the plate configuration with
`slice.bad_overrides` (HTTP 422, action `choose_profiles`), whose sentence names the
first problem and whose `detail` lists every one (at most 20, `DETAIL_PROBLEMS`, then how
many more); a value shown is cut to 120 characters (`SHOWN_CHARS`). The setting is named
by its label, page and group, "Wall loops (Strength, Walls) must be at most 1000, not
1001."; one the table does not hold by its name, in one sentence whatever the reason
(`settings_table.NOT_IN_TABLE_MESSAGE`, "The setting post_process cannot be changed
here."), since the reasons speak of the inside of the service; the reason goes to the
`detail`: "override 'post_process' is programmatic: it runs a program (...)", "override
'travel_speed_z' is not_offered: ...", "override 'nozzle_temperature' is a filament or
printer setting" (the names of the default set's filament and printer profiles),
"override 'wall_lops' is not in the table of settings". No label of a setting outside the
table is at hand, so its name is used. A name longer than 120
characters, or holding a character that does not print (a line break, `\x85`, ` `),
is shown as its quoted, escaped form. The remedy: "Change that
setting to a value it takes, or back to the profile's, and slice again."

The checks hold a value to the bounds Orca's definitions give and no further. Orca checks
some values against others only while it slices, so a value inside the table's bounds can
still fail there: with the pinned Orca, `layer_height` `"50"` ends as `slice.orca_failed`,
with Orca's own reason in the `detail`. Repeating Orca's checks of one setting against
another is not part of the table.

The wizard checks what a user types against the same entries, so the two checks are held to
one set of values: `contracts/examples/settings-at-bounds.json`, written from this
service's `settings/table.json` by `contracts/scripts/make_settings_bounds.py`, every
setting at its bounds and just past them with the contract's verdict on each
([Settings in phase 2](../contracts/plate-configuration.md#settings-in-phase-2)). Tests:
`tests/test_settings_at_bounds.py` (the file is what the script writes from the table the
service loads, and `validate_overrides` accepts exactly the values the file says are taken);
the wizard's suite holds its side to the same file. After `make settings-table`, run the
script again.

<a id="the-settings-of-one-part"></a>**The settings of one part**
([the contract](../contracts/plate-configuration.md#the-settings-of-one-part)). A part's `overrides` are
checked in step 3 after the plate's, for every part listed (`settings_table.validate_part_overrides`): as
the plate's, then against the entry's `for_one_part`, which the generator takes from `PrintConfig.hpp`
(the members of `PrintObjectConfig`, 122, and `PrintRegionConfig`, 144, at 2.4.2; 68 of the 334 settings are in
neither). Orca reads an object with one of the others and ignores it silently, seen with the real Orca.
`OverrideError.where` names the part, and the sentence is `PART_MESSAGE` before the plate's own sentence, or
`WHOLE_PLATE_MESSAGE`. `service.read_plate_configuration` then works out supports, raft lift and plate once
from the plate's overrides and once for each part with its own over them, and gives each part's plate to
`_checked_part` and to `plate.check_placement` (`parts[ref]["plate"]`): an instance's height is asked of its
own, a pair's spacing and words come from the larger (`plate.pair_plate`), and the pairs of each spacing are
measured apart, sharing one check's work bounds. Both estimates use the supports factor when any part used
has supports. `CheckedPart` keeps the part's `overrides`, `supports_on` and `raft_lift_mm`, which the failures'
explanations read (`plate_configuration.supports_of`, `raft_lift_of`, `_by_the_parts_own_supports`), and Orca's -51 names a part's
changed setting as "<label> for <part>". `plate_3mf.write_plate_3mf` writes them into
`Metadata/model_settings.config`, an `<object>` for each instance with its name and its part's settings; with
no part settings the 3MF has no such entry and is the same to the byte as before the field
(`tests/test_part_settings.py` holds its digest). The log's description counts them in
`part_override_count`; Sentry's attributes do not carry it. Tests: `tests/test_part_settings.py`, the four
`part-` [shared plates](#shared-plates-for-the-placement-checks), and with the real Orca
`tests_orca/test_part_settings.py` (infill, supports and a raft on one of two parts).

Only the process profile's values are replaced
(`print_config.write_process_with_overrides`): each value is written as it was sent, and a
`per_variant` setting's one value once for each variant of the profile's
`print_extruder_variant` (once when it lists none). No setting of the pinned Orca is
`per_variant`. Supports are on when `overrides` sets `enable_support` to `"1"`, or does not
set it and the process profile's own value is `"1"`: that question decides
`SPACING_SUPPORTS_MM` and the supports factor of both estimates. `raft_layers`, read in the same
way, decides the rest of the placement rules ([Rafts](#rafts)). Other settings that make an
instance need more room (a wide brim, a raft widened by its expansion settings, printing one
object at a time) are not known
to the placement check, and Orca refuses such a plate with `slice.orca_too_close`. The four
quick changes of the wizard's Settings step are ordinary settings (`sparse_infill_density`,
`wall_loops`, `enable_support` with `support_type` `tree(auto)`, and for Bed adhesion `brim_type`
or `raft_layers` with the values a raft needs).

**Found with the real Orca.** Bambu Lab's process profiles hold some speeds as a list of
two values, one for each extruder variant (the 0.30 mm Standard profile for the 0.6 mm
nozzle has `outer_wall_speed` `["120", "500"]`), but Orca 2.4.2 keeps those settings once
(`coFloat`) and reads the first value of the list, the standard nozzle's: sliced on the
default printer, whose nozzle is the High Flow one, that profile prints its outer wall at
120 mm/s, not 500. The process values give 120, what Orca slices with. Five of the H2S's 16
sets hold such lists with different values (the five "Standard" sets of 0.16, 0.20, 0.24,
0.30 and 0.40 mm), and eight of the P2S's; the catalog marks each such set
`standard_speeds_on_high_flow`. The upstream check slices two profiles
and finds every one of the 334 process values worked out at the start
(`test_orca_slices_with_the_tables_values_and_the_overrides`), and nine overrides of every
kind, in the settings Orca writes into the sliced file (`Metadata/project_settings.config`).

**Tests.** `tests/test_make_settings_table.py` runs the generator on
`tests/fixtures/orca_source/` (short files written by hand in the form of Orca's, with a
classification): every reader, every kind and form, the order, the defaults, and each
refusal named; `tests/test_make_settings_table_filament.py` the filament settings, their
classification, bounds, `nil` and each refusal. `tests/test_fetch_orca_source.py` fetches a made-up
archive: verified, idempotent, a stamp with another checksum fetched again, cached, a wrong
checksum, a missing file or a failed move keeping nothing new, no member outside its folder
written. `tests/test_settings_table.py` holds the checked-in
table to its contract (each entry's fields for its kind, the values worked out for every set
of the catalog (288) with every setting, each set's own value accepted, nothing
programmatic and no filament or printer setting among `settings`, the contract's
example of the same shape) and produces every acceptance and refusal, with `per_variant`
on a table that says a setting is; `tests/test_settings_table_formats.py` holds format 1 equal
to the kept copy and format 2 to its contract. `tests/test_web.py` (`TestSettingsTable`: whole, gzip
or not by `Accept-Encoding`, no user key needed, what it answers is what is accepted),
`tests/test_plate_configuration.py` (one setting of each kind and form reaching the
process file Orca is given), `tests/test_service.py` (supports through the overrides and
through the process profile), `tests/test_errors.py` (`slice.bad_overrides`, the table
unreadable, a wide brim 5 mm apart ending `slice.orca_too_close` with the fake Orca), and
`tests/test_contracts.py` (the contract's settings example accepted). In the upstream check,
`tests_orca/test_settings_table.py`: the source is the pinned version's;
`test_every_setting_of_the_pinned_orca_is_classified` fails naming each process setting
classified nowhere; `test_the_checked_in_table_is_what_the_generator_makes` fails when the
table differs from what the generator makes; and Orca slices with the table's values and
the overrides as above.

## Filament settings and the one check

Built in stage 1 ([Accept settings](README.md#accept-settings),
[Check an Onshape group's profiles](README.md#check-an-onshape-groups-profiles);
[the plate configuration's flow and filament changes](../contracts/plate-configuration.md#the-nozzles-flow-and-the-filaments-changes),
[the HTTP interface's wider catalog and profiles](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles);
[the profiles design's details](../docs/specs/2026-12-15-group-profiles-design-details.md)).
`profile_check.py` holds the one check, `filament_build.py` the slice job's own filament
profile, and `catalog_routes.py` and `profile_routes.py` the four routes, each registered by
`web.create_app` after its own routes (`register(app, log)`), each answering for the whole
slice service without the user key, as `GET /settings-table` does.

### A plate's filament changes

A plate configuration's `filament_overrides` (`{name: value}`, each a text, the values
resolved for the plate's nozzle by the page) are checked by
`profile_check.plate_filament_overrides` in step 3, after the `overrides`, and refused at
their first problem with `slice.bad_filament_overrides` (HTTP 422, action
`choose_profiles`; [the contract's example](../contracts/examples/slice-http/bad-filament-overrides.json)),
every problem in the detail (at most `settings_table.DETAIL_PROBLEMS`, 20, then how many
more). The checks (`filament_problems`):

- a name of the table's `filament_settings`, or, outside them, a name with the exact value a
  profile of the built-in default holds for it (`default_profile_values.json`, the slice
  service's own copy of the built-in default's values for the 14 names outside
  `filament_settings`, G-Flex PETG's, held equal to
  [the built-in default's example](../contracts/examples/configuration-default-2.json) by
  `tests/test_default_profile_values.py`), so no typed text reaches Orca; any other name
  "The filament setting <name> cannot be changed here.";
- each value fits its entry: a text ("<setting> must be given as text, not <value>."), a
  choice of its values, a number of its form within its least and greatest values ("must be
  at least", "must be at most", "must be more than" for `min_exclusive`), `nil` only with
  `nil_allowed` ("<setting> needs a value of its own here."), the setting named by its
  `full_label` where it has one;
- a plate never gives one value for each flow ("<setting> takes one value for every nozzle,
  not one for each kind of nozzle.").

`service.read_plate_configuration` keeps the checked changes on the `PlateConfiguration`
(`filament_overrides`). `plate_configuration.run_plate_configuration` then writes the slice
job's own filament profile into its scratch folder beside its process file
(`filament_build.profiles_with_filament`, `write_filament`: `FILAMENT_FILE`, `filament.json`,
a name of the module's own, written by a JSON writer), the catalog's filament profile with
each change written over it: a `per_variant` setting's value repeated for the profile's
variants, so Orca slices the one value on every nozzle; any other in the profile's own form,
a list of one where the profile holds a list or nothing, a text where it holds a text
(`filament_id`, `SCALAR_NAMES`). Every other field, `name`, `filament_settings_id`,
`compatible_printers` and `inherits` among them, stays the profile's, so the sliced file
names the catalog's filament profile. With no changes Orca is given a copy of the catalog's
file in the same place, as it is given every profile (see
[Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)). The
summary's plate needs are read from the file Orca was given ([Profiles](#profiles)). Tests:
`tests/test_filament_overrides_slice.py` (through the HTTP interface with the fake Orca:
G-Flex PETG's changes as the page sends them give the summary `filament_id` `PMPE20` over
Generic PETG; a change past the table refuses the plate configuration; the file Orca is
given, with and without changes), `tests/test_filament_build.py`,
`tests/test_filament_hostile.py`, `tests/test_filament_settings.py`; with the real Orca,
`tests_orca/test_filament_changes.py::test_filament_changes_reach_the_sliced_file`
(`nozzle_temperature` 240 after the first layer, the part fan at most 128 of 255 for
`fan_max_speed` 50; the G-code's settings block holds the values of the variant sliced for
only).

### The one check of profiles' changes

[`POST /profiles/check`](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)
(`profile_routes.check_profiles`, `profile_check.check_profiles`;
[the request](../contracts/examples/slice-http/profiles-check-request.json),
[the answer](../contracts/examples/slice-http/profiles-check.json)): a body of `printers`
(each `{printer, nozzle_flow}`; empty at a save) and `profiles` (each `path`, `alias`,
`overrides`, `filament_overrides`). A body over `MAX_CHECK_BYTES` (524,288 bytes, 512 kB,
*proposed* figure of the contract) is `413 slice.bad_request` ("The profiles the slicer was
asked to check are too large to read."), refused from its Content-Length before it is read
or once read past the limit; one that is not JSON or not of that form
(`profile_check.body_problem`) is `400 slice.bad_request` ("The slicer could not read the
profiles it was asked to check."). Otherwise `200 {"problems": [...]}`, at most
`MAX_PROBLEMS` (50, *proposed*), each `path`, `printer`, `nozzle_flow`, `setting`, `value`,
`limit` and `report` (an error report whose `where.stage` is `checking`, as every slice
service report carries; `printer` and `nozzle_flow` null when it holds whatever the printer).
For each profile, whatever the printer:

- its `overrides` as a plate's (`validate_overrides`, `slice.bad_overrides`, a value past the
  table's bound with that bound as `limit`), and none that follows the nozzle ("A profile
  cannot change <setting>, which follows the nozzle.", `slice.bad_overrides`);
- its `filament_overrides` as a plate's but that a `per_variant` setting may take
  `{"standard": …, "high_flow": …}` or either alone ("<setting> must be given for the
  standard nozzle, the High Flow nozzle or both."; a plain setting given so is refused), and
  must take it so when `printers` is empty (a save's check of the profile as stored): a plain
  string for a `per_variant` setting is refused there with the same sentence
  (`filament_problems(..., flow_known=False)`), and read as the named nozzle's flow when the
  Settings step names a printer type and nozzle;
- its `alias` held by the catalog, else "PenguinSlicer no longer has the filament <alias>."
  (`slice.profiles_not_offered`).

Then for each printer type and nozzle: one the catalog lacks is "The printer <name> is not
one the slicer knows." (`slice.unknown_printer`); one the profile's catalog filament does not
fit (`catalog_filament`) is passed over there, not refused; otherwise each override is held
to the printer profile's limits (`PRINTER_LIMITS`, the key's first value):
`machine_max_acceleration_extruding` over `default_acceleration` and the seven extrusion
accelerations (`outer_wall_acceleration`, `inner_wall_acceleration`,
`top_surface_acceleration`, `initial_layer_acceleration`, `bridge_acceleration`,
`sparse_infill_acceleration`, `internal_solid_infill_acceleration`), and `max_layer_height`
over `layer_height`: `slice.setting_past_printer_limit`, "<setting> must be at most <limit>
on a <model> with a <d> mm nozzle, not <value>." ("Layer height must be at most 0.14 on a
Bambu Lab H2S with a 0.2 mm nozzle, not 0.2."), remedy "Change that setting, or choose
another printer.". A value written as a percentage is not compared. Why these two and no
more (with the real Orca on Thu 2026-12-17, `tests_orca/test_filament_changes.py`): an
acceleration of 30000 on the H2S (limit 20000) is written into the G-code unchanged
(`M204 S30000`); a 0.2 mm layer on the 0.2 mm nozzle (limit 0.14) is refused (-51, "Too
small line width"), while a 0.36 mm layer on the 0.4 mm nozzle (limit 0.28) slices without a
word; speeds of 1500 mm/s never reach the G-code (the volumetric limit slows them first), so
no speed limit is held, and no bed temperature limit, since none has a source; travel
accelerations are not held. Also seen: `filament_diameter` below 1 is refused by Orca's own
`validate` (0.01 and 0.99), and `filament_max_volumetric_speed` 0.01 slices.

A 200 writes the line `profiles_check` (`bytes`, `profiles`, the first ten `printers`, the
count of `problems`, their `codes`, and the first one's `error_code` and `error_detail`;
never a value a caller sent beyond that detail); a refusal writes the HTTP interface's
`slice_http_refused`. `profiles_check` and `filament_values` are rows of `sentry.ROUTES`
that send nothing. Tests: `tests/test_profile_check.py` (every problem, at a save and for one
printer type and nozzle, the limits, a percentage not held, an alias that does not fit
passed over, a lost catalog filament, an unknown printer type or flow, at most fifty, each
form refused, the contract's examples), `tests/test_default_profiles_meet_the_check.py`
(every built-in default profile on each of the 107 printer types and nozzles its catalog
filament fits, no problem; an acceleration of 30000 planted gives 50 problems).

**The H2S's 0.8 mm nozzle, an open finding.** With the real Orca on Thu 2026-12-17
(`tests_orca/test_filament_changes.py::test_each_built_in_default_profile_on_the_02_and_08_nozzles`,
the three sets of Orca print settings there taken by layer height, not the table of layers),
every built-in default profile slices on the H2S's 0.2 mm nozzle and is refused on its
0.8 mm nozzle: each turns supports on (`enable_support` `"1"`), and Orca refuses with -51,
"Organic support tree tip diameter must not be smaller than support material extrusion
width."; the same Orca print settings slice with supports off. No key of the printer profile
bounds it, so `PRINTER_LIMITS` cannot hold it. No page chooses that nozzle in stage 1. Once
one can (stage 2), such a slice ends as `slice.bad_overrides` through Orca's -51
(`slicer.ORCA_RETURN_CODES`), and `plate_configuration._name_the_changed_settings` adds to
`slicer.SETTINGS_REFUSED_MESSAGE`, "The slicer cannot use these print settings together on
this printer.", the sentence `SETTINGS_CHANGED_MESSAGE` naming by label the overrides whose
values differ from the set's process values: for PLA · Standard, whose one override is
`enable_support`, "This plate changes Enable support from the profile.", remedy
`SETTING_BACK_REMEDY`, "Put that setting back to the profile's value, and slice again."; for
the others up to `CHANGED_SETTINGS_NAMED` (5) labels and "and N more", remedy
`SETTINGS_BACK_REMEDY`, "Put one of those settings back to the profile's value, and slice
again."; action `choose_profiles`; Orca's reason in the detail and the log's `orca_reason`.
The built-in default's profiles need supports that hold on that nozzle, or the built-in
default must say which nozzles each profile is for
([the plan's Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work),
"Profiles for the real printer").

### One catalog filament's values

[`GET /filament-values?alias=&printer=&nozzle_flow=`](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)
(`profile_routes.filament_values`, `profile_check.filament_values`;
[its example](../contracts/examples/slice-http/filament-values.json)): the filament profile
of the catalog filament `alias` that fits the printer type and nozzle exactly
(`profile_check.catalog_filament`: by `Catalog.fits`, the first by name, assembled as a
dict), its `variants` (`filament_extruder_variant`) and its value of every filament setting
(a list in the order of `variants` for a `per_variant` setting; the table's `default` where
the profile holds none) and of the two range settings
(`RANGE_SETTINGS`, `nozzle_temperature_range_low` and `_high`, which the page's note on a
typed temperature reads; left out where the profile holds none, which no catalog filament
profile of the current catalog does). A missing field or a `nozzle_flow` that is neither word
is `400 slice.bad_request` ("The slicer was not told which filament and printer to give the
values of."); an alias the catalog lacks, or one with no filament profile for that printer
type and nozzle, is `404 slice.unknown_filament` ("PenguinSlicer does not have the filament
<alias> for this printer.", remedy "Choose a filament from the list.";
[the contract's example](../contracts/examples/slice-http/unknown-filament.json)). A 200
writes `filament_values` (`alias`, `printer`, `nozzle_flow`, `filament_profile`). Tests:
`tests/test_filament_values.py`.

### The catalog's routes

[`POST /catalog/entries`](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)
(`catalog_routes.entries`, `catalog.entries_answer`;
[the request](../contracts/examples/slice-http/catalog-entries-request.json),
[the answer](../contracts/examples/slice-http/catalog-entries.json)): a body of `printers`
(each `{printer, nozzle_flow}`, at most the catalog's count of printer types and nozzles, 107,
read from it), `filaments` (at most `MAX_ENTRIES_FILAMENTS`, 100) and optionally
`process_names` (at most `MAX_ENTRIES_PROCESS_NAMES`, 100), each name at most
`MAX_ENTRIES_NAME_CHARS`, 120 characters. A body that is not that, with another field, or
with a `nozzle_flow` that is neither word (a closed vocabulary, not a lost name), is
`400 slice.bad_request` ("The catalog's entries could not be read from this request: …").
The answer: `format` 1, `orca_version`; `filaments` in the order asked, each with `alias`,
`vendor`, `material`, `offered` (false for an entry of `not_offered`: G-Flex PETG's own
catalog filament, held for pages of before) and `profiles` sorted by name, each `name` and
`fits`; `layers`, keyed by printer profile, the row of the table of layers of each printer
type and nozzle held; `processes`, every set those rows name, sorted, each `name`,
`layer_height`, `fits` and `standard_speeds_on_high_flow`; `named_processes`, the same for
each of `process_names` the catalog holds (asked by the front server's conversion of a format 1
configuration and by the page's import of presets);
`process_values` for both; and `lost`, the `printers`, `filaments` and `processes` asked that
the catalog does not hold. A name asked twice is answered once.

[`GET /catalog/offered`](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)
(`catalog.offered_answer`, [its example](../contracts/examples/slice-http/catalog-offered.json)):
every offered catalog filament, sorted by alias, each `alias`, `vendor`, `material` and
`profiles` (sorted by name, each `fits` as the printer profiles it fits at any flow and, only
when any, `no_high_flow_form`, the printer profiles whose High Flow form it lacks), made once
per process at the start, compact and gzipped (277,945 bytes, 10,165 gzipped).

Each route writes the HTTP interface's lines of a refusal or a failure as `web.create_app`'s
routes do. Tests: `tests/test_catalog_routes.py` (each answer in its example's shape, the lost
names, the rows and their values, a name asked twice, the bounds and each shape refused,
G-Flex PETG's own catalog filament held but in no list a user adds from, compressed when
accepted, the answers made once), `tests/test_stage_1_seams.py` (the route modules).

## Sample part

`src/penguin_slice/sample_part.stl`, an L bracket 40 x 30 x 12 mm (binary STL, 20
triangles), written by `scripts/make_sample_part.py`; the fast suite checks that the two
agree byte for byte. `slicer.slice_stl` slices it alone with the default set and
`--arrange 1` (the upstream check uses it).

## Shared plates for the placement checks

([Shared plates for the two placement checks](README.md#shared-plates-for-the-two-placement-checks);
[the wizard's placement rules](../wizard/README.md#the-placement-rules-and-what-each-problem-says).)
The set's folder, file form, plates, parts and agreement are fixed in
[Shared plates for the placement checks](../contracts/plate-configuration.md#shared-plates-for-the-placement-checks).
`contracts/examples/placement/` holds 31 plates, one JSON file each with `description`,
`plate_configuration` and `expected`. The 23 written by this component's script:

| Rule | Passes | Fails |
|---|---|---|
| The 3 mm margin | `margin-pass.json` (3.01 mm inside the left edge) | `margin-fail.json` (2.99 mm) |
| The area a printer keeps clear | `keep-clear-pass.json` (on a P1S, a spacer 3.01 mm diagonally out from the inner corner of the area, which a check of bounding boxes would refuse) | `keep-clear-fail.json` (2.99 mm) |
| The printable height | `height-pass.json` (`post-340.stl` standing, exactly 340 mm); `height-laid-down-pass.json` (`post-341.stl` on its side, `orientation` `+x`, `angle` 30) | `height-fail.json` (`post-341.stl` standing) |
| The printable height on a raft | `height-raft-pass.json` (`post-338.stl` standing, 338.5 mm, the raft lift 1.50 mm) | `height-raft-fail.json` (the raft lift 1.51 mm) |
| 5 mm apart, supports off | `spacing-pass.json` (5.01 mm) | `spacing-fail.json` (4.99 mm) |
| 8 mm apart, supports off and a raft | `spacing-raft-pass.json` (8.01 mm) | `spacing-raft-fail.json` (7.99 mm) |
| 12 mm apart, supports on | `spacing-supports-pass.json` (12.01 mm) | `spacing-supports-fail.json` (11.99 mm) |
| A turned instance | `angle-pass.json` (a bracket at `angle` 37, 5.01 mm from one at 0) | `angle-fail.json` (4.99 mm) |
| A rotation | `rotation-pass.json` (the bracket laid by `rotation` on its hull face across the L's open corner, at `angle` 15, 5.01 mm from a spacer) | `rotation-fail.json` (4.99 mm) |
| One part's supports | `part-supports-pass.json` (a bracket with none 12.01 mm from a spacer with them) | `part-supports-fail.json` (11.99 mm) |
| One part's raft | `part-raft-pass.json` (`post-340.stl` with no raft 8.01 mm from a spacer on one; the post is not too tall) | `part-raft-fail.json` (7.99 mm) |

The other 8 try shadows ([Shadows](#shadows)) and are written by
`contracts/scripts/make_nesting_plates.py`, with three parts of their own, `corner.stl`,
`ring.stl` and `ledge.stl`:

| Rule | Passes | Fails |
|---|---|---|
| Nested, supports off | `nested-pass.json` (two corners, the second moved diagonally into the first's hollow, footprints overlapping, shadows 5.01 mm apart) | `nested-fail.json` (4.99 mm) |
| Nested, supports on | `nested-supports-pass.json` (12.01 mm) | `nested-supports-fail.json` (11.99 mm) |
| In a ring's hole | `ring-pass.json` (a spacer 5.01 mm from the hole's nearest side) | `ring-fail.json` (4.99 mm) |
| An overhang | `overhang-pass.json` (two ledges whose shelves face each other, shadows 5.01 mm apart, first layers 45.01 mm) | `overhang-fail.json` (shadows 4.99 mm, first layers 44.99 mm) |

Every plate is a whole phase 2 plate configuration over the default set (no `printer`,
`filament` or `process`; the two `keep-clear` plates alone name all three, and `nozzle_flow`,
for a P1S), with `plate_id` and `submission_id` made by `uuid.uuid5` from the
file's name so that they never change, and `overrides` holding only `enable_support`
(`"0"` or `"1"`), so that whether supports are on never depends on the process profile, and on
the raft plates the raft's values, for the same reason; the spacer of the `part-` plates alone has
`overrides` of its own. Its
parts are named by the SHA-256 hashes of `contracts/examples/parts/bracket.stl`,
`spacer.stl` (a 40 x 30 x 10 mm box), `post-338.stl`, `post-340.stl` and `post-341.stl`, all in `"mm"`; the
posts' parts are named `Post-338`, `Post-340` and `Post-341`, so the too-tall instance is
`Post-341 #1`, or `Post-338 #1` on its raft.

`scripts/make_placement_parts.py` writes the three posts (boxes 10 x 10 mm and 338.5, 340 and
341 mm tall on the origin, 12 triangles each) and every plate. It computes each position with
geometry of its own from the contract's Coordinates and rotation matrix (its own convex hull,
polygon distance and a bisection along x, positions kept to 6 decimals, so each distance is
within 1e-6 mm of the figure plus or minus 0.01 mm), never with `plate.py`, so the placement
check is tested against an independent computation. It also asserts that every distance a
plate does not try is more than 1 mm clear of its rule. The rotation plates' `rotation` is
`LAID_BRACKET_TURNED`: the contract example's `LAID_BRACKET` followed by 30 degrees about the
vertical, at `angle` 15. `LAID_BRACKET` alone is a quarter turn about a horizontal axis, and
on the bracket it and its inverse give the same footprint, so plates made with it would pass
a check that turns by the transposed matrix; under `LAID_BRACKET_TURNED` the turned
bracket's bounding box is 50.59 x 15.19 mm, and under its inverse 41.48 x 33.20 mm. After a
change to a rule or a figure:

```
uv run --project slice python slice/scripts/make_placement_parts.py
```

and change both components' tests in the same commit
([the contracts' rules](../contracts/README.md#rules)).

`tests/test_placement_plates.py` holds the set to the two scripts' output byte for byte
(the plates, the posts and the three parts of the nested plates; the contract's script is
loaded from its file, standard library only), runs the contract's script's own check of
every plate on shadows (`check_every_plate`, what its `--check` prints), holds each plate's
`expected` to the contract's table, each file to the
contract's form (the phase 2 fields only, with the types the contract fixes: each part's
`sha256` naming a file of `contracts/examples/parts/`, a `rotation` of 4 numbers and length 1
or one of the six orientations, `angle` an integer from 0 to 359, `x` and `y` finite numbers),
and runs every plate through the slice service's front door: it uploads every part of
`contracts/examples/parts/` with `POST /parts` and submits the plate with `POST /slices`,
comparing the error report's `code`, `instance` and `other_instance` with `expected`; an
instance with a `rotation` goes through the code's own placement of a rotation, and the
code's `plate.quaternion_matrix` is held to the test's own copy of the contract's matrix.
Each plate is sent as it is, its `enable_support` under Orca's own name. It also
measures that each plate's deciding distance is its figure plus or minus 0.01 mm: the
margin from the footprints the code makes, a spacing from the shadows the code makes
(`service._shadows` over the whole plate: 0 when one holds the other's anchor, else the
outlines' distance). The footprints keep their centres to 0.001 mm (`mesh._footprint`), so
the slice service's own distances are within about 0.0007 mm of the scripts'; the 0.01 mm
step covers that. That the nested and ring plates that pass meet as footprints, and that
the failing overhang plate's first layers (`mesh.first_layer_section` 0.1 mm up) are
44.99 mm apart, are tested too, so each tries what it says. It runs the two rotation plates
again with the rotation's inverse (the conjugate quaternion), and again with the angle
applied before the rotation, and requires a different answer on at least one of them each
time. With the check's tolerance
`plate.EPS_MM` made 0.02 mm, the failing plates of the spacings and the margin fail
their test; made -0.02 mm, the passing ones do. Beside the plates the folder holds one
folder, `offered-faces/`, the wizard's (below), and nothing else.

The real-Orca suite slices the four nested plates that pass, and two real Elevator Block
Tops nested like bricks (`trials/nesting/measure_nesting.py`'s `plate_real_brick`) 12.01 mm
apart with supports on, and refuses them 11.99 mm apart before Orca runs
(`tests_orca/test_nested_plates.py`). Every one slices; Orca adds "Corner #2 is too close to
others, and collisions may be caused." to the nested corners and "Spacer #1 is too close to
others, ..." to the ring, and "has floating cantilever" for both ledges, which are true.

### The faces the wizard offers

`contracts/examples/placement/offered-faces/real-parts.json` is written by the wizard
(`make -C wizard offered-faces`, [its details](../wizard/README-details.md#the-faces-offered-against-the-real-orca)):
the eight real parts of `contracts/examples/parts/real/`, named as a plate configuration names
a part, and one pose for each face the wizard offers to lay each on, its instance exactly as a
phase 2 plate configuration carries it (`orientation` or `rotation`, `angle` 0, at the plate's
middle), with the patch it lays on, its rank by area and by auto-orient's cost. Two suites
read it:

- `tests/test_offered_faces.py`, in the fast suite: no pose is one on which an instance rests
  on no face of its own, by `resting_on_no_face`'s two conditions with the default process's
  first layer (`plate_configuration.REST_AREA_MM2`, `FIRST_LAYER_MM`, `FIRST_LINE_MM`). The
  wizard applies the same rule with the same figures, finding the section's inside by the
  same even-odd rule, so this checks that the two agree on the real parts; where they can
  still differ is listed in the row for `slice.rests_on_an_edge` of
  [the error report's contract](../contracts/error-report.md).
- `tests_orca/test_offered_faces.py`, in the upstream check: every pose is sliced through the
  HTTP interface as a plate of that one instance over the default set with supports off, and
  every one must slice. All 56 poses are sliced, in about 75 s on an aarch64 Linux machine
  with 8 CPUs; no sample is needed. Run alone, under whatever lock keeps one real Orca at a
  time on the machine, with
  `slice/.venv/bin/python -m pytest -s -p no:randomly slice/tests_orca/test_offered_faces.py`.

Measured with the pinned Orca 2.4.2 before the wizard had the rule: of the 60 poses it then
offered, 59 sliced and one was refused (`slice.rests_on_an_edge`, Elevator Block Bottom Inner
on a hull face of 2,999 mm² across a pocket, normal (0, -0.87, -0.49)). Twenty-one of the 60
were hull faces of the three blocks with no face of the part on the plate at all, the blocks
resting on the rims of their pockets (and four more the pulley's bounding-box patches, on its
rim); 17 of the 21 are millimetres across half a layer up and slice. Four meet both of the
slice service's conditions: the refused one, and three that Orca slices though its first
layer there is under a line across (the slanting hull faces of normal (0, 0.71, 0.71) of the
three blocks, 606 mm², shrunk by 0.2 mm leaving 0.47 mm² and by 0.31 mm nothing). The wizard
now offers none of the four.

## Checks on every part

Every part is read and examined when it is uploaded, by itself, in its units
(`service.check_part`: `mesh.read_binary_stl` and `mesh.analyse`), and what the checks
found is kept with it in the part store. A finding that makes a slice impossible or
pointless refuses the upload with an error report about "this part"; a finding Orca copes
with only warns, and the warning travels in the part's record, then, naming the part, in the
HTTP interface's answer to a submission that names it and in the sliced file's summary
(`part_warnings`). When a plate configuration names the part, only the fit is tested again,
against the plate's own printer.

| Finding | Refuse or warn | Code |
|---|---|---|
| The file is empty, too short, not an STL (an image such as a PNG or JPEG, a PDF, a zip or 3MF, a gzip, UTF-16 text, text of any length such as an HTML or JSON error page, or any file whose header gives a triangle count larger than any part the service takes), cut off, padded, has 0 triangles, or a coordinate that is not a finite number | Refuse | `slice.part_unreadable` |
| An ASCII STL, in any case and with or without a byte-order mark | Refuse | `slice.part_not_binary` |
| Over `MAX_PART_TRIANGLES` or `MAX_PART_BYTES` | Refuse | `slice.part_too_detailed` |
| 0.1 mm or less in every direction, or in one (flat) | Refuse | `slice.part_too_small` |
| Every triangle a line or a point; or no triangle shares an edge with another; or a closed surface in one plane or enclosing no volume (faces laid on top of each other) | Refuse | `slice.part_no_volume` |
| Fits the largest printer of the profile catalog in no orientation at any angle (on arrival), or the plate's own printer (when a plate configuration names it) | Refuse | `slice.part_too_large` |
| Open edges (holes, slivers, a thin open lattice): "has holes in its surface"; or, with no open edge, edges shared by more than two faces (faces doubled, a part laid over its mirror image): "has faces laid on top of each other" | Warn | `slice.part_not_watertight` |
| Closed, with its faces wound inwards | Warn | `slice.part_inside_out` |
| Every side under 5 mm (an inch file read as millimetres?) | Warn | `slice.part_maybe_inches` |

Why these: the pinned Orca slices an open box, an inside-out box, two shells, a
self-intersecting pair of boxes and a 2 x 1 x 0.5 mm block (the real-Orca suite proves
it), so refusing them would refuse good prints; a part with holes is the one that later
fails with empty layers, so its warning names it before the slice. Self-intersection is
not looked for. The fit test is a necessary condition (least width against the plate's
short side, diameter against its diagonal, height), so a part it refuses truly fits
nowhere; a long part that fits only turned towards the diagonal passes and the placement
decides. `service._min_width` finds both the least width and the diameter of each
orientation's footprint by rotating calipers, in time and memory that grow with the hull's
corners, not their pairs: a cylinder of 19,660 sides is checked in 0.04 s, where every pair
of corners would hold gigabytes (`tests/test_service.py`
`test_min_width_agrees_with_every_pair_measured`,
`test_min_width_of_a_part_of_many_sides_keeps_its_memory`).

## Plate limits

The limits that refuse a plate configuration before slicing are the instances
(`MAX_INSTANCES`, 150), the different parts they use (`MAX_PARTS`, 25), the triangles and
bytes of one part (`MAX_PART_BYTES`, 7,864,320 bytes, 7.5 MB of 1,048,576 bytes;
`MAX_PART_TRIANGLES`, 157,284, the most a binary STL holds within it: 84 + 50 x 157,284 =
7,864,284 bytes), and each part's size against the plate and the printer. Memory refuses
nothing before slicing, and neither do the triangles of the whole plate: the memory
watchdog, not the instance count, is what protects the machine. The owner set the two part
limits on Wed 2026-12-02 (the feedback on the phase 2 review, item 20) and ruled that the
measurements below, made with parts of 150,000 triangles, stand without being run again;
they keep naming that figure. Tests:
`tests/test_limits.py`
`test_the_part_limits_are_7_5_mb_and_the_most_triangles_a_binary_stl_holds_within_it`;
`tests/test_bad_stls.py` reads a dense part of exactly `MAX_PART_TRIANGLES` and refuses one
of one more; `tests/test_web.py` reads an upload of exactly `MAX_PART_BYTES` and refuses one
of one byte more before reading it.

**Sizes a user reads.** Every size of a file in a sentence a user reads is written by
`limits.size_words`, [the contracts' rule](../contracts/README.md#sizes-a-user-reads): bytes
under 1,024, then kB of 1,024 bytes and MB of 1,048,576 bytes in tenths rounded up, the
decimal only when it is not 0. The slice service states two sizes, both limits: "7.5 MB"
(`limits.TOO_DETAILED_BYTES_MESSAGE`) and "50 MB" (`limits.OUTPUT_TOO_LARGE_MESSAGE`); a
detail, for the log only, keeps its figures in bytes. Tests: `tests/test_limits.py`
`TestSizeWords`, at every boundary the contract names.

**A sliced file is at most 50 MB.** Built in phase 2
([Reading what Orca says](README.md#reading-what-orca-says), [The limits](README.md#the-limits)).
After the two guards of a good slice (every instance in the sliced file's list of objects,
every entry passing its checksum), `plate_configuration._check_size` fails a sliced file
larger than `limits.MAX_SLICED_FILE_BYTES` (50 MB, 52,428,800 bytes) with
`slice.output_too_large` (stage `saving`, retryable false, no action): the slice service's
own sentence ("The sliced file of this plate is larger than the 50 MB a sliced file may
be.", the limit written by `limits.size_words`, as the wizard writes every file size, so
that it agrees with the size Download reads for a file at the limit), the remedy
"Remove some instances, print them later, and slice again." (on a plate
of one instance, "Split the part in CAD into smaller pieces, or simplify it, and slice
again.", since removing instances cannot help), and the file's size
and the limit in the detail. The file is removed with the scratch folder. The front server
refuses a larger one too, as `front.sliced_file_too_large`. The largest measured is 14.1 MB
(twelve Elevator Block Bottom Inner with supports on, below). Tests: `tests/test_service.py`
lowers the limit to the fake Orca's own file, which is delivered at the limit and refused
one byte over; `tests/test_errors.py` produces the code.

**The instances.** A user may print as many as 100 small spacers in a 10 by 10 grid. The
reference plate is that: 100 instances of one hex shaft spacer (for a 3/8 inch hex shaft,
1/8 inch thick, round outside and 5/8 inch across; 216 triangles, `helpers.spacer_stl`),
22 mm apart, measured with the pinned Orca and the default set, one slice at a time, on an
aarch64 Linux machine with 4 CPUs (peak: the watchdog's reading of Orca's processes; on
these plates the kernel's `ru_maxrss` of Orca read the same):

| Spacers | Slices | Peak (MB) | Orca's time (s) | Sliced file (MB) | Layers |
|---|---|---|---|---|---|
| 100 (10 x 10) | 6 | 488 to 513 | 6.2 to 7.1 | 1.81 to 1.82 | 13 |
| 150 (13 x 12) | 2 | 643 to 649 | 9.4 | 2.72 | 13 |
| 196 (14 x 14) | 2 | 815 to 829 | 12.5 to 12.6 | 3.55 | 13 |

`MAX_INSTANCES` is 150: it was set when the ceiling was 900 MB, which the plate a user
needs (100) peaked near half of, 150 left more than a quarter of free, and 196 came within
8 % of. Under the 2,000 MB ceiling (see "The Popcorn Penguins' real parts" below) 150
spacers use a third of it. Instances of larger parts reach the ceiling sooner: the Popcorn
Penguins' pulley (19 mm,
4,608 triangles) costs about 20 MB an instance, so 50 pulleys peak at 1,074 MB and 150
passed 2,500 MB and were stopped there; the watchdog stops such a slice with
`slice.out_of_memory` and its remedy asks for fewer instances. The instance limit is still
right as it is: no real plate came near it, and it bounds the placement check and the
plate write, not memory, which the watchdog guards. The limits derived from the
instance count were checked with it: what one plate makes the slice service hold is
bounded by the different parts it uses, not by the instances, since instances of one part
share one uploaded part. `MAX_PARTS` (25) is that bound; it is not a measured limit. There is no limit on the triangles
of the whole plate. One was tried (3,750,000) and removed: it rested on no measurement and
never decided anything measured. 100 instances of a 16 mm knob of 19,836 triangles (1.98
million, about half that limit) passed every check, sliced for 27.9 s and were stopped by
the watchdog at 922 MB with `slice.out_of_memory`. No measurement shows a value that would
refuse such a plate before the watchdog stops it and never refuse a plate that slices (25
hubs of 20,000 triangles, 0.5 million, slice at 842 MB), so the watchdog decides. The
placement check compares every pair whose footprints come within the spacing (11,175 for
150 instances on one spot; its time is under "The cost of the spacing rule" below) and its
refusal's detail lists at most 20 of the problems; the
time limit (`PLATE_SLICE_TIMEOUT_S`, 240 s) is about twenty-five times what 150 spacers
take (9.4 s).

**The Popcorn Penguins' real parts.** These are the project's first measurements of real
parts: the eight parts of the robot of the Popcorn Penguins (FRC Team 6238) in
`tests/fixtures/frc-parts/` (printed and in use; 2,908 to 39,054 triangles, all
watertight, one shell each), on the plates of `tests/frc_parts.py`, each instance in the
orientation the Popcorn Penguins print it in. Measured with the pinned Orca 2.4.2
and the default set (H2S, 0.6 mm nozzle, PETG), supports off unless the table says on, one
slice at a time through `service.slice_plate_configuration`, on an aarch64 Linux machine
with 4 CPUs (peak: the watchdog's reading of Orca's processes, in MB of 1,024 kB as the
kernel counts and as the ceiling is set; time: Orca's own run; sliced file in millions of
bytes). The parts alone: three slices each on Fri 2026-11-20 between 17:12 and 18:01 PT at a
load under 1. The other plates: three slices each (four for the plates with supports on and
for the Popcorn Penguins' target) on Fri 2026-11-20 between 18:36 and 18:47 PT at a load of 1 to 3:

| Plate | Instances | Supports | Peak (MB) | Orca's time (s) | Sliced file (MB) | Print time, filament |
|---|---|---|---|---|---|---|
| Clamp Plate Inner alone | 1 | off | 117 to 118 | 1.0 to 1.3 | 0.16 | 18 min, 7.8 g |
| Elevator Block Bottom Inner alone | 1 | off | 216 to 218 | 1.4 to 1.5 | 1.10 | 1 h 56 min, 64.0 g |
| Elevator Block Carriage alone | 1 | off | 181 to 182 | 1.1 to 1.4 | 0.64 | 1 h 7 min, 39.7 g |
| Elevator Block Top alone | 1 | off | 210 to 212 | 1.3 to 1.4 | 0.91 | 1 h 22 min, 50.2 g |
| Elevator Top Inner alone | 1 | off | 128 to 129 | 0.6 to 0.7 | 0.41 | 45 min, 26.6 g |
| Inner Spacer alone | 1 | off | 97 | 0.1 | 0.08 | 11 min, 3.8 g |
| Outer Clamp alone | 1 | off | 120 to 121 | 0.9 to 1.1 | 0.17 | 18 min, 8.2 g |
| Pulley v3 alone | 1 | off | 116 to 117 | 0.5 to 0.6 | 0.11 | 18 min, 2.2 g |
| mixed: one instance of each part | 8 | off | 504 to 513 | 7.4 to 7.7 | 3.70 | 5 h 21 min, 202 g |
| mixed | 8 | on | 753 to 761 | 9.4 to 12.8 | 4.69 | 6 h 25 min, 216 g |
| `team` (its name in `tests/frc_parts.py`): 2 blocks, 4 spacers, 3 outer clamps, 3 clamp plates, 4 pulleys | 16 | off | 503 to 510 | 11.0 to 12.3 | 2.91 | 4 h 11 min, 161 g |
| `team` | 16 | on | 609 to 613 | 12.0 to 15.2 | 3.34 | 4 h 38 min, 166 g |
| four-each-a: 2 of each part | 16 | off | 869 to 911 | 13.4 to 17.4 | 6.85 | 10 h 8 min, 403 g |
| four-each-a | 16 | on | 1,391 to 1,415 | 20.2 to 21.7 | 8.77 | 12 h 18 min, 431 g |
| four-each-b: four-each-a mirrored | 16 | off | 863 to 915 | 15.4 to 17.7 | 6.87 | 10 h 8 min, 403 g |
| four-each-b | 16 | on | 1,368 to 1,409 | 20.0 to 22.5 | 8.82 | 12 h 18 min, 431 g |

four-each-a and four-each-b are the Popcorn Penguins' target, 4 instances of every part
(32) on two H2S plates, every instance in its printing orientation and none turned; both
plates slice with supports off and with supports on. Each plate holds 2 instances of every
part, so the large blocks, which cost the memory, are shared out. On four-each-a two
columns of an Elevator Block Top, a Bottom Inner and a Carriage (231 mm deep of the 314 mm
the margins leave) stand with a pulley above each, and beside them two columns of an
Elevator Top Inner, a Clamp Plate Inner, an Outer Clamp and an Inner Spacer; four-each-b is
four-each-a mirrored left to right. Every gap is 13 to 14.2 mm, more than the 12 mm
supports need (see "Spacing" below). The first split put the twelve blocks on one plate,
6.5 to 10 mm apart in
columns 313 mm deep; Orca refused it with supports on, and the supports' spacing cannot fit
there (two Tops and two Bottom Inners in a column are 292 mm of footprints, plus three gaps
of 12 mm is 328 mm, over the 314 mm), so the split changed, not the target. The heaviest
target plate peaks at 1,415 MB with supports on, 585 MB under the default ceiling of
2,000 MB. Full plates of one part, supports off, one slice each on Fri 2026-11-20 between
17:12 and 18:01 PT, and the heaviest of them spaced for supports, measured with them on
(the full plates' gaps of 6 to 10 mm are refused with supports on, see "Spacing"):

| Plate | Instances | Supports | Peak (MB) | Orca's time (s) | Sliced file (MB) |
|---|---|---|---|---|---|
| Elevator Block Top, 3 x 3 | 9 | off | 1,015 | 12.8 | 7.19 |
| Elevator Block Bottom Inner, 3 x 4 | 12 | off | 1,410 | 19.1 | 10.8 |
| Elevator Block Bottom Inner, 3 x 4, 12.5 mm apart, at a 3,000 MB ceiling | 12 | on | 2,307 | 34.3 | 14.1 |
| Elevator Block Carriage, 3 x 5 | 15 | off | 1,333 | 17.7 | 8.04 |
| Elevator Top Inner, 5 x 5 | 25 | off | 895 | 13.9 | 8.28 |
| clamp plates, outer clamps and spacers, 6 x 5 | 30 | off | 502 | 19.9 | 3.19 |
| Pulley v3 | 25 | off | 583 | 13.7 | 1.89 |
| Pulley v3 | 50 | off | 1,074 | 27.3 | 3.68 |
| Pulley v3, 13 x 12 less 6 | 150 | off | over 2,500 (stopped) | | |

So twelve Bottom Inners with supports on and more than about 95 pulleys pass the 2,000 MB
ceiling: at the default ceiling the twelve Bottom Inners with supports on were stopped with
`slice.out_of_memory` in each of two slices (after 25.4 and 28.1 s), whose remedy is to
remove some instances or the largest part and print them later. The ceiling was not raised for them (see "Sizing the host" below). Every check and
every slice above accepted every part, and every instance landed where it was placed: its
first-layer extrusions in the G-code lie within 0.47 mm of the part's own first-layer edge
on the plate (`tests_orca/test_frc_parts.py`; Orca's `bbox_objects` includes the auto brim, up to
15 mm wide at the blocks).

**Spacing.** Two instances' shadows ([Shadows](#shadows)) must be `SPACING_MM` (5 mm)
apart with supports off, `SPACING_RAFT_MM` (8 mm) with supports off and a raft ([Rafts](#rafts)),
and `SPACING_SUPPORTS_MM` (12 mm) with supports on; a plate closer
than that is refused before Orca runs (`slice.placement_too_close`, naming both instances;
with supports on the sentence says supports need the room). Measured with the pinned Orca
and the default set on Fri 2026-11-20 between 18:26 and 18:35 PT, pairs of the real parts
side by side or one behind the other, the placement check left out, one slice each:

- Supports off: every pair tried slices 1 mm apart (two Tops one behind the other, side by
  side, and turned 90°; two Bottom Inners; two Elevator Top Inners, also turned 90°; a Top
  with a Carriage behind it; two pulleys; a Clamp Plate Inner beside an Outer Clamp). 5 mm
  keeps 4 mm to spare.
- Supports on: Orca refuses some pairs with -101, its debug log saying "gcode path
  conflicts found between Elevator_Block_Top #2 and Elevator_Block_Top #1": their tree
  supports' paths meet. Two Tops one behind the other are refused at 5, 7 and 7.5 mm and
  slice at 8, 8.5, 9 and 11 mm; a Top with a Carriage behind it is refused at 5 to 7.5 mm
  and slices from 8 mm; two Elevator Top Inners side by side are refused at 5 to 8 mm and
  slice at 8.5 and 9 mm, one behind the other refused at 5 and 7 mm and slice from 8 mm.
  Every other pair tried slices 5 mm apart (Tops side by side, and turned 90°; Bottom
  Inners and Carriages both ways; a Top in front of a Bottom Inner; an Elevator Top Inner
  beside a Top; pulleys; clamps; a spacer). So 8.5 mm sliced every pair tried side by
  side.

Nested parts were measured with the pinned Orca on Wed 2026-12-02 between 13:37 and
13:56 PT ([the record of the measurement](../docs/orchestration/phase-2-feedback/records/measure-nesting.md),
`trials/nesting/measure_nesting.py`): rows of L's each in the last one's corner, interlocked
pairs, L-shaped tables needing supports, a part in a ring's hole, ledges overhanging towards
each other and two real blocks nested like bricks. With supports off Orca sliced every one
it was given, down to 1 mm between the shadows of real parts and 0.5 mm of test parts, so
5 mm keeps 4 mm to spare. With supports on, Orca's supports stand on the plate under every
overhang: at 12 mm between shadows no support touched another part, entered its shadow or
met its supports, while at 8.5 mm Orca still sliced every nested plate but the supports of
two bricked Tops, and of two ledges with short overhangs, crossed on the first layer. So
`SPACING_SUPPORTS_MM` stays 12 mm, measured between shadows. Orca warns "<instance> is too
close to others, and collisions may be caused." on nested plates it slices well (a part in a
ring's hole, bricked blocks, nested corners); the warning is not a refusal and the rule does
not follow it.

The upstream check slices the tightest pairs exactly the spacing apart, 12 mm with supports
on and 5 mm with them off (`test_the_placement_checks_spacing_is_enough_for_orca`), the four
nested shared plates that pass, and two Tops nested like bricks 12.01 mm apart with supports
on (`tests_orca/test_nested_plates.py`), and
pins Orca's refusal of two Tops 5 mm apart with supports on and the log line that names
them (`test_orca_names_the_pair_whose_supports_meet`). The spacing was measured on these
parts at the default profiles; another part or setting may need more. When Orca still
refuses a plate for closeness (`slice.orca_too_close`), the report names the pair from
Orca's debug log, says the supports are the likely cause when they are on, and offers
spreading the instances out (or Arrange), turning supports off, or removing some instances
and printing them later. A user
interface that arranges the plate must leave `SPACING_SUPPORTS_MM` between footprints when
supports are on ([plate-configuration.md](../contracts/plate-configuration.md)); the
wizard's Arrange packs footprints, not shadows, and never nests.

<a id="rafts"></a>**Rafts.** A plate has a raft when `raft_layers`, from `overrides` or else the
process profile, is above 0 ([A raft](../contracts/plate-configuration.md#a-raft)).
`print_config.raft_lift_mm` works out the raft lift, how far the raft lifts every instance;
`plate.plate_from_printer` takes it off the printable height and gives the spacing (12, 8 or
5 mm), and marks the plate `raft` so that the sentences say so (`plate.TOO_TALL_RAFT_MESSAGE`,
`TOO_CLOSE_RAFT_MESSAGE` and `TOO_CLOSE_RAFT_REMEDY`, `limits.PART_TOO_LARGE_RAFT_MESSAGE`). A
height in Orca's own words on a plate with a raft counts from the plate, the raft included.

Seen with the pinned Orca on Tue 2026-12-22 and Wed 2026-12-23, with three raft layers and the
gap of `support_top_z_distance`:

- Orca draws the raft as `Support` and `Support interface` and no `Brim`, whatever `brim_type`
  is. It reaches 3.5 mm past the part, so at the 3 mm margin it stays on the bed; the layer count
  grows by the three raft layers, and the time and the filament are Orca's own figures of the
  whole print.
- The first layer of the part lies where the formula says on each printer type with each nozzle
  tried, and with every profile of the built-in default on the H2S's 0.6 mm nozzle, on a small
  foot, a block and a slab, with supports on and off. A raft layer is at least 0.75 of the
  nozzle's diameter tall, so the lift is 0.60 mm on a 0.2 mm nozzle, 1.2 mm on 0.6 mm and 1.8 mm
  on 0.8 mm, before the gap and with that profile's first layer.
- A part taller than the printable height less the lift ends `slice.orca_failed` or
  `slice.bad_overrides`, neither with a reason a user can act on; so the placement check refuses
  it first.
- Two parts 5 mm apart are refused with -101, 6 mm fails on a 0.2 mm nozzle, and 7 and 8 mm
  slice on every nozzle tried.
- On the 0.8 mm nozzles Orca refuses a raft with -51 while `tree_support_tip_diameter` (0.8) is
  under `support_line_width` (0.82), as it refuses those profiles' supports; a tip as wide as the
  line slices.

Believed, since no raft was printed: how well a part holds on the raft and comes off it.

Tests: `tests/test_rafts.py`, the raft plates of the shared set, and with the real Orca
`tests_orca/test_orca.py`.

<a id="shadows"></a>**Shadows.** Built for the owner's feedback on the phase 2 review,
item 14 ([The spacing rule: shadows](../contracts/plate-configuration.md#the-spacing-rule-shadows)).
An instance's shadow is the union of its placed part's triangles projected onto the plate;
the distance between two instances is the least distance between their shadows, 0 when they
overlap. `plate.check_placement` decides it in three steps, every one exact but for the
contract's tolerance:

1. **Footprints first** (`plate._near_pairs`). An STR tree of the footprints' polygons
   gives every pair whose footprints are at most `spacing - EPS_MM` apart, in order, and
   whether the two footprints meet. A shadow lies inside its footprint, so every other pair
   passes without more. For each instance in such a pair, `regions` gives the boxes round
   its partners' footprints, widened by the spacing: only its outline inside them can
   decide.
2. **Outlines** (`shadow.py`). `shadow.edge_table` pairs a part's edges once
   (`EdgeTable`: each edge's corners, its uses, and the normals of its first two triangles,
   signed so that a turned normal's z is the doubled area seen from above with which the
   triangle's third corner lies to the left of the edge; a turn preserves cross products,
   so a turn costs one product with the matrix's third row and no projection of the
   triangles); `shadow.outline` keeps every edge but one shared by exactly two triangles
   whose third corners lie more than `shadow.FLAT_MM2` (1e-9 mm² of doubled area) on its two
   opposite sides, which lies inside the shadow. Every kept edge lies in the shadow and the
   shadow's boundary lies on the kept edges, so two shadows that do not overlap are exactly
   as far apart as their outlines. Corners that fall on one point seen from above are joined
   (`mesh._unique_rows`), edges of no length dropped and edges on one segment kept once; each
   separate piece of the outline gets one anchor, its rightmost corner in the turned part's
   own frame. `service._shadows` makes the outline once for each part and turn, keeps it
   and its anchors about the footprint's centre in single precision (a few
   hundred-thousandths of a millimetre at most), drops the part's mesh, stops at
   `plate.OUTLINE_SEGMENTS` segments made in all (the work bound below), and places an instance's outline when asked
   for, cut to its `regions` (`shadow.near`; past `shadow.NEAR_BOXES`, 8 boxes, the one box
   round them all). `plate._close_pairs` then decides each pair: an end of each outline in
   one square of a grid of side `limit / sqrt(2)` (`plate._cells`) is a sure answer, since
   the square's diagonal is the limit; else the outlines are measured, every pair of
   segments directly (`plate._segment_distances`) up to `plate.DIRECT_SEGMENT_PAIRS`
   (20,000), beyond that through an STR tree of the boxes of the first instance's outline's
   segments, kept while its pairs are measured: the other's segments are asked
   `INDEX_BATCH` (64) at a time for the segments whose boxes come within the limit of theirs,
   and those pairs are measured together (`plate._paired_distances`), so that crossing
   outlines stop at the first batch.
3. **One inside the other** (`plate._contained`). A pair whose footprints meet and whose
   outlines stay apart is too close only if a whole piece of one's outline lies inside the
   other's shadow, which that piece's anchor shows. An anchor of j in i's shadow lies more
   than the limit from i's outline, so more than the limit inside the shadow and inside i's
   footprint; one not in it lies more than the limit from the shadow, so the two lie more
   than twice the limit apart. So two anchors closer than twice the limit share their
   answer, whichever instances they belong to: each instance's anchors are gathered once in
   a check and cut to one for each square of a grid of side `limit / 2` (its diagonal 0.71
   times the limit, well within twice it; `plate._one_a_square`), the squares handed to i
   by all its partners are cut to one a square again, and of those only the ones more than `limit - 0.01` mm inside i's footprint are
   asked (`plate._deep_inside`, a look-up in the footprint moved in by that much with mitred
   corners, which for a convex polygon is exactly the points that far from every side; the
   0.01 mm for the footprint's points, kept to 0.001 mm). The others take the answer of the
   one that stands for their square; only the owners of the points asked are kept, one
   outer instance at a time. `Shadows.holds` asks them all at once:
   `service._shadows` reads the part's triangles again (`mesh.read_triangles`, through
   `_PartMeshes`, so a part gone from the part store meanwhile is `slice.part_missing` with
   `missing_parts`) and projects each turn once (`shadow.Triangles`, triangles seen edge on
   left out); a point costs the triangles whose box holds it, found by looking at every box
   for up to `shadow.DIRECT_POINTS` (8) points and through an STR tree of the boxes, made
   when first needed, `shadow.HOLD_BATCH` (8) points at a time, for more. A point in a
   triangle, its edges included, means the shadows overlap.

<a id="the-work-bound"></a>**The work bound.** One check measures at most
`plate.WORK_PAIRS` (10,000,000) pairs: of a segment and a segment whose boxes come within the
limit (step 2, each batch counted before it is measured, and the direct comparison counted
whole), and of a point and a triangle whose box holds it (step 3). `plate._Work` counts them;
past the figure it raises `plate._OutOfWork`, and `plate._close_pairs` makes every pair not
yet found apart too close, as its footprints are (every pair measured has footprints within
the spacing). The refusal is the usual `slice.placement_too_close`, naming the first such
pair. A pair found apart before the work ran out stays passed. The figure is about two
seconds of measuring on an aarch64 Linux machine; the heaviest plates the repository has
use 12,236 (two Tops bricked), and the heaviest made up for the worst case 297,648 (150
dense corners each laid by a rotation of its own).

Making the outlines is bounded the same way. One check makes at most
`plate.OUTLINE_SEGMENTS` (8,000,000) segments of outline over every part and turn it
projects; `service._shadows` counts each outline as it is made and, past the figure, drops
the part's mesh and raises `plate._OutOfWork`, which `plate.check_placement` takes as every
pair whose footprints come within the spacing being too close, refused as
`slice.placement_too_close` naming the first such pair. A turn costs about 10 ms for the
part's edges and 0.33 µs for each segment it keeps, so the bound holds making the outlines to
about 3 s and holding them to about 200 MB (16 bytes a segment and 8 an anchor), whatever the
parts' triangles; without it, 150 turns of a part whose 157,284 triangles are all separate specks would
make 17.7 million segments, 11 s and over 700 MB. The heaviest plates the repository has make
9,437 (two Tops bricked; the others need no outline), and the heaviest made up for the worst case 5,898,150 (150 dense
corners each laid by a rotation of its own, 39,321 a turn). Step 3's squares bound its questions by
the area of the footprints, not by the number of pieces a part is made of: a part of 39,321
separate specks 6 mm square in a ring's hole asks at most 16 points, where it would
otherwise ask 39,321.

Placing the outlines is bounded a third way, since its cost grows with the pairs times the
outlines and neither figure above counts it. One check places at most `plate.PLACING_WORK`
(40,000,000) segments and anchors (`Shadows.sizes` gives each instance's: its whole outline
as made for its part and turn, before `shadow.near` cuts it, and its anchors). An instance's
outline is placed once for its squares and once more for each pair it is measured in, the
whole outline looked at each time; each instance's anchors are gathered once, and each
partner whose shadow they are asked about is handed one for each square they hold.
`plate._close_pairs` and `plate._contained` take each from a `_Work` of that figure before
asking for it; past it, as for the pairs, every pair not yet found apart is too close, as
its footprints are, refused as `slice.placement_too_close` naming the first such pair. The
figure is about two seconds of placing on an aarch64 Linux machine, about 40 ns a segment
(`plate._Outline` keeps each column of the segments' boxes on its own, so a box test is a
few passes over contiguous columns). The plate it guards against is the lattice: 150
instances of a part of 39,321 tetrahedra 0.03 mm across in three clouds 1 mm square at the
corners of a triangle 150 mm across, on a grid 7 mm square, so that every footprint
overlaps every other while the clouds stay 5.97 mm apart. No two outlines share a square
and no two segments come near, so the bounds above count almost nothing, while its 11,175
near pairs would place over a billion segments; without this bound, as measured, 60
instances take 46.6 s and run out of memory under a 4 GB limit, holding every partner's
anchors at once. The
heaviest plates the repository has place 37,773 (two Tops bricked; the others place none),
and the heaviest made up for the worst case 19,699,821 (150 dusts 10 mm apart, refused by
the pairs' bound) and, of those accepted, 16,829,816 (150 dense corners, 139 pairs, in any of
their three forms); 20 instances of the lattice place 27,802,341 and are accepted, 40 and
more are refused at the bound.

A part's file is read once for its rotations' footprints and its outlines
(`service._PartMeshes`, `mesh.read_mesh`: the corners joined as `read_binary_stl` joins
them, without the checks the part passed when it arrived). Without a mesh (tests that give
footprints only), `plate.hull_shadows` takes each footprint as its shadow. The margin rule
keeps the footprint: the printable area is convex, so the footprint and the shadow give the
same answer there.

**The area a printer keeps clear.** `printable_area.keep_clear_area(printer)` reads the printer
profile's `bed_exclude_area`: three corners or more are an area, and none or one point (a
Prusa's) is no area. On the P1P, P1S, X1, X1 Carbon and X1E it is the front left corner, 18 by
28 mm, and no other printer of the catalog has one
(`tests/test_settings_table_formats.py` holds the list, since the sentence names that corner).
`plate_from_printer` puts it in the plate as `keep_clear`, `catalog.table_printers` in the
table of settings, and `check_placement` refuses a footprint nearer than the margin to it as
`off_plate`, with a sentence and a remedy of its own (`KEEP_CLEAR_MESSAGE`,
`KEEP_CLEAR_REMEDY`); one that crosses the plate's edge as well is named once, for the edge.
The footprint is a little stricter here than the shadow: an L whose hollow holds the corner is
refused. `service._fits_somewhere` leaves the area out, so a part that only the area keeps off
the plate at every turn is refused by the placement and not as too large. Orca ends a slice
with a part on the area with its code -64, "too close to exclusion area", seen with the real
Orca, which slices the plate `keep-clear-pass.json` with supports off and on
(`tests_orca/test_keep_clear.py`).

Tests of the shadows: `tests/test_shadow.py` (the outline against the union of
triangles built with shapely for nine parts, real and made up, in three turns; the box's
four sides; the edges inside an L left out; a ring's two anchors; a triangle seen edge on;
`Triangles`, a point at a time and in batches; the sure answers, among them a property test
of 300 pairs of ends more than the spacing and up to 12 mm apart never sharing a square, and
`_deep_inside`; nested corners by their shadows passing at 5.01 mm and refused at
4.99 mm; a box wholly under the ledge's shelf refused from either side, and one 5.5 mm and
one 5.02 mm inside the shelf's end, drawn far from its own origin, refused from either side;
a box just past the side of a corner's footprint that spans its hollow, passing; a spacer in
a ring's hole; three instances in which the instance too close to one is that one's second partner, and
in the other order its first; 12 mm with supports; the containment's questions, 1,000 anchors in a 2 mm square
asked at most four times, anchors near the footprint's side never asked, each answer given
to its own instance, and two anchors 5.2 mm apart asked apart; the work bound, pairs found
apart before it runs out staying apart, a pair waiting to be asked inside refused, the
nested corners turned 45 degrees passing with 24 pairs and refused with 23, each way of
measuring counting its pairs; the outline bound, nested corners passing with 6 segments and
refused by name with 5, in two turns with 12 and 11, and no outline made after the bound is
passed; the outlines compared directly and through the index, to its
last batch, against GEOS; only near instances' parts read; each part read once; the outline
cut to its regions; the placing bound, four instances of a small lattice passing and refused
by name at a third of their placing, having placed no more than the bound and one outline,
each instance's anchors gathered once, and every anchor gathered and square handed on
counted, to the last one; a part gone from the part store; and a property test of 60 random
placements of two corners against the union of triangles),
`tests/test_plate.py` (a footprint wholly inside another; the spatial index kept),
`tests/test_mesh.py` (the hull from its candidates), `tests/test_placement_plates.py`.

**The cost of the spacing rule.** Measured with `trials/nesting/measure_placement_check.py`
through the HTTP interface (`POST /slices` alone, the parts uploaded first, no Orca run), on
an aarch64 Linux machine with 8 CPUs shared with other work, each run in its own process:
before the rule measured shadows (the code of commit `584c026`, footprints measured) on Wed
2026-12-02 between 17:21 and 17:26 PT (load 2 to 3), three runs of each plate, and the two
plates of 150 dusts by the review of Wed 2026-12-02 at 19:03 PT, one run each; with all
three bounds on Wed 2026-12-02 between 19:34 and 19:38 PT (load 1 to 2), three runs of
each made-up plate and one of each plate of real parts, of a ring and its dust, of a fan
ring and its dust and of 150 dense corners on one spot. The footprint of a turn is found
faster (`mesh._hull_candidates` keeps only the points that may be corners of the hull
before shapely takes the hull), which pays for most of the outlines' cost on the plate of
150 rotations. The peaks are each plate's own process:

| Plate | Instances, parts | Footprints only: answer, `POST` (s) | Shadows: answer, `POST` (s) | Resident peak, footprints and shadows (MB) |
|---|---|---|---|---|
| The real parts, mixed, supports on | 8, 8 | accepted, 0.006 to 0.026 | accepted, 0.009 | 79, 78 |
| four-each-a, supports on | 16, 8 | accepted, 0.009 to 0.014 | accepted, 0.013 | 79, 78 |
| four-each-b, supports on | 16, 8 | accepted, 0.006 to 0.014 | accepted, 0.009 | 79, 78 |
| Twelve Bottom Inners, supports off | 12, 1 | accepted, 0.001 to 0.004 | accepted, 0.003 | 71, 71 |
| 150 pulleys (`full-pulleys`) | 150, 1 | accepted, 0.41 to 0.42 | accepted, 0.018 | 58, 57 |
| Two Tops nested like bricks, 12.01 mm, supports on | 2, 1 | refused, 0.001 to 0.003 | accepted, 0.024 | 87, 87 |
| Two Tops nested like bricks, 5.01 mm, supports off | 2, 1 | refused, 0.001 to 0.002 | accepted, 0.024 | 87, 87 |
| 150 dense corners nested in chains | 150, 1 | refused, 0.007 to 0.009 | accepted, 0.55 to 0.57 | 139, 139 to 143 |
| The same over 25 different dense corners, 6 each | 150, 25 | refused, 0.008 to 0.012 | accepted, 2.70 to 2.79 | 321, 340 to 345 |
| 150 dense corners on one spot | 150, 1 | refused, 0.009 to 0.019 | refused, 0.35 | 139, 147 |
| 150 dense corners nested, each laid by a rotation of its own | 150, 1 | refused, 6.52 to 6.55 | accepted, 5.48 to 5.62 | 151, 212 |
| A ring and its dust (`rings-and-dust-1`) | 2, 2 | | accepted, 0.52 | 166 |
| 13 rings and their dust | 26, 2 | | accepted, 3.23 to 3.27 | 171 |
| 72 rings and their dust | 144, 2 | | refused, out of pairs, 3.52 to 3.53 | 177 |
| A fan ring and its dust | 2, 2 | | refused, out of pairs, 2.24 | 153 |
| 72 fan rings and their dust | 144, 2 | | refused, out of pairs, 2.52 to 2.62 | 172 to 175 |
| 150 dusts 10 mm apart (`dust-150-flat`) | 150, 1 | refused, 0.02 | refused, out of pairs, 2.79 to 2.96 | 150, 278 |
| 150 dusts, each laid by a rotation of its own (`dust-150-turns`) | 150, 1 | refused, 7.0 | refused, past the outline bound, 5.18 to 5.49 | 150, 275 to 276 |
| 4 lattices on a grid 7 mm square (`lattice-4`) | 4, 1 | | accepted, 0.18 | 145 |
| 20 lattices (`lattice-20`) | 20, 1 | | accepted, 1.27 to 1.44 | 149 |
| 40 lattices (`lattice-40`) | 40, 1 | | refused, past the placing bound, 1.66 to 1.80 | 145 |
| 60 lattices (`lattice-60`) | 60, 1 | | refused, past the placing bound, 1.67 to 1.78 | 145 |
| 150 lattices (`lattice-150`) | 150, 1 | | refused, past the placing bound, 1.65 to 1.67 | 153 |

The heaviest plates of real parts the repository has are decided in hundredths of a second,
150 pulleys among them, since the pairs of footprints come from a spatial index rather than
every pair measured. The made-up worst cases use dense corners:
an L 24 mm square with arms 5 mm wide, its outline cut into 39,321 points so that it has
exactly 157,284 triangles, the most a part may have, every one of them reaching the outline;
150 of them nested in diagonal chains, every shadow 5.01 mm from its neighbours' while their
footprints overlap, put every neighbouring pair through its outlines. The guide's figure for
accepting the largest plate before was up to 5.8 seconds; every plate here stays under it.
The slowest is the one of 150 rotations, which costs 150 footprints and 150 outlines of
157,284 triangles each, 5.5 to 5.6 seconds, against 6.5 seconds before for its footprints
alone. The dusts laid each by a rotation of their own are the worst case for making outlines (every
triangle a separate speck, 117,963 segments a turn): the check stops at the outline bound
after 68 of the 150 outlines and refuses the plate in 5.2 to 5.5 seconds, under the 7.0
seconds the check on footprints alone took on it; without the bound it took 15.4 seconds and
775 MB. The lattices are the worst case for placing outlines: with the placing bound, 40 or
more are refused in under 1.8 seconds and 153 MB. What the bound prevents: with no bound and the
anchors of every partner held at once, 4 take 0.31 s, 20 take 6.9 s, 40 take 30.3 s and
2,070 MB, and 60 take 46.6 s and run out of memory at 3,246 MB under a 4 GB limit
(`slice.unexpected`; measured by the review of Wed 2026-12-02 at about 19:20 PT).
The resident peak is the whole process's, the uploads' checks included; the 25 parts' peak
is mostly theirs.

The hostile plates (`ring` and `dust` in the script) are made to defeat the check: a ring
28 mm across with a hole 20 mm across, 156,000 triangles, its outer wall slightly conical
and cut into bands, and in its hole a part of 39,321 separate tetrahedra 0.03 mm across on a
grid 6 mm square (157,284 triangles), at least 5.76 mm from the ring, so that 39,321 anchors
lie deep inside the ring's footprint and 118,000 short segments of outline lie within a few
millimetres of the ring's; the fan ring adds 4,000 long thin triangles from the hole's edge
to the outer edge a sixth of the way round, overlapping one another and reaching 0.3 mm into
the hole, which brings 226 million pairs of segments within reach of the dust for one ring.
One ring and its dust needs 733,800 pairs, so 13 rings pass under the work bound and 72 do
not. Without the bound, the squares and the index (the code of commit `968c5c9`), one ring
and its dust took 23.1 seconds and peaked at 1,957 MB, and 13 rings took 114 seconds; the
fan ring took 46.8 seconds with the index and no bound.

The warnings Orca gives for these parts are true, and none of the slice service's part
warnings is. Every block and the Elevator Top Inner warn "has floating cantilever": in the
printing orientation each has 2,200 to 3,700 mm2 of faces looking down over pockets and
holes, 1,425 to 1,440 mm2 of it one ceiling 1.7 mm above the plate, printed as bridges;
with supports on Orca no longer warns. The pulley warns "has floating regions": inside its
bore (radius 6.35 mm) a hub ring (radius 3.45 to 4.76 mm) starts 4.76 mm above the plate
with nothing under it, and joins the rest of the pulley only 0.8 mm higher, through a 45°
chamfer, so its first layers start in mid-air; the pulley is the same from either flange,
and on its rim it would need supports all round. The Popcorn Penguins printed all of them
as they are.

**The same plate, sliced again.** Orca's G-code is not byte-identical between slices of
the same plate, on any number of CPUs. What varies:

- Fields that change in every slice: the time stamp in the G-code's second line, the
  object ids in its `; printing object ... id:` comments (a memory address), the G-code's
  checksum (`Metadata/plate_1.gcode.md5`), and in `Metadata/slice_info.config` the
  `first_layer_time` (uninitialised memory: 0.000000 in one slice,
  307348170571033591697770805198848.000000 in the next) and the `prediction` (by a second
  or so). In some slices the order of the objects in `Metadata/model_settings.config`.
- The extrusions themselves: Orca's threads order and split them differently from slice
  to slice. Between two separate slices, apart from the fields above, 6,254 to 13,236 of
  four-each-a's 1,063,416 G-code lines changed with supports on (2,931 to 8,965 of them
  extruding moves), 7,907 to 8,872 of its 755,749 with supports off, 4,273 to 4,922 of
  four-each-b's 755,607 with supports off, 1,600 to 7,059 of the mixed plate's 384,804 with
  supports off and 1,154 to 5,861 of its 537,216 with supports on (two pairs of slices
  each, Fri 2026-11-20).
- Pinning Orca to one CPU (`taskset`) does not remove it: of three runs of a test that
  compared two such slices of the mixed plate on one CPU, one found 1,085 lines different
  (the print time by 1 s), so that test was removed.

The slice service hands Orca the same plate 3MF every time: the fast suite writes one plate
configuration twice and compares the entries byte for byte
(`test_the_slice_service_hands_orca_the_same_plate_every_time`), so the variation is
Orca's. What is stable, and tested on every run of the upstream check for every plate it
slices (`test_the_real_parts_slice_through_the_http_interface`): the summary (the layers
exactly; the print time and the filament within 2 % of the measured values, which they
kept to within 5 s and 0.01 g in every slice measured), the warnings (exactly the true
ones, the same list every time) and the placements (every instance's first layer within
1 mm of its first-layer edge, 0.47 mm measured). The prints are the same; the bytes are not.

**The cost of the largest plate to the slice service.** The largest plate configuration
every check accepts has `MAX_INSTANCES` (150) instances of parts at `MAX_PART_TRIANGLES`
(22.5 million triangles in all). The slice service writes its plate 3MF before Orca
starts, part by part, holding one part's mesh text at a time, so the write and Orca never
run at the same time and the number of different parts adds disk, not memory. Measured
through the HTTP interface with a stand-in for Orca (no Orca run), on an aarch64 Linux
machine with 4 CPUs at a load of about 1, each figure from a freshly started service
(resident peak: its `VmHWM`, the checks of the upload included; the first and third rows
were measured before `serve` capped its malloc arenas):

| Plate configuration | `POST` | Plate write | Slice job's folder | Service's resident peak |
|---|---|---|---|---|
| 150 instances of one 149,760-triangle hub | 1.8 s | 24 s | 269 MB (7.5 MB upload, 261 MB plate 3MF) | 207 MB |
| 150 instances over 25 different such hubs, 6 instances each | 5.8 s | 28 s | 448 MB (187 MB uploads, 261 MB plate 3MF) | 178 to 233 MB over the fresh processes measured; 183 and 199 MB with the arena cap below |
| three of the 25-hub plate configurations, sent at the same moment | 9 to 12 s | 28 s (one at a time) | 823 MB in all (the first's plate 3MF beside three sets of uploads) | 276 MB |

The service's resident memory stays near its peak while Orca runs (Python keeps what it
has used), and its peak creeps upwards as one slice service process serves plate after
plate. Measured with the same stand-in, the 25-hub plate sent 16 times in a row to one
`serve` process, each slice job cancelled once the stand-in had started (aarch64 Linux,
4 CPUs, load about 1):

| `serve` process | Peak on its first plate | Peak after 13 plates | Peak after 16 plates |
|---|---|---|---|
| glibc's malloc arenas capped at 2 (what `serve` does) | 199 MB | 251 MB | 261 MB |
| no cap (glibc's default, up to 8 arenas per CPU) | 178 MB | 360 MB | 365 MB |

Each thread that allocates gets a malloc arena of its own, and an arena keeps what the
plate write freed; a new thread serves every request and every slice job, so the uncapped
process filled one arena after another. `serve` calls `mallopt(M_ARENA_MAX, 2)` before it
listens (`__main__.cap_malloc_arenas`; on a C library without `mallopt`, such as macOS's,
it does nothing). With the cap the peak still rises, by about 4 MB a plate from the 8th
plate to the 16th; the cause of that rest was not found. The table's 261 MB is the largest
measured; the host is sized for 400 MB of the service (see "Sizing the host" below). Before
the write held only one part's mesh text, the 25-hub plate peaked at 438 MB on a fresh
process.

**The memory watchdog** is the guard on memory. While Orca runs, a thread of the slice
service samples Orca's whole process group (`slicer.group_memory_kb`, from
`/proc/<pid>/stat` and `/proc/<pid>/status`) at once, then every `MEMORY_SAMPLE_S`
(0.25 s), and at once after each progress message of Orca's. Each sample reads every
process's current resident memory (`VmRSS`) and the kernel's high-water mark of it
(`VmHWM`, its peak since the process started), summed over the group. The pinned Orca's
memory peaks in spikes shorter than 0.1 s near the end of a slice, while it writes the
sliced file, which a reading of the current figure misses most of the time; the high-water
mark keeps the spike, and the sample after "All done, Success" (sent once the file is
written, about 30 ms before Orca exits) reads it. When a sample's peak passes the memory
ceiling, the setting `PENGUIN_SLICE_MAX_PEAK_MB` (2,000 MB by default), the watchdog stops
Orca as a cancel does (SIGTERM to the group, SIGKILL after the grace time) and the slice
fails with `slice.out_of_memory`: "This plate is too large to slice.", with no figure of
the inside; the peak, where it was read and the ceiling are in the detail. A slice is reported out of memory only on that stop, on a
kill with the kernel's `oom_kill` count (cgroup `memory.events`) risen, or when Orca
prints `bad_alloc`; a kill with neither is `slice.orca_killed`.

**The peak in the log** (`peak_rss_kb` in the log, the detail, the note) is the watchdog's
highest reading of Orca's processes alone. The kernel's `ru_maxrss` of Orca at exit is not
used: it survives `fork` and `exec`, so it starts at the slice service's own resident
memory at the moment it starts Orca (a service holding 400 MB once reported a peak of
440,216 kB for `/bin/true`). The limitation: a spike that comes after the last sample, in
an Orca that ends by itself between two samples with no progress message after the spike
(a failure, typically), is not seen, so the peak logged for such a slice can be under
Orca's true peak. The real-Orca suite checks that on a good slice the watchdog's reading
reaches Orca's own `ru_maxrss`.

**What the ceiling guarantees.** The ceiling protects the server from a slice that keeps
growing; it is not a promise that no delivered slice ever touched it. A plate whose peak is
over the ceiling may be stopped with `slice.out_of_memory`, or may finish and be delivered
with a note, depending on timing: the same plate configuration sent twice can get the two
answers. It is never silent. A complete sliced file is never discarded by the watchdog: if
Orca has written it before the watchdog's sample stops Orca (Orca exits by itself, or the
watchdog's SIGTERM ends Orca after the file is complete; see "How a slice ends"), the
sliced file is delivered even though the peak is over the ceiling. The slice job's result
and its `done` log line then carry `memory_note` ("Orca's processes reached a peak of ...
kB (the watchdog's high-water reading of Orca's processes), over the ceiling of ... kB
(PENGUIN_SLICE_MAX_PEAK_MB=...), and Orca finished before the watchdog stopped it: the
sliced file is delivered", or "... and the watchdog stopped Orca only after it had written
the complete sliced file: ..."), so support can see it. Where the kernel's own limit is
lower than the ceiling the kernel acts first.

**Sizing the host.** So the ceiling does not bound Orca's memory: the watchdog reads it
every 0.25 s, Orca can pass the ceiling by as much as it grows between two readings before
it is stopped, and a plate that passes it in its last moments is delivered above it.
Measured with the pinned Orca on Fri 2026-11-20 between 18:36 and 18:47 PT, in MB of
1,024 kB (the ceiling's 2,000 MB is 2,048,000 kB):

- At the default ceiling the twelve Bottom Inners with supports on (see "The Popcorn
  Penguins' real parts") were stopped at readings of 2,144,504 and 2,226,800 kB, 94 and 175 MB over the
  ceiling (a review's slice of a like plate stopped at 2,140,316 kB).
- The largest rise of Orca's memory between two consecutive readings, over every plate of
  "The Popcorn Penguins' real parts" in both supports settings, was 514,268 kB (502 MB:
  1,347 to 1,861 MB in 0.26 s, on that plate); the target plates rose by up to 308 MB.
- So the worst measured is the ceiling plus one such rise: Orca at about 2,500 MB, beside
  the service's 400 MB, 2,900 MB.

A host gives the slice service 3.5 GB (3,584 MB) with the default ceiling, a fifth above
that worst case for what was not measured, and more for anything else on it (it was
1.3 GB with the 900 MB ceiling before Fri 2026-11-20). The ceiling stays at 2,000 MB:
every measured plate of the Popcorn Penguins' parts that they print, their target with
supports on included (1,415 MB at most), peaks well under it. The plates over it (twelve Bottom Inners with
supports, about 95 pulleys or more) are stopped with the remedy to remove some instances and print them later; raising
the ceiling for them would let Orca's worst case pass the 2.5 GB the 5 GB test machine
allows one Orca.

Hosted, the slice container sets the ceiling to 6,000 MB (see [Settings](#settings)). By the
same figures Orca can then reach 6,502 MB and, beside the slice service's 400 MB, the
container 6,902 MB (a calculation, not a measurement; the 400 MB was measured without the
part store and the checks of parts on arrival, so if what the slice service needs beside
Orca is much larger, the ceiling comes down). The slice container's own limit is set in
Railway above that, so the ceiling ends one slice before Railway would end the container
and every waiting slice job with it; a high limit costs money only while a heavy plate is
slicing, since Railway bills the memory a container holds at each moment. With 6,000 MB
one Orca runs at a time: two would need a ceiling of about 3,000 MB each, and Orca uses
several processors by itself, so a second would share them, not use idle ones.

Measured on an aarch64 Linux machine with the pinned Orca, one slice at a time, before
the sample after each progress message existed (the peaks were then the higher of the
watchdog's reading and `ru_maxrss`):

- 12 hubs of 20,000 triangles (peak 442 to 459 MB): six slices at a ceiling of 426 MB, 5 %
  under the peak, were all stopped with `slice.out_of_memory`, each reporting a high-water
  reading equal to Orca's `ru_maxrss`, while the highest current figure the same samples
  read was 362 to 380 MB.
- 6 hubs of 20,000 triangles (four free slices peaked at 265,540 to 269,336 kB): at
  ceilings 10 %, 3 % and 0.5 % under the lowest peak, 9 of 12 slices were stopped and 3
  delivered with the note; at ceilings 0.5 %, 3 % and 10 % over the highest peak, 12 of 12
  were delivered with no note. This plate's memory rises from about 210 MB to about 270 MB
  in its last 150 ms, while Orca writes the sliced file, so whether a 0.25 s sample lands
  before Orca exits is chance.

The real-Orca suite runs a real slice with a ceiling of 100 MB to show the stop, and a
slice at a ceiling 5 % under the plate's own peak to show the high-water reading (stopped,
or delivered with the note).

**How a slice ends** is decided in one place, `slicer.settle`, in this order:

1. A complete sliced file is never discarded by a stop the slice service decides on
   itself. When Orca exited 0, or was stopped for a timeout or by the watchdog, and its
   sliced file is complete, the slice succeeds. Complete means, for a normal success and
   after a stop alike: the file is there under its final name (Orca writes
   `plate.gcode.3mf.tmp` and renames it once written); it opens as a zip, which needs the
   end-of-central-directory record and the central directory, the last bytes written, so
   a file cut anywhere fails; the G-code header reads; it has `Metadata/plate_1.gcode`
   and, for a plate, `Metadata/plate_1.json`; and every entry decompresses and matches
   its CRC-32. Then the name guard checks every instance is in it, as for any slice. A
   stop that reached Orca is recorded in the slice job's result and its `done` log line as
   `stop_note` ("stopped by the slice service (timeout) with SIGTERM after 2.36 s, after
   Orca had written the complete sliced file (...): the sliced file is delivered", and
   "Orca had not written result.json, so its warnings are only those its debug log held by then" when that
   is so). With the real Orca the moment between writing the file and exiting is about
   30 ms; the real-Orca suite holds Orca there and asks a timeout and a watchdog stop.
2. A stop the slice service sent and that ended Orca: `slice.timeout`,
   `slice.out_of_memory`, or `cancelled`. A cancel (a replacement, a shutdown, a
   requested cancel) discards even a complete file. A stop is sent only while Orca is
   still running (checked with `waitid`, without reaping Orca, before the SIGTERM, so a
   stop asked after Orca ended by itself is never sent or reported); of two, the first
   reason asked is the one reported.
3. Orca's own ending: its error report. A stop that was sent but is not what ended Orca
   is reported this way too, and named only in the detail: when the slice service sent
   only SIGTERM and Orca ended on another signal (someone else's SIGKILL, a crash: "the
   slice service had asked it to stop (timeout) and sent SIGTERM, which is not what ended
   it"), or when Orca was already ending as the stop was asked (`slicer.orca_dying`, read
   from `/proc/<pid>/status` and `stat` just before the SIGTERM: a zombie, in exit, writing
   a core file, or with a signal pending that will end it: "it was already ending when the
   slice service asked it to stop (timeout)"). So someone else's kill is
   `slice.orca_killed` (or `slice.out_of_memory` on the kernel's count) and a crash
   `slice.orca_crashed`, never `slice.timeout`. A stop the slice service escalated to
   SIGKILL is the stop.

A cancel is applied by the job pool as well, so a cancel that reaches Orca just after it
exited by itself still ends `cancelled`, its file discarded: see "Cancelling" below.

**The memory model** in [plate-configuration.md](../contracts/plate-configuration.md),
"Memory", estimates Orca's peak from the parts' volume and the instances, with a factor for
supports. It is rough, so it only goes into the log lines of each slice job
(`estimated_peak_mb`, beside `memory_ceiling_mb`). It is wrong both ways on plates unlike
those it was fitted to: one 100 mm solid cube is estimated at 1,158 MB and slices at
269 MB (it would have been refused); the corpus' tower stand-in scaled 6 times (120 mm,
not watertight, so its bounding box of 1,746 cm3 stands in for its volume) is estimated at
1,893 MB; and 25 hubs of 20,000 triangles are estimated at 792 MB and peak at 842 MB,
because the model ignores triangles. The 100 spacers are estimated at 507 MB, close to
their measured peak. Refitting it belongs with the choice of hosting, on that host's
measurements. It was fitted as the upper envelope of these measurements
(`scripts/measure_plate.py --fit` reprints it), peak resident memory of Orca from `wait4`,
one slice at a time on an aarch64 Linux machine with 4 CPUs, pinned Orca 2.4.2, the
default set (the figures of these eight plates are the builder's; no review measured them
again):

| Plate | Instances | Volume (cm3) | Supports | Peak (MB) | Estimate (MB) | Seconds | Sliced file (MB) |
|---|---|---|---|---|---|---|---|
| mechanism (2 hubs, 4 tubes, 2 gussets, a block) | 9 | 268.5 | off | 312 | 461 | 2.6 | 1.1 |
| mechanism, supports | 9 | 268.5 | on | 309 | 646 | 2.8 | 1.1 |
| full-small (25 hubs of 12,000 triangles) | 25 | 554.6 | off | 781 | 791 | 9.9 | 5.4 |
| organic-1 (a lumpy body 110 x 90 x 100 mm) | 1 | 466.1 | off | 345 | 632 | 3.0 | 3.9 |
| organic-1, supports | 1 | 466.1 | on | 381 | 885 | 3.3 | 4.2 |
| organic-2 | 2 | 932.2 | off | 591 | 1,094 | 5.4 | 6.7 |
| organic-3 | 3 | 1,398.2 | off | 825 | 1,556 | 8.1 | 9.4 |
| organic-3, supports | 3 | 1,398.2 | on | 915 | 2,179 | 10.7 | 10.1 |

The fit also takes nine plates measured on another aarch64 machine in an earlier
investigation of plate limits (1, 2, 4 and 6 Stanford bunnies of 112,402 triangles and
279.6 cm3 each, with supports off: 367, 711, 1,281 and 1,739 MB; 2, 4 and 6 with supports
on: 1,012, 1,752 and 2,569 MB; 25 hubs: 786 MB; 2 hubs of 150,000 triangles: 218 MB).
They bind the envelope: the bunny costs about 1 MB per cm3, the smooth organic body about
0.5. The time model (`limits.estimate_seconds`, for `expected_s`) has the same shape and
is within about a factor of two of every plate above; it over-estimates the 100 spacers
five times (36 s for 7 s), since their cost per instance is small. The least-squares fit
(`MEMORY_BASE_MB` 73, `MEMORY_PER_INSTANCE_MB` 11.4, `MEMORY_PER_CM3_MB` 0.79, supports
1.29) under-estimates the bunny by up to 24%. To refit after more measurements:

```
uv run --project slice python slice/scripts/measure_plate.py --list
uv run --project slice python slice/scripts/measure_plate.py --plate organic-3 --out results.jsonl
uv run --project slice python slice/scripts/measure_plate.py --fit results.jsonl
```

The script slices under the memory watchdog with a ceiling of 7,168 MB
(`limits.MEASURE_STOP_MB`, *proposed*: above the hosted ceiling's 6,000 MB by more than the
502 MB Orca can rise between two readings) and a time limit of 1,800 s
(`limits.MEASURE_MAX_SECONDS`, *proposed*: far past the time limit it is there to set), each
changed with `--stop-mb` and `--time-limit`, and records a plate stopped at the first as
`over` and at the second as `timeout`.

### Measuring on the slice container

Built in phase 3 (the method, and one series measured on Railway on Sat 2026-12-05;
setting the figures from it is [to be built](#phase-3-hosted-on-railway)).
[D46, D47, D48, D49, D50] The memory ceiling, the time limit and the two models are set
from plates of rising weight sliced on the slice container itself, since every figure so
far is from aarch64 machines and plates under 2,600 MB. One command, run inside the running
slice container on Railway (from a shell `railway ssh` opens in it, as root), measures them:

```
/app/slice/container/as-the-service.sh measure --out /work/measured.jsonl
```

(`as-the-service.sh measure` is `scripts/measure_plate.py --series --work /work` as the
slice service, so Orca runs as its own user, as in use.) For each plate of `SERIES`, in
order of rising weight, it prints one JSON line with Orca's peak memory (`peak_mb`, the
watchdog's reading), elapsed time (`seconds`) and processor time (`cpu_s`, user and system
from `wait4`), with the plate's instances, triangles, volume, supports, the models'
estimates (`estimate_mb`, `expected_s`), the sliced file's bytes and the verdict, and
appends it to `--out`. `SERIES`: the six reference plates measured before (312 to 915 MB on
an aarch64 machine), then the organic body alone in the middle of the plate scaled by 1.5,
2, 2.5 and 2.8 (1,573 to 10,231 cm³; at 2.8 it is 308 x 252 x 280 mm, the largest the plate
takes with its margin), and the largest with supports on: by the memory model's 0.5 MB a
cm³ for this body, about 800 to 6,600 MB. It stops after the first plate stopped at the stop
rule, since every heavier one would be too. Each plate runs to its end, one at a time, in a
folder of its own under `/work` removed after it; nothing else should be slicing meanwhile
(see [Orca as a Unix user of its own](#orca-as-a-unix-user-of-its-own)), and the slice
container's memory limit in Railway must allow the stop rule's 7,168 MB beside the slice
service. `measure_plate.py --fit measured.jsonl` then refits the memory model.

The whole series runs in about three and a half minutes on Railway, longer than a
`railway ssh` session should be trusted to stay open, so it is started detached there and
its log read afterwards:

```
railway ssh --project <project id> --environment <environment> --service <slice service> -- \
  'setsid nohup /app/slice/container/as-the-service.sh measure --out /work/measured.jsonl \
     > /work/measure.log 2>&1 < /dev/null &'
railway ssh ... -- cat /work/measure.log        # one JSON line per plate as each ends
```

**Measured on Railway**, Sat 2026-12-05 18:11 to 18:15 PT, in the slice container deployed
for the trials in the Railway project's `staging` environment (the service runs in
`production`; x86_64, AMD EPYC 9655P, 8 processors seen by `nproc`, no processor
quota in the cgroup, `memory.max` 8,000,000,000 bytes), the pinned Orca 2.4.2 as its own
user, nothing else slicing ([the slice-image record](../docs/orchestration/phase-3/records/slice-image.md)):

| Plate | Instances | Volume (cm3) | Supports | Peak (MB) | Estimate (MB) | Seconds | Processor (s) | Expected (s) | Sliced file (MB) |
|---|---|---|---|---|---|---|---|---|---|
| mechanism | 9 | 268.5 | off | 317 | 461 | 4.0 | 14.9 | 6.3 | 1.1 |
| organic-1 | 1 | 466.1 | off | 346 | 632 | 4.7 | 13.3 | 5.1 | 3.9 |
| organic-2 | 2 | 932.2 | off | 577 | 1,094 | 8.1 | 26.4 | 9.2 | 6.7 |
| full-small | 25 | 554.6 | off | 779 | 791 | 14.2 | 51.3 | 14.2 | 5.4 |
| organic-3 | 3 | 1,398.2 | off | 798 | 1,556 | 14.5 | 46.9 | 13.2 | 9.4 |
| organic-3-supports | 3 | 1,398.2 | on | 971 | 2,179 | 12.6 | 46.7 | 17.2 | 10.1 |
| organic-x1.5 | 1 | 1,573.0 | off | 606 | 1,722 | 10.3 | 24.8 | 13.9 | 7.6 |
| organic-x2.0 | 1 | 3,728.6 | off | 1,034 | 3,846 | 14.2 | 35.2 | 31.2 | 12.7 |
| organic-x2.5 | 1 | 7,282.5 | off | 1,598 | 7,346 | 17.2 | 45.6 | 59.6 | 19.8 |
| organic-x2.8 | 1 | 10,231.4 | off | 2,031 | 10,251 | 23.2 | 60.6 | 83.2 | 25.0 |
| organic-x2.8-supports | 1 | 10,231.4 | on | 2,562 | 14,351 | 29.8 | 81.5 | 108.2 | 27.6 |

Every plate finished (`ok`); none reached the stop rule, so the series ran to its end. The
six reference plates peak within 7 percent of their aarch64 figures above (the first
table of "The memory model") and take 1.2 to 1.8 times as long; Orca kept 2.4 to 3.7 of
the 8 processors busy on average (processor time over elapsed). The scaled body costs 0.2
to 0.4 MB a cm3, falling as it grows, not the 0.5 the series was planned on, so its
heaviest plate, the largest body the plate takes with supports on, peaks at 2,562 MB: the
series does not reach the hosted ceiling of 6,000 MB, and no plate between 2,600 and
6,000 MB has been measured on any machine. The memory model over-estimates the scaled body
three to six times and the time model up to 3.6 times; the refit
(`--fit` of these rows) and the figures it proposes are in the record, for whoever sets
them (see [To be built](#phase-3-hosted-on-railway)). Tests: `tests/test_limits.py`
`TestMeasurePlate` (a row through the slice with the stand-in Orca, with its times; the
stop rule and the time limit above the hosted ones; a stop at each; the series of rising
weight stopping after the first `over`; the command line writing the rows).

## Progress, cancellation and cleanup

`jobs.JobPool` runs `max_running` slice jobs at a time (`PENGUIN_SLICE_MAX_RUNNING`, one),
with at most `max_queued` waiting (`PENGUIN_SLICE_MAX_WAITING`, four); a further one is
refused with `slice.busy` (see
[A plate's slice jobs: repeats, replacement and the places](#a-plates-slice-jobs-repeats-replacement-and-the-places)).
Each slice job's latest progress report is kept with a `sequence` that rises by one with
every report; a follower that connects late gets it at once.

**A comment line on a quiet progress stream.** Built in phase 3
([Report progress](README.md#report-progress)). [D60, D300] Railway closes a request after
five minutes without data and Cloudflare after 125 seconds, so when `jobs.WAIT_S` (15 s)
passes with no new report `JobPool.follow` yields `jobs.KEEP_ALIVE` and the progress
stream sends the comment line `: keep-alive` and a blank line (`web.KEEP_ALIVE_LINE`),
never the same report again; a client passes over it
([the contract](../contracts/slice-http-interface.md#get-slicesjobevents--the-progress-stream)).
The front server of phase 2 already passes comment lines over and drops a report whose
`sequence` it has seen, so either version works with the other. Tests: `tests/test_jobs.py`
`test_a_quiet_stream_sends_a_keep_alive_and_never_repeats_a_report`,
`test_a_new_report_follows_the_keep_alive`; `tests/test_web.py`
`test_a_quiet_stream_sends_a_comment_line_and_no_repeated_report` (the wait injected as
`jobs.WAIT_S`).

The stages, in order:

| Stage | Words | Fraction |
|---|---|---|
| `queued` | Waiting for the slicer | none |
| `building_plate` | Building the plate | none |
| `slicing` | Slicing the plate | none |
| `loading` | Loading the plate | Orca's |
| `preparing` | Preparing to slice | Orca's |
| `slicing_mesh` | Slicing the parts into layers | Orca's |
| `generating_walls` | Generating walls | Orca's |
| `generating_infill` | Generating infill | Orca's |
| `generating_supports` | Checking and generating supports | Orca's |
| `optimizing_toolpath` | Optimizing the toolpath | Orca's |
| `generating_gcode` | Generating G-code | Orca's |
| `exporting` | Writing the sliced file | Orca's |
| `reading_result` | Reading the sliced file | none |

`slicing` is the slice service's own: it is sent the moment Orca has started, before Orca
says anything, so an Orca whose pipe stays silent (one stalled while loading, or a new
release that changes `--pipe`) is not shown as still building the plate. Orca's own
messages then refine it. Checking the parts happens before a slice job exists, when the
plate configuration arrives. Every report carries `elapsed_s` and `expected_s`, the time
model's estimate from the plate's volume, instances and supports
(`limits.estimate_seconds`), and every `slice_job` log line of the slice job carries
`expected_s` too (`PlateConfiguration.describe`). No user interface shows `expected_s`
([the contract](../contracts/progress-report.md#a-slice-jobs-reports), the owner's feedback
on the phase 2 review, item 15); it is kept to fit a better estimate in phase 3. Tests:
`tests/test_jobs.py` `test_the_seconds_expected_stay_in_every_report_and_every_log_line`,
`tests/test_web.py`
`test_the_seconds_expected_are_in_every_report_and_every_log_line_of_the_slice_job`. The final states are `done`, `failed` (with the error report)
and `cancelled` (ended early, with `cancel_reason`). A `cancelled` report keeps the `stage`
and `stage_label` it was ended at, as
[the contract's example](../contracts/examples/progress-report-replaced.json) does; a
`done` or `failed` one carries no stage.

**How many are ahead.** Every `queued` report carries `ahead`
([the contract](../contracts/progress-report.md#fields)): the slice jobs running and those
waiting before it, over every user key, in the order they were accepted, which is the order
they run: each `JobPool.submit` gives the executor one task, `JobPool._run_next`, which
starts the oldest waiting slice job rather than its own, so two submits that reach the
executor in the other order (it is called outside the pool's lock) still run in the order
accepted, and starting a slice job changes no count ahead. A task whose own slice job was
ended while waiting runs the next one, or nothing. A running slice job that is being
stopped counts as running, since it still holds the one Orca until Orca is gone. Whenever a
slice job ends, whether it ran or waited, the pool works out `ahead` again for every waiting one
(`JobPool._refresh_ahead`) and sends a new report (`sequence` plus one) to each whose count
changed, and to no other. No report but a `queued` one carries `ahead`. With one running and
four waiting, the waiting ones report 1, 2, 3 and 4; when the running one ends the first
reports 0 and the last 3, and when the first starts the last stays at 3. The stage words stay
("Waiting for the slicer").

**Ending a slice job early.** `JobPool.cancel(job, reason)` ends a slice job early with one
of `jobs.CANCEL_REASONS`, which its `cancelled` report carries as `cancel_reason` and its
`cancelling` and `cancelled` log lines as `cancel_reason` too: `replaced` (the same plate's
later slice job, see below), `shutdown` (a waiting one at `JobPool.stop`, the running one at
`JobPool.shutdown`) or `requested`
(`DELETE /slices/<job>`, kept as built, which no component of PenguinSlicer sends). A slice
job keeps the first reason it was given. A worker that ends with `SliceCancelled` without
the pool having asked (which nothing does) is reported with `requested`, so a `cancelled`
report never lacks its reason; no other report carries one. A queued slice job is ended at
once. A running one that is still
writing its plate 3MF (`building_plate`) stops at the next object it writes: the write
looks at the stop before each part's mesh and each instance's object, and once it is set
ends with `cancelled`, never starts Orca, and its files are removed; the same holds for a
replacement and a shutdown during the write. On the largest plate (150 instances of a hub
at `MAX_PART_TRIANGLES`, one part or 25), `cancelled` came 0.05 to 0.17 s after the
`DELETE`, at any moment of the 24 to 28 s write. Orca is also never started for a slice job
whose stop is already set (`slicer._run_orca` looks first). A running one whose Orca has
started is reported
`cancelled` only after its Orca and every child are gone, or `failed` when it had already
failed (a watchdog stop or a timeout asked first is the one reported, and so is a crash or
someone else's kill that ended Orca before the cancel's SIGTERM could). Ending a slice job
early before its final report always discards the sliced file, even one Orca finished at
the same instant (a replaced slice is of a plate that has since changed; the `cancelled`
log line names the file in `file_discarded`); ending a finished slice job changes nothing
and answers `finished`; an unknown slice job answers `unknown`; ending one twice answers
`cancelling` twice and is logged once.

**Going on without its page.** Once accepted, a slice job runs to its end whether or not
anything follows its progress stream: following one, or ceasing to, changes nothing about
it (`JobPool.follow` counts no followers), and the sweep only drops expired records. A slice
whose user never returns holds the one Orca until it ends, which the time limit bounds; the
front server follows every unfinished slice job itself and collects its sliced file.
[D95, D96, D297]

**Cleanup.** Scratch folders are removed on every way out (success,
failure, timeout, cancel); at start the HTTP interface removes the scratch of any process
that is no longer running (`scratch.clean_stale_scratch`: the folder name carries the
process id and its start time, so a reused process id is not mistaken for the living one).
A running slice job's record never expires.

**Remembered for two hours; the sliced file deleted once stored.** Built in phase 2
([Go on without the page](README.md#go-on-without-the-page)).
A final slice job's record, with its `plate_id` and `submission_id`, is kept for two hours
(`jobs.RECORD_TTL_S`, 7,200 s) after its final report, with the moment it ended on the wall
clock (`ended_at`, see "The list of slice jobs" below); the sweeper
(`JobPool.start_sweeper`, every `SWEEP_INTERVAL_S`, 10 s) drops it at 7,200 s with its
folder, and a repeat of its submission is recognised for as long. A sliced plate's job gives
up its hold on its parts as soon as the plate is sliced (`web.slice_worker` removes its
`parts/`), so only its sliced file stays. Once the front server has stored the sliced file it
says so with
[`DELETE /slices/<job>/file`](../contracts/slice-http-interface.md#delete-slicesjobfile--stored-delete-your-copy):
`JobPool.delete_file` marks the record and the route deletes the slice service's copy at
once, answering `200` `{"job", "file": "deleted"}`
([the contract's example](../contracts/examples/slice-http/file-deleted.json)); the record
stays until it expires, its progress report is still served, and the file and the summary
answer `slice.file_gone` (HTTP 410). A second delete answers as the first, as does a delete
on a slice job that ended without a sliced file; a delete on a slice job waiting or running
is `slice.not_ready` (HTTP 409); on an unknown slice job or another user key's,
`slice.unknown_job`. A file the disk refuses to remove is logged
(`slice_file_delete_error`) and goes with the folder when the record expires; the delete
still answers `200`. A sliced file never collected goes with its record. The fake clock of
the tests moves both the pool's clock and the sweeper's intervals (`helpers.ManualTicks`),
so no test waits a duration (tests: `tests/test_jobs.py` `TestRememberedForTwoHours`,
`TestSweeperAndShutdown`; `tests/test_web.py` `TestTheSlicedFileOnceStored`).
[D90, D100, D298, D299]

A stop (`JobPool.stop`) ends every waiting slice job and refuses new ones; shutdown
(`JobPool.shutdown`, a second stop and the end of `serve`) cancels every slice job and waits
for every worker (see [Asked to stop](#asked-to-stop)).

**The list of slice jobs.** Built in phase 2
([Go on without the page](README.md#go-on-without-the-page)).
[`GET /slices`](../contracts/slice-http-interface.md#get-slices--every-slice-job) answers
`200` `{"slices": [...]}` (`JobPool.listing`): every slice job the slice service process
remembers, waiting, running or ended, of every user key, in the order accepted, each entry
`job`, `user_key` (as the request carried it), `plate_id`, `submission_id`, `progress` (its
latest report), `file_on_disk` (`true` while a done slice job's sliced file has not been
deleted by `DELETE /slices/<job>/file`; `false` before it is done and for one that did not
end `done`) and `ended_at` (the wall clock's moment of its final report, RFC 3339 in UTC to
the second, `null` while it waits or runs; the pool's `wall_clock`, `time.time` unless a
test gives its own). It answers for the whole slice service, so the user key is not looked
at, and a newly started process answers an empty list. A restarted front server uses it to
find the slices it must still follow or collect, and takes `ended_at` as the sliced file's
`slice_ended_at`. Tests: `tests/test_jobs.py` `TestTheList` (a queued, a running, a done, a
failed and a cancelled slice job, the three ended with the fake clock's moments; an empty
pool; a deleted file not on disk; an expired slice job gone) and `tests/test_web.py`
`TestTheListOfSliceJobs` (the shape of
[the contract's example](../contracts/examples/slice-http/slices-list.json), a new process's
empty list). [D296]

**The log.** One JSON line per slice job transition (`queued`, `running`, `cancelling`,
`done`, `failed`, `cancelled`, `file_deleted`, `expired`), `{"event": "slice_job", ...}`, carrying the job
id, the user key (cut to 200 characters), the `plate_id` and `submission_id`, the printer,
filament, process, overrides and whether supports are on, the memory and time estimates,
every part with its hash, units, triangles, size, volume, watertightness, shells, open
edges and warnings, every instance with its name, orientation or rotation, angle and position, and on
a final state the error code, the error report's detail, Orca's reason, Orca's peak memory
(and `memory_note` when a delivered slice's peak passed the ceiling, `stop_note` when a
stop reached Orca after its sliced file was complete, `cancel_reason`, and
`file_discarded` when a cancel threw away a finished sliced file), Orca's wall time and
the slice job's wall time. The log sink is called through `jobs.SafeLog`, the one place a
failing sink (a closed or broken stderr under `serve`) is caught: the failure is counted
(`JobPool.log_failures()`; the health route does not show it, since it reads nothing) and
never changes what a slice job or an answer does. A plate configuration refused before
any slice job exists for it leaves one line too, with `"state": "refused"`: every answer of `POST /slices` that
is not 202 (no user key, a check that refused it, parts missing from the part store, a body
that is not JSON, is multipart or is too large, a full queue, a full disk while its parts
are held, a work folder that cannot be written, a bug) carries `user_key`, `http_status`,
`error_code`, `error_detail`, `parts` (each part's key, name, `sha256` and `units`, as the
plate configuration named them, when it could be read) and `bytes` (its Content-Length).
Every upload of a part leaves one line, `{"event": "part_upload", ...}`, with `state`
`stored`, `stored_again` (the same bytes again) or `refused`, the `user_key`, `units`,
`bytes`, `http_status`, and the `sha256`, triangles, size and warning codes of a part kept
or the `error_code` and `error_detail` of a refusal. A request without the user key, and a
request about another user key's slice job, leave a line `{"event": "slice_http_refused",
...}` with the path, the job, the user key, the status and the code. So does every other
answer of 400 or more that wrote no line of its own (`web.create_app`'s `refused_line`,
from its `after_request`): a path or method not offered (`slice.bad_request`), a slice job
that does not exist (`slice.unknown_job`), a sliced file or summary not ready, cancelled,
failed or gone, and `GET /log` with a bad `after`, each with `method`, `path`, `job` (the
path's, or `null`), `user_key`, `http_status`, `error_code` and `error_detail`. With
werkzeug's access lines dropped under `serve`, this line is such a refusal's only trace.
Tests: `tests/test_web.py` `TestEveryAnswerIsAnErrorReport`
(`test_a_path_or_method_not_offered_leaves_a_line`,
`test_a_slice_job_that_does_not_exist_leaves_a_line`,
`test_every_other_refusal_leaves_one_line`,
`test_an_answer_that_wrote_its_own_line_writes_no_second`) and `tests/test_serve_stop.py`
`test_the_output_is_json_lines_only_with_no_access_lines`. A repeated submission
leaves one line `{"event": "slice_repeat", ...}` with the `job` it was answered with, the
`user_key`, `plate_id`, `submission_id`, `http_status` 202 and that slice job's `state`. No
payload, path of the caller or environment variable is logged.

**The log's lines for sizing.** Built in phase 3 ([The log](README.md#the-log)). [D188,
D190, D308, D309]

- **The line that accepts a slice job** (`queued`) carries how many slice jobs were
  running or waiting before it (`ahead`, the count its first progress report gives), so
  that the log shows whether a slice job queued behind another; with `waited_s` below it is
  what the front server's log report `slicing` reads.
- **The line that ends a slice job** (`done`, `failed`, `cancelled`) also carries how long
  it waited before it ran (`waited_s`; for one ended while waiting, until it ended), the
  bytes of each part (`parts.<key>.bytes`), the number of parts and of instances
  (`part_count`, `instance_count`), the bytes of the sliced file (`sliced_bytes`), Orca's
  processor time (`orca_cpu_s`, user and system from `wait4`) and, on a failure too, Orca's
  wall time (`orca_wall_s`); every line of the slice job carries the time limit
  (`time_limit_s`) beside the memory ceiling (`memory_ceiling_mb`).
- **A near miss** writes, after that line, `{"event": "slice_near_limit", "level":
  "warning", ...}` for each limit a slice came near without reaching it: Orca's peak over
  80 percent of the memory ceiling (`limits.NEAR_LIMIT_SHARE`, *proposed*) and not over it,
  or Orca's wall time over 80 percent of the time limit and not over it; with `job`,
  `user_key`, `state`, `limit` (`memory` or `time`), `value`, `bound`, `share` and `unit`
  (`kB` or `s`). At 6,000 MB and 240 s that is a peak over 4,800 MB or Orca over 192 s. A
  slice over a limit is reported by that limit's own error, or its `memory_note`.
- **Once a minute** (`jobs.LOAD_LINE_INTERVAL_S`, *proposed*), `{"event":
  "slice_service_load", "memory_kb", "running", "waiting", "version"}`: the resident memory the slice
  service process and its Orcas hold together (`slicer.service_memory_kb`: its own and that
  of every process in the group of each of its children; `null` when unreadable), the
  slices running and waiting (`JobPool.counts`) and the slice service's version (phase 3,
  `PENGUIN_VERSION`, `null` when unset; the deploy check finds the slice
  service's release by it when the slice service was not deployed just now), from
  `JobPool.start_load_lines`, which `create_app` starts with the sweeper. Tests:
  `tests/test_jobs.py` (the line with a version and without), `tests/test_cli.py`
  `test_the_version_is_on_the_start_line_and_the_load_lines`.
- **Every exception and every refusal.** Each route's refusal and exception already leaves
  a line (above); an exception that reaches only the web server (one raised while a
  progress stream is written, for one) becomes `http_server_message` with its `traceback`
  (`__main__._ToTheLog`).

Tests: `tests/test_jobs.py` `TestTheLogsNewLines` (the count ahead at acceptance, the wait, the sliced file's bytes, a
peak over 80 percent of a ceiling the test sets, at the share and over the ceiling none, a
time past 80 percent of the limit on a failure, the once-a-minute line on the test's
ticks, a reading that fails), `tests/test_web.py`
`test_a_plate_configuration_is_sliced_and_its_file_fetched` (the final line's figures
through the HTTP interface), `tests/test_orca_runner.py`
`test_the_services_memory_is_its_own_and_its_orcas_groups`, `tests/test_cli.py`
`test_an_exception_the_web_server_caught_carries_its_stack_trace`.

**The log the front server collects.** Built in phase 2
([The log](README.md#the-log)). The slice service holds no credential to store its log, so
every line goes into a buffer in memory (`log_buffer.LogBuffer`, the log sink `create_app`
gives the pool and the routes, through `jobs.SafeLog`) from which the front server fetches
it with [`GET /log?after=<n>`](../contracts/slice-http-interface.md#get-logaftern).
`jobs.SafeLog` first reduces a line (`reduced_log.at_the_door`) unless its request, or the request that
submitted its slice job, came with `X-Penguin-Log: full`
([The record of a group](../contracts/slice-http-interface.md#the-record-of-a-group)); Sentry is given
the same line. A field a line gains is left out of the reduced one until `reduced_log.KEPT` names it.
Tests: `tests/test_reduced_log.py`. The buffer
numbers each line from 1 (`n`), stamps it with `time` (the wall clock, UTC, RFC 3339 to the
millisecond, `2026-11-27T22:13:05.412Z`) and `"component": "slice"`, puts those three first,
keeps a value JSON cannot hold as its words, keeps the most recent 10,000 lines
(`log_buffer.LOG_BUFFER_LINES`, *proposed* and settled at that figure), and passes each line
on to its sink: under `serve`, one JSON line on stderr, so a line dropped from a full buffer is
still in the process's output. The answer is `200` `{process, lines, dropped, more,
stopping}`: the lines numbered after `after`, oldest first, at most 1,000
(`log_buffer.LOG_ANSWER_LINES`); `process`, `p` and 8 random hexadecimal characters made when
the process starts, so that a restarted process, which numbers from 1 again, is told apart;
`dropped`, how many lines after `after` the buffer no longer holds; `more`, whether lines
remain after the last one in `lines`; and `stopping`, `true` once the slice service process
has been asked to stop (`JobPool.stopping`, read before the lines), on which the front server
asks again at once when `lines` holds any. Every ask is also a receipt: the buffer keeps the
highest `after` asked (`LogBuffer.received`) among those no greater than the highest `n` it
had handed out in an earlier answer. A larger `after` receives nothing: it is a cursor of
another process (the front server's first asking of a new process carries the previous
process's, and it asks again from 0 once it sees the changed `process`), and counting it
would let a process stopped before its first gathering exit believing lines it never sent
were gathered. And `LogBuffer.gathered` is true once it reaches the last
line (`LogBuffer.last_line`); `LogBuffer.when_gathered` tells its caller once, at that receipt
(see [Asked to stop](#asked-to-stop), step 5). `after` left out is 0; any run of ASCII digits is a whole number, leading zeros
dropped, and one of more than 18 digits (`web.AFTER_DIGITS`), past any line a process
writes, is read as eighteen nines; one that is not ASCII digits (`-1`, `+1`, `1.5`, `²`, empty)
is refused `400` `slice.bad_request` ("The slicer was asked for its log after a line that is
not a whole number."). The route answers for the whole slice service and does not look at the
user key. Every line about a request carries the user key the request carried (`user_key`,
cut to 200 characters, `null` on a request without one), and every line about a slice job its
`job`, a failed cleanup's (`slice_cleanup_error`) among them. A buffer or a sink that fails is
counted by `SafeLog` and never changes an answer; a buffer that cannot be read answers `500`
`slice.unexpected`. The front server adds the group as it gathers. Tests
(`tests/test_log_buffer.py`): lines in order and only those after the number passed; 1,001
lines over two answers with `more`; a full buffer that drops the oldest and counts them; the
time from the fake clock, the component and the user key of each request's line, over
uploads, submissions, a repeat, refusals and a slice job's transitions; a new process's new
`process` and numbering; a failing buffer that changes no answer; the shape of
[the contract's example](../contracts/examples/slice-http/log.json); `TestTheReceipt`: an
`after` that reaches the last line is the receipt and one short of it is not, a line written
after the receipt is still to be gathered, an `after` this process never handed out (3,
500 or eighteen nines on a buffer that has answered nothing) is no receipt and the asking
from 0 that follows gathers, an `after` past the lines handed out counts none of them, a buffer with no line is gathered, `when_gathered` told once, and the route's
`stopping` false before the stop and true after.

**Every line passes the Sentry sender too, and the front server routes none of them.**
`jobs.SafeLog` holds two lists of hooks, `prepare` and `after`, on which the slice service's
Sentry sender registers (`Sender.attach`, from `web.create_app`). Each call of the log runs
every `prepare` hook with the entry, then the sink (the buffer), then every `after` hook;
each is guarded on its own, so a hook that raises adds one to `SafeLog.failures`, as a
failing sink does, and the sink and the other hooks still run. They run holding the pool's
lock, so a hook never calls back into the pool and never reads or writes a file. The
`prepare` hook puts `incident` (12 lowercase hexadecimal digits, `secrets.token_hex(6)`) on
every line whose row can make a Sentry error, whether or not a limit then holds the error
back, so the line the front server gathers carries the same id as the Sentry error; and it
puts on `slice_service_load` the minute's `sentry_drops`, `route_faults` and `lines_held`
([the contract](../contracts/slice-http-interface.md#fields-the-sentry-sender-reads)). The
`after` hook routes the line ([The slice service's Sentry sender](#the-slice-services-sentry-sender)).
The front server gathers these lines into the log bucket as it always has and sends none of
them to Sentry: the slice service has already sent what it sends, so nothing is reported
twice. Tests: `tests/test_seams.py` (the two hook lists, the order, a hook that raises
counted and the line kept), `tests/test_sentry_incident.py` (`incident` on the line in the
buffer `GET /log` serves and on the error, on a held line too, and on no line that makes no
error).

### The slice job's lines for Sentry

Built Wed 2026-12-16 ([the design, "Long work"](../docs/specs/2026-12-15-sentry-design.md#long-work-start-progress-and-finish);
[the contract's fields](../contracts/slice-http-interface.md#fields-the-sentry-sender-reads)).
A slow, stuck, failed or lost slice is to be understood from its slice job's lines alone,
so the pool writes, beside the `slice_job` lines above, the figures the Sentry sender turns
into the slice job's start, progress and finish lines. Every one of them is first a line of
the log, so the log bucket holds them whole.

- **The start figures,** on every `slice_job` line of an accepted slice job from `queued`
  on, since they are in its description (`PlateConfiguration.describe`): `parts_bytes` (the
  sum of the parts' bytes in the part store), `plate_bytes` (the plate configuration's
  Content-Length, added to the description by `web.py`'s `_queue`), `printer_profile` (the
  catalog's printer profile name, else the profile file's own `name`) and `nozzle_flow` (from
  its `nozzle_volume_type`, through `print_config.NOZZLE_FLOWS`; `null` when it cannot be
  read, never a failure), `override_count`, `part_override_count` (the parts' own, for the log
  only) and `supports` (whether any part has them), beside today's `part_count`,
  `instance_count`, `filament`, `process`, `ahead`, `time_limit_s`, `memory_ceiling_mb`,
  `expected_s` and `estimated_peak_mb`.
- **The progress line,** `{"event": "slice_job_progress", ...}`, every `progress_s` seconds
  while the slice job is `running`: `job`, `user_key`, `stage`, `fraction` (Orca's, left out
  when none), `stage_s`, `elapsed_s`, and, from the memory watchdog's last reading,
  `memory_kb` (Orca's group's resident memory), `peak_rss_kb` (its peak so far) and
  `memory_share` (that peak over the memory ceiling, to three places). `progress_s` is
  `PENGUIN_SLICE_SENTRY_PROGRESS_S` (5 s), which `web.create_app` reads and hands to
  `JobPool(progress_s=...)`; a pool made without it takes `limits.DEFAULT_SENTRY_PROGRESS_S`.
  One timer at a time for each slice job (`jobs.PROGRESS_TIMER`, `threading.Timer`, a thread that
  never holds the process open; the suite's `progress_timers` fixture replaces it with timers the test fires),
  started when the slice job starts running and started again by each line it writes. The
  timer's call takes the pool's lock, and writes nothing once the slice job has left
  `running` or no longer holds that timer, and `_finish` cancels it: so no progress line
  follows a final line, even from a timer that fired as the slice job ended. A slice shorter
  than the interval writes none and loses nothing, since its final line has every stage's
  time. At 5 s the plates measured at Railway (4 to 30 s) write 0 to 5 progress lines, and a
  slice at the time limit of 240 s writes 48.
- **The watchdog's last reading.** Each slice job owns a `slicer.MemoryReading`, one
  attribute `last`, `(resident kB, peak kB so far)` or `None`. The pool hands it to the
  worker in its `JobContext` (`context.memory`, also carried by `context.progress`), and
  `slicer.run_process` finds it on the `on_progress` it is handed and writes each of the
  watchdog's samples into it. Only the watchdog's thread writes it and the progress line reads
  it without a lock: one attribute replaced whole, so a reading is at most one sample (0.25 s)
  old. With no memory ceiling there is no watchdog and the progress line carries no memory
  figure; the slice service always has a ceiling (2,000 MB by default, 6,000 MB at Railway).
- **The finish figures,** on the final `slice_job` lines (`done`, `failed`, `cancelled`):
  `stage_s`, an object of each stage reached and its seconds (`JobPool._progress` notes each
  change of stage on the pool's clock, a stage reached twice adds up, and the last is counted
  to the end); `failed_stage` on a `failed` line, the last stage before the final report;
  `exit_code` (Orca's exit code) or `signal` (the signal's name, `SIGSEGV`), from
  `slicer.SliceError`, left out when Orca did not run; `orca_sentence` on a `failed` line
  whose error report carries one; and `memory_share` (Orca's peak over the memory ceiling)
  and `time_share` (Orca's wall time over the time limit), to three places, over 1 past the
  bound, left out when the figure or the bound is unknown. On the two failures about a gap
  (`slice.empty_layers`, `slice.empty_layers_with_supports`) `orca_reason` now also holds the
  debug log's warnings, joined as for Orca's general failure, the sentence and the detail
  unchanged.

A line carries no `error_kind`: the Sentry sender works out each `error_code`'s kind from
the one table of kinds, `errors.SERVICE_CODES`, when it builds the Sentry line or error.

Tests: `tests/test_jobs.py` `TestProgressLines` (a slice job of 12 s writes progress at 5
and 10 s and none after its finish; one of 3 s writes none and its final line has every
stage's time; a stage reached twice adds up; the default interval; a slice job ended while
waiting has no timer and no stages), `TestStageFiguresOnTheFinalLines` (`stage_s` on the
three final lines only, `failed_stage` on a failed one only, the shares and their absence,
`exit_code` and `signal`), `TestTheStartLinesFigures`; `tests/test_slicer.py`
`TestHowOrcaEndedOnTheFailure` and `TestTheWatchdogsLastReadingOnTheProgressLine` (three
readings give the last resident figure and the highest peak; no ceiling, no memory figure);
`tests/test_job_figures_failures.py`, the line-level half of the required failures through
the stand-in Orca: `slice.orca_failed` and `slice.empty_layers` with `orca_reason` holding
`result.json`'s `error_string` and `warning_message` and the debug log's warning, the stage
and `exit_code`; a crash on SIGSEGV with `signal`; SIGKILL to the stand-in's group,
`slice.orca_killed`; a `PENGUIN_SLICE_ORCA` naming no file, `slice.orca_missing` at the first
slice job; a read-only work folder, `slice.scratch_unwritable` with its cause; the time
limit met when the test fires `slicer.TIMER`, and a ceiling of 1 MB, each with its share
over 1.

### The slice service's Sentry sender

Built Wed 2026-12-16 ([the design](../docs/specs/2026-12-15-sentry-design.md), its
[details](../docs/specs/2026-12-15-sentry-design-details.md) and
[the plan](../docs/plans/2026-12-16-sentry-plan.md), unit C1;
[Sentry's kinds and attributes](../contracts/sentry-events.md)). The slice service sends its
own errors and log lines to the one Sentry project `penguinslicer`, which the front server
sends to as well. It is the slice service's first outside service. `sentry.py` is the only
module of `penguin_slice` that imports `sentry_sdk` (pinned at 2.78.0 in `pyproject.toml`),
and only its `_sdk_send_error` and `_sdk_send_line` call the library, through the module
variables `SENDER` and `LINE_SENDER`, which the fast suite replaces with `list.append` (the
fake sender, the fixtures `sentry_sent` and `sentry_lines`). Nothing has been sent to real
Sentry yet: what Sentry keeps, shows and mails is believed until the calibration run.

**The library, bare** (`sentry.init_sdk`, called only when a DSN is given):
`default_integrations=False` with the atexit integration alone and `shutdown_timeout=0`
(the one flush is the stop's), `auto_enabling_integrations=False`,
`include_local_variables=False`, `include_source_context=False`, `server_name=""`,
`attach_stacktrace=False`, `enable_logs=True`, `environment` `production` when the DSN is
required and `development` otherwise, `release` from `PENGUIN_RELEASE_COMMIT`, and its own
transport (`_CountingTransport`), which counts every error and log line the library loses
(a failed send, a full queue, a rate limit, a 429) and prints each as
`sentry: not sent: <reason> (<category>)`. `before_send` keeps only the allowed envelope's
keys (`EVENT_KEYS`, and in a frame only `FRAME_KEYS`), `before_send_log` only the seven keys
the batcher needs (`LOG_KEYS`), the library's own `sentry.*` attributes and the contract's
attributes (`kind` among them, the contract's `line_only`), each passed through the
replacement again. No excepthook, threading, logging or
web framework integration: what the library would catch by itself comes to the gate
instead (below). With no DSN the library is never started, and the gate, the records, the
ceilings and the counts run all the same; only nothing leaves.

**Made before the settings.** `serve` reads the Sentry settings first, then
`sentry.start(work, settings)` starts the library when there is a DSN, makes the process's
`Sender` on the work folder and installs its excepthooks; only then does `create_app`
read every other setting. `create_app(..., sentry=sender)` calls `sender.start(log)`, which
registers on `SafeLog`'s hooks, reads the record of running a previous process left (below)
and writes this process's. An application made without `serve` (the fast suite's) makes a
`Sender` of its own on the work folder, with the gate and the record of faults sent but no
record of running.

**A failure at start** (`Sender.start_failed`). A setting `create_app` refuses
(`limits.SettingError`) is one error, title `Slice service failed at start: <setting>
(slice service)`, the setting being the first `PENGUIN_…` name in the message (else
`start`), fingerprint `[slice, start_failed, <setting>]`, carrying the message as `detail`.
The record of faults sent is written at once when the work folder exists, then one flush of
at most `SENTRY_FLUSH_S` (1 s), then `serve` prints the message and exits 2 as before. So a
slice service refused at every start sends one error, then repeat lines, where the work
folder survives, and at most one error each of Railway's ten restarts where it does not. A
refused Sentry setting is not sent. **A start-up slice that failed**
([The start-up slice](#the-start-up-slice)) is the same kind of failure at start: its line
`slice_service_start_failed` with `what` `start_slice` (and no `setting`) is one error, title
`Slice service failed at start: start_slice (slice service)`, fingerprint
`[slice, start_failed, start_slice]`, carrying `code`, `error_kind`, `error_detail`,
`orca_reason`, `exit_code` or `signal`, all names the contract's kind `error` already holds;
the process does not exit, so the library sends it in its own time.

**The rows** (`sentry.ROUTES`, every event the slice service writes; the design details'
table "The slice service's rows"):

| Event | In Sentry |
|---|---|
| `slice_job` `queued` | The slice job's start line: kind `run`, `event` `start`, `run` and `job` the slice job's id, `work` `slice_job`, with the start figures |
| `slice_job_progress` | A progress line: `run`, `event` `progress`, `outcome` `running` |
| `slice_job` `done`, `failed`, `cancelled` | The finish line: `run`, `event` `finish`, `outcome` `ok`, `failed` or `stopped`, `duration_s` (the wait and the slice job's wall time), with the finish figures. A `failed` whose code is of the service's kind is also an error, `Slice job failed inside the service: <code> (slice service)`, fingerprint `[slice, <code>]`, carrying the same fields |
| `slice_job` `running`, `cancelling`, `file_deleted`, `expired` | Nothing (the progress lines carry the running slice job) |
| `slice_job` `refused`, `part_upload` `refused`, `slice_http_refused` with a code of the kind "can act on" and a user key | A line `user_failure`, warning; `slice.busy` also the early warning `slice-queue-full`. A refused upload's line drops `error_detail`, which may quote the upload's first bytes |
| `slice_http_refused` with `slice.unknown_job`, `slice.not_ready`, `slice.file_gone` or `slice.bad_request` (`ROUTINE_CODES`) | A line `routine`, info: answers of ordinary work after a restart or with two front servers at a deploy, never an error |
| The same three events with any other code of the service's kind | An error, `<Request or Upload> failed inside the service: <code> (slice service)`, fingerprint `[slice, <code>, <subject>]`; `slice.unexpected` with an exception's fields is an unexpected failure (below) |
| `slice_http_error`, `http_server_message` with a traceback, `slice_sweeper_error`, `slice_cleanup_error`, `slice_file_delete_error`, `slice_service_orca_not_gone`, `slice_service_lines_not_gathered`, `unexpected_exit`, `thread_failed` | An error: with an exception's fields, `Unexpected failure: <class> in <innermost function> (slice service)`, fingerprint `[slice, <class>, <file>, <function>]`; without, `<work> failed: <event> (slice service)`, fingerprint `[slice, <event>, <subject>]`. Within its slice job's limit when the line names one |
| `slice_service_start_failed` | Slice service failed at start (above): a setting refused, or the start-up slice failed |
| `slice_service_start_slice` | A line `container`, info (the start-up slice sliced, or stopped) |
| `slice_service_restarted` | Slice service restarted without a stop (below) |
| `slice_near_limit` | The early warning `slice-near-limit`, once while it stands for each limit (`memory`, `time`), `limit` the bound |
| `slice_service_load` | Nothing but the early warning `memory-high` when the memory held passes 75 percent (`MEMORY_HIGH_SHARE`) of the slice container's limit, read from the cgroup's `memory.max` (`sentry.memory_limit_kb`; none when unreadable or `max`) |
| `slice_service_started`, `slice_service_stopping`, `slice_service_stopped` | A line `container`, info |
| `slice_service_answers_cut`, `running_record_unreadable` | A line `container`, warning |
| `slice_repeat`, `part_upload` `stored` and `stored_again` | Nothing |

An event with no row is sent nowhere and counted (`unrouted`); `tests/test_sentry_routes.py`
reads `penguin_slice` with `ast` for every literal event and fails naming one with no row,
which keeps that count at 0.

**A placement failure is never a Sentry error** (the plan's decision 22): a part that does
not fit or instances too close is the user's situation. For the eight placement codes
(`PLACEMENT_CODES`: `slice.part_too_large`, `slice.placement_off_plate`,
`slice.placement_too_tall`, `slice.placement_too_close`, `slice.orca_too_close`,
`slice.crosses_edge`, `slice.left_off_plate`, `slice.rests_on_an_edge`) the finish line and
the `user_failure` line carry the code and the figures (counts, distances, sizes) and none
of `error_detail`, `orca_reason`, `orca_sentence`, `detail` or `message`, which name the
part or the instances. The log bucket keeps the whole line.

**A code's kind** (`sentry.error_kind`): `service` for a code of `errors.SERVICE_CODES` or a
code the table does not know, `user` for every other code of `errors.CODES`, and `user` for
`slice.part_missing`, whose usual case (with `missing_parts`) the user's page acts on. The
kinds are those of [the error report's table](../contracts/error-report.md#every-code-and-its-kind),
which `contracts/scripts/check_user_words.py` holds the two tables to.

**The gate** (`Sender._gate`), the one place an error or a log line is built, in this order:

1. **The never fields** are dropped by name at any depth before the row reads the line
   (`NEVER`): part and instance names and every field that holds them (`parts`,
   `instances`, `part`, `instance`, `other_instance`, `missing_parts`, `name`, `file`,
   `picks`, `where`), geometry and contents (`size_mm`, `volume_mm3`, `triangles`,
   `sha256`, `body`), secrets, headers and query strings, and the fields that name a whole
   serial number or an address. In `frames` only `file`, `line` and `function` are kept.
2. **Only the contract's attributes** are kept: the common ones (`component` `slice`,
   `code_or_event`, `subject`, `release`, `version`, `user_key`), the kind's own
   (`KIND_ATTRIBUTES`) and, on a run line, the slice job's figures (`RUN_FIGURES`). Every
   log line also carries `kind`, its kind's name, and its body leads with it. `subject` is a
   route's method and template from the fixed `SUBJECT_PATTERNS`, a fixed prefix, `other`, or
   the event's name, never free text.
3. **The replacement,** in every string, the title and the fingerprint included: the DSN and
   its key by `[removed]`, and every address by `[address]`, by the rule the three senders
   share (`replace_addresses`, held by the cases of
   [contracts/examples/sentry-addresses.json](../contracts/examples/sentry-addresses.json)).
   The slice service holds no serial number or access code, so it has no other values in
   hand.
4. **Each free text is cut** at `SENTRY_TEXT_CHARS` (8,192), with `cut` true, after the
   replacement, so a value in hand across the cut never leaves in part; the log keeps it
   whole.
5. **The limits** (`Sender.decide`, then the ceilings).

Free text that quotes a part name (Orca's warnings, the slice service's account of a failure,
an exception's message) is sent: the design's known limit, but for the eight placement
codes above.

**One order for every limit** (`decide`), first match wins, against the record of faults
sent: a fault (its fingerprint joined by `|`) already sent and not new again is a repeat
line, at most one a minute a fault (`REPEAT_LINE_S`, 60), with `count` since the last and
`first_sent`, counted against no limit; a new fault whose slice job already made its error
(one error for one slice job) is a line marked `held`; past the day's share,
`SENTRY_ERRORS_PER_DAY` (10 a UTC day for each slice service process), a line marked `held`,
the first of the day also sending the one error `Sentry errors held: slice service reached
its 10 today (slice service)`; otherwise an error. A fault is new again when it has been
quiet seven days (`RETAIN_S`), when it was last seen before the release now running
started, when it has stood seven days since its last error (`RESEND_S`), or when it was held.
An early warning is sent once while it stands, remembered in the same record by the same
rules. The share is the slice service's own; it reads nothing of the front server's.

**The day's ceilings** on log lines, for each process and UTC day (`CEILINGS`):
`SLICE_RUN_LINES_PER_DAY` 4,000 start and finish lines, `SLICE_PROGRESS_LINES_PER_DAY`
17,280 progress lines (one slice running all day at 5 s), and `SLICE_OTHER_LINES_PER_DAY`
1,000 of every other line (user failures, routine answers, early warnings, repeats, held
lines, container lines). Each has its own count, so past the progress ceiling only progress
lines are held and a finish line is never lost to it. A line held is counted in
`lines_held`, and the first held of a ceiling that day is printed once
(`sentry: lines past <name> (<figure>) on <day>; held back`).

**The records,** in `<work>/sentry/`, which `service.clean_stale_scratch` leaves alone, each
written whole (a temporary file, then a rename) and never on a request's thread:

- **`sent.json`, the record of faults sent,** `{"format": 1, "day", "errors_today",
  "release_started": "<release>@<UTC ms>", "faults": {"<fingerprint joined by |>": {"first",
  "last", "sent", "held", "once"}}}`. Read when the `Sender` is made; one that cannot be read
  starts empty, and `release_started` is set when the release differs from the record's.
  Written when it changed, at most once a minute (`RECORD_EVERY_S`) by the load line's
  thread (the `after` hook on `slice_service_load`), and at once in an excepthook, at a
  failure at start and at the stop. A write that fails is printed once a minute at most and
  kept for the next. So a second process started on the same work folder reads the first's
  record, and a standing fault is a repeat line there.
- **`running.json`, the record of running,** `{"format": 1, "process", "release",
  "started_at", "refreshed_at", "jobs": [<slice jobs waiting or running>], "stopped_at":
  null}`, kept by `serve`'s sender only: written at start, after the previous one is read;
  at each slice job's `queued` and final line, by a short thread of its own
  (`slice-sentry-records`), since the hook runs under the pool's lock; with each load line,
  for `refreshed_at`; and with `stopped_at` after `slice_service_stopped`, on every way out
  of `serve` that writes that line.

**A restart without a stop.** A new process that finds a `running.json` with `stopped_at`
null writes `slice_service_restarted` (`previous_process`, `previous_release`,
`refreshed_at`, `jobs`, at most 50), which is one error, `Slice service restarted without a
stop: not seen since <time> (slice service)`, the time in Pacific (`HH:MM` on the same day,
`Ddd MM-DD HH:MM` otherwise), fingerprint `[slice, restarted_without_stop]`, naming the
slice jobs that process held. A record with `stopped_at` set gives none. One that cannot be
read is the line `running_record_unreadable` and is written over. On one machine the work
folder outlives the process, so the report comes. At Railway `/work` is no volume, yet it
outlives a process that is killed: the calibration run's `sentry-workfolder-check` ended the
process with SIGKILL on Wed 2026-12-16, the marker it had written in `/work` was there when
the service served again, and the new process sent the report (seen). A deploy starts a new
container with an empty `/work`, after a clean stop. A slice service process the system kills
outright sends nothing itself; the next process reports it, and the front server shows each
slice job it held as lost.

**The excepthooks** (`Sender.install_hooks`, by `sentry.start`): `sys.excepthook` writes
`unexpected_exit` and `threading.excepthook` writes `thread_failed` (with `thread`, the
thread's name), each with the exception's fields (`errors.frames_of`) through the log, so the
gate routes it; each then writes the record of faults sent at once, flushes for at most 1 s,
and hands on to Python's own hook. A thousand slice job threads raising the same exception
give one error, then repeat lines, never more than the day's share.

**The gate's own faults.** `route` catches every exception: it prints
`sentry: not sent: <class> building <event>` once a minute at most, counts `route_faults`,
and returns, so a fault of the sender never changes an answer, a slice job or a line in the
buffer. A send that raises is a drop, counted and printed. No send waits on Sentry inside a
request: the library sends from its own thread.

**The flush at the stop.** One flush of at most 1 s after `slice_service_stopped`
([Asked to stop](#asked-to-stop), step 6), one flush at a time (`sentry.flush`).

**`python -m penguin_slice sentry-test --mark <mark>`** (`sentry.send_test`), run in the slice
container by the deploy command's `sentry-hosted-test` for the calibration run: one error,
`Test error from the slice service (release <first 12 characters>) <mark>`, fingerprint
`[slice, test]`, and one `container` line, `Test line from the slice service (release …)
<mark>`, both through the gate with no limit, with the DSN's key and a documentation-range
address (`192.0.2.10`) planted in their `detail`, which must arrive replaced. It writes no
record, so the calibration run moves no share. It flushes for at most 10 s
(`TEST_FLUSH_S`), prints `sentry-test: sent one error and one line marked <mark>; dropped
<n>`, and exits 0, or 1 on a drop; with no DSN it prints `sentry: not sent: no DSN` and
exits 1; a refused Sentry setting exits 2.

**Tests** (`make -C slice test`, against the fake sender, but the envelope and subprocess
tests): `tests/test_sentry_imports.py` (only `sentry.py` imports `sentry_sdk`, and no other
code captures); `tests/test_sentry_routes.py` (every literal event has a row);
`tests/test_sentry_rows.py` (each row, the placement failures without their texts and with a
planted part name in each of those fields, a route patched to raise
`KeyError("PLANTED-PART-7f3a")`, the sweeper patched to raise); `tests/test_sentry_incident.py`;
`tests/test_sentry_threads.py` (1,000 threads named `orca-memory`, the same message and 1,000
different ones); `tests/test_sentry_decide.py` (the order of limits on a moved clock, the
slice job's limit, a second process on the same work folder); `tests/test_sentry_record.py`;
`tests/test_sentry_running.py`; `tests/test_sentry_gate.py` and `tests/test_sentry_planted.py`
(the never fields, the replacement of the DSN, its key and both address shapes on every path,
failing for each kind with the replacement off); `tests/test_sentry_titles.py` (under 100
characters); `tests/test_sentry_ceilings.py`; `tests/test_sentry_settings.py` (the
requirement with no hosted DSN exits 2 naming the DSN; `0` or unset starts with no library;
a DSN of neither form said once; `conftest.py` refuses a DSN that is not loopback, so the
suite never reaches Sentry); `tests/test_sentry_faults.py` (the router's fault, drops, a stuck
transport, no DSN); `tests/test_sentry_events_contract.py` (the slice service's kinds and
attributes equal [the contract's example](../contracts/examples/sentry-events.json) for
`slice`, both ways, read from `ROUTES` and the builders); `tests/test_sentry_envelope.py`
(the real library's envelope held to the allowed keys, through `tests/sentry_ingest.py`, the
fake ingest on loopback port 0); `tests/test_sentry_edges.py` (the hooks' own failures, a
record of another format or that cannot be written, the held error refused, a 429);
`tests/test_sentry_process.py`
(subprocesses of `serve` with the fake ingest: a hook that raises in the main thread is
received before the process exits and is in `<work>/sentry/sent.json`;
`PENGUIN_SLICE_TIME_LIMIT_S=abc` is received naming the setting, exit status 2; each waits on
the fake ingest's event behind a hang guard, never on a duration);
`tests/test_sentry_test_command.py`; and the join test J2,
`tests/test_sentry_slicer_failures.py`, the design details' table of required failures from
end to end (the stand-in Orca, the pool, `SafeLog` and its hooks, the gate, the fake sender):
for `slice.orca_failed`, `slice.empty_layers`, `slice.orca_crashed`, `slice.orca_killed`,
`slice.orca_missing` and `slice.scratch_unwritable`, one finish line with Orca's reason and
the slice service's account whole, and an error only for a failure of the service's kind,
carrying the same.

### A plate's slice jobs: repeats, replacement and the places

Built in phase 2
([Run one slice at a time, and let a few wait](README.md#run-one-slice-at-a-time-and-let-a-few-wait),
[A plate configuration submitted twice](README.md#a-plate-configuration-submitted-twice);
[The plate and the submission](../contracts/plate-configuration.md#the-plate-and-the-submission)).
[D97, D98, D295]

**The places.** One slice job running and four waiting (the settings
`PENGUIN_SLICE_MAX_RUNNING` and `PENGUIN_SLICE_MAX_WAITING`, their defaults
`limits.DEFAULT_MAX_RUNNING` and `limits.DEFAULT_MAX_WAITING`; four is the owner's figure,
Wed 2026-12-02) are the slice service's five places, counted
together over every user key: nothing limits
the slice jobs of one user key. A slice job holds a place from its acceptance until it ends
or is asked to end early; one being stopped holds none, though its Orca may run on for the
moment it takes to stop (it still counts in `ahead`). A plate configuration that finds every
place taken is refused `slice.busy` (HTTP 503, retryable, "The slicer is busy with other
plates.", remedy "Wait a minute and slice again.").

**The order.** `POST /slices` handles a plate configuration in this order:

1. **A repeat.** When the body is a JSON object whose `submission_id` is a string, and the
   user key and that `submission_id` are those of a slice job the slice service remembers
   (`JobPool.remembered`, for as long as the record lasts), the answer is 202 with that slice
   job, `{job, plate_id, submission_id, progress, part_warnings}` exactly as when it was
   accepted but with its latest progress report, before any check: it starts nothing,
   replaces nothing, takes no place and adds no report to the slice job. A refused submission
   started no slice job, so its value is not remembered and is checked afresh when it comes
   again. One `submission_id` under two user keys is two submissions.
2. **A stopping slice service** answers `503` `slice.stopping` before any check (see
   [Asked to stop](#asked-to-stop)).
3. **The checks**, as in [The plate configuration in its phase 2 form](#the-plate-configuration-in-its-phase-2-form).
4. **The parts held** in a new folder for the slice job (`slice.scratch_unwritable`,
   `slice.part_missing` as there).
5. **The pool decides, under its lock** (`JobPool.submit(..., plate_id, submission_id)`):
   first the repeat again, since two attempts of one submission can pass the first look
   together (`jobs.RepeatedSubmission`: the second's folder is removed and it is answered as
   a repeat); then a stopping pool (`jobs.Stopping`, `slice.stopping`, see
   [Asked to stop](#asked-to-stop)); then the places, counting
   as given up the place of every earlier slice job of the same user key and `plate_id` that
   is still waiting or running; then **the replacement**: each such earlier slice job is
   ended early with `cancel_reason` `replaced` (a waiting one at once, its files removed; a
   running one through its stop, reported only once its work has stopped, its sliced file
   discarded), and the new slice job is queued behind every other. So a user who slices a
   changed plate while every place is taken is accepted, and a plate configuration refused
   at any step, `slice.busy` included, ends nothing. A slice job is never ended early on
   account of another plate's or another user key's.

Tests (`tests/test_jobs.py` `TestReplacement`, `TestRepeat`; `tests/test_web.py`
`TestReplacementAndRepeat`, `TestStopDuringThePlateWrite`): a later plate configuration of
the same plate ends the earlier one while queued, while building its plate and while a
hanging fake Orca runs, each with `cancel_reason` `replaced` only once the work has stopped
(the fake Orca's process gone); another plate of the same user key and another user key's
same `plate_id` are untouched; with every place taken by one user key's slice jobs a changed
plate is accepted and another plate refused `slice.busy`; with the default places, five
slice jobs are accepted (one to run, four waiting with 1 to 4 ahead) and the sixth is
refused `slice.busy` (`tests/test_jobs.py`
`test_the_default_pool_takes_one_running_and_four_waiting_and_refuses_the_fifth_waiting`,
`tests/test_web.py`
`test_with_the_default_places_four_wait_behind_the_running_one_and_the_fifth_is_told_busy`); a repeat answers the first
attempt's slice job and leaves its sequence of reports unbroken, before any check and with
every place taken; a repeat after the first was refused is checked afresh; one
`submission_id` under two user keys is two submissions; a refused change leaves the earlier
slice job as it was; the race of two attempts at once.

## Modules

| Module | What it holds |
|---|---|
| `web.py` | The HTTP interface, the one way in, and the user key on every request |
| `service.py` | Checking a part on arrival; reading and checking a plate configuration, slicing it, the sliced file, scratch folders |
| `part_store.py` | The part store: the user keys' folders, the two hours, the limit on disk, a slice job's hold on a part, the units' scales |
| `errors.py` | The adapter from every exception to an error report, and every code |
| `plate.py` | Orientations, instance placement and the rules a placement must pass, the spacing rule decided on shadows |
| `mesh.py` | Reading a binary STL, the checks on its surface, the warnings, and a part's footprints |
| `shadow.py` | An instance's shadow for the spacing rule: a part's outline and anchors seen from above, and its triangles for whether a point lies in it |
| `plate_3mf.py` | The plate written as a 3MF for Orca, the sliced file's name, the name guard |
| `plate_configuration.py` | One checked plate configuration and its description for the log; the slice job's work on it (the plate 3MF, the Orca run, the name guard) |
| `print_config.py` | The profile choice for a printer type and nozzle, the plate needs, the table of filament profile names, the overrides written over the process profile and whether supports are on |
| `catalog.py` | The profile catalog loaded once: its grouped files, the offered list and its rules, the table of layers, a printer profile assembled for a flow, the process values worked out at start, and the answers of the catalog's routes |
| `catalog_routes.py` | `GET /settings-table` in formats 1 and 2, `POST /catalog/entries`, `GET /catalog/offered` |
| `profile_check.py` | The one check of profiles' changes and a plate's filament changes, `PRINTER_LIMITS`, one catalog filament's values |
| `profile_routes.py` | `POST /profiles/check`, `GET /filament-values` |
| `filament_build.py` | The slice job's own filament profile with the plate's filament changes |
| `settings_table.py` | The table of settings (`settings/table.json`, with `settings/classification.json`; the kept format 1 copy `settings/table-format-1.json`) and the check of the overrides against it |
| `slicer.py` | Everything that runs Orca or reads what it writes |
| `jobs.py` | The job queue: the places, progress reports with the count ahead, ending early and its reason, the replacement and the repeat, expiry, the stop, the log lines of the slice jobs; `run_beside`, the start-up slice on one of its places |
| `start_slice.py` | The start-up slice: the built-in plate through a slice job's own code, its time limit, its lines, and the health check's answer it decides |
| `log_buffer.py` | The log lines kept for the front server to collect, numbered, with their time and component |
| `__main__.py` | `serve`: the Sentry sender made first, the server on a thread of its own, the start-up slice started once it listens, the stop signals and the order of the stop with the flush; `sentry-test` |
| `limits.py` | Every cap, the memory and time models, the memory ceiling setting, Sentry's four settings, and the sentences that refuse them |
| `sentry.py` | The Sentry sender, the only module that imports `sentry_sdk`: the library started bare, the rows (`ROUTES`), the gate, the order of limits, the ceilings, the records in `<work>/sentry/`, the excepthooks, the failure at start, the restart without a stop and `sentry-test` |

## Error codes

Every code the slice service produces, in the order of the checks. `tests/test_errors.py`
produces each one on purpose, through the code that really raises it, and states the
sentence, remedy, action, retryable flag and evidence its report must carry.

**Two kinds.** Built Wed 2026-12-02 (the owner's feedback on the phase 2 review, item 21;
[the error report's contract](../contracts/error-report.md#two-kinds-of-failure)). Each code
is a failure the user can act on or a failure of the service, as the contract's table
"Every code and its kind" gives it. The failures of the service are `errors.SERVICE_CODES`:
`slice.no_user_key`, `slice.bad_plate_configuration`, `slice.profile_unreadable`,
`slice.bad_units`, `slice.scratch_unwritable`, `slice.orca_missing`,
`slice.orca_unstartable`, `slice.cancelled`, `slice.orca_crashed`, `slice.orca_killed`,
`slice.no_output`, `slice.unreadable_output`, `slice.no_gcode`, `slice.output_unwritable`,
`slice.unknown_job`, `slice.not_ready`, `slice.file_gone`, `slice.bad_request` and
`slice.unexpected`; and `slice.part_missing` when it has no `missing_parts`
(`errors.of_the_service`). For each of them `errors._report` gives the service's words,
`jobs.SERVICE_MESSAGE` ("Something went wrong inside PenguinSlicer.") and
`jobs.SERVICE_REMEDY` ("Tell PenguinSlicer developers what you were doing when it
happened."), and no `action`, and moves the slice service's own sentence, the one given in
the table below, to the head of the `detail`, before the evidence, so the log still tells
every failure apart (`jobs._default_error`, the fallback when an error report cannot be
made, gives the same). `retryable` keeps its value, so the wizard still offers Slice again
where trying again may help. The upload's remedies (`service.UPLOAD_REMEDIES`) are for the
failures the user can act on only. Every log line of a failure carries `error_code` and
`error_detail`, the whole detail: the slice job's `failed` line (`jobs.JobPool`), a
refusal's line at `POST /slices` and `POST /parts`, and `slice_http_refused` for any other
answer of 400 or more. Tests (`tests/test_errors.py`): every slice code has the kind the
contract's table gives it (read from the contract by its own check,
`contracts/scripts/check_user_words.py`); for every code, a failure of the service carries
exactly the service's words and no action and every other report holds no word of the
contract's "What a user never reads"
(`test_the_sentences_a_user_reads_say_nothing_of_the_inside`), and its log line holds its
code and its whole detail (`test_the_log_line_of_each_failure_holds_its_code_and_its_detail`);
[the contract's example of a failure of the service](../contracts/examples/error-report-service.json)
is what `slice.orca_killed` gives but for the evidence after the detail's first line.

| Code | Stage | When |
|---|---|---|
| `slice.no_user_key` | checking | A request about a part or a slice job without `X-Penguin-User-Key`, or with an empty one (HTTP 400): a fault of the front server's. |
| `slice.bad_plate_configuration` | checking | The plate configuration is not JSON (or nested too deeply to read), is a multipart body, has a field that is not listed, or a part or instance lacks a field or has a bad value (no `plate_id` or `submission_id` of 1 to 64 letters, digits, `-` or `_`; a part without a `sha256` of 64 lowercase hexadecimal characters or without `units` `"mm"` or `"in"`; an instance with both or neither of `orientation` and `rotation`, or a `rotation` that is not 4 finite numbers of length 1 within 1e-6; a part `name` over 200 characters; a `printer`, `filament` or `process` name over 200 characters) (HTTP 400); or the body is over `MAX_PLATE_CONFIGURATION_BYTES` (HTTP 413, refused before it is read). No sentence, detail or log line grows with what a caller sends: a value it shows is cut to 120 characters, and a bug's own words to 2,000. |
| `slice.too_many_instances` | checking | More than `MAX_INSTANCES` instances. |
| `slice.too_many_parts` | checking | The instances use more than `MAX_PARTS` different parts. |
| `slice.unknown_printer` | checking | The printer, or the printer type and nozzle it names with `nozzle_flow`, is not in the catalog: "The printer '…' is not one the slicer knows.", the detail "printer '…' is not in the catalog" or "printer '…' with nozzle_flow '…' is not in the catalog". In a problem of `POST /profiles/check`, "The printer … is not one the slicer knows." without the quotation marks. |
| `slice.profiles_not_offered` | checking | The filament or process is not in the catalog, does not fit the printer type and nozzle (the detail names which: "filament '…' and process '…' not offered for printer '…' with nozzle_flow '…'"), or is not the default set's. Or the printer does not take the build plate ("This printer does not take the build plate chosen."), or the filament does not support it ("The filament cannot be printed on the build plate chosen."). In a problem of `POST /profiles/check`, a catalog filament the catalog no longer holds: "PenguinSlicer no longer has the filament …". |
| `slice.bad_overrides` | checking | `overrides` is not an object, or names a setting the table of settings does not hold (programmatic, not offered, a filament or printer setting, a misspelling), or gives a value that does not fit its entry (see [Settings a plate configuration may replace](#settings-a-plate-configuration-may-replace)); the sentence names the first, the detail every one. Also Orca's return code -51, settings the table accepts that Orca refuses before it slices (a first layer higher than the nozzle is wide, for one): "The slicer cannot use these print settings together on this printer.", then "This plate changes First layer height and Sparse infill density from the profile." naming by their labels the settings whose values differ from what the process profile slices with (the process values worked out at the start for that set, `catalog.process_values`, which hold Orca's default where the profile file holds none, then the profile file for the default set's; the same number written otherwise, "0.240" for "0.24", is no change; `plate_configuration._same_value`; tests: `tests/test_errors.py` `TestSettingsOrcaRefuses`, exactly five named and a value in other words; a part's own changed setting is named "<label> for <part>") (at most `plate_configuration.CHANGED_SETTINGS_NAMED`, 5, *proposed*, then "and N more"), with the remedy "Put that setting back to the profile's value, and slice again." (or "one of those settings"; with none changed, "Choose other print settings, and slice again."); `action` `choose_profiles`, so the wizard offers Back to Settings. Orca's own reason, which its debug log alone holds ("got error when validate: Layer height cannot exceed nozzle diameter.", `slicer.LOG_VALIDATE_RE`), goes into the detail ("orca validate error: ...") and the log's `orca_reason`, never into the sentence: the contract lets Orca's words reach a user on the two failures about a gap only. |
| `slice.bad_filament_overrides` | checking | A plate's `filament_overrides` (HTTP 422, action `choose_profiles`, refused at the first problem, every one in the detail), or a profile's in a problem of `POST /profiles/check`, names a setting outside the table's `filament_settings` with a value no profile of the built-in default holds ("The filament setting … cannot be changed here."), gives a value that does not fit its entry, `nil` where it is not allowed, or, in a plate, one value for each flow (see [A plate's filament changes](#a-plates-filament-changes)). The remedy: "Change that setting to a value it takes, or back to the profile's, and slice again." |
| `slice.unknown_filament` | checking | `GET /filament-values` for a catalog filament the catalog lacks, or with no filament profile for that printer type and nozzle (HTTP 404): "PenguinSlicer does not have the filament … for this printer.", remedy "Choose a filament from the list.". |
| `slice.setting_past_printer_limit` | checking | Only in a problem of `POST /profiles/check` for one printer type and nozzle: a value past a limit of the printer profile the check holds (`profile_check.PRINTER_LIMITS`): "<setting> must be at most <limit> on a <model> with a <d> mm nozzle, not <value>.", remedy "Change that setting, or choose another printer.", action `choose_profiles` (see [The one check of profiles' changes](#the-one-check-of-profiles-changes)). |
| `slice.profile_unreadable` | checking | A profile file of the server's own (the catalog, a printer or process profile) is missing or not a profile; or its table of settings is ("The slicer could not read its table of settings.", HTTP 500 at `GET /settings-table`, `POST /catalog/entries` and `GET /catalog/offered`). |
| `slice.part_missing` | checking | Parts the plate configuration names are not in the part store under the request's user key, their `sha256` and their `units` (HTTP 422): one report lists every one in `where.missing_parts` (`key`, `sha256`, `units`, in the order of `parts`), "2 of this plate's parts must be sent again.", with `action` `refresh_parts`, the remedy "Add the parts again and slice again." and the hashes and units in the detail. Also, without `missing_parts`, a failure of the service: an instance names a part the plate configuration does not list; or a part's file goes away after the checks, before the plate is written. |
| `slice.bad_units` | checking | An upload whose `units` is missing or is neither `mm` nor `in` (HTTP 400). |
| `slice.part_unreadable` | checking | An uploaded part is empty, is not an STL (an image, a zip or 3MF, a gzip, text such as an HTML or JSON error page), is cut off or padded, has no triangles, or has coordinates that are not finite (HTTP 422). |
| `slice.part_not_binary` | checking | An uploaded part is an ASCII STL. |
| `slice.part_too_detailed` | checking | An upload whose Content-Length is over `MAX_PART_BYTES`, refused before its body is read, or whose STL is over `MAX_PART_TRIANGLES` (HTTP 413). |
| `slice.part_too_small` | checking | An uploaded part, in its units, is 0.1 mm or less in every direction, or flat in one. |
| `slice.part_no_volume` | checking | An uploaded part's triangles have no area, or none shares an edge with another, or its closed surface lies in one plane or encloses no volume (faces laid on top of each other). |
| `slice.part_too_large` | checking | An uploaded part, in its units, fits the largest printer of the profile catalog in no orientation; or, when a plate configuration names it, it fits that plate's printer in no orientation (`where.part` names it). |
| `slice.placement_off_plate` | checking | A footprint leaves the printable area less the margin, or is nearer than the margin to the area the printer keeps clear. |
| `slice.placement_too_tall` | checking | An instance is taller than the printable height, less the raft lift on a plate with a raft ([Rafts](#rafts)). |
| `slice.placement_too_close` | checking | Two instances' shadows are closer than `SPACING_MM` (5 mm), `SPACING_RAFT_MM` (8 mm) with a raft, or `SPACING_SUPPORTS_MM` (12 mm) with supports on (see "Spacing" and [Shadows](#shadows)). The report names both instances (`where`: `instance`, `other_instance`); with supports on the sentence says supports need the room, and the remedy also offers turning supports off. The detail lists at most 20 such problems. |
| `slice.busy` | queued | The job queue is full. |
| `slice.stopping` | queued | A new plate configuration after the slice service was asked to stop (HTTP 503, retryable): "The slicer is restarting.", the remedy "Your plate will be sliced as soon as the slicer is back.", exactly [the contract's example](../contracts/examples/slice-http/stopping.json). Never `slice.busy`. |
| `slice.scratch_unwritable` | building | The plate 3MF, the process file or Orca's folders cannot be written (a full disk, a folder where an earlier run's sliced file was), or the HTTP interface cannot make a slice job's folder in its work folder or hold its parts there, or the part store cannot keep an uploaded part (HTTP 500). The upload's own sentence (`web.PART_STORE_UNWRITABLE_MESSAGE`, "The slicer could not keep this part.") leads its detail. |
| `slice.orca_missing` | slicing | No Orca at `PENGUIN_SLICE_ORCA` or `tools/orca`. |
| `slice.orca_unstartable` | slicing | Orca is there but will not start (not executable, another architecture), or exits 126 or 127 with no `result.json` (the loader could not load a library it needs). |
| `slice.timeout` | slicing | Orca took longer than the time limit (`PENGUIN_SLICE_TIME_LIMIT_S`, by default `PLATE_SLICE_TIMEOUT_S`, 240 s); the service stopped it, and the stop is what ended Orca, before its sliced file was complete. On a plate of one instance the remedy is to simplify or split the part, with no action. |
| `slice.cancelled` | slicing | The slice job was ended early (replaced, at shutdown, or by a requested cancel) and Orca is gone: the answer of its file and summary (HTTP 409). Its `cancelled` report itself carries no error report, only `cancel_reason`. |
| `slice.out_of_memory` | slicing | "This plate is too large to slice.", with no figure. The memory watchdog stopped Orca at the memory ceiling before its sliced file was complete (the detail holds the measured peak and the ceiling); or Orca was killed and the cgroup's `oom_kill` count rose (the kernel's out-of-memory killer); or Orca printed `bad_alloc`. On a plate of one instance the remedy is to split or simplify the part, with no action. |
| `slice.orca_crashed` | slicing | Orca died on a signal that means it failed (SIGSEGV, SIGABRT, SIGBUS, SIGFPE, SIGILL, SIGTRAP, SIGSYS), also when a stop of the service's was asked at the same moment (the detail says so). |
| `slice.orca_killed` | slicing | Something else stopped Orca with a signal the service did not send (SIGKILL with the `oom_kill` count unchanged or unreadable, SIGTERM, SIGINT and the rest), also when a stop of the service's was asked at the same moment or Orca ignored the service's SIGTERM (the detail says so). |
| `slice.orca_too_close` | slicing | Orca's return code -101: Orca found that two instances' paths would meet, on a plate the placement check passed. The report names the pair from Orca's debug log when it is there (`where`: `instance`, `other_instance`; the detail lists up to 5 pairs); with supports on the sentence names the supports as the likely cause and the remedy offers turning supports off. The remedy always offers spreading the instances (or Arrange), or removing some and printing them later. |
| `slice.crosses_edge` | slicing | Orca's return code -52: an instance partly off the plate beside others on it. |
| `slice.empty_layers` | slicing | Orca refused empty layers with supports off: the report names the instance and the height, and offers `enable_supports`. |
| `slice.empty_layers_with_supports` | slicing | The same with supports on: the part must be repaired, no action. |
| `slice.no_layers` | slicing | Orca printed "No layers were detected." (an open or broken surface, a part too thin): repair in CAD. Names the part when the plate has one. |
| `slice.print_empty` | slicing | Orca printed "The print is empty." (a part thinner than the nozzle prints): check size and thickness. Names the part when the plate has one. |
| `slice.nothing_on_plate` | slicing | Orca's return code -50: no instance fully on the plate. |
| `slice.orca_failed` | slicing | Any other non-zero exit, -100 without a reason the service recognises, or a code it does not know: "The slicer could not slice this plate."; Orca's words are in the detail. When Orca's debug log holds warnings it reported while slicing, the detail lists them ("orca debug log warning: ..."), never the sentence. |
| `slice.rests_on_an_edge` | slicing | Orca's return code -100 with no reason the service recognises, on a plate where an instance touches the plate only along an edge or at a point (its part's own faces on the plate under 0.01 mm², and its section at the middle of the first layer nowhere as wide as one line of that layer), unless Orca's debug log warns of other instances only: the pinned Orca's reason, an empty first layer, reaches no file. The report names the first such instance (`where.instance`), the detail every one ("resting on no face of its own: ...") before Orca's words; the remedy lays the part on one of its own flat faces, or turns Supports on and sets Bed adhesion to Raft, naming only the one missing; `action` `choose_orientation`. Also Orca's empty layer just above a raft under such an instance, with supports off. |
| `slice.no_output` | slicing | Orca exited 0 without writing the sliced file. |
| `slice.unreadable_output` | slicing | The sliced file is not a zip (also a directory entry asking for a zip version the reader does not know), an entry fails its checksum, a plate's sliced file has no `Metadata/plate_1.json`, or that entry has no list of objects. Worth retrying. |
| `slice.no_gcode` | slicing | The sliced file has no `Metadata/plate_1.gcode`. |
| `slice.left_off_plate` | slicing | Orca left an instance out of the sliced file. |
| `slice.output_unwritable` | saving | The slice job's folder for its sliced file (`out/` in its folder under the work folder) cannot be made or written, or a folder there already has the sliced file's name. |
| `slice.output_too_large` | saving | The sliced file is over `limits.MAX_SLICED_FILE_BYTES` (50 MB, 52,428,800 bytes), the third guard after a good slice: a `failed` report, retryable false, no action, the slice service's own sentence ("The sliced file of this plate is larger than the 50 MB a sliced file may be."), the remedy to remove some instances and print them later (on a plate of one instance, to split or simplify the part); the detail holds the file's size and the limit. |
| `slice.unknown_job` | fetching | The HTTP interface does not know the slice job (never, or expired, or accepted by another slice service process), or it is another user key's (answered exactly alike, and logged as a refusal). |
| `slice.not_ready` | fetching | The sliced file or summary of a slice job that has not finished, or `DELETE /slices/<job>/file` on one (HTTP 409). |
| `slice.file_gone` | fetching | The sliced file of a done slice job is no longer on the disk, or was deleted by `DELETE /slices/<job>/file` once the front server stored it (HTTP 410), for the file and the summary alike. |
| `slice.bad_request` | fetching | The HTTP interface does not offer that path (404) or that method on it (405), or an upload has no Content-Length (400), or an upload's body ends before its Content-Length (400, "This part did not arrive whole." leading the detail); or, since stage 1, `GET /settings-table` with a format other than 1 or 2, a body of `POST /catalog/entries` or `POST /profiles/check` that is not of its form, or `GET /filament-values` without its three fields (400), or a body of `POST /profiles/check` over 512 kB (413). An upload without a Content-Length has its own sentence (`web.NO_LENGTH_MESSAGE`) leading the detail, a fault of the front server's. |
| `slice.unexpected` | slicing | Anything else: a bug in the slice service; the detail keeps the traceback. |

**Print the rest later.** Built in phase 2, worded as the owner's phase 2 review (items 1
and 2) has the wizard word it ([When things go wrong](README.md#when-things-go-wrong)). Every
remedy that is to print some instances another time says "print the rest later" or "print
them later", the words of the wizard's panel, never "a new plate" or "a second plate", since
no button or step of the wizard has that name: the remedies of `slice.too_many_instances`
("Lower some quantities and print the rest later.") and `slice.too_many_parts` ("Use fewer
different parts and print the rest later."), whose sentences
(`limits.TOO_MANY_INSTANCES_MESSAGE`, `limits.TOO_MANY_PARTS_MESSAGE`) say what "can be
printed together" ("This plate has 151 instances; up to 150 can be printed together."); the
remedy of `slice.out_of_memory`; those of `slice.placement_too_close` and
`slice.orca_too_close` with supports off and on (`plate.TOO_CLOSE_REMEDY`, "Spread the
instances out (or press Arrange), or remove some and print them later; then slice again.",
`plate.TOO_CLOSE_SUPPORTS_REMEDY` and `plate.TOO_CLOSE_RAFT_REMEDY`); and that of `slice.output_too_large`. Tests: no report
of `tests/test_errors.py` says "new plate" or "second plate", and exactly those six codes'
remedies say "later"
(`test_no_report_says_new_plate_and_printing_another_time_is_later`).

**Plain words.** The plan's standing requirement "Words", built in
the final fixes of phase 2, since the wizard shows every sentence as it is. No sentence or
remedy names a role ("student", "mentor", "team"; the service's words name "PenguinSlicer
developers"), sends the user to a person other than those, calls the slice service "the print server" or
by its own name, or quotes a command of the code's: the slice service is "the slicer"
([When things go wrong](README.md#when-things-go-wrong)). Where no change to the plate can
help, the failure is one of the service and the user reads the service's words (see "Two
kinds" above). Test: `test_no_report_names_a_role_or_the_server_by_an_old_or_internal_name`,
over every code of `tests/test_errors.py`.

**The remedies of an upload.** A part refused when it arrives (`POST /parts`) was never
added, and its report reaches the wizard's Parts step: its remedy is about adding the part
(export it again, simplify it, check its units, as the guide's "When things go wrong" says),
never about a slice, a mentor or the print server, and it carries no `action`. Every code
`POST /parts` can answer that the user can act on (a part too detailed, unreadable, not
binary, too small, with no volume, too large) has its remedy in `service.UPLOAD_REMEDIES`,
which `web._for_upload` sets on the answer; a failure of the service there (no user key, no
units, no Content-Length, a part store that cannot be written, the server's own profiles
unreadable, a bug, and a body that ends before its Content-Length, which Flask answers as a
400) keeps the service's words, with its own sentence leading the detail:
`service.UPLOAD_PROFILE_UNREADABLE_MESSAGE` ("The slicer could not read its printer
settings, so it could not check this part."), `web.UPLOAD_NOT_WHOLE_MESSAGE` ("This part
did not arrive whole.", under `slice.bad_request`) and the rest. `errors.CODES`
keeps the slice's remedies for the same codes, for a part read again for a plate.
`tests/test_errors.py` produces every one through the HTTP interface and asserts its remedy,
that it has no action, and that no remedy says mentor, print server or slice, nor any word a
user never reads.

For a failure Orca reports, the detail holds Orca's code, the exit status, Orca's own
reasons (`error_string` and every `warning_message` from its `result.json`, the warnings
of its debug log) and the last lines Orca printed. For a signal it holds the signal and who
sent it, and a stop of the service's that was asked but did not end Orca.

## Taking a new upstream version

The slice service rests on Orca Slicer (the program and its profiles). The pin stays at
Orca 2.4.2. Taking 2.5.x is known future work: Orca 2.5.1 ships the Bambu Lab vendor
profiles packed in one opaque file, `BBL.opc`, which `scripts/flatten_orca_profiles.py`
cannot read yet, so the profiles cannot be regenerated from it (see the record below). A
patch to Orca is the owner's decision; `make upgrade-orca` stops when `patches/orca/`
holds one, because patching Orca means building it from source. To move to another
release:

```
make -C slice upgrade-orca VERSION=2.5.1
```

It reads the release from GitHub, takes GitHub's SHA-256 digest of each of the three
assets, and stops if `patches/orca/` holds a patch. It then fetches the release's source
into `tools/orca-source.next` (`scripts/fetch_orca_source.py`, trusting the download, whose
checksum becomes the new `SHA_SOURCE`: GitHub publishes none for a tag's archive) and
installs the release beside the installed one, in `tools/orca.next` (a staged copy of
`scripts/install-orca.sh` holding the new pin verifies the download), so a failed download
or checksum changes nothing. Only then does it rewrite the pin in `scripts/install-orca.sh`
(`ORCA_VERSION` and the four `SHA_` lines), move `tools/orca` to `tools/orca.previous` and
the new release into `tools/orca`, and the new source into `tools/orca-source`, regenerate
`profiles/` and `profiles/catalog/` from the new Orca's own profiles, with each own filament
profile of `profiles/own/filament/` written again over its new parent, and the table of
settings from its source (`scripts/make_settings_table.py`, which stops naming every new
process setting nobody has classified: classify each in
`src/penguin_slice/settings/classification.json` and run `make settings-table`), and run the
upstream check, `make test-upstream` (`tests_orca/`: every test's docstring starts with
"Protects:" and names the behaviour it pins). When the check passes, `tools/orca.previous`
is removed. When it fails, the command stops with a message that says to read the failing
test's "Protects:" line and message for what to fix, and how to go back. Nothing is
committed.

Then look at:

- `git diff -- slice/src/penguin_slice/settings/`: settings that appeared in or left the
  table, and changed labels, ranges, choices and process values. A setting a new Orca adds
  is classified by the agent taking the version before the work is finished.
- `git diff -- slice/src/penguin_slice/profiles/`: values that changed in the default set
  (temperatures, speeds, `nozzle_volume`), profiles that appeared or went from the
  catalog, and `index.json`'s `skipped` list. A changed default set changes every slice.
- An own filament profile that fails the build: the regeneration stops with the
  `ValueError` naming the file and the fault
  ([Own filament profiles](#profiles)). A replaced setting the new Orca no longer holds, whose
  form changed, or whose own value the parent has taken as its own, is looked at then: drop
  it from `settings`, or write it in the new form. A name or a `filament_id` of an Orca
  filament profile means the new Orca ships the profile: delete the own file when Orca's
  values are acceptable (the name is the same, so every saved document keeps working);
  keeping the own values needs a new name, and the old one is then lost to an Onshape
  group's configuration that names it (named in `POST /catalog/entries`' `lost`). Then write
  the table of filament profile names and the relay's copy again.
- `git diff -- slice/src/penguin_slice/profiles/layers-table.json` and the offered list: rows
  of the table of layers that changed, and an offered list the new catalog breaks (the build
  and the start stop naming the entry). Then run `make catalog-calibration` and put each
  printer type and nozzle that no longer slices into `not_offered`
  ([The one-off slice per printer type and nozzle](#the-one-off-slice-per-printer-type-and-nozzle)).
- The upstream check's output. A failing test names the assumption that broke: a command
  line option, a return code or the wording `slicer.py` reads (`ORCA_RETURN_CODES`,
  `EMPTY_LAYER_RE`, `OBJECT_RE`, `OUT_OF_MEMORY_RE`, `ORCA_OUTPUT_REASONS`), a progress
  message `ORCA_STAGES` does not know, the sliced file's metadata, the placement, the
  catalog, or Orca's debug log: `test_orcas_reason_for_a_general_failure_is_read_from_its_debug_log`
  slices a part known to fail with only Orca's general reason and fails, saying "the debug
  log's format changed: fix slicer.LOG_WARNING_RE and tests/fake_orca.py's LOG_WARNING",
  when the warning is no longer found. Its output prints the error report; the new Orca's
  `orca.log` for that plate shows the new format. The log's line naming two instances too
  close together (`slicer.LOG_CONFLICT_RE`, `fake_orca.CONFLICT`) is pinned by
  `test_overlapping_instances_are_refused_by_orca` and
  `test_orca_names_the_pair_whose_supports_meet`, and the placement check's two spacings by
  `test_the_placement_checks_spacing_is_enough_for_orca`.

When a test fails, fix `slicer.py` (or the flattening script for the catalog) and its
fast-suite stand-in `tests/fake_orca.py` together, and record what changed in the test.

**Going back.** When the regeneration or the upstream check fails, the new release is
installed and pinned and the old one is still in `tools/orca.previous`; the message names
both. Run the command again with the old version (`make -C slice upgrade-orca
VERSION=2.4.2`): it downloads, verifies and installs the old release the same way and
regenerates the profiles from it (`PENGUIN_SLICE_ORCA_CACHE` keeps each verified download,
so going back is quick). `git diff -- slice/` then shows nothing but what you meant to
keep.

**What happened when the command was run to other versions and back** (on an aarch64
Linux machine, with 2.4.2 pinned, Thu 2026-11-19; the commands were run by the builders
only, and the reviewers read them without running them):

- **Up to 2.5.1** (released Sat 2026-11-14), `make -C slice upgrade-orca VERSION=2.5.1`:
  GitHub's digests read, the release downloaded, verified and installed, the pin moved.
  The regeneration of the profiles then stopped with "machine profile 'Bambu Lab H2S 0.6
  nozzle' not found": 2.5.1 ships the Bambu Lab vendor profiles packed in `BBL.opc` (not a
  zip), and leaves only `filament/` and `cli_config.json` loose, so
  `scripts/flatten_orca_profiles.py` finds no printer to flatten. Taking 2.5.x needs the
  flattening script to read that format (or Orca's own export of it).
- **Down to 2.4.1**, `make -C slice upgrade-orca VERSION=2.4.1`: downloaded, verified,
  installed into `tools/orca.next`, the pin moved, `tools/orca` swapped, the profiles
  regenerated (only `catalog/index.json` changed: its `skipped` list is empty for
  2.4.1). The upstream check ran: 26 passed, 1 failed,
  `test_checked_in_profiles_and_catalog_match_the_installed_orca`, on that empty
  `skipped` list, and the command stopped, naming both versions and how to go back. That
  is the check doing its job: the test that assumes the catalog skips some profiles names
  the assumption that changed.
- **Back to 2.4.2** after each, `make -C slice upgrade-orca VERSION=2.4.2`: installed,
  regenerated and the upstream check passed (the return from 2.4.1 took 50 s). The
  pin's lines in `scripts/install-orca.sh` were byte for byte what they were, `git diff`
  showed no change under `src/penguin_slice/profiles/`, `tools/` held only `orca`
  (2.4.2), and no staged script was left in `scripts/`. Coming back restored the pin with
  no changes.

## Tests

| Target | What it runs |
|---|---|
| `make test` | The fast suite, in random order, on `WORKERS` processes (half the machine's processors unless set, `workers.mk`): no Orca, no network, no waiting, each test in its own temporary folder. `make test-parallel` is the same. |
| `make test-flakes` | The fast suite `RUNS` times (default 10) on `WORKERS` processes, each run with a new random seed, which it prints first. |
| `make coverage` | Branch coverage of the package under the fast suite; fails under 100%. |
| `make test-upstream` | The upstream check: the tests that run the real Orca (`tests_orca/`), one at a time, with each test's time, after `make orca-source`. `make test-orca` is the same. |
| `make orca-source` | Fetches and verifies the pinned Orca's source into `tools/orca-source/` (see [The table of settings](#the-table-of-settings)). |
| `make test-orca-locked [TESTS=<path relative to slice/>]` | The real-Orca suite (`tests_orca/`, or the paths named), one test at a time, under the real-Orca lock (`flock` on `/var/tmp/penguin-locks/real-orca.lock`, `ORCA_LOCK`), pytest from `slice/.venv` with no limit of time (a stuck test is ended by the plugin) under `prlimit --as` (`ORCA_RUN_AS_BYTES`, 4 GiB), with `MALLOC_ARENA_MAX=2`; it reaches nothing outside the machine and does not run `orca-source`. The way an agent runs the real Orca. Stage 1's whole run, Thu 2026-12-17: 188 passed in 210.80 s. |
| `make catalog-calibration [OUT=<record>]` | The one-off slice of every printer type and nozzle, under the same lock and limits; never part of a suite (see [The one-off slice per printer type and nozzle](#the-one-off-slice-per-printer-type-and-nozzle)). |
| `make settings-table` | Regenerates `src/penguin_slice/settings/table.json` from that source and `settings/classification.json`; it reads nothing of the profile catalog. |
| `make image` | Builds the slice container's image with docker (`IMAGE`, `penguin-slice:local`; `PLATFORM=linux/amd64` for Railway's architecture on another machine). See [The slice container](#the-slice-container). |
| `make image-check` | Builds the image and runs its checks with docker: it answers, with its version, Orca is confined, the real Orca slices as its own user, it stops on SIGTERM. Not part of the fast suite. Without docker, the same checks run on Railway from `railway ssh` ([The slice container's checks](#the-slice-containers-checks)). |
| `make previous-release` | Copies the contract's examples of the HTTP interface the front server sends and reads (all but `health.json`) into `tests/fixtures/previous-release/` (see [Two versions side by side at a deploy](#two-versions-side-by-side-at-a-deploy)). |

In the fast suite `PENGUIN_SLICE_ORCA` always points at a placeholder that cannot run, so
no test can start the real Orca by accident, and no real timer runs (`slicer.TIMER` is
replaced; a test fires a timeout itself). Tests that need Orca's behaviour use
`tests/fake_orca.py` through `helpers.install_fake_orca`, a real child process with a mode
for each way Orca misbehaves (killed, crashing, hanging, ignoring SIGTERM, leaving a child,
flooding its output, writing a damaged file, waiting after writing its sliced file whole,
half, or under its temporary name, failing with a warning in its debug log); the upstream
check pins the fake's progress lines and its debug log line to the real ones. Its G-code
carries, after the header, the line `; fake orca plate:` naming each build item's object and
transform, so a moved instance changes the sliced file's bytes and the joined suite tells an
out-of-date sliced file from the current one by them
(`test_the_stand_ins_sliced_file_tells_one_plate_from_another_by_its_bytes`).
`tests/fixtures/bad_stls/` is the corpus of bad part files, written by
`tests/fixtures/make_bad_stls.py` (the suite checks the two agree); Hypothesis throws
random and damaged files at the reader, derandomized so every run sees the same examples.
`helpers.spacer_stl` and `helpers.spacer_grid` write the reference plate of spacers.
`tests/fixtures/frc-parts/` holds eight real, printed parts of the Popcorn Penguins' robot (MIT, see
[its README](tests/fixtures/frc-parts/README.md)) and `tests/frc_parts.py` their measured
figures and plates: the fast suite reads and checks all eight (`tests/test_frc_parts.py`;
reading the 7 MB took 0.17 to 0.19 s in three runs on Fri 2026-11-20, once per worker), and
the upstream check slices them (`tests_orca/test_frc_parts.py`, about 110 s of the upstream
check's 144 s on Fri 2026-11-20). To rerun one random order, pass the seed:
`--randomly-seed=<seed>`.

No test passes or fails by how long it took, and none can hang. A test over `slow_test_s`
(`pyproject.toml`, 5 s) passes and is named at the end of the run, on a line that begins `SLOW:`.
A wait on a process, a thread or an event has no limit of its own; `test_support/slow_and_stuck.py`
fails the test that is stuck, one in which for 60 s nothing could run, neither in the suite's
process nor in one it started, or which has used 900 s of processor time, and says what it waited
for. Waiting for a processor is not counted, so a busy machine brings neither nearer. The slice
service's own limits on what comes, only later on a slow machine, are out
(`conftest.no_limit_on_what_must_come`, `test_support/no_real_limits.py`); a test of a limit fires
its timer or sets it to 0. A test that runs a stand-in only a stop can end runs it through
`helpers.bounded` and kills it (`helpers.kill_fake`) if it is still there, and the stand-in and
any child it starts end by themselves once the process that started them is gone
(`fake_orca.ORPHAN_LOOK_S`).

A new test with threads or processes in it is tried by `make -C slice test-late TESTS=<files>`:
three runs, each with the threads late in another way
([test_support/late_threads.py](../test_support/late_threads.py)): a new thread begins late, whoever
started it goes on late, and each hand-over between two threads takes a random moment. A test that
reads something before it is done fails there at once, on any machine. Without `TESTS` it runs the
whole fast suite so.
