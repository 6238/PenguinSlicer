# Phase 3, lane `slice-image`: the record

Done Sat 2026-12-05 between 18:00 and 18:40 PT on the branch `phase-3/slice-image`, from
`phase-3/hosting`, by an agent with no owner present. The slice container's image, never
built before ([the slice lane's record](slice.md)), was built by Railway and deployed as a
new service `penguinslicer-slice` in the `staging` environment of the Railway project
"Popcorn Penguins", its checks were run inside the running container, and the measurement
series was run there once.

**Superseded in part (marked Sat 2026-12-05, evening):** the ruling on the draining time (300 s) by
[the hosting design](../../../specs/2026-12-05-phase-3-hosting-design.md#the-slice-service-at-railway)
(30 s, with the slice service's own stop bound of 20 s); the ruling on the service's name
being kept open in the documents (it is `penguinslicer-slice`); and "State left on Railway"
by [lane hosting's record](hosting.md#what-exists-at-railway-and-cloudflare-now-sat-2026-12-05-1900-pt)
(the service runs in `production`; its `staging` entry is empty). Each is marked where it
stands.

## What was done

- **The image builds on Railway at the first try.** `railway up` of the worktree's root
  (16 MB uploaded once `.railwayignore` keeps `docs/` and what is made on one machine out),
  `RAILWAY_DOCKERFILE_PATH=slice/Dockerfile`. Orca 2.4.2 installed for linux-x86_64 and
  the smoke slice in the build passed (50 layers, as root).
- **Two faults found on Railway and fixed at their cause:**
  1. Orca kept the slice service's three capabilities in its *inheritable* set (`CapInh`
     `0xe0`; the permitted, effective and ambient sets were empty, and `no_new_privs` was
     set, so it could not use them, but the image's check demands every set empty).
     `slicer._child_setup` now also calls `capset` with every set empty, after clearing
     the ambient set; the buffers are made at import, since the child may not allocate. The
     check then passed.
  2. `check_confinement.py` expected `tini` as PID 1 and Orca's supplementary groups to be
     `[orca]`. On Railway, with a draining time set, PID 1 is Railway's `rlwy-init` (root),
     `tini` PID 2 and the slice service PID 4; and Popen's `extra_groups=[]` leaves Orca
     no supplementary group at all, which is stricter. The check now finds `tini` as PID 1
     or the child of PID 1, and accepts no supplementary group or only Orca's own.
- **`tini -s`.** Not PID 1 on Railway, `tini` registers as a subreaper so it still reaps
  what Orca leaves. Settled by what was seen: SIGTERM at a deploy reaches the slice service
  through `rlwy-init` and `tini`, so `tini` stays.
- **The checks without docker.** `slice/container/check-container.sh` (new) holds what
  `check-image.sh` checked inside the container, plus the private name over IPv4 and IPv6
  and the absence of a public domain; it runs as root in the container from `railway ssh`.
  `check-image.sh` (docker) now runs it with `docker exec` and keeps only the start and the
  `docker stop`. The stop on Railway is read from the replaced deployment's log. The
  commands are in [The slice container's checks](../../../../slice/README-details.md#the-slice-containers-checks).
- **The documents.** The slice service's details ("The slice container", the new "The
  slice container's checks", "Measuring on the slice container" with the table, "Settings",
  "Where it stands", "To be built") and the guide ("What is built and what is not",
  "Unmeasured", the opening of "How well it must do it") now say what was seen; the
  `Makefile`'s and the tests' comments no longer send the reader to docker alone.

## The checks on Railway

All passed, Sat 2026-12-05 18:10 to 18:11 PT, in the deployment `388391de`:

| Check | Seen |
|---|---|
| Answers over IPv4 and IPv6 | `127.0.0.1`, `::1`, and `penguinslicer-slice.railway.internal:8640` with `curl -4` (10.192.x.x) and `curl -6` (fd12:...): 200 each. The private name resolves to one address of each family |
| No public domain | `RAILWAY_PUBLIC_DOMAIN` unset; none was ever given |
| The processes | PID 1 `rlwy-init` (root), PID 2 `tini -s` and PID 4 the slice service, both uid 10001 (`penguin`), `CapEff` and `CapBnd` `0xe0` (`CAP_KILL`, `CAP_SETGID`, `CAP_SETUID`): Railway's runtime grants the three, so `PENGUIN_SLICE_ORCA_USER=orca` stays |
| Orca confined | the stand-in Orca ran as uid/gid 10002 with no supplementary group, every capability set empty (after fix 1), `no_new_privs` 1, umask 007; every write and read outside its own folders refused; no writable folder but its own; cleaned up |
| The real Orca slices | as `orca`: 50 layers, 97 MB, 1.2 s |
| It stops | at the deploy of 18:09 PT the replaced deployment logged `slice_service_stopping` (`drained` true) and `slice_service_stopped` (`how` `drained`, no file lost) at 18:10:30, two seconds after the new one logged `slice_service_started` at 18:10:28 |

## The machine

`uname -m` x86_64; AMD EPYC 9655P 96-Core; `nproc` 8; `cpu.max` `max 100000` (no quota);
`memory.max` 8,000,000,000 bytes; Railway's `serviceInstanceLimits` for the service: 8 vCPU,
8,000,000,000 bytes, 1,000 processes. `MemTotal` grows on demand (2.5 GB idle, 6.5 GB
during the measurement). The process ran as root before `setpriv`; Railway's `PORT` is
ignored. The cgroup's `memory.peak` over the whole series was 3,058 MB.

## Build and start times

- First build (empty cache), Sat 2026-12-05: `railway up` called 18:04:05 PT, archive
  received 18:04:22, the distribution's packages 18:04:23 to 18:04:45 (22 s), Orca
  downloaded and extracted 18:04:45 to 18:04:47 (2 s), environment 2 s, smoke slice 0.3 s,
  the permissions step 10 s, export and push 18:04:50 to 18:05:19 (push 15.4 s): **57 s**
  from the archive's arrival to the image pushed, 74 s from the call.
- Rebuild with only code changed: archive 18:09:53, pushed 18:10:14: **21 s**.
- Start: `slice_service_started` 6 s after the push (18:05:19 to 18:05:25.9) on the first
  deploy, 14 s on the second (where the new container started while the old one was still
  up). From `railway up` to the first answer: 80 s cold, 53 s warm.

## The measurement

`/app/slice/container/as-the-service.sh measure --out /work/measured.jsonl`, started
detached from `railway ssh` at 18:11:00 PT, ended about 18:14:30 PT, nothing else slicing.
Orca as `orca`, stop rule 7,168 MB, time limit 1,800 s.

| Plate | Inst. | cm3 | Supp. | Peak MB | Est. MB | s | CPU s | Exp. s | File MB |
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

Every plate `ok`. The six reference plates: memory within 7 percent of the aarch64 figures,
1.2 to 1.8 times slower; Orca uses 2.4 to 3.7 of the 8 processors.

`measure_plate.py --fit` of these rows:

| Fit | Base MB | Per instance MB | Per cm3 MB | Supports factor |
|---|---|---|---|---|
| least squares | 346.6 | 11.84 | 0.168 | 1.40 |
| envelope | 300.0 | 40.0 | 0.27 | 1.22 |
| in the code now | 73 | 11.4 | 0.79 | 1.29 |

### What the figures say, proposed for the orchestrator (no limit was changed)

- **Memory ceiling 6,000 MB: keep it, untested at the top.** Nothing in the series came
  near it (2,562 MB at most), because the scaled body costs 0.2 to 0.4 MB a cm3, not the
  0.5 the series was planned on. The container's 8,000,000,000-byte limit (7,629 MiB) is
  above the 6,902 MB calculation and the stop rule's 7,168 MB beside the slice service's
  48 MB idle. To see the ceiling, the series needs heavier plates, which the plate cannot
  hold as one body: many instances of a heavy part (the 150 pulleys passed 2,500 MB on
  aarch64), or the six bunnies with supports (2,569 MB on aarch64) and more. That is a
  change to `SERIES`, the builder's, not made here.
- **Time limit 240 s: keep it.** The slowest plate took 29.8 s, so 240 s is eight times
  it; time grew a little more slowly than memory over the series (about 11 s per GB above
  the first gigabyte), so a plate at 6,000 MB would take of the order of 70 s if the trend
  holds, inside the limit. With the start of about 6 to 14 s, the limit and a start stay
  under the wizard's 300 s.
- **Places: one running, four waiting, keep.** Orca used at most 3.7 of 8 processors, so
  a second Orca would find idle processors on this plan; but two Orcas at the ceiling do
  not fit 8 GB (7,404 MB by the guide's calculation plus the slice service). Raising
  `PENGUIN_SLICE_MAX_RUNNING` to 2 needs the ceiling at about 3,000 MB or a larger limit.
- **The models.** The memory model in the code over-estimates the scaled body three to six
  times; the time model up to 3.6 times. A refit from these rows alone (least squares
  above) would under-estimate the bunny, which costs about 1 MB a cm3 on aarch64; the two
  sets should be fitted together, and the estimates are only logged, so nothing waits on
  it. Proposed: refit on the union of these rows and the aarch64 rows once a heavier plate
  is in the series.

## Rulings

- **The service's name** is `penguinslicer-slice`, as the orchestrator gave it, not the
  details' *proposed* `slice`; the front server reaches it at
  `penguinslicer-slice.railway.internal:8640` in this project. The documents keep the name
  open ("the slice service's name in Railway"). *(Superseded in its last sentence: the
  hosting design and the settings file name it.)*
- *Superseded by [the hosting design](../../../specs/2026-12-05-phase-3-hosting-design.md#the-slice-service-at-railway):
  the draining time is 30 s.* **Draining time 300 s** (`RAILWAY_DEPLOYMENT_DRAINING_SECONDS`):
  the time limit of 240 s with a minute to collect the sliced file. Not seen with a slice
  running.
- **The container's memory limit was not set by hand.** The merged limit Railway reports
  for the service is already 8 GB, above what the details ask (6,902 MB); setting a
  replica limit is a service setting of the owner's choosing.
- **`railway ssh` needed an SSH key.** A throwaway ed25519 key, held only in an ssh-agent
  in the agent's scratch folder (no key file kept), was registered with Railway as
  `penguinslicer-slice-agent` for the session and removed at its end; the host key was kept
  in the scratch folder, nothing written under `$HOME`.
- **No new make target for the Railway checks.** They need a project, an environment and a
  service name, and they reach outside the container, so they are documented commands, a
  calibration run, not a target a suite could call.

## Files touched outside the lane's folders

- `.railwayignore` at the repository's root (new): keeps the `railway up` archive at 16 MB.
  The front server's image reads nothing it excludes.
- [CLAUDE.md](../../../../CLAUDE.md): the slice row's `image-check` names the Railway checks.

## What could not be verified here

- The front server reaching the slice service over the private network (no front server in
  this environment); the slice service answered its own private name on both families.
- A stop at a deploy while a slice runs, and how long Railway then waits.
- Any plate between 2,600 and 6,000 MB, on any machine.
- Whether the merged 8 GB limit is the plan's ceiling or a default that may be raised.

## State left on Railway

*Superseded by [lane hosting's record](hosting.md#what-exists-at-railway-and-cloudflare-now-sat-2026-12-05-1900-pt):
the service was then deployed in `production`, and its `staging` entry emptied of its
deployment and variables; it is listed among
[what the trials leave behind](../../../specs/2026-12-05-phase-3-hosting-design.md#what-the-trials-leave-behind).*

- Project "Popcorn Penguins" (`5efcca6a-ec51-449a-8bd2-e5d42569d74f`), environment
  `staging` (`2cd212eb-54a3-4422-a452-fbb7bc6732ef`), one new service
  **`penguinslicer-slice`**, id `65907c4b-0bed-4744-9349-2a65b8e5693f`, its staging
  instance `9c6f2a96-5f6c-464e-990c-b4e3ef4d655b`. Creating it with the staging
  environment's id made no instance in `production`.
- Its variables: `RAILWAY_DOCKERFILE_PATH=slice/Dockerfile`,
  `RAILWAY_DEPLOYMENT_DRAINING_SECONDS=300`. No secret, no public domain, no volume, no
  replica limit set by hand (Railway's merged limit: 8 vCPU, 8 GB), source: `railway up`
  uploads (no repository connected, so no deploy on push).
- Deployed: the branch's commit `d9bff62` (deployment `fbe374df`, Sat 2026-12-05 18:19 PT),
  running and idle, one slice service process; `check-container.sh` passed on it again.
  The deploy replaced the measured container (its stop logged `slice_service_stopped`,
  `drained`, two seconds after the new one started, as before), so the measurement's rows
  live only in this record.
- No other service, variable, setting, domain or volume of the project was touched; the
  only reads of others were the project's list of services and environments.

## Commands

```
make -C slice sync && make -C slice test     # 2,203 passed in about 30 s
python3 contracts/scripts/check_user_words.py && python3 contracts/scripts/check_to_be_built.py \
  && python3 contracts/scripts/check_no_old_name.py
# On Railway (README-details "The slice container's checks"):
railway up . --path-as-root --project <project> --environment staging --service penguinslicer-slice --detach
railway ssh --project <project> --environment staging --service penguinslicer-slice \
  -- /app/slice/container/check-container.sh
```
