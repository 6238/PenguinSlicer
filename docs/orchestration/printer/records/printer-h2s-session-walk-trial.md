# Trial of the walk for the session at the H2S, against the simulated printer

The transcript of batch printer-h2s-session-walk's trial of
[the walk](../../../guides/session-at-the-h2s.md), Sun 2026-11-29 from 03:22 to 03:45 Pacific
(11:22 to 11:45 UTC), on an aarch64 Linux machine shared with other builders. The batch's
record is [printer-h2s-session-walk.md](printer-h2s-session-walk.md).

## How the trial differs from the walk as written

The walk's commands were typed as written, with these substitutions only, because the machine
was shared and another copy of PenguinSlicer held the default ports:

| In the walk | In the trial |
|---|---|
| Ports 8600 (front server), 8640 (slice service) | 23600, 23640, given with `--port`, `PENGUIN_SLICE_URL` and `PENGUIN_BASE_URL` as [the printer on one machine](../../../../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer) says |
| `/var/tmp/h2s-session` | `/var/tmp/penguin-h2s-walk` |
| The H2S | The simulated printer on MQTT 23883 and FTPS 23990, so `pair` took `--printer-ports 23883,23990` and the curl commands `ftps://127.0.0.1:23990/` |
| Paths from the repository's folder | The same paths, absolute, from the batch's worktree |
| A person in a browser | Chromium driven by Playwright for Python, doing what the walk tells a person to do, with a picture at each change |
| Ctrl-C in a terminal | `kill -INT` of the program's process |

The real Orca sliced, under the shared real-Orca lock, which the slice service held only while
it ran: from 03:28:07 to 03:29:30 and from 03:40:32 to 03:43:59.

## Steps, in the order they were tried

### 1.1 Install

`make -C slice install-orca`, `make -C wizard install`, `make -C front install`,
`make -C delivery install`, `make -C wizard build`: each ended without error (Orca 2.4.2 for
linux-aarch64 already in place; "build: wrote wizard/dist/index.html and 95 assets").

The daemon alone, as on a computer that has only it: `make -C delivery daemon-tarball` wrote
`dist/penguincam-printer-daemon.tar.gz`; unpacked into a new folder,
`python3 -m venv` and `pip install ./penguincam-printer-daemon` (Python 3.12.3) installed it with
its pins from the package index, and `python -m penguin_delivery_daemon --help` listed
`{pair,run,status,record}`.

### 1.2 The simulated printer

```
uv run --directory delivery python -m simulator --scenario whole_print --mqtt-port 23883 --ftps-port 23990 --keep-files /var/tmp/penguin-h2s-walk/printer-files
```

```
11:22:03  simulated printer, scenario whole_print, on 127.0.0.1: MQTT 23883, FTPS 23990
11:22:03  serial SIM00H2S0001, access code 12345678 (a test value)
11:22:03  pair the daemon with: python -m penguin_delivery_daemon pair --printer-ports 23883,23990 ... (IP 127.0.0.1)
```

### 3.3 The file side by hand

```
curl -s -v -k --user bblp:12345678 ftps://127.0.0.1:23990/ 2>&1 | grep -i 'SSL connection using' | head -1
* SSL connection using TLSv1.2 / ECDHE-RSA-AES256-GCM-SHA384 / X25519 / RSASSA-PSS

curl -s -k --user bblp:12345678 ftps://127.0.0.1:23990/
-rw-rw-rw- 1 root root 109792 Nov 19 18:00 pulley-v3-20261129-1129-jb3e816c4.gcode.3mf

curl -s -v -k --user bblp:12345678 ftps://127.0.0.1:23990/ -Q 'DELE no-such-file.gcode.3mf' 2>&1 | grep '^<' | tail -1
< 550 No such file.
```

The walk's first draft had `grep -E '^< 5|^< 2'` on the third, which printed six lines (every
answer of the exchange), and no `| head -1` on the first, which printed two (the control and
the data connection); both corrected to the lines above. The whole exchange of the listing
showed the client's `PBSZ 0`, `PROT P`, `PASV`, `TYPE A`, `LIST`, the server's `226 Transfer
complete.`, and a data connection over the same TLS version.

### 3.1 Pair

```
printf '127.0.0.1\nSIM00H2S0001\n12345678\n' | uv run --directory delivery python -m penguin_delivery_daemon pair --home /var/tmp/penguin-h2s-walk/daemon --backend http://127.0.0.1:23600 --dev --printer-ports 23883,23990
```

```
printer IP address: printer serial: printer LAN access code: Connected to the printer  (SIM00H2S0001).

Relay:    http://127.0.0.1:23600
Config:   /var/tmp/penguin-h2s-walk/daemon/config.toml

Pairing code:  P7BE-70ZD
...
Start the daemon, if it is not running, and leave it running:
  python -m penguin_delivery_daemon run --home /var/tmp/penguin-h2s-walk/daemon
```

With a wrong access code (`WRONG999`) to a separate home: "The printer at 127.0.0.1 did not
answer. Check that it is in LAN-only mode with Developer Mode ON, and that the access code
matches ...", a failure status, and no folder was written.

### 5.1 The front server and the slice service

```
PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=<64 hexadecimal digits from openssl rand -hex 32> PENGUIN_SLICE_URL=http://127.0.0.1:23640 PENGUIN_BASE_URL=http://127.0.0.1:23600 PENGUIN_STATE_DIR=/var/tmp/penguin-h2s-walk/state PENGUIN_LOG_DIR=/var/tmp/penguin-h2s-walk/log uv run --project front python -m penguin_front serve --host 127.0.0.1 --port 23600 2>&1 | tee /var/tmp/penguin-h2s-walk/out/front.out
```

First lines: `"event": "start"` with port 23600 and `dev_identity` true, `cookie_key_made`,
`relay_started`, then `slices_list_retry` each second while the slice service was not yet up.
No `relay_key_made`, since the key was given.

**Found:** the wizard's page did not open while the slice service was down: the page asks for
the table of settings, which the front server answered `front.slice_unreachable` (503) at each
retry, and `html[data-opened]` never came in four minutes. The walk now says the page opens only
once the slice service answers.

```
flock /var/tmp/penguin-locks/real-orca.lock uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-h2s-walk/slice --port 23640
```

`{"event": "slice_service_started", "host": "127.0.0.1", "port": 23640, ...}`; the page then
opened, signed in as Development User.

### 5.3 Record beside run

```
uv run --directory delivery python -m penguin_delivery_daemon record --home /var/tmp/penguin-h2s-walk/daemon
```

Started before `run` and left running through the whole trial; both stayed connected (the
simulated printer logged two logins). It kept recording across two restarts of the simulated
printer and saved 31 status documents when stopped.

### 5.2 Run and pair in the browser

```
uv run --directory delivery python -m penguin_delivery_daemon run --home /var/tmp/penguin-h2s-walk/daemon
```

```
penguincam-printer 1.1.0 running against http://127.0.0.1:23600; printer at 127.0.0.1; files in /var/tmp/penguin-h2s-walk/daemon
WARNING: development mode, talking to http://127.0.0.1:23600 over an unverified connection
pairing code: P7BE-70ZD -- type it into PenguinSlicer, in the printer details, within 15 minutes
waiting for the pairing code P7BE-70ZD to be typed into PenguinSlicer
```

In Chromium: the icon read **No printer**; its details said "PenguinSlicer needs to be paired
with a printer. How to pair a printer" with the Pairing code field and Pair
([picture](printer-h2s-session-walk-trial/02-details-with-pairing-form.png)). Typed `P7BE-70ZD`
and Enter at 03:28:13: "Paired with Bambu Lab printer. Everyone in Development Group can now send
to it." ([picture](printer-h2s-session-walk-trial/03-paired-notification.png)), the icon "…";
the relay's `token_collected` at 03:28:42; the icon **Free** at 03:28:53
([picture](printer-h2s-session-walk-trial/04-free.png)). The daemon: "paired with the relay",
then "idle: the printer is idle, the relay is answering; waiting for a print".

Telemetry in the front server's output: `daemon_started` (`os` Linux, `runtime` CPython 3.11.13),
`printer_connecting`, `printer_connected` (`tls_version` `TLSv1.2`, `took_ms` 2),
`pairing_offered` (`code_valid_s` 900), all `verified` false before the pairing.

### 6.1 A small plate

The pulley ([contracts/examples/parts/real/pulley-v3.stl](../../../../contracts/examples/parts/real/pulley-v3.stl)),
millimetres chosen beside the upload area (the page's default is inches), Settings, Layout,
Preview: sliced by the real Orca in about two seconds. Send at 03:29:02.

The card: Sending, Starting (03:29:07), Heating, Printing 25%, then gone at 03:29:26 with the icon
Free; the icon followed a few seconds behind ("Sending" while the card already read Heating).

The daemon's screen:

```
job je44eb217: waiting for a fresh report from the printer (its last is 382 s old) before going on (0s so far)
job je44eb217: downloading the sliced file
job je44eb217: uploading to the printer as pulley-v3-20261129-1129-je44eb217.gcode.3mf
job je44eb217: uploaded; the printer has all 109792 bytes
job je44eb217: starting the print
job je44eb217: start accepted; waiting for the printer to report pulley-v3-20261129-1129-je44eb217.gcode.3mf
job je44eb217 acknowledged: ok
```

The delivery job's lines (`grep -h '"delivery": "je44eb217"'` on the log folder and the front
server's output), the daemon's clock in `daemon_time`:

| Line | When (UTC) | Fields |
|---|---|---|
| relay `delivery_stage` | 11:29:02.346 | queued, waiting_for_daemon |
| daemon `job_received` | 11:29:02.360 | size_bytes 109792 |
| relay `delivery_stage` | 11:29:03.337 | waiting_for_printer |
| daemon `fetch_done` | 11:29:07.380 | took_ms 11, bytes 109792, attempts 1 |
| relay `delivery_stage` | 11:29:07.394 | uploading |
| daemon `upload_done` | 11:29:07.565 | took_ms 184, attempts 1, tls_version TLSv1.2 |
| daemon `gate_answered` | 11:29:07.569 | outcome start, took_ms 3 |
| daemon `start_sent` | 11:29:07.590 | after_gate_ms 20 |
| daemon `first_status_after_start` | 11:29:07.590 | after_ms 0, printer_state running, shows_print true, stage_code 2 |
| daemon `job_ended` | 11:29:07.590 | ok true, stage starting |
| relay `delivery_stage` | 11:29:07.592 | printing |
| relay `delivery_stage` | 11:29:26.488 | done |
| relay `delivery_ended` | 11:29:26.491 | ended done, to_printer_s 5, printed_s 19 |

**Found:** `job_ended` comes at the start, not at the print's end: it is the daemon's
acknowledgement that its own part is done (the print seen going), and the print's end is the
relay's `delivery_ended`. The walk says so. The daemon's telemetry reached the front server in
one request at 11:29:13 (its ten-second rhythm), so the lines' `time` is that moment and the
order of events is read from `daemon_time` and `n`.

The slice service was stopped at once (`slice_service_stopped`, `how` drained) to free the lock.

### Reading the log

```
grep -h '"component": "daemon"' /var/tmp/penguin-h2s-walk/log/*/*/*/*.jsonl | wc -l
grep -h '"event": "delivery_ended"' /var/tmp/penguin-h2s-walk/log/*/*/*/*.jsonl
```

The first counted the daemon's lines; the second printed the `delivery_ended` line above. The
folder held `2026/11/29/<time>-<letters>.jsonl` files as the walk says.

### From a recording to a scenario

The recording `record` made of the print above (`status-20261129-112239.jsonl`, eight lines:
one idle document at `t` 0.53, then `PREPARE` at 388.75 through `FINISH` at 407.31) was copied
beside the scenarios as `trial-recording.jsonl` with a scenario `trial_recorded`
(`"base": "whole_print", "recording": "trial-recording.jsonl"`), and the simulated printer
restarted with it. The plate sent again with `curl` (`POST /api/printer/deliveries` with the
development identity's cookie, as
[the printer on one machine](../../../../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)
does it; this is not a step of the walk, which sends from the wizard), answered `queued`,
delivery job `j42f858ff`.

**Found:** the delivery job stayed at "The printer has the file and has not shown the print yet"
and after five minutes failed with `delivery.start_other_file`, "The printer started a different
file, pulley-v3-20261129-1129, instead of this print." The recording names the recorded print
(`subtask_name` `pulley-v3-20261129-1129-je44eb217`), which the simulated printer reports as it
is. With the idle line cut and the name replaced by `{subtask}` in each line, the simulated
printer restarted and the plate sent again (delivery job `jb3e816c4`): Printing at once, `done`
18.6 s later. `make test-sim` with the scenario in place: 40 passed (it checks the scenario loads;
no test plays it). The walk and the scenarios' README now say to replace the name and to play the
scenario once by hand. The two trial files were removed afterwards.

### 6.10 Stop the daemon and start it again

`kill -INT` of the daemon: "stopping"; telemetry `daemon_stopping`, `why` keyboard, `ran_s`
999.6. Started again: its first line, the development-mode warning, then "idle: the printer is
finished, the relay is answering; waiting for a print"; no pairing code asked for;
`daemon_started` with `previous_run` clean and `paired` true. The walk's draft said it would say
"paired"; corrected.

### 6.6 The printer's network cut, approximated

The simulated printer frozen with `kill -STOP` (its connections stay open and it says nothing, as
behind a pulled cable), then at once the send (`jf9b9de3c`, accepted `queued`). Its stream:
"Waiting for the printer to show that no earlier print is about to start" (the restarted daemon
holding for the print it had sent before its restart), then at 15.4 s "Waiting for the printer
to answer". Cancel at 29.8 s: `202`, `cancel_requested` true; a second later `cancelled`, the
daemon saying "cancel requested; stopping before the print starts", "cancelled; it was never
started on the printer". `kill -CONT` afterwards.

**Found:** sending after the printer is already known unreachable is refused (the relay refuses a
send when the daemon cannot reach the printer), so the walk says to press Send at once after
pulling the cable.

### 3.2 Status

```
penguincam-printer 1.1.0
backend: http://127.0.0.1:23600
printer IP: 127.0.0.1
serial: SIM00H2S0001
printer: the printer at 127.0.0.1
daemon id: d588c0f99cb849714
pairing code: (none)
token: set
dev mode: yes
printer: answering, state finished
backend: reachable, waiting=False online=True
```

Run from the separately installed daemon of 1.1, beside the running one, which it did not
disturb.

### 3.4 Record, bounded

```
uv run --directory delivery python -m penguin_delivery_daemon record --home /var/tmp/penguin-h2s-walk/daemon --out /var/tmp/penguin-h2s-walk/recordings/01-idle.jsonl --seconds 10
```

"recording the printer's status documents to .../01-idle.jsonl", then "saved 1 status
documents to" it after ten seconds; the folder `recordings` was made by the command.

### 6.9 A file name with ":" and "?"

The pulley copied to `pulley: v3?.stl`, added, sliced (real Orca, lock held 03:40:32 to
03:43:59) and sent (delivery job `ja9825ae2`). The daemon waited about three minutes first for
the printer to show what became of its earlier print (the hold of a restarted daemon, settled
when the simulated printer reported that print ended), then: "uploading to the printer as
`pulley__v3_-20261129-1140-ja9825ae2.gcode.3mf`", uploaded, started, acknowledged ok. The card
showed the part as "pulley: v3?" ([picture while heating](printer-h2s-session-walk-trial/08-card-04.png),
[while printing](printer-h2s-session-walk-trial/08-card-06.png)).

### Stopping

`kill -INT` of the record command ("saved 31 status documents"), the daemon ("stopping"), the
front server (`relay_stopped`, `stop`) and the simulated printer. No process of the trial was
left running.

## The daemon of branch printer/printer-fixes-delivery

Read at its commit 17dad17 (then not yet on origin), which makes `--backend` required and
renames what the daemon calls itself. The walk's daemon commands parsed with it
(`test_session_walk_commands.py` run with that branch's daemon first on the path: 3 passed). Its
`pair` against the simulated printer printed `PenguinSlicer:  http://127.0.0.1:23600`,
`Settings: ...`, the pairing code and the run command; its `status` before pairing ended
"PenguinSlicer: not paired yet: waiting for the pairing code ... to be typed into PenguinSlicer,
in the printer details", as step 3.2 of the walk now says.

Read again on Sun 2026-11-29 at 946e9e0, now on origin: its daemon package
(`delivery/daemon/penguin_delivery_daemon/`) is unchanged since a45e245, only its tests having
grown. The walk's commands after the second review's fixes were checked against it: the guard
test, run by `unittest` with that commit's daemon package first on the path (its module file
printed from inside the test module to confirm it), gave 11 tests, OK.

## The review's second trial: 6.2, 6.4, 6.5, 6.8 and "When a step fails"

The review of pull request #76 found that steps whose PenguinSlicer side the simulated printer
can play had not been tried. This trial, Sun 2026-11-29 from 04:11 to 04:21 Pacific (12:11 to
12:21 UTC), on the same aarch64 Linux machine, tried them, with the substitutions of the table
above and these:

| In the walk | In this trial |
|---|---|
| Ports | front server 27416, slice service 27456, simulated printer MQTT 27883 and FTPS 27990 |
| `/var/tmp/h2s-session` | `/var/tmp/penguin-h2s-fix` |
| The usual (14 MB) and the largest (50 MB) plates, and the pulley | One plate of the repository's eight real parts, one instance each, sliced by the real Orca to 3,835,440 bytes in 14 s, sent every time |
| Something done at the printer's screen | A scenario of the simulated printer that plays it, each started by the walk's command of 1.2 with `--scenario`, the ports and `--keep-files` |
| A person in a browser | Chromium driven by Playwright for Python ([the driver](printer-h2s-session-walk-trial/fix-trial-driver.py)), one page kept open from pairing to the last send, the slice service stopped once the plate was sliced |

The pair command was typed as the corrected step 1.2 gives it (3.1's command with
`--printer-ports 27883,27990` added): it asked at once for the address, serial and access code
and printed the pairing code. The front server, the slice service (under the real-Orca lock,
held 12:11:54 to 12:13:21) and the daemon were started by 5.1's and 5.2's commands. The code
typed in the printer details at 12:12:30, Free at 12:13:00.

### 6.4: the share sent, at 256 KiB a second

The simulated printer started with `--upload-bytes-per-second 262144`. Send at 12:13:20. The
card: "Waiting for the computer beside the printer", "Waiting for the printer to answer", then
under "Sending the file to the printer" 41% (12:13:25.6), 53%, 60%, 68%, 76%, 82%, 89%, 96%,
100% (12:13:33.8), one a second; "Waiting for the printer to answer" again for four seconds
(the daemon: "waiting for a fresh report from the printer (its last is 19 s old)"), Starting,
Heating ("Printing: Heating the bed"), Printing 25%, then the last-print note "Your print
finished at 12:14 pm." The icon: Sending, "Sending 76%" (12:13:30), "Sending 100%" (12:13:40),
Heating, "Printing 25%", Free. In the log: `fetch_done` `took_ms` 97; `upload_done` `took_ms`
14850, `bytes` 3835440, `attempts` 1, `tls_version` TLSv1.2; `delivery_ended` `done`,
`to_printer_s` 25, `printed_s` 20. Pictures: [the card](printer-h2s-session-walk-trial/fix-6.4-card-sending.png),
[the icon](printer-h2s-session-walk-trial/fix-6.4-icon-sending.png).

### 6.5: Cancel sending during the upload

Send at 12:14:04.8; the card at 53% at 12:14:06.7, Cancel sending pressed at 12:14:06.8, the
card at 60% a moment later, then gone at 12:14:07.9 with the notice "Sending cancelled. Nothing
reached Bambu Lab printer and nothing will print." and the icon Free
([picture](printer-h2s-session-walk-trial/fix-6.5-after-cancel.png)). The daemon:

```
job j73caa567: downloading the sliced file
job j73caa567: uploading to the printer as clamp-plate-inner_plus7-20261129-1213-j73caa567.gcode.3mf
job j73caa567: cancel requested; stopping before the print starts
job j73caa567: clamp-plate-inner_plus7-20261129-1213-j73caa567.gcode.3mf was not on the printer
job j73caa567: cancelled; it was never started on the printer
job j73caa567 acknowledged: cancelled
```

The relay's `delivery_ended` `cancelled`. The simulated printer keeps no unfinished upload, so
there was nothing to remove; the listing of 3.3 was not taken, the simulated printer being
restarted for the next scenario at once.

### When a step fails, 1: the upload refused (`upload_refused`)

Send at 12:14:08. The daemon: "the upload did not work (the printer did not confirm that the
file arrived); trying again in 4s", the same "in 8s", then "... was not on the printer" and
"acknowledged: the printer did not confirm that the file arrived". The card: "Fetching the file",
"Sending the file to the printer" 0%, then at 12:14:31.7 "Print stopped", "The file could not be
sent to the printer.", "Check that the printer is switched on and on the shop network, then send
the print again.", no Details ([picture](printer-h2s-session-walk-trial/fix-fail-upload-refused-failed.png)).
The icon: Sending, "Sending 0%", Sending, Free. The log: three `upload_failed`, `attempt` 1, 2
and 3, `reason` "the printer did not confirm that the file arrived", `detail` "reply None;
library said: Connecting to FTP server...; Connected to FTP server; 200 OK.; Failed to execute
function: 550 Could not create file.; Connection to FTP server closed"; `delivery_ended` `failed`,
code `delivery.upload_failed`.

### When a step fails, 2: the upload cut (`upload_cut`)

Send at 12:14:32. The daemon: "the upload did not work (the printer has 16384 of 3835440
bytes); trying again in 4s", "in 8s", then "removed clamp-plate-inner_plus7-20261129-1213-j8ddef49d.gcode.3mf
from the printer" and "acknowledged: the printer has 16384 of 3835440 bytes". The card rose to
5%, then at 12:14:49.1 the same failure as above ([picture](printer-h2s-session-walk-trial/fix-fail-upload-cut-failed.png)).
The log: three `upload_failed` with `reason` "the printer has 16384 of 3835440 bytes" and
`detail` ending "EOF occurred in violation of protocol (_ssl.c:2437); Connection to FTP server
closed"; `delivery_ended` code `delivery.upload_failed`.

### 6.8: stopped at the printer (`stopped_at_printer`)

Send at 12:14:49. The card: Sending, Starting, Printing 10%, "Waiting for a person: paused at
the printer" ("The printer is waiting for someone: Paused at the printer"), Printing 12%, then
at 12:15:04.5 "Print stopped", "The print was stopped at the printer.", "Send the print again if
it should be printed after all.", no Details ([picture](printer-h2s-session-walk-trial/fix-6.8-stopped-at-printer-failed.png)).
The icon: Sending, Waiting, Failed. `delivery_ended` code `delivery.print_stopped`,
`to_printer_s` 5, `printed_s` 11.

### 6.8: a fault mid-print (`error_mid_print`)

Send at 12:15:14. Printing 10%, then at 12:15:24.6 "Print stopped" at 40%, "5 of 50 layer
reached", "The print failed partway through: the filament ran out.", "Look at the printer and
clear its screen, then send the print again.", and under Details "The printer reported error
0700 8011. The printer's screen shows the fault and its own help for it."
([picture](printer-h2s-session-walk-trial/fix-6.8-error-mid-print-failed.png)). The icon:
"Printing 10%", Failed. `delivery_ended` code `delivery.print_failed`.

### 6.2: the start command ignored (`start_ignored`)

Send at 12:15:34.7. The card: Sending, then Starting at 12:15:35.1, "The printer has the file
and has not shown the print yet" under it at 12:16:35.4 ([picture](printer-h2s-session-walk-trial/fix-6.2-start-ignored-not-shown.png)),
then at 12:21:17.5 "Print stopped", "The printer did not show the print as started within 300
seconds.", "Look at the printer before sending again, because the part may be printing
already.", no Details ([picture](printer-h2s-session-walk-trial/fix-6.2-start-ignored-failed.png)).
The icon read "Printing", with no share, from 12:15:44.8 to the end, while the card said
Starting. The daemon: "start accepted; waiting for the printer to report" the file, "the printer
has ... and has not shown the print yet (60s since the start command, 54s of fresh reports
without it)", several "waiting for the printer to report the print; it is not answering just
now, so the wait is not counted", "(301s since the start command, 264s of fresh reports without
it)", and "acknowledged: the printer did not start the file within 300s". The log:
`first_status_after_start` with `after_ms` 0, `shows_print` false, `printer_state` idle,
`stage_code` 255; the relay's `delivery_stage` `starting` (12:15:35.1), `start_not_shown`
(12:16:35.4), and `delivery_ended` `failed` with code `delivery.start_timeout` (12:21:17.5): 5
minutes 42 seconds after Send.

### The daemon alone, both routes of 1.1

Route 2: `make -C delivery daemon-tarball` wrote `dist/penguincam-printer-daemon.tar.gz` (this
branch's daemon, before the renaming change); `tar -xzf` of it, then into a new Python 3.12
environment `python -m pip install ./penguincam-printer-daemon` and `python -m
penguin_delivery_daemon --help`: it listed `{pair,run,status,record}`. Route 1: into another new
environment, `python -m pip install ./delivery/daemon` from the repository's folder: the same.

### Stopping

Each simulated printer by its process id as its scenario ended; then `kill -INT` of the daemon
("stopping") and of the front server. No process of the trial was left running.

## The second review's fixes: 3.3 with the access code read, and 4.6

**3.3, the access code read by `read -s`.** `read -s ACCESS` given `12345678` held eight
characters in bash and in zsh. The simulated printer was started by the walk's command with
`--mqtt-port 28883 --ftps-port 28990`, and the three commands of 3.3 run with
`--user "bblp:$ACCESS"` against `ftps://127.0.0.1:28990/` gave:

```
* SSL connection using TLSv1.2 / ECDHE-RSA-AES256-GCM-SHA384 / X25519 / RSASSA-PSS
(nothing: the simulated printer held no files)
< 550 No such file.
```

The simulated printer was then stopped by its process id. PowerShell's `Read-Host` was not tried.

**4.6, read the recordings**, on the first trial's two recordings (`01-idle.jsonl`, and the
record command's own file of the four simulated whole prints, `status-20261129-112239.jsonl`),
with their folders in place of the walk's:

- the main states: `5 FINISH`, `3 IDLE`, `4 PREPARE`, `20 RUNNING`, each one of the six known
  values, so nothing to add;
- the first `t` of each: 0.55 and 0.53;
- the longest silence while printing, by the walk's `jq` command, in the file of four prints:
  3.55 (the simulated printer sends every three seconds). A first form that took every pair of
  `RUNNING` lines across the whole file gave 458.63, the gap between two prints; the walk's
  command takes only two lines next to each other that both say `RUNNING`.

**The diagram** with Setup C added was rendered in Chromium with Mermaid 11 (dark theme,
strict): one `svg`, no syntax error, no sideways scroll at a 900-pixel page.

## The third review's fixes: a pair naming no folder, and 4.6's first line

The simulated printer was started by the walk's command with `--mqtt-port 23417 --ftps-port
23419`, and stopped by its process ids afterwards.

**3.1, a pair naming no folder**, in the Linux form, since the trial's computer is not Windows,
with the daemon's computer's home folder pointed at a scratch folder so that no real home was
touched, and `--printer-ports 23417,23419` added as in 1.2 (answers `127.0.0.1`,
`SIM00H2S0001`, `12345678`):

```
python -m penguin_delivery_daemon pair --backend http://127.0.0.1:8600 --dev --printer-ports 23417,23419
Connected to the printer  (SIM00H2S0001).
PenguinSlicer:  http://127.0.0.1:8600
Settings:       <scratch>/home/.penguin-delivery/config.toml
Pairing code:  MC5V-86JP
Start the daemon, if it is not running, and leave it running:
  python -m penguin_delivery_daemon run --home <scratch>/home/.penguin-delivery
```

The folder was then removed. The Windows commands of the check (`Test-Path`, `Remove-Item`) were
not tried.

**4.6, the first line's fields**, on a new recording of the idle simulated printer (pair into a
scratch folder, then `record --seconds 3`): the walk's two commands each gave `10`, and the first
`t` was 0.52. The printer library merges each message into its picture (`|=` in its message
handler), so a recording's lines only gain fields, as the step says.

**How to pair a printer, with no address**: `pair` with no `--backend` on an empty folder said
"error: pairing needs PenguinSlicer's address: the address your group opens PenguinSlicer at,
given as --backend, ..." and ended with 2; the guide now says the address is required the first
time.

## Not tried

Setup B (no SSH server on the machine) and Setup C (not to be offered a network address on a
shared machine); every step marked "Only at the real printer" in the walk; plates of 14 MB and
50 MB (the trial's plate was 3.8 MB); the listing after a cancel during the upload; `make -C slice
install` fetching Orca into a fresh clone; the printer library's own check (it reaches only a
printer's own ports); Windows.
