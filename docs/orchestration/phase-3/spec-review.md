# Adversarial review: phase 3 hosting design spec

Reviewed Sat 2026-12-05 18:32 PT, read-only, in the worktree `phase-3-hosting` at commit
`3632577`. Spec: `docs/specs/2026-12-05-phase-3-hosting-design.md` ("the spec"; "L" is a
line of it). Paths are relative to the worktree. No network command and no server was run;
every finding was checked by reading the code, the trial records or the build records.

## Short answer

22 findings: 8 must fix in the spec, 13 should fix, 1 note. None blocks the design. The
three that matter most:

1. **M1.** What Railway does to *public* traffic at a deploy was never seen. The ten
   deploys were of private services, watched by private name, in another workspace. "No
   request fails at the change" is a belief for the front service.
2. **M2.** The deploy command and the deploy check cannot work as specified: a release
   that changes only the slice service fails the check, a `railway up` build has no commit
   in its version, and nothing says which release a service is running.
3. **M3.** Two front servers are fully active before the old one is told to stop, and the
   rule "starts no new work once asked to stop" does not cover that time. One race in it
   overwrites a `stored` record with `lost`.

## Findings: must fix in the spec

### M1. The public service's deploy was never seen; the spec says it was

- **Evidence.** L18-19: everything of Railway "was seen". L132-134: Railway "moves the
  service's name and its public traffic", "no request by name failed". L33, L156-157: "No
  request fails", "Requests reach only the new one". In `trials/railway.md:9-43` every
  deploy watched was of the private services `inner` and `vol`, probed by private name;
  the public `outer` was never deployed under watch (sections C and D test uploads,
  streams and headers). The trial ran in a throwaway project on the Trial plan in region
  `iad` (`:5-6`, `:169-172`); the only deploys seen in "Popcorn Penguins" are two of the
  idle slice service (`records/slice-image.md:54`). The trial file is headed "DRAFT" with
  rows PENDING (`:3`), and `git status` shows it untracked: the spec links to evidence
  that is not committed.
- **Why it matters.** A stopping front server drops unread every request begun after
  SIGTERM (`front/src/penguin_front/server.py:481-483`). If Railway's edge reuses a
  connection to the old container, those requests fail. Whether uploads, held syncs and
  progress streams in flight survive the switch is equally unseen. The standing
  requirement "Deploys" rests on it.
- **Smallest fix.** Mark the sentences *believed*; add to "What is not known" a
  calibration run at the first staging deploy of the front service (requests, an upload,
  a held sync and a progress stream through the hosted address across the deploy);
  finish and commit the trial file.

### M2. The deploy check, the version and "the services whose folders changed" do not fit together

- **Evidence.**
  - L291-292 deploys only the services whose folders changed; L298-304 requires the health
    route's version to be the release's and a start line "from the front server and from
    the slice service, written after the deploy began". A release touching only `slice/`
    restarts no front server: `health` fails (`front/src/penguin_front/deploy_check.py:70-75`,
    `:94`) and there is no front `start` line (`:165`, `:173-174`). The built check has
    `--slice` for a front-only release and nothing for a slice-only one.
  - L123-125: "The deploy command gives the build the commit." `front/Dockerfile` reads
    `ARG RAILWAY_GIT_COMMIT_SHA`, given only to a build from GitHub, else `0000000`
    (`records/front-hosting.md:40`); the deploys are uploads
    (`records/slice-image.md:175-176`). How a value reaches such a build was never seen,
    and setting a variable itself starts a deploy (`trials/railway.md:24-25`).
  - The slice service's start line has no version (`records/front-hosting.md:79-80`), so
    `--slice` passes on any slice start since `--since` (`deploy_check.py:169-171`), a
    crash loop's included.
  - "The release that is running" (L292) has no stated source; the slice service has no
    public route and no version. A commit that changes no service cannot pass at all.
- **Why it matters.** The check fails on a good release, can pass on a wrong slice
  release, and an implementer must invent four mechanisms.
- **Smallest fix.** Say: each service's version, and the slice service writes its own in
  its start line; the deploy command tells the check which services it deployed and the
  version expected of each; how the commit reaches an uploaded build (seen once first);
  what a commit that changes no service does.

### M3. Before the old front server is told to stop, a `stored` record can be overwritten `lost`

- **Evidence.** L156-164 rules only "from the moment it is asked to stop". The new front
  server collects at its start (`server.py:351`, `collecting.py:67-79`), before it is
  Active; the old one is told to stop 0.3 to 3 s after the switch
  (`trials/railway.md:33`). In between both follow the same slice jobs and both store.
  If A writes its record and sends the delete while B, which read "no record" earlier
  (`following.py:413-423`), then asks for the file, the slice service answers
  `slice.file_gone` and B writes `lost` with no condition (`following.py:374-384`,
  `records.py:41-45`). The likely case: a slice ends seconds before the new front server
  starts and its collector takes the job as `collecting` while the old one is mid-storing.
- **Why it matters.** A `lost` record is answered as unknown (`asking.py`), so a page told
  `done` loses its sliced file and slices again. L160-162 covers the file, not the record.
- **Smallest fix.** Add the rule: `lost` is written only after the record is read again
  and is neither `stored` nor `failed`; name the case in the two-front-server test.

### M4. The slice service's lines are written twice at every front deploy; the position's loser is unspecified

- **Evidence.** Each front server keeps its position in memory after one read
  (`gathering.py:209-228`) and asks every 5 s, so in the overlap both write the same
  lines. As built the old one's gatherer and sweeper stop last, after up to 45 s of other
  waits (`server.py:377-389`). Both followers also write `slice_progress`, `slice_ended`
  and `sliced_file_stored`. L162-163's "written only if it has not changed" (today
  unconditional, `gathering.py:235`) does not say what the refused writer does.
- **Why it matters.** The architecture promises "gathers no line twice"; the log reader's
  counts double at each deploy.
- **Smallest fix.** Say lines are written twice in the overlap and the log reader counts a
  slice line once by process and number; the refused writer reads the position again;
  list "gatherer and sweeper stop first" as work to build.

### M5. The slice service has no health route

- **Evidence.** L168: "a cheap route of the slice service's HTTP interface". Its routes are
  `/parts`, `/slices...`, `/settings-table`, `/log` (`slice/src/penguin_slice/web.py:313-610`);
  `slice/README-details.md:2550`: "the HTTP interface has no health answer". `GET /log`
  cannot serve: an asking's `after` is the receipt a stopping process waits for
  (`web.py:531-534`). Staging's slice service runs with no health check today
  (`records/slice-image.md:173-175`), the case L140-142 warns of. L10 says the components'
  phase 3 work "is built".
- **Smallest fix.** Name a new `GET /health` (no user key, reads nothing) as a change to
  `contracts/slice-http-interface.md`, in "Differences", with its test.

### M6. The deploy check cannot know whether the slice service has a public domain

- **Evidence.** L439-441 against L298-304 and `deploy_check.py:14-32`: the check asks the
  hosted address and reads the log bucket, and holds no Railway token. The existing check
  of this runs inside the container (`records/slice-image.md:31-33`, `:50`).
- **Smallest fix.** Put it in the deploy command and the setup script, or drop it.

### M7. The agents' tokens reach every bucket and every service of the Railway project

- **Evidence.** L37-38, L227-233: each credential "reaches only its own two"; the agents'
  token "cannot make credentials, on purpose". The R2 trial read and wrote objects with
  keys derived from that token (`trials/r2.md:3-5`); the access guide grants it "read and
  write objects" account-wide (`access-for-the-agent.md:191`); the Railway token "reaches
  everything you can reach in the account" (`:103`). The architecture says only the front
  server's credential and the owner can write the state bucket, because a planted record
  of a delivery job starts a print (`docs/architecture.md:138-139`, `:752-755`).
- **Why it matters.** An agent working on staging holds write access to production's
  state bucket. Acceptable perhaps, but a stated invariant is now false and neither
  "Differences" nor "Security invariants" says so.
- **Smallest fix.** State it in the three places, with whether it is accepted or the
  token's object permission is removed once the buckets exist.

### M8. Nothing says how the three `deploy/` commands are tested

- **Evidence.** L282-296 gives them refusals, idempotence and "refuses a commit that has
  not passed". No sentence names a suite, a fake of Railway's and Cloudflare's interfaces,
  or which project `deploy/` is. The plan's "Tests" wants a test for every refusal; the
  owner's rules want outside systems stood in for by fakes kept true by evidence.
- **Smallest fix.** One paragraph: `deploy/` is a project with a fast suite against fakes
  of the calls it makes, each behaviour marked seen or believed from the trial records;
  its first run against staging is their calibration run.

## Findings: should fix

- **S1. The slice service's retry rule leaves the real cases unsaid** (L178-184).
  (a) What outlives the name's move is the followings' progress streams; httpx drops an
  idle pooled connection after 5 s by default and `slice_client.py:67-68` sets no other.
  When `done` arrives from the old process, the summary is asked on another connection,
  reaches the new process, is answered `slice.unknown_job`, and the following ends
  (`following.py:467-474`, `:366-373`). So L418's "collected only over a connection still
  open" never happens: say the slice always runs again. (b) Say whether "closes its
  connections" cuts those streams. (c) A part upload is passed through as it arrives
  (`parts.py:84-85`) and cannot be made again: say it is answered
  `front.slice_unreachable`. (d) The gatherer can reach old and new in turn, and each
  change starts from line 0 (`gathering.py:113-120`). (e) A submission the old process
  accepts before it is told to stop is never answered "stopping"; it ends by the
  unknown-job path. A repeat to one process is safe (`web.py:402-409`).
- **S2. Draining times.** 30 s for the slice service (L168-169) contradicts the trial's
  own conclusion of 300 (`trials/railway.md:139-141`), `slice/README-details.md:941` and
  staging's setting, with no reason given; the reason is S1a and should be written. The
  front service gets "its bound plus 15" (L151) with no bound; the waits sum to 45 s
  (`front/README-details.md:2746-2750`). Name both figures.
- **S3. `X-Real-IP` over the private network.** L208-210 says Railway sets it "on both
  paths". Every service of the environment, the slice container among them, reaches the
  front server's port directly and can send any value (`connector_routes.py:88-93`); the
  harm is the count of pairing offers by address. Say it. `PENGUIN_BEHIND_RAILWAY_EDGE` is
  absent from L269-271; unset, all strangers share one address. Derive it from Railway's
  variables (`settings.py:272-284`) or refuse to start hosted without it.
- **S4. The cookie's name.** `penguinslicer`, host-only (`cookie.py:26`,
  `identity.py:56-57`): neither environment's cookie reaches the other, and the keys
  differ. But any site under `popcornpenguins.com` can set that name for the whole domain
  and put a user into another sign-in. `__Host-penguinslicer` when hosted closes it. The
  origin check is exact (`from_wizard.py:49-52`) and is sound across the shared zone.
- **S5. Trade-offs presented as decided.** One Onshape app for production, staging and
  development (L237-241): the architecture assumes a separate development app
  (`docs/architecture.md:829-831`), it is not in "Differences", it puts the production
  client secret in every development container, and the first real sign-in is in staging
  (L246-249), so the development address is unneeded. L265-267 "is accepted" speaks for
  the owner without saying what a member can do with the keys (sign in as any user, forge
  a connector's token, read every sliced file).
- **S6. The setup script makes keys whenever they are absent** (L286-290). The keys exist
  only at Railway. A variable deleted by mistake, then a run of set up, signs every user
  out and unpairs every printer, silently. Make keys only on a first run asked for by
  name; otherwise stop, naming the variable. Say what set up does with "previous" keys.
- **S7. Putting the previous release back** (L309-311). The 72 hours is Railway's table
  for the Hobby plan (`research/railway-docs-brief.md:79`); the control was never used.
  It also restores "settings and all variables" (same line), undoing a key replacement.
  And a page reloads only for a *newer* version (`wizard/src/reloading.js:23-26`), so
  open pages stay on the bad release. Simplest: always deploy the earlier commit.
- **S8. The owner's choice.** Option A (L325-335): a project token covers one environment
  of the whole project (`research/railway-docs-brief.md:165`), so the token at GitHub can
  deploy to PenguinCAM and the website; say so, and what two merges at once do. Option B:
  the commit reaches the build by itself there. L306-307: where "passed staging" lives is
  unsaid; the cheapest form is stateless (the production deploy first runs the deploy
  check against staging for that commit). It guards mistakes, not people. Staging itself
  (two services, two buckets, two more credentials by hand) is a cost to name.
- **S9. Beliefs written as seen.** "Resolves only inside its own environment" (L92-93,
  documentation only); "US West region" (L88, in no record; the trial ran in `iad`);
  credentials limited to two buckets or to reading (L227-230, never made); "Cloudflare's
  defaults honour that" (L197-198, documentation); "seven names" (L194, the access guide
  lists five). Missing from "What is not known": the front server's R2 code has never met
  R2 and its image was never built (`records/front-hosting.md:91`, `:98-103`).
- **S10. Not retired.** The project `penguinslicer-trial`, the bucket
  `penguinslicer-trial-1206` (`trials/r2.md:19-20`) and the DNS records
  `penguinslicer-trial` (`trials/railway.md:203-206`) remain. The plan's hosted test that
  a deploy "loses no log line" (`docs/plans/penguin-slicer-plan.md:677-682`) contradicts
  L186-188 and is not in "Differences"; nor is the contract's "Gathered before it exits",
  under which the old slice process now waits 10 s at each deploy for nothing.
- **S11. Which folders make which image** is in the Dockerfiles' `COPY` lines and again
  in the deploy command (L291). Derive one from the other, or hold them with a test.
- **S12. The relay assumes it is the store's only writer**
  (`delivery/relay/penguin_delivery_relay/service.py:618-623`). The new relay caches a
  group at first asking (`:786-830`); the old one stops up to 3 s after the switch. A
  changed record is safe (`:870-895`); a record *created* by the old relay after that (a
  send or pairing in flight) stays unknown until the next start. Rare. L163-164 names
  only the permission to start: say accepted, or read the store before answering unknown.
- **S13. A slice submitted to the old front server after the new one collected** is
  followed by nobody until a page asks (`server.py:360-365`, `asking.py:125`); with no
  page open its sliced file is not stored. Say so, or collect once more shortly after.

## Note

- **N1. Terms.** "Deploy" is one service of one environment (L61) and also the whole run
  (L43). "Deploy check" is a third name beside the architecture's "short scripted check"
  and the repository's "the check after each deploy". "The setup script", "set up", "a
  script in the repository" (L85, L222, L259, L286) have no entry in Terms, and "the
  deploy command" is defined as one command of what are then three. "The slice service at
  Railway keeps the memory ceiling" (L99) uses the Railway service's name for the
  component; "slice container" stands beside it (L33, L115). "The development copy"
  (L239) is undefined; "the log's position" (L162) is the guides' "where the gathering
  stopped".

## Per-lens dispositions

1. **Identity and entities.** M2 (no identifier for the release a service runs).
   Otherwise pass: "New entities and identifiers" exists; no new grammar enters a bucket.
2. **Single source of knowledge.** S11, S3. The one settings file is right.
3. **State and caching.** M3, M4, S12, S13 (two writers, no stated serialisation); S8.
4. **Config, secrets, environment.** M7, S5, S6, S3. Pass for the other secrets: home,
   maker and replacement are stated.
5. **Layering and placement.** M6. Pass otherwise: both health routes are declared
   outside sign-in, and no vendor layer is added.
6. **Succession.** S10, M5.
7. **Vocabulary.** N1.
8. **Security invariants.** M6, M7, S3, S4, S5. Passed on checking: no Cloudflare header
   is read anywhere; page files are `private` (`pages.py:32-33`); the development identity
   is refused on Railway (`settings.py:272-284`); no secret enters a file or a log line.
9. **Proportionality.** Costs to name to the owner: staging, the "passed staging" refusal
   (keep it stateless), four credentials by hand. "The old front server runs no sweep"
   buys nothing (the sweep is guarded by time, `sweep.py:149-178`) and costs nothing. M7
   and S12 may rightly end as "accepted, and said".

Checked and sound: the log bucket's minute files (random names, written only if absent,
`log.py:238-242`); held syncs and progress streams at a stop (`server.py:370-379`); rate
limits in memory; the two-hour sweep; 30 s against the slice service's own waits and a
second SIGTERM (`slice/src/penguin_slice/__main__.py:14-21`); the front server's `/health`
(`hosting.py:46-48`); the origin check with two environments.

## What I could not verify

- Anything at Railway, Cloudflare or Onshape as it is now: no network command was run.
- httpx's 5 s for idle connections: the library's documented default, not run here.
- Whether the slice service answers a summary after its file is deleted (M3 needs only
  the file's refusal).
- The Railway plan and region of "Popcorn Penguins", and who its members are.
- Whether a project token can be limited to one service (S8 rests on the documentation).
- The number of names in the zone; whether Onshape accepts three redirect addresses on
  one app (documented as "at least one"; PenguinCAM registers two).
