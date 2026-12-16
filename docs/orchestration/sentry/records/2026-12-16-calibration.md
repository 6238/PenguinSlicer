# The Sentry calibration run of Wed 2026-12-16

The calibration run of [the plan's section](../../../plans/2026-12-16-sentry-plan.md#the-calibration-run),
run against the hosted services and the real Sentry at the merged commit of `main` (release
`736e38f`). Step 1 ran at about Wed 12-16 04:02 PT; steps 2 and 3 between Wed 12-16 04:15 PT
and 04:22 PT. Shapes and counts only: no address, organisation, mail address, person, serial
number, host or token is written here.

| Step | State |
|---|---|
| 1. Before shipping: `sentry-setup`, the deploy command's test error and line | Run: the project made, the test error and line sent and read back (its details are not part of this record) |
| 2. At shipping: `sentry-setup`, `setup` | Run before the deploy (its details are not part of this record); both services then sent, so each held its DSN |
| 3. After the deploy: `sentry-usage`, `sentry-hosted-test`, `sentry-test`, `sentry-recent` | Run; `sentry-test` failed by its own verdict, a false alarm of its check (below), now corrected; run again with the corrected check on Wed 2026-12-16 between 04:25 and 04:35 PT with the same mark: the deploy command's error and line, the front server's and the slice service's error and line and the `request_summary` all read back, no planted value among them |
| 4. The work folder's survival: `sentry-workfolder-check`, the `check` after it, `sentry-usage` (after) | Refused once at about 04:30 PT (the deploy walk's slice job was still listed), then **run on Wed 2026-12-16 at 06:35 PT**: a marker written in `/work`, the slice service process ended with SIGKILL, the service serving again at the first ask, the marker still there. The work folder survives a killed process at Railway. Two errors followed, as designed: the new slice service process's "Slice service restarted without a stop" and the front server's "Slice service not answering" (`slice_log_unavailable`); both issues resolved afterwards. The `check` passed (runs whole, nothing reduced). `sentry-usage`: `penguinslicer` 6, all projects 34 of 5,000, counted late |
| Resolving the test issues (`sentry-resolve` for the three issues) | Run: the three test issues resolved (`PENGUINSLICER-1`, `-2`, `-3`) |
| `sentry-calibration` (the read-only shapes) | **Not yet run** |

## Step 3 as run

### `sentry-usage` before and after

| Figure | Before | After |
|---|---|---|
| `penguinslicer` errors this billing month | 1 | 2 |
| the organisation's other projects | 28 | 28 |
| all projects, of 5,000 | 29 | 30 |
| log bytes, of 5 GB | `penguinslicer` 0.00 GB, all 0.04 GB | the same |

The run sent three errors (one from each sender), all read back; the reading rose by one,
within minutes of the sends.

### `sentry-hosted-test MARK=<mark>`

Status 0. A throwaway ed25519 key was made in the scratch folder and held in an `ssh-agent`
whose socket was there; an `ssh` wrapper first on the path kept Railway's host key in the
scratch folder's own known-hosts file; nothing was written under the home folder. Each
service printed its own line (the slice service: one error and one line sent, dropped 0; the
front server: one error and one line sent), then the command's own
`each service sent its test error and line`. `railway ssh` added two lines on stderr for each
service: `Using SSH key from agent: <the key's comment>`, and, at first contact, the warning
that the host was added to the known hosts.

### `sentry-test MARK=<mark>`

Status 1. `deploy test error and line: sent`; read back 7 of 7 (`deploy error`,
`deploy line`, `front error`, `front line`, `request_summary`, `slice error`, `slice line`);
then `sentry-test: planted values arrived: planted`.

A read-only re-read of the same seven items, printing only booleans and key shapes, gave:

| Item | the word "planted" | a documentation-range address | the front server's planted serial number | its planted access code | the DSN's key | replacement marks |
|---|---|---|---|---|---|---|
| deploy error | no | no | no | no | no | 0 |
| deploy line | no | no | no | no | no | 0 |
| front error | yes, in `context.detail` | no | no | no | no | 4 |
| front line | yes, in `detail` | no | no | no | no | 4 |
| slice error | yes, in `context.detail` | no | no | no | no | 1 |
| slice line | no (`detail` is not among the line's read fields) | no | no | no | no | 0 |
| request_summary | no | no | no | no | no | 0 |

No planted value arrived. The check matched the word "planted", which the front server's and
the slice service's own test sends write into their detail, because it ignored letter case;
and it did not look for the front server's planted serial number and access code at all.

**Each error read whole** (deploy, front, slice alike): keys with a value `title`,
`message`, `tags`, `fingerprints` (one entry), `release`, `groupID`; tag keys
`code_or_event`, `component`, `environment`, `incident`, `interface_type`, `level`,
`release`, `subject`. **Each line:** `message`, `release`, `timestamp`, `timestamp_precise`,
and `detail` for the front server's line. **`request_summary`:** `timestamp`,
`timestamp_precise`, `type`; its figures were not checked.

### `sentry-recent MIN=60`

Three issues, all left unresolved: `PENGUINSLICER-1`, the deploy command's test error, 2
errors (step 1's and step 3's), marked `reopened after deploy, not resolved, new, reopened`;
`PENGUINSLICER-2`, the slice service's, 1 error, new; `PENGUINSLICER-3`, the front server's, 1
error, new. `PENGUINSLICER-1` was titled with step 3's mark, though its first error was step
1's.

## What was seen, and what differed from the stand-ins

In `FakeSentry` (`deploy/tests/fakes.py`), each mark now says what the run showed:

| Behaviour | Before the run | Seen | Corrected |
|---|---|---|---|
| An error on a resolved issue reopens it (`regressed`) | BELIEVED | Seen: `PENGUINSLICER-1` back with 2 errors, read as reopened | Marked SEEN; that it mails stays BELIEVED |
| The search terms `message:*text*` and `key:value` (`component:`, `kind:`, `release:`) on errors and log lines | BELIEVED | Seen | Marked SEEN; `has:` and `!has:` stay BELIEVED |
| A log line needs only the seven keys and the `sentry.*` attributes | BELIEVED | Seen, for all three senders' lines | Marked SEEN |
| One error read whole | BELIEVED: the event as sent (`fingerprint`, `tags` as an object, `extra`) | **Differs:** `fingerprints`, `tags` as a list of key and value, the extra under `context`, plus `title` and `groupID` | The stand-in answers the seen shape |
| An issue's title | The first error's title kept | **Differs:** the title follows the newest error (cause not established) | The stand-in takes the newest error's title |
| The usage reading | An accepted error counted at once | **Differs:** three accepted errors raised the reading by one within minutes | The stand-in counts an error only after a lag (a believed figure); `sentry-usage` and the deploy's last line say Sentry counts late; nothing waits on the count |
| The alert's fire history (`group-history`) | BELIEVED | Not read | Stays BELIEVED; not in Sentry's public interface documentation |

The senders' fake ingests (`front/tests/sentry_ingest.py`, `slice/tests/sentry_ingest.py`)
carry no marks; the plan's belief that the real Sentry keeps what it receives was seen for
both services: each error and line was read back.

`sentry-test`'s check of planted values was corrected: it now looks, exactly and with letter
case, for the DSN's key and every value listed by sender in
[the shared table of planted values](../../../../contracts/examples/sentry-test-planted.json),
in every item read back, and for nothing else. The front server's and the slice service's
suites hold their test sends' values to the same table.

**Railway** (the `railway` program, stood in for by `ssh_run` in
`deploy/tests/test_sentry_hosted.py`): `railway ssh` ran the command and gave its output.
`railway ssh keys add --key <path to a .pub file>` answered `Key not found`: the command takes
the comment or fingerprint of a key held in the agent, with `SSH_AUTH_SOCK` set. The stand-in
does not model key registration; the hosting guide, the deploy README and the repository's
agent notes now say how it is done.

## What could not be established

- Whether the reopening of `PENGUINSLICER-1` mailed: no command reads the alert's fire
  history ([the backlog's entry](../../../plans/penguin-slicer-plan.md#reading-the-alerts-fire-history)).
  The owner is to be asked once whether a second mail came.
- Why the usage reading rose by one for three errors: a lag, or another way of counting.
- Whether a deploy's new container ever keeps the work folder: not tried; a deploy is a clean stop, so nothing depends on it.
- The figures of the `request_summary` line.

## Clean-up

The throwaway key was removed from Railway (`railway ssh keys remove <fingerprint>`; the
list afterwards held no entry of the run's), the `ssh-agent` stopped and the key files
deleted.
