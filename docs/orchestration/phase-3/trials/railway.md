# Trial: Railway and Cloudflare in front of it, Sat 2026-12-05 17:13 PT

## Short answer

- No volume: new container starts; at Active the name (and public edge) moves to it; old gets
  SIGTERM 0.3 to 4 s later and lives out the drain. The name never resolved to two containers.
- Volume: old gets SIGTERM, drains in full, is killed, then the new one starts: no answer for
  the drain plus about 6 s. Adding the volume ran two containers at once for 27 s.
- Drains of 120, 300, 900 s were honoured (value plus about 15 s); unset gives about 45 s, not 0;
  1800 NOT TESTED. The value in force for the new deployment is the one applied.
- A pooled keep-alive connection keeps reaching the old container until its kill, then one
  "remote end closed"; fresh connections by name reach the new one from the switch.
- Failing release: with a health check the old one serves on; with no health check, or with a
  volume, the service went down.
- Machine: x86_64, AMD EPYC 9655(P), 2 processors, 1.00 GB limit (workspace still on Trial);
  root, writable 26 GB disk, `PORT=8080`. 7 GB not testable: stalled at 957 MB.
- Railway edge: 100 MiB up and 50 MiB down whole, events unheld, 130 s silence fine. Cloudflare:
  101 MiB gets 413, events unheld, 524 at 125 s, Python's default user agent refused (403 1010),
  a named one never challenged, bypassable with a forged `CF-Connecting-IP` (use `X-Real-IP`).
- Public deploy with a health check: no request failed; in-flight requests and an open event
  stream finished on the old container (stream until its kill, then a clean end of stream).
- Polling Railway's API every few seconds locked the token out for about 40 minutes.

Run by the agent in a throwaway project, `penguinslicer-trial`, in the owner's own Railway
workspace (one environment, `production`, region `iad`, created Sat 12-05 17:13 PT). All times
below are Pacific on Sat 12-05 (container clocks in UTC, converted).

How it was seen: two private services, `inner` and `vol`, each a small Python server run as the
container's command in exec form, which makes a random id at start, logs its start, its
SIGTERM and every second after SIGTERM, and keeps answering after SIGTERM. A public service,
`outer`, resolves `inner.railway.internal` and `vol.railway.internal` four times a second,
asks every address the name resolves to, keeps asking an address for up to 40 minutes after
it leaves the name (shown as "gone"), and asks once more by name as a client would. It records
which id answered, and whether that container had already had SIGTERM. The timelines below are
outer's record; the SIGTERM times come from the same record (the first answer marked "after
SIGTERM"), so they are within about half a second (a few seconds where vanished addresses
slowed the loop).

## A. What Railway does at a deploy of a private service

### The order without a volume (SEEN 17:14 to 18:14 PT, ten deploys)

Every deploy without a volume went the same way, whether started by `railway up`, by setting a
variable, by `railway redeploy`, or with a health check:

1. The new container boots and starts while the old one serves.
2. When the new one is Active (at start with no health check, at the first 2xx of the health
   check with one), the private name moves to it: from that probe on, the name resolves only
   to the new container's addresses (one IPv4 `10.x`, one IPv6 `fd12:...`), and a request by
   name reaches only the new one. Never did the name resolve to both, and no probe by name
   failed during any successful deploy.
3. About 0.3 to 3 s later the old container gets SIGTERM. It keeps its network: it answered
   on its own address after SIGTERM until it was killed.
4. The old one is killed some time later (below).

Example, a `railway up` with no health check (17:16:46 PT): new container started 17:17:13.85;
name moved to it 17:17:14.12; old got SIGTERM 17:17:15.00; old answered on its own address
until 17:17:57.6, then refused.

So there is a window, from Active until the kill, in which two containers are alive and the old
one still answers anyone who reaches its address directly (an open connection, a cached
address). New work arriving by name always went to the new one.

### Draining (SEEN; 1800 NOT TESTED)

| `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` | SIGTERM to kill of the old container | When |
|---|---|---|
| not set (documented default 0) | about 42 to 45 s, four times. The old container's log shows a second SIGTERM about 33 s after the first, then the kill about 10 s later. A zero-second drain was never seen | 17:15, 17:17, 17:19 PT |
| 30 | about 45 s (as with none) | 17:20 PT |
| 120 | 135 s: SIGTERM 18:05:19.97, second SIGTERM 18:07:25.1 (125 s), last answer 18:07:34.9 | 18:05 to 18:07 PT |
| 300 | 315 s: SIGTERM 18:08:18.17, second SIGTERM 18:13:23.3 (305 s), last answer 18:13:33 | 18:08 to 18:13 PT |
| 900 | 914 s: SIGTERM 18:14:33.87, second SIGTERM 18:29:37.9 (904 s), last answer 18:29:47.7 | 18:14 to 18:29 PT |
| 1800 | NOT TESTED (dropped for time; 900 was honoured in full, so no ceiling was met up to 900) | |

The pattern is the same each time: SIGTERM, a second SIGTERM at the drain plus about 5 s, the
kill about 10 s after that. Unset or 30, the second SIGTERM came at about 33 s, so the floor is
about 30 s of drain, not 0.

The value that counts is the one in force for the new deployment, not the one the old
deployment started with: the 120 run's old container had started with 30, and lived 135 s. So
changing the variable and deploying applies the new drain to the container being stopped.
With the variable set, the server ran as PID 2 instead of PID 1 (some wrapper is PID 1 and
passed SIGTERM on).

During draining the private name reaches only the new container; the old one is reachable
only on its own address and keeps answering there.

### Overlap (SEEN 18:06 to 18:08 PT, on `vol`)

With `RAILWAY_DEPLOYMENT_OVERLAP_SECONDS=30`: name moved to the new container at 18:07:16.7;
the old got SIGTERM at 18:07:50.9 (34 s later, so the overlap delays the SIGTERM); the old was
killed about 42 s after that. During the overlap the name resolved only to the new container.
With overlap 0 (all other runs) SIGTERM came 0.3 to 3 s after the switch.

### With a volume (SEEN 18:17 to 18:22 PT, on `vol`, a 500 MB volume at `/data`)

- Adding the volume itself redeployed the service, in a different order: the old container got
  SIGTERM first (18:17:39.0), the new one answered by name 16 s later (18:17:55.1) while the
  old one, already under SIGTERM, still answered on its address until 18:18:22.6. So during that
  change two containers answered at once for about 27 s.
- An ordinary deploy with the volume attached (`railway up` at 18:18:36): old got SIGTERM at
  18:19:01.9 and answered until 18:19:11.7 (killed after about 10 s, no draining set); nothing
  answered from 18:19:11.7 until 18:19:18.0 (a gap of about 6 s, measured coarsely); then the
  new one answered. No moment with two containers answering. The old was fully gone before the
  new one answered.
- Draining is honoured before the stop, and the new container waits for it: with
  `RAILWAY_DEPLOYMENT_DRAINING_SECONDS=60` (set at 18:19:27, which deployed), the old container
  got SIGTERM at 18:19:41.5, kept answering by name for exactly 60 s (until 18:20:41.4), nothing
  answered until 18:20:47.7, and then the new one answered. So with a volume the drain is an
  outage for new work: a drain of 250 s means about 256 s in which only a container under SIGTERM
  (or nothing) answers. Never were two containers answering in an ordinary deploy with the volume.

### A deployment that fails (SEEN 18:09 to 18:25 PT, on `vol`)

| Case | What happened |
|---|---|
| New container exits at start, health check set (timeout 60 s) | Deployment FAILED; the name never moved; the old container served throughout, no failed probe |
| New container answers but its health check returns 503 | Deployment FAILED after the timeout; the name never moved to it; the old served throughout |
| New container exits at start, **no** health check | The deployment was made Active; the name moved to the failing container at once (every probe failed from 18:11:01); the old one got SIGTERM 4 s later and was killed at 18:11:47. **The service was down** until a good deploy |
| New container exits at start, health check set, **with the volume** (drain 60 s) | The old one got SIGTERM first (18:21:15.7), drained 60 s, was killed (last answer 18:22:15.6); the new one failed; the deployment was marked FAILED and the old one was **not** brought back. Nothing answered from 18:22:19 until the service was deleted at 18:25 (at least 3 minutes, no sign of recovery) |

### Time from the deploy command to the first answer (SEEN)

`railway up` of a tiny image (python:3.12-slim plus one file): command at 17:16:46.1; build log
17:17:01.6 to 17:17:03.1 (about 15 s queued, build about 2 s from cache); "Booting VM"
17:17:10.8; process start 17:17:13.8; first answer by name 17:17:14.1: 28 s in all. With a health
check (17:18:37): 22 s to the first answer by name, the health check passing 0.4 s after the
process started. A redeploy or a variable change reuses the built image: 5 to 6 s from the
command to the new process.

### Restart and redeploy (SEEN 18:05 PT, on `vol`, no volume)

- `railway restart`: no new container. The running process got SIGTERM (18:05:08), answered for
  10 s, was killed, nothing answered for about 8 s, and a new process started in the same
  container on the same addresses (18:05:26). An outage of about 8 s, with no overlap.
- `railway redeploy`: same order as a deploy (new up, name moved, then SIGTERM to the old).

### Reachable from the internet without a public domain? (SEEN 17:14 PT)

No way found. `inner-production.up.railway.app` returns Railway's 404 "Application not
found"; a request to `outer`'s domain with `Host: inner-production.up.railway.app` or `Host:
inner.railway.internal` returns the same 404; `inner.railway.internal` does not resolve outside;
its addresses are private (`10.x`, `fd12:`). (`inner.up.railway.app` answered, but it is someone
else's application.)

### Private network: binding and addresses (SEEN)

- A new environment is dual-stack: `inner.railway.internal` resolved to one IPv4 (`10.x`) and
  one IPv6 (`fd12:...`) address, one of each per container, normally and during a deploy (the
  pair is replaced at the switch, never four at once). Before a service's first deployment the
  name does not resolve.
- Binding `0.0.0.0` works over IPv4: the probe by name and by IPv4 reached it, the IPv6 address
  refused (17:14 PT). Binding `::` with dual-stack answered on both.
- The health check tries the container's private IPv6 address first (its failures before the
  server listens name `http://[fd12:...]:8080/health`), but a server bound to `0.0.0.0` alone
  still passed it, over IPv4 from `100.64.0.1` (SEEN 18:30:52 PT on `outer`). Binding `::`
  (dual-stack) answers both and is the safer choice for anything reached by name.

### What follows for the design

- (1) One copy taking work: the name never reached two containers, so new work sent by name goes
  to one only. But without a volume the old container lives on after SIGTERM, reachable on its
  address, for the whole drain; a client that keeps an open connection or a resolved address
  can still give it work, and a pooled keep-alive connection does exactly that (section F). The
  slice service must refuse new work once it has SIGTERM (and close idle keep-alive
  connections), and its callers must either open a new connection per slice job or treat a
  refusal as "ask again by name". A volume is not a clean guard: the change that adds it ran two
  containers at once, and with it every deploy becomes an outage the length of the drain.
- (2) A stopping slice service needs about 250 s: drains of 300 s and 900 s were honoured in full
  (plus about 15 s). Set the variable before the deploy that needs it: the value in force for the
  new deployment is applied to the container being stopped.
- (3) No interruption: always set a health check. Without one, a release that fails at start takes
  the service down. With a volume, a failing release also takes it down (the old one is already
  gone) and every deploy has a gap of the drain plus about 6 s; so the private service should
  have no volume.

## B. The machine

What was done: the trial server's `/machine` route was read from `outer` (public) and from
`inner` (through `outer` over the private network) on Sat 12-05 17:14 PT; a third service,
`mem`, allocated and touched memory in steps on Sat 12-05 17:18 to 17:20 PT and was then
deleted.

| Item | Seen (SEEN Sat 12-05 17:14 PT unless noted) |
|---|---|
| Architecture | `x86_64` (`uname -m`); kernel `6.18.60-railway` |
| Processor | AMD EPYC 9655 (on `outer`) and AMD EPYC 9655P (on `inner`), 96-core parts |
| Processors the container sees | 2 (`nproc`, `os.cpu_count()`, `/proc/cpuinfo`) |
| `cpu.max` | `max 100000` (no CPU quota in the cgroup; the two processors are the bound). `railway metrics` shows a "limit" of 20.0 vCPU, which is not what the container sees |
| `memory.max` | `999997440` bytes, 1.00 GB; `railway metrics` shows the same 1.00 GB limit |
| `MemTotal` in `/proc/meminfo` | 478,656 kB at start, rising as memory is used (the machine is a small VM whose memory grows on demand: `MemAvailable` fell to 0 and rose again while `mem` allocated) |
| Root filesystem | ext4, writable, 26.4 GB, 26.1 GB free |
| User | uid 0, gid 0 (root) |
| `PORT` | `8080`, given to every service, also to the one with no public domain |
| `RAILWAY_*` variable names | `RAILWAY_DEPLOYMENT_ID`, `RAILWAY_ENVIRONMENT`, `RAILWAY_ENVIRONMENT_ID`, `RAILWAY_ENVIRONMENT_NAME`, `RAILWAY_GIT_REPO_OWNER`, `RAILWAY_PRIVATE_DOMAIN`, `RAILWAY_PROJECT_ID`, `RAILWAY_PROJECT_NAME`, `RAILWAY_REPLICA_ID`, `RAILWAY_REPLICA_INCARNATION`, `RAILWAY_REPLICA_REGION`, `RAILWAY_SERVICE_ID`, `RAILWAY_SERVICE_NAME`, `RAILWAY_SNAPSHOT_ID`, plus one `RAILWAY_SERVICE_<NAME>_URL` per service with a public domain; a service with a public domain also gets `RAILWAY_PUBLIC_DOMAIN` and `RAILWAY_STATIC_URL`. Variables set by hand (such as `RAILWAY_DEPLOYMENT_DRAINING_SECONDS`) appear as set |
| Harmless values | environment `production`; region `iad` (the Railway domain's requests entered at edge `den1`, through Cloudflare at `sjc1`); private domain `<service>.railway.internal` |
| Process id | The command runs as PID 1 in exec form, but as PID 2 once `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` is set (some wrapper is then PID 1). SEEN Sat 12-05 17:20 PT |
| Memory steps up to 7 GB | NOT POSSIBLE on this workspace. A first try allocating 1 GiB at once failed at once with Python's `MemoryError` (SEEN 17:18 PT). In steps of 128 MiB: 128 to 896 MiB were allocated and touched (cgroup at 875 MB), then the 1,024 MiB step never finished: no error, no kill, no restart, the deployment still "SUCCESS", and `railway metrics` showed the process stuck at 957 MB of the 1.00 GB limit (SEEN 17:19 to 17:20 PT). The service was then deleted |

Why the limit is 1 GB: the owner's workspace reports plan `HOBBY` but its customer record
says `isTrialing: true`, `creditBalance: 5`, `state: INACTIVE`, and each deployment's
metadata says `"plan": "trial"` (SEEN 17:19 PT). Railway's docs give the Trial plan 1 GB and
2 vCPU per service. So everything here ran under Trial limits, not Hobby's 48 GB / 48 vCPU.
How much memory a Hobby container gets is NOT TESTED.

What follows for the design: the slice service needs 1 to 2 GB per slice, so it cannot run
on this workspace as it stands; the workspace must leave the trial (a paid Hobby plan) and the
memory measurement must be run again there. A container that reaches its memory limit was not
killed but stalled; the slice service must bound its own memory (it already runs Orca as a
child it can watch) rather than count on an out-of-memory kill to end a runaway slice.

## C. Railway's public edge (`outer-production.up.railway.app`)

Every figure here was SEEN on Sat 12-05 between 17:20 and 17:29 PT, from a client in the
agent container.

| Trial | Result |
|---|---|
| Upload 8 MiB (8,388,608 bytes) | 200, all bytes arrived, SHA-256 matched, 0.7 s |
| Upload 50 MiB | 200, whole, SHA-256 matched, 1.9 s |
| Upload 100 MiB (104,857,600 bytes) | 200, whole, SHA-256 matched, 3.1 s |
| Download 50 MiB | 200, 52,428,800 bytes, 1.3 s, no content encoding added |
| Server-sent events, one a second for 15 s (`text/event-stream`) | Each event arrived about 0.055 s after the server wrote it (min 0.054, max 0.057): nothing held back. The response came chunked |
| A stream silent but for a comment line every 15 s, held 6 min | All 24 comment lines and the final event arrived, each about 0.05 s after it was written; the stream lasted the full 360 s and closed normally |
| A response that sends nothing for 130 s | 200 after 130.2 s: Railway waits (its documented idle limit is 5 minutes) |
| Headers the container received | `Host: outer-production.up.railway.app`, `X-Real-Ip: <client address>`, `X-Forwarded-For: <client address>, <a Railway edge address>`, `X-Forwarded-Proto: https`, `X-Forwarded-Host`, `X-Railway-Edge: den1`, `X-Railway-Request-Id`, `X-Request-Start` (milliseconds). The TCP peer is a `100.64.x.x` address |
| Host the health check sends | `Host: healthcheck.railway.app`, user agent `RailwayHealthCheck/1.0`, from `::ffff:100.64.0.1`, to the container's private address on `PORT`, IPv6 first, IPv4 when IPv6 refuses (SEEN 17:18, 17:20 and 18:30 PT) |

What follows: Railway's edge is no obstacle to the design's uploads (100 MiB whole), its
downloads or its progress streams; events are passed on at once.

## D. Through Cloudflare (`penguinslicer-trial.popcornpenguins.com`)

What was done: `railway domain penguinslicer-trial.popcornpenguins.com --service outer --port
8080` returned a CNAME target (`za3l0jqv.up.railway.app`) and a TXT record
(`_railway-verify.penguinslicer-trial` = `railway-verify=<token>`); both were created in
Cloudflare through its API on Sat 12-05 17:18 PT, the CNAME proxied. About two minutes later
Railway's domain status read `verified: true`, certificate `VALID`, CDN provider
`DETECTED_CDN_PROVIDER_CLOUDFLARE` (SEEN 17:20 PT). The zone's settings were read, not changed:
SSL `full`, Browser Integrity Check `on`, security level `medium`.

Every figure here was SEEN on Sat 12-05 between 17:20 and 17:29 PT.

| Trial | Result |
|---|---|
| Upload 8 MiB, 50 MiB, 100 MiB (104,857,600 bytes) | 200 each, whole, SHA-256 matched (0.6 s, 1.7 s, 3.1 s) |
| Upload 101 MiB (105,906,176 bytes) | 413 "Payload Too Large" from Cloudflare (`server: cloudflare`), after 3.7 s; the container saw nothing. Cloudflare's 100 MB limit is 100 MiB in practice |
| Download 50 MiB | 200, whole, 1.4 s, no content encoding added |
| Server-sent events, one a second | Each arrived about 0.06 s after it was written (min 0.057, max 0.088): not held back, with no Cloudflare setting changed |
| Comment line every 15 s, 6 min | All lines arrived about 0.06 s after writing; the stream lasted the full 360 s |
| Nothing sent for 130 s | 524 from Cloudflare after 125.2 s, body `error code: 524`. The container was not told: its handler ran on and wrote its answer at 130 s without an error |
| Headers the container received | `Host: penguinslicer-trial.popcornpenguins.com`, `Cf-Connecting-Ip: <client address>`, `X-Real-Ip: <client address>` (the client's, not Cloudflare's), `X-Forwarded-For: <a Cloudflare address>, <a Railway edge address>` (the client is not in it), `Cf-Ray`, `Cf-Ipcountry`, `Cf-Visitor`, `X-Forwarded-Proto: https`, `X-Railway-Edge: sjc1`; `Accept-Encoding` rewritten by Cloudflare to `gzip, br` |
| Script client, Python's default `urllib` user agent, POST of small JSON with a bearer header every 10 s for 5 min | 403 on all 30 requests, body `error code: 1010` (Browser Integrity Check refusing the `Python-urllib` signature), no `cf-mitigated` header. Not a challenge a script could pass: a refusal |
| Same with user agent `penguinslicer-daemon/1` | 200 on all 30 requests, no `cf-mitigated` header, never challenged |
| Bypass: Railway's edge reached directly (`curl --resolve` to the CNAME target's address, and a `Host:` header to the CNAME target) with forged `CF-Connecting-IP: 203.0.113.7`, `X-Real-IP` and `X-Forwarded-For` | 200: Railway serves the custom name directly, with a valid certificate, without Cloudflare. The forged `Cf-Connecting-Ip` reached the container unchanged; `X-Real-Ip` and `X-Forwarded-For` were Railway's own (the true client address), the forged ones dropped |

What follows for the design:

- Behind Cloudflare a request cannot send more than 100 MiB, and a response must start within
  125 s; the progress streams pass unheld.
- The daemon (and any script) must send its own user agent; Python's default is refused with
  403 1010 while Browser Integrity Check is on.
- Cloudflare can be bypassed: anyone can reach the service at Railway's edge under the same
  name. So the service must never trust `CF-Connecting-IP`. `X-Real-IP` is set by Railway in
  both paths and held the true client address in both (through Cloudflare, Railway put the
  client's address there, not Cloudflare's), so it is the address to log and to count limits
  by. Any protection that lives only in Cloudflare (its WAF, rate limits, bot checks) can be
  walked around.

## E. A deploy of the public service, seen from outside

What was done (SEEN Sat 12-05 18:30 to 18:32 PT): `outer` was given a health check (`/health`,
timeout 60 s, no drain set) and deployed with `railway up` at 18:30:24. From the agent container,
for both the Railway domain and the Cloudflare name at once: a request on a fresh connection
every 0.2 s, a request on one kept-alive connection every 0.2 s, one server-sent event stream
opened before the deploy, and a request that takes 20 s started every 10 s.

| What | Seen |
|---|---|
| Failed or stalled requests | None, on either name, fresh or kept-alive |
| The switch | New container started 18:30:51.6, health check passed 18:30:52.2; every poller reached the new container from 18:30:53.5 to 18:30:53.8 (both names within 0.3 s). The old one got SIGTERM about 18:30:57 |
| Kept-alive client connections | The same client connection reached the new container from the switch on: the edge routes each request, so a client's connection is not tied to a container |
| Requests in flight at the switch | The 20 s requests started at 18:30:43 and 18:30:53.1 (before the switch) finished with 200 from the old container; those started after reached the new one |
| An event stream open on the old container | Stayed open through the switch, events kept coming from the old container, and ended with a clean end of stream at 18:31:41.0, the old container's kill (about 44 s after its SIGTERM, 48 s after the switch). It was not cut at the switch. A client reconnecting reached the new one at once |
| The old container from outside after the switch | Not reachable: every new request, fresh or on an old connection, went to the new one |

An earlier deploy of `outer` with no health check (17:16 PT) gave 502 to every request for about
2.8 s (17:16:35.0 to 17:16:37.9) while the new container was Active but not yet listening; two
other deploys without a health check happened to show no error (SEEN 17:14 and 17:20 PT).

What follows: with a health check, a deploy of the front server interrupts no request. A long
response (a progress stream) runs on the old container until the drain ends and then sees a clean
end of stream, so the wizard must reconnect on end of stream as on an error, and the front
server's drain must cover its longest response or the stream ends early.

## F. A pooled connection to the private service across its deploy

What was done (SEEN Sat 12-05 18:32 to 18:34 PT): `outer` held one HTTP/1.1 keep-alive
connection to `inner.railway.internal:8080` and sent a request on it every 0.25 s, reconnecting
only after an error; beside it, fresh connections by name as before. `inner` was deployed at
18:32:20 with a drain of 60 s.

| Time | Kept-alive connection | Fresh connection by name |
|---|---|---|
| until 18:32:43.3 | old container | old container |
| 18:32:43.6 (switch) | still the old container | new container from here on |
| 18:32:47.3 (old has SIGTERM) | still the old container, every request answered | new |
| 18:34:02.2 (old killed, 75 s after SIGTERM) | one request failed: `RemoteDisconnected` ("Remote end closed connection without response") | new |
| 18:34:02.7 | reconnected by name, new container | new |

The kept-alive connection had resolved to the IPv6 address (Python tries IPv6 first). Note the
trial server answers on a kept-alive connection after SIGTERM; a server that closes its idle
connections at SIGTERM would move a pooled client sooner.

What follows: a pooled HTTP client in the front server never notices a deploy of the slice
service: it keeps sending to the old process for the whole drain, then gets one closed connection.
So the slice service must, once it has SIGTERM, refuse new slice jobs with an answer the front
server reads as "ask again" and close its keep-alive connections, and the front server must retry
such a refusal (and a closed connection) on a new connection by name.

## G. A deploy of both services of PenguinSlicer while the owner's slice ran

Sat 2026-12-05 22:47 to 22:52 PT, in production, with the buckets at R2. The owner had the
wizard open in Chrome, signed in with Onshape, and started a slice of twelve instances of the
elevator blocks; an agent then ran the deploy command with `--every-service` (release
`732a8fe`). What follows is from the hosted log and the front service's log at Railway, and
the owner's account of the page.

| Time (PT) | What happened |
|---|---|
| 22:47:48 | The slice was submitted and began |
| 22:48:25 | The new slice service started; the old one stopped with the slice about 40 s in |
| 22:48:50 | The front server recorded the slice as cancelled, `cancel_reason` `shutdown` |
| 22:48:50 to :53 | The page submitted the slice again by itself. The new slice service refused it once (`slice.part_missing`: its part store was empty), the page uploaded the four parts again and submitted again, and the slice was running three seconds after the cancellation |
| 22:48:58 to 22:49:05 | The new front server started and took over; the old one stood down and stopped, closing the page's progress stream (`why` `stopping`); the page opened a stream on the new one within a second |
| 22:51:32 | The second slice ended and its file (22 MB) was stored at R2 |
| 22:51:48 | The whole file was sent to the browser |

**What the owner saw:** the slice start, go back to the beginning, and then finish. Nothing
asked for a sign-in or an upload, and the page said nothing when it started over. The slice
ended about three and three-quarter minutes after it was first submitted; the restart cost
about a minute of slicing.

**Also seen:**

- The sign-in outlasted the deploy: the cookie key is kept across releases.
- The printer connector heard the old relay stopping (`relay_stopping`) and went on with the
  new one; the pairing made twenty minutes before was kept, being in the state bucket.
- The deploy's walk took 117 s against its target of 30 s, its own small slice waiting behind
  the owner's: one Orca at a time. The walk passed and said so as a finding.
- Orca's memory was 2,446 MB a minute and a half into the second slice against the slice
  service's estimate of 1,827 MB for the plate and the ceiling of 6,000 MB. The estimate
  decides nothing ([the slice service's guide](../../../../slice/README.md)).

**Not explained:** at 22:49:50 the page opened a second progress stream for the same slice
while its first on the new front server was still held, and the first closed 52 s later as
`page_gone`. The owner did not reload the page or open another tab. Nothing a user saw
followed from it.

## Notes on the tools

- Railway's API rate limit: after about 8 minutes of scripts polling `railway deployment list`
  every 3 to 5 s (several watchers at once), every call answered "You are being ratelimited. Try
  again in about 42 minutes" (SEEN 17:21 PT), and the token was locked out until about 18:04 PT.
  Waiting on a deploy must use the services' own answers, not the API.
- `railway variable set` deploys at once (unless `--skip-deploys`); `railway variable delete` did
  not deploy. `railway environment edit --service-config <service> deploy.healthcheckPath ...`
  answered "No changes to apply"; the GraphQL mutation `serviceInstanceUpdate` set the health
  check path and timeout (an empty string clears the path). `railway volume add` panicked unless
  given the service and environment by id. A deleted volume is held "pending deletion" for two
  days.
- `railway service delete` removes the service and its deployments; its volume stays until
  deleted on its own.

## State left behind (Sat 12-05 18:35 PT)

- Railway: the project `penguinslicer-trial` (id `aadd8700-ec7c-4f34-b3f3-d118585ec4e5`) in the
  owner's own workspace, with its `production` environment and no services (all four trial
  services, `inner`, `outer`, `vol` and `mem`, deleted; the custom domain deleted). The volume
  `vol-volume` (500 MB) is deleted and shown "pending deletion" until Mon 12-07 18:25 PT. The
  empty project is left for a later measurement. Nothing in the other workspace's project was
  named, read or changed.
- Cloudflare: both trial records (`penguinslicer-trial` CNAME and
  `_railway-verify.penguinslicer-trial` TXT) deleted; no zone setting changed.
- The workspace is still on the Trial plan (`isTrialing: true`, $5 credit).

The trial project was deleted on Sat 2026-12-05 21:29 PT, at the owner's request, with the
second command below; nothing of PenguinSlicer's is left in the owner's own workspace.

To delete the trial project (it is permanent):

```
railway delete --project aadd8700-ec7c-4f34-b3f3-d118585ec4e5 --yes
```

or, through the API: `railway api 'mutation { projectDelete(id: "aadd8700-ec7c-4f34-b3f3-d118585ec4e5") }'`.
Check the id first: it must be `penguinslicer-trial`, never the "Popcorn Penguins" project.
