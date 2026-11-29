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
restarted with it. The plate sent again with the walk's `curl` (`POST /api/printer/deliveries`,
answered `queued`, delivery job `j42f858ff`).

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

## Not tried

Setup B (no SSH server on the machine) and Setup C (not to be offered a network address on a
shared machine); every step marked "Only at the real printer" in the walk; the share sent rising
during an upload (the trial's file was 110 KB); a cancel during an upload; the printer library's
own check (it reaches only a printer's own ports).
