# Phase 3: the guide for the owner's review

Written Sat 2026-12-05, evening, Pacific time, against `phase-3/hosting` after the final
review's fixes. It gives no time estimates.

**The owner declared phase 3 done on Sat 2026-12-05, later that night.** Of
[section 2](#2-what-waits-for-the-owner), items 1 to 3 are done (the reduced form is ended)
and item 4 is done for the owner's own account; a second person's sign-in and a real print
through the hosted pairing are planned for Sun 2026-12-06. Items 5 to 8 stand as written.
[The plan](plans/penguin-slicer-plan.md#where-things-stand) says where things stand now.

**What phase 3 is.** PenguinSlicer hosted: the wizard, the front server and the slice service
on Railway, behind Cloudflare, at `https://penguinslicer.popcornpenguins.com/` (the hosted
address), with Onshape sign-in and the two buckets at Cloudflare R2. Its "Done when", in
[the plan](plans/penguin-slicer-plan.md#phase-3-the-same-hosted), is: a user on another
network opens the wizard at that address, signs in with Onshape, uploads parts, slices them
and downloads the sliced file; a deploy of either container while they work costs them a
pause and nothing else; and the owner's coding agents can read what happened from the log
bucket. Whether the phase is done is the owner's to say.

**Where it stands.** Everything is built and tested inside the container against stand-ins
for Railway, Cloudflare, R2 and Onshape, each behaviour of a stand-in marked as seen from the
real service or only believed. At Railway and Cloudflare the hosting is set up as far as it
goes without the owner: the buckets, both services, the custom domain and its DNS records;
the slice service is deployed and its container's checks passed there. **The front server
starts without the owner's values, in a stated reduced form** (the owner's decision of
Sat 2026-12-05, so that an agent can bring production up and test it first): nobody can sign
in, and the buckets are on the container's own disk, so nothing is kept across a deploy or a
restart; it says so at every start and at the top of every deploy check's report
([the hosting guide](guides/hosting.md#the-reduced-form)). So the "Done when" cannot be
walked until the owner's steps are done.

**How it was decided and built.** The owner asked on Sat 2026-12-05 for the design, its plan
and its building to go ahead without a review of each, and decided that day: the service runs
in the Railway project "Popcorn Penguins" so that others of FRC Team 6238 can reach and fix
it; the PenguinSlicer Onshape app is the owner's own, with two redirect addresses; its client
identifier is not a secret; no spending limit; and that evening, one hosted environment,
`production`, with no staging. Trials on the real services came first
([Railway and Cloudflare](orchestration/phase-3/trials/railway.md),
[R2](orchestration/phase-3/trials/r2.md)), then
[the hosting design](specs/2026-12-05-phase-3-hosting-design.md) (the design) and
[its plan](plans/2026-12-05-phase-3-hosting-plan.md), then six lanes with a record each
([how it was built](#9-how-it-was-built-and-checked)), then a final review by two lenses,
documents and security, whose findings were fixed before the merge.

## 1. What to look at, and in what order

1. **[What waits for the owner](#2-what-waits-for-the-owner)**, below: one list.
2. **The design's short answer and its owner's sections:**
   [Short answer](specs/2026-12-05-phase-3-hosting-design.md#short-answer),
   [The owner's choice: what starts a deploy](specs/2026-12-05-phase-3-hosting-design.md#the-owners-choice-what-starts-a-deploy),
   [What the private network lets through](specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through),
   [What it costs](specs/2026-12-05-phase-3-hosting-design.md#what-it-costs-and-what-bounds-the-cost)
   and [What is not known](specs/2026-12-05-phase-3-hosting-design.md#what-is-not-known).
3. **[The owner's steps](orchestration/phase-3/owner-steps.md):** the Onshape app and the two
   R2 credentials, click by click.
4. **[The hosting guide](guides/hosting.md):** how the hosted service is set up, deployed,
   checked, put back, given new secrets, read and fixed at Railway, for the owner and anyone
   who fixes it.
5. **What exists now at Railway and Cloudflare** ([section 3](#3-what-exists-at-railway-and-cloudflare-now)),
   seen in their dashboards: the Railway project "Popcorn Penguins", environment
   **production**, the services `penguinslicer-front` (its latest deployment marked failed,
   as it must be until the secrets exist) and `penguinslicer-slice` (running); at
   Cloudflare, R2's two buckets and the zone's two DNS records for `penguinslicer`.
6. **What the components' guides now say of phase 3:** the front server's
   [How the host runs it](../front/README.md#how-the-host-runs-it),
   [A deploy that fails](../front/README.md#a-deploy-that-fails-and-learning-that-the-service-is-down)
   and [Secrets](../front/README.md#secrets); the slice service's
   [What is built and what is not](../slice/README.md); the wizard's phase 3 (signing in,
   Sign out, choosing a group) in [its guide](../wizard/README.md); and the architecture's
   [Security](architecture.md#security).
7. **Signing in, seen on one machine**, against the stand-in for Onshape: the joined test
   walks it in Chromium (the page's own trip, Sign out, a refused trip):
   `PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright make -C together test`.
8. **[The rulings](#5-rulings-the-owner-may-want-to-overrule)** a builder made that the
   owner may want to overrule, by subject.

## 2. What waits for the owner

In the order the work needs them; the first three unblock everything else.

1. **Store the PenguinSlicer Onshape app's secret** as `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`
   (the app is registered, Sat 2026-12-05, and its client identifier is in
   `deploy/settings.toml`) ([the owner's steps](orchestration/phase-3/owner-steps.md)).
2. **Make the R2 credential** at Cloudflare and store its two values
   ([the owner's steps](orchestration/phase-3/owner-steps.md)).
3. **Re-enter the agent's shell from the Mac**, so the three values reach it. The agent then
   runs the setup command, which tries the credential before anything is given to Railway,
   and deploys both services again: the reduced form ends
   ([section 8](#8-the-first-deploy)).
4. **Make the first real sign-in** at the hosted address in Chrome, and once more with
   another person's Onshape account ([the hosting guide](guides/hosting.md#the-first-real-sign-in)).
   It is also the calibration run of the stand-in for Onshape.
5. **Decide what starts a deploy** (a workflow at GitHub, Railway's connection to GitHub, or
   a person after each merge):
   [the choice, its options and the recommendation](specs/2026-12-05-phase-3-hosting-design.md#the-owners-choice-what-starts-a-deploy).
   Until then an agent or the owner runs the deploy command after each merge.
6. **Decide whether to close what the private network lets through**, and how, or leave it:
   [its section](specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through).
7. **Ask the Railway project's owner, the co-lead, to remove or leave the two empty entries
   in `staging`**, which only that person can delete; removing them carries a risk to
   production that Railway's documentation leaves open
   ([the hosting guide](guides/hosting.md#the-two-empty-entries-in-staging)).
8. **Narrow the agents' Cloudflare token to DNS alone**, whenever you wish, once the hosting
   is set up; the setup command then needs the wider token only when a bucket or its rule
   changes ([the design, The buckets](specs/2026-12-05-phase-3-hosting-design.md#the-buckets)).
9. **Declare phase 3 done** when its "Done when" has been walked. The trials'
   leftovers are already removed ([section 3](#3-what-exists-at-railway-and-cloudflare-now)).

## 3. What exists at Railway and Cloudflare now

As of Sat 2026-12-05 19:00 PT ([lane hosting's record](orchestration/phase-3/records/hosting.md#what-exists-at-railway-and-cloudflare-now-sat-2026-12-05-1900-pt)).

**Railway, the project "Popcorn Penguins", environment `production`:**

- `penguinslicer-slice`: deployed from `880191a` and running, in US West, with a health
  check, a draining time of 30 s and no public domain. Its container's checks passed there
  at 18:55 PT.
- `penguinslicer-front`: its settings and variables, the cookie key and the relay's secret
  key (made at random, never shown), and the custom domain `penguinslicer.popcornpenguins.com`,
  which Railway reads as verified with a valid certificate. Its image was built from
  `880191a` and started; the front server refused to start for want of the owner's values,
  the health check failed and the deployment is marked failed. The hosted address answers
  with Railway's own "not found".

**Railway, the same project, environment `staging`:** an empty entry of each of the two
services: no deployment, domain, variable or volume. They are left from before the decision
against staging, and the owner's token was refused when it tried to delete them
([the hosting guide](guides/hosting.md#the-two-empty-entries-in-staging)).

**Railway, the owner's own workspace:** nothing of PenguinSlicer's. The trial project
`penguinslicer-trial` was deleted on Sat 2026-12-05 21:29 PT, at the owner's request.

**Cloudflare, R2:** `penguinslicer-state` (rule: files under `sliced/` deleted three days
after last stored) and `penguinslicer-log` (rule: every file after ninety days). The trial bucket
`penguinslicer-trial-1206` was read and deleted on Sat 2026-12-05 21:28 PT
([what it showed](orchestration/phase-3/trials/r2.md)).

**Cloudflare, the zone `popcornpenguins.com`:** a proxied CNAME `penguinslicer` to Railway's
target, and the TXT `_railway-verify.penguinslicer` that verifies it. The trial's two records
are deleted. No zone setting was changed.

## 4. What was never seen on the real services

Most doubtful first. Each is believed from documentation, from PenguinCAM's working code or
from a stand-in, and is learned at the first deploy or the first real sign-in.

1. **Real Onshape.** Only its approval page has been seen
   ([the trial](orchestration/phase-3/trials/onshape.md): a sign-in starts from outside
   Onshape, the address and the development return address are accepted, the code and the
   state come back as built for); the exchange and the calls behind it have not. Most
   doubtful: whether an account
   other than yours can approve an app not yet in Onshape's App Store (if not, nobody else can
   sign in until the app is public); then how long Onshape's tokens are, which decides how
   many groups fit in the cookie; what Onshape answers for an account in no company or
   classroom; whether its list of companies includes classrooms. The full list is in
   [the front server's sign-in record](orchestration/phase-3/records/front-signin.md#what-real-onshape-must-still-confirm-most-doubtful-first).
2. **The front server running at Railway with its secrets.** Its image was built there and
   refused to start, as it must; it has never served a request. Under docker its image check
   has never run (no docker in the agents' containers); the same checks of the image's own
   start command passed from a checkout.
3. **The front server's R2 code against real R2.** It has passed only its stand-in. Its
   calibration run is an agent's, on a throwaway bucket of the agent's own; the setup
   command tries your credential with a small write and delete before it gives it to Railway.
4. **The deploy check and the deploy command against the live service.** The deploy check has
   run only against front servers on one machine. The deploy command's own suite runs
   against the stand-in for Railway; it has not yet ended a deploy with a passing deploy
   check at Railway.
5. **Orca near the memory ceiling.** Eleven plates sliced at Railway peaked between 317 and
   2,562 MB; no plate between 2,600 and 6,000 MB has been sliced anywhere, and the slice
   service's estimate overstates large bodies three to six times.
6. **A deploy while someone works:** a deploy of the front service during an upload or a
   progress stream, and of the slice service during a slice (its own stop bound of 20 s),
   and two front servers alive at once on the real buckets. Railway's order was seen on trial
   services; PenguinSlicer's own behaviour across it is tested on one machine only.
7. **What passes through Cloudflare and Railway:** progress reaching the page unheld, a
   7.5 MB upload and a 50 MB download, the front server's memory with fifty held syncs and
   forty progress streams; the commands that measure them exist and have not run.
8. **A connector from another machine through Cloudflare**, and the tool that fetches the
   connector's code at its start, whose user agent Cloudflare has not seen. *Seen since,
   Sat 2026-12-05 22:36 to 22:41 PT: a connector on a Windows computer fetched its code from
   the hosted address, offered a pairing code, was paired to the owner's group and has
   reported the printer's messages since (the hosted log). No print has been sent through
   it.*
9. **A client's IPv6 address through Railway's edge.** If it arrives whole, one machine with
   many IPv6 addresses is not held by the limit on pairing-code offers from one address; the
   relay's other limits still apply.
10. **What the private network lets through,** believed from Railway's documentation:
    [its section](specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through).
11. **When R2 really deletes under a rule** (documented as within a day), and a Railway token
    made for the environment being able to do all the deploy command does (needed by option A
    of what starts a deploy).

## 5. Rulings the owner may want to overrule

Gathered from the six lanes' records, by subject, with the record of each. A ruling later
superseded is left out; each record marks its superseded rulings where they stand.

### The hosting: settings, commands and Railway

From [lane hosting's record](orchestration/phase-3/records/hosting.md#rulings-the-owner-may-overrule)
unless named.

- **Where the running commit is recorded:** a variable on each service at Railway, set before
  the upload so the build reads it, set back to the previous commit when a deploy fails.
- **The deploy command refuses a commit not on `main`** unless told otherwise, which brought
  the hosting up from this branch before any merge.
- **The setup command can be told to go on without the owner's secrets**, doing everything
  else, then naming what is missing and failing; without that, it checks first and changes
  nothing.
- **The settings file is TOML and the commands use Python's standard library only;** the
  Cloudflare account's id is read from the environment, never written in the public
  repository.
- **Railway's settings** (the draining time and the Dockerfile's path as Railway variables;
  health check, restart policy, serverless off and region through Railway's interface) are
  sent on every run, since the region cannot be read back.
- **The health check's timeout is 300 s** for both services; the slice service's health
  check reaches it on port 8640 by setting Railway's port to 8640; the front service's port
  is pinned to 8080.
- **The commands keep 100 of Railway's requests in the hour in reserve,** and the deploy
  command asks a deploy's state every 10 s for at most 20 minutes.
- **No make target for the checks inside the slice container at Railway:** they are
  documented commands, a calibration run, not something a suite could call
  ([slice-image](orchestration/phase-3/records/slice-image.md#rulings)).
- **The slice container's memory limit is not set by hand:** Railway's limit for the service
  is already 8 GB, above the 6,902 MB the slice service needs
  ([slice-image](orchestration/phase-3/records/slice-image.md#rulings)).
- **The two empty entries in `staging` are left for the Railway project's owner** (the final
  review's fixes, [their record](orchestration/phase-3/records/review-fixes-docs.md)).

### Signing in with Onshape

From [lane front-signin's record](orchestration/phase-3/records/front-signin.md#rulings-each-with-its-reason)
unless named.

- **Onshape's addresses are those PenguinCAM's working code uses** (`cad.onshape.com`), with
  the client's credentials sent as PenguinCAM sends them; the documented `oauth.onshape.com`
  is a setting away ([front-hosting, the joining](orchestration/phase-3/records/front-hosting.md#joining)).
- **Onshape's interface version is PenguinCAM's working `v13`,** though Onshape now names
  `v17` as current; a setting replaces it.
- **The defences against requests from other sites are checked hosted only:** on one
  machine the address a browser uses need not be the front server's own. The joined suite
  therefore cannot catch a wizard that forgets the mark; the wizard's own tests do.
- **The development identity is refused on Railway's own variables,** not on the presence of
  an Onshape app's credentials, which every one-machine shell here carries for PenguinCAM.
- **The Onshape tokens stay in the cookie** (for phase 4); if real tokens are long, a user's
  cookie keeps few groups.
- **A group of one only for a user in no company or classroom.**
- **Onshape's busy and server answers, and no answer within 10 s, are "Onshape unreachable";**
  every other failure is "sign-in failed".
- **The trip's cookie is sealed with the cookie key**, carrying the return path, so nothing
  of a trip is kept on the server.
- **A cookie read with the previous key is renewed at once**, so a key replacement finishes at
  each user's first request.
- **The three new failure sentences never say "Onshape"** (they say "your CAD program"); the
  failed sign-in page around them does.
- Smaller ones: settings checked in the order cookie key, relay key, Onshape; a session or
  company with no name named by its id; the callback answers "no such request" with the
  development identity on; a request without the wizard's mark is refused before the
  sign-in is checked.

### The front server, hosted

From [lane front-hosting's record](orchestration/phase-3/records/front-hosting.md#rulings-the-owner-may-want-to-overrule-these).

- **R2's signing is written in the front server** (about 40 lines, held to AWS's published
  examples), with no signing library.
- **One machine keeps its folders** unless an R2 setting is given; folder and R2 buckets may
  be mixed.
- **Uploads and downloads in progress get 30 s to finish at a stop,** inside the front
  server's one bound of 30 s, which Railway's draining time of 45 s must exceed.
- **The health route answers once the start has ended, with no "not ready" state.**
- **The setting that says the front server is behind Railway's edge** is named for Railway,
  not Cloudflare, whose header is never read.
- **The image check signs in with the development identity** on one machine only, to fetch a
  page and an asset; the hosted start command never sets it.
- **The deploy check's file step** expects the wizard's code to be refused without a sign-in
  and the connector's file to be served naming the hosted address.
- **The previous release's records are written by hand** to the first release's form, since
  no release has written any.
- **The front server's fast suite runs quiet** and prints its own seed.
- **Scripts send user agents of their own,** since Cloudflare refused Python's default.
- **The front server's image has no git history** (the ignore file excludes it), so its
  connector reports "build time not known"; the connector's code id identifies the code
  ([front-hosting, the joining](orchestration/phase-3/records/front-hosting.md#joining), item 3).

### The slice service and its container

From [lane slice's record](orchestration/phase-3/records/slice.md#rulings) and
[lane slice-image's](orchestration/phase-3/records/slice-image.md#rulings).

- **Orca is started as a user of its own by the slice service holding three capabilities**
  (kill, set user, set group): the slice service can therefore become any user. The fully
  unprivileged alternative, a small root helper, was judged more code than this phase needs.
- **What Orca can write:** its output folder only; the shared-memory and message-queue
  folders the runtime mounts stay writable by every process.
- **`tini` starts the slice service and reaps what Orca leaves;** at Railway it is not the
  container's first process but registers as a reaper, and stays.
- **The port is 8640, fixed;** the slice service ignores Railway's port setting.
- **The image's build runs no upstream check of Orca** (minutes and a gigabyte or two at every
  deploy); a real slice of the sample part runs instead. The upstream check runs when the pin
  moves.
- **Base image Python 3.12 on Debian trixie,** with PenguinCAM's package list and `tini`.
- **The settings' ranges:** time limit 1 to 86,400 s, running 1 to 16, waiting 0 to 100. The
  slice service does not enforce that the Orcas allowed to run at once fit in memory.
- **A near-miss line** for each limit passed beyond 80 percent but not beyond it.
- **The once-a-minute memory** is the slice service's and its Orcas' resident memory, not the
  container's.
- **The measurement series scales the organic body** 1.5 to 2.8 times for plates past 1 GB.
- **The previous release's examples** were copied from `cf0afac`.
- **Proposed, no limit changed** (slice-image): keep the memory ceiling at 6,000 MB, the time
  limit at 240 s and one Orca running with four waiting; refit the memory model on these rows
  and the aarch64 rows once a heavier plate is in the series.

### The wizard

From [lane wizard's record](orchestration/phase-3/records/wizard.md#rulings-the-owner-may-overrule).

- **Changing the group reloads the page,** rather than resetting each part of the page in
  place.
- **A group lost while away is said on opening,** with the same two sentences as for a
  refused request.
- **If the first group is itself refused,** the page does not reload and shows a red
  notification.
- **The failed trip's message is red,** the kind that holds the user.
- **An open drop-down menu does not hold the trip** (the page cannot see the browser's own
  menu).
- **The group details have no title,** and the name's tooltip is "Choose which configuration
  and printer to use".
- **The measurement of progress through the hosts compares the stream with asking,** not with
  the front server's log.

### The final review's fixes

The code fixes' own rulings are in
[their record](orchestration/phase-3/records/review-fixes-code.md); the documents' in
[theirs](orchestration/phase-3/records/review-fixes-docs.md).

## 6. Targets missed

- **The hosted service does not serve yet,** so the phase's "Done when" is unwalked.
- **The front server's plain pages** (the failed sign-in page, the signed-out page and the
  page for Safari) are plain HTML, not in the wizard's look: the wizard's style sheets need a
  sign-in, and no request of the contract serves one without
  ([front-signin](orchestration/phase-3/records/front-signin.md#targets-missed)).
- **No image was built under docker;** the front server's image check has never run, and no
  check has run inside the front service's container.
- **The calibration runs** of the stand-ins for Onshape and R2, the deploy check against the
  hosted service, the log reader against the log bucket and the four hosted measurements
  have not run.
- **No plate between 2,600 and 6,000 MB measured;** the slice service's memory estimate
  overstates large bodies three to six times. The slice container's disk for parts is
  unmeasured.
- **The joined suite does not walk** the mark and origin checks (hosted only), a user removed
  from a company between two sign-ins, or the measurement command against loopback
  ([front-hosting, the joining](orchestration/phase-3/records/front-hosting.md#joining)).
- **No picture target** for the group details, the failed trip's message and the Sign out
  line; their look in Chrome is unseen
  ([wizard](orchestration/phase-3/records/wizard.md#what-could-not-be-verified-inside-the-container)).

## 7. The documents

- [The hosting design](specs/2026-12-05-phase-3-hosting-design.md) and
  [its plan](plans/2026-12-05-phase-3-hosting-plan.md), whose "Verification" maps each
  guarantee to its test.
- [The hosting guide](guides/hosting.md) and [the owner's steps](orchestration/phase-3/owner-steps.md);
  [the access guide](orchestration/phase-3/access-for-the-agent.md) is the record of the
  access asked for the trials.
- The records: [hosting](orchestration/phase-3/records/hosting.md),
  [front-signin](orchestration/phase-3/records/front-signin.md),
  [front-hosting](orchestration/phase-3/records/front-hosting.md),
  [slice](orchestration/phase-3/records/slice.md),
  [slice-image](orchestration/phase-3/records/slice-image.md),
  [wizard](orchestration/phase-3/records/wizard.md), and the final review's fixes
  ([documents](orchestration/phase-3/records/review-fixes-docs.md),
  [code](orchestration/phase-3/records/review-fixes-code.md)).
- [The map of the hosted architecture's decisions](orchestration/hosted-architecture/decision-map.md#decided-after-the-spec),
  rows D373 to D380: what phase 3 corrected or added.

## 8. The first deploy

The first deploy can be made before the owner's values exist: the front server then runs its
reduced form, and the deploy check passes with a warning for each reduction at the top of its
report. Once the three values are stored and the agent's shell re-entered, from a checkout of
the commit to release, with Railway's command-line tool installed:

```
make -C front install
cd deploy
python3 -m penguin_deploy setup
python3 -m penguin_deploy deploy --commit <the commit to release> --every-service
```

The setup command first checks that everything it needs is present and tries your
credential, then gives the front service its secrets; the deploy command builds both
services, waits for each and runs the deploy check, which from then on fails a front server
that runs reduced. A commit not yet on `main` needs
`--allow-unmerged`. Then the first real sign-in. Where these lines and
[the hosting guide's](guides/hosting.md#the-first-time-the-owners-secrets-exist) differ, the
hosting guide is right.

## 9. How it was built and checked

Lanes, each on its own branch from `phase-3/hosting`, Sat 2026-12-05 between about 16:40 and
19:40 PT, by agents with the owner away: wizard (pull request 126), front-signin (127),
slice (128), front-hosting and slice-image, then hosting (132), which joined them and set up
Railway and Cloudflare. A final review read the whole by two lenses: documents (20 findings,
3 to fix before merging) and security (9 findings, none to fix before merging, 5 that
should be). Its findings were fixed in two lanes, code and documents.

The suites after the hosting lane's merge (Sat 2026-12-05 about 19:40 PT, before the review's
fixes): `make -C deploy test` 119 passed in about 1 s; `make -C front test` 2,846 in about
31 s; `make -C slice test` 2,228 in about 28 s; `make -C delivery test` 3,067 in about 28 s;
the wizard's tools 361; `make -C together test` 12 in about 29 s. Branch coverage of
`deploy/` and the front server 100 percent; the contract scripts pass.
