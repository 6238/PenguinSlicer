# Phase 3, lane `slice`: the record

Built Sat 2026-12-05 (Pacific) on the branch `phase-3/slice`, from `phase-3/hosting`, by an
agent with no owner present. What the slice service's builder's document lists under "To be
built" > "Phase 3: hosted on Railway" is built, with the slice container's image, which no
document described before. The details file now describes each item in its body
([Where it stands](../../../../slice/README-details.md#where-it-stands) names the sections),
and [the guide](../../../../slice/README.md) matches.

## What was built

| Item | Where it is described | Tests |
|---|---|---|
| 1. The time limit and the places as settings (`PENGUIN_SLICE_TIME_LIMIT_S` 240, `PENGUIN_SLICE_MAX_RUNNING` 1, `PENGUIN_SLICE_MAX_WAITING` 4), each refused at start, naming it, exit 2 | [Settings](../../../../slice/README-details.md#settings) | `test_limits.py`, `test_web.py` (refusals at start, a time limit set fires `slice.timeout` through the replaced timer, two stand-in Orcas at once), `test_cli.py` |
| 2. The hosted memory ceiling: the image sets `PENGUIN_SLICE_MAX_PEAK_MB=6000`; the container's own limit is set in Railway | [Settings](../../../../slice/README-details.md#settings), "Sizing the host" under Plate limits | the setting's tests, as before |
| 3. The measurement method: `measure_plate.py --series` (plates of rising weight to past 6,000 MB, each printing peak, elapsed and processor time), its stop rule raised to 7,168 MB and its time limit to 1,800 s, Orca's processor time from `wait4` | [Measuring on the slice container](../../../../slice/README-details.md#measuring-on-the-slice-container) | `test_limits.py` `TestMeasurePlate` |
| 4. A comment line `: keep-alive` on a quiet progress stream, never a repeated report | Progress, cancellation and cleanup | `test_jobs.py`, `test_web.py` |
| 5. Orca as a Unix user of its own (`PENGUIN_SLICE_ORCA_USER`) | [Orca as a Unix user of its own](../../../../slice/README-details.md#orca-as-a-unix-user-of-its-own) | `test_orca_user.py`, `test_service.py`; the image's checks |
| 6. A new Orca version is a new image | [The slice container](../../../../slice/README-details.md#the-slice-container) | the image's build (an unresolved library fails it; a real slice of the sample part ends it) |
| 7. Reached only over the private network: `--host ::` on one dual-stack socket, port 8640 | The slice container | `test_cli.py` `test_on_the_ipv6_any_address_serve_answers_ipv4_and_ipv6`; the image's checks |
| 8. Two versions side by side: the previous release's examples kept and the new service held to them | [Two versions side by side at a deploy](../../../../slice/README-details.md#two-versions-side-by-side-at-a-deploy) | `test_previous_release.py` |
| 9. The log: the final line's wait, bytes, counts and processor time; `slice_near_limit`; `slice_service_load` once a minute; tracebacks on the web server's own messages | Progress, cancellation and cleanup, "The log's lines for sizing" | `test_jobs.py` `TestTheLogsNewLines`, `test_web.py`, `test_orca_runner.py`, `test_cli.py` |
| The slice container's image: `slice/Dockerfile`, `.dockerignore` at the root, `slice/container/` (start command, image checks, stand-in Orca that tries to escape, real smoke slice), `make image`, `make image-check`, `make previous-release` | The slice container | the image's checks (`slice/container/check-image.sh`) |

## Rulings

- **How Orca is started as another user, and stopped.** Stopping Orca's process group needs
  `CAP_KILL` once Orca is another user, and starting it as that user `CAP_SETUID` and
  `CAP_SETGID`. The start command (`slice/container/as-the-service.sh`) starts as root and
  at once runs `setpriv` to the user `penguin` with those three as ambient capabilities and
  the bounding set cut to them, then `tini` as PID 1 and the slice service under it. Nothing
  else runs as root. `CAP_SETUID` lets the slice service become any user, so it is
  privileged in that sense; the split guards against a flaw in Orca, and against a mistake in
  the slice service that writes where it should not, not against code run inside the slice
  service. The fully unprivileged alternative, a small root helper that only starts and
  signals Orca, was judged more code than this phase needs. The slice service refuses to
  start, naming `PENGUIN_SLICE_ORCA_USER`, without the three capabilities, rather than run
  an Orca it could not stop; unsetting that variable in Railway runs Orca as the slice
  service again if Railway's runtime does not grant them.
- **What Orca can write.** Its output folder only (mode 2770, the group `orca`), its inputs
  read, the folders above passed through but not listed; the slice service's umask is 077;
  `/tmp`, `/var/tmp` and every world-writable path of the image are closed to it. After each
  run, as `orca`, the processes `orca` left are killed (only when no other Orca of the
  process runs) and the output folder is made the group's, so a hostile Orca cannot leave
  undeletable files. A sliced file `orca` wrote is copied into one of the slice service's
  before it is delivered. `/dev/shm` and `/dev/mqueue`, which the runtime mounts, stay
  writable by every process.
- **tini as PID 1.** Railway's SIGTERM goes to PID 1; `tini` passes it to the slice service
  and reaps orphans Orca leaves. The entry point is in exec form.
- **The port is 8640**, the code's default, fixed: the front server reaches
  `http://<service>.railway.internal:8640` (the service is to be named `slice`, *proposed*;
  *superseded: it is `penguinslicer-slice`, by [the hosting design](../../../specs/2026-12-05-phase-3-hosting-design.md)*).
  The private service ignores Railway's `PORT`.
- **The image's build does not run the upstream check** (minutes and a gigabyte or two at
  every deploy, against the fast-loop rule); the install script's own library check and a
  real slice of the sample part run in the build instead. The upstream check runs when the
  pin moves, with `make upgrade-orca`.
- **Base image** `python:3.12-slim-trixie` (glibc 2.41), with the package list of
  README-details "Orca Slicer" (that of the PenguinCAM precedent) plus `tini`. `uv` 0.8.14 is
  copied from its published image; the environment is `uv sync --frozen --no-dev`.
- **Settings' ranges:** time limit 1 to 86,400 s, running 1 to 16, waiting 0 to 100. The
  slice service does not enforce "never more Orcas than fit in memory"; it is the rule for
  whoever sets `PENGUIN_SLICE_MAX_RUNNING`.
- **Near miss:** a line for each limit passed beyond 80 percent but not beyond the limit
  itself (a slice over a limit has its own error or `memory_note`), on any final state.
- **The once-a-minute memory** is the slice service process's resident memory plus that of
  every process in the group of each of its children (the Orcas), not the cgroup's figure.
- **The measurement series** uses the organic body scaled 1.5 to 2.8 times (to 308 x 252 x
  280 mm) for the plates past 1 GB, and stops after the first plate stopped at the stop
  rule.
- **The previous release's examples** were copied from the examples at `cf0afac` (main at
  the end of the printer work), before this lane changed `events.txt`.
- **`.dockerignore`** excludes `.git`, so an image's build has no git history: the front
  server packs the connector with "build time not known" in an image unless its lane
  decides otherwise.

## Contract changed (another lane may depend on it)

- [The slice service's HTTP interface](../../../../contracts/slice-http-interface.md), the
  progress stream: a quiet stream sends `: keep-alive` and a blank line every 15 s and never
  repeats a report; [examples/slice-http/events.txt](../../../../contracts/examples/slice-http/events.txt)
  now has the comment line where the repeated report was. The front server already passed
  comment lines over (`following.reports_of`), so no front server code changed.

## Files touched outside the lane's folders

- `front/tests/slice_standin.py` (a `keep_alive` emission beside the phase 2 `repeat`),
  `front/tests/test_slice_standin.py` (the example stream now uses it),
  `front/tests/test_following.py` (the example's sequences): the contract's rule that a
  change to it changes both components' tests in one commit.
- `.dockerignore` at the repository's root (the brief's).
- [CLAUDE.md](../../../../CLAUDE.md): the slice row's other targets gain `image`,
  `image-check`, `previous-release`.

## Targets missed, and what could not be verified here

- **No docker daemon in this container** (`docker info`: no socket at
  `/var/run/docker.sock`, no `dockerd`, no root), so `make -C slice image` and
  `make -C slice image-check` were **never run**. The Dockerfile, the start command and the
  four checks are unproven; the first run of `make -C slice image-check` on a machine with
  docker is the proof, and may need fixes. What was checked here: `uv sync --frozen
  --no-dev` from the lock, the imports, `sh -n` of the shell scripts, that trixie's
  `util-linux` ships `setpriv` and that `tini` is a trixie package, setpriv's order of
  operations in util-linux 2.41's source (it keeps capabilities across the change of user
  and raises the ambient set after it), and the stand-in escaping Orca run as this user.
- **Two Unix users could not be exercised here**: this container has one user and no
  `newuidmap`, so the confinement is checked only by the image's checks. The fast suite
  covers everything one user can show (Popen's arguments, the modes shared, the sweep's
  command and its shell, the refusals).
- **x86_64 not built.** Railway's architecture is believed to be x86_64; `make -C slice image
  PLATFORM=linux/amd64` builds it with QEMU where docker has it.
- *Seen since, in [the slice-image record](slice-image.md):* **On Railway, still to see:** that the runtime grants `CAP_KILL`, `CAP_SETGID` and
  `CAP_SETUID` to the start command (the slice service refuses to start otherwise), that the
  private name answers on port 8640 over IPv4 and IPv6, that the service has no public
  domain, and the measurement itself.
- **The measurement** was run here only on the lightest plate (`mechanism`: 306 MB, 3.1 s,
  11.9 s of processor time, the real Orca 2.4.2, aarch64). On Railway, from a shell in the
  running slice container (`railway ssh`, exact form not checked), run
  `/app/slice/container/as-the-service.sh measure --out /work/measured.jsonl` while nobody
  is slicing (its sweep and the service's can kill each other's Orca), with the container's
  memory limit allowing 7,168 MB for Orca beside the service. It stops after the first
  plate past the stop rule; the heaviest plate may take many minutes.
- **The part store's limit on disk** for the slice container stays at its one-machine
  default of 1,024 MB; its disk was not measured and setting it is not in this lane's list.

## Commands

```
make -C slice sync                         # the environment (no Orca needed for the fast suite)
make -C slice test                         # the fast suite, random order: 2,203 passed in about 28 s
make -C slice test-flakes RUNS=4 WORKERS=4 # four random orders: each passed, 9 to 13 s
make -C slice coverage                     # 100 percent of branches
make -C front test                         # after the stand-in change: 2,416 passed in about 20 s
python3 contracts/scripts/check_user_words.py && python3 contracts/scripts/check_to_be_built.py \
  && python3 contracts/scripts/check_no_old_name.py
make -C slice image                        # needs docker (not run here)
make -C slice image-check                  # needs docker (not run here)
```
