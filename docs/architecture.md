# PenguinSlicer: the architecture

This document says how the wizard, the front server, the slice service and printer
delivery fit together when they are hosted: what runs where, where each piece of state
lives, what a restart does, who may reach what, and where the owner of the project reads what
happened. It is kept current. It gives no time estimates.

**Read after:** [the plan](plans/penguin-slicer-plan.md), whose terms it uses.

It covers what spans components. What one component must do is in that component's
guide, and this document gives a few sentences and a link wherever a guide holds the
full explanation:

| Component | Guide |
|---|---|
| The wizard, the code in the browser | [wizard/README.md](../wizard/README.md) |
| The front server | [front/README.md](../front/README.md) |
| The slice service | [slice/README.md](../slice/README.md) |
| Printer delivery: the relay and the connector | [delivery/README.md](../delivery/README.md) |

What of this design runs on one machine is built, in phase 2: the front server and the
slice service with a folder standing in for each bucket, the browser's storage, coming
back, the restarts of either server and the log gathered into the folder for the log
bucket. The printer's part (the relay inside the front server, the connector, pairing, the
syncs, the records of delivery jobs and the restarts around them) is built too, in phase
5, and run on one machine against a simulated printer only; nothing of it has met a real
printer. Hosting and signing in with Onshape are not built. Each guide says what
of its component is built, and [the plan](plans/penguin-slicer-plan.md) says which phase
builds the rest. The design
was approved by the owner on Thu 2026-11-26, Pacific time, as
[the hosted architecture design](specs/2026-11-25-hosted-architecture-design.md), which
stays as the record of that approval;
[the map of its decisions](orchestration/hosted-architecture/decision-map.md) says where
each decision made there now lives.

## Short answer

- **Two containers on Railway, behind Cloudflare,** at
  `https://penguinslicer.popcornpenguins.com/`. Railway is a hosting service that runs
  containers and bills by use. The **front server** serves the wizard's
  pages, signs users in and, from phase 5, runs the relay; it is the only thing the
  internet reaches. The **slice
  container** runs one slice service process, has no address on the internet and is called
  only by the front server (what else the private network lets through is under
  [Security](#security)).
- **The browser holds the user's parts and layout,** in its own storage, a plate for
  each tab, dropped after 12 hours unused. The slice container keeps a copy of each part
  for two hours after its last use, and the state bucket keeps each sliced file until
  two hours after its slice ended or two hours after its last print ended, whichever is
  later, so the same plate can be sent again after a print of any length.
- **What must last is in two object stores.** The state bucket holds each group's
  configuration, its printer connector records and its printer records, the sliced
  files, and a record of each delivery job. The log bucket holds log lines.
- **A deploy at any moment interrupts no user.** The project is deployed continuously,
  so a restart of either container is routine: connections drop briefly and come back
  by themselves, a slice that was cut off starts again, and a print goes on.
- **Every user signs in with Onshape,** in Onshape's panel and outside Onshape alike,
  and signing in is not something a user manages: inside the panel it is not felt as
  separate from being signed in to Onshape. A **group** is the users who share one
  configuration and its printers: an Onshape company or classroom. Every user of a group
  may edit its configuration. Every user also has a configuration of their own, **Only me**,
  which nobody else sees.
- **Development spends almost none of Onshape's yearly allowance of calls.** Work on one
  machine and the tests make no calls; the hosted service makes two at each sign-in and
  no others until phase 4.
- **A pairing code is used once.** After pairing, the state bucket holds a record linking
  a group to that connector, and one record for each printer added under it, and nothing
  read from the state bucket lets anyone start a print.
- **An idle connector and the relay exchange about one request a minute, and a send still
  reaches the connector at once,** because the relay holds its answer until it has a
  delivery job to hand over. During a print the connector syncs every ten seconds.
- **The log records every error, the figures needed to size the service, and who uses
  it.** Its lines go to Railway's log view and to the log bucket, one file each minute
  holding the lines of every component, which the owner's coding agents can read.
- **Sentry tells, the log bucket remembers.** The front server and the slice service send
  their errors, the lines of long work, slow requests, early warnings and failures a user
  could act on to one project at Sentry, which mails the owner about a new fault. The log
  bucket keeps every line.
- **Every secret can be replaced,** and a planned replacement interrupts nobody who
  uses PenguinSlicer within a week of it.

## Terms

These terms belong to this design; every other term is the plan's. **Group**, **front
server** and **wizard** are the plan's too, repeated here with what the hosted design adds.

| Term | Meaning |
|---|---|
| **group** | The users who share one configuration and its printers (the Onshape group of the specs). It is one Onshape company or classroom, named by Onshape's id for it. Each user is also a group of one, named by the user's Onshape id, whose configuration is **Only me**. |
| **current group** | The one group, of those a user belongs to, whose configuration a request acts for: that of the printer the user chose, or the one shown in the configuration area. |
| **front server** | The component, and the one process, that serves the wizard's pages, signs users in, passes parts and slice jobs to the slice service, keeps sliced files and configurations in the state bucket and, from phase 5, runs the relay. Hosted, it runs in a container of its own on Railway; in phase 2 it is a process on the one machine. |
| **wizard** | The code in the browser: the pages a user sees and what they keep in the browser's storage. It talks only to the front server. |
| **slice container** | The container on Railway that runs one slice service process and nothing else. |
| **state bucket** | The object store that holds everything that must outlast a restart of the front server: each group's configuration, its printer connector records and printer records, the sliced files, and a record of each delivery job. |
| **log bucket** | The object store that holds log lines and connector telemetry as files. |
| **printer connector record** | One small document per printer connector of a group in the state bucket: its id and name, who paired it and when, which of the relay's secret keys signed the token it is known to use (moved to the current key once it has used a token signed with it), the time of its last sync, written once when it goes offline and cleared at its next sync (built so, the recommendation of an item still open to the owner: [printer delivery's item](../delivery/README.md#clearing-the-recorded-time-of-silence)), its computer's system, and, until it has its token, a hash of the pairing code. |
| **printer record** | One small document per printer of a group in the state bucket: its id, name and printer connector, its model, the last four characters of its serial number, its list of nozzles, how its last print ended (the last ending) and the time of its last connection during an outage. It holds no whole serial number, IP address or access code. |
| **connector id** | A random id a connector makes for itself when it is first run or paired, and keeps. It names the connector in its token, in its printer connector record and in the relay's memory. |
| **progress stream** | The connection, of server-sent events, on which a page follows a slice job and, from phase 5, a delivery job. |
| **part store** | The slice service's folder of uploaded parts, each kept for two hours after it was last used. It is a cache: the browser's storage is the record of a user's parts. |
| **user key** | The signed-in user's Onshape id, which the front server passes to the slice service with every request to say whose part or slice job it is. The slice service compares user keys and never interprets them. |
| **development identity** | A fixed made-up user and group that the front server signs in when a setting tells it to, for work on one machine. |
| **send** | The request by which a user's page asks the relay to print a sliced file. It creates a delivery job. |
| **sync** | The request a connector posts to the relay, carrying the printer's status and its delivery job's progress; the answer tells the connector what to do. |
| **held wait** | The time, up to 55 seconds, for which the relay holds back its answer to an idle connector's sync, ending the moment a delivery job arrives for that connector. |

## The shape

```mermaid
flowchart TB
    br["wizard, in the browser"] --> cf["Cloudflare proxy"]
    dm["connector"] --> cf
    cf --> fr["front server"]
    fr -->|"private network"| sl["slice container"]
    fr --> sb[("state bucket")]
    fr --> lb[("log bucket")]
    on["Onshape"] <--> fr
    ag["coding agents"] -->|"read only"| lb
    dm --> pr["printer"]
    fr --> se["Sentry"]
    sl --> se
    ag --> se
```

One address serves everything: `https://penguinslicer.popcornpenguins.com/`, the one hosted
environment (the Railway project's `production`; there is no staging environment, and a
release goes straight to it, as [the hosting design](specs/2026-12-05-phase-3-hosting-design.md)
says). The landing page is at `/`, the wizard in a browser tab at `/app` and the user
documentation at `/docs`, under one bar of links; the page in Onshape's panel is at `/` with
`in=onshape`, the address registered with Onshape. All of
these, the address a connector is given for the relay and the redirect address of the
Onshape app are all on it. The domain's DNS is at Cloudflare, whose proxy hides the
host's address and turns away floods of requests; it holds no logic of PenguinSlicer's.
The browser and the connectors talk only to the front server, and the front server calls the
slice service over Railway's private network. So the slice service's HTTP interface is
not reachable from the internet, and the browser never makes a cross-origin request.

**Sentry is the one outside service both containers call.** The front server sends to it
for itself, the relay, the page and the connectors; the slice service sends for itself, and
Sentry is the slice service's first and only outside service. The page and the connector
never talk to Sentry. Each service holds the project's address, the DSN, which lets it send
and nothing more; the coding agents read Sentry and make its project with a token of their
own, which no service holds ([Reading what happened](#reading-what-happened)).

**Why two containers.** Orca reads files that strangers upload. The slice container holds
no credential for the buckets or for signing in (its one secret is the DSN, which only
sends to Sentry), so a flaw in Orca reaches no sign-in secret and no bucket. The split also
keeps Orca's memory spike, and a deploy of the slice container, from cutting off every
connector, and lets a change to the wizard be deployed without touching a running slice.
Railway bills by use, so two containers cost what one would. What the split adds is the
front server passing parts and slice jobs through, fetching each sliced file, and a route
from which it fetches the slice service's log lines.

**The wizard and the front server are two components** with a contract between them, as
between any two components here. The wizard is the code in the browser and reaches
nothing but the front server; the front server is everything behind that address.

**The buckets are at Cloudflare R2.** The design needs three things of its object store,
and R2 has them: a credential that only reads one bucket, deleting files after a set
number of days, and writing a file only if it has not changed. R2 is storage only, so
Cloudflare still runs no logic. The front server holds the one credential of PenguinSlicer's
that writes to the buckets; beyond it, the owner can, through Cloudflare's own console, and
so can the agents' Cloudflare token, which can change any bucket of the account
([Security](#security)).

**Size.** A container in the Railway project has 8 GB of memory and 8 processors, seen on
Sat 2026-12-05 (Railway's plan table says more; 8 GB is what was seen). Both containers
stay running: nothing is started on demand, so a slice never waits for a container to
start.

**Leaving Railway.** The design needs two things of its host besides running containers:
a private network between the two, and a view of recent log lines. On AWS that is one EC2
machine running both containers with the slice container's port closed to the outside.

**A new Orca version** is rolled out as a new image of the slice container, built with
the pinned version after the upstream check passes, and deployed like any other change.

### Limits on a slice, and how many at once

The slice service stops an Orca that passes the memory ceiling (6,000 MB of the slice
container's 8 GB, the figure to start from, accepted by the owner on Wed 2026-12-02 and
measured again in phase 3) or the time limit (240 seconds until measured on Railway), and
reports each in an error report whose sentences it writes itself and the wizard shows as
they are: each component writes the sentences of its own failures. It also ends a slice
whose sliced file would pass 50 MB, the most a sliced file may be. How many Orcas run at
once and how many slice jobs may wait are settings, starting at one and four, so that the
fifth slice job to arrive behind a running one is told the slicer is busy; memory
decides the first, since the slice container never runs more Orcas than fit with each
at the memory ceiling. Every user shares these places: nothing limits the slice jobs of
one user, so one user can hold every place, which is accepted, and capacity is added if
it proves too little. The figures, the reasoning and the measurements behind them are in
[the slice service's guide](../slice/README.md#how-well-it-must-do-it), and what is still
to be measured under its [Unmeasured](../slice/README.md#unmeasured).

### Progress streams

The browser follows a slice job and a delivery job as server-sent events, through the
front server. Railway closes a request after fifteen minutes, or after five without data,
and Cloudflare after 125 seconds without data. So every stream sends a comment line at
least every fifteen seconds while it has nothing to report, and the page reconnects when
a stream closes. A stream that connects late gets the latest progress report at once.
The page counts on the fifteen seconds: it treats a stream that has carried nothing for
45 seconds as failed, and one it cannot reopen within 20 seconds as failed too. Each
stream a page holds takes one of the front server's threads, so one user may hold only a
few at once; the figures are in
[the front server's guide](../front/README.md#how-many-users-at-once-and-what-happens-when-the-threads-run-out).

## Where each piece of state lives

Neither container keeps a database or a table of sessions. This section follows one
plate from its parts to its print and then says, in a few sentences each, how the parts,
the sliced file, a returning page and the configuration are kept, with a link to the
guide that explains each in full. Once sign-in, printers and the log have been described,
[All the state, in one table](#all-the-state-in-one-table) gathers every kind.

### One plate, from parts to print

1. **The user adds a part.** The page keeps the part in the browser's storage, in the
   plate of its tab, and uploads it. The slice service checks it and keeps it in the part
   store.
2. **The user lays out the plate and chooses settings.** This exists only in the
   browser's storage.
3. **The user goes to the Preview step.** The page sends the front server a plate
   configuration: the layout, the settings, and the hash and units of each part. It
   carries no files, because the parts are already in the part store. The slice job
   waits or runs in the slice container.
4. **The slice ends.** The front server fetches the sliced file from the slice container
   and stores it in the state bucket, and only then tells the page the slice job is
   finished.
5. **The page draws the preview** from the sliced file, which it fetches through the
   front server.
6. **The user presses Send** (from phase 5). The relay writes a record of the delivery
   job to the state bucket. The connector fetches the sliced file through the front server
   and hands it to the printer.

### Parts

A part is uploaded once, when the user adds it, in a request of at most 7.5 MB, and is
then referred to by the SHA-256 hash of its bytes. Its units, inches or millimetres,
travel beside it as a label: the browser never changes a part's bytes, and only the slice
service applies the scale. The slice service checks it on arrival, with its units, and
keeps it in the part store under the user key, the hash and the units for two hours after
its last use, so the same file under other units is another part; a
plate configuration names parts by hash and carries no files, so slicing again uploads
nothing. The part store is a cache: the browser's storage is the record of a user's
parts, and the page uploads again, unasked, any part the slice service no longer has.
The part store, its limits and its checks are in
[the slice service's guide](../slice/README.md#keep-each-part-once-the-part-store); what
the page keeps and when it uploads are in
[the wizard's guide](../wizard/README.md#what-the-browser-keeps-and-why-it-is-the-record).

### The sliced file

When a slice ends, the front server fetches the sliced file from the slice container and
stores it in the state bucket, whether or not a page is open. That copy is the one the
browser previews and downloads and the one the relay hands to the connector; the browser
never stores or uploads a sliced file, so a printer only ever receives a file the slice
service made. A sliced file is 0.08 to 14.1 MB on the plates measured so far
([What was measured](../slice/README.md#what-was-measured)). The 14.1 MB is from twelve
of the robot's largest block with supports, in a measuring run with the memory ceiling
raised to 3,000 MB: the built ceiling of 2,000 MB stops that plate, and the largest file of
a plate it lets through is 10.8 MB. A sliced file is at most 50 MB: the slice service ends a slice whose file would be larger, and the front server
refuses to store a larger one. So each fetch by a browser or a connector stays well inside
the 100 MB Cloudflare allows one request.

A sliced file is kept until two hours after its slice ended or two hours after its last
print ended, whichever is later, which the front server enforces. Its last print ended
when the latest delivery job that used it ended, and each delivery job's record names the
sliced file it used, so Send is enabled again for the same sliced plate after a print of
any length. R2's own rule for deleting old files counts in whole days and removes a file
typically within 24 hours after it falls due, so it cannot enforce two hours; a three-day
rule on the sliced files is set as well, to catch any file the front server failed to
delete. The rule counts from when a file was stored, and a send stores the sliced file
afresh, so the backstop runs from the last send and three days outlast the longest print
and the two hours after it. A file the front server failed to delete can rest at R2 for
up to about four days after it was last stored. A send whose sliced file has gone is
answered that the sliced file has expired and the plate must be sliced again. The front
server tells the page, with the sliced file's details, the moment at which it will refuse
the file as expired, so an open page can say so on time. How the front server follows
slice jobs, and the rules for keeping and deleting sliced files, are in the front
server's guide, under
[The front server follows every slice job itself](../front/README.md#the-front-server-follows-every-slice-job-itself)
and [How long a sliced file lives](../front/README.md#how-long-a-sliced-file-lives).

### Coming back

A slice job, once submitted, runs to its end whether or not anything is following it:
through a refresh, a dropped connection or a closed laptop lid. Nobody cancels a slice by
hand. A slice job ends without a result for only two reasons a page can meet: the same
plate's later slice replaced it, or the slice service was asked to stop. A user may have
several slice jobs under way, one for each tab's plate, since each tab works with a plate
of its own; within one plate, a changed plate's new slice replaces that plate's own
earlier unfinished one.

A page that has lost its state reads its plate and the id of the plate's slice job from
the browser's storage and asks the front server about that slice job; what it does with
each answer is in
[the wizard's guide](../wizard/README.md#coming-back-to-running-work). A refresh keeps
the work, since it is in the browser's storage. A newly opened tab shows the user's most
recently used plate, if it was used less than 12 hours ago and no other open tab holds
it, and otherwise an empty plate; a stored plate that has not been used for 12 hours is
dropped. A stored plate therefore outlives its sliced file: a returning page whose
sliced file has expired keeps its parts, layout and settings and offers to slice again.
The stored work is tied to the signed-in user, and when a different user signs in at the
same browser the previous user's stored work is cleared. Work does not follow a user to
another computer or browser. All of this is in
[What the browser keeps](../wizard/README.md#what-the-browser-keeps-and-why-it-is-the-record).

### The configuration

An Onshape group's configuration is stored as its **differences** from the **built-in
default**, PenguinSlicer's own configuration, which ships with the front server: one JSON
document in the state bucket for each Onshape group, holding the filaments, profiles and
printer types for download the Onshape group added, removed or changed, each by an id that
survives a rename, and the units of uploaded files; no secret. The front server merges the
differences over the built-in default at every read, so a change PenguinSlicer makes to the
built-in default reaches every Onshape group that did not change the same thing. A profile
names its **Layers** (Thin, Medium or Thick), and the slice service's table of layers turns
that word into a set of Orca print settings for each printer type and nozzle, so one profile
slices on every printer; its changes to the print settings and to the filament's settings
apply on top. A save is written on the condition that the differences have not changed
since they were read, so two users cannot silently overwrite each other, and each save is
kept in the Onshape group's history (the newest 100 entries). An Onshape group with no
differences gets the built-in default. The wizard is never given an unusable configuration:
when an Onshape group's saved differences break a rule, the front server serves the built-in
default in their place, leaves them untouched and writes an error to the log.

The configuration of before (one whole document an Onshape group saved, with every filament
and profile written out) is converted to differences once, at its first read, and written
under its own key only if none is there; the document of before is never written again, so
a release of before still reads it and a wrong conversion can be corrected by converting
again. The table of settings for advanced settings, the profile catalog's entries and the
table of layers come from the slice service, which alone knows the Orca version it runs,
and the front server passes them on; the conversion asks the slice service too, and writes
nothing while it cannot be reached. Reading and saving are in
[the front server's guide](../front/README.md#the-configuration); what it must hold is in
[its contract](../contracts/configuration.md#format-2-an-onshape-groups-differences). Stage
1 of [the plan before other Onshape groups](plans/2026-12-17-before-other-groups-plan.md)
built this under the screens on Thu 2026-12-17: no page saves yet, and the page still
slices for the H2S's 0.6 mm High Flow nozzle.

## Sign-in

Every user signs in with Onshape's OAuth, the same way in Onshape's panel and outside
Onshape, and PenguinSlicer keeps no accounts and no passwords. Signing in is open to
anyone with an Onshape account. A sign-in sets one encrypted cookie in the browser,
which holds the user's identity, groups and Onshape tokens; nothing about a browser's session is
kept on the front server, so a restart signs nobody out, and the front server accepts a
current group only if the cookie lists it. Claude signs in apart from that, as nobody, and a connection code
ties its sign-in to a user. A user who connects Claude has a **Claude record** in the
state bucket ([Claude](#claude)); it holds no Onshape token.

Signing in is not something a user manages.

- **When the sign-in is missing or has run out,** the front server answers the page that
  it is not signed in, and the page makes the trip to Onshape by itself at a quiet
  moment and returns to the same step. A user signed in to Onshape sees nothing. A
  message with a button to sign in appears only when that trip fails.
- **Outside Onshape** a sign-in lasts thirty days from its last use, extended by each
  use, and the page has a sign-out link, which removes the cookie.
- **Inside Onshape's panel** the sign-in is not felt as separate from Onshape's: it lasts
  as long as the user is signed in to Onshape, and there is no sign-out link. The means
  is PenguinCAM's, known to work: a cookie of the kind a browser sends to a page
  embedded in another site, and, the first time in a browser, a Connect button that
  opens a small window in which the trip is made and which closes itself. A trip the
  user never sees is what phase 4 tries for, not what the design relies on.
- **A different person signed in to Onshape** at the same browser is followed: the
  sign-in is made again for that person, and the previous user's stored work is
  cleared.
- **The front server reads a user's groups itself,** at every sign-in, and they are read
  again after 30 days; there is nothing for a user to press. The configuration in use is that
  of the printer the user chose, inside Onshape and outside it alike, whichever document is
  open.

From phase 3 the Onshape app asks permission to read who the user is, their companies
and classrooms, and their documents, and never to write. Calls to Onshape count against
a yearly allowance until the app is public, so work on one machine (where the development
identity stands in for Onshape) and the tests make none, the hosted service makes two at
each sign-in and one when a user's groups are read again, and each is logged and counted.

The whole of this, with the allowance, the routes that need no sign-in and the protection
against requests from other sites, is in
[the front server's guide](../front/README.md#signing-in), and what a user sees is in
[the wizard's guide](../wizard/README.md#signing-in). Chrome is the supported browser and
Edge is tested; Safari, Firefox and Brave are expected to work from their documentation
([Browsers other than Chrome](../wizard/README.md#browsers-other-than-chrome)).

## Claude

A user who has been let in can have Claude print for them
([the design](specs/2027-01-01-claude-prints-design.md)). Claude calls the front server at an address of its own, with tokens that are good there
and nowhere else, and the front server runs each tool call in the **plate engine**: one Node program beside
it in the same container, which runs the wizard's own code with no browser.

```mermaid
flowchart TB
    cl["Claude"] -->|"tool call, token"| fr["front server"]
    fr <-->|"tool call, and its requests"| pe["plate engine"]
    fr --> sl["slice container"]
    fr --> sb[("state bucket")]
    dm["connector"] --> fr
```

- **The plate engine has no network and keeps nothing.** It hands each request of the wizard's code to the
  front server, which answers it as it answers the page's, for the user whose tool call it is. If the program
  ends, the front server starts it again, and the calls it held answer that nothing changed.
- **A Claude plate is in the state bucket,** since there is no browser to hold it. Either of two front
  servers can therefore answer any call, and a file can arrive at one and its tool call at the other.
- **A sign-in of Claude's reaches nobody until a connection code is used.** The user shows the code on the
  Claude screen and tells it to Claude, whose tool `connect_to_penguinslicer` the front server answers itself.
  A Claude that is connected stays its user's until that user ends the connection.
- **Claude changes no configuration.** What a request made for Claude may ask is a list by route and method:
  what reads, and what slicing and printing need.
- **Nothing in the state bucket starts a print.** A start happens only inside a tool call, and the bucket holds
  no token and no code in a form that can be used.
- **A Claude connection reaches what its user reaches in the wizard.** The Claude record holds the
  configurations the user had when Onshape was last asked. After 30 days every tool answers that the user
  should open PenguinSlicer once.

## Printers

An Onshape group has up to 20 printer connectors, each serving up to 10 printers on its own
network, all set up from the Printers section of the configuration area
([several printers](specs/2026-12-15-several-printers-design.md), built Thu 2026-12-17, not
yet shipped). Any signed-in user of the Onshape group pairs a printer connector by typing
the code it shows, once, from any computer, with a name for it; the relay writes a printer
connector record to the state bucket and gives the printer connector its token, after which
the code is dead and a printer connector switched off for any length of time reconnects with
no pairing again. A printer is then added under its printer connector with a name, its
serial number, its IP address and its access code: the relay holds the three values in
memory only until the printer connector collects them, checks them against the printer and
writes them into its own settings file, and the relay writes a printer record holding the
serial number's last four characters, the model and the list of nozzles, never the serial
number, the IP address or the access code. A printer's screen asks the printer connector for
the three values each time it opens; they pass through the relay's memory to the page and
are kept nowhere on the server. Any user may rename or remove a printer or a printer
connector at any time; a removal ends the printer's delivery jobs, and a print going at the
printer goes on printing. A sliced file is sent to one named printer, and the relay refuses a
send to a model PenguinSlicer does not send to, a sliced file for another printer type, or a
nozzle other than the one fitted
([sending to other Bambu Lab models](specs/2026-12-15-other-bambu-models-design.md)).

A Prusa is added the same way, with its model chosen by the user and the username and password of its PrusaLink page in place of
the serial number and the access code, under a printer connector that says it can serve one
([Prusa printers](specs/2026-12-29-prusa-printers-design.md), built Tue 2026-12-29). Its sliced file is
stored like any other; the printer connector takes the G-code out of it.

A print whose printer connector has gone silent can be given up ("stop following")
by any user of the group; otherwise the stale print holds the printer until the connector
reports again or the relay gives the print up after a day without word. Any user of the
group may also cancel a send before the print starts, or stop a print once its start is
allowed. The connector opens no port, so everything passes through the sync, and while the
printer is idle the relay holds its answer for up to 55 seconds (the held wait), so an
idle connector costs about one request a minute and a send still reaches it at once. During
a print the connector syncs every 10 seconds; the printer-status icon shows Not connected after 2
minutes without a sync, and a running delivery job's report is stale after 40 seconds.
When a connector goes offline the relay notes the time of its last sync in its record, one
write at that moment, so the wizard can say how long a printer has been
silent even after a restart of the front server. A connector that went silent just before
a restart has no time noted; after the restart, a paired connector not heard from within two
minutes, for which the record holds no offline time, is shown as silent for at least the
time since the front server started. The relay clears the noted time at the connector's
next sync, and tries a clearing the bucket refused again at each following sync; that is
the recommendation of an item still open to the owner
([Clearing the recorded time of silence](../delivery/README.md#clearing-the-recorded-time-of-silence)).

The connector is one program for each of Mac, Windows and Linux
([its own page](../delivery/connector-rust/README.md)), and it comes from the front server: a person
downloads it from PenguinSlicer's address, and at each start it asks that same address for a
newer one and runs as it is when it cannot get it. Every answer to a running connector names the program
served, and the connector takes a newer one and starts again by itself once it has nothing to do. So a deploy of the
front server brings every running connector up to date, with no one at its computer. The server sends
the connector data, never behaviour: which files of ended prints to remove, which filament
source a print starts from, what the plate needs, and when to stop a print; the connector
checks each against its own rules (a file only of its own naming and only while the printer
is free; a source only of the forms the start command can name). What the printer reports
(its stages, faults, nozzle and filament sources) is read in the relay, from tables a
reading of the log corrects, never in the connector.

When the connector cannot connect to the printer, it looks at the network and tells the
relay what it saw (the case, when the printer was last connected), and the printer details
say what to do; the time of the last connection is kept in the printer record, so it
outlasts a restart of either half. The connector looks for a printer whose IP address changed
on its own computer's network, by the serial number in the printer's certificate, and
follows it. Any user of the Onshape group may enter a new access code or IP address on the
printer's screen in the Printers section: the relay holds it in memory only, for up to 10 minutes, until the connector's next
sync collects it, and the page's tab keeps it too and sends it again after a deploy
([A printer that cannot be connected to](../delivery/README.md#a-printer-that-cannot-be-connected-to-the-relays-half)).

**One reading for every model, and never a signed command.** The printer connector reads
every Bambu Lab model's report the same way, merging a model's reports of changes onto its
last whole one, and the relay reads each model through one family table, every cell marked
seen or believed (only the H2S's are seen). PenguinSlicer never signs a command with Bambu
Lab's keys and never uses Bambu Lab's own software or cloud to reach a printer: it needs the
printer's LAN Only Mode and Developer Mode, and a printer that takes only signed commands is
warned of and cannot print from PenguinSlicer
(the documentation page [Printer models and nozzles](user/pages/printer-models.md)).

Pairing, adding and removing, sending, the syncs and every limit are in printer delivery's guide:
[Pairing](../delivery/README.md#pairing),
[How the relay tells a connector to print](../delivery/README.md#how-the-relay-tells-a-connector-to-print),
[The life of a delivery job](../delivery/README.md#the-life-of-a-delivery-job),
[Stop following](../delivery/README.md#stop-following),
[How long a printer has been silent](../delivery/README.md#how-long-a-printer-has-been-silent)
and [How well it must do it](../delivery/README.md#how-well-it-must-do-it).

## Reading what happened

The owner runs this service alone and cannot look at a user's screen or at the
connector's computer. The log has to answer three questions without either:
what went wrong, whether the service is the right size, and who is using it.

### What is written

**Everything that goes wrong.**

- Every error a user is shown, with its code (such as `slice.out_of_memory`), the user
  key and name, the group and the job it belongs to. Errors can then be counted by kind.
- Every exception, with its stack trace, including one that no user saw because the
  request was tried again.
- Every refusal: no room for a slice job to wait, a limit on the rate of requests, a failed sign-in, a
  wrong pairing code, a request for something that belongs to another user.
- Every start of a container, with the version that started.
- Every saved configuration found invalid, with the group and what is wrong.
- A connector's errors, which arrive as connector telemetry, in a request of the connector's own
  beside its sync ([its design](../delivery/README.md#connector-telemetry)).
- Every failure in the browser, which the page reports to the front server: what
  failed, on which step, the page's version, the browser's name and version, whether 3D
  is drawn in software, and the hash of the part concerned. Never a part's bytes or
  geometry and never the contents of the browser's storage, and at most a few reports a
  minute from one page.

**How well the drawing goes on users' machines.** For each use of the Layout view and of
the Preview step the page reports one summary, never frame by frame: frames a second,
the time to the first layer drawn, the longest stretch the browser's main thread was
held, how much was drawn, and what the machine is (browser, operating system, whether
drawing is by a graphics card or in software, processors, memory, the panel's width,
and whether the wizard is inside Onshape's panel). The front server writes it to the
log. The fields are listed in
[the wizard's guide](../wizard/README.md#what-the-wizard-reports-about-itself).

**What happened to each job.** Every component writes one line for every transition of
a job, and the front server writes one for every call it makes to Onshape. The line that
ends a job carries the figures needed to size the service.

| Job | Figures on the line that ends it |
|---|---|
| A slice job | The number of parts, and the bytes and measurements (triangles, dimensions, volume) of each, the number of instances, how long it waited, how long Orca ran, Orca's peak memory beside the memory ceiling and beside the slice service's estimate, and the bytes of the sliced file |
| A delivery job | How long the file took to reach the printer, how long the print ran, and how it ended |

A slice that passes 80 percent of the memory ceiling or of the time limit also writes a
line marked as a warning, so that near misses can be found without reading every slice.

**How full each container is.** Once a minute each container writes one line: the
memory it holds, the slices running and waiting, and, for the front server, the
connections held open and the threads in use. A job's own line cannot show how close a
container came to its limit; these lines can.

**Who is using it.** Each sign-in writes a line with the user key, the user's name and
their groups, and every line about a slice or a send carries the user key and the
current group.

### Where it goes

- **Railway's log view** shows each container's lines as they are written and keeps them
  seven days.
- **The log bucket** keeps them ninety days, long enough to look into a problem that is
  reported weeks after it happened, after which R2 deletes them. The front server is the
  only thing that writes to it, so it gathers for every component: its own lines, the
  relay's and the connectors' telemetry, the page's reports, and the slice service's, which
  it fetches every 5 seconds from a route on the private network (the slice container has
  no credential to write them itself).
- **One file each minute holds the lines of all components.** A file is written once
  and never rewritten, because the store has no way to add to a file. The files sit in
  folders by year, then month, then day, so that no folder holds more than about 1,440
  files; their names use UTC. In phase 2 the same files are written into a folder that
  stands in for the log bucket; the front server itself keeps that folder to ninety days
  and to a size, 5 GB, removing the oldest files first.
- **The record is kept in full for the Onshape groups a setting names, and reduced for every other.**
  The setting names FRC Team 6238's. A reduced line holds ids, figures and codes, and no name of a
  person, an Onshape group, a part, a printer or a profile, no whole serial number and no address; a
  line of no known Onshape group is reduced. The front server does it at the one place every line
  passes before the log bucket, Railway's log view and Sentry, and the slice service, told by the
  front server with each request, at its own
  ([the front server's guide](../front/README.md#where-it-goes-and-who-reads-it)). What follows
  describes the record kept in full.
- **The printer's own messages** are among the lines: a paired connector passes on every
  message its printer sends, whole, and each is one line, kept in the files and not shown
  in Railway's log view, since they are many and large. They are what a real printer's
  behaviour is read from afterwards
  ([printer delivery's guide](../delivery/README.md#connector-telemetry)). One connector
  may have a gigabyte of them kept in a day.
- **Sentry** gets a chosen part of the lines, each first written to the log as above, so
  the log bucket still has it. Two services send, to one Sentry project,
  `penguinslicer`, in the Sentry organisation the statbotics mirror also uses: the front
  server for itself, the relay, the page and the connectors' telemetry; the slice service for
  itself. The front server gathers the slice service's lines into the log bucket and passes
  none of them on, so nothing is reported twice. The deploy command an agent runs is a third
  sender, for its own deploy. What goes ([the design](specs/2026-12-15-sentry-design.md)):
  - **A Sentry error**, which can mail the owner: a failure of the service's kind, an
    unexpected failure anywhere in PenguinSlicer's code, a failure in background work (the
    log bucket refusing files, a record that cannot be written, the slice service not
    answering), background work the failure check finds late or failing, a broken sign-in,
    a hosted start in the reduced form, a front server back after a crash, a slice service
    process back after one (only where its work folder survived the restart, which at
    Railway is believed not to happen), and a slice job lost with its slice service process.
  - **A Sentry log line**, never mailed: each failure a signed-in user could act on, with its
    code; the start, progress (every 5 seconds) and finish lines of each slice job, with
    Orca's reason on a failure, and the same lines, shorter, for delivery jobs, sweeps and
    deploys; the front server's line when it accepts a slice job, with the group, the user
    and the profile's name; slow requests and a summary of each type of request every five
    minutes; early warnings, each once while it stands.
  - **Nothing** for a client that is not signed in (but a broken sign-in or an unexpected
    failure), for the page's notes and drawing summaries, for a page's story in Onshape's
    panel, or for the printer's own messages.

  A repeating fault is sent once; while it goes on, at most one log line a minute counts
  its repeats. It is heard again after seven quiet days, after a new release, or once a
  week while it stands. Each sender keeps its own record of the faults it sent and its own
  share of errors a day (the front server 20, each slice service process 10), so one loop
  cannot spend the 5,000 errors a month the organisation shares with the mirror. Every
  error carries an incident id that is also on its line in the log bucket, so a mail leads
  to the whole line in one step. A send that Sentry refuses, drops or never answers changes
  no answer and holds no work; a hosted service with no DSN does not start, so a deploy
  lacking it fails its check while the running version keeps serving. Nothing has yet been
  sent to the real Sentry: what Sentry does with what it receives is believed until the
  calibration run ([the plan's section](plans/2026-12-16-sentry-plan.md#the-calibration-run)).

Each file is newline-separated JSON: one JSON object on each line, one line for each log
line, so a file is read a line at a time with ordinary tools. Every line carries the
time, the component that wrote it, and whichever of these it concerns: the group, the user key, the
slice job, the delivery job and the connector. A user's name is written at sign-in and on
an error, and found for any other line by its user key. The slice service knows only the user key,
so the front server adds the group to the slice service's lines as it gathers them.

### Reading it

One command, kept in the repository and built in phase 3, reads the log bucket. Picking
out one component's lines is its job, not the store's, and it shows every time in
Pacific time. It pulls everything about one component, one group, one user, one connector
or one job, and lines by their incident id or error code, and it reports: the
users and groups active each day, slices and prints for each group, the busiest hours,
whether slicing queued, the sends to a printer, a page's story in Onshape's panel, and the
year's calls to Onshape. Errors are not counted there: Sentry holds them.

**Sentry is read with commands in the repository** ([the deploy command's README](../deploy/README.md#sentry)),
with the agents' Sentry token: the faults repeating, the recent issues, the log lines, the
runs of long work, the requests, the failures users could act on and the month's use, each
in Pacific time. The agent who deploys a fix marks its issue resolved, since Sentry mails
again only for an issue marked resolved (believed); the regular look for errors reads these
commands, lists first any open issue with an error after the last deploy, and resolves the
issues whose fix has shipped. When Sentry holds nothing for a span, error lines are read raw
from the log bucket. The front server's report of its joints carries the failure check's
verdict, `failing`, which the check after each deploy prints.

The owner's coding agents read the log bucket with R2 keys derived from the Cloudflare token
they already hold (the owner's decision of Sat 2026-12-05: no credential of its own for the
log). That token can also write to and empty every R2 bucket of the account and edit the
zone's DNS, so an agent reading the log holds all of that; the owner accepted the cost. The
check after each deploy reads no bucket: it asks the front server's report of its own
joints, which needs no sign-in.

No log line holds a secret, a token, a pairing code or a part's geometry. The lines of an Onshape
group whose record is kept in full do hold users' names and part names, and a printer's messages hold its serial number and the
names of the files it prints, so the log bucket is private. Sentry is a second place, at an
outside service, that holds, for those Onshape groups, users' names and keys, document names, group ids, the names a
group gives its printers, connectors and profiles, the last four characters of serial
numbers, and the free text of errors; what never goes there is under
[Security](#security).

## All the state, in one table

Every kind of state the two containers, the buckets, Sentry and the browser keep, where it
lives, and what a restart of the container holding it does. What the connector keeps on its
own computer is described under
[What the connector keeps on its computer](../delivery/README.md#what-the-connector-keeps-on-its-computer).

| State | Lives in | How long | A restart of that container |
|---|---|---|---|
| A plate for each tab: its parts with their units and hashes, its layout, its chosen settings, the step, the id of its slice job and when it was submitted, and the user and group it belongs to | The browser's storage | Until no tab has used it for 12 hours, its tab's user removes all parts, or a different user signs in at the browser; an expired sliced file does not drop it | Not affected |
| How STL files are read | The browser's storage | Until the user changes it | Not affected |
| The printer a user last sent to | The state bucket, one small record per user | Until the user sends to another | Kept |
| Who is signed in, their groups, their Onshape tokens | An encrypted cookie in the browser | Thirty days from its last use, each use extending it, or until the user signs out | Not affected |
| Uploaded parts | The part store, in the slice container | Two hours after last use | Gone; the page uploads them again, unasked |
| Slice jobs | The slice service process's memory | Until two hours after the slice ends | Gone; the page submits a waiting or running plate again, unasked, and a finished one is known by its sliced file |
| A sliced file not yet collected | The slice container's disk | The moments until the front server has stored it | Gone; that slice runs again |
| Sliced files, at most 50 MB each, with their summaries | The state bucket | Until two hours after the slice ended or two hours after its last print ended, whichever is later; at most about four days after it was last stored, by R2's three-day backstop rule | Kept |
| Configuration | The state bucket: one document of differences per Onshape group, the document of before kept untouched beside it | Until saved again; an unusable one is left untouched and the built-in default is served in its place | Kept |
| Configuration history | The state bucket, one entry per save, printer change or change of PenguinSlicer's, per Onshape group | The newest 100 entries | Kept |
| Printer connector record (its name, who paired it and when, its pairing, the key of its token), with the time of its last sync, noted when it goes offline | The state bucket, one per printer connector of an Onshape group, at most 20 | Until removed, then kept `ended` for 24 hours; the time is written once each time the connector goes offline and cleared at the connector's next sync, a clearing the bucket refused being tried again at each following sync (built so, the recommendation of an item still open to the owner: [Clearing the recorded time of silence](../delivery/README.md#clearing-the-recorded-time-of-silence)) | Kept |
| The owner's signature of a version of the printer connector | The state bucket, one small file per version signed, and from the next deploy the connector bucket beside that version | Kept | Kept |
| Delivery jobs, each naming the sliced file it used | The state bucket, one record each | Until a day after the delivery job ends | Kept |
| Printer status and the progress of a print | The relay's memory | Until the next sync replaces them | Gone; the connector's next sync brings them back, within seconds |
| A printer: its name, its printer connector, its model, the last four characters of its serial number, its list of nozzles, and the time of its last connection during an outage | The printer record, in the state bucket, at most 10 for a printer connector | The time until the printer is connected again; the rest until removed, then kept `ended` for 24 hours | Kept |
| How the printer's last print ended (the last ending), and the time it was read | The printer record, in the state bucket | Until the next print ends, or removed | Kept |
| A printer's whole serial number, IP address and access code, or a Prusa's username and password | The printer connector's settings file on its own computer; on the server only in the relay's memory while an addition, a change or a printer's screen passes them on | Until the printer is removed | Gone from memory; the settings file is not on the server |
| The last moment the relay heard a print still going, and how long a health report has stood on an idle printer (a printer notice) | The relay's memory | Until the print ends; until the report goes or a print starts | Gone; an ending read after the restart has a bound for its time, never news, and a notice's 30 seconds count again |
| Which endings a user has seen | The browser's storage, per browser | The news window, 12 hours | Kept: nothing of it is on a server |
| A connection change (a new access code or IP address entered on the page) | The relay's memory, and the memory of the tab that entered it | Until the connector collects it, 10 minutes at most; its result an hour more, without the value | Gone; the tab sends it again, unasked, within its 10 minutes |
| Pairing codes that connectors are offering | The relay's memory | Fifteen minutes at most, while the connector keeps offering | Gone; back within half a minute, as each connector offers again |
| Log lines of every component, connector telemetry and the page's reports, one file each minute | The log bucket | Ninety days | Kept, except the last minute of lines before a crash of the front server, and the slice service's last 5 seconds of lines before a crash of the slice container ([The slice service's lines at a deploy](#the-slice-services-lines-at-a-deploy)), which stay only in Railway's log view (seven days) |
| The front server's record of faults sent to Sentry (each fault's first and last moment, when its error was last sent, whether a limit held it, and the day's count of errors) | The state bucket, `sentry/sent.json` | Each fault until seven quiet days, but the faults sent once only (a printer model not yet seen), which stay | Kept; written by background work at most once a minute, so a crash loses at most the last minute of changes. If it cannot be read at start, the front server sends at most 5 errors until it can |
| The slice service's record of faults sent to Sentry, of the same form | The slice container's work folder, `sentry/sent.json` | As the front server's | Kept where the work folder survives; at Railway a new container is believed to start with an empty work folder, so the record starts empty and a standing fault sends one more error |
| The slice service process's record of running: when it started, the slice jobs it holds, and whether it stopped cleanly | The slice container's work folder, `sentry/running.json` | Rewritten at each start, at each slice job's start and end, and at a clean stop | Read by the next process: found unmarked, it reports the restart without a stop, naming the slice jobs held. Where the work folder does not survive, nothing is found and nothing is reported |
| The mark that a lost slice job was reported | The state bucket, `sliced/sentry/lost/<job>.json`, written only if absent | Three days, by the rule that deletes old files under `sliced/` | Kept, so one front server reports a lost slice job once, across restarts and two front servers alive at a deploy |
| Claude record: a user's Claude connections, name, time zone, configurations and when those were read | The state bucket, one per user | Until the last Claude connection on the user's list is gone; one that ended by itself stays seven days | Kept |
| A connection code, as a hash | The state bucket | 15 minutes, and one use | Kept |
| A Claude plate and its parts | The state bucket | 7 days after its last use; the 20 a user used last | Kept |
| A file Claude sent, and its upload address, as a hash | The state bucket | An hour | Kept |
| A following of a print for Claude, with its answer | The state bucket | Eight days | Kept |
| A tool call that is running | The front server's and the plate engine's memory | 50 seconds at most | Gone. Claude calls again; a slice and a print go on without it |
| Errors and log lines sent to Sentry | Sentry's project `penguinslicer` | Sentry's own retention, believed 30 days | Not affected: a send waiting in a service's memory at a crash is lost from Sentry, and the log bucket has its line |

## Restarts and deploys

The project is deployed continuously: a change goes out when it is ready, at any time of
day, while people are using the service. So a restart of a container is routine, and the
design's rule is that **a deploy at any moment interrupts no user.** A user may see a
pause while the container comes back and its clients reconnect, and after 20 seconds a
message that the server is being slow. No work of a user's is lost and a print goes on. Two things can take longer than the pause itself: a slice that
was cut off runs again from its start, and a pairing code typed just after a restart has
to be typed again.

### What a restart does

**The slice container restarts.**

| What was happening | What the user sees |
|---|---|
| A slice was waiting or running | Progress starts again. A page that is open uploads its parts again from the browser's storage and submits the same plate, unasked. A page that is closed does so when it is next opened, if that is within two hours of submitting; later it opens with the plate as it was and the expired message, with Slice again ([the wizard's guide](../wizard/README.md#coming-back-to-running-work)). A slice still waiting when the slice service is asked to stop is ended early, with the reason that the slice service was asked to stop, and its page submits it again by itself. The order the slices were first accepted in is not kept: each page submits again on its own when it learns its slice is gone, and the new slice service takes them in the order they arrive, so a slice that was running may then wait behind one that was waiting |
| A user submits a plate while the slice service is stopping | The slice is shown as waiting, with words saying the slicer is restarting; the page submits again by itself until the new slice service accepts, for up to 300 seconds, and then shows ordinary progress ([What a user sees while the slice service stops](../slice/README.md#what-a-user-sees-while-the-slice-service-stops)) |
| A slice had finished | Nothing. The sliced file is in the state bucket |
| A print was being sent or was printing | Nothing. Printer delivery does not pass through the slice container |

**The front server restarts.**

| What was happening | What the user sees |
|---|---|
| Any page was open | Its requests pause and its progress stream reconnects. Nobody is signed out, because the hosted service's cookie key is a setting of the front server and not something in its memory (on one machine, with the development identity on and no key given, the key is made at start, and the development user is signed in again at once) |
| A slice was running | It keeps running in the slice container. The page shows its progress again once reconnected, and the front server, having asked the slice service for its slice jobs at start, stores the sliced file when the slice ends |
| A delivery job was waiting for its connector | The connector's next sync is accepted, since its token still verifies, and receives the delivery job from its record in the state bucket. It fetches the sliced file through the front server, which reads it from the state bucket |
| A print was running | It goes on. Until the connector's next sync brings the printer's status and progress back, which is within ten seconds, plus the connector's short random wait, of the front server answering again, the printer's status is not known: the printer-status icon shows a grey dot and "…", the Send step says it is waiting to hear from the printer, and a print card that has shown Heating or Printing stays at that stage with no figure until the printer's own word comes back, never going back to Starting ([the wizard's guide](../wizard/README.md#after-send), [the printer-status icon](../wizard/README.md#the-printer-status-icon)) |
| A connector had gone silent just before the restart | Its offline time was never noted. Two minutes after the restart its printer shows Offline, silent for at least the time since the front server started |
| A pairing code had just been typed in | The printer connector record is already in the state bucket, and the connector gets its token when it next offers its code, which the relay checks against the record |
| A user types a pairing code in the half minute after the restart | They are told, as for any wrong code, that no connector is showing that code and to try again in a moment |

The records of delivery jobs are in the state bucket, not the relay's memory, because a
connector that is told the relay no longer knows its delivery job treats the job as finished
and drops it. Before a connector sends the printer the command to start, it asks the relay,
which allows it once for each delivery job. The record holds whether that was allowed,
which is what keeps a print from being started twice.

Beyond what the two tables show, a crash of either container loses a slice whose sliced
file the front server had not yet stored, which runs again, and log lines from the log
bucket, which stay only in Railway's log view: up to the last minute of every component's
at a crash of the front server, and up to the last 5 seconds of the slice service's at a
crash of the slice container. A deploy of the front server loses no log line: a stopping
front server writes what it has gathered, and its replacement gathers the slice service's
lines from where the last one stopped. At a deploy of the slice container the old process's
last lines, that it is stopping and has stopped, stay in Railway's log view
([The slice service's lines at a deploy](#the-slice-services-lines-at-a-deploy)).

### What makes a deploy cheap

A crash gets the treatment above. A deploy is planned, so it can do better.

- **Only the container that changed is deployed.** Each of the two is built from its own
  folders of the repository, so a change to the wizard does not restart the slice
  container, nor the reverse.
- **The new container starts before the old one stops.** Railway starts the new container
  while the old one serves, moves the service's name and traffic to it once it answers its
  health check, and only then tells the old one to stop, killing it at the end of the
  service's draining time (seen Sat 2026-12-05). A new container that cannot start never
  takes over. So for the draining time two containers of one service are alive
  ([the hosting design](specs/2026-12-05-phase-3-hosting-design.md#what-a-deploy-does)).
- **The front server asked to stop finishes what it is doing.** It finishes the uploads and
  downloads in progress, and closes its progress streams and answers its held syncs, so
  that pages and connectors reconnect to its replacement, within its own bound of 30
  seconds and a draining time of 45. Only the newest front server does background work, so
  the old one and the new one never both follow, gather or sweep.
- **The slice container asked to stop is given 30 seconds.** Nothing reaches the old slice
  service process once the name has moved, so it waits for nothing: a slice it is running
  is ended at its own bound of 20 seconds and runs again in the new container, submitted by
  its page. A slice still waiting when the slice
  container stops is ended early, with the reason that the slice service was asked to
  stop, and is submitted again by its page. A plate submitted while the slice service
  stops is answered with the slice service's own answer, never "busy". The front server
  holds nothing back for later and passes that answer on; the wizard shows the slice as
  waiting, says the slicer is restarting, and submits again by itself for up to 300
  seconds
  ([What a user sees while the slice service stops](../slice/README.md#what-a-user-sees-while-the-slice-service-stops)).
- **Every client retries.** The connector waits and tries again when the relay does not
  answer. The page does the same for every request it makes, so a request that falls in
  the gap is ridden out by retrying. It retries quietly at first, so a user sees nothing
  if the gap is under 20 seconds. After 20 seconds of failed retries it shows a message
  that the server is being slow and the browser is retrying, with a countdown to the next
  attempt on the panel's line, the waits between attempts growing by 1.414 from about a
  second to a minute; while the wait is longer than 15 seconds the line offers "Try now",
  which makes the attempt at once, and "Stop", which ends the retries. It keeps retrying for up to 300 seconds in
  all, then stops, says the server could not be reached and offers to try again. Nothing
  of the user's work is dropped
  ([the wizard's guide](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached)).

### The slice service's lines at a deploy

Every line the slice service's new process writes reaches the log bucket, and a crash of the
slice container loses at most the last 5 seconds of its lines. The old process's last lines
at a deploy (that it is stopping, that it stopped, and a slice it ended at its bound) are
gathered only while the front server still holds a connection to it, and otherwise stay in
Railway's log view, which keeps seven days.

- **The front server gathers every 5 seconds.** It asks the slice service for its new lines
  when it starts and then every 5 seconds, over the private network: 17,280 requests a day,
  each answer a few hundred bytes when nothing is new. It asks again at once when an answer
  says more lines remain, or says the slice service is stopping and carries lines.
- **Hosted, the slice service waits for nothing at a stop.** Railway moves the slice
  service's name to the new process before the old one is told to stop, so nothing can count
  on reaching the old one. Asked to stop, it refuses new plates with its stopping answer,
  ends a running slice at its own bound of 20 seconds, writes its last lines and exits,
  inside the service's draining time of 30 seconds. On one machine, with no bound set, it
  finishes the slice it is running, waits until the front server has collected every sliced
  file, and goes on answering until the front server has received its last line, for at most
  10 seconds
  ([the slice service's HTTP interface](../contracts/slice-http-interface.md#gathered-before-it-exits)).
- **At a crash** of the slice container, the lines written since the last gathering, at
  most 5 seconds of them, stay only in Railway's log view, for seven days. A crash of the
  front server loses up to a minute of every component's lines, since it writes its file
  to the log bucket once a minute.

A new slice service process numbers its lines afresh and marks them as its own; the front
server follows one process at a time by that mark and starts from the first line of a
process it has not met. The deploy check shows, after each deploy, that the new processes'
lines reach the log bucket: it looks there for a line of the slice service at the commit it
should be running.

### Old and new versions together

A deploy replaces a container and nothing else, so for a while the new front server
meets things made for the old one. Every change must keep three kinds of thing working;
of the rules here it is the one most easily broken by accident.

- **A page loaded before the deploy** keeps working against the new front server. Every
  answer carries the front server's version, and a page that sees a newer version
  reloads itself, which loses nothing because its state is in the browser's storage. The
  page never refreshes under a person who is looking at it or touching it: it reloads
  only when the user moves between steps of the wizard, or once at least 120 seconds
  have passed since the user last interacted with it, and in either case it waits while
  a request of its own is pending. It says nothing afterwards
  ([the wizard's guide](../wizard/README.md#the-page-reloading-itself-for-a-new-version)).
- **An installed connector,** which may be much older than the relay, keeps working. A
  change to the relay may add to what it sends a connector, and may not remove or change
  what an installed connector relies on. One release is the exception, decided with
  [several printers](specs/2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release):
  stage 2 of [the plan before other Onshape groups](plans/2026-12-17-before-other-groups-plan.md)
  changes the connector and the relay together with no old and new together. A connector
  of before keeps its token and its printer and harms nothing, but the relay gives it no
  delivery job until it restarts and fetches the new code; the relay turns its
  paired-printer record into a printer connector record and a printer record at its start,
  and removes the record of before once the deploy's overlap ends
  ([After the update: getting your printer back](user/pages/run-the-printer-connector.md#after-the-update-getting-your-printer-back)).
- **A record in the state bucket** written by the old front server is read by the new one.
  Each record carries the number of its format.

The front server and the slice service are deployed separately, so a new one of either
meets the previous one of the other. The rule is that **each container's previous
version works against the other's new one:** a change to the plate configuration's
contract or to the slice service's HTTP interface keeps the previous front server
working against the new slice service, and the previous slice service against the new
front server
([the slice service's guide](../slice/README.md#what-a-user-sees-while-the-slice-service-stops),
[the front server's guide](../front/README.md#old-and-new-versions-together)).

### Keeping it true

Each row of the two tables under [What a restart does](#what-a-restart-does) is tested, at
two levels. Each component's own fast suite asserts its half of the row against stand-ins
for the others: for the slice container's rows, the slice service that its part store is
empty at start and that it lists the missing parts, ends a waiting slice early with the
reason that it was asked to stop and answers a submission during a stop that it is
stopping; the front server that its following ends when the slice service no longer knows a
slice job, that it then answers the page that the slice job is unknown, and that it passes
the stopping answer on unchanged; the wizard that it uploads the parts again and submits
again, and shows a slice as waiting while the slicer restarts. For the front server's rows,
the front server is stopped at that moment and started again on the same folders and
stand-ins. Then one joined suite, outside the fast suites, runs the real front server and
the real slice service together with the slice service's stand-in for Orca, drives the
wizard in a browser, and kills, stops and restarts the real processes where only real
processes show the result: a short smoke run that waits on no real time, every other row
being held by the fast suites; it lives at the repository's root as a project of its own,
[together/](../together/README.md), and is built
([the front server's details](../front/README-details.md#running-phase-2-on-one-machine)).
Tests of the same kind run
the previous version's page and connector against the new front server. The joined test of
a connector of the previous version against the real front server was retired with the
connector's rename, since the names on the wire changed with no old form kept and no version
had been released; old and new together are tested again with abilities, in printer
delivery's suite and through the front server, and a joined test against the real front
server is not built
([the design of Thu 2026-12-03](specs/2026-12-03-printer-after-first-prints-design.md),
"Old and new together"). After each deploy, the deploy check of
[the hosting guide](guides/hosting.md) runs against the hosted service; when it fails, the
failure is worked from the records (the deploy check's report, the log bucket, Railway's log
view): where a fake and the real service differ, the fake is corrected with a test made from
the evidence and the code then fixed, and the previous release is put back by hand first
when users are harmed. There is
no staging environment: the suites, kept true this way, are what stands before production. Something outside the host that watches the
service comes later, once users rely on it.

## Security

**Who may use it.** Only users signed in with Onshape, which anyone with an Onshape
account may do. What a stranger can take is a share of what everyone shares. Nothing
limits the slice jobs of one user, so one user can hold every place a slice job may run
or wait in, and others are told the slicer is busy; every slice is bounded in memory and
time, the log shows who slices, and that is accepted. The part store is bounded by a
limit on the disk it may take in all, and the front server limits how fast one user may
upload parts, so one user cannot fill the slice container's disk. Limits on the rate of
requests are counted for the signed-in user or the connector. The one request that has neither, a connector without a
token offering its pairing code, is counted for the address Railway's edge reports it came
from (on one machine, the connection's own address), as well as for the whole relay, so one
stranger cannot use up the offers of everyone. Cloudflare's header is never read: Railway
serves the hosted address to anyone who goes around Cloudflare, and on that path the header
can be forged, so no limit lives in Cloudflare alone.

**Users' models.** Outside the browser, a part exists only in the slice container, for
two hours after its last use. A sliced file is in the state bucket at Cloudflare R2 until two
hours after its slice ended or two hours after its last print ended, whichever is later,
or up to about four days after it was last stored if the front server fails to delete it
(see [The sliced file](#the-sliced-file)). The bucket is private: the front server's
credential reads it, and otherwise only the owner. A user reaches only their own parts, slice jobs and
sliced files: the front server sets the user key from the cookie and the browser cannot
name one. Every answer except the wizard's own page files is marked as not to be kept by
any proxy or browser, so that no proxy ever holds one user's sliced file or
configuration. Log lines carry a part's name, size in bytes and measurements, never its
geometry, and the page's reports never carry a part's bytes or geometry.
Users of one group do see each other's names and a one-line description of a plate that
is printing, on the printer-status icon.

**Claude.** A Claude connection reads what its user reads in the wizard, and slices and prints for its user.
No request made for Claude changes a filament, a profile, a printer or a printer connector, reads a printer's
access code, serial number or login, goes on in spite of a printer's warning, or uses the page's own requests
about Claude connections. The user is taken from the token
alone, and every id Claude names is looked up under that user. Whether a start is asked about first is settled
in Claude's own settings, not by PenguinSlicer, which is the owner's decision of Fri 2027-01-01. The whole list of
who could do what, and what bounds it, is in [the design](specs/2027-01-01-claude-prints-design.md#security).
A design file Claude sends is read on a thread of the plate engine that is ended after its time, under the same
limits as an uploaded part and an imported archive.

**Uploaded files as hostile input.** Orca and the slice service's own checks run in the
slice container, which holds no credential but the DSN (it only sends to Sentry) and has no
address on the internet. Inside it,
Orca runs as a Unix user of its own, with no capability, that can write only the scratch
folder of its slice job, so a flaw in Orca cannot alter the slice service or reach
another slice job's files. A flaw in the slice service itself is worse: until the slice
container restarts, it could read every part uploaded and hand the front server any file
as a sliced file, which the front server would store and a printer would then run. The
slice container can also call the front server over the private network, where it meets
the same sign-in as anyone else, and can invent the client's address the front server
counts pairing-code offers by.

**What the private network lets through, a known limit.** Orca shares the slice
container's network. The private network at Railway is one for the whole of the Railway
project's environment (*believed*, from Railway's documentation), which PenguinSlicer
shares with the Popcorn Penguins' website, PenguinCAM and two other services. So a flaw in
Orca could send out the parts of the slice it is running, to anywhere on the internet, and
call every port those other services listen on inside the environment; and a flaw in any of
those services could reach the slice service's HTTP interface, which has no sign-in. Closing
either has a cost (Orca in a network of its own, a secret between the front server and the
slice service, or a Railway project of PenguinSlicer's own), and nothing closes it today;
[the hosting design](specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through)
gives each closing, its cost and what is not known.

**Who may see a printer's camera.** Any signed-in user of the printer's Onshape group can ask for one
picture at a time, the same people who may send to the printer and stop its prints; a picture may show
the room and the people in it. The printer has the last word: with LAN Only Liveview off on its
touchscreen there is no picture. The printer connector opens the camera only for an ask, only at the
address it holds for that printer, and gives the access code only after the camera's certificate names
the printer's serial number
([the camera's design](specs/2026-12-22-printer-camera-design.md#who-may-see-it-and-what-is-kept)).
A camera of a printer of Only me is that user's alone. Onshape groups are read again after 30 days.

**What goes to Sentry, and what never does.** Sentry is an outside service, so what reaches
it is held to a rule. Everything an error or a line carries goes, its cause text first (the
slice service's own account of a failure, Orca's reason and warnings, the printer's fault
text, an exception's message and its frames), with ids, users' and documents' names and the
names a group gives its printers, connectors and profiles. The rule is **the never list**:

- **the inside of a user's documents:** part and instance names as fields, geometry, the
  contents of uploaded parts and sliced files, and a sliced file's description;
- **secrets:** access codes, pairing codes, tokens, cookies, keys, the DSN, and the one-time
  code a sign-in carries back from Onshape; every request header, cookie and query string;
- **whole printer serial numbers and IP addresses** (the last four characters of a serial
  number go);
- **camera pictures.** They reach no log line and no bucket either: the relay holds one in memory
  until those who asked have it, two minutes at most.

Each sender holds the list at its one **gate**, the one place in its code where everything it
sends is built and checked. The gate drops by name, at any depth, the fields that hold the
never list by design; it copies every other field. The front server's gate passes on every
field it does not drop; the slice service's passes only the attributes the contract names
([Sentry's kinds and attributes](../contracts/sentry-events.md)), and readers rely only on
those. Then, in every string, free text included, the gate replaces the exact value of each
secret its process holds; the cookie, the `Authorization` header and the user's Onshape
tokens of the request in hand, recognised on a request's own paths and on the one thread a
request hands work to, a pick's read (no other path of the front server holds a user's token
or cookie); each access code, whole serial number and address the relay holds at that moment;
and anything shaped like an IPv4 or IPv6 address. Free text is cut at 8,192 characters. What
the Sentry library would send by itself (an unhandled exception, an exception in a thread)
is routed to the gate, and every other part of the library that captures by itself is
turned off. For each sender, a test plants each kind of value on every path and fails if any
arrives, and fails for each kind when the gate's replacement is turned off.

**The known limit: free text that quotes a part's name is sent.** Orca's warnings name the
object ("It seems object Bracket #1 has floating regions"), the slice service's account of a
failure about a part or two instances names them, and an exception's message may hold a
name it was handed. The one exception is the eight failures of placement (a part too large,
off the plate, too tall, too close, and their four forms found by Orca): they are the user's
situation, not a fault of the service, and their lines in Sentry carry the code and the
figures only, never the sentence. A serial number not in the relay's hands has no shape a
pattern could catch, so the paths that hold one are all named in
[the design's details](specs/2026-12-15-sentry-design-details.md#what-never-goes-to-sentry),
and each passes the values it holds.

**Who can read Sentry.** The organisation has one member, the owner, and the setup command
refuses to go on otherwise; the coding agents read it with the token the owner made for
them. Anyone holding the DSN can send to the project and spend the 5,000 errors a month the
organisation shares with the statbotics mirror, so only the two services and the deploy
command hold it, and spike protection is set on the project (that it bounds a flood is
believed).

**Printers.** The aim is that nobody outside a group can reach its printer.

- **Pairing needs the code on the connector's screen.** The code is forty random bits, good
  for fifteen minutes and used once, and wrong attempts are limited for each signed-in
  user.
- **Sending needs a sign-in to the group.** A print is started only by a signed-in user
  whose current group holds the printer connector record and the printer record named, and
  the front server accepts a current group only if the cookie lists it.
- **Nothing read from the state bucket can start a print.** Nothing it holds, the
  configuration included, does once read: a printer connector record holds a hash of the
  code only until its printer connector has its token, and a printer record holds no serial
  number, IP address or access code, only the serial number's last four characters (see [How a group and a connector are paired](../delivery/README.md#how-a-group-and-a-connector-are-paired)). The two keys in the list of secrets
  below could forge a sign-in or a connector's token, which is why they are secrets. Someone who
  could write to the state bucket could plant a record of a delivery job. Those who can
  write to it are the front server's credential, the owner, the agents' Cloudflare token
  (which can change any bucket of the account, by the owner's grant of Sat 2026-12-05) and,
  through the front service's variables, every member of the Railway project.
- **The connector opens no port.** It only calls out to the relay, so nothing on the
  internet can call the connector's computer.
- **A printer's serial number, IP address and access code stay out of the state bucket,
  Sentry, the printed output and every line PenguinSlicer writes itself; the log bucket
  keeps the printer's own messages whole, for an Onshape group whose record is kept in full alone.** Only the serial number's last four characters
  reach the server in a line of PenguinSlicer's own. The one place on the server where a
  whole serial number or IP address rests is the log bucket, inside the printer's own
  messages and the printer connector's lines about reaching a printer (which name the IP
  address tried), kept whole for calibration runs, which need the messages as the printer
  sent them; the log bucket is PenguinSlicer's own and deleted under its control (the
  owner's rule, Sat 2026-12-19). The access code is in none of them: the printer connector
  replaces it in every message it passes on. Typed on the page to add a printer, or a new access code or IP address entered
  there, they are held in the relay's memory only until the printer connector collects
  them (10 minutes at most), never written to the state bucket and never in a log line or a
  Sentry event: the front server withholds every field named `serial` or `access_code`, and
  every typed value in any line written while its request runs. The printer connector keeps
  them in its settings file once the printer accepts them. A printer's screen asks the
  printer connector for the three values as it opens; the answer passes through the relay's
  memory to that one page, with `Cache-Control: no-store`. The connector sends an access
  code, or moves to a new IP address, only to a device whose certificate names the printer's
  serial number. The connector's line about that certificate names its issuer with any
  serial number in it reduced to the last four characters, since a self-signed
  certificate, as the simulated printer's, names the whole serial number as its issuer.
  PenguinSlicer sets no limit of its own on rejected access codes;
  each try is in the log with who, when and the result
  ([the design's security](specs/2026-12-07-printer-unreachable-design.md#changing-the-access-code-or-the-ip-address-from-the-page)).

Inside a group there is no further limit, except that only the sender of a print may
stop following it. Any user of a group can send a print from anywhere, pair or remove a
printer connector, add, change or remove a printer, see its serial number, IP address and
access code on its screen, and a sent print starts by itself with nobody at the printer. That is accepted
for the small groups PenguinSlicer is meant for; permissions are added later if a group
needs them.

**Secrets.** There are six.

1. The Onshape app's client secret. (Its client identifier is not a secret: every user who
   signs in sees it in the address bar. It is a setting of the front server, and the log may
   show it.)
2. The cookie key, which encrypts the cookie.
3. The relay's secret key, which signs the connectors' tokens.
4. The credential with which the front server reads and writes the two buckets.
5. The owner's own sign-in to Cloudflare, which reaches both buckets.
6. The DSN, the address of the Sentry project, which lets its holder send to it and read
   nothing.

They are the one hosted environment's; the Onshape app also serves the development copy.
The first four are environment variables of the front server, set in Railway, where every
member of the Railway project can read them. The fifth is the owner's alone. The sixth is an
environment variable of both services, written by the setup command, which reads it from
Sentry. The agents' own tokens for Railway, Cloudflare and Sentry are kept with the owner's
other secrets and reach a coding agent as environment variables; the log is read with the
Cloudflare token, and Sentry with the Sentry token, which no service holds. None is in the
repository, a bucket, a log line, Sentry or a page.

The key that signs the printer connector's updates is none of these: it is a file on the owner's own
computer, protected by a password, and no service, agent or build holds it. A printer connector installs only
updates signed with it
([signing an update](specs/2026-12-22-rust-connector-design.md#signing-an-update)).

Without the first or the fourth (or the Onshape app's client identifier), the hosted front
server still starts, in a stated reduced form (the owner's decision of Sat 2026-12-05, so
production can be brought up before those values exist): without the Onshape app's values
nobody can sign in, a browser already signed in going on; without the R2 credential both
buckets are on the container's own disk and nothing outlasts a deploy or a restart. It says
so at every start, in its report of its joints and at the top of the deploy check's report.
Without the second or the third, it does not start. Neither service starts without the
DSN while the setting that requires it is on, as it is hosted; Sentry is turned off only by
the one off state of [the hosting guide](guides/hosting.md#turning-sentry-off).

**Replacing a secret.** Every secret can be replaced, and a planned replacement
interrupts nobody who uses PenguinSlicer within a week of it. Replacing any of the first four changes a setting of the front server, which restarts as
at any deploy.

| Secret | How a planned replacement loses nothing |
|---|---|
| The cookie key | The front server holds two keys: the current one, and the previous one for reading only. A cookie read with the previous key is written back with the current one |
| The relay's secret key | The relay accepts a token signed with either key, and answers a connector whose token was signed with the previous key by giving it a new one, which the connector saves. Each printer connector record notes which key signed the token its connector is known to use, moved to the current key once the connector has used its new token ([the procedure](../delivery/README-details.md#replacing-the-relays-secret-key)) |
| The buckets' credentials | A new credential is made at Cloudflare and given to the front server, or for the read-only one to the owner's secrets, and the old one is then cancelled |
| The Onshape app's secret | Onshape's developer portal makes a new secret for the same app. No cookie depends on it, so nobody is signed out |
| The owner's sign-in to Cloudflare | Changed at Cloudflare; nothing in PenguinSlicer holds it |
| The key that signs the printer connector's updates | A new public key is built into the printer connector beside the old one, in an update signed with the old key; any one of the keys built in suffices ([changing the key](../delivery/connector-rust/README.md#the-signature-of-an-update)) |
| The DSN | An agent makes a new client key for the project, the setup command writes its DSN to both services, both are deployed, and the old key is then revoked ([the deploy command's README](../deploy/README.md#sentry)). Nobody who uses PenguinSlicer notices; sends between the revoking and a container still holding the old key would be refused and counted as drops |

The previous key of either pair is removed after one week, or sooner for the relay's
secret key once every printer connector record shows the current key. The front server
writes a log line each time a previous key is used, and a command of the front server
prints the connectors still to be given a new token
([the command](../front/README-details.md#running-the-relay-from-phase-5), step 3 of
[the procedure](../delivery/README-details.md#replacing-the-relays-secret-key)): once it
lists none, the relay's previous key can be removed before the week is out. So a connector switched off for the whole week after the
relay's secret key is replaced must be paired again. Likewise a user who does not open
PenguinSlicer in the week after the cookie key is replaced signs in again. With no
replacement under way neither limit applies.

In an emergency, when a key has leaked, it is replaced and is not kept as the previous
key. Every user
then signs in again, or every printer is paired again. That cost is accepted.

The steps are written down in [the hosting guide](guides/hosting.md#replacing-a-secret), and a test covers each
replacement: a cookie and a token made with the previous key are accepted and renewed.

## To confirm before building on it

Each of these is believed and not yet checked.

- **Orca on Railway's machines, up to the memory ceiling.** Eleven plates were sliced in the
  slice container at Railway, peaking between 317 and 2,562 MB; no plate between 2,600 and
  6,000 MB has been sliced anywhere, so the ceiling stays a starting figure until heavier
  plates are measured there.
- **Onshape's allowance.** Which allowance the owner's account has (one Onshape app serves
  the hosted service and the development copy, so both count against it); and whether
  renewing a token counts as a call, which matters from phase 4.
- **What Onshape's panel does,** from phase 4, built and first used in real Onshape on Sun
  2026-12-06 ([the plan's "Where things stand"](plans/penguin-slicer-plan.md#where-things-stand)).
  The behaviours those uses showed are marked seen in the fake Onshape; every other
  behaviour of Onshape the panel rests on is believed, and each is recorded at its first use
  so that the log shows it
  ([the design's table](specs/2026-12-06-phase-4-onshape-panel-design.md#what-is-believed-and-what-follows-if-it-is-wrong)):
  whether Onshape gives the panel the user and the company (without the user, a different
  person is followed only at the next sign-in; without the company, the group a tab would
  open in is used); how a click on a whole part is reported, in a Part Studio and in an
  Assembly; how the parts list, the assembly's definition, the units and the STL export
  answer; whether Chrome sends the cookie and keeps the storage for the page embedded in
  Onshape; and whether the small window opens from the panel.
  [The owner's guide](guides/onshape-panel-setup.md) is the order of that first use.
- **Whether any Onshape account can approve the app before it is public.** If not, the
  sign-in is closed to strangers by Onshape until then.
- **Replacing the Onshape app's secret.** Onshape's help says the developer portal can
  make a new secret for an app. Whether the old secret stops working at that moment,
  which would fail sign-ins until the front server has the new one, and whether, from
  phase 4, tokens issued under the old secret can still be renewed, were not checked.
- **A connector through Cloudflare.** A script that names itself was never challenged in
  five minutes of requests, and one sending Python's default user agent was refused; whether
  the zone's Bot Fight Mode is on cannot be read with the agents' token.
- **The cookie's size.** A browser cookie holds about 4 kB, and it must carry the user's
  identity, groups and both Onshape tokens, encrypted. The front server keeps a user's
  groups, in Onshape's order, for as long as the cookie stays under 3,800 bytes and drops
  the rest, with a line in the log; how long Onshape's tokens are, and so how many groups
  fit, is learned in phase 3 with a real account. (Two requests renewing the tokens at once
  never leave a spent renewal token in the cookie: within one front server a user's
  renewals run one at a time and a spent token's new pair is shared, as
  [the front server's guide](../front/README.md#the-cookie-and-why-there-are-no-sessions)
  says.)
- **What the real Sentry does.** The calibration run of Wed 2026-12-16
  ([the plan's section](plans/2026-12-16-sentry-plan.md#the-calibration-run),
  [its record](orchestration/sentry/records/2026-12-16-calibration.md)) sent and read back
  every sender's test error and line and showed the slice service's work folder outliving a
  killed process at Railway; the owner's mailbox showed that an error on a resolved issue
  mails again ([the hosting guide's "Sentry"](guides/hosting.md#sentry)).
- **An Onshape account with no company or classroom.** What Onshape answers for one was
  not checked.
- **Memory and disk.** What the front server uses with fifty held syncs and forty
  progress streams, what the part store takes on disk (which sets its limit), and what the slice service itself needs beside Orca (the 2 GB
  left above the memory ceiling) were never measured.
- **Cost.** By Railway's published rates the two containers together cost about $7 a
  month with a few slices a day. About $40 a month is the figure for 5,000 slices and
  1,000 connectors, which also needs the asynchronous server listed in
  [the plan](plans/penguin-slicer-plan.md#known-future-work). The
  buckets hold a few hours of sliced files and some small records, and cost cents. The
  first month's bill settles it.

## What is undecided

What is open in one component is in the last part of its guide. Two things open span more
than one component, both in [the hosting design](specs/2026-12-05-phase-3-hosting-design.md):
[what starts a deploy](specs/2026-12-05-phase-3-hosting-design.md#the-owners-choice-what-starts-a-deploy),
a choice left to the owner with its options and a recommendation; and whether to close
[what the private network lets through](specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through).
