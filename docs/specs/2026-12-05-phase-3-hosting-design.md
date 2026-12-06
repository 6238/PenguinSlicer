# Phase 3: hosting PenguinSlicer on Railway

Written Sat 2026-12-05, Pacific time. This is the design spec for the plan's
[phase 3](../plans/penguin-slicer-plan.md#phase-3-the-same-hosted), for what the guides do
not settle: where the two containers run, how they are built, deployed and reached, the
buckets, the secrets, and what the owner does by hand. It gives no time estimates.

**Read after:** [the plan](../plans/penguin-slicer-plan.md) and
[the architecture](../architecture.md), whose terms it uses. What each component builds for
phase 3 is in its guide and is built ([the build's records](../orchestration/phase-3/records/)).

The owner asked on Sat 2026-12-05 for this design, its plan and its building to go ahead
without a review of each, and decided that day: the service runs in the Railway project
"Popcorn Penguins", so that other people of FRC Team 6238 can reach and fix it; the trials run
there too where the owner's own Railway workspace cannot hold them; and the PenguinSlicer
Onshape app belongs to the owner's Onshape account. That evening the owner decided against a
staging environment: PenguinSlicer deploys straight to production, in the owner's words "let's
just make sure our local testing is solid and if there are ever any failures in prod we make
sure our local tests are better."

Everything said here of Railway, Cloudflare and R2 was seen from the real services on
Sat 2026-12-05 unless marked *believed*:
[the Railway and Cloudflare trials](../orchestration/phase-3/trials/railway.md),
[the R2 trial](../orchestration/phase-3/trials/r2.md) and
[the slice container's first run on Railway](../orchestration/phase-3/records/slice-image.md).

## Short answer

- **Two Railway services, in one environment.** `penguinslicer-front` and
  `penguinslicer-slice` run in the Railway project "Popcorn Penguins", in its `production`
  environment, beside the project's other services and touching none of them. The hosted
  address is `https://penguinslicer.popcornpenguins.com/`.
- **A deploy starts the new container before it stops the old one,** which is what Railway
  does. A health check on each service means a release that cannot start never takes over.
  No request fails at the change; a slice that was running in the old slice container runs
  again in the new one.
- **Each image is built by Railway from a Dockerfile in the repository,** with the
  repository's root as its context.
- **Two buckets at Cloudflare R2:** the state bucket and the log bucket, the front server
  holding a credential that reaches only those two.
- **Cloudflare is in front and is not a wall.** Railway serves the same name to anyone who
  goes around Cloudflare, so every limit is the front server's own and the client's address
  is the one Railway reports.
- **A release goes to production and is checked there by a script,** then walked there by
  a made-up user, from signing in to a downloaded slice. One command does it.
  What keeps a faulty release away is the suites inside the container, made better from the
  records of every failure met in production. What starts that command (a person, or GitHub
  on every merge) is [a choice left to the owner](#the-owners-choice-what-starts-a-deploy).
- **The owner does three things by hand,** each once: registers the Onshape app, makes the
  buckets' credentials at Cloudflare, and decides what starts a deploy
  ([What the owner does](#what-the-owner-does)).

## Terms

These terms belong to this design; every other term is the plan's or the architecture's.

| Term | Meaning |
|---|---|
| **the Railway project** | The project "Popcorn Penguins" at Railway, in the workspace of a co-lead of FRC Team 6238, which also runs the Popcorn Penguins' website, PenguinCAM and two other services. |
| **the environment** | The Railway project's `production` environment, the only one PenguinSlicer uses: its containers, private network, variables and address. (The Railway project has a `staging` environment of its own for other services; nothing of PenguinSlicer's runs there, and the two empty entries the trials left there are listed under [What the trials leave behind](#what-the-trials-leave-behind).) |
| **the front service** | The Railway service `penguinslicer-front`, which runs the front server's container. |
| **the slice service at Railway** | The Railway service `penguinslicer-slice`, which runs the slice container. (The plan's "slice service" stays the component.) |
| **hosted address** | The public address of the front service: `https://penguinslicer.popcornpenguins.com`. |
| **release** | One commit of `main`, built into the images of the services its changes touch. |
| **deploy** | Putting a release's image into one service. The word is used for nothing else: bringing a whole release to the environment is "running the deploy command". |
| **draining time** | The time Railway gives a container between telling it to stop and killing it. |
| **health check** | The request Railway makes of a new container, waiting for an answer of success before it sends the container any traffic. |
| **deploy check** | The script that checks the hosted service after the deploy command has deployed to it (the front server's `check-deploy`, run by its make target `test-hosted`). |
| **the walk** | The command, run by the deploy command after the deploy check, that walks the hosted service as a signed-in user would, from who is signed in to a slice of a tiny part downloaded and signing out, with no Onshape sign-in ([The walk](#the-walk)). |
| **the test identity** | The made-up user the walk signs in as, with one group of its own, defined once in the front server's code; no real user can be it or act for its group. |
| **the setup command** | The command, kept in the repository, that creates and corrects the services, settings, buckets and DNS records. |
| **the deploy command** | The command, kept in the repository, that deploys a release to the services that need it and runs the deploy check. |
| **the development copy** | The front server and slice service an owner or agent runs on one machine, reached at `http://localhost:6238`. |
| **the newest front server** | Of the front server processes alive at once, the one that started last. |

## Where it runs

```mermaid
flowchart TB
    br["wizard, in the browser"] --> cf["Cloudflare proxy"]
    cn["connector"] --> cf
    cf --> ed["Railway's edge"]
    ed --> fr["penguinslicer-front"]
    fr -->|"private network"| sl["penguinslicer-slice"]
    fr --> sb[("state bucket")]
    fr --> lb[("log bucket")]
    on["Onshape"] <--> fr
```

The diagram is the whole of PenguinSlicer's hosting: one environment.

**The Railway project.** Both services are created in the Railway project, in its
`production` environment, by the setup command, which names only these two services. Nothing of
PenguinSlicer's is created anywhere else at Railway, and no other service, volume, variable
or setting of the Railway project is read for its values or changed. Each service runs one
container, always on (Railway's serverless setting off), in the US West region, with
Railway's restart policy "on failure".

**The private network.** The front server calls the slice service at
`http://penguinslicer-slice.railway.internal:8640`, a name that resolves only inside the
environment. The slice service at Railway has no public domain and never gets one: its HTTP
interface has no sign-in. The trials found no way to reach a service without a public domain
from the internet. Both servers listen on IPv6 and IPv4 together, since Railway's health
check arrives over IPv6.

**The machine.** A container in the Railway project is x86_64 with 8 processors and a
memory limit of 8 GB. The slice service at Railway keeps the memory ceiling of 6,000 MB, the
time limit of 240 seconds, one Orca at a time and four slice jobs waiting, as the
architecture says. The eleven plates measured there peaked between 317 and 2,562 MB and took
4 to 30 seconds; no plate between 2,600 and 6,000 MB has been sliced anywhere, so the
ceiling stays a starting figure ([what is not known](#what-is-not-known)).

**No staging environment.** A release meets real Railway first in production. What stands
between a change and users is the suites, which run inside the container against fakes of
Railway, Cloudflare, R2 and Onshape, each fake kept true by the records of what the real
service did. A failure in production is worked from those records (the log bucket, the
deploy check's report, Railway's own log view): find where a fake and the real service
differ, correct the fake with a test made from the evidence, then fix the code.

## The images

Each service is built by Railway from a Dockerfile in the repository, `front/Dockerfile` and
`slice/Dockerfile`, each named to its service by Railway's variable for the Dockerfile's
path, with the repository's root as the build's context. The front server's image builds
the wizard in a stage of its own and holds the built pages, the front server and the relay.
The slice container's image holds the slice service and the pinned Orca, taken by the slice
service's own install script, so the Orca version and its checksums are written in one
place. Each server runs as an unprivileged Unix user, and Orca as a third.

There is no docker in the agents' containers. The slice container's checks run inside the
running container at Railway, from `railway ssh`, and pass there. The front server's image
check starts the image under docker; with no docker, the same checks run the image's own
start command from a checkout, which passes. The front server's image is built at Railway,
and no check has run inside its running container: the deploy check, against the hosted
service, is the first.

**The version.** The front server's version is its build moment and the commit it was built
from. The deploy command gives the build the commit. Every answer carries the version, which
is how the deploy check knows the new release is the one answering.

## What a deploy does

Railway's order, seen in ten deploys and the same however the deploy was started:

1. The new container starts while the old one serves.
2. When the new one answers its health check, Railway moves the service's name and its
   public traffic to it. The name never resolved to both containers, and no request by name
   failed.
3. Within three seconds the old container is told to stop. It keeps its network and its
   open connections until it is killed, at the end of the draining time.

The same was seen for a public service with a health check, watched from outside through
Railway's own domain and through Cloudflare: no request failed, requests in progress
finished on the old container, and an open progress stream ran on until the old container
was killed and then ended cleanly.

A new container that exits at start, or whose health check does not answer with success,
never takes over: the old one goes on serving and the deploy is marked failed. Without a
health check a container that exits at start does take over, and the service is down until
a good deploy. So **both services have a health check**, and a deploy that fails harms no
user.

Neither service has a Railway volume. A volume makes Railway stop the old container before
it starts the new one, at the cost of several seconds in which nothing answers at every
deploy, and of an outage whenever a new release cannot start.

### The front service

The health check is the front server's health route, which answers only once the server can
serve. The draining time is 45 seconds: the front server's own bound on stopping, 30
seconds, plus 15. Asked to stop, the front server finishes the uploads and downloads in
progress, closes its progress streams and answers its held syncs, as the architecture says,
so pages and connectors reconnect and reach the new container.

**Two front servers are alive at once,** from the moment the new one starts until the old
one is killed, and Railway tells the old one to stop only after the new one is serving. The
front server's background work (following slice jobs to their stored sliced files,
collecting at start, gathering the slice service's lines, the sweep of expired sliced files)
and the relay inside it were built for one process. So:

- **Only the newest front server does background work.** A new front server claims the
  background work only once Railway gives it traffic: when its health route has answered
  success once, or when it receives a request that is not a health check. It never claims
  at the start of its process, and before its claim it does no background work. Its claim
  is a record in the state bucket naming it. Before each piece of background work a front
  server reads that record. One that finds another named there stands down at once, without
  waiting to be told to stop, and goes on answering the requests it still receives. So the
  two overlap in background work for at most one round of it, a few seconds.
- **Standing down can be undone.** The front server at work writes its record again at
  each of its own rounds, every five seconds. One that is stood down reads the record at
  each of its rounds. If the record has not changed for six rounds in a row (thirty seconds),
  the front server named in it has stopped working: it died after its claim, or it never
  got its traffic after all. The one stood down then takes the work up again, its relay
  included. It writes its own record only if the record is still the stale one, so when two
  try to take the work up at once, only one does. Thus a failed deploy never leaves the
  front server that still serves without its background work for good, and once things
  settle, at most one front server works.
- **What both may still write in those seconds is harmless twice.** A sliced file stored
  twice is the same bytes under the same name. A record that a sliced file is stored is never
  replaced by a record that it was lost. The slice service's lines are written to the log
  bucket by whichever front server moves the log's position, which is written only if it has
  not changed; the one that is refused throws its lines away. A delivery job's permission to
  start is given once, by the bucket's own check.
- **The relay reads the bucket for what it does not know.** A send or a pairing made through
  the old front server in the seconds after the new one started is in the state bucket and
  not in the new relay's memory; the relay looks in the bucket before it answers that it does
  not know a delivery job, a connector or a pairing.
- **A slice job submitted through the old front server** after the new one collected is
  followed by the new one as soon as its page asks about it, which the page does when its
  progress stream closes at the old one's stop.

A fast test holds each of these with two front servers on one set of buckets.

### The slice service at Railway

The health check is a route of the slice service's HTTP interface that answers at once and
does nothing else, added to [its contract](../../contracts/slice-http-interface.md) in this
phase. The draining time is 30 seconds (Railway took about 45 in practice): nothing can
count on reaching the old process once the name has moved, so there is nothing for a longer
time to protect, and a short one frees the old container's memory sooner.

A deploy of the slice service at Railway moves the name to a new, empty slice service
process. The architecture's table
[The slice container restarts](../architecture.md#what-a-restart-does) describes what users
see, and holds as written: a slice that was waiting or running starts again, submitted by
its page unasked; a finished one is in the state bucket; a print is not affected. The old
process, asked to stop, refuses new plates with its stopping answer.

One thing follows from Railway's order that the front server must do. Its connections to the
slice service are kept open and reused, and an open connection still reaches the old
container after the name has moved. So when the slice service answers that it is stopping,
or a connection to it fails, the front server closes its connections to the slice service
and makes the request again once on a new connection, which reaches the new container. Only
if that one also answers "stopping" is the answer passed to the page, which then waits and
submits again as the wizard's guide says. This holds for the requests that can be made
twice without harm: submitting a plate (a repeated submission is answered with the first
attempt's slice job), asking about a slice job, the listings and the gathering of lines. A
part being uploaded cannot be sent twice by the front server, which does not keep it; its
failure is answered to the page, which uploads again by itself. A progress stream open on
the old container ends when that container is killed, and the page, asking about its slice
job, is told the slice job is unknown and submits again. The front server's gathering of
lines follows one slice service process at a time: it knows each process by the mark the
process gives its lines, and starts from the first line of a process it has not met.

The old process's last lines (that it is stopping, that it stopped) stay in Railway's own log
view, which keeps seven days, and are not in the log bucket. The architecture allows for
this case.

## Cloudflare

- **DNS.** For each hosted address, a proxied CNAME record to the target Railway gives for
  the custom domain, and the TXT record Railway asks for to verify it. The zone
  `popcornpenguins.com` already has seven names set up this way.
- **TLS.** The zone's mode is "Full", which Railway requires, and stays as it is.
- **Nothing else is configured:** no rule, no cache setting, no exception. The front server
  marks every answer but its page files as not to be stored, and Cloudflare's defaults honour
  that.
- **What Cloudflare does to requests,** seen through a proxied name: a request body up to
  100 MiB passes and a larger one is refused; a response must begin within 125 seconds;
  progress streams arrive within a tenth of a second of being written; a client that sends
  Python's default user agent is refused, and one that names itself passes. So everything of
  PenguinSlicer's that makes requests (the connector, the deploy check, the command that reads
  the log bucket) sends a user agent of its own.
- **Cloudflare is not a wall.** Railway serves the hosted address to anyone who connects to
  Railway directly, with a valid certificate, and passes on whatever Cloudflare headers the
  caller invents. So the front server trusts no Cloudflare header, and no protection is
  placed in Cloudflare alone. The client's address, used to count pairing-code offers from
  one address, is the one Railway reports in its own header, which Railway's edge sets itself
  on both paths and which held the true address in the trials. A setting tells the front
  server it is behind Railway's edge; the settings file sets it, and the setup command
  refuses a settings file without it, since without it every stranger would count as one
  address. One kind of caller can still invent that header: a process inside the
  environment's private network, which reaches the front server without passing the edge.
  That is the slice container, and every other service of the Railway project in the
  environment (*believed*, from Railway's documentation: one private network for each
  project and environment). Such a caller could at worst use up the pairing-code offers of
  an address, and that is accepted; what else the private network lets through is under
  [What the private network lets through](#what-the-private-network-lets-through).
- **The sign-in cookie cannot be set by another site of the zone.** The hosted address
  shares `popcornpenguins.com` with the Railway project's other sites, and a site can set a
  cookie for the whole zone. When hosted, the cookie's name carries the prefix (`__Host-`)
  that makes a browser accept it only from the hosted address itself.

## The buckets

| Bucket | Holds | Rule for deleting old files |
|---|---|---|
| `penguinslicer-state` | The state bucket | Files under `sliced/` three days after they were last stored |
| `penguinslicer-log` | The log bucket | Every file after ninety days |

The buckets are private, in the Cloudflare account that holds the zone, and are created with
their rules by the setup command, which also creates the Railway services. The R2 trial confirmed what
the design relies on: a write only if the file is absent, a write only if it has not
changed, a listing that is current at once, and that storing a file again restarts the
three-day count.

**Credentials.** The front server holds one R2 credential that reads and writes objects in
the two buckets and nothing else, made by the owner at Cloudflare
([What the owner does](#what-the-owner-does)): the agents' Cloudflare token cannot make
credentials, on purpose, since a token that makes tokens can give itself anything. There is
no credential of its own for reading the log, by the owner's decision of Sat 2026-12-05: the
agents read the log bucket with R2 keys derived from the Cloudflare token they already hold
(the access key id is the token's id, the secret the SHA-256 of the token's value, as
Cloudflare documents). The cost, accepted by the owner: an agent reading the log holds a
token that can write to and empty every R2 bucket of the account and edit the zone's DNS.
The deploy check reads no bucket at all and holds no credential
([Setting up, deploying, checking](#setting-up-deploying-checking)).

**Who else can write.** The architecture says only the front server's credential and the
owner can write to the buckets. Two more can, by the owner's grant of Sat 2026-12-05, and the
architecture is corrected to say so: the agents' Cloudflare token, which can create, change
and empty any R2 bucket of the account and edit the zone's DNS records, and so could plant a
record of a delivery job; and every member of the Railway project, who can read the front
service's variables. The agents' Railway token is the owner's own and reaches everything the
owner reaches at Railway, the Railway project's other services included. Narrowing the
agents' Cloudflare token to DNS alone once the hosting is set up is a step the owner
can take at any time; the setup command then needs the wider token only when a bucket or its
rule changes.

## Onshape

One Onshape app, "PenguinSlicer", owned by the owner's Onshape account, serves the hosted
service and development. It asks to read the user's profile and documents and never to
write. Its two redirect addresses are the hosted address's and the development copy's
(`http://localhost:6238`), each followed by the callback's path `/signin/callback`. The front
server reads the app's client identifier from `PENGUIN_ONSHAPE_CLIENT_ID`, a setting kept in
the settings file, and its secret from `PENGUIN_ONSHAPE_CLIENT_SECRET`, which the setup
command gives the front service from the owner's `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`.
Nothing of PenguinSlicer's reads `ONSHAPE_CLIENT_ID` or `ONSHAPE_CLIENT_SECRET`, the names
PenguinCAM's development app has in the agents' containers, so the two apps cannot be mixed
up. One app for both follows from the owner registering one app: its cost is that the
development copy's sign-ins are counted against the same yearly allowance as the hosted
service's (two calls a sign-in).

The development copy's redirect address is port 6238 of the machine, the port PenguinCAM's
development server is pinned to by its own Onshape app. So on one machine the development
copy, when it signs in with Onshape, and PenguinCAM's development server cannot run at the
same time. The calibration run of the stand-in for Onshape on one machine uses port 6238
too, for the same reason.

Failed sign-ins are limited: a client that keeps sending the front server back from
Onshape with codes that fail is refused past a small number a minute (proposed: ten from one
address, an IPv6 address counted by its /64, and a hundred from all addresses together), so
nobody can make the front server send Onshape token exchanges without limit.

The front server sends its sign-in requests to the Onshape addresses PenguinCAM's working
code uses, and a setting switches it to the addresses Onshape's documentation names.

The sign-in is built against a stand-in for Onshape, from Onshape's documentation and
PenguinCAM's code. The first real sign-in is a calibration run of that stand-in
([the front server's record](../orchestration/phase-3/records/front-signin.md) lists what
real Onshape must confirm, most doubtful first), made in production.

## Secrets and settings

Every secret is a variable of the front service at Railway; the slice service at Railway
holds none.

| Secret | Who makes it | Where it lives |
|---|---|---|
| The Onshape app's client secret | The owner, at Onshape | The owner's Keychain, and the front service |
| The cookie key | The setup command, at random, sent straight to Railway and never shown | The front service |
| The relay's secret key | The setup command, the same way | The front service |
| The credential that reads and writes the two buckets | The owner, at Cloudflare | The owner's Keychain, and the front service |
| The agents' Railway token and Cloudflare token | The owner | The owner's Keychain |

Whoever is a member of the Railway project can read the variables of its services, so the
people who can fix PenguinSlicer there can also read its secrets. That follows from the
owner's decision to run it where others can help, and is accepted.

**The reduced form.** The hosted front server starts without the values the owner makes, by
the owner's decision of Sat 2026-12-05 ("make the prod work without those values"), so that
production can be brought up and tested by an agent before they exist. Without the Onshape
app's secret or client identifier, signing in is not set up: every request carrying a valid
cookie works, and a sign-in is answered at once with the failed sign-in page and an error
report of the service's (`front.sign_in_unavailable`), nothing sent to Onshape. Without the R2
credential (both of its values absent), both buckets are kept in their folder form on the
container's own disk, so nothing outlasts a deploy or a restart (sliced files,
configurations, paired printers, delivery jobs, and the log beyond Railway's own log view),
which is the stated cost. It is never silent: one warning line for each reduction at every
start, the front server's report of its joints naming each, and the deploy check printing
each at the top of its report. Still stopping the start, naming the variable: the cookie key
and the relay's secret key absent or of the wrong form, one of the R2 credential's two
values without the other, and any setting of the wrong form. The development identity stays
refused when hosted.

The Onshape app's client identifier is not a secret, by the owner's ruling of Sat 2026-12-05:
every user who signs in sees it in the address bar, and the log may show it. It is a setting.

The settings that are not secret (the hosted address, the Onshape app's client identifier,
the slice service's private address,
the buckets' names and R2's endpoint, the bound on stopping, the memory ceiling, the
Dockerfile's path, the draining time, the health check's path) are written in one file in
the repository, which the setup command applies. The repository is
where a setting is changed; a setting changed by hand at Railway is put back by the next
run.

Replacing each secret follows the architecture's table
([Replacing a secret](../architecture.md#security)); the steps for each, at Railway,
Cloudflare and Onshape, are written as a procedure in the repository.

## Setting up, deploying, checking

Three commands, in a folder `deploy/` at the repository's root, each acting on the one
environment and refusing any other project, environment or service name than
PenguinSlicer's own:

- **Set up** creates what does not exist and corrects what differs: the two services, their
  settings and non-secret variables, the buckets with their rules, the custom domain and its
  two DNS records, whose zone and names are constants of the commands' code, never taken
  from the settings file. It makes the cookie key and the relay's secret key, both in one
  change, only for a front service never deployed; if either is absent from one that has
  been deployed it stops and says so, since a new key signs every user out or unpairs every
  printer. It fails when either service can be reached from outside but through the front
  service's address (a public domain or a TCP proxy on the slice service, a TCP proxy on the
  front service, or an answer about them it cannot read), and reports, leaving them, the
  variables at Railway the settings file does not name. It can be run again at any time and
  changes nothing that is already right. It checks at its start that its tokens and tools
  are present, stopping, naming what is missing, before it changes anything. A value the
  owner makes that is absent is said, with what the front server will lack, and the rest
  goes on (the reduced form). When the owner's R2 credential is given, it is tried before
  anything is given to Railway: a small write and delete under `credential-check/` in each
  bucket.
- **Deploy** puts one commit of `main` into the services whose folders changed since the
  commit each is running, the slice service first when both changed, waits for Railway to
  report each deploy's outcome, and runs the deploy check. The commit being built is given to
  the build as a variable of the service, so the version never depends on how the files
  reached Railway; which commit a service runs is recorded on it only once Railway reports
  that deploy succeeded, so a deploy cut short is deployed again by the next run. Changed
  paths are read from git whole, a moved file under both its paths. A change of the settings
  file reaches the running containers only by the setup command and then a deploy of every
  service. Which folders belong
  to which image is written once, in the settings file; a test holds each Dockerfile to it.
  Once the deploy check passes it runs the walk. A deploy that Railway marks failed, a deploy
  check that fails, or a walk that fails, ends the command with a failure and a report in
  plain words; nothing is rolled back by itself.
- **Check** runs the deploy check alone.
- **Walk** runs the walk alone.

**The deploy check** asks only what needs no sign-in: it reads no bucket and holds no
credential. It is given the commit each service should be running, which need not be the
same commit, since a release that changes one service leaves the other as it was. It checks
that: the health route answers with the front service's commit in its version; the
connector's file is served; a changing request without the wizard's mark is refused; a
request without a sign-in is answered "not signed in"; and the front server's report of its
own joints, a route beside the health route that needs no sign-in and holds only versions,
moments and yes or no, shows the front server doing the background work, a write the state
bucket answered since it started, a file of the log written since it started (or the first
not yet due), and the slice service's version at its commit heard over the private network
in the last few minutes. Every moment it compares is the front server's own clock, given in
the report, so no two clocks are compared; it asks again for up to two and a half minutes,
and a failure names each joint still broken. The health route itself stays cheap and
answers success as soon as the front server can serve, since Railway's health check gates
traffic on it. In the reduced form the check passes, with each reduction printed at the top
of its report; the deploy command makes a reduction a failure whenever it holds the owner's
values, so a release never quietly falls back.

### The walk

The deploy check asks only what needs no sign-in, so it cannot show that a signed-in user
can slice. The walk does, after every deploy, with nobody signing in to Onshape and no
credential added: the owner decided on Sat 2026-12-05 that every deploy proves the basics
work, quickly, with nothing new for anyone to make or maintain.

**How it signs in.** A sign-in is only the cookie, sealed with the cookie key; the front
server keeps no session. The walk reads the cookie key from the front service's variables at
Railway, one request with the Railway token the deploy command already uses, and has the
front server's own cookie code, run in the front server's environment, seal the cookie of
**the test identity**. Nothing is added to the hosted front server: no route, no setting, no
secret. The key and the cookie are held in the walk's memory only, and never printed, logged,
written to disk or put in an error. It never starts a sign-in, so it works the same against
the front server's reduced form, before the owner's values exist: there no sign-in can be
made, but a cookie made with the key is read as anywhere, and signing out and "not signed in"
work as ever.

**The test identity** is defined once, in the front server's code, where the walk and the
command that reads the log both name it. Its user id, `penguinslicer-walk`, and its one
group, `penguinslicer-walk-group`, cannot be Onshape's ids, which are 24 hexadecimal digits;
so no real user is the test identity, no real cookie lists its group, and the test identity
lists no real group. Its name says it is a made-up user. Its cookie carries what a real one
carries, Onshape's tokens among them, made up and marked `NOT-AN-ONSHAPE-TOKEN`. The front
server treats it as any user; the command that reads the log leaves its lines out of the
reports of who uses the service and says how many it left out.

**What it does,** against the hosted address, with a user agent of its own, each step timed:
who is signed in is the test identity; the configuration and the table of settings are
served; the wizard's page and one of its files are served; a tiny part, a box of 10 by 10 by
2 mm in 12 triangles, is uploaded; a plate configuration with one instance of it is
submitted with the first profile of the configuration; the slice job is followed on its
progress stream to its end, checking that the reports arrive as they are written and are not
held back on the way (judged against the slice service's own times in the reports, and only
when they span long enough to tell, a fifth of a second: the real Orca slices the tiny part
so fast that they usually do not, and the walk says so); the sliced file's details are read, and the sliced file is downloaded
and opened (a zip holding the plate's G-code, its layer count and its moves); a request that
changes something without the wizard's mark is refused; signing out removes the cookie and
the next request is answered "not signed in".

**What it leaves behind,** each removed by the service's own rules: the part in the slice
service's part store (two hours after its last use), the slice job in the slice service's
memory (two hours after it ends), the sliced file (two hours after its slice ended), and its
log lines (ninety days). It writes no configuration.

**Its report** is plain words. A walk that passes prints two lines: its total time, its
slowest steps and the sliced file. One that fails names the step, what was expected and what
came back (the status, the error code and the error report's sentences), lists every step
before it with its time, and ends the deploy command with a failure. Its target is under 30
seconds when the slicer is free, most of it Orca's slice; a slower walk is a finding, never a
failure.

**A busy slicer.** The slice service runs one Orca at a time with four waiting, so a user's
slice may be ahead of the walk's. The walk waits its turn for up to three minutes; past that
it reports that the slicer was busy, which is not a failure of the release, and the deploy
command ends with a status of its own (3). Once its slice runs, two minutes bound it, as a
guard against a hang.

**When the deploy check fails,** the release is in production and nothing is rolled back by
itself. The failure is worked from the records, as the owner decided: the deploy check's
report, the log bucket and Railway's own log view show where a fake and the real service
differ; the fake is corrected with a test made from that evidence, then the code is fixed,
and the fix goes out as the next release. When users are harmed meanwhile, the previous
release is put back first.

**Putting the previous release back** is done by hand: the deploy command is run with the
earlier commit. That builds the earlier code again with
a new build moment, so its version is newer than the faulty one's and every open page
reloads onto it; the variables at Railway stay as they are. Railway also has a control that
redeploys an earlier deployment (*believed*, from its documentation: kept 72 hours on this
plan); it brings back that deployment's variables and an older version that open pages will
not reload onto, so it is for the case where the build itself cannot be made. The procedure
is written in the repository.

**The three commands are a project of their own,** `deploy/`, with a fast suite like every
component's: what decides (which services changed, what is refused, what differs from the
settings file) is tested against stand-ins for Railway's and Cloudflare's interfaces, each
behaviour of a stand-in marked as seen in the trials or believed.

### The owner's choice: what starts a deploy

**What this is.** The plan says PenguinSlicer is deployed continuously: a change goes out
when it is ready. Something has to run the deploy command when a pull request is merged.

**What is true today.** The repository has no automation at GitHub: suites are run by the
agents that build a change, before it merges. The Railway project's other services deploy
through Railway's own connection to GitHub: Railway watches each repository and builds on
every push to `main`. The owner's Railway account is a member of the Railway project and has
no GitHub connection of its own, so an agent cannot set that up for PenguinSlicer. Until
this is decided, an agent or the owner runs the deploy command after a merge.

**Option A: a workflow at GitHub runs the deploy command.** On every push to `main`, GitHub
runs the suites, then the deploy command.

- What it needs: a Railway token for the environment, stored as a secret of the repository
  at GitHub, and nothing else secret: the deploy check holds no credential, and the setup
  command, which is not part of a deploy, is not run at GitHub; Railway's command-line tool
  installed on GitHub's machine, since the deploy command
  uploads each release with it, and the front server's environment installed there, since
  the deploy check is the front server's; and the suites running at GitHub, which they never
  have (the real-Orca suite needs Orca installed there). A Railway
  token for the environment reaches every service of the Railway project in it, the website
  and PenguinCAM included, so whoever can change the repository's workflows could deploy to
  those too.
- What a user sees: a release reaches production some minutes after its merge, only after
  the suites passed. A failure of the suites stops before the deploy, and a failed deploy
  check is reported; GitHub sends its usual mail to whoever merged.
- What it costs: GitHub's minutes for a public repository are free. The pipeline is in the
  repository, where it can be read and changed by pull request.

**Option B: Railway's connection to GitHub, as the project's other services use.** Railway
builds each service when a push to `main` touches its folders.

- What it needs: someone whose Railway account is connected to GitHub, with access to
  `6238/PenguinSlicer`, connects the two services once. The same person, or anyone, then
  sets which folders each service watches.
- What a user sees: a release reaches production on every push, whether or not the suites
  passed: Railway runs none of them. The deploy check still has to be started by something.
- What it costs: nothing more. It depends on that person's connection staying in place.

**Option C: a person or an agent runs the deploy command** after each merge, as today.

- What a user sees: a release goes out when someone remembers. It is the only option with
  nothing new to set up, and the only one that is not continuous deployment.

**Recommendation.** Option A. It is the only one that puts the suites, the deploy and the
deploy check in order with nobody in the loop, and it keeps the whole path in the repository.

**How far the token of option A can be limited** (looked up Sat 2026-12-05 in
[Railway's documentation](https://docs.railway.com/guides/public-api)). Railway's narrowest
token is a project token, "scoped to a specific environment within a project": it reaches
every service of `production` in the Railway project, the website and PenguinCAM included,
and nothing outside it. No token is scoped to one service. Two things narrow it further:

- At GitHub, the token stored as a secret of an environment restricted to `main` is readable
  only by a workflow running on `main`: a pull request or another branch cannot read it, so
  only a merged change to the workflow could misuse it.
- PenguinSlicer in a Railway project of its own, made by the co-lead in the same workspace so
  that others of FRC Team 6238 keep their access: a project token then reaches PenguinSlicer
  alone. It also closes
  [what the private network lets through](#what-the-private-network-lets-through), since a
  project's private network is its own. It costs moving the two services, their variables
  and the domain, which signs every user out and unpairs every printer.

With a project token the deploy command changes a little: such a token is sent in the header
`Project-Access-Token` and read by Railway's tool from `RAILWAY_TOKEN`, where the account
token it uses today is sent as a bearer token and read from `RAILWAY_API_TOKEN`.

**What the owner said** (Sat 2026-12-05): PenguinSlicer should probably deploy the way
PenguinCAM does, which is option B; the owner will talk with the co-lead who owns the Railway
project before deciding. Until then an agent or the owner runs the deploy command after a
merge.

**What is not known.** How long the suites take on GitHub's machines; whether a token made
for the environment of the Railway project can do everything the deploy command does (Railway
documents such a token as able to deploy and read logs, and does not say whether it can set
a variable, which the deploy command does); whether a member of the Railway project who is
not its owner can make a project token; under option B, what runs the deploy check and the
walk after Railway has deployed, and whether Railway's building both services at once, in no
order, is safe for the two; and whether the co-lead who owns the
Railway project agrees to tokens for it being stored at GitHub.

## What it costs, and what bounds the cost

Railway bills the Railway project's owner by the minute for the memory and processor each
container uses, not for its limit. By Railway's published rates an idle front server and an
idle slice service cost a few dollars a month together, and a slice costs a fraction of a
cent. The first month's bill settles it, as the architecture says.

No spending limit is set. Railway's hard limit takes every service of a workspace offline
when it is reached, which here would take down the Popcorn Penguins' website and PenguinCAM
with PenguinSlicer. What bounds PenguinSlicer's cost is its own limits: one Orca at a time,
under a memory ceiling and a time limit, in a container that can hold no more than 8 GB.

## What the owner does

Each of these is done once, by hand, because no agent can or should do it. The steps, click
by click, are in [the owner's steps](../orchestration/phase-3/owner-steps.md); the
procedures after them are in [the hosting guide](../guides/hosting.md).

1. **Register the PenguinSlicer Onshape app** on the owner's Onshape account, with two
   redirect addresses (the hosted address's and the development copy's); store its client
   secret in the Keychain as `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, and give its client
   identifier, which is not a secret, to be written into the settings file.
2. **Make one credential at Cloudflare R2** once the setup command has created the buckets:
   one that reads and writes objects in the two buckets; and store its two values in the
   Keychain.
3. **Decide [what starts a deploy](#the-owners-choice-what-starts-a-deploy).**

Before the first two are done, the hosted service runs in its reduced form
([Secrets and settings](#secrets-and-settings)). Once their three values reach the agent, it
runs the setup command and deploys again, and the reduced form ends; the deploy check then
fails any release that falls back to it. The first real sign-in is the calibration run of
the stand-in for Onshape, which the owner makes in a browser at the hosted address.

## What the trials leave behind

The trials' own things are removed when phase 3 is declared done, by the agent that made
them: the project `penguinslicer-trial` in the owner's own Railway workspace, the DNS
records of `penguinslicer-trial.popcornpenguins.com` (removed already), and the bucket
`penguinslicer-trial-1206` once the time R2 takes to delete under a rule has been read from
it.

One thing the agents cannot remove. Both services, `penguinslicer-front` and
`penguinslicer-slice`, still have an entry in the Railway project's `staging` environment,
left from before the owner decided against staging. Each is empty: no deployment, domain,
variable or volume. A Railway service is one object across a project's environments, and
removing it from one environment was refused to the owner's token ("Not Authorized"):
Railway's documentation says a project's editors cannot delete services, so only the
Railway project's owner, the co-lead, can. Empty, they run nothing and serve nothing. The
Railway project's
owner removes them or leaves them; the steps, and the risk to production that Railway's
documentation leaves open, are in
[the hosting guide](../guides/hosting.md#the-two-empty-entries-in-staging).

## What is not known

- **Orca near the memory ceiling.** No plate that peaks between 2,600 and 6,000 MB has been
  sliced. The slice service's estimate also overstates large bodies three to six times. Both
  need heavier plates, measured at Railway with the command the slice service has for it.
- **Real Onshape.** Everything in the sign-in is believed until the calibration run: the
  lengths of Onshape's tokens (which decide whether the cookie fits), the answer for an
  account in no company or classroom, which call lists classrooms, and whether an account
  other than the owner's can approve an app that is not in Onshape's App Store.
- **The connector's first download through Cloudflare.** The connector names itself and
  passed; the tool that fetches the connector's code at its start sends its own user agent,
  not seen through Cloudflare yet.
- **A client's IPv6 address through Railway's edge.** The limit on pairing-code offers counts
  the address Railway's edge reports, compared whole. Whether the edge reports an IPv6
  client's address was not seen; if it does, one machine with many IPv6 addresses is not
  held by the limit for one address, and the relay's limit for all addresses still holds.
- **Bot Fight Mode.** Whether the zone has it on cannot be read with the agents' token. A
  named script client was never challenged in five minutes of requests, so nothing rests on
  it today.
- **The front server's memory** with fifty held syncs and forty progress streams, and
  **the cost** of a month.
- **Railway's limit on requests to its own interface.** The trials' polling of deployment
  states locked the agents' token out of Railway's interface for about forty minutes
  (Railway documents 1,000 requests an hour on this plan). The deploy command asks for a
  deploy's state no more often than every few seconds and stops with a plain message when
  it is refused for asking too often.
- **The front server's R2 code** has passed only its stand-in until its calibration run,
  which an agent makes on a throwaway bucket of its own with the agents' Cloudflare token;
  the owner's credentials themselves are tried by the setup command, a write and a delete,
  before the first deploy.
- **Believed from documentation, not seen:** that a credential can be limited to two buckets,
  and that Cloudflare stores no answer marked as not to be stored.
- **When R2 really deletes** under a rule: the documentation says within a day of a file
  falling due. A rule of an hour was accepted; when it acted has not been looked at.

## Differences from the documents as written

What must change in the living documents when this design is built; the build changes them.

| Document | What it says | What is true |
|---|---|---|
| The architecture, "To confirm before building on it" | Railway's behaviour at a deploy is unknown; the worst case is a plain stop and start | Railway starts the new container first and moves the name when the health check answers; the old one is stopped after. No gap, and two containers alive for the draining time |
| The architecture, "The slice service's lines at a deploy" | A stopping slice service waits to be collected and gathered | Its replacement already holds the name; the old process's running slice and last lines are collected only over a connection still open. The slice runs again; the lines stay in Railway's log view |
| The architecture, "What makes a deploy cheap" | A container asked to stop finishes what it is doing: the slice container finishes its slice and waits for the front server | True of the front server. The slice service at Railway is given 30 seconds, and its running slice runs again in the new container |
| The architecture, "Size" | 8 GB is the most a container gets on the Hobby plan | A container in the Railway project has 8 GB and 8 processors. Railway's plan table says more; 8 GB is what was seen |
| The architecture, "Security", who may use it; printer delivery's guide and details; [the relay and its caller](../../contracts/relay-caller.md) | The address Cloudflare reports is used to count pairing-code offers | The address Railway reports. Cloudflare's header can be forged by going around Cloudflare |
| The architecture, "Secrets" | Six secrets, the Onshape app's client identifier among them | Five secrets of one hosted environment. The client identifier is a setting, not a secret; the five are the client secret, the two keys, the R2 credential and the owner's Cloudflare sign-in (no credential only for reading the log: the agents read it with their Cloudflare token). One Onshape app serves the hosted service and the development copy |
| The architecture, "Keeping it true" | After each deploy a short scripted check runs; when it fails, the owner puts the previous version back | The deploy check; a failure is worked from the records, and the previous release is put back first only when users are harmed |
| The architecture, "Security", uploaded files as hostile input | Orca runs as a Unix user of its own and cannot reach another slice job's files | The same, and Orca shares the slice container's network: what that lets it reach is stated as a known limit |
| [The wizard and the front server](../../contracts/wizard-front-server.md) | The sign-in cookie and the trip's cookie are named `penguinslicer` and `penguinslicer_trip`; no health route | Hosted, both names carry the prefix `__Host-` and the trip's cookie is at `Path=/`; `GET /health` answers with the version and needs no sign-in |
| [The relay and its caller](../../contracts/relay-caller.md) | One relay in one front server process | Two relays may be alive at once, one in each front server; the older one is told to stand down when the front server finds a newer one, and every relay reads the store for what it does not know |
| [The repository's README](../../README.md) | Five components | Five components and a sixth project, `deploy/`, the hosting's settings and commands, with [the hosting guide](../guides/hosting.md) |
| The plan, phase 3, "First, what Railway does at a deploy" and "the measurements" | To be done | Done, with what is still unmeasured listed above |
| The plan, phase 3 | Tests on the hosted service show that a deploy of both containers loses no log line | The slice service's last lines at a deploy stay in Railway's log view; the test is of what is true: every line the new processes write is in the log bucket |
| The slice service's HTTP interface, "Gathered before it exits" | The stopping process waits until its lines are gathered | It does not wait to be gathered when hosted; the contract says what it does at a stop with nothing reaching it |
| The architecture, "Security", who can write to the buckets | The front server's credential and the owner | Also the agents' Cloudflare token and, through the front service's variables, the members of the Railway project |
| The front server's and the slice service's guides and details | The stop of the slice service waits up to 10 seconds for its lines, inside "the time Railway allows" | The draining time is a setting of each service at Railway: 30 seconds for the slice service, the front server's bound plus 15 for the front service |

## New entities and identifiers

- Two Railway service names, `penguinslicer-front` and `penguinslicer-slice`, in the
  environment `production`. The slice service's private name,
  `penguinslicer-slice.railway.internal`, follows from its service name and is written in one
  place, the settings file.
- One hosted address and its DNS names, `penguinslicer` and `_railway-verify.penguinslicer`
  under `popcornpenguins.com`.
- Two bucket names, above. A bucket's name says its kind.
- No new record, id grammar or format in either bucket.

## Security invariants this design touches

- **The slice service's HTTP interface is reachable only from the front server.** From the
  internet, held by the slice service at Railway having no public domain and no TCP proxy:
  the setup command never gives it one and fails if it has one, or if Railway's answer about
  them cannot be read. Inside the environment's private network the invariant does not hold
  as written: see the next section.
- **The front server never starts with the development identity when hosted.** Held by the
  front server's own refusal whenever its address is `https`, and at Railway whatever its
  address, and by the settings file refusing the variable, built in this phase.
- **A missing value the owner makes is never silent.** The front server runs its reduced
  form without the Onshape app's values or the R2 credential, and says so at every start, in
  its report of its joints and at the top of the deploy check's report. A missing cookie key
  or relay key, or half an R2 credential, still stops the start, naming the variable.
- **Only PenguinSlicer's DNS records are touched.** The zone and the two names are constants
  of the commands' code; a settings file naming another address is refused.
- **No secret in the repository, a bucket, a log line or a page.** The setup command sends the
  two keys it makes straight to Railway and prints neither; the settings file holds no secret.
- **Limits are enforced by the front server, not by Cloudflare,** since Cloudflare can be
  gone around.
- **Whoever holds the cookie key can sign in as anyone.** That has been so since the cookie
  was designed: a sign-in is the cookie, and the key seals it. The walk uses it for the test
  identity alone, a made-up user who can act for no real group; it reads the key at Railway
  with the token the deploy command already holds, which can read every variable of the
  front service anyway, and keeps it in memory only. So the walk adds no credential and
  widens no one's reach.

### What the private network lets through

A known limit, not decided here.

**What is true.** Railway gives each project and environment one private network
(*believed*, from Railway's documentation; the trials saw services of one project reach each
other by name, and never tried two services of different owners). PenguinSlicer's two
services share the `production` environment of the Railway project with the Popcorn
Penguins' website, PenguinCAM and two other services. So:

- **A flaw in Orca** reaches more than the forged client address named under
  [Cloudflare](#cloudflare). Orca runs as a Unix user of its own, with no capability and no
  way to gain one, and cannot read another slice job's files (folders it may pass through
  but not list, names that are hashes). But it shares the slice container's network: it can
  call every port the Railway project's other services listen on inside the environment,
  the front server's included, and anywhere on the internet. So it could send out the parts
  of the slice it is running, and probe the other services.
- **A flaw in any other service of the Railway project** reaches the slice service's HTTP
  interface, which has no sign-in: every part uploaded in the last two hours and every
  sliced file the slice container still holds, and the ability to submit slices.

**What would close it, and what each costs.** Closing Orca's network (running it in a
network namespace of its own, with no network) needs a capability the slice container is
not given today, or a change to how the image starts Orca; whether Railway's runtime allows
it has not been tried. Closing the slice service to the other services needs a secret
shared by the front server and the slice service, checked on every request: a change to the
slice service's HTTP interface and a seventh secret to replace by procedure. Moving
PenguinSlicer to a Railway project of its own would close both, against the owner's decision
to run it where others of FRC Team 6238 can help.

**Recommendation.** Add the shared secret between the front server and the slice service
before PenguinSlicer has users outside FRC Team 6238. It is the smallest of the three, it
closes the larger of the two openings (a stranger's parts readable through a flaw in a
neighbouring service), and it keeps PenguinSlicer where others can help. Leave Orca's
network as it is until Orca in a network of its own has been tried at Railway.

**What is not known.** Whether Railway isolates services of one environment from each other
in any way; whether Orca has a flaw that a crafted part can reach; and how the Railway
project's other services are guarded. Nothing closes it today; whether to close it, and
how, is the owner's to decide.

## Reviews

Two reviews read this design against the code and the records, and what each found is in
the text above.

- **The adversarial review of Sat 2026-12-05** ([its report](../orchestration/phase-3/spec-review.md)),
  22 findings, none blocking. It added: only the newest front server doing background work,
  with what both may write made harmless twice; each service's commit recorded at Railway
  and given to the deploy check; the slice service's health route; the setup command, not
  the deploy check, refusing a public domain on the slice service; who can write to the
  buckets; `deploy/` as the commands' project; which requests are tried again on a new
  connection; the draining times' figures; the cookie's prefix; the keys made only with the
  front service; and the terms.
- **The final review of phase 3, the evening of Sat 2026-12-05** (what was changed for it to the documents
  is in [its record](../orchestration/phase-3/records/review-fixes-docs.md)). It added: PenguinSlicer's own
  names for the Onshape app's settings and port 6238 for the calibration run; the owner's R2
  credentials tried by the setup command; the agents' own bucket for the R2 calibration run;
  failed sign-ins limited; the staging entries under
  [What the trials leave behind](#what-the-trials-leave-behind); and
  [What the private network lets through](#what-the-private-network-lets-through).

**Lenses.** New entities and identifiers: [their section](#new-entities-and-identifiers).
Security invariants: [their section](#security-invariants-this-design-touches). Steps for a
person: [What the owner does](#what-the-owner-does).
