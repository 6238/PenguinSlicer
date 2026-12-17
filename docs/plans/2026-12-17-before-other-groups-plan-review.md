# Review of the plan before other Onshape groups, before any code

Reviewed Thu 2026-12-17: [the plan](2026-12-17-before-other-groups-plan.md) and
[the unit brief](2026-12-17-before-other-groups-unit-brief.md), against the five specs and
their details, the contracts, the code on the integration branch, `CLAUDE.md`,
[the standing plan](penguin-slicer-plan.md) and
[the Sentry plan's review](2026-12-16-sentry-plan-review.md). Nothing was run; every finding
names what was read. "Plan N" is a line of the plan.

**Counts:** 4 must-fix, 9 should-fix.

## The owner's printer between the deploy of stage 2 and his restart

The specs require the gap; the plan did not introduce it. The several-printers design says
the printer connector's changes "ship as one release with one restart, with no old and new
together" (design, line 347), its details give a connector without the ability
`several_printers` a sync answered `200` with no job and no change, nothing kept of its
snapshot, and the case `connector_needs_restart` (details, lines 942 to 949), and its
principles table records that "the owner's direction replaces old and new together by a
restart" (details, lines 1205 and 1206). So from the deploy of stage 2 until the owner
restarts the printer connector, he **can** open the page, slice, download a sliced file, use
the configuration area, and see the H2S listed as Not connected with "The printer connector
… needs a restart to take PenguinSlicer's update."; a print already going at the printer
goes on printing. He **cannot** send to the H2S (a send not yet started at the deploy ends
with `delivery.connector_needs_restart`), see the printer's state, nozzle, filament sources
or a going print's progress, stop a print from the page, or have the printer's messages
kept, since the relay keeps nothing the old connector sends. The restart itself is enough:
`connector.py` fetches the connector's code again at each start
(`contracts/connector-relay.md`, "The connector's code, as served"), and nothing in the
connector restarts it by itself (read: `run_loop.py`, no restart of the process). A
compatibility step is possible (the relay already turns the paired printer into one printer
connector and one printer, and the old sync shapes name one printer), but the owner ruled it
out, so adding one would be the plan changing a decision; no cheaper ordering exists either,
because the relay runs inside the front server and stage 2's page ships with it. What the
plan itself adds is decision 12, deploying while the owner is away, which stretches the gap
from minutes to hours. That costs nothing if no print is going and the old connector keeps
its token; findings 1 and 6 are the two ways it could cost more.

After stage 1: an older page still open keeps working, since `GET /api/configuration`
without `shape=new` serves `config/<group>.json` byte for byte and the table's format 1 and
the plate configuration of before are kept (editing's details, lines 339 to 349). The
conversion is one-way only in name: `config/<group>.json` is never written by this or any
later release, so the configuration from before conversion **is** kept, by the spec, and
redeploying the previous commit after stage 1 loses nothing (stage 1's page cannot save).
From stage 2 on, saves live only in `config-2/<group>.json`, and a redeploy of a commit from
before stage 1 would show the configuration without them (finding 7).

## Findings, most serious first

### 1. Must-fix: no test runs the printer connector as released against the new relay

Plan 976 holds "an older printer connector against a newer relay" by
`delivery/relay/tests/test_relay_upgrade.py` alone, a relay test against a fake connector
written by the same unit; plan 1147 (decision 16) adds no test of old and new together; 2J1
(plan 651) runs "the real connector run loop" of now. The owner's connector is the code on
`main` today and will meet the stage 2 relay for hours. The contract tells that code to
forget its token on `401 repair` and on `403 unpaired`, and `403` is today decided by "the
group's paired-printer record" (`contracts/connector-relay.md`, lines 79 to 81), the record
stage 2 retires and removes at the end of the overlap (several-printers details, lines 916
and 932 to 937). If any route the old connector uses (sync, telemetry, ping, the start
gate, the acknowledgement) answers `401` or `403` after the record is gone, the old
connector forgets its token, and the owner's "one action" becomes pairing again. After
2C and 2N rewrite the connector, "a connector of before" can no longer be made from the
code of now with its abilities left out, as `test_abilities_together.py` does today.

*Fix:* 2A snapshots the connector package as released (as `make -C slice previous-release`
does for the slice service's examples) and 2J1 gains one test: the snapshot's run loop
against the new relay on the fake clock through every route it calls, past `overlap_s` and
the removal of the paired-printer record, with a print going; it asserts no `401` or `403`,
the token kept in the settings file, and that a start of the new code on the same home then
gets `assign` and a send goes through.

### 2. Must-fix: three parallel units need `service.py`, and 2A's seams cover one of them

Plan 832 gives `service.py` to 2R "with 2A's two calls" (the `history` callable and the
sync answer's two calls, plan 409 to 412). Read in the code:

- 2V must amend `values_in_hand()` (plan 374, 458), which is `service.py` line 580; its
  files (plan 463) do not include `service.py`.
- 2M must add the refusals at Send, `model_standing` and `printer_warnings` on the printer
  object, and key the readings and fault tables by model (plan 470 to 476). The send's
  refusals are in `service.py` (`plate_fit.nozzle_refusal` at line 3538), the printer object
  is built there (lines 1739 and 3062), and the serial-prefix lookups (`faults.py` line 127,
  `printer_reading.py` line 306) are called from it. 2M's files (plan 484) do not include
  `service.py`.

2R meanwhile rekeys the whole 4,192-line file by printer. Either 2V and 2M stop and report
(the brief's rule), or three units edit the file 2R is rewriting.

*Fix:* 2A lands the further seams in `service.py`: `values_in_hand()` delegating to
`printer_values`, one call `model_families.send_refusal(...)` in the send's refusals, one
call adding the model's fields to the printer object, and the fault and reading lookups
taking a model through one function 2M fills. Or 2M and 2V run after 2R.

### 3. Must-fix: the wizard's `main.js` has no owner in stage 2, and 2W2 moves files 2W4's files import

`wizard/src/main.js` (419 lines) imports `printer.js`, `pairing.js`, `connection-change.js`,
`printing.js`, `sending.js`, `settings.js`, `state.js` and `storage.js` and wires them. No
stage 2 unit lists it (plan 570, 592, 616, 642), and plan 826 to 837 names no owner, yet
2W1 (the gear and the area), 2W2 (pairing and the connection change moved), 2W3 and 2W4
(the printers list polled) each must change that wiring. 2W2 moves `pairing.js` and
`connection-change.js` "into the section" (plan 593), while `sending.js` and
`panel/printer-icon.js`, both 2W4's, import `pairing.js`. 2W2 also rewords
`printer-sentences.js` and `outage-sentences.js` to take names (plan 592), which
`printing.js`, `printer-model.js`, `sending.js`, `send-step.js`, `printer-icon.js` and
`print-card.js`, all 2W4's, import.

*Fix:* 2A lands the wiring in `main.js` (the area's mount, the section registry, the
printers list's start) and the new signatures of the sentence functions that take a name,
with the old call sites adapted; `pairing.js` and `connection-change.js` stay where they are
in stage 2, wrapped by the section, or are moved by 2A.

### 4. Must-fix: `test-orca-locked` is built by 1B, and is the only way 1C may run the real Orca

Plan 204 has 1B add the target `make -C slice test-orca-locked`; plan 257 makes it 1C's
done-check, and the brief (line 36) allows the real Orca only through it. 1B and 1C run in
parallel, and `slice/Makefile` is 1B's file (plan 210). Today's `make -C slice test-orca`
takes no lock (`slice/Makefile` lines 55 to 58; only `together/Makefile` line 92 uses
`flock`). So 1C either cannot run its real-Orca tests, runs them unlocked beside 1B's
calibration, or writes a second target in a file it does not own.

*Fix:* 1A lands `test-orca-locked` (and its `TESTS=` form for one file), with the lock path
as `together/Makefile` has it. The target must not depend on `orca-source`, which fetches
over the network when the stamp differs.

### 5. Should-fix: decision 7 sets aside an owner's decision, and the part it still builds cannot be checked

The owner decided: "fault sentences for the X1, P1 and A1: take those families' tables from
Bambu Lab's server", with the unread terms kept "stated as a risk"
(owner feedback, section 7, lines 365 to 369); the design says the same command fetches
them "when an agent runs it at a release" (other models' design, lines 191 to 197). Plan
1114 to 1119 does not run it, for a reason (the unread terms) the owner had already
accepted. The product effect is bounded: an X1, P1 or A1 fault reads "The printer reports
0500-8061 and gives no description of it.", the design's own fallback, and no such printer
is paired. But the plan still has 2M build the second source and test its parsing "on a
hand-written answer" (plan 477), where the details ask for a recorded one (line 253), and
"the address Orca's `HMS.cpp` uses is read from its source at the build" (details, line
255): the Orca source on this machine holds three files (`Preset.cpp`, `PrintConfig.cpp`,
`Tab.cpp`), not `HMS.cpp`, and no unit may reach GitHub. So 2M would ship a fetch with an
address and an answer's form nobody has read.

*Fix, either:* (a) keep the owner's decision: the orchestrator, at stage 2's release, reads
`HMS.cpp` at the pinned tag, runs the command once, and a second agent reads what it wrote
before it is committed (the Sentry review's first lesson); a server that refuses leaves
today's sentence, as the design says. Or (b) build none of the second source now, keep the
backlog entry, and lead the hand-off with "one owner's decision not carried out, and why".
Not the middle the plan takes.

### 6. Should-fix: a print going when stage 2 deploys has no test and no check before the deploy

The details keep a going print's delivery job live and say "the restarted connector's watch
finds the print" (line 945 to 947). With the owner away, the likely order is a print that
ends before the restart; the details' test list has only "jobs not started ended at the
upgrade" (line 1108), and the plan adds none. Also, after `overlap_s` the paired-printer
record is gone, so redeploying the previous commit would unpair the H2S; plan 1061 to 1079
does not say stage 2 is only ever fixed forward.

*Fix:* one row in 2J1 (a print going at the upgrade that ends before the connector
restarts: the job ends, with an ending the page shows). The orchestrator reads the log for a
live delivery job before deploying stage 2 and waits for it to end. "Shipping" says that
after stage 2's overlap a fault is fixed forward, never by redeploying a commit of before.

### 7. Should-fix: the conversion is called "no way back" with no recovery written down, though one exists

Plan 67 and 1173 say a wrong conversion "changes every print of the Onshape group with no
way back". The spec keeps `config/<group>.json` unwritten for ever (editing's details,
lines 339 to 341) and writes the conversion to `config-2/<group>.json` with `if_absent`. So
the recovery from a wrong conversion is: ship the corrected conversion, then delete
`config-2/<group>.json` in the bucket `penguinslicer-state` (within the Cloudflare limits),
which makes the next read convert again; this loses nothing in stage 1 and, from stage 2,
loses the saves made since. Without it written, an agent overnight has only "one-way".

*Fix:* add the recovery to "Shipping" and to risk 1, with its condition (before the first
save of the Onshape group). Also say in the hand-off whether the owner's Onshape group had a
saved `config/<group>.json` at all: if it had none, production never ran the conversion, and
decision 1's "every slice in production proves the equality" proved nothing.

### 8. Should-fix: the slice service's start and memory have no figure and no gate

Plan 196 and 1019: "measured and written into its details … if the start exceeds what the
health check allows, the unit reports it." The figure exists and is not named: Railway's
health check waits 300 s (`deploy/settings.toml`, `health_timeout_s`). No memory figure is
set against the 6,000 MB ceiling, 1B measures before 1C's table and filament values are
merged, and plan 1054 then calls the matter unproven until the deploy. A test that fails by
duration is against the quality bar, but memory is not a duration.

*Fix:* name both thresholds in 1B (start within a stated share of 300 s on this machine;
the loaded service's high-water mark, `VmHWM`, under a stated figure) as a gate in the done-
check, repeat the measurement in 1J on the merged branch, and add a fast test that the
process holds the catalog once (the memory figure asserted, the time only reported).

### 9. Should-fix: the front server's shared tables have no owner, and 2A's Sentry rows are incomplete

- `front/src/penguin_front/app.py` registers every routes module in one tuple (lines 185 to
  188). 1H ("the routes' module it registers") and 1P (a new `catalog_routes.py`) both add
  to it in parallel; plan 826 to 831 names no owner, and 1A lands empty route modules only
  in the slice service's `web.create_app`.
- `front/tests/test_sentry_routes.py` fails for any literal event the front server or the
  relay writes with no row in `sentry.ROUTES`. 2A's list (plan 424 to 428) lacks
  `printer_messages_day` (2V), `printer_chosen`, `catalog_lost_shown` and
  `process_fallback_shown`; 2V runs only `make -C delivery test` (plan 466), so the failure
  shows at the merge.
- The page line of 2W3 is `printer_type_none` in the catalog's details (line 296) and
  `printer_profile_none` in the Sentry design's details (line 169); the front server's list
  of page lines is in `reports.py` (2F's), and no unit is given the page lines 2W3 adds.

*Fix:* 1A registers the two empty front modules as it does the slice service's; 2A lands
every new event's row and every new page line in `reports.py`, and settles the one name.

### 10. Should-fix: decision 6's field is within the rules, but its name and reach are not fixed

The rule holds: what never reaches the slice service is "a group's own names for its
filaments and profiles" (`contracts/plate-configuration.md`, lines 251 and 252), and a
format 1 `process` is an Orca name. The spec does leave the conversion without a source for
a set of Orca print settings outside the table of layers' rows, so the field fills a real
gap. But the request field `processes` (names asked) has the same name as the answer's
`processes` (the sets the rows name; catalog's details, line 406) with another meaning; the
route is "passed through unchanged" (line 394), so the page can send it too, against "the
front server's only" (plan 1113); and a hand-written format 1 `process` over the route's 120
characters would be `slice.bad_request`, which the plan gives no outcome (it must read as a
`process` the catalog lacks, not fail the read for ever).

*Fix:* 1A names the request field apart (for example `process_names`), says whether the
front server's pass-through strips it, and gives the over-long and over-count cases their
outcome and test in 1F.

### 11. Should-fix: the brief's time limit is the one `CLAUDE.md` warns against

The brief (line 49) says "run a suite under a shell `timeout 900`". `CLAUDE.md`: "a timeout
placed on a wrapper such as `uv run` kills the wrapper and leaves pytest running".
`front/Makefile` bounds pytest itself (`BOUNDED`, line 18); `slice/Makefile` and
`delivery/Makefile` do not. The brief also says the Orca source's `VERSION` "reads 2.4.2";
the file is a 71-byte stamp of version and hash.

*Fix:* the brief gives the bounded form for the slice service's and printer delivery's
suites (the limit on pytest, with a memory limit), and says "holds 2.4.2".

### 12. Should-fix: stage 3's boundary row names no test

Plan 977: "A stage 2 page reads `shape=new` and saves For download as before; it shows no
History" and "Both front servers write `config-2/` conditionally" name no test, where the
rows of stages 1 and 2 do.

*Fix:* name the wizard test (a stage 2 page's stored state read by the stage 3 page, and
the reverse) or say which existing test holds each cell.

### 13. Should-fix: the one-off slice's record is committed unread

1B commits the record of `make -C slice catalog-calibration` under
`docs/orchestration/catalog/records/` (plan 191 to 193). It is real Orca's output from this
machine in a public repository; the Sentry review's first finding was a record committed
with what it should not hold.

*Fix:* the record holds the pair, the verdict and Orca's sentence only, and an agent who did
not make it reads it for paths, host names and user names before it is committed.

## The 24 decisions

Within the owner's decisions and the specs: 1 to 5, 8 to 11, 13 to 15, 17 to 24. Decision 8
replaces "upload must be tested during the build" (owner feedback, section 11) with a line
that records the first real use; no agent can reach real Onshape, so this is the nearest
that can be done, and the hand-off must say it plainly. Decision 12 is within the approval
(finding 6). Decision 6 is within the rules with finding 10. Decision 16 leaves the gap of
finding 1. Decision 7 sets aside an owner's decision (finding 5).

## Per-lens dispositions

1. **Identity and entities.** Pass for the plan: it adds no entity; the ids it settles
   (`dgflex`, derived ids, the save, ask and addition ids) are the specs', each with its
   section there. The one new name the plan makes is decision 6's field (finding 10).
2. **Single source of knowledge.** Pass with a note: the built-in default exists as the
   contract example, the front server's file and the slice service's values file, each held
   to the example by a test (decision 24), which is a guarded mirror, not a comment.
3. **State layer and caching.** Findings 6 and 7 (what a redeploy of an earlier commit
   meets). Otherwise pass: every new record is written conditionally, and the relay's memory
   is rebuilt from the store.
4. **Config, secrets and environment.** Pass: no new secret, no new hosted setting; the new
   intervals are settings with defaults unchanged (plan 995 to 1003).
5. **Layering and placement.** Findings 2, 3 and 9 (shared files without owners). The
   conversion asking the slice service keeps each component reading only its own files.
6. **Succession.** Pass: retirements are named with their condition (decision 21) and their
   report (1P); the paired-printer record's removal has its test.
7. **Vocabulary.** Finding 9 (`printer_type_none` and `printer_profile_none`) and finding 10
   (`processes` twice). The brief's term list matches the specs'.
8. **Security invariants.** Pass on the plant tests: the serial number, IP address and
   access code are planted in the relay's store, lines, printed output and Sentry stand-in
   (2V), the front server's log and Sentry gate (2F), the connector's log and screen (2C),
   the page's storage (2W2) and the log folder across real processes (2J2). Finding 13 for
   a committed record.
9. **Proportionality.** Finding 1's test and finding 6's check are the cheapest that cover
   the one real printer. Not worth more: a compatibility path for the old connector (the
   owner ruled it out), and a joined suite of old and new pages (decision 16 stands for
   pages).

## Checked and found sound

- No test in the plan reaches a real printer, real Onshape or an outside service, sleeps,
  or waits out a production timer; each new interval is a setting.
- Nothing in the plan touches Railway or Cloudflare beyond the deploy command, the log and
  Sentry's reading commands; nothing calls real Onshape; no secret or identifying value is
  written to the repository.
- Unfinished screens are unreachable from the page at each stage. The stage 1 routes are
  live on the hosted front server with no caller in the page, and are fully tested in
  stage 1, so they are whole, not half built.
- The unit counts (9, 14, 8) match the tables. The three Orca source files 1C needs are the
  three this machine holds.
- Not verified: that `ordered_services` puts the slice service first (the function is in the
  deploy command's settings module and was not read).
