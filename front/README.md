# The front server

The front server is built for phase 2, but for the tests that run a previous release
against it, which wait for a second release: it serves the real wizard on one machine,
beside the slice service, and the joined suite drives the two together in a browser. Its
half of phase 5 is built too: it runs printer delivery's relay in its own process, joined
on one machine with the real connector, a simulated printer and the wizard in a browser, and
never yet at a real printer. The first stage of the work before other Onshape groups use
PenguinSlicer is built too: the configuration as an Onshape group's differences from the
built-in default, its history, and the catalog passed to the page. So is the front server's
part of the second stage: several printers and printer connectors for one Onshape group,
added, changed and removed from the page, with a printer's serial number, IP address and
access code kept out of the log and of Sentry. Of the third stage, the screens that edit
filaments, profiles and the history, the front server's part is built: the page's note of how a
file chooser ended, and a file's day taken as PenguinSlicer's own entry writes it. So is the
front server's part of the user documentation: the documentation site, the redirects of the old
guide pages' addresses, and the help overlay's two help lines
([The documentation site](#the-documentation-site)). Every other sentence of
this guide describes the design, and the section
[What is built in which phase](#what-is-built-in-which-phase) says which phase of
[the plan](../docs/plans/penguin-slicer-plan.md) builds each piece of it and what is built.
This
guide is for the person who decides whether the design is right;
[README-details.md](README-details.md) holds what a builder needs: the names, the rules
one by one and the tests each needs.

## What it is for

A user of PenguinSlicer opens one address, `https://penguinslicer.popcornpenguins.com/`,
in a browser or in Onshape's right panel. Everything behind that address is the **front
server**. It hands the browser the wizard's pages, signs the user in with Onshape, takes
the user's parts and plate configurations to the slice service and brings back the
result, keeps the sliced file for as long as the user may still want it, keeps the
settings a group of users shares, writes down what happened, and from phase 5 runs the
half of printer delivery that lives on a server. The user never sees it as a thing of
its own: they see a wizard that knows who they are without asking, a slice that finishes
whether or not they are watching, and a sliced file that is still there after a
three-hour print.

### Why it is a component of its own

PenguinSlicer has five components, each depending only on written contracts. The front
server stands between three of the others, and it is apart from each for a different
reason.

**Apart from the wizard.** The **wizard** is the code that runs in the browser: the
Parts, Settings, Layout, Preview and Send steps. A **page** is the wizard as loaded in
one browser tab or in Onshape's panel, and this guide says "the page" for whatever sends
the front server a user's request. Whatever runs in a browser can be read and changed by
the person at that browser, so the wizard can be trusted with nothing: no secret, no say
over who the user is, no say over whose parts a request concerns. The front server is
where those things are decided. The two are joined only by
[the contract between the wizard and the front server](../contracts/wizard-front-server.md),
so that the wizard can later be placed somewhere else (inside PenguinCAM, for one
possibility the design keeps open) without the front server changing.

**Apart from the slice service.** The **slice service** runs Orca on files that
strangers upload, and Orca is a large program that was not written to resist hostile
files. So, hosted, the slice service runs in a container of its own, the **slice
container**, which holds no secret and no credential and accepts requests only from the
front server. A flaw in Orca then reaches no sign-in secret and no stored file. The
split has two more uses: Orca's short, steep rise in memory and a deploy of the slice
container cannot cut off the printers' connections, which the front server holds, and a
change to the wizard goes out without touching a slice that is running. Railway, the
host, bills for the memory actually held, so two containers cost what one would. What
the split costs is work for the front server: it must pass every part and plate
configuration through, fetch every sliced file, and fetch the slice service's log lines,
since the slice container can write nowhere.

**Apart from printer delivery.** Printer delivery has two halves. The **connector** is a
program on **the connector's computer**, the computer it runs on, anywhere that reaches
the printer over the network. The **relay** is
the half on a server, and is written to run inside some application that signs users in
and holds sliced files. From phase 5 the front server is that application. The relay
stays a separate component with its own tests; the front server supplies what the relay
asks for and nothing more (see [Running the relay](#running-the-relay-from-phase-5)).

### Why it is the one thing the internet reaches

The wizard's pages, the address a connector is given and the address Onshape sends a user
back to after signing in are all at one address. Three things follow from there being
only one.

- The slice service cannot be reached from the internet at all. Only the front server
  can call it, over the private network between the two containers.
- The browser never talks to a second site, so the front server never has to allow
  another site's pages to call it, which closes a whole class of attack
  (see [Requests from other sites](#requests-from-other-sites)).
- There is one place where every request is checked for a signed-in user, and one place
  to defend.

The domain's name service is at Cloudflare, whose proxy sits in front of the address,
hides the host and turns away floods of requests. Cloudflare runs no logic of
PenguinSlicer's. The front server marks every answer except the wizard's own page files
as not to be kept by any proxy or browser, so that no proxy ever holds a copy of one
user's sliced file or configuration that it could hand to another.

**Serving the wizard's pages** is the simplest thing the front server does: the page
files are built from the wizard's folder of the repository and go out with the front
server, so a deploy of one is a deploy of both. A browser with no signed-in user is sent
to the sign-in and receives none of the wizard's code.

The front server keeps what must last in two stores at Cloudflare, the state bucket and
the log bucket, which the next section explains.

```mermaid
flowchart TB
    wz["wizard, in the browser"] --> cf["Cloudflare proxy"]
    dm["connector, on its computer"] --> cf
    cf --> fr["front server"]
    fr <--> os["Onshape"]
    fr -->|"private network"| sl["slice container"]
    fr --> sb[("state bucket")]
    fr --> lb[("log bucket")]
```

### What it holds, and what it never holds

The front server keeps no database, no table of sessions and no accounts. What it must
remember across a restart is in one of two places it does not itself contain.

- **In the browser.** Who is signed in is in a cookie. The user's parts, layout and
  chosen settings are in the browser's storage, which is the wizard's business.
- **In two object stores at Cloudflare R2.** An object store keeps files under names and
  nothing more. The **state bucket** holds what must outlast a restart of the front
  server: each group's configuration, the sliced files, each with a short summary of
  what it will print, and from phase 5 the relay's records. The **log bucket** holds log
  lines as files. On one machine, in phase 2, a folder stands in for each bucket, and
  the front server uses bucket and folder in the same way.

The front server holds four secrets, listed under [Secrets](#secrets), and it holds the
only credential that can write to the buckets; beyond it, only the owner can, through
Cloudflare's own console.

What it never holds:

- **A user's part.** A part passes through it on the way to the slice service and no
  copy is kept. The browser's storage is the record of a user's parts.
  The one exception is a plate Claude works on, whose parts are in the state bucket until seven days after
  their last use ([Claude](#claude)).
- **A session of a browser's.** Nothing in its memory or in a bucket says who is signed in there. Who has
  connected Claude is in the state bucket.
- **A password or an account.** Onshape is the only way in.
- **A plate configuration that is waiting.** It passes each one to the slice service and
  keeps none back, even while the slice service is stopping.
- **A printer's serial number, IP address or access code.** When a user adds a printer,
  changes its access code or IP address, or opens its screen, the values pass through the
  front server on their way between the page and the relay, and are kept by neither the
  front server nor the relay's records; only the printer connector keeps them, in its own
  settings file.
- **Anything that is lost by restarting it,** with three small exceptions: the log
  lines of the last minute before a crash; from phase 5 the printers' latest status,
  which each connector sends again within seconds; and from phase 5 the pairing codes
  connectors are offering, which each connector offers again within six seconds.

### What it exchanges, and under which contract

The table names everything the front server talks to. Each thing that passes is
explained in the section of this guide that deals with it.

| With | What passes | The contract |
|---|---|---|
| The wizard | Pages; parts and plate configurations going up; progress and the sliced file coming down; the group's configuration; the list of settings for advanced settings; the wizard's reports about itself; from phase 5, sends and the printer's status, and with several printers the Onshape group's printers and printer connectors and the changes to them | [The wizard and the front server](../contracts/wizard-front-server.md), which fixes the exact requests; failures as [error reports](../contracts/error-report.md), progress as [progress reports](../contracts/progress-report.md) |
| The slice service | Parts and [plate configurations](../contracts/plate-configuration.md) going in; progress, the [sliced file](../contracts/sliced-file.md), the list of settings, the profile catalog's names and log lines coming out | [The slice service's HTTP interface](../contracts/slice-http-interface.md), which fixes the exact requests; what the slice service does behind them is in [its guide](../slice/README.md) |
| Onshape | Who a user is and which companies and classrooms they belong to; from phase 4, the parts a user selected | Onshape's public interface |
| The state bucket | Each group's configuration, the sliced files and, from phase 5, what the relay must remember | [The configuration's contract](../contracts/configuration.md) for the configuration |
| The relay, from phase 5 | Who is asking; a place to keep what it must remember; the sliced file | The relay's interface to its caller ([printer delivery's guide](../delivery/README.md)) |

What spans all the components (the two containers, where every kind of state lives,
restarts, security, the log) is in [the architecture](../docs/architecture.md). This
guide gives the front server's part of each in full and links there for the rest.

## Signing in

Signing in is not something a user manages. Outside Onshape a user who keeps coming back
is asked once in each browser and never again. Inside Onshape's panel being signed in to
PenguinSlicer is not felt as separate from being signed in to Onshape. The parts of this
section say how the front server makes both true.

### Onshape is the only sign-in, and there are no accounts

Every user signs in with Onshape, by the standard exchange in which Onshape asks the
user to approve the app and then tells the app who they are (OAuth). It is the same in
Onshape's panel and outside it, through one registered Onshape app. Onshape tells the
front server two things at a sign-in: who the user is, and which Onshape companies and
classrooms they belong to.

From phase 3 the Onshape app asks a user's permission for three things: to read who they
are, to read their companies and classrooms, and to read their documents. Reading
documents is not used until phase 4, which reads the parts a user selected; it is asked
for from the start so that nobody is asked to approve the app a second time. The app
never asks for permission to write anything.

Because no other sign-in is offered, PenguinSlicer keeps no accounts and no passwords,
has no "forgot my password", and never has to decide whether two sign-ins are the same
person. Who may use a group's printer is decided by who is in the Onshape company, which
somebody already keeps up to date for other reasons.

A sign-in is made by a **trip**: the browser goes to Onshape and comes back. It goes
like this.

1. The front server sends the browser to Onshape's approval page, with a random value of
   its own making and a note of the step the page was on.
2. Onshape sends the browser back with that value. The front server checks that it is
   the value it sent out, and refuses the sign-in otherwise, so that nobody can be
   signed in by a link someone else prepared.
3. The front server asks Onshape who the user is and which companies and classrooms they
   belong to. That is two calls to Onshape, and a sign-in makes no other.
4. It sets the cookie that is the sign-in (see
   [The cookie](#the-cookie-and-why-there-are-no-sessions)), writes a log line with the
   user and their groups, and returns the browser to the step it left. The page, once it
   opens, asks for the configuration of the current group.

The first time, Onshape shows the user its approval page. After that a user who is
signed in to Onshape passes through the trip without being asked anything.

**Which of Onshape's addresses.** Onshape's own guide gives one address for its approval page
and its exchange of the returned code for tokens, and PenguinCAM has used another, Onshape's
main address, in production against real Onshape. The front server uses the one seen
working, with the app's credentials sent the way PenguinCAM sends them, and a setting
switches it to the documented one should the first stop answering. Neither has yet met
PenguinSlicer's own Onshape app.

**What starts a trip.** A request for one of the wizard's pages with no signed-in user
starts one at once; inside Onshape's panel the first trip in a browser starts from a
button instead
([The cookie inside Onshape's panel](#the-cookie-inside-onshapes-panel)). Any other
request with no signed-in user is answered that the user
is not signed in, and that answer is what tells an open page to make the trip: it does
so by itself, at a moment when the user is not in the middle of a gesture, and comes
back to the same step with the plate as it was. Nothing is lost by it, because the
user's work is in the browser's storage and the front server holds no session to
expire.

**When a trip fails,** the front server returns the browser to the same step with its
own sentences in place of the step's content: that PenguinSlicer could not sign the user
in with Onshape, what is specific (the user refused Onshape's request, Onshape did not
answer, the returned value was not the one sent out), and that the user's parts, layout
and settings are kept in the browser, with one button, Sign in with Onshape. A trip that
comes back with the browser still not signed in counts as failed too, and the page does
not leave again by itself; so a browser that withholds the cookie cannot repeat sign-ins
without end. The screens are in [the wizard's guide](../wizard/README.md#signing-in).

**Browsers.** Chrome is the supported browser and Edge is tested
([the wizard's guide](../wizard/README.md#browsers-other-than-chrome)). Every browser gets the
same pages; the front server refuses none.

### Who may sign in

Signing in is open to anyone with an Onshape account, which is free to make. There is no
list of permitted users or groups. A person whose account belongs to no company or
classroom is a group of one: they are given the default settings every new group gets
([The configuration](#the-configuration)), can upload parts, slice, fetch their sliced
files for as long as any user can and, from phase 5, pair a printer of their own.

A stranger reaches nothing of anyone else's: not another user's parts or sliced files,
and not another group's configuration or printer. What a stranger can take is a share of
what everyone shares. The slice service's places (one slice running and four waiting, as
it starts) are shared by all users, so strangers slicing heavy plates can leave known
users told that the slicer is busy; each slice is bounded by the slice service's memory
ceiling and time limit, and Railway bills the memory held, so strangers' slices are paid
for by the owner. Each sign-in also spends two calls to Onshape
([Sign-ins and the allowance](#sign-ins-and-the-allowance)). Both are accepted; the log
shows who signs in and who slices.

**Sign-ins that fail are limited.** A sign-in that comes back to the front server and cannot
be finished still makes the front server ask Onshape, with the app's secret, whether the
code it brought is good. So that a script cannot make it ask without end, the front server
counts the failed sign-ins of the last minute, from each client's address and from all of
them together, and past either figure answers the failed sign-in page saying to wait a
minute, without asking Onshape. A sign-in that succeeds is never counted. The figures
proposed, for the owner to change: ten failures a minute from one address (a home or school
network's devices share one; a whole IPv6 network block counts as one address) and a
hundred from all addresses together. A person makes one trip, and a second after a
mistake, so no person meets either.

### The cookie, and why there are no sessions

A sign-in sets one **cookie** in the browser. It holds the user's Onshape id and name,
each of their groups by id and name, and the two tokens Onshape issued (one that
authorises calls for an hour, one that renews it). It is encrypted with a secret only
the front server has, the **cookie key**, so the browser can neither read it nor change
it.

**No other site can set it.** The hosted address shares its domain, popcornpenguins.com,
with the Popcorn Penguins' other sites, and any site can set a cookie for its whole domain.
So hosted, the cookie's name carries the prefix that browsers reserve for a cookie only the
address itself may set, sent only over HTTPS, to every path of that address and to no other
name. A cookie of that name set by another site is refused by the browser, so no other site
can sign a user in as someone else. The short-lived cookie a sign-in uses while the browser
is away at Onshape carries the prefix too, so another site cannot slip a trip of its own into
a user's sign-in either. On one machine, over plain HTTP, the prefix
cannot be used and is not.

The cookie is the whole of the sign-in. Nothing about it is kept on the server, and the
hosted service's cookie key is a setting the front server is given when it starts, not
something it makes up in memory. (On one machine, with the development identity on and no
key given, the front server makes one up at start; a restart there signs the development
user out, and the next page signs them in again at once.) That is why a restart or a
deploy of the hosted service signs nobody out, why there is no
table of sessions to store, clean or lose, and why two front servers of different
versions agree at once about who a user is.

**A sign-in lasts thirty days from its last use.** Each use extends it, so a user who
opens PenguinSlicer at least once in thirty days is never asked to sign in again in that
browser, and a browser left unused for thirty days makes the trip afresh. The figure is
long because each sign-in spends calls to Onshape
([Onshape's yearly allowance of calls](#onshapes-yearly-allowance-of-calls)).

**When a user's groups are read.** The groups in the cookie are read from Onshape at
every sign-in, and again once thirty days have passed since they were last read, in a tab
and in Onshape's panel alike, when the page opens and asks who the user is. That costs one
call to Onshape ([Groups and the current group](#groups-and-the-current-group)).

**Renewing Onshape's tokens.** Onshape's access token lasts an hour. From phase 4 two
requests call Onshape for a signed-in user: turning a click in Onshape into a part, and
reading the user's groups again. Before such a call, when the
cookie says the token runs out within five minutes or has run out, the front server
renews it, and once more if Onshape answers that the token is not accepted; the answer to
that request writes the new pair into the cookie. Onshape spends the renewal token each
time it is used, so two renewals of one pair, or an old pair written back over a new
one, would end the sign-in. So within one front server a user's renewals run one at a
time; for two minutes it remembers which pair replaced a spent renewal token, and a second
request still holding that token is given the same pair without asking Onshape; and an
answer that only moves the cookie's thirty days on writes the newest pair the front server
holds for the user, never the older one the request arrived with. When Onshape refuses a
renewal token (most often because another front server, during a deploy, has just spent
it), the page is asked to try again by itself in a moment, carrying the browser's newest
cookie; a token refused a second time ends the sign-in and the page shows Connect. Each
renewal, and which of these cases it was, is a line in the log, with the reason Onshape
gave for a refusal, cut short and with no token in it.

**The sign-in is checked when the panel opens.** The page in Onshape's panel first asks who
the user is. When that request comes from the panel and the user's hour with Onshape has
passed or ends within five minutes, the front server renews the tokens there and then, so
that the page knows the sign-in can still reach Onshape before it listens for clicks.
Renewed, the answer carries the new cookie; refused, the answer is "not signed in" at
once, with no waiting and trying again, and the page shows Connect in place of the step.
The renewal is sent exactly as PenguinCAM sends its own, which is seen to work in
production: the same address, the app's id and secret sent the same way, the same two
fields, the same kind of form. On the morning of Sun 2026-12-06 Onshape refused to renew a
cookie made the night before, for a reason not yet known; the reason Onshape gives is now
kept in the log, so the next refusal says why.

### Groups and the current group

A **group** is the users who share one configuration and its printers. It is one Onshape
company or classroom. A user who belongs to none is a group of one. Every user of a
group may do everything in it: there are no roles.

Every user also has a configuration of their own, named **Only me**, with its own printers
and history, whether they are in an Onshape group or not. So a user's **configurations**
are Only me and that of each of their groups. Only me of a user in no group is the group of
one they always had, with everything in it. Nobody else can reach a user's Only me: it is
accepted only from the user it belongs to.

Each request acts for one group, the **current group** (or Only me). The page shows every
printer of the user's configurations together, and the printer chosen decides the
configuration it works in, in a tab and in Onshape's panel alike
([the wizard's guide](../wizard/README.md#the-configuration-in-use)). The
front server gives it what that needs: the user's configurations by name, the printers of
all of them in one answer, each with its configuration, the printer types each
configuration names for download, and the printer the user last sent to, which it remembers
for each user when a send is accepted. If that memory cannot be read or written, the page
is answered without it, and a send goes on.

The page sends the current group (or Only me) with each request, and the front
server accepts it only if it is one of the user's configurations. This one check is what
keeps a user out of another group's configuration and away from another group's
printer. It is made on every request that acts for a group: reading and writing the
configuration; uploading a part; submitting a plate configuration; asking about and
following a slice job; fetching a sliced file; and from phase 5 everything to do with a
printer.

**The groups read again.** The cookie holds when the user's groups were last read. When the
page asks who the user is and thirty days have passed since then, the front server reads
the groups again from Onshape, with the tokens in the cookie (one call), and writes the
fresh list into the cookie in the same answer. A cookie made before the front server kept
that time counts as due, and is read again once. Any failure of the reading (Onshape does
not answer, refuses, or refuses to renew the tokens) leaves the user signed in with the
groups they had, and the next time the page opens it is tried again, at most four times in
any hour for a user. No other request reads the groups again, and what the browser says
about a company causes no reading. A request naming a group the cookie does not list is
refused and logged, inside the panel as outside it.

The page cannot read the cookie, so the front server tells it, on request, the user's
name and the names of their groups and configurations, from the cookie. The
wizard uses that to name the configurations in its menus and to tie the work stored in the
browser to its user.

**A user in very many groups.** Real users are in two or three groups, and the cookie
holds them easily. A browser keeps no cookie over about 4 kB, though, so the cookie keeps
a user's groups in the order Onshape gives them for as long as it stays under 3,800 bytes,
and drops the rest; the first group is always kept, so that a sign-in never ends with no
group. When any group is dropped, the log says how many. Such a user signs in and uses
PenguinSlicer fully with the groups kept: each one's configuration and printers. A
dropped group is out of reach as any group the user is not in: it is not offered, and a
request naming it is refused. Which groups are dropped follows Onshape's order, not the
user's choice, and only the log says that any were; nothing on the screen says so. With
names of 80 characters and short tokens, about twenty groups fit.

### The cookie inside Onshape's panel

In Onshape's panel, from phase 4, the page is embedded in Onshape's site. The design
there is PenguinCAM's, because it is known to work in production.

- **The cookie is of the kind a browser sends to a page embedded in another site.** It
  is the same cookie as outside Onshape and follows the same thirty-day rule. A cookie
  of that kind is sent with requests that other sites cause as well, which is why the
  cookie alone is not taken as proof that a request came from the wizard (see
  [Requests from other sites](#requests-from-other-sites)).
- **The first time in a browser, the user presses one button.** Without a sign-in the
  front server answers the panel with a plain page of its own, the Connect page: the
  header's first line and one button, Connect, with none of the wizard's code. Its one
  small script, the Onshape integration's, is served without a sign-in, since it holds no
  secret and none of the wizard. Pressing Connect opens a small window in which the trip to
  Onshape is made; however the trip ends, the window's last page is a plain page of the
  front server's that tells the page which opened it and closes itself. The page does not
  depend on that message: it also watches the window and, once it has closed, asks the
  front server who is signed in. One click, the first time in a browser, is what is built;
  a trip the user never sees is not tried in this phase.
- **Some browsers keep the cookie from the panel.** Safari, Firefox and Brave do so as they
  are installed, and Chrome does when its user blocks cookies from other sites. The Connect
  page then asks the browser for the cookie at a second press of Connect. Safari and Firefox are
  expected to give it, Safari after asking the user. Brave refuses, and the page says so and
  offers PenguinSlicer in a tab of its own, where every browser signs in as usual. In such a
  browser the small window ends with a Continue button, since a browser gives the cookie only
  to a site the user has pressed something in. The cookie is the same for every browser
  ([what each browser documents, and why Brave is left as it is](../docs/research/2026-12-23-other-browsers.md)).
- **Only Onshape may show the pages in a frame.** Hosted, every page may be framed by any
  secure host under Onshape's own name (as PenguinCAM allows in production: a company on
  Onshape's Enterprise plan has a host of its own) and by nothing else. On one machine a
  setting adds the address of the stand-in for Onshape's page; a hosted front server given
  that setting refuses to start.
- **After that the sign-in is not felt.** A user can only see the panel while signed in
  to Onshape, and each use of the panel extends the cookie, so a user who opens the
  panel at least once in thirty days never meets the button again in that browser. For
  that user the sign-in lasts as long as they are signed in to Onshape. A cookie that
  is missing or has run out is replaced by one click on Connect, as the first time; if
  the unseen trip proves possible, it is replaced without the user being asked
  anything.
- **A different person at the same browser.** When Onshape says that the person signed
  in to it is not the one the cookie names, the sign-in is made again for that person,
  by the same trip. The page tells the front server whom Onshape names; the front
  server compares that with the cookie and answers a mismatch as it answers a request
  that is not signed in, and logs the two ids' shapes, never the ids. The wizard then
  clears the previous user's stored work
  ([the wizard's guide](../wizard/README.md#signing-in)).
- **Every load of the panel is recorded,** whatever the front server answers: a load
  gets an id of its own, written into the page, which every later line of that load
  carries, so that one command of the log prints each load's story. A page whose code
  never runs, or that cannot sign in, still leaves its line
  ([What the front server writes](#what-the-front-server-writes)).

Two things here rest on what Onshape tells a panel and on what Chrome allows an embedded
page, and are believed, not seen, until the first use of the panel shows them in the log:
see [What Onshape tells a panel](#what-onshape-tells-a-panel) and
[What Chrome allows an embedded page](#what-chrome-allows-an-embedded-page).

### Signing out

Outside Onshape the page has a Sign out link; inside the panel there is none. Signing
out removes the cookie and nothing else: it costs no call to Onshape, and the front
server has nothing of its own to forget. The user is shown a plain page saying they are
signed out, from which nothing leaves for Onshape by itself
([the wizard's guide](../wizard/README.md#sign-out)).

Signing out of PenguinSlicer does not sign the user out of Onshape. On a shared
computer, a person who presses Sign in with Onshape while the previous user is still
signed in to Onshape in that browser is signed in as the previous user; handing a
computer on means signing out of Onshape as well.

### Onshape's yearly allowance of calls

Until an Onshape app is public in Onshape's App Store, every call it makes counts
against a yearly allowance of the account that owns the app: 2,500 calls a year on a
free or education account (Onshape's figure). The intention is to make the app public,
which lifts the allowance. Until then, all development and all testing with users must
fit inside it with room to spare. So the rule is: **nothing calls Onshape that can be
done without it.** The cookie's thirty days extended by use, the absence of any periodic
check, the development identity (a made-up user for work on one machine, described
below) and the stand-in used in tests all come from this rule.

| Use | Calls to Onshape |
|---|---|
| Work on one machine, with the development identity | None |
| The automated tests, which use a stand-in for Onshape | None |
| A sign-in to the hosted service | 2; for a user who keeps coming back, once for each browser |
| Reading a signed-in user's groups again, thirty days after the last reading | 1 for each browser; after a failure, at most 4 in an hour for a user |
| The first part clicked in a Part Studio or an Assembly, from phase 4 | 4: the element's kind, its parts or its definition, the document's units, the export |
| Each further part clicked in the same element within ten minutes, a part already on the plate included | 1: the export |
| The download an export's redirect points to | 1 more for each export, if Onshape counts it; the log counts these apart |
| Renewing a user's hour-long token | None, if Onshape does not count it as a call (believed) |

So twenty people using the hosted service, each in two browsers, spend about 80 calls of
the 2,500 on signing in, and a session that adds ten different parts from one Part Studio
spends 13 calls, or 23 if the downloads count. No ceiling on calls is enforced (the
owner's decision of Sat 2026-12-05): every call is counted in the log instead.

### Sign-ins and the allowance

Nothing limits how often a user signs in. Each sign-in spends 2 of the 2,500 calls, so
1,250 sign-ins in Onshape's year spend all of it, and one person can repeat a sign-in as
often as they like by signing out or clearing the cookie. That is accepted, and it is
watched: every call the front server makes to Onshape writes a log line, and the command
that reads the log reports the year's total.

If the allowance were ever spent, nobody without a cookie could sign in until Onshape's
year turned, and from phase 4 reading parts from Onshape would stop too; users who hold
a cookie would go on slicing uploaded parts. Making the Onshape app public lifts the
allowance and ends the matter.

### A click in Onshape turned into a part

From phase 4, inside Onshape's panel, a click on a whole part in Onshape reaches the front
server as the entry of Onshape's answer that names it, whole, with what Onshape told the
panel about the document. The front server finds the one part of one Part Studio it
means, exports that part's STL from Onshape with the user's own tokens, and answers the
bytes with the part's name and its units; the page then adds it as it adds an uploaded
file. Nothing the page sends proves anything: it can only make the front server ask
Onshape, with the user's own sign-in, for something that user may read, and Onshape
decides. Every id is checked for Onshape's form before it reaches an address.

- **Reading the click is one table.** What Onshape's answer holds for a whole part is not
  documented, so the names under which the part and, in an Assembly, the path of
  sub-assemblies are looked for are a table, each row believed until real clicks show it,
  and corrected from the log without changing the code around it. The owner's first use in
  real Onshape, on Sun 2026-12-06, showed the part's id where the table looked for it and
  the path as a list of instances from the top down; an instance's name for itself may
  hold a slash, which the front server accepts, since such a name is only compared and
  never put into an address.
- **In a Part Studio** the part's name and whether it is a solid come from the Part
  Studio's list of parts. **In an Assembly** the path is walked through the assembly's
  definition and its sub-assemblies to one instance of a part, named as Onshape names
  the instance without the number it adds. The part is exported from its own Part Studio
  in its own position, with the instance's own configuration; a part of another document
  is exported from the version the instance names, else the moment of that document the
  instance names, through the open document, so that a user who reads the other document
  only through the assembly is not refused. A part from Onshape's standard content (a
  bolt from its library) is refused.
- **An assembly whose definition Onshape cannot give.** For one very large assembly with
  linked sub-assemblies, Onshape failed every request for the whole assembly's definition,
  for the owner's own session too, while its bill of materials answered. When Onshape fails
  that request, the front server finds the part another way in the same request: it reads
  the assembly's bill of materials at its top level, finds the row for the first step of
  the click's path, and either has the part there (a part at the top level) or asks for
  that one sub-assembly's definition and follows the rest of the path in it. This costs two
  more calls for the first click in such an assembly, and both answers are kept like the
  others. If either step fails, the user reads that PenguinSlicer could not tell which part
  was clicked, and the log names the step. That a sub-assembly's definition answers where
  the whole assembly's does not is believed, not yet seen.
- **One try for each click.** When Onshape fails any other request of a click, the front
  server makes that request once and tells the page Onshape did not answer; the page
  decides whether to try again, at most three times in all. A click that fails in the front
  server never multiplies its own calls to Onshape.
- **Onshape may ask PenguinSlicer to wait.** The front server then calls Onshape for that user no
  sooner than Onshape said, however long that is, and answers at once how long is left. That holds
  for a click, for renewing the sign-in and for a new sign-in. The page asks again by itself when
  the wait is over.
- **Units.** A document whose length is in inches gives a part in inches, exported in
  inches; every other answer, and a failure of that call, gives millimetres, with the
  reason in the log. The export always names its units, since Onshape's own default is
  inches whatever the document says.
- **The export** is the single part's STL, binary, at a chord tolerance of 0.05 mm and an
  angle tolerance of 7.5 degrees. Onshape answers with a redirect; the front server
  follows up to three by hand, sends the user's token only to a secure host under
  Onshape's name, refuses an address that readers could disagree about (one with a
  control character, a backslash or a user name in it), and stops reading at 7.5 MB, the
  wizard's largest part.
- **What is kept.** An element's kind, its list of parts or definition, and a document's
  units are kept in memory for ten minutes (the kind for as long as the front server
  runs), at most 256 of each and at most 32 MB of Onshape's answers of each kind, for the
  user who asked; anything past its ten minutes is dropped the next time something is
  kept, so that large answers from several users cannot pile up and risk the memory limit
  that would stop the front server for everyone. A restart, or the second front server of
  a deploy, asks again. A part not in a kept list makes the list be asked again, once. No
  answer of Onshape's about a part is read past 8 MB; a larger one is refused as one the
  front server cannot read.
- **Time and pace.** All the calls of one click together get 60 seconds; past that the
  user reads that Onshape took too long, and the page does not ask again by itself, so
  that an export is never paid for twice. A user may send 30 clicks a minute, a limit
  against a page gone wrong, not a ceiling on the allowance.
- **What a user reads when it fails.** Each failure is one of the Onshape integration's
  sentences, the only sentences of the front server's that name Onshape: Onshape could not
  export the part; it is not a solid; it is from Onshape's standard content; PenguinSlicer
  could not tell which part was clicked (also a fault to fix, which its log line says);
  it is too detailed; Onshape did not answer, or asked PenguinSlicer to wait (both tried
  again by the page by itself); Onshape took too long; Onshape did not let PenguinSlicer
  read the document; and, when the year's allowance is spent, the service's two sentences
  for a failure of the service, with the cause in the log alone.

### The development identity

On one machine there is no registered Onshape app to send a browser to, and work there
must spend no calls. So the front server has a setting that makes it sign in a fixed,
made-up user in a fixed, made-up group, the **development identity**, the moment a
browser arrives, without contacting Onshape. Everything else then runs as it does
hosted: the cookie, the current group's check, the marking of parts and slice jobs with
whose they are.

This setting would be a way past the sign-in if it were ever on in the hosted service.
Three independent things prevent that. The command that starts the hosted front server
never turns it on, which a test reads from the repository, and the file of the hosting's
settings may not hold it. The front server refuses to start at all with it on whenever its
public address is an HTTPS one, its own notion of being hosted. And it refuses as well when
it finds itself running on Railway, which it knows by the values Railway gives every
container it runs, whatever its address; it writes one log line saying why and stops. The
Onshape app's settings are no reason to refuse: with the development identity on the front
server never reads them.

On one machine the setting is just as much a way past the sign-in for anyone who can reach
the front server's address, and from phase 5 that means anyone who can reach it can pair a
printer and start a print on it, with nobody at the printer. So the rule is that a front
server with the development identity listens on the machine's own loopback address only,
which is what it does unless told otherwise, unless the person starting it knows that
nobody else can reach the address it is told to listen on. A container whose ports only
its owner's computer reaches is such a case, and so the front server does not refuse it:
started with the development identity on any other address, it starts, and says at once,
in its log and to the person who started it, that anyone who can reach that address is
signed in without a password and can pair a printer and start a print, and that the
connectors' requests are then accepted without encryption, so a connector's token and the sliced
files it fetches cross the network as plain text. A front server on
a network that other people share, a school's or a workshop's, with the connector on another
computer reaching it, is the case the warning is for: there it must not run with the
development identity, and the session at the printer before anything is hosted runs the
front server and the connector on the same computer, or on a network nobody else is on. This
rule is the builder's reading of the security section of the architecture, which allows
nobody outside a group to reach its printer; the owner may rule instead that the front
server refuses the development identity on any address but loopback unless a setting says
in words that the risk is accepted.

### Requests from other sites

A browser attaches a site's cookie to requests that other sites cause, and inside
Onshape's panel PenguinSlicer's cookie has to be of the kind that is attached most
freely. A hostile page a signed-in user happens to visit could therefore try to make
the user's browser send, say, a print to their group's printer. Four defences stand
against it. They are built in phase 3, with the sign-in, and the first holds in the hosted
service only: on one machine there is no other site and no real cookie to protect, and the
address a browser uses there need not be the one the front server is told it has.

- **Every request that changes something must carry a mark that only the wizard's own
  page can add, and must come from the front server's own address.** A browser will not
  let another site's page add that mark or disguise where a request came from. This
  covers uploading a part, submitting a plate configuration, writing the configuration,
  signing out, the wizard's reports about itself, and from phase 5 sending, cancelling a
  print, stopping one, giving up on following one, and changing a printer's access code or IP
  address, and with several printers pairing, renaming and removing a printer connector and
  adding, changing and removing a printer. A request that fails
  either test is refused and logged.
- **No other site's page is allowed to read the front server's answers.** The front
  server never tells a browser that another site may.
- **The sign-in checks the random value it sent out,** as described above.
- **Only Onshape may embed the pages.** Every page tells the browser that it may be
  shown inside Onshape's site and no other, so no other site can put the wizard in a
  hidden frame and trick a user into clicking in it.

## What it does for a part and for a slice

The whole path, before each piece is taken in turn:

```mermaid
sequenceDiagram
    participant P as page
    participant F as front server
    participant S as slice service
    participant B as state bucket
    P->>F: a part, when the user adds it
    F->>S: the part, marked with whose it is
    S-->>F: accepted, or why not
    F-->>P: the same answer, passed on
    P->>F: the plate configuration, on the Preview step
    F->>S: the plate configuration, marked with whose it is
    S-->>F: progress, until the slice ends
    F-->>P: progress
    F->>S: fetch the sliced file and its summary
    F->>B: store both
    F->>S: stored, delete your copy
    F-->>P: finished
    P->>F: fetch the sliced file
    F->>B: read the sliced file
    B-->>F: the sliced file
    F-->>P: the sliced file
```

### Whose it is

With every request it makes to the slice service, the front server says whose part or
slice job this is. It says so with the **user key**: the signed-in user's Onshape id,
taken from the cookie and from nowhere else. Nothing the browser sends can name a user
key; if a request tries to, the attempt is ignored. The slice service only compares user
keys and never interprets them. The result is that a user reaches only their own parts,
slice jobs and sliced files, even among users of the same group.

A request for a slice job or a sliced file that belongs to someone else is answered
exactly as if it did not exist, so nobody can find out whether another user's is there,
and the attempt is logged as a refusal.

### A part

The page uploads each part by itself, at the moment the user adds it, in one request
of at most 7.5 MB (the plate configuration's limit for one part). The front server
passes it to the slice service with the user key and with the part's units, inches or
millimetres, which travel beside the file as a label. Neither the browser nor the front
server ever changes a part's bytes; only the slice service applies the scale.

The slice service checks the part as it arrives and keeps it for two hours after its
last use, in its **part store**, under the user key and the part's **hash** (a SHA-256
hash of the file's bytes, a short value that changes if any byte does) together with
its units; the same file in other units is a different part. A part that cannot be
sliced is refused there; the front server passes the refusal back as it came, and the
user sees it on the Parts step as a notification and the part is not added. This is the
reason for uploading at once: a bad part is caught before the user has laid anything
out.

The front server keeps no copy. If the slice service has dropped a part by the time a
plate configuration names it, the page uploads it again from the browser's storage; the
front server's part in that is only to pass the slice service's list of missing parts
back.

### A plate configuration

On the Preview step the page sends a **plate configuration**: the layout, the settings
and each part's hash and units, with no files in it. The front server passes it to the
slice service with the user key, and the slicing of that plate configuration, a **slice
job**, waits its turn or runs in the slice container. Because a plate configuration
carries no files, slicing again after moving a part or changing a setting uploads
almost nothing.

**A user may have several slice jobs under way.** Each tab works with its own plate, and
one tab's slice never stops another's. Nothing limits the slice jobs of one user;
everyone shares the slice service's places. The only slice job a submission replaces is
the earlier unfinished slice job of the same plate, which is what the Preview step wants
when a plate changes. For that the page makes an id for each plate and sends it with
every submission of that plate, and the slice service ends the plate's earlier
unfinished slice job when the later one arrives
([the slice service's guide](../slice/README.md#run-one-slice-at-a-time-and-let-a-few-wait)).

**A slice cannot be cancelled by hand.** The front server offers the page no request to
cancel a slice job. A user who no longer wants a slice changes the plate or leaves it to
finish ([the wizard's guide](../wizard/README.md#slicing)).

**When no more slice jobs may wait,** the slice service says so and the front server
passes that on: the user is told the slicer is busy and to try again in a minute, and
the page does not try again by itself.

### A plate configuration submitted twice

The page retries a request whose answer it did not receive, so the same submission can
arrive twice. A repeat must not start a second slice job that replaces the first. So the
page makes a value for each submission, and a repeat that carries the same value is
answered with the first attempt's slice job. The value is remembered beside the slice
job by the slice service, which is what the front server relies on
([the slice service's guide](../slice/README.md#a-plate-configuration-submitted-twice));
the front server passes the value in and the answer back. A repeated send to the printer
is answered with the delivery job already under way, printer delivery's recommendation of
an item still open to the owner
([Running the relay](#running-the-relay-from-phase-5)).

### A plate configuration submitted while the slice service stops

A slice service asked to stop for a deploy finishes its running slice, bounded by its
time limit of 240 seconds, and meanwhile refuses each new slice job with an answer of
its own, different from "busy"
([the slice service's guide](../slice/README.md#when-things-go-wrong), under "When asked
to stop"). The front server holds nothing back for later: it passes that answer to the
page. The wizard shows the slice as waiting, says that the slicer is restarting, and
submits again by itself until the replacement accepts, for up to 300 seconds. Past the
300 seconds it treats the server as one that cannot be reached
([the wizard's guide](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached)).
The replacement starts with an empty part store, so the page uploads the plate's parts
again when it is told they are missing. A user sees a slicing card that waits and then
its ordinary progress.

A slice job that was still waiting when the slice service was asked to stop is ended by
the slice service, saying why, and the page submits it again in the same way.

Hosted, a deploy of the slice service moves its address to the new one while the old one is
still running, and the front server's connections to the slice service, which it keeps open
and reuses, still reach the old one. So when the slice service answers that it is stopping,
or a connection to it fails, the front server drops its open connections and, for a request
that can be made twice without harm, makes it once more on a new connection, which reaches
the new slice service. Only if that one also says it is stopping does the page hear it. The
requests made again are those that change nothing or whose repeat is answered as the first
was: submitting a plate, asking about a slice job, the lists, the table of settings and the
gathering of the slice service's lines. Two are never made again: a part's upload, which the
front server passes on as it comes and does not keep, so the page uploads it again itself;
and the message that a sliced file is stored, which on a new connection would reach the new
slice service, which knows nothing of the slice and so would seem to agree while the old one
still holds its copy. A progress stream open on the old slice service ends when that one is
killed, and the page, asking about its slice, learns it is gone and submits again.

After a restart of the slice service, planned or not, the order the slice jobs were first
accepted in is not kept. The front server submits nothing again itself: each page submits
its plate again on its own when it learns its slice job is gone, at its next look, and the
new slice service takes the plates in the order they arrive. A slice that was running may
then wait behind one that was waiting, or behind several. The cost is a longer wait for
that slice, and only after a restart.

### Progress

The page follows a slice job on a **progress stream**: one connection the front server
keeps open and sends progress reports down as they happen (server-sent events). For a
waiting slice job the report says how many are ahead of it. From phase 5 a page follows
a print on a progress stream as well.

Three limits of the hosts shape this. Railway closes any request after fifteen minutes,
and after five minutes if no data has passed; Cloudflare closes one after 125 seconds
without data ([the architecture](../docs/architecture.md#progress-streams)). So a stream
with nothing to report carries a line that means nothing at least every fifteen seconds,
which keeps it open through both, and the page reconnects whenever a stream closes,
which is how it survives the fifteen-minute cut and every restart of the front server.
A stream that connects late gets the latest progress report at once, so a reconnecting
page catches up in one message. The page counts on the fifteen seconds: it treats a
stream that has carried nothing for 45 seconds as failed.

One user may hold at most four progress streams at once. The figure is this guide's
proposal
([How many users at once](#how-many-users-at-once-and-what-happens-when-the-threads-run-out)).

A slice job is reported finished on the stream only once its sliced file is in the
state bucket, because that is where the page fetches it from; reporting sooner would
send the page to fetch a file that is not there yet. The user waits, for it, the moment
it takes to move the sliced file between the two services.

### The front server follows every slice job itself

A slice job, once submitted, runs to its end whether or not anyone is watching: through
a refresh, a lost network or a closed laptop lid. Something must therefore notice that
it has ended and collect the result when no page is open. That something is the front
server. For every unfinished slice job it holds the slice service's own progress
stream, page or no page. The streams it serves to pages are fed from the one it holds,
so three tabs watching one slice job cost the slice service one connection.

When a slice ends, the front server:

1. fetches the sliced file from the slice container, with its **summary** (the
   predicted print time, the filament used, the layer count and the warnings, which the
   slice service gives beside the file);
2. stores both in the state bucket, under the user key and the slice job's id, with the
   time the slice ended;
3. tells the slice service that they are stored, and the slice container deletes its
   own copy;
4. only then reports the slice job finished to any page that is following.

The summary is kept beside the file, and for as long, because the Preview step needs it
after the slice container's copy is gone. If the state bucket does not answer, the front
server keeps trying; the slice container keeps its copy until it is told the file is
stored, and the page goes on showing the slice job as running. If the slice container
restarts before the file is stored, that slice runs again. The same holds when the slice
service still knows the slice as finished but its sliced file is gone before the front
server could store it (taken off its disk, or a front server stopped at the wrong moment):
the front server notes that the file was lost, and from then on tells the page it does not
know that slice, so the page slices the plate again by itself, as it does after a restart,
rather than showing it as running until the slice service forgets it two hours later.

**How it waits before trying again.** Following a slice job, storing its sliced file and
collecting the unfinished slice jobs when the front server starts each try again after a
failure, and each waits as the one retry policy of PenguinSlicer says: about a second
first, then each wait about 1.4 times the one before (1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16,
23, 32, 45 seconds), never longer than a minute, each spread by up to a tenth either way so
that many waiting together do not try at the same moment. So a failing request is tried
fast at first, backs off, and is never tried more than twelve times in any minute. For
following, the waits start afresh only when the slice service's stream brings news: a
stream that opens and closes with nothing new counts as a failure, so it too backs off. These
three are inside PenguinSlicer, so they go on at one try a minute until they succeed or
the front server stops; none gives up by itself, since giving up would lose a user's
slice.

**A sliced file is at most 50 MB**, counted as the contracts count a megabyte, 1,048,576
bytes, so 52,428,800 bytes; the slice service and the front server hold the same figure,
and a test of the two together checks it. The plates measured so far gave 0.08 to 14.1 MB
([the architecture](../docs/architecture.md#the-sliced-file) says which run gave the 14.1 MB,
and that the largest under the built memory ceiling is 10.8 MB). The
limit keeps every fetch well inside the 100 MB Cloudflare allows one request and bounds
what each preview, download and print moves. The slice service ends a slice whose file
would be larger, as a failed slice with its own sentences
([the slice service's guide](../slice/README.md#when-things-go-wrong)), so that is what
a user meets. The front server refuses to store a larger one all the same, as a second
defence, and reports that slice job as failed with a sentence of its own. That sentence,
like the slice service's, gives the limit as 50 MB, in the megabytes of 1,048,576 bytes in
which the panel shows every file size, so that it agrees with the size a user reads for a
file at the limit.

From then on the state bucket's copy is the one everything uses. The page fetches it
through the front server to draw the Preview step and to offer the download, and from
phase 5 the relay hands it to the connector. The browser never stores a sliced file and
the front server accepts none from a browser, so a printer only ever runs a file the
slice service made.

### A page that comes back

A page that has lost its state (a refresh, a reopened panel) still has, in the
browser's storage, the id of its plate's slice job and the time it submitted it. It
asks the front server about that slice job. The front server asks the slice service,
which remembers a slice job for two hours after it ends, and looks in the state bucket.
It gives one of seven answers.

| The front server answers | When |
|---|---|
| Still waiting or running, with the latest progress report | The slice service says so; also when the slice has ended but its sliced file is not yet stored |
| Finished | The sliced file is in the state bucket and has not expired |
| Ended in an error, with the error report | The slice failed |
| Expired, as an error saying so | The sliced file was stored and has since expired |
| Replaced by a later slice job of the same plate | The slice service says so |
| Ended because the slice service was asked to stop | The slice service says so; the page submits the plate again by itself |
| Unknown | Neither the slice service nor the state bucket knows it, or it is another user's |

What the page does with each answer is the wizard's business and is in
[the wizard's guide](../wizard/README.md#coming-back-to-running-work).

## How long a sliced file lives

### The rule

A sliced file can be previewed, downloaded, sent to the printer, and sent again after a
print, **until two hours after its slice ended or two hours after its last print ended,
whichever is later.** Two hours after slicing gives the user time to look at the
preview and decide. Two hours after the last print lets the same plate be printed again
after a print of any length, without slicing again. Before phase 5 nothing is printed,
so two hours after the slice ended is the whole rule.

The front server enforces the rule itself, in three ways.

- **It refuses a sliced file that is past both limits,** tells the user it has expired,
  and deletes it. A user who presses Send or Download on one is told that it has expired
  and that the plate must be sliced again.
- **It sweeps.** At regular intervals it deletes every sliced file that has passed both
  limits, so that a file nobody asks for again is still gone on time. A file the sweep
  cannot handle, because the bucket refuses or its record is damaged, is noted in the log
  and the sweep goes on to every other file; a damaged record and its file stay until
  somebody looks, noted again at every sweep.
- **From phase 5, a sliced file whose print is under way is kept;** its two hours are
  counted from the moment that print ends.

A sliced file is always asked for as the file of one slice, never as "the plate's latest":
each slice of a plate keeps its own file, so the front server never answers with the file of
an earlier plate configuration in place of the one asked for. Which slice is the plate's as it
now stands is the wizard's to know, and it offers a sliced file only beside the plate it was
made from ([the wizard's guide](../wizard/README.md#slicing)).

To know when a sliced file's last print ended, the front server relies on the relay's
record of each **delivery job** (one sliced file on its way to one printer, from the
send until the print ends): that record names the sliced file it used. A sliced file may be
sent in another of the user's configurations than the one it was sliced in, and the relay
keeps delivery jobs by configuration. So before such a send the front server writes that
configuration beside the sliced file, and asks the relay about the file in every one written
there. If that cannot be written, the send is refused and nothing reaches the printer.

### Telling the page when a sliced file expires

The two hours run whether or not a page is open, so a user can be looking at a result
when it expires, and the page's own clock may be wrong. So the front server tells the
page the moment at which it will refuse the sliced file as expired, as the front server
reckons it. The moment goes out with the sliced file's details (its summary), and again
when a print of the plate ends, since that moves it. At that moment the page shows, in
place of the result, a message that the plate's slice has expired, with Slice again
([the wizard's guide](../wizard/README.md#a-sliced-plate-that-expires)).

### Why R2's own rule cannot do this alone

R2 can delete files by itself after a set age, and it would be simpler to leave it to
that. It cannot serve, for three reasons: its rule counts in whole days, not hours;
Cloudflare says a file is typically removed within 24 hours after it falls due, so even
a one-day rule means up to about two days; and it counts from when a file was stored,
knowing nothing of prints.

R2's rule is still used, as a backstop for a file the front server failed to delete: a
crash at the wrong moment, or a fault in the sweep. It is set at **three days**. Three,
because R2 counts from when the file was stored, and the file must still be there two
hours after the longest print ends. So that a file sent late in its life is not caught
by the backstop, **sending a sliced file stores it afresh,** which starts R2's count
again; the three days therefore run from the last send. A send repeated while its print is
still under way stores nothing, since that print already holds the file, so resending
cannot make the front server write to storage over and over.

What follows for a user and for privacy:

- A print that runs longer than about three days from its send loses its sliced file to
  the backstop. The print itself is not affected, since the printer already has the
  file. Sending the same plate again afterwards means slicing it again.
- A sliced file the front server failed to delete can rest at R2 for up to about four
  days after it was last stored: three days, and up to a day more for Cloudflare to
  remove it. It is in a private bucket for that time.

## The configuration

### What it holds

An Onshape group's **configuration** is the settings everyone in the Onshape group shares.
Every Onshape group starts from the **built-in default**, which PenguinSlicer ships and
changes from release to release, and what the Onshape group keeps is only its
**differences** from it: what it added, removed or changed. The front server puts the two
together each time a page reads the configuration, so a filament or a profile PenguinSlicer
adds or improves reaches every Onshape group that did not change it, and an Onshape group's
own changes stay its own. The configuration holds:

- **The filaments.** Each has a name and the **catalog filament** it prints with (the
  slice service's catalog names every filament it can slice). There is no colour and no
  order: every list of filaments is sorted by name, capital and small letters treated
  alike.
- **The profiles of each filament.** A profile is what a user picks on the Settings step:
  a name and a purpose of the Onshape group's own (such as "Structural", with a purpose
  shown as a tooltip), its **Layers**, Thin, Medium or Thick, and the settings it changes
  from Orca's own, for printing and for the filament. A profile names no printer type, no
  nozzle and no set of Orca print settings: the Layers word, the printer type and the
  nozzle choose those, so one profile works on every printer.
- **The printer types for download,** for an Onshape group that slices for a printer it has
  not paired, at most one for each printer type.
- **The units of uploaded files:** whether a part uploaded as a file, which carries no
  units, is read in inches or millimetres.
- **Who saved last, and when,** written by the front server.
- **No secret.** No token, key or pairing code is ever in it.

Each filament and profile carries an identifier that never changes, so a rename keeps it,
the comparison of two saves follows it, and PenguinSlicer's own items can never be confused
with an Onshape group's. Its exact fields are in
[the configuration's contract](../contracts/configuration.md#format-2-an-onshape-groups-differences),
with examples.

### Reading it

The front server gives an Onshape group's configuration whenever the wizard asks, always
for the current Onshape group: when a page opens, and so after every sign-in, and when the
user presses the reload glyph in the wizard's header. With it come the differences as
stored, the built-in default's version (so the page knows the configuration changed even
when the Onshape group saved nothing), the Onshape group's name and a marker of the saved
version.

**The front server never gives the wizard a configuration it cannot use.** An Onshape group
with no differences gets the built-in default alone, which names the profiles of the Bambu
Lab H2S with its 0.6 mm High Flow nozzle, the Popcorn Penguins' printer, so a new Onshape
group can slice without setting anything up. For PETG it offers four profiles, one for each
kind of part a robot is made of: load-bearing parts such as bearing blocks, pulleys and
gears, camera and electronics mounts, and a quick draft to check a shape with the least
filament; for PLA it offers one everyday profile; and for Polymaker's G-Flex PETG, a tough
PETG that bends, it offers one profile with the settings of PETG's load-bearing one, printed
with the catalog filament Generic PETG and G-Flex's own filament changes, whose description
says that Polymaker advises a standard nozzle for the strongest layers. A new plate starts
on PETG's load-bearing profile. Every profile in it slices with supports on, and it reads
uploaded files in millimetres, the units most STL files are written in
([the research behind the PETG profiles](../docs/research/2026-12-05-print-profiles-for-robot-parts.md)).
An Onshape group whose stored differences break a rule (damaged, edited by hand, or of a
format the front server does not know) gets the built-in default in their place, with a
plain sentence saying why they could not be used. The stored file is left untouched, so a
hand-written document is never lost to a typing mistake, and the front server writes an
error to the log naming the Onshape group and what is wrong.

**Pages loaded before a deploy** read the configuration in its old form, one whole document
per Onshape group. The front server keeps answering them exactly as before, from the old
document, which it never writes again; a page states which form it reads, so the front
server keeps no table of versions.

### The move to the new form

An Onshape group may hold its configuration in the old form, one whole document, which only
the owner can place, by hand. The first time a page of now reads the configuration of an
Onshape group that has such a document, the front server turns it into differences once and
stores them beside it, written only if nothing is stored there yet, so two front servers at a
deploy never both write it. To do so it asks the slice service for the catalog's printers and
for the settings each of the document's Orca print settings holds, and works out the nearest
Layers word for each profile, keeping every value that differs as a change of the profile's
own, so every profile slices as it did. Filaments and profiles equal to the built-in
default of the old form are no differences, so they follow the built-in default from then on. G-Flex PETG,
which had a filament profile of its own, becomes the built-in default's G-Flex PETG whatever
its name was. While the slice service cannot be reached nothing is written, and the page
tries again by itself. The stored differences are the conversion's record.

The old form asks less of a document than the new one, so the conversion holds what it writes
to every rule a save is held to, and where an old document that was valid would break one, it
follows a stated rule rather than store something that later reads as unusable: a filament
split in two takes the next free number for its second name, a filament name too long is cut,
a profile whose filament names no filament at all is left out, and, if the result is still
too large, whole filaments are left out from the last. Anything left out is written in the log
as an error, so the owner hears of it. A save sent before any read converts first in the same
way. And no save may leave an Onshape group with no filament, or a filament with no profile:
the page takes neither, so the front server refuses both.

Every profile of the built-in default was converted this way and sliced with the real Orca
before and after: the G-code is the same but for the lines that name the profiles. One thing
the owner sees changed: a G-Flex PETG plate's filament profile now reads "Generic PETG" where
it read "Polymaker G-Flex PETG". The filament id the printer matches a spool by is the same,
so sends are unaffected. Whether the owner's own Onshape group has an old document at all is
not yet known; until production shows it, the first real conversion is believed, not seen.

**Rolling back.** The old document is never written by this release or any later one, and
the new one is stored apart, so going back to the release before costs nothing: the old
front server reads the old document, untouched. A wrong conversion is put right by shipping
the corrected conversion and then deleting the converted differences of the Onshape groups it
touched, so the next read converts again from the old document. Before an Onshape group's
first save that loses nothing; once pages can save, it loses the saves made since the
conversion.

### Saving it

The page sends the Onshape group's differences with the one change the user made, the
version it read, and an identifier it made once for that press of Save. The front server
checks them against the configuration's rules, writes who saved and when, and writes them
only if the stored version is still the one the page read. The first of two simultaneous
saves is kept; the second user is told that another user saved first, and the page shows
what changed. A save sent again after a dropped connection is recognised by its identifier
and answered as done, whether or not another user saved in between, so it never counts
twice.

Before a save that adds or changes the settings of a profile, the front server asks the
slice service to check them, without any printer: only names, forms and the bounds of the
list of settings, never a printer's or a nozzle's limit, which the Settings step checks where
the printer and nozzle are known. A save that only renames, removes or changes the Layers
needs no check, so adding a filament works while the slice service is down. Every refusal a
screen could cause is prevented on the screen, so a refusal that still reaches a save is a
failure of the service. Putting back an earlier save is never checked again and never held
to the limits, since it restores what was once accepted.

**Limits:** 20 filaments, 20 profiles of one filament, 10 printer types for download, 256 kB
for the stored differences, and 20 saves a minute by one user.

**Putting back a file.** A configuration downloaded from the history can be put back from a
file, of this Onshape group or another's. The page first asks the front server what the
file holds: it checks the file by the same rules, limits and check as a save, writes
nothing, and answers the names of its filaments and its count of profiles, from which the
page asks the user to confirm. A file that breaks a rule, or holds a value PenguinSlicer
does not accept, is refused with a sentence naming the file. The file's name and contents
never reach the log. The file of one of PenguinSlicer's own entries carries only the day of the
change, not a time; the save takes it as the file holds it, since all the save keeps of where a
file came from is its Onshape group and its entry. Each time a user chooses a file, the page
writes one line saying how the browser's file chooser ended (a file, none, or no answer), the
file's size and whether it could be read, never its name or contents, so the first use inside
real Onshape's panel shows whether the chooser opens there; it is a note, and nothing of it goes
to Sentry.

**The Settings step's check.** For a plate, the page asks the front server to check the
chosen profile with the plate's own changes on the plate's printer type and nozzle. The front
server takes the profile from the configuration it holds, never from the page, and passes the
slice service's answer back.

Every save writes a log line with the user's name and what changed, line by line.

### The configuration's history

Every save is an **entry** of the Onshape group's history, and so, once several printers are
built, is each change of its printers. An entry keeps who saved and when, the lines saying what
changed ("Changed the layers of Structural of PETG to Thin."), and, for a save, the
differences as saved, so any earlier save can be put back or downloaded. The front server
keeps the newest 100 entries of each Onshape group, at most 50 lines each, a few kilobytes as
a rule and about 27 MB for an Onshape group at the very worst. An entry is written after the
save itself: if writing it fails, the save still stands, and the failure is an error in the
log; sending the save again writes the missing entry.

**PenguinSlicer's own entries** say what PenguinSlicer changed in the built-in default. They
are worked out at each reading from the built-in default's own record of its changes, and an
Onshape group sees one only where the change reached it: an added profile it has, a removed
one it no longer has, a changed one whose field the Onshape group did not change itself, and
only changes made after its first save.

**Download** gives any entry's configuration as a file named for the Onshape group and the
entry's date, holding the differences and where they came from, and nothing of the printers.

### Copying a profile into the built-in default

When an Onshape group makes a profile worth shipping to everyone, PenguinSlicer developers
copy it into the built-in default with one command: it reads the profile from that Onshape
group's configuration, gives it a new identifier of the built-in default's, places it under
the built-in default's filament of the same name, or as a new filament, and records the
change, naming no Onshape group and no person. It refuses, writing nothing, when the
built-in default already has a profile or a filament of that name, or when the catalog no
longer offers its filament. Whoever runs it reads the profile's name and purpose first,
because a user typed them and they will reach every Onshape group. The change then ships
through a pull request like any other.

### The list of settings and the profile catalog's names

Two things about Orca are known only to the slice service, which alone holds Orca's
profiles and settings for the Orca version it runs.

- **The list of settings** for the wizard's advanced settings: every setting the slice
  service accepts, with Orca's own label, group and explanation for it, its kind and
  permitted values, the filament settings beside the print settings, and which settings
  follow the nozzle ([the wizard's guide](../wizard/README.md#advanced-settings)). Pages of
  now read its new form, about 196 kB before compression; pages loaded before a deploy still
  get the old form, which carried the catalog's names and each set of Orca print settings'
  values.
- **The catalog:** for a printer type and nozzle, the printer profile, the Orca print
  settings each Layers word names and their values, and the filament profile of each catalog
  filament; the list of printer types and catalog filaments PenguinSlicer offers; and a
  catalog filament's own values on a printer type and nozzle.

The slice service supplies all of it
([its guide](../slice/README.md#where-the-wizard-gets-the-list-of-settings-and-the-profile-catalogs-names)).
The front server passes each to the wizard on request, unchanged and compressed when the
browser accepts it, after checking that the user is signed in (and, for a catalog filament's
values, that the user is in the Onshape group named). It keeps no copy from one start to the
next, so all of it always matches the slice service that is running. The catalog's answers
belong to no Onshape group; an Onshape group named with them is ignored.

**Routes kept for pages of before.** The old form of the configuration and of the list of
settings is kept only for pages loaded before a deploy. Each request for an old form is
written to the log, and one command counts them per form over any span. The first release
after a week with no such request retires that form; PenguinSlicer's own check after each
deploy asks for both old forms, so it moves to the new ones first.

The front server does not compare an Onshape group's configuration with the catalog. A
filament the catalog has lost is the slice service's to report; whether anything more
should notice, and what, is open; see
[A configuration that names a profile the catalog has lost](#a-configuration-that-names-a-profile-the-catalog-has-lost).

## Running the relay, from phase 5

The connector opens no port; it only calls out. The relay hands the connector its work and
holds the printer's latest status. From phase 5 the relay runs inside the front
server's process, and the connector reaches it at the same address as everything
else. How pairing, sending and the connector's requests work is printer delivery's own
subject, in [its guide](../delivery/README.md). This section is what the front server
does so that the relay can run.

**It hands out the printer connector, and only signed updates of it.** The front server offers the program for
Mac, Windows and Linux, to anyone, and a running printer connector asks it for a newer one. A printer
connector installs only an update that the owner has signed. So each deploy gives the front server the
signed version, which it offers, and a newer one when there is one, which waits. The owner signs that on
their own computer and sends the signature, with no sign-in: the front server checks it with the public keys
built into the printer connector, refuses anything else, keeps it where a restart does not lose it, and offers the
new version from then on. Nobody who downloads the program waits for any of this; they get the signed version.

**It tells the relay who is asking.** The relay never looks at a cookie. For each
request from a page, the front server gives it the signed-in user and the current
group, already checked against the cookie. When a user types the code a printer connector
is showing, the relay links that printer connector to the user's current group by writing a
**printer connector record** for it; when a user adds a printer to that printer connector,
the relay writes a **printer record** for it in the same Onshape group. A send names one of
the Onshape group's printers and goes to the printer connector that holds it. So the chain
that protects a printer runs through the front server: Onshape says who the user is, the
cookie carries their groups, the current group must be one of them, and only that Onshape
group's records name the printer connector and the printer.

Two rules of the relay's rest on being told who is asking. A print belongs to its group:
any user of the current group may follow it, cancel its send, stop it or stop following it,
whoever sent it, and a print of another group is answered as one not known; the relay makes
that check, and names in each answer whether the user who asked is the one who sent the
print or stopped it ([printer delivery's guide](../delivery/README.md#who-may-send-and-the-accepted-risk)). And the
names of printers and printer connectors that pages show are the ones users of the Onshape
group typed (for a printer paired with a front server of before, the relay names it and its printer
connector itself at its first start after the update), which the front server passes on unchanged.

**It gives the relay a place to keep its records.** The relay's records are the printer
connector records and printer records of each Onshape group and one record for each delivery job,
kept until a day after the delivery job ends. They go in the state bucket (a folder on one machine)
and not in memory, because a connector that is told the relay no longer knows its delivery
job treats the job as finished and drops it. The record of a delivery job also holds
whether the connector has been allowed to start the print, which is what keeps a print
from starting twice across a restart.

**It supplies the sliced file.** The relay keeps no copy. When the connector fetches the
file, the front server reads it from the state bucket, where it is kept under the rule
above.

**A repeated send must be harmless.** A page retries a request whose answer it did not
receive, so a send can arrive twice from the same user with the same sliced file while its
delivery job is still live. What is built is printer delivery's recommendation: the repeat is
answered with that same delivery job, so that it starts no second print and is not refused
on the grounds that the printer is now busy. Printer delivery's guide keeps the item open
for the owner to rule on
([printer delivery's guide](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live)).

**It writes the plate's one-line description,** which other users of the group read while
the plate prints, from the plate configuration at the moment it is submitted, and hands it
to the relay with the send, so that no panel shows text a page made up. That is the
recommendation of an item still open for the owner
([The one-line description of a plate](#the-one-line-description-of-a-plate)), and what
is built.

**It spends a thread on each idle connector.** A connector's regular request to the relay is
the **sync**. While a printer is idle the relay holds its answer to the connector's sync
for up to 55 seconds (the **held wait**), so that a send reaches the connector at once
although nothing can call the connector. Each held sync occupies one of the front server's
threads; see [The limits that matter](#the-limits-that-matter). The relay does not hold a
connector's sync while one of its prints is ending: when the printer reports a print ended
badly with no sign yet that someone stopped it, the relay waits up to fifteen seconds for
that sign (the H2S sends it a few seconds after the end), and the connector's reports come
about once a second meanwhile. The front server leaves that wait at the relay's own figure.

**It lets the connector's requests in without a sign-in.** A connector has no cookie; its
requests carry a token the relay issued and checks, and a connector not yet paired offers
its pairing code with neither.

**It hands out the printer connector.** The printer connector is one program each for Mac, Windows
and Linux, which a person downloads from PenguinSlicer's own address, with no sign-in, and which
needs nothing else installed. The front server says which code the programs are of, with each
file's size and fingerprint; a printer connector asks that at its start and while it is idle, and
takes the newer program itself, so a deploy reaches every connector and nobody installs anything
again. The files come with the release: the deploy puts them beside the front server's code, and
the front server checks every one against the build's own report when it starts, and does not
start on a file that differs. A release may have none: the download addresses then answer that
there is nothing there, and each printer connector goes on with the code it has. The printer
connector has no version number: the code is known by its code id, worked out from the code
itself, and its build time, when the last change to it was committed. The front server's first
line in its log names the code id it hands out, and each connector shows its own when it starts,
so the two can be compared.

**A connector on another computer.** On one machine the connector and the front server
share the machine. For a connector on another computer of the printer's network, the front
server listens on an address that computer reaches, and the connector is given that address; a plain address over a private network, such as a tailnet, is enough. With the development
identity on, anyone who reaches that address can pair a printer and start a print, and the
front server says so in its log at start. The connector follows no redirect, so the address
it is given is the one it uses, and no command it runs uses a program that one system alone
has.

The front server also holds the relay's secret key, tells the relay to answer its held
syncs when stopping, and writes the relay's log lines and what the connectors report about
themselves with its own. It holds one more setting for the relay, with two values: whether
the printers' own messages are taken, on unless it is set to off. On, the relay tells each
connector that can to pass the printer's messages on and they are kept in the log; off, the
relay tells connectors not to send them and keeps none. Any other value stops the front
server at its start, naming the setting. The relay's own mechanisms are in
[printer delivery's guide](../delivery/README.md): the held wait, every limit on how fast
one user or one connector may ask it anything, which the relay counts itself, and the note it
makes in the printer connector's record when a printer connector goes offline (no sync from
it for two minutes), which is the time of that printer connector's last sync, written once.

### Several printers

Built on Thu 2026-12-17, against a stand-in for the relay and with the real relay,
and joined on one machine with the real page, the real printer connector and two simulated
printers; not yet met at a real printer, and shipped Sat 2026-12-19
([the design of several printers](../docs/specs/2026-12-15-several-printers-design.md),
[the design of other Bambu Lab models](../docs/specs/2026-12-15-other-bambu-models-design.md)).
An Onshape group may pair several printer connectors and add several printers to each, from
the Printers section of the page's configuration area. The relay keeps the records and
decides every answer ([printer delivery's guide](../delivery/README.md)); the front server's
part is to check each request, pass it on, and keep the printer's own values out of
everything it writes.

- **What the page may ask.** One request lists the Onshape group's printers, its printer
  connectors, the additions under way and the printers just removed; asked with a sliced
  plate, each printer also says whether it can print that plate. Six requests change
  something: pair a printer connector with the code it shows and a name, rename it, remove
  it, add a printer to a printer connector with its name, serial number, IP address and
  access code, change a printer's name or its nozzles, and remove a printer. One more fetches
  a printer's serial number, IP address and access code (a Prusa's IP address, username and
  password) for its screen in the Printers section: the relay asks the printer connector, and the answer is never kept, never kept by
  the browser either, and never asked again by itself. A send names the printer it goes to.
- **Every configuration at once, and a move.** The list can be asked for every configuration
  of the user together; which those are comes from the cookie alone, never from the request.
  Changing a printer connector can also move it, with its printers, to another of the user's
  configurations. A configuration that is not the user's is refused before the relay is
  asked. Both configurations' histories say who moved it and where.
- **Each request checked before the relay sees it.** A request of any other shape is refused
  with a message saying what was wrong, never repeating a value the user typed: a field
  missing or not listed, an identifier not of its form, a value longer than 256 characters,
  more than eight nozzles in one change, a removal that does not name the pairing it removes
  or that carries a body. Every other rule (a name's length, a serial number's form, a
  nozzle's size, how many printers a printer connector holds) is the relay's, with its own
  messages.
- **Pages loaded before the update.** A page loaded before this release asks for one
  printer's status. The front server keeps answering it, the relay giving the Onshape group's
  first printer by name of a model PenguinSlicer can send to, and counts each such request,
  so that the old request is retired in the first release after a week with none. Such a page
  that tries to pair the old way is refused as a request the front server does not offer,
  after the same sign-in and Onshape group checks as every printer request, and the page
  reloads for the new version. A printer connector started before the update keeps its
  token but is given no work until it is restarted, and the page shows that case.
- **A printer's serial number, IP address and access code are never written.** While a
  request carries them (an addition, a change of access code or IP address, the fetch for a
  printer's screen), every line that request writes to the log, and everything it sends to
  Sentry, has each of them replaced wherever it appears, the trace of a failure included,
  however the relay's own error words it. A value shorter than six characters is not looked
  for in free text, since it would match ordinary words by chance: a serial number or an IP
  address is never that short, but the relay takes an access code of four or five
  characters, which is then kept out only where the line names it as an access code. In the
  relay's own lines, a field named as a serial number or an access code is withheld wherever
  it is, and so are the three values together. The tests make up values, plant them in
  failures of the relay, and search every line and every report to Sentry for them.
- **The printer connector's reports kept off the service's own output.** Railway keeps the
  hosted service's own output where the owner cannot remove it, so of the printer connector's
  reports only 21 kinds, each made of fixed words, figures and identifiers that cannot hold an
  IP address or a serial number, are printed there; every other report, and every printer
  message, goes only into the log bucket's files, which the owner controls. A new kind of
  report stays off the output until it is named on that list.
- **The history of printers.** Each change of an Onshape group's printers (a printer connector
  paired, renamed or removed; a printer added, renamed or removed; its nozzles changed) is an
  entry of the Onshape group's history, written by the front server when the relay asks it
  to. While the state bucket does not answer, the relay asks again at its next round; an
  entry the history cannot take is said once in the log as an error. An entry holds no serial
  number, IP address or access code.
- **A plate sliced for another printer type.** The sliced file says which printer type it was
  sliced for; the front server passes that with each send, and the relay refuses to send the
  plate to a printer of another model.
- **The page's notes** about several printers are written to the log with its other reports
  about itself: a user choosing another printer or printer type and what followed, the names
  a configuration holds that the catalog has lost, shown to a user, and a printer for which
  no printer type and nozzle can be sliced. None names a printer's serial number, IP address
  or access code, and none goes to Sentry.
- **Other Bambu Lab models in the documentation**: the documentation site's page on printer
  models says how to get each model ready, which models PenguinSlicer sends to, and what first
  prints on a new model show. A test holds its list of models equal to printer delivery's own
  table of models ([The documentation site](#the-documentation-site)).

### Prusa printers

Built on Tue 2026-12-29 ([the design](../docs/specs/2026-12-29-prusa-printers-design.md)). A Prusa
is added, sent to and followed by the same requests as a Bambu Lab printer. The front server does three
things for it. It checks the username and the password that come in place of the serial number and the
access code, and keeps them out of everything it writes. It gives a download as the plain G-code the
printer itself reads, taken out of the stored sliced file. And it tells the relay what the printer
connectors it hands out can do, so that the page can say whether a restart would help. Of a Prusa whose Onshape group's log is not kept in full, the log says which model it is
and what its PrusaLink refused, so that a model nobody has tried can be understood from it.

### A printer that cannot be connected to

Built, against a stand-in for the relay and once through the real relay; not yet met in a
real outage. When the printer connector cannot connect to the printer, the printer details
say what was observed, when the printer was last connected and what to do, and a user may
enter a new access code or IP address on the page
([the design](../docs/specs/2026-12-07-printer-unreachable-design.md)). The relay works all of
that out and keeps what must outlast a restart
([printer delivery's guide](../delivery/README.md#a-printer-that-cannot-be-connected-to-the-relays-half));
the front server's part is small, and deliberately so.

- **The printer's status** gains the facts the page's texts are made from: the printer's own
  number, the end of its serial number, how its IP address was found (the address itself is
  kept by the printer connector alone, and shown only on the printer's screen in the Printers
  section),
  the system of the computer running the printer connector, who paired it and when, what the
  printer connector observed of the outage, a printer followed to a new IP address, and a
  change of the access code or IP address under way. The front server passes them on as the
  relay gives them, and keeps nothing of them itself, so a restart of the front server or two
  front servers at once during a deploy show what the relay keeps.
- **A change of the access code or the IP address** comes from the page with the printer's
  number, the new value or values, and, when the page's tab sends it again after a deploy,
  the change's own number and how long ago the user pressed Save. The front server refuses a
  request of any other shape before the relay sees it, saying what was wrong and never
  repeating a value, and passes every other to the relay, which judges the values, holds the
  change in its memory only and answers. Every user of the group may make one, as every user
  may pair a printer connector and add or remove a printer; it counts with the other changes a user makes to the printer, and the
  front server sets no limit of its own on access codes the printer rejects.
- **The access code is never written** by the front server: not in a line of its log, not
  in an error report and not in an answer to a page but the one a user asks for on the
  printer's screen ([Several printers](#several-printers)). Its only copies outside the
  printer connector are in flight and in the relay's memory for at most ten minutes. The tests make
  an access code up and search every line and answer for it.
- **The page's note that it showed a case**, once a page for each case it first shows, is
  written to the log with the page's other reports about itself, so that support can see
  which texts users read; a page of several printers names the printer it concerns, and the
  case of a printer connector that must be restarted after the update is one of them.

### The last print's ending and the printer's state

Built on Tuesday 8 December 2026, against a stand-in for the relay; not yet met at the real
printer ([the design](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)). The
printer-status icon no longer reads Failed for an idle printer that works: the printer's
state says only what it can do now, and how its last print ended is told apart, with a small
badge on the icon while the ending is news to a user. The relay reads how the last print ended
and keeps it with the printer, and it notices a serious message standing on the
printer's own screen
([printer delivery's guide](../delivery/README.md#what-the-printer-can-do-now-how-its-last-print-ended-and-a-message-on-its-screen)).
The page decides what is news and what a user has seen, and keeps that in the browser. The
front server's part is small:

- **The printer's status** gains the last ending (how the last print ended, whose it was,
  what failed, and when, exactly or as a span or a bound) and the printer notice. The front
  server passes them on as the relay gives them and keeps nothing of them itself, so a
  restart, or two front servers at once during a deploy, shows what the relay keeps. It holds
  no news and no "seen": a deploy cannot bring a badge back.
- **The page's two notes about an ending**, written to the log with its other reports about
  itself: when it first draws an ending's badge, and when the user has seen the ending.
  Each names the ending and how it ended, so the log shows how long users take to come back
  to a print, and whether one user meets the same ending in two browsers. The front server
  refuses either note without them. These notes are no errors, and nothing of them goes to
  Sentry ([What reaches Sentry](#what-reaches-sentry)).

## Claude

The front server is also what Claude talks to, for the users who have been let in. Its part of
[the design of Claude printing](../docs/specs/2027-01-01-claude-prints-design.md) is built (Sat 2027-01-02)
against a stand-in for Claude, and no real Claude has met it.

- **One address for Claude,** apart from the page's requests, which speaks the protocol Claude uses for
  outside tools. Claude signs in there with two sealed tokens, one good for an hour and one that fetches the next pair.
  They are good at that address alone, and the page's cookie is not good there.
- **A connection code ties Claude to a user.** Signing in asks nothing and reaches nobody: Claude can read the
  list of tools, and each answers that it is not connected. The user has the wizard show a code, good for 15
  minutes and for one use, and tells it to Claude, which gives it to the one tool the front server answers
  itself. A code is too long to guess in its 15 minutes, and a sign-in that gave five wrong ones waits. Wrong codes
  sent by others never keep a user with a right one from connecting. A Claude that is connected is not moved to
  another user by a code until the first one presses End, and no tool ends a connection.
- **Claude changes no configuration.** It reads filaments, profiles, printers and printer connectors, and
  writes only for slicing and printing. What a request made for Claude may ask is a list by route and method,
  and a test fails for a route that is on neither list.
- **The wizard's own code does the work.** Each tool call runs in the plate engine, a program beside the front
  server that runs the wizard's files with no browser. It has no network. Each request it makes comes back to
  the front server, which answers it as it answers the page's, for the user whose call it is, so every check
  and every sentence is the same one. This is why a rule changed in the wizard is changed for Claude too.
- **A heavy part holds up nobody else.** Geometry runs on threads that are ended after their time. Thirty
  calls run at once, six of one user's, and a call is ended after 50 seconds. One user's calls hold two of the four
  threads at most.
- **Work that is longer than a call is asked about again.** A slice goes on by itself. A print can be followed
  for up to seven days by a record in the state bucket that any front server can answer from.
- **A file comes by an address of its own,** good for 30 minutes and one file. Nothing looks into the file
  before a tool takes it.
- **Claude's counts are apart from the page's,** with the same figures, so that Claude cannot make a user's page
  refuse.
- **Every tool call is one line of the log,** with the Claude connection it came from, and a print, a stop and an
  answer to a warning say that they came through Claude. Codes, tokens, addresses of
  files, parts and pictures are never written. A report prints one connection's calls in order.

Nobody is let in until a value at the host names them. Without it, or without the program that runs the plate
engine, neither the address nor the wizard's Claude screen exists.

## The documentation site

The front server serves the documentation for the people who use PenguinSlicer: a contents
page and 26 pages at `https://penguinslicer.popcornpenguins.com/docs`, seven how-to pages
read in order and nineteen reference pages, with one stylesheet and about forty pictures of
the wizard's screens. Anyone may read them without signing in, so a link can be passed around and the help overlay's link
opens a page in a new tab from inside Onshape's panel. What the pages say, and how they are
written, rendered and checked, is in [the documentation's README](../docs/user/README.md).

**Made before, never at a request.** The pages are rendered from their Markdown sources by the
documentation project and committed into the front server's folder, so the front server only
reads files. It reads the whole folder into memory once per process, at start; a folder without
its contents page or its missing-address page stops the start with a line that names it. Each
page records a hash of everything it was made from (its source, its pictures, and for the page
of every setting the table of settings), and the front server's suite fails while any of those
changed without a new render.

**Locked down.** A page runs no script, holds no form and may not be shown in a frame: its
content security policy allows only its own stylesheet and pictures. It reads no cookie and sets
none, and sends no address of where the reader came from. Pages and pictures name no real
person, document, machine or network.

**Cheap, and current at once after a deploy.** A browser asks again on every visit and gets a
short "unchanged" answer when the page has not changed, so a deploy shows new documentation at
once. The stylesheet and each picture are named by a hash of their content and kept by browsers
and Cloudflare for a year; a name whose hash is not this release's answers "not found", so
during a deploy's overlap no cache can keep one release's bytes under another release's name.
A picture is at most 300 kB and all of them together at most 8 MB, held by a test from the files.

**A missing page** answers "not found" with a short page that links to the contents, and the
log gets a line naming what was asked (cleaned and cut short), so a broken link can be found.
Each page served writes a line naming it and whether it was opened from the help overlay's
link. These lines are at most 600 an hour together; past that the rest are counted, and one
line gives the count when the hour ends. None of them is an error, and none reaches Sentry.

**Old addresses keep working.** The four guide pages served before the documentation site
(the printer connector's, getting a Bambu Lab printer ready, first prints on a new model, and
the PETG profiles) answer a permanent redirect to the page that holds their content now, with
no end date, and every anchor an old link used is on the new page. A page or anchor the wizard
or a help text has linked to is never just renamed.

**The help lines.** The wizard's help overlay writes a help line, a note to the log, when a
help text is opened (which one, and whether the page is in Onshape's panel) and when its link is
followed (which documentation page). They are counted on a limit of their own, 40 an hour from
one page and 200 from one user, never on the limit of the page's failure reports, so help never
costs a failure report its place. A front server of the release before refuses them during a
deploy's overlap, which stops only the help lines.

**The deploy check** reads the contents page after each deploy, its policy and its version,
and one asset the page names, with its year-long cache.

**Two choices of the owner's**, built as the design recommended: the pages look like the
wizard, light, with its colours and type, since they show pictures of it; and search engines
are still asked to stay out of the whole site, the documentation included
([the plan's entries](../docs/plans/penguin-slicer-plan.md#the-documentation-pages-look) on
[each](../docs/plans/penguin-slicer-plan.md#the-documentation-open-to-search-engines)).

## Restarts and deploys

PenguinSlicer is deployed continuously: a change goes out when it is ready, at any
hour, while people are using it. A restart of the front server is therefore routine,
and the rule is that it interrupts no user and loses nothing a user did. One thing is
outside the rule: from phase 5, a pairing code typed just after a restart must be typed
again, as the last row of the table below says.

### How the host runs it

Hosted, the front server runs from an image Railway builds from the repository's files at
one commit, which the deploy command uploads to Railway (no connection between Railway and
GitHub is set up). The image holds the wizard's built page files, the front server with
printer delivery's relay, and the printer connector's code the front server hands out, so a
deploy of one is a deploy of all of them. Its version is the moment the image was built, in
UTC, and the first seven characters of the commit built: the commit the deploy command
records on the service at Railway, which Railway hands to the build (were Railway ever to
build from GitHub itself, the commit it built would be used instead). An image built without being told its commit
carries seven zeros there instead, which says so. The front server
runs in it as an unprivileged user (Railway runs a container as the all-powerful user unless
the image says otherwise), started directly rather than under a shell that stays, so that
Railway's request to stop reaches the front server itself and the stop above runs. Seen on
Railway on Sat 2026-12-05: the command is the container's first process, or its second
under a small Railway wrapper once a draining time is set, which is why nothing here depends
on being first.

It listens on the port Railway gives it (8080 on every service, seen). Before Railway sends a new container any traffic,
it asks a health address on that port until it answers; the front server answers there
with no sign-in and no other check, reads and calls nothing to do so, gives its version,
and answers only once its start has run to its end (the relay started, the gathering and
the sweep begun), so a new front server takes no user's request before it can serve it.
That address is not the page's, and the deploy check asks it too.

Hosted, both buckets are at R2 unless a folder is given for one; a setting R2 needs and
lacks stops the start, naming it. Each write to R2 is one whole request, conditional where
the design needs it, so a write cut short leaves nothing behind in the bucket, and R2's own
rules remove the old sliced files and the old log files.

**The client's address.** Every request reaches the hosted front server through Railway's
edge, so the address a connection comes from is Railway's. When a setting says the front
server is behind Railway's edge, it takes the client's address from the one Railway's edge
writes into each request itself. The trial on the real services, Sat 2026-12-05, showed both
paths a request can take: through Cloudflare, Railway's edge wrote the true client's
address, not Cloudflare's; and straight to Railway's edge, which serves the public name with
a valid certificate without Cloudflare at all, it wrote the true address too and dropped
any address the client claimed. Cloudflare's own report of the address is never trusted:
on the path that bypasses Cloudflare, an address forged in Cloudflare's header reached the
front server unchanged. The same trial means that anything only Cloudflare enforces can be
walked around by going to Railway's edge directly. The address is used for one thing:
counting a connector's offers of its pairing code from one address, beside the count for the
whole relay. Every client reaches the hosted front server over HTTPS, so it treats every
request as an HTTPS one, for its cookie and its redirects, whatever the last step inside
Railway was.

**Scripts send a name of their own.** Cloudflare, in front of the hosted address, refused
every request of a script that sent Python's default identification, and passed the same
requests under a name of their own. The deploy check, the command that reads the log
and the measurements each send one.

### Why nothing is lost

Nothing a user did is in the front server's memory. Each thing is somewhere a restart
does not touch. The one thing a user is about to do that does depend on the front
server's memory is typing a pairing code: the codes connectors are offering are held in
the relay's memory.

| What the user did | Where it is | After a restart of the front server |
|---|---|---|
| Signed in | The cookie | Still signed in; the cookie key is a setting, not memory |
| Added parts, laid out a plate, chose settings | The browser's storage | Untouched |
| Submitted a slice job that is still running | The slice container | It keeps running; the front server finds it again when it starts |
| Finished a slice | The state bucket | Untouched |
| Edited the configuration | The state bucket | Untouched |
| Paired a printer; sent a print (phase 5) | The state bucket | Untouched; the print goes on, and the printer's status is not known until the connector's next sync, within about ten seconds. The wizard shows a grey dot and "…" on the printer-status icon meanwhile |
| Typed a pairing code in the seconds after a restart (phase 5) | The relay's memory, which the restart emptied | Told that no connector is showing that code; typing it again a moment later works, because each unpaired connector offers its code again within six seconds |

**When it starts,** the front server asks the slice service for all its slice jobs, and
asks again until the slice service answers. It follows the unfinished ones again, and
collects every finished one whose sliced file it has not yet stored. So a slice that
ended while the front server was down is stored a moment after it comes back.

**When it is asked to stop,** as at every deploy, it takes no new requests, lets
uploads and downloads in progress finish, closes its progress streams and, from phase
5, answers the held syncs, so that pages and connectors reconnect to its replacement; and
it writes the log lines it has gathered to the log bucket. It stops taking new connections
the moment the stop begins; on a connection already open, a request begun after that moment
is not read, and the connection is closed once what it was carrying is sent, so the page
sends that request again to the replacement. An upload whose body is still arriving, and a
download still being sent, are let finish for up to thirty seconds (a sliced file of 50 MB
passes in that time at about 14 megabits a second), or what is left of the stop's own bound
when that is shorter; what is still unsent then is cut, and the page tries again against
the replacement. A sliced file it is storing at
that moment is let finish first, for up to ten seconds (measured on one machine, a slice
of a 50 MB file by the stand-in for Orca, its storing and its download back together took
under nine tenths of a second; a slice service on the same private network adds the
network's time). Should the stop cut a storing short anyway, or the process
be killed outright, the part already written is kept in a hidden file that no listing
shows; the front server removes every such leftover ten minutes after it was last
written, at its next start or at the regular sweep within ten minutes after that, so no
part of a user's sliced file stays behind. The slice job itself is found again and stored
by the next start. A second request to stop while
it is stopping is ignored, so those lines are always written. From the moment the stop
begins it also starts no new background work: no new following of a slice job, no
collecting, no gathering of the slice service's lines and no sweep, since a new front server
may already be doing that work on the same buckets (below). Railway gives a stopping front
server 45 seconds before it kills it, and the front server's own bound on the stop is 30:
one deadline counted from the moment the stop begins, shared by all of the stop's waits, so
that the time one wait takes comes off the next, and a wait finds none left once the
deadline has passed. A gathering, a collecting or a sweep still in progress is waited for
up to five seconds, or what is left of the bound. A slice service that neither answers nor
refuses can hold a gathering for a minute, so that work is left to end with the process,
and a line says so. The log lines are written whatever is still running. The web server's
own end, which waits up to five seconds for requests still being answered, also gets only
what is left of the bound. One part of the stop is not under that bound: the relay's own
stop, which may take up to ten seconds when its background work is slow to end. The bound
is therefore set fifteen seconds below Railway's. Both figures are written with the
hosting's other settings, not in the front server's code; on one machine the stop has no
bound of its own.

### Two front servers at once

At a deploy Railway starts the new front server while the old one is still serving, moves
the address to the new one once it answers its health check, and only then, within three
seconds, tells the old one to stop; the old one lives on for its 45 seconds. So for close to
a minute two front servers work on the same buckets. Everything a request does is safe
there already; what needed care is the work each front server does by itself in the
background.

- **Only the newest front server does background work.** A new front server claims the
  background work only once Railway gives it traffic: when its health check has been
  answered once, or when it receives any other request. It does not claim at the start of
  its process, and until it claims it does no background work. A request for the first
  time goes ahead only after the claim is written, so a page's slice submitted there is
  followed. The claim is a record in the state bucket naming that front server. Before each
  piece of background work (following a new slice job, collecting at start, gathering the
  slice service's lines, the sweep of old sliced files) a front server reads that record.
  One that finds another named there stands down at once, without waiting to be told to
  stop. It writes a line saying so, tells its relay to do the same, and goes on answering
  the requests it still receives. The two overlap in background work for at most one round
  of it, about five seconds. A state bucket that does not answer that read leaves a front
  server working as it was, since each piece of work is harmless done twice for a round.
- **Standing down is undone when the newer one stops.** The front server at work writes its
  record again every five seconds. One that is stood down reads the record every five
  seconds as well. If the record has not changed for six of those rounds in a row (thirty
  seconds), it takes the work up again. It collects what the slice service holds, gathers
  and sweeps again, and its relay writes again. This covers a deploy that fails after the
  new front server got its first traffic, for instance a container that crashed. Before
  this, such a deploy would have left the front server that still served every user doing
  no background work until the next good deploy. The record is written over only if it is
  still the stale one, so when two front servers try to take the work up at once, only one
  does. Once things settle, at most one front server works. A front server of the release
  before this one never writes its record again, so its record is never taken as stale.
  Once asked to stop, a front server never takes the work up again.
- **What both may still write is harmless twice.** A sliced file stored by both is the same
  bytes under the same name. A record that a sliced file is stored is never replaced by one
  that it was lost: the other front server may have stored it and told the slice service to
  delete its copy, which the slower one then finds gone; it reads the record again before
  it writes and, finding it stored, gives the page the stored result. The slice service's
  lines reach the log through whichever front server moves the log's position, which is
  written only if nobody moved it meanwhile; the one refused throws its copy of those lines
  away, so no line is in the log twice. A delivery job's permission to start is given once,
  by the bucket's own check. And the relay reads the bucket before it answers that it does
  not know a delivery job, a connector or a pairing, which the old front server may have
  made in those seconds ([printer delivery's guide](../delivery/README.md#two-relays-at-once)).
- **A slice submitted through the old front server** in those seconds is not followed there:
  the page's progress stream closes at once, and the page's next question about its slice
  reaches the new front server, which follows it from then on and stores its sliced file.
- **A stop is marked, so a crash can be told from a deploy.** When the front server at work
  has finished draining at its stop, it writes the moment of its stop into its record, but
  only while the record is still its own, so a front server already stood down never writes
  over the newer one's. The next front server to claim the work, or to take it up again,
  reads the record it replaces first. A record left unmarked and not refreshed for thirty
  seconds belonged to a front server that died without stopping, and the new one says so to
  Sentry with the times it was last seen and seen gone, in Pacific time
  ([What reaches Sentry](#what-reaches-sentry)). A record written by the release before this
  one, which never marks its stops, is never judged, so the first deploy of this release
  sends nothing. One false alarm is known and accepted: a front server whose stop could not
  be marked, because the state bucket did not answer at that moment, is taken for one that
  died, and sends one error, which the rule that a fault is sent once keeps to one.
- **What both say to Sentry is said once.** A slice job lost with its slice service is
  reported by whichever front server first leaves its mark in the state bucket; the other
  finds the mark and says nothing. Only the front server at work writes the record of what
  it has sent to Sentry, and a write that meets the other's is merged with it. Each holds
  its own day's allowance of errors, so for the minute of a deploy the two together could
  send up to twice one front server's day.

A fast test holds each of these with two front servers on one set of buckets.

**Every request is safe to repeat.** The page retries every request it makes. A request
sent twice because its first answer was lost must leave the same result as one sent
once: uploading the same part again gives the same answer; a repeated submission is
answered with the first attempt's slice job. A repeated send is answered with the same
delivery job, the recommendation of an item still open for the owner, and what is built
([printer delivery's guide](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live)).

What the user sees is the wizard's doing: nothing at all if the gap is under 20
seconds; after that a message that the server is being slow and the browser is
retrying, with a countdown to the next attempt; and a message that the server could not
be reached, with an offer to try again, only after 300 seconds. Nothing of the user's
work is dropped at any point
([the wizard's guide](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached)).

The whole table of what a restart does, for both containers, is in
[the architecture](../docs/architecture.md#what-a-restart-does).

### A deploy that fails, and learning that the service is down

The deploy check runs against the hosted service at the end of each deploy. When it
fails, the release is already serving, and nothing puts the previous release back by
itself. The failure is worked from the records: the deploy check's report, the log bucket
and the host's own log view show where a stand-in used by the tests and the real service
differ; the stand-in is corrected with a test made from that evidence, the code is then
fixed, and the fix goes out as the next release. When users are harmed meanwhile, the
previous release is put back first, by hand, by deploying its commit again
([the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md#setting-up-deploying-checking)).
The deploy check uses only what needs no sign-in: it reads no bucket and holds no
credential, so whatever runs it needs no secret of PenguinSlicer's. It is told which commit
each container should be running, which need not be the same commit, since a release that
changes one container leaves the other as it was. The front server says it serves, with the
version of its commit; the wizard's page begins a sign-in; the wizard's code is refused to a
browser that is not signed in, and the printer connector's file is served naming the hosted
address; the page in Onshape's panel, with no sign-in, is the Connect page, which Onshape may
show in its panel, and both of its small scripts are served (a hosted front server whose
build lacks them does not start, since its Connect button would do nothing); a request that
would change something, sent without the wizard's mark from another site, is refused; a
request with no sign-in is answered "not signed in", not with a failure of the service; and
the documentation site's contents page is served to anyone, of this release and under its
locked-down policy, with the stylesheet it names kept for a year
([The documentation site](#the-documentation-site)). Then the front server's report of its
own joints, which it gives to anyone beside its health check and which holds only versions, moments and yes or no, nothing of a
user's: that it is the front server doing the background work; that the state bucket
answered one of its writes since it started, and neither bucket refused its last one; that
it has written a file of the log since it started, or that its first is not yet due; and
that it has read the slice service's lines over the private network in the last minute,
the newest showing the slice service's own commit within the last five; and the failure
check's list of background work that is late or failing, empty when all is well
([What reaches Sentry](#what-reaches-sentry)). The report answers normally whatever that
list holds: it gives evidence, never a verdict. Every moment in
that report is the front server's own clock, so no two clocks are compared. A fresh start
shows it all within a minute or two, so the deploy check asks again for up to two and a
half minutes. It ends failing, with one plain line naming each joint still broken (the
front server cannot reach R2, or does not reach the slice service, or a piece of background
work is late or failing, named with since when), and the deploy ends failing with it. A
front server of the release before, whose report has no such list, passes that part.

Once the deploy check passes, the walk uses the hosted service as a signed-in user would:
a made-up user, the test identity, signs in with a cookie the front server's own code makes
with the cookie key, reads the configuration, uploads a tiny part, slices it, downloads the
sliced file and signs out. It never starts a sign-in, so it works the same while the front
server runs in its reduced form, before the owner's values exist. The front server does
nothing special for it; no real user can be the test identity or act for its group, whose
ids are of a form Onshape never gives; and the command that reads the log leaves its lines
out of the reports of who uses the service
([the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md#the-walk)).

While a faulty release serves, users may see the page's retrying and, after 300
seconds, its message that the server could not be reached; their work stays in the
browser, and a print already at the printer goes on.

At any other time the owner learns of trouble from Sentry's mail: an error new to Sentry,
background work the failure check finds late or failing, or a front server that crashed and
came back ([What reaches Sentry](#what-reaches-sentry)). A front server that is down sends
nothing, so the owner hears of an outage when the service returns, or from a user before
that. Something outside the host that asks the service every few minutes whether it
answers, and tells the owner when it does not, is not set up (the owner's decision of
Tue 2026-12-15); the report of the joints holds what it would read.

### Old and new versions together

A deploy replaces one thing at a time, so for a while the new meets what was made for
the old. Three rules cover it.

**A page loaded before the deploy keeps working against the new front server,** at
least until it reloads. Every answer the front server gives, errors and progress
included, carries the front server's version. A page that sees a newer version than its
own reloads at a moment when the user is not looking at it or touching it, which loses
nothing because its state is in the browser's storage. Of all the rules here this is
the one most easily broken by accident.

**Each container's previous version works against the other's new one.** The front
server and the slice service are deployed separately, so a new one of either meets the
previous one of the other. A change to the plate configuration's contract or to the
slice service's HTTP interface is therefore made so that the previous front server still
works against the new slice service, and the previous slice service against the new
front server.

**What the old front server wrote, the new one reads.** Every record in the state
bucket carries the number of its format, a cookie set by the old front server is read by
the new one, and from phase 5 an installed connector keeps working. These rules are in
[the architecture](../docs/architecture.md#old-and-new-versions-together).

## Secrets

PenguinSlicer has five secrets, and with Sentry a sixth: the project's address, which lets a
service send to PenguinSlicer's Sentry project and which the front server and the slice
service each hold ([What reaches Sentry](#what-reaches-sentry)). The front server holds five,
as settings given to it through Railway: the project's address; the Onshape app's secret,
which proves to Onshape that a sign-in comes from PenguinSlicer; the cookie key; from phase 5
the relay's secret key, which signs the tokens that prove a connector is paired; and the
credential that reads and writes both buckets. None is in the repository, a bucket, a log line
or a page. The project's address is never sent to Sentry either, and anyone holding it could
spend the Sentry organisation's shared monthly allowance, so only the two services and the
deploy command hold it. Hosted, it is required, unless the sending is turned off in the
hosting's settings: a front server without it, or with a value not of its form, does not
start. Replacing it means a new key made at Sentry, given to both
services by the hosting's setup and a deploy, and the old key then revoked; while a key is
disabled or revoked, what the services send is refused and counted, and nothing else changes. The Onshape
app's identifier is not a secret, by the owner's ruling: every user who signs in sees it in
the address bar. It is an ordinary setting, written in the repository with the hosting's
other settings, and the log may show it. The front server reads the app's identifier and
secret only under names of PenguinSlicer's own, so it can never pick up those of another
product's Onshape app present on the same machine.

**Without the owner's values, a stated reduced form.** By the owner's decision of
Sat 2026-12-05, so that production can be brought up and tested before the owner has made the
Onshape app's secret and the credential for the buckets, the hosted front server starts
without them. Without the Onshape app's values nobody can sign in: a sign-in is answered at
once with the failed sign-in page, saying something went wrong inside PenguinSlicer, and
nothing is sent to Onshape, while a browser already signed in goes on working. Without the
credential for the buckets, both are kept on the container's own disk, so nothing outlasts a
deploy or a restart: sliced files, configurations, printer connectors and printers, and the log beyond the
host's own log view. It is never silent: one warning line for each at every start, each named
in the front server's report of its joints, and each printed first in the check after each
deploy, which, once the owner's values exist, fails any release that would run reduced. The
cookie key and the relay's key are not of this kind: without either, the front server does
not start.

Every one can be replaced, and a planned replacement interrupts nobody who uses
PenguinSlicer within a week of it; how each is replaced, and what an emergency
replacement costs, is in [the architecture](../docs/architecture.md#security). Three
points are the front server's own.

- **The cookie key.** The front server holds two: the current one, and the previous one
  for reading only. Each must be as long and random as the relay's keys, the form the
  hosting's setup makes, or the front server refuses to start, naming which one: a short or
  mistyped key, set by hand at a replacement, could be guessed from one cookie, and then a
  cookie for anyone made. A cookie it can read only with the previous key is rewritten with
  the current one, and the use is logged. The previous key is removed one week after a
  replacement; a user who does not open PenguinSlicer in that week signs in again, at
  the cost of two calls to Onshape.
- **The Onshape app's secret.** No cookie depends on it, so replacing it signs nobody
  out. Whether sign-ins fail in the moments between Onshape issuing the new secret and
  the front server having it is not confirmed (see
  [Replacing the Onshape app's secret](#replacing-the-onshape-apps-secret)).
- **The relay's secret key.** The front server holds two here too, and the relay hands
  each connector a token under the new key at its next sync. The front server has a command
  of its own, run with the same settings, that lists the printers whose connectors have not
  yet used a new token, by group, connector and printer name, or says that none is left and
  the previous key can be removed. So the previous key goes as soon as every connector has
  its new token, not only at the end of the week; a connector still listed when the key goes
  (a computer switched off all week) must be paired again. The steps are in
  [printer delivery's details](../delivery/README-details.md#replacing-the-relays-secret-key).

## The log

The owner runs the service alone and cannot look at a user's screen. The log must
answer three questions without it: what went wrong, whether the service is the right
size, and who is using it.

### What the front server writes

- **Who uses it:** each sign-in, with the user key, the user's name and their groups.
- **What it spends:** each call to Onshape.
- **What changed:** each save of a configuration, with the user's name and what
  changed, line by line, but never a file's name or contents; an entry of the history that
  could not be written; and each request of a page of before for a form kept for it.
- **What was sliced:** for each slice, the configuration's filament, profile and Layers it
  was made with, by their names in the configuration the front server holds, never the
  page's.
- **Everything that goes wrong:** every error a user is shown, with its kind, the user,
  the group and the slice job or delivery job it belongs to; every unexpected failure
  inside the front server, with the trace of where it happened, including one no user
  saw because the request was retried; and every saved configuration found invalid,
  with the group and what is wrong.
- **Every refusal:** a failed sign-in; a request for something that belongs to another
  user; a current group the cookie does not list; a changing request without the
  wizard's mark or from another address.
- **What happened to each sliced file:** stored, with its size; served; expired;
  deleted.
- **How full it is:** once a minute, the memory it holds, the slice jobs running and
  waiting, the connections it holds open and the threads in use.
- **Housekeeping:** each start, with the version that started, and each use of the
  previous cookie key.
- **Everything about a page in Onshape's panel, from phase 4,** so that a fault the
  owner meets there is understood from the log alone. Every line one load of the page
  causes carries that load's id. From the front server itself: each load of the page,
  with which page it answered, whether a cookie came and could be read, every parameter
  Onshape put in the address (its value only where it is an id or cannot hold a secret,
  else its length and kinds of character), what the browser said of the embedding, and
  the browser; the small window's trip; a different person at the browser, by the two
  ids' shapes; each click turned into a part, with the click whole, what was found, the
  units and why, the size, the triangles, a fingerprint of the bytes with and without
  their 80-byte header (to show whether two exports of one part differ only there), the
  calls made and the time; every call to Onshape with what it was for, the hop of a
  redirect and Onshape's own count of calls left; every answer of Onshape's to those
  calls, whole up to 64 kB, but an STL's bytes, a sign-in's own answers, which hold an
  e-mail address, and a redirect's body, which may repeat the signed address; in a kept
  answer the user's tokens and the query of every address are replaced, should Onshape
  ever repeat them; and each renewal of the tokens. From the page, sent in batches: its
  opening, every message it exchanges with Onshape's page, each step of the small window,
  the loop guard, the group chosen, each click heard, sent and ended, its width and any
  fault of the small scripts. A page without a sign-in may send only its opening, the
  messages it sends Onshape's page, the small window's steps and a fault, each a short
  fixed list of fields, counted for each
  address and for all together; a signed-in page keeps at most 600 lines an hour, and a
  user 3,000 across their pages. What is over is counted and dropped. One report of the
  log command prints each load's story, a line each, with its calls counted, and says when
  the page's code never ran.

Every line about a slice or a send carries the user key and the current group. No line
holds a secret, a token, a pairing code, the cookie, the signed address of an export's
redirect or a part's shape. In the record kept in full, lines do hold users' names, parts' names
and the names of documents and companies in Onshape's answers, which is why the log bucket is
private; every other Onshape group's record is
[reduced](#where-it-goes-and-who-reads-it). From phase 5 the
relay's lines and the connectors' reports are written the same way. Keeping secrets out of
those lines is the relay's duty. The front server adds a narrow guard behind it: it
withholds a field that only a secret or a printer's whole serial number could fill, a
printer's three values sent together, and the relay's own secret key, but a
secret in any other form, such as a connector's token in a field of another name or inside a
sentence, is written as given, so a fault of the relay can still put one in the log. A
printer's serial number, IP address and access code that a page's request carries are
replaced wherever they appear in that request's lines, whatever the field
([Several printers](#several-printers)).

The printer's own messages, which the connector passes on so that the printer's behaviour
can be read later, are kept in the log folder but not printed, since there are too many
and they are too large; so are the printer connector's own reports of every kind that may
name a printer's IP address or serial number, since Railway keeps the printed output beyond
the owner's control ([Several printers](#several-printers)). Once a minute a short line on
standard output says how many lines were kept unprinted and their size. Inside a printer's
message the guard withholds only the printer's access code and leaves everything else as the printer sent it, even a field the printer happens
to call a download address or a token: those names are the relay's, not the printer's, and
a changed message would mislead whoever reads it. While the log folder cannot be written,
the front server keeps at most 64 MB of lines besides the limit on their number, dropping
the oldest and saying how many.

On one machine, where a folder stands in for the log bucket, the front server keeps that
folder from filling the disk: at start and every ten minutes it removes the log files more
than ninety days old, as the hosted bucket does by its own rule, and then, while the rest
hold more than 5 GB, the oldest ones first, never the newest. It removes only files whose
names are the log's own, so a file somebody put in the folder is never touched, and it
writes a line saying how many files it removed, why and which. A connector sending its
whole day's allowance of printer messages, 1 GB, fills 5 GB in five days; after that the
size, not the ninety days, decides how long the lines are kept. The 5 GB is proposed. That
day's allowance is the relay's, counts printer messages only, and is counted in memory, so
it starts again whenever the front server restarts, at every deploy among them: it is the
folder's size, not the allowance, that bounds a disk. How much an idle and a printing H2S
really send in an hour has not been measured; the owner's first log folder gives it.

With these messages the log folder holds more about a printer than it did: what the
printer says of itself, its serial number and the names of the files it prints among it.
On one machine anyone who can read the folder on that computer can read all of that; the
front server sets no protection of its own on it, and where the folder is put is the
owner's choice.

### What the wizard's guide asks of the front server

A failure that happens only in the browser reaches no server by itself, and a target
for drawing speed that is checked only before a release says nothing of what users get
on their own machines. So the page reports two kinds of thing about itself, and the
front server writes each report to the log
([the wizard's guide](../wizard/README.md#what-the-wizard-reports-about-itself)).

- **A failure in the browser.** One log line for each: what failed, on which step, the
  page's version, the browser's name and version, whether 3D is drawn in software, and
  the hash of the part concerned, by which the part can be found in the slice service's
  own lines.
- **A summary of its drawing,** one for each use of the Layout view and of the Preview
  step: frames a second, typical and worst; the time to the first layer drawn; the
  longest stretch the browser's main thread was held; how much was drawn; and of the
  machine, the browser and its version, the operating system, whether drawing is by a
  graphics card or in software and the card's name, the number of processors and the
  memory as the browser reports them, the panel's width and the screen's pixel density,
  and whether the wizard is inside Onshape's panel.

The page also writes notes through the same means: when it first shows a case of a printer
that cannot be connected to
([A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)); when it
first draws an ending's badge and when the user has seen the ending
([The last print's ending and the printer's state](#the-last-prints-ending-and-the-printers-state));
when the user picks, on the Send step, a filament source other than the one preselected
for the sliced plate, naming both places and the slice job; and the notes of several printers
([Several printers](#several-printers)). With the relay's own record of
each send, which names the filament source preselected at that moment and the one sent, the
note of a filament source tells a user's choice from a change at the printer between the step being shown and
the send. The front server refuses that note when either place or the slice job's id is not
of the contract's form. Like the notes about an ending, it sends nothing to Sentry: these
notes record what a user saw or chose, not an error
([What reaches Sentry](#what-reaches-sentry)).

A report never holds a part's bytes or geometry, and never the contents of the
browser's storage; the front server writes only the fields above and drops anything
else a report carries, since a report comes from a browser like any other request. The
page sends at most a few reports a minute, and the front server holds one page to the
same limit itself, six a minute, and one user to thirty a minute whatever page their
browser says it is, so that a broken or hostile page cannot fill the log; it
reads no report larger than 16 kB, many times an honest one. A report that breaks the
contract (a field missing, a value off its list, or a number too large for any honest
figure) is refused and not written.

### What reaches Sentry

The log remembers everything, but it tells nobody anything: a fault sits in the log bucket
until someone thinks to look. Sentry is the hosted service that tells. It keeps errors and
log lines and mails the owner when a new error arrives. PenguinSlicer's services send to one
Sentry project of its own, in a Sentry organisation it shares with the statbotics mirror, the
owner's other hosted project. A service sends there with the project's address, a secret
each sending service holds ([Secrets](#secrets)). Sentry tells; the log bucket still
remembers.

**What the front server sends.** It sends for itself, for the relay that runs in its
process, for the page and for the printer connector. The page and the connector never talk to
Sentry and load nothing of it: everything they report reaches Sentry, if at all, through the
front server. The slice service sends its own, so the slice service's lines the front server
gathers for the log bucket go no further than the bucket; nothing is reported twice. What
goes:

- **Errors, each a mail when it is new.** A failure of the service; an unexpected failure
  anywhere in the front server's code, the relay's or the page's; a failure of background
  work (the log bucket refusing its files, a record that cannot be written, the slice service
  not answering, a saved configuration the front server cannot use); a slice job lost with the
  slice service process that held it; a printer connector's own failure; a hosted start in
  the reduced form; a front server that crashed and came back; sign-in failing for everyone;
  and Onshape's yearly allowance down to its last 250 calls, because missing that costs a
  year.
- **Log lines, never mailed:** a failure a signed-in user could act on, such as a part too
  large; the start, progress and end of each delivery job and each sweep; one line when a
  slice job is accepted, with its group, its user and the name of the profile it was made from
  (the slice service never learns a group's names, so this line is how a slice is tied to who
  asked for it); slow requests and a summary of request times every five minutes; early
  warnings; and a few lines about the front server's own life, such as its starts and stops.
- **Nothing** for the page's notes and drawing summaries, a page's story in Onshape's panel,
  or the printer's own messages, which stay in the log bucket.

The page's reports are sorted by what failed: a part the page cannot draw, or browser storage
refused or cleared, is a failure the user can act on and becomes a log line; the page's own
code failing, or its layout code failing on a part, is a failure of the service and becomes
an error; the notes about what a user saw or chose send nothing
([the wizard's guide](../wizard/README.md#what-the-wizard-reports-about-itself)).

**A visitor who is not signed in makes no error**, unless the request broke something in
PenguinSlicer's own code. In the week before the first regular look, 99 of the 103 error lines
in the log were probes, a browser asking for the site's small icon, and uploads that did not
come from the page. So the front server answers the icon and a short file asking search
engines to stay away, with no sign-in needed, and every other failure of a visitor who is not signed in is counted, by
its error code, on the next sweep's line rather than sent. Two exceptions, because nobody can sign
in while they last: signing in that the front server cannot offer at all, and three failed
sign-ins in a row with none finished between them, each after Onshape came back to a trip the
front server opened, are each an error.

**A front server that crashed and came back says so.** A front server marks its record in
the state bucket when it stops cleanly. The next one to start reads the record it replaces;
one left unmarked and stale means its holder died, and the new one sends an error saying how
long the service was not seen, so the owner hears of an outage when the service returns. A
deploy that stopped cleanly sends nothing.

**A slice job lost with its slice service** (the slice service's process killed outright,
so it could say nothing) is said once by the front server, with the slice job's end, however
many front servers meet the loss: the first leaves a mark in the state bucket, and the others
find it. When the front server and the slice service both die at once nobody can tell, and
Sentry shows the slice's start with no end.

**The failure check.** Every minute the front server judges its background work: the sweep of
old sliced files, the minute's log file, the gathering of the slice service's lines and the
relay's rounds. One that has not finished within its limit is late; one whose last run failed
is failing; either, when new, is an error, and recovery is a line. The sweep is late after 25
minutes, the log file after 3, the gathering and the relay's rounds after 1. The relay's rounds
can only be late, never failing: a round that keeps failing never finishes, so it turns late
after a minute, and each failed round is already an error of its own. The check's verdict is
also in the front server's public report of its joints, which the deploy check reads.

**Slow requests and early warnings.** A request slower than its type's threshold is a line
(a page's ordinary request from 1 second, an upload or a download from 10, a call to Onshape
from 5), with its route, never the address it asked or anything in it, at most 2,000 a day;
every five minutes a summary of each type's times. The thresholds are guesses for now; after
two weeks of summaries they move to where the summaries show the bulk. Early warnings say
something is not yet failing, once while it stands: the front server's memory past three
quarters of its container's limit, the state bucket needing five retries, a sweep running past
half its interval, the page's requests running slow, a printer's messages near their day's
ceiling, and a printer connector's own warning.

**What never goes to Sentry.** Everything an error carries goes, its cause text first (the
reason a write failed, an exception's message and where it happened, the printer's fault
text), with ids, user and group names, printer and connector names, and the last four
characters of a printer's serial number. Three things never go: the inside of a user's
documents (part and instance names as fields, geometry, file contents), secrets of any kind
(the keys, tokens, cookies, access and pairing codes, and the project's address), and whole serial numbers and network addresses. Each error and line is built and
checked in one place in the front server's code before it leaves: fields that hold those by
design are dropped by name; in every piece of text, the exact value of every secret the
process holds, of the request's cookie and Onshape tokens, of every serial number, address
and access code the relay holds at that moment, and of those a printer request of the page
carries is replaced, and so is anything shaped like a
network address. **The known limit:** free text that happens to quote a part's name is sent
(an exception's message, or an account of a failure that names the part), because cutting it
would cut the cause. A test plants every kind of forbidden value on every path and fails if
any but that part name in free text arrives.

**How much is sent, and when a fault is heard again.** A fault is sent once: the same fault
again is a short line, at most one a minute, counting the repeats. A fault already sent is new
again, and sends another error, after a quiet week, after a deploy (so a fix that did not hold
is heard), or after a week of standing without an error. One sweep sends at most 20 errors,
one printer connector's reports at most 5 a day, and the front server at most 20 a day in all;
past any of these an error waits as a line, one more error saying so, and is sent once the
limit allows. The front server keeps its record of what it sent in the state bucket, so a
deploy forgets nothing. Its lines have day ceilings too, so a runaway fault cannot spend
Sentry's monthly allowance, which the owner's other project shares.

**Sentry failing never fails the work.** Nothing is sent or waited for inside a request:
Sentry's library sends from a thread of its own, and a send that Sentry refuses, drops or never
answers changes no answer; it is counted and said once on standard output. The one wait is at
a stop, at most two seconds within the stop's own bound. The front server's own fault in
building an error is caught the same way. A hosted front server without the project's address
does not start, so a release that lacks it fails its deploy and the release before keeps
serving. Sending can be turned off by a change to the hosting's settings file, which then
holds across every later setup and deploy, and stopped at once by disabling the project's key
in Sentry ([the hosting guide](../docs/guides/hosting.md)).

**Not yet tried against the real Sentry.** All of this is built and tested against stand-ins
for Sentry. The calibration run, in which an agent sends a marked test error from each service
and reads it back, has not happened, so everything said here of what Sentry does with what it
receives is believed until then.

### Where it goes, and who reads it

Every line goes to Railway's log view at once, where Railway keeps it seven days, and
about once a minute to the log bucket, where it is kept ninety days so that a problem
reported weeks later can still be looked into.

**One file each minute holds the lines of all components:** the front server's own, the
slice service's, and from phase 5 the relay's and what the connectors report about
themselves, together with the page's reports. The front server is the only thing that
can write to the log bucket, so it gathers for the others. It fetches the slice
service's lines over the private network every five seconds, and it adds the group to each of them, since
the slice service knows only the user key and the front server knows which group each
slice was submitted for. A file is written once and never rewritten, because an object
store has no way to add to a file. The front server keeps in the state bucket how far it
has gathered, so one started after a restart goes on from there and gathers no line
twice; when the slice service has restarted, it starts again from the new one's first
line. It follows one slice service process at a time, known by the mark each puts on its
lines: at a deploy the old one can still answer on a connection opened before, and the
gathering then goes on with each from its own last line, never from the first again. The
lines of a gathering reach the log only once that position has been written, and the
position is written only if no other front server moved it meanwhile; a front server whose
write is refused throws its copy of those lines away, since the other has them. A slice
service that does not answer is said once in the log, not at every gathering.

**The record is kept in full for one Onshape group and reduced for every other.** A setting names
the Onshape groups kept in full, and it names that of FRC Team 6238, who run PenguinSlicer. The line
of any other Onshape group, and a line whose Onshape group is not known, is reduced before it goes
anywhere: to the log bucket, to Railway's log view or to Sentry. It keeps ids, figures, times,
settings, codes and what kind of computer and browser was used. It keeps no name of a person, an
Onshape group, a printer or a profile. A part is "part 1" or "part 2", with its size and a
fingerprint, in Orca's sentences too. Of an answer of Onshape's the status, the size and the number of
parts stay; of a click its kind and ids; of a serial number the last four characters; of a network
address only that it changed. A printer's messages are not kept: one line says what the printer does
when that changes, and every five minutes while it is connected. A piece of a line that nobody
has said is safe is left out, so something added later cannot carry a name by oversight. The ids
still join the lines, so every report of the log works on both.

**Every line carries the component that wrote it.** Picking out one component's lines
is the reader's job, not the store's.

**The files sit in folders by year, then month, then day,** so that no folder holds
more than about 1,440 files, one for each minute of a day. Their names use UTC.

The owner's coding agents read the log bucket with keys derived from the Cloudflare token
they already hold, never the front server's credential, through one command kept in the
repository (built in phase 3). There is no credential that only reads the log, by the
owner's decision: the token an agent reads with could also write to and empty every bucket
of the account and change the domain's records, a cost the owner accepted. It shows every time in
Pacific time, with its weekday and date, and picks out the lines of one component, one
group, one user, one connector or one job over the time asked (the last day unless told),
and the lines of one error code, or the one line that carries the incident id a Sentry error
names, so an agent goes from a mail to the whole line in one step. The errors users met, and
the slices that came near a limit, are read in Sentry, which groups them
([What reaches Sentry](#what-reaches-sentry)); the command has no report of either, and when
Sentry holds nothing for a span an agent reads the error lines raw here. Its reports:
whether slicing queued: how many slices were asked for, how many had to wait
behind another and the most that were ahead of one, how many were turned away because the
queue was full, how they ended, and the longest wait before a slice started and the
longest slice; the users and groups active each day; the slices and prints of each group;
the busiest hours of the day; each page's story in Onshape's panel; the year's calls to
Onshape; the requests of pages loaded before a deploy for each form kept for them, with how
many users and which page versions, so a form is retired after a week with none; and the
sends to the printer, one line each with its time, the configuration's filament and
profile it was sliced with ("name not known" for a slice of a page of before), the plate's
filament profile by its short name (for G-Flex PETG, "Generic PETG", the catalog filament it
prints with), the spool PenguinSlicer preselected, the spool sent, whether the
user changed it and how the send was answered, then how many sends there were and how many
were changed, so that how often the preselection is wrong is one command (a slot is named as
the printer counts it, from 0, which the report says under its heading). A send whose choice
the relay could not work out reads "choice not known", counts as neither changed nor
unchanged, and the last line says how many there were. The log bucket
keeps ninety days, so the count of calls to Onshape starts at the oldest day it still holds,
and the report says which day that is. A regular look at the errors users meet reads
Sentry first, through commands kept in the repository, then the slicing figures here: about
once a day while the owner works, an agent offers to run it, judges each fault a fault of the
service, a mistake of a user that clearer words could have prevented, or expected, marks
resolved in Sentry each one whose fix has shipped, and records what was done about each in a
ledger kept in the repository, with nothing in it that names a person, a document or a
machine. The same command reads the folder that
stands for the log bucket on one machine, which is how it is tested. The form of a line is
in [the architecture](../docs/architecture.md#reading-what-happened).

### What a deploy or a crash loses from the log

Every line lost from the log bucket is still in Railway's log view for its seven days,
since every component also writes each line there at once. From the log bucket:

- **A deploy of the front server loses no line and writes none twice.** A stopping front
  server writes what it has gathered, and the slice service keeps its lines until they are
  asked for, so the new front server goes on from where the old one stopped; in the seconds
  both are alive, only the one that moves the gathering's position keeps the lines.
- **A crash of the front server loses up to the last minute of lines,** of every
  component: those it held for the minute's file and had not yet written.
- **A deploy of the slice container loses no line,** as the next section says.
- **A crash of the slice container loses at most five seconds of its lines,** those
  written since the last gathering.
- **A crash of Orca loses nothing.** The slice service is a separate process that goes on
  running, writes the failure, and its lines are gathered as any others.

#### The slice service's last lines at a deploy

A slice service asked to stop, once its sliced files are collected, waits until the front
server has received every line it wrote, and only then exits. The front server gathers
every five seconds and, when a slice service says it is stopping, asks again at once, which
tells the slice service that its lines are received; so the wait is at most about five
seconds, and a deploy of the slice container takes about that much longer. The wait is
bounded at ten seconds, so that a front server down at that moment cannot hold up the
deploy; past the bound, the lines not gathered are in Railway's log view only. The whole
of it is in [the architecture](../docs/architecture.md#the-slice-services-lines-at-a-deploy),
and the slice service's half in
[its guide](../slice/README.md#the-log).

That a deploy which updates both containers loses no line in practice is tested on the
hosted service in phase 3, which also measures how long Railway lets a stopping container
run; the slice service's wait of at most ten seconds must fit inside it.

## The limits that matter

Each figure, what it protects and where it comes from. "The design's choice" means a
figure this design sets, which nobody else imposes and which has not been measured.
"This guide's proposal" marks three figures that this guide puts forward and that have
not been ruled on; they are explained under
[How many users at once](#how-many-users-at-once-and-what-happens-when-the-threads-run-out).
A figure that is a length of time is checked by a test with a clock the test moves, so no
test waits; the last column is filled only where the check is something else. The
limits of the relay (how long it holds an idle connector's request, how many pairing
codes may be offered a minute) are in
[printer delivery's guide](../delivery/README.md#how-well-it-must-do-it), and how long
the page keeps retrying is in
[the wizard's guide](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached).

| Limit | Figure | What it protects | Where it comes from | Checked otherwise than by a moved clock |
|---|---|---|---|---|
| Threads serving requests | 100 | The front server's memory, and a known ceiling on what it does at once | The design's choice | The once-a-minute log line |
| Idle connectors served | About fifty | Room left for users' requests | This guide's proposal, within the 100 threads | A test that holds that many open; the same log line |
| Pages following a slice job or a print at once | Forty | A user's request finding a free thread | This guide's proposal, within the 100 threads | The same test and log line |
| Progress streams one user may hold | Four | One user not taking every thread | This guide's proposal | A test with a fifth stream |
| One part | At most 7.5 MB, which holds a binary STL of the most triangles a part may have, 157,284 | The slice service's checks and memory | The plate configuration's contract | A test at the limit and one byte over it; one real upload |
| An Onshape group's configuration | At most 20 filaments, 20 profiles of one filament, 10 printer types for download and 256 kB stored | A configuration a person can read, and the front server's memory | The design of editing a configuration | Tests at each limit and one over |
| Saves of the configuration | 20 a minute by one user | The state bucket and the slice service's check | The same design | A test past the twentieth |
| The configuration's history | The newest 100 entries of an Onshape group, 50 lines each, about 27 MB at the very worst | The state bucket | The same design | A test past the hundredth |
| The log folder on one machine | Ninety days, and 5 GB, the oldest files removed first | A disk not filled by the printers' own messages | The ninety days are the design's choice; the 5 GB is proposed | A test that fills a folder past each |
| One connector's printer messages in a day | 1 GB, counted in memory and so started again at each restart | A printer or a connector gone wrong filling the log | The design of printer delivery after the first prints; the relay's limit | Printer delivery's tests |
| A sliced file | At most 50 MB; 0.08 to 14.1 MB so far | Every fetch staying inside the 100 MB Cloudflare allows one request | The design's choice; the range is measured on the plates sliced so far | A test with a larger file; the log line that records each stored file's size |
| A progress stream with nothing to report | A line at least every 15 seconds | The stream staying open, and the page's 45 seconds | Cloudflare's and Railway's limits | |
| Any one request | Closed by Railway after 15 minutes | Nothing of ours | Railway's limit | Tried on the hosted service |
| How long a sign-in lasts | Thirty days from its last use | Onshape's allowance | The design's choice | |
| The cookie's size | Under 3,800 bytes: a user's groups kept in Onshape's order while it stays under, the rest dropped | The user being able to sign in, under the browsers' 4 kB | Browsers' limit; the owner's ruling | Tests with many long-named groups and long tokens |
| What a sign-in costs | 2 calls to Onshape | The allowance of 2,500 a year | Onshape's interface | Calls counted in a test and in the log |
| The previous cookie key kept | One week | Users away briefly | The design's choice | |
| A sliced file kept | Two hours after its slice ended, or after its last print ended if later | Sending again after a print | The design's choice | |
| R2's backstop on sliced files | Three days from last stored | A file the front server failed to delete | The design's choice | Set at R2 |
| Log lines in the log bucket | Ninety days | A problem reported weeks later | The design's choice | Set at R2 |
| Gathering the slice service's lines | Every five seconds, and at once again for a slice service that is stopping | Lines lost in a crash of the slice container; how long a stopping slice service waits | The owner's ruling | |
| A stopping slice service's wait for its lines to be gathered | On one machine, at most ten seconds; hosted, none: its last lines stay in the host's own log view, kept seven days | On one machine, a stop losing no line; hosted, a deploy of the slice container held up by nothing, since the name has already moved to the new container | The slice service's interface; the hosting design | |
| Writing the log bucket | About once a minute | Lines lost in a crash of the front server | The design's choice | |
| The page's reports about itself | Six a minute from one page and thirty from one user, at most 16 kB each | The log not filling from one page | The design's choice; the figures are the builder's | A test that reports faster than the limit, and one that sends too large a report |
| Parts one user may upload | 120 a minute | The slice service's part store and checks | The builder's: a set of 25 parts uploaded again after a restart, with room to spare | A test past the limit |
| Plate configurations one user may submit | 30 a minute | The slice service's queue | The builder's | A test past the limit |
| Failed sign-ins from one address (a whole IPv6 network block counting as one) | 10 a minute | Onshape's exchange made with the app's secret; the front server's threads | The builder's, proposed for the owner | A test past the limit |
| Failed sign-ins from every address together | 100 a minute | The same, against a script using many addresses | The builder's, proposed for the owner | A test past the limit |
| The sweep of expired sliced files | Every ten minutes, and at each start | How long past its two hours a sliced file nobody asks for can exist | The builder's | |
| Any request's body | At most 7.5 MB, the size of the largest part, refused before it is read | The front server's disk and time: without it, anyone could make it take in up to a gigabyte for each request before any check | The builder's, from the part's limit | A test that states a gigabyte and sends none of it |
| Connections held open at once | 400 | The process's open files | The builder's: four times the threads | |
| A stop's wait for uploads and downloads in progress | Thirty seconds, or what is left of the stop's own bound | A user's transfer not cut by a deploy, within the time Railway gives a stopping container | The builder's: 50 MB at about 14 megabits a second | Tests of a download and an upload finishing, and of one cut at the bound |

A sentence more on each row that needs one.

**Every size a user reads** counts a kilobyte as 1,024 bytes and a megabyte as 1,048,576,
rounded up to a tenth, by the one rule every component follows: so the part's limit is
exactly 7.5 such megabytes and reads "7.5 MB", and the sliced file's limit reads "50 MB".
A Mac's Finder counts a megabyte as a million bytes, so a file the Finder calls 7.8 MB is
accepted and shown as 7.5 MB.

**The cookie's size** is kept under its line by dropping groups
([A user in very many groups](#groups-and-the-current-group)); whether Onshape's tokens
leave room for enough groups is learned in phase 3
([Whether the cookie fits](#whether-the-cookie-fits)).

**The backstop** means a file the front server failed to delete is gone within about
four days, as [Why R2's own rule cannot do this alone](#why-r2s-own-rule-cannot-do-this-alone)
explains.

**No target for time is set for the front server:** not for how long it may take to
answer, nor for the time between a slice ending and the page being told it is finished,
nor for a fetch of a sliced file by a browser or a connector. A target is set from what
the first slices on the hosted service show.

**The sweep's interval** bounds only how long past its two hours a sliced file nobody
asks for can exist; a file somebody does ask for is refused exactly on time.

**Connections held open at once** are not threads: an idle connection costs none. Past
400 the front server accepts no more until one closes, so a client that opens hundreds of
idle connections can still keep others out for a while. A limit on what one client may
open belongs in front of the service, at the host, and is phase 3's to set.

**The limits** on how fast one user may upload or submit count each signed-in user. The limits
on how fast one user or one connector may send the relay requests, from phase 5, are
printer delivery's
([its guide](../delivery/README.md#the-rate-limits)).

### How many users at once, and what happens when the threads run out

Threads are the front server's scarce resource. It serves requests with 100, and each
of these holds one for as long as it lasts:

- an idle connector's held sync, from phase 5;
- a page's open progress stream, on a slice job or, from phase 5, on a print, which
  lasts hours;
- the front server's own following of an unfinished slice job. These are counted among
  the 100 and not apart, so there is one set of threads to size and to watch. The slice
  service starts with one slice running and four allowed to wait, so they take at most
  five;
- an upload or a download in progress, and every short request for the moment it takes.

**The target, which is this guide's proposal,** is about fifty idle connectors and forty
pages following a slice job or a print at once. The sum is 50 threads for idle connectors,
40 for pages following, 5 for the front server's own following of slice jobs and 5 left
for uploads, downloads and short requests: 100. The use intended at first, a few groups
with a printer each, is far below it.

The test of the forty is harder than this sum. Until prints exist, every page follows a
slice job, and since one user holds at most four streams (below), forty pages are ten
users each following a slice job of their own: ten followings, not five. The test holds
those forty streams and ten followings on 57 threads (40 for the pages, 10 for the
followings, 7 spare) and still answers twenty short requests while they are open. Five
followings remain the most the slice service as configured gives the front server to follow
at once, so the sum of 100 stands. With the relay joined, the test of the whole target adds
fifty idle connectors' held syncs to those forty streams and ten followings, on 107 threads
(the same seven spare), still answers twenty short requests, and at the stop answers every
held sync at once; it is measured on one machine, and the front server's memory with fifty
held syncs on the hosted service is still to be measured.

**One user may hold at most four progress streams,** which is this guide's proposal as
well. Without a limit, one user with fifty tabs open would hold fifty threads; with it,
ten users with four streams each fill the forty. A fifth stream on a slice the user
does not already follow is refused, with an answer that says the user has too many open;
what that page then shows is the wizard's to design
([The fifth progress stream](#the-fifth-progress-stream)). A fifth stream on a slice the
user already follows is accepted, and closes the user's oldest stream on that slice in
its place, so that a page reconnecting at once is never refused on account of its own
dropped stream.

The three proposed figures are listed, with what depends on them, under
[The figures for users at once](#the-figures-for-users-at-once).

**When no thread is free, a request waits its turn.** The page's retrying covers the
wait: nothing for 20 seconds, then the message that the server is being slow, then
after 300 seconds that it could not be reached; a connector retries. So a front server out
of threads looks to every user, and to anyone signing in, like a server that is slow,
and the once-a-minute log line shows the threads in use so that it is seen coming.

When the number of connectors or of prints followed calls for more, the held syncs and the
progress streams can move to a small server of a different kind that holds thousands of
idle connections cheaply. That is known future work, not part of any phase.

## Security

**Who can reach it.** Anyone on the internet can send it a request; it is the only part
of PenguinSlicer of which that is true. It answers three kinds of caller: a browser
with a cookie it can read, a connector with a token the relay signed, and, for the one
request of offering a pairing code, an unpaired connector, which is rate-limited. Everyone
else gets the sign-in or a refusal, but for the printer connector's programs,
which anyone may download.

**It serves code that runs on users' computers.** The front server hands out the printer
connector's programs, which run on a computer on the same network as an Onshape group's printers.
They come only from the files its release came with; nothing a request carries changes them.
Over a plain address, one that begins `http://`, the printer connector's
programs are fetched unencrypted, so whoever can see the connection can change the code the
printer connector runs at its next start. A plain address is for a network trusted end to end, such
as a tailnet.

The sign-in is open to anyone with an Onshape account
([Who may sign in](#who-may-sign-in)). What bounds such a person is what bounds every
user: the slice service's places, which all users share; the part store's overall limit
on disk, which bounds all users' parts together with no count for one user, and the
limit on how fast one user may upload parts
([the slice service's guide](../slice/README.md#keep-each-part-once-the-part-store));
every slice bounded in memory and
time; four progress streams; and, from phase 5, wrong pairing codes limited for each
signed-in user.

**What it trusts.** Onshape's word on who a user is and which groups they are in. Its
own secrets. The contents of the state bucket, because only it and the owner can write
there. The slice service's results, with the reservation below.

**What it treats as hostile.** Everything from a browser: the cookie until it decrypts
and is in date; the current group until the cookie confirms it; what the page says
Onshape told it about the user, which can cause a new sign-in and can grant nothing; any claim about whose a thing is, which
it ignores in favour of the cookie; any changing request without the wizard's mark; and
the page's reports about itself. Uploaded parts are hostile too, but the front server
does not open them; it passes them to the slice container, which exists to contain
them. The slice container can itself call the front server over the private network,
and meets the same sign-in there as anyone else.

**What a flaw in the front server would expose.** Everything. It holds all four
secrets, so someone who took control of it could forge a sign-in as any user, forge a
connector's token, read and write every sliced file and configuration, plant a record that
starts a print, and call Onshape with the tokens of whichever users' requests pass
through it. From phase 3 those tokens open, at Onshape, a user's name, their companies
and classrooms, and their documents to read; they never open anything to write. This is
the reason the front server is kept small, opens no uploaded file, runs no Orca, and is
the one place where care is concentrated.

**What is accepted as a risk, and why.**

- A signed-in user's Onshape groups are read again after thirty days
  ([The cookie](#the-cookie-and-why-there-are-no-sessions)), since each reading spends a
  call of the allowance.
- Anyone with an Onshape account can sign in as often as they like, take the slice
  service's places and spend the allowance
  ([Who may sign in](#who-may-sign-in),
  [Sign-ins and the allowance](#sign-ins-and-the-allowance)). The log shows it.
- Inside a group there are no permissions: any user may edit the configuration, pair a
  printer connector, add or remove a printer and send a print from anywhere, and a sent print starts with nobody at
  the printer. This suits the small groups PenguinSlicer is meant for; permissions are
  known future work.
- Users of one group see each other's names, and a one-line description of the plate
  that is printing.
- A flaw in the slice service itself, as opposed to Orca, could hand the front server
  any file of up to 50 MB as a sliced file, which it would store and a printer would
  run. The front server does not inspect a sliced file.
- A sliced file the front server failed to delete, resting at R2 until the backstop
  removes it ([Why R2's own rule cannot do this alone](#why-r2s-own-rule-cannot-do-this-alone)).
- A leaked key costs every user a sign-in, or every group a pairing.
- On a shared computer, signing out of PenguinSlicer without signing out of Onshape
  leaves the next person one click from the previous user's sign-in
  ([Signing out](#signing-out)).
- Users' names and parts' names stay in the log bucket ninety days. Removing one user's
  lines on request is not designed.
- The configurations and the relay's records of printer connectors and printers in the
  state bucket have no second
  copy. If the bucket is damaged, or a hand-written document is overwritten, nothing
  restores them; a second copy is not designed.

The security of printers as a whole (the pairing code, what the state bucket can and
cannot be used for) is in [the architecture](../docs/architecture.md#security).

## When things go wrong

Every failure the front server reports is an
[error report](../contracts/error-report.md): what happened in a sentence a user
understands, what to do next, and the underlying detail kept for the log. The slice
service's and the relay's error reports are passed to the page as they came.

PenguinSlicer is a hosted service, and its sentences are those of one: a user reads what
they can do something about, and nothing of how the service works inside. No sentence
the front server writes for a user speaks of disk, files or folders, memory, a store or
bucket, a crash, a request, anything needing fixing or any part of the service by name;
those go to the log, for whoever runs PenguinSlicer. Every failure is of one of two kinds.
A failure the user can act on says what is wrong and what to change. A failure of the
service, which nothing the user changes can fix, shows every user the same two sentences:
"Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you
were doing when it happened." They give no means of reaching PenguinSlicer developers,
which a user finds from the context, and they never offer to try again; the page offers that by its own
button only where trying again can help. What went wrong is in the log, so that support
can tell each failure from any other from the log alone.

These are the front server's own.

| What happened | What the user sees | What they can do |
|---|---|---|
| The cookie is missing, unreadable or thirty days past its last use | Nothing, if they are signed in to Onshape: the page makes the trip to Onshape by itself and returns to the same step. The first time in a browser, Onshape's approval page; inside the panel, the Connect button | Nothing, or approve, or press Connect |
| Onshape refused the sign-in, the user refused Onshape's request, or the returned value was not the one sent | In place of the step: that PenguinSlicer could not sign them in with Onshape, what is specific, and that their work is kept in the browser, with the button Sign in with Onshape | Try again |
| Onshape did not answer during a sign-in | The same, saying that Onshape did not answer | Try again |
| Onshape asked PenguinSlicer to wait during a sign-in | The same, saying so, with the time, in the user's own time zone, from which signing in works again | Sign in again then |
| The browser keeps the cookie from Onshape's panel and refuses to give it | In the panel: "Your browser does not let PenguinSlicer sign in inside Onshape.", with a link that opens PenguinSlicer in its own tab | Use the tab, or allow cookies from other sites for Onshape |
| The request names no Onshape group, or one the user is not in | "That configuration is not one of yours." and "Reload the page, then try again.", when the page could not move by itself to a printer the user can still use | Reload the page |
| A changing request without the wizard's mark | Nothing, in honest use; this is the refusal of another site's attempt | Nothing |
| Another user saved the configuration first | That another user saved first, and what they changed | Make the change again |
| The Onshape group's saved configuration cannot be used | No error. The wizard works with the built-in default, with a sentence saying why the saved one could not be used | Whoever wrote the document reads what is wrong there and in the log; the next save replaces it |
| A file chosen to put back breaks a rule, or holds a value PenguinSlicer does not accept | That the file is not a PenguinSlicer configuration, or holds such a value, so nothing was put back | Choose another file, or put back a save from the History |
| An earlier save asked for is no longer kept | "That earlier configuration is no longer kept." | Choose a newer save from the History |
| A save from a screen breaks a rule the screen should have prevented | The service's two sentences | Tell PenguinSlicer developers |
| The sliced file has expired | That it has expired | Slice the plate again |
| There is no such sliced file of theirs | That it is not known | Slice the plate again |
| A sliced file larger than 50 MB reached the front server | That the plate's sliced file would be larger than 50 MB. In practice the slice service ends such a slice first, with its own sentences | Remove some instances, print them later, and slice again: the slice service's words for the same limit |
| The user already holds four progress streams | The wizard's to design | Close a tab |
| The slice service is stopping for a deploy | The slice shown as waiting, with words that the slicer is restarting | Nothing: the page submits again by itself, for up to 300 seconds |
| The slice service did not answer | Nothing at first, then that the server is being slow | Nothing: the page retries |
| The state bucket did not answer | The same | Nothing: the page retries |
| A request of the wrong form, one the front server does not offer, a sliced file asked for before it is ready, or an unexpected failure inside the front server | The service's two sentences: something went wrong inside PenguinSlicer, and to tell PenguinSlicer developers what they were doing | Tell PenguinSlicer developers; the page tries again by itself where trying again can help |

**Cancelling.** A slice cannot be cancelled by hand; a changed plate's new slice job
replaces that plate's earlier unfinished one, and the slice service stops Orca for it.
From phase 5 a cancel of a print, and once its start is allowed a stop of the print, is
passed to the relay, which writes a stop down before it answers. The front server has no long
work of its own to cancel.

**A page that goes away.** Nothing is cancelled. The slice runs to its end, bounded by
the slice service's time limit, and the front server collects the result, so a user who
closes a laptop lid finds the plate sliced on return, within the two hours.

**A restart or a deploy** is covered under
[Restarts and deploys](#restarts-and-deploys).

## How it is tested

The everyday tests of the front server use no real network, no real waiting and no
fixed network ports, and pass in any order, any number of times. That is possible
because each thing outside the front server has a stand-in the test controls.

- **Onshape** is a stand-in that answers as Onshape does and counts the calls it
  receives. No test calls Onshape, and a test fails if anything tries.
- **The slice service** is a stand-in that answers as its interface does, and lets a
  test put its events in an exact order: a slice ending just before a restart, a fetch
  failing halfway, an answer that it is stopping. Asked to stop, it waits for its lines to
  be gathered as the slice service does, for at most ten seconds of the test's clock.
- **The buckets** are the folder form, in a fresh temporary folder for each test, and for
  the tests of the R2 form a stand-in for R2 held in memory.
- **Time** is a clock the test moves. Thirty days, two hours, a minute and fifteen
  seconds each pass in an instant, and no test ever waits to see whether something has
  happened.

Rules a manager can hold the builder to:

- Every refusal, limit and change of state in this guide has a test that reaches it and
  checks what the caller sees. Every error report has a test that produces it on
  purpose, and one test walks every sentence the front server can write for a user and
  checks its words: the service's two sentences for a failure of the service, and nothing
  of the inside of the service in any other.
- Every size a user reads follows the one rule for sizes, tested at each of its
  boundaries and at each limit.
- **The everyday tests finish in seconds.** The owner ruled on Wed 2026-12-02 that 7 to
  10 seconds on one worker, as they were measured for the phase 2 review, meets the plan's
  target "finishes in seconds", so nothing is built to make them faster. Those 7 to 10
  seconds were measured at about a thousand tests; the tests have since doubled, to 2,040,
  and so has their time: on Wed 2026-12-02 at 22:40, Pacific time, on a machine lightly
  shared with other builds, they took 17 and 19 seconds on one worker and about 11 seconds
  on two. Their time on one worker on a machine with nothing else running is not measured.
- The tests that every request needs a signed-in user, that every request acting for a
  group checks the group, and that every changing request needs the wizard's mark, are
  written to discover the front server's requests by themselves, so a request added
  later cannot be forgotten.
- Each row of the table of what a restart of the front server does is a test: the front
  server is stopped at that moment and started again, and the result is checked.
- The previous version's page is run against the new front server, and the previous
  version of each container's stand-in against the new version of the other.
- The target for users at once is held open in a test: forty progress streams, the
  streams of ten users each on a slice job of their own, so ten followings beside them,
  against the stand-ins, with short requests still answered. From phase 5 the same test
  adds the fifty idle connectors.
- No log line written during the whole run contains the cookie, a token or a key; a
  test searches every line for the values the run used.
- No part's bytes are ever in the state bucket or the log bucket: every test ends by
  searching every file of its buckets, unfinished writes included, for the parts it
  uploaded.
- The folder form and the R2 form of the buckets pass the same set of tests. The
  everyday tests run the R2 form against a stand-in for R2, each of its behaviours marked as
  seen from the real R2 (in the trial of Sat 2026-12-05) or only believed; the same tests run
  against a real, empty bucket by hand, outside the everyday tests, whenever the stand-in is
  extended or there is reason to think it and R2 differ.
- A stop lets an upload and a download in progress finish, takes no request begun after
  it, and cuts what is unsent once its time is up, each over real connections.
- The records the previous release wrote are kept with the tests, one of each kind, and the
  new front server must read each of them.
- From phase 5, the front server's place for the relay's records passes the relay's own
  tests of such a place.

Beside these everyday tests, one joined suite runs the real front server and the real
slice service together on one machine, with the slice service's stand-in for Orca
([Keeping it true](../docs/architecture.md#keeping-it-true)). It is a short smoke run, about
twenty seconds as a whole, of only what real processes can show: that the real parts agree
with each other, start, and survive a stop or a restart. Every other behaviour is tested once,
in the everyday tests of the component that owns it. No test in it waits on real time: each
interval it would wait through, such as how often this server gathers the slice service's
lines, how often the page asks the printer's status or how long the page waits before it tries
again, is a setting that the run sets to a few hundredths of a second, with the relay's limits
on requests a minute raised to match, and a test that takes too long fails and says so. Over HTTP, as the wizard makes the
requests, it walks once from uploading real parts of the robot to the download; and it
kills the slice service mid-slice, stops it as a deploy does, and stops this server while a
slice ends, each time checking that nothing is lost. Beside it, one walk from upload to
download runs with the real Orca, apart from the everyday tests and under the machine's
one-Orca-at-a-time lock. In a browser with no graphics card, the real wizard as this server
serves it walks the phase from adding real parts to the download, the downloaded bytes
being the ones the slicer made and the layer preview drawing them; and an open page
following a slice signs in again after this server restarts on one machine with a new key,
coming back to the same slice. The same browser walk runs once
with the real Orca, so that a plate the page made is sliced by Orca itself. What the joining
found, where two sides read their contract differently, is in the records of the two seams:
[the front server and the slice service](../docs/orchestration/phase-2/seam-front-slice.md)
and [the wizard and the front server](../docs/orchestration/phase-2/seam-wizard-front.md).

What only the real thing can prove: how Railway behaves at a deploy; that Cloudflare
and Railway pass progress on as it is sent; that a 7.5 MB upload and a 50 MB download
pass both; what Onshape really answers, above all for an account with no company; what
Onshape tells a panel and what Chrome allows a page embedded in Onshape; and the front
server's memory under load. After each deploy, the deploy check runs against the hosted
service. The measurements only the hosted service can make (the memory while
progress streams and held syncs are open, the largest part up and a large sliced file
down through both hosts, and whether progress arrives as it is sent) are commands kept in
the repository and run by hand against the hosted address, not tests. The image itself is
checked by starting it on one machine with made-up settings, against stand-ins for R2 and
for the slice service.

## What is built in which phase

The phases are the plan's.

**Built,** the whole of phase 2 but the previous-release tests (below):

- the front server as a project of its own, started by one command on one machine, with
  every setting read and checked at start, so that a setting of the wrong form, or a
  missing key, stops the start with a line in the log that names the setting and never
  shows a secret (from phase 3 a missing Onshape or bucket credential instead starts the
  stated reduced form);
- its everyday tests, with a clock the tests move, a stand-in for the slice service that
  answers exactly as the slice service's written interface and its examples say, and a
  stand-in for Onshape that counts every call; the tests reach nothing beyond the machine
  itself and fail if any code waits on the real clock;
- a folder standing for each bucket, which reads and writes files whole or in pieces, writes
  a file only if it has not changed since it was read or only if it does not yet exist,
  and never leaves half a file behind; every record written to the state bucket carries
  the number of its format, and a record of a format the front server does not know is
  refused and said in the log;
- the rules for every request: every failure answered with an error report, a request the
  front server does not offer or cannot read refused with its own report, an unexpected
  failure answered so that the page tries again while the full account of it goes to the
  log, every answer marked as not to be kept except the page files, and the version on
  every answer, except the few the web server gives itself to a request so malformed it
  never reaches the front server's code, which the page already treats as an answer to
  retry quietly;
- the log's writer: every line the front server writes, its own and those it writes for the
  page, at once on standard output (the lines it gathers from the slice service are already
  in the slice service's own output and are not printed twice) and, about once a minute,
  one new file for all the lines kept, in folders by year, month and day; a log that cannot
  be written keeps its lines for the next minute and never changes an answer, and no value
  in a line can make writing it fail;
- the development identity and the cookie, with one cookie key: a browser arriving with no
  sign-in is signed in as the made-up user at once and sent back where it was going; the
  cookie is encrypted and authenticated, lasts thirty days from its last use and is moved on
  at most once a day; on one machine with no cookie key given, a key is made at start and
  kept in memory, so a restart costs the page one quick trip;
- serving the wizard's pages: the page with its version in it, its code only to a signed-in
  browser, both read once at start, and the content security policy on the page;
- telling the page the user's name and the names of their groups, and the check of the
  current group against the cookie on every request that acts for a group;
- the configuration: the built-in default, reading a group's own document, the default
  served in place of an invalid one with a line in the log saying which rule it breaks and
  where, and the conditional write, which recognises its own repeat;
- passing the list of settings and the profile catalog's names from the slice service to
  the wizard, compressed when the browser accepts it;
- the user key, taken from the cookie alone and sent with every request about a part or a
  slice job, so that nothing the browser sends can name another user;
- uploading a part: passed to the slice service as it arrives, in small pieces and never
  held whole, with its units label and without a byte changed; one over 7.5 MB refused with
  the slice service's own sentence before anything is sent on; and at most 120 uploads a
  minute for each user, past which the page is told to try again a little later;
- submitting a plate configuration: passed unchanged, with each plate's id and each
  submission's value, and every refusal of the slice service passed back as it came, the
  answer that the slicer is restarting among them and never turned into "busy"; one over
  1 MB refused before it is read; at most 30 submissions a minute for each user; the
  current group noted beside the slice job, in the state bucket;
- following every slice job to its end, page or no page, on one connection to the slice
  service however many pages watch it: each progress report passed on once, a connection
  that closes opened again after waits growing from one second to a minute, and, when the
  slice is done, the sliced file and its summary fetched, stored in the state bucket (the
  file first, its record last), the slice service told it may delete its copy, and only then
  the page told the slice is finished; a step that fails is tried again from where it
  failed, and the page meanwhile sees the slice as still running; a sliced file over 50 MB
  is not stored and the page is told the slice failed, with a sentence of the front
  server's own; a sliced file gone from the slice service before it could be stored makes
  the page slice again. Each following runs on a thread of its own, counted among the 100, the web
  server serving with one fewer while it lasts;
- answering a page that comes back, with each of the seven answers: the state bucket is
  looked in first and the slice service asked only when it holds no answer, so a finished
  slice is answered after the slice service has forgotten it; a slice job that a front
  server started since its submission does not yet follow is followed from that moment;
  a slice job of another user, or an id that cannot be one, is answered as unknown and the
  attempt written to the log;
- the progress streams: the version and the latest report at once, then each new report
  once, a line that means nothing after fifteen seconds of quiet, and the stream closed
  after the slice's last report; four at most for one user, the fifth refused before it
  starts. A user at the four who opens a stream on a slice they already follow has their
  oldest stream on that slice closed to make room, so a page reconnecting at once is not
  refused on account of its own dropped stream; below the four nothing is closed, so
  several tabs can follow one slice. Five tabs on one slice still running close each
  other's streams in turn, each reopening its own, until the slice ends: none is refused,
  and each sees the slice's progress, with a reconnection now and then. A stream whose page has gone leaves the count as soon
  as a write to it fails;
- the sliced file's details, with the moment it expires and the seconds to it, and the
  sliced file itself, passed from the state bucket in pieces and never held whole, also to
  a plain link that names the group;
- the two-hour rule: a sliced file served until two hours after its slice ended and
  refused as expired from that second, when it is deleted; the sweep, at start and every
  ten minutes, which deletes every sliced file due and the records nobody can use any more;
  and the once-a-minute line in the log on how full the front server is;
- collecting at start: the front server asks the slice service for its slice jobs until it
  answers, answering requests meanwhile, follows the unfinished ones again with the group
  each was submitted for, and stores every finished one whose sliced file it had not yet
  stored, counting its two hours from when the slice service says it ended; a finished one
  already stored is not fetched again, and one whose sliced file has expired is never
  stored again;
- the log's gathering of the slice service's lines every five seconds, each with the group
  its slice was submitted for added, none gathered twice, even across a restart of either
  component, and asked again at once from a slice service that is stopping, so that it
  exits with every line gathered; and the page's reports about itself, one line each with
  only the fields the contract lists, at most six a minute from one page and thirty from
  one user, and at most 16 kB each;
- the sentences of a hosted service: every failure of the service shown with the service's
  two sentences and told apart in the log, nothing of the inside of the service in any
  sentence a user reads, and every size a user reads in kilobytes of 1,024 bytes and
  megabytes of 1,048,576;
- a user in very many groups signed in with the groups that fit in the cookie, in
  Onshape's order, the rest dropped and said in the log;
- the tests across the whole: each row of the table of what a restart does, as far as phase
  2 has them; forty progress streams held open with short requests still answered, and a
  request that finds every thread busy served as soon as one is free; no secret in any
  log line or answer, and no part's bytes in either bucket, searched after every everyday
  test; and no everyday test reaching a component's fixed port;
- at a stop, a sliced file being stored let finish for up to ten seconds, and whatever a
  stop or a kill cut short removed by the sweep; a request's body larger than the largest
  part refused before it is read, with the refusal its own request gives.

**Built of phase 5,** the first nine steps against a stand-in for the relay, since printer
delivery's relay was built at the same time, and then the relay joined (below):

- the stand-in itself, which answers each of the relay's calls exactly as the written seam
  between the two and its example answers say, and which the tests hold to that text, so
  that a stand-in drifting from the real relay fails a test rather than hiding a mismatch;
- the place for the relay's records: the state bucket (a folder on one machine), each record
  written whole or only if it has not changed, every failure of the bucket told to the relay
  in the relay's own terms; the relay may reach only its own part of the bucket, so no fault
  of the relay can read or overwrite the configurations or the sliced files' records;
- the relay's secret key: read at start, never shown, and without it the front server does
  not start, except on one machine with the development identity, where a key is made at
  start and kept in memory, so a restart there means pairing each connector again; the relay
  made at start with what it needs, started before the first request is served, and stopped
  first when the front server is asked to stop, a failure of its stop never keeping the
  front server's own stop from finishing; a relay that fails to start stops the front
  server's start, with the failure in the log, since a front server serving pages but no
  printer would hide the fault, and hosted, a deploy that cannot start leaves the previous
  front server serving;
- letting the connectors' requests in: every request under the relay's own paths goes to the
  relay as it arrived, with no sign-in and none of the rules for a page's requests; the one
  limit of the front server's own it meets is the bound on every request's body (about
  7.5 MB, over a hundred times the most the relay itself takes, 64 kB), so that nobody can
  make the web server store gigabytes on disk: a larger body, which no connector sends, is
  refused unread and never reaches the relay. Its answer goes back as the relay gave it, with only the version and the mark not to keep it
  added; the client's address the relay sees is the connection's own, never what a client
  claims;
- the page's printer requests: each passed to the relay with the signed-in user and the
  checked current group, never the cookie, and the relay's answer passed back as it came; a
  print that is not the user's, or that the relay does not know, answered alike as unknown;
  the relay's store not answering told to the page as a quiet retry; a request of the wrong
  form refused before the relay sees it; and no limit of the front server's own, since the
  relay counts the page's limits;
- each plate's one-line description, written from the plate as it is submitted and kept
  with its sliced file (a plate sliced before this was built is described by its count of
  instances), and the fingerprint of each sliced file, worked out as the file is stored so
  that a send never reads the whole file again;
- a send's own checks: only the user's own sliced file, finished, stored and not expired,
  can be sent, whichever of the user's configurations it was sliced in; anything else is
  refused before the relay sees it, another user's with "unknown". A send that is
  not a repeat stores the file afresh, so the backstop's three days count from it; a repeat
  while its print is under way writes nothing;
- the second half of the sliced file's rule, wherever the front server decides whether a
  file has expired (its details, a request for it, a send, the sweep): a file a print still
  uses is never expired and its details name no moment, and once the print ends the two
  hours count from that end if it is later than the slice's. When the relay cannot say, the
  file is kept and served, since refusing it could cut off a print. The relay reads a sliced
  file for the connector through the front server, in pieces, refused only when the file is
  already gone and never by the two hours, since the relay only reads it for a print not yet
  ended; the message of an expired file names both halves of the rule;
- a print's progress stream, built like a slice's (the version, the latest report at once,
  each new report once, the quiet line every fifteen seconds, closed after the last report
  or when the relay stops), counted with the slice streams toward the four a user may hold;
- the relay's log lines and what the connectors report about themselves: each written at once,
  on standard output and in the minute's file, with every other component's lines, exactly
  in the form the written seam gives and with the front server's own time beside the
  connector's; the relay can write only as itself or as a connector, never as the front server,
  the slice service or the page; and whatever the relay hands over, a field that only a
  secret could fill (a token, a pairing code, an access code, a download address, a key) is
  written as withheld, and so is the relay's own secret key wherever it appears in the line,
  in its event, a field's name or any value, whether handed over as its bytes or written
  in hexadecimal or base64, with the line saying where; two fields that withholding would
  give one name are both kept, the changed one under a numbered name. That guard is
  narrow on purpose: a secret in any other form, such as a connector's token in a field of
  another name or inside a sentence, is written as given, so keeping secrets out of its
  lines stays the relay's own duty. The everyday tests' search for secrets
  now also looks for every pairing code a page typed and every connector's token that reached
  the relay;
- the tests of each row of the restart tables that concerns a print, for the front server's
  half: the relay's records and the sliced files survive the restart in the state bucket, a
  file being printed is kept by the sweep at the new start, a page's print stream is closed
  and opens again, and a print needs no slicer.

**Built of phase 5, the last step:** printer delivery's real relay joined to the front
server, which its command now runs, tested against the simulated printer only; nothing has
met the H2S. Joined:

- the front server's place for the relay's records passes printer delivery's own tests of
  such a place, every one;
- a walk, in the everyday tests, from a connector offering its code to a finished print,
  through the front server, the connector's fetch of the sliced file being its exact bytes;
- a stop answers the connectors' syncs the relay is holding and sends those answers before it
  closes any connection, for at most five seconds, so that each connector learns at once that
  the front server is stopping and comes back to the next one; fifty idle connectors' held
  syncs beside forty progress streams, with short requests still answered and every held
  sync answered at the stop, on 107 threads, because the test's forty pages are ten users
  each following a slice job, so ten followings rather than the three the sum of 100
  counts ([How many users at once](#how-many-users-at-once-and-what-happens-when-the-threads-run-out));
- and, outside the everyday tests, the four processes together on one machine: the real
  front server running the relay, the real slice service with its stand-in for Orca, the
  real connector and the simulated printer, each started by its own command. In the browser, a
  user pairs from the code the connector shows, and a plate is sliced, sent and followed to a
  finished print; and this server is restarted while a print runs, the print going on and the
  page's stream coming back. Over HTTP, the connector's reports about itself reach the log
  folder, one connector's story readable from the log alone, with no secret in any line.
  Every refusal, cancel, restart and report of the relay and the connector is tested once, in
  printer delivery's everyday tests, and this server's side of each in its own, against the
  real relay. The joined test of a connector of the previous version against
  the real front server was retired with the connector's rename, since the names on the
  wire changed with no old form kept and no version had been released. Old and new
  together are tested again with abilities
  ([the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
  "Old and new together"): a connector that lists no abilities stands for an older
  connector across the two halves of printer delivery, and is shown to pair and to be called
  out of date, given no printer and no work by the relay of several printers; a copy of the
  printer connector as released is shown, against that relay, to keep its token, harm no
  print and wait for a restart; the front server is shown to pass each half's list of
  abilities to the other unchanged.

**Printer delivery after the first prints at the H2S**
([the design](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
[its implementation plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md)).
Built of the front server's part, and joined against the simulated printer: the printer's
own messages kept in the log folder and not printed, the setting that turns them off, and
the log folder kept to ninety days and within a size ([The log](#the-log)); and the printer
connector's file and its code handed out to anyone who asks, so that setting it up is a
download and two short commands, the file run with uv against the real front server in a
joined test of its own, which needs the public Python package index and so is not one of
the everyday joined tests ([Running the relay](#running-the-relay-from-phase-5)). Built
since, and held against the real relay: the printer's status carrying the stages the printer
was seen in, this print's figures, the printer's fault in its own words and a print of the
group sent by another user; stopping a print from the page; what the plate needs, read from
the sliced file's summary and handed to the relay with each send and with each ask of the
printer's status for that plate, so that a plate sliced for another nozzle is refused; and
the filament source a user chose carried with the send, a malformed one refused before it
reaches the relay. The words of the printer's example files say "the printer connector".
Since the first real print on the H2S, the printer's status and a print's progress also say
when the printer is still preparing the print (homing, levelling, calibrating) rather than
printing its layers, and give the layer and time the printer sends from the first step of
that preparation; the front server passes this on from the relay unchanged. A page loaded
before that change, meeting the new "preparing", shows the printer's icon as not yet known
and the print card's step under Sending until it reloads itself, which it does within two
minutes of the user's last touch.

**Built of phase 5 since:** the command that lists the connectors still to be given a new
token after the relay's secret key is replaced ([Secrets](#secrets)), and the warning a
front server with the development identity gives when it listens on more than the machine
itself ([The development identity](#the-development-identity)); and the front server's half
of [a printer that cannot be connected to](#a-printer-that-cannot-be-connected-to).

**Built Wed 2026-12-16: errors and long work in Sentry**
([What reaches Sentry](#what-reaches-sentry)), tested against stand-ins for Sentry only, with
nothing yet sent to the real one:

- the front server's sending to Sentry, for itself, the relay, the page and the printer
  connector: every kind of line given its place (an error, a log line, or nothing), with a
  test that fails on any line without one; the one place where everything sent is built and
  checked, keeping out the inside of users' documents, secrets, whole serial numbers and
  network addresses; a fault sent once and heard again after a quiet week, a deploy or a week
  standing; the limits on errors for a sweep, a connector and a day, and the day ceilings on
  lines; the record of what was sent, kept in the state bucket; Sentry's library started so
  that it sends nothing by itself; and a command that sends one marked test error and line;
- the new lines: a slice job accepted with its group, user and profile's name; a slice job
  lost with its slice service, said once; sign-in failing for everyone; the failure check
  every minute, with its list in the report of the joints and in the deploy check; slow
  requests and summaries of request times; the early warnings; and each sweep's start,
  progress and end;
- the stop marked in the record of the front server at work, and a crash said when the next
  front server starts ([Two front servers at once](#two-front-servers-at-once));
- the log command's reports of errors and of slices near a limit retired, read in Sentry
  instead, and the log's lines picked out by error code and by incident id;
- the site's small icon and the file for search engines, both with no sign-in.

What is left is the calibration run against the real Sentry, and moving the slow-request
thresholds once two weeks of summaries exist. The page and the printer connector are
unchanged: neither talks to Sentry.

**Built of phase 3,** against a stand-in for Onshape, since there was not yet an Onshape app
of PenguinSlicer's own to try it with:

- signing in with Onshape outside Onshape: the trip with its random value, checked when the
  browser comes back and good for ten minutes and one use; the three permissions, and none to
  write; the user and their companies and classrooms read at every sign-in, a user in none
  being a group of one; the failed sign-in page for each way a trip fails, with one button,
  Sign in with Onshape, back to the same step; the thirty days extended by use, as before;
- every call to Onshape written to the log, one line each, so the year's calls can be
  counted;
- signing out and the signed-out page;
- the second cookie key, a cookie read with the previous key being written again with the
  current one and its use logged, and the written steps for replacing the cookie key and the
  Onshape app's secret;
- the defences against requests from other sites in the hosted service: the wizard's mark and
  the front server's own address on every request that changes something, no answer
  readable by another site, and only Onshape allowed to show a page in a frame;
- the refusal to start with the development identity on Railway, and the test that no
  command in the repository that starts the hosted front server turns it on;
- a calibration run of the stand-in for Onshape: one command, run by hand once the app's
  credentials exist, that makes one real sign-in and records what Onshape answered (the
  names and kinds of its fields, the tokens' lengths, the cookie's resulting size, the calls
  made), never a token or anything that names a person. The stand-in says, for each thing it
  does, whether it was seen from the real Onshape (by PenguinCAM's working code or Onshape's
  documentation) or is only believed, and the calibration run is how the believed ones are
  checked.

The pages for people who use PenguinSlicer, which anyone may open without signing in, are the
documentation site, built with the user documentation
([The documentation site](#the-documentation-site)); the addresses phase 3 gave the first of
them are redirects to it.

The plain pages (the failed sign-in page and the signed-out page) are not
yet in the wizard's look: they carry the name PenguinSlicer as a heading, their sentences
and their button, unstyled.

What the joining found between the front server and the relay is in its record, and each
mismatch was settled on the side that departed from the written seam. Hosted, the client's
address is the one Railway's edge writes, never Cloudflare's report (built in phase 3,
[How the host runs it](#how-the-host-runs-it)).

Measured while building: the cookie of a user in sixty groups with names of 80
characters would be about ten kilobytes, more than a browser keeps; with the groups capped
by the cookie's size such a user keeps the first twenty and signs in
([A user in very many groups](#groups-and-the-current-group)). How long real tokens are is
still to be learned ([Whether the cookie fits](#whether-the-cookie-fits)).

Two things learned while building the upload: the web server underneath receives a whole
request before the front server's code sees it, keeping a large one in a temporary file
rather than in memory, so a body of up to 7.5 MB, a part or anything else, crosses the
network and lands in that file before the front server's own checks see it; a larger one
is refused by its stated size alone, before any of it is read; and when the slice ended is taken as the moment the front server heard that it
was done, which is a moment after the slice service's own end (up to half a minute after,
when the front server's connection to the slice service had just to be opened again), and
is what the two hours count from.

**Phase 2: one machine, no Onshape, no printer.** The front server runs beside one
slice service on one machine, with the development identity and a folder for each
bucket. Everything of this phase is built, the joined suite's two halves included
([How it is tested](#how-it-is-tested)), but for one kind of test: the tests that run the previous version's page and the previous slice service against the
new front server start with the second release, since before it there is no previous
version to run.

**Phase 3: hosted.** First, before anything else of this phase,
[what Railway does at a deploy](#what-railway-does-at-a-deploy) is tried. Then:

- the front server in its own container at the hosted address, calling the slice
  container over the private network (built: its image, the port and health address
  Railway asks, the client's address behind Railway's edge and the public scheme; Railway's and
  Cloudflare's own settings are not the front server's);
- the two buckets at R2 (built and tested against a stand-in for R2, the run against a real
  bucket ready but not yet made), with the three-day backstop and the ninety days for the
  log, which are rules set at R2;
- signing in with Onshape outside Onshape: the trip that returns to the same step, the
  three permissions, the thirty days extended by use, every call counted, and signing out;
- the defences against requests from other sites;
- the second cookie key, and the written procedure for replacing each secret;
- the test that a record written by the previous front server is read by the new one, from
  the first release after the one that wrote it (built as far as it can be before a second
  release: one record of each kind, kept in the first release's form, read by the new front
  server);
- finishing work in flight when asked to stop (built);
- two front servers alive at once at a deploy, only the newest doing background work and
  everything both may write harmless twice (built,
  [Two front servers at once](#two-front-servers-at-once));
- after a stopping slice service, the request made once more on a new connection, for the
  requests that can be made twice without harm (built);
- the refusal to start with the development identity on Railway or on an HTTPS address
  (built);
- the limit on failed sign-ins (built);
- the command that reads the log bucket (built), the front server's report of its own
  joints, and the deploy check that reads it and no bucket (built; it runs as the last step
  of each deploy, and a failed step ends the deploy failing); the check of the owner's
  credential for the buckets before anything is given to the host (built);
- the measurements only the hosted service can make, as commands run by hand (built, not yet
  run).

**Phase 4: inside Onshape.** The panel uses the same sign-in and the same requests,
designed in [the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md).
The front server's half is built and tested against a stand-in for Onshape only, not yet
joined with the page's half nor used in real Onshape: the Connect page and the small
window's last page; the framing rule for every Onshape host; the record of every load of
the panel; making the sign-in again when Onshape names a different person; renewing the tokens; a click in Onshape
turned into a part; the page's lines; and the log's report of a page's story, with the
downloads after an export's redirect counted apart in the year's calls. What only real
Onshape and real Chrome can show is listed under
[About Onshape and Chrome](#about-onshape-and-chrome). The owner first used the panel in
real Onshape on Sun 2026-12-06, where a click in a Part Studio and in an ordinary Assembly
worked end to end. What that use showed is built since, against the stand-in: the one retry
policy's waits, a click's failing request made once, the second way to a part of an
assembly whose definition Onshape cannot give, an instance's name with a slash, the
sign-in checked when the panel opens with the renewal sent as PenguinCAM sends it, and the
stand-in marked by what was seen
([the design of that day](../docs/specs/2026-12-06-phase-4-after-first-use-design.md)).

**Phase 5: the real printer.** The front server's half is built, as the two lists above
say, and joined against the simulated printer only. What remains of the phase for the
front server is what only the session at the H2S and the hosted front server can show: a
connector on another computer reaching the relay, the held wait and a print's progress
stream through Cloudflare and Railway, the client's address as Railway's edge writes it, and
the memory of fifty held syncs
([The front server's memory](#the-front-servers-memory)). The command that prints the
connectors still to be given a new token after the relay's secret key is replaced is built
([Secrets](#secrets)).

**Before other Onshape groups, stage 1.** Built on Thu 2026-12-17 from
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
and shipped the same day: the configuration as an Onshape group's differences from the built-in
default, read by pages of now while pages of before keep the old form; the move of an old
document to the new form, once, with the old document kept untouched; saving, with its
repeat, its limits and the slice service's check without a printer; the history with
PenguinSlicer's own entries and Download; putting back a file; the Settings step's check;
the list of settings' new form and the catalog passed to the page; the count of requests of
pages of before; the slice's line naming the configuration's filament and profile, and the
sends report naming them; and the command that copies a profile into the built-in default.
All of it is tested against a stand-in for the slice service, and the real front server and
the real slice service were run together on the new list of settings, the new configuration
and the catalog, slicing G-Flex PETG to the same filament id as before. The pages that save,
put back and download came with stages 2 and 3. Believed until production shows it: the first
real conversion, and whether the owner's own Onshape group has an old document at all.

**Before other Onshape groups, stage 2.** Built on Thu 2026-12-17 from the same plan, and
shipped Sat 2026-12-19: the front server's part of several printers for one Onshape group
([Several printers](#several-printers)). The page lists the Onshape group's printers and
printer connectors in one request, pairs, renames and removes a printer connector, adds,
changes and removes a printer, fetches a printer's serial number, IP address and access code
for its screen, and names the printer each send goes to; each request is checked before the
relay sees it. Pages loaded before the update keep their request for one printer's status,
counted until it can be retired, and their old pairing is refused. A printer's serial number,
IP address and access code are kept out of every log line and everything sent to Sentry, and
the printer connector's reports that may name a printer's IP address or serial number are
kept off the hosted service's own output. Each change of printers is written to the Onshape
group's history; a plate sliced for another printer type is refused at the send; the page's
notes of several printers are written; and the documentation of other Bambu Lab models is
served. All of it is tested against a stand-in for the relay and with the real relay, and
joined on one machine: in a browser, a printer connector paired and a printer added from the
Printers section, a second simulated printer added to the same printer connector and sent a
plate while the first prints. Believed until real use shows it: every Bambu Lab model but
the H2S, and a printer connector of before meeting the new relay across the deploy, shown
only against a copy of its code.

**Before other Onshape groups, stage 3.** Built on Sun 2026-12-20 from the same plan, and not
yet shipped: the page's screens that edit filaments and profiles, and its History, which call
only what stage 1 shipped. The front server gains two notes from the page, how a file chooser
ended when a user puts a configuration back from a file and which History entry a user pressed
Download for, and takes the day alone that the file of
one of PenguinSlicer's own entries carries. The History's save, its list, a file downloaded
from it and put back through the real front server are joined on one machine in a browser.
Believed until real use shows it: the file chooser and Download inside real Onshape's panel.
The notes show the chooser and a Download's press at their first use there; whether the file then
reached the user's computer only the user sees.

**The user documentation.** Built on Mon 2026-12-21 from
[its build plan](../docs/plans/2026-12-21-documentation-plan.md), and shipped that day: the
documentation site with its contents page, its 24 other pages, its stylesheet and its 41
pictures; the page for a missing address; the four old guide pages' addresses as permanent
redirects; the help overlay's two help lines on a limit of their own; the lines of the pages served
and their hourly limit; and the deploy check's reading of the site. The front server's suite
holds every page to its sources and runs the whole documentation check; the joined suite opens
a page from the wizard's help link in a real browser and sees the page's policy let its
stylesheet and pictures load. Believed until real use shows it: the help overlay's link opening
its new tab from inside real Onshape's panel, which the log will show at its first use.

**Choosing a printer.** Built on Fri 2027-01-01 from
[its plan](../docs/plans/2027-01-01-printer-choice-plan.md), and not yet shipped: every
user's Only me, the printers of all of a user's configurations in one answer, the printer a
user last sent to, a sliced file sent from any of the user's configurations, a printer
connector moved to another configuration, and the groups read again after thirty days. It is
built against the stand-ins for the relay and for Onshape. The printer connector's move is
printer delivery's, tested in its own suite. A page loaded before it is answered as before.

**Claude prints.** Built on Sat 2027-01-02 from
[its design](../docs/specs/2027-01-01-claude-prints-design.md), and not yet shipped: the sign-in and
connecting by a code, the address for Claude with its tools, the plate engine's process, the files, the following of
a print, the clearing up, and requests made for a user without a cookie ([Claude](#claude)). All of it is tested
against a stand-in for Claude. Believed until the first real conversation shows it: everything Claude itself
does.

In no phase: permissions inside an Onshape group, the different kind of server for many
connections, and something outside the host that watches the service.

## What is undecided or unmeasured

What remains is what only the real host, real Onshape or real Chrome can show, and
five points that the design leaves open, one of which is three figures this guide
proposes. Each item says what is to be learned or settled, why it matters and what
decision depends on it.

### About the host

#### What Railway does at a deploy

Learned in the phase 3 trials, Sat 2026-12-05
([the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md#what-a-deploy-does)):
Railway starts the new container before it
stops the old one, moves the address once the new one answers its health check, tells the
old one to stop within three seconds after that, and gives it its draining time (45 seconds
for the front server, set by the hosting) before killing it; a new container that cannot
start never takes over. So there is no pause, and two front servers are alive at once for
the draining time, which [Two front servers at once](#two-front-servers-at-once) covers.
A trial service deployed the same way lost no request, and a progress stream open on the
old container ran on until its kill and then ended cleanly. Whether a deploy touches the
front server at all is the deploy command's choice, by the folders a release changed. Still
to be seen on the real service: an upload and a held sync through the hosted address across
a deploy of the front server itself.

#### Whether progress arrives as it is sent

To be learned: whether Cloudflare and Railway pass a progress stream on without holding
it back to send in batches, which neither promises. Why it matters: if either holds it,
progress would arrive in lumps or not until the end. What depends on it: the fallback,
which is designed. The page asks for the latest progress report every second or two,
using the same request a returning page uses; the user sees progress up to two seconds
late, and the front server answers a short request every second or two for each
watching page instead of holding one connection open. This guide owns the item for all
four guides; printer delivery's adds what asking would cost against its limits on the
rate of requests
([Progress streams through Cloudflare and Railway](../delivery/README.md#progress-streams-through-cloudflare-and-railway)).

#### Railway's limit on one request

To be learned: the largest request Railway passes, which its documents do not state,
and whether Cloudflare's 100 MB applies to a file coming down as it does to one going
up. Why it matters: a part may be 7.5 MB going up and a sliced file 50 MB coming down.
What depends on it: if either limit proves lower, the limit on a sliced file comes
down with it; a lower limit on a part has no fallback, and sending a part in pieces
would be new design in the wizard, the front server and the slice service.

#### The front server's memory

To be learned: the memory the front server holds at rest and at its target of fifty
held syncs and forty progress streams. Why it matters: it decides the front server's
share of the bill. What depends on it: whether 100 threads and the target are safe
figures, or must come down, or the move to the different kind of server must come
sooner.

#### The cost

To be learned: the monthly bill. By Railway's published rates the two containers
together cost about $7 a month with a few slices a day, and the buckets cost cents; the
figure is the architecture's
([To confirm before building on it](../docs/architecture.md#to-confirm-before-building-on-it)).
Why it matters: the owner pays it, and anyone with an Onshape account may slice. What
depends on it: nothing in the design unless the real figure is several times larger.

#### A connector through Cloudflare

To be learned: whether Cloudflare's protection against automated clients ever
challenges a connector's requests. Why it matters: a connector cannot answer a challenge
meant for a browser, so a challenged connector receives no sends. What depends on it:
whether the connector's requests need an exception at Cloudflare. It concerns the front
server because the connector's address is the front server's. The item is printer
delivery's
([Whether Cloudflare challenges a connector](../delivery/README.md#whether-cloudflare-challenges-a-connector)).

### About Onshape and Chrome

#### What Onshape tells a panel

To be learned at the first use of the panel, from the log's line for each load: whether
Onshape tells a panel who the user is and which company the document is in, and whether
those ids are of the form the sign-in reads. It is known to give the document and the
element. Without the user, nothing tells the front server that a different person is now
signed in to Onshape at the same browser. PenguinSlicer then follows that person only
when the sign-in is next made, and until then the panel works as the previous user.
Nothing depends on the company: the printer chosen decides the group, whichever document
is open.

How a click on a whole part is reported, and what Onshape's interface answers for the
calls of a part, are believed from PenguinCAM's prototype and Onshape's documentation,
and corrected from the answers the log keeps.

#### What Chrome allows an embedded page

To be learned at the first use of the panel, in real Chrome (the front server's line for
each load says whether a cookie came): whether Chrome always sends the cookie to a
page embedded in Onshape, in particular for a user who has chosen to block cookies from
other sites and in a private window; and whether the trip to Onshape can be made inside
the panel without the user seeing it. What is known: PenguinCAM's panel works this way
in production with a cookie of the same kind, by a Connect button and a small window;
the browser's storage, where the user's parts and layout are kept, depends on the same
permission from Chrome. Why it matters: when Chrome withholds the cookie the user has to
press Connect a second time and allow it, or use a tab. What
depends on it: whether the Connect button stays or the trip becomes invisible; and, if
withholding is common, whether the panel needs a cookie that Chrome keeps separately
for PenguinSlicer inside Onshape, at the cost of a user signing in once in the panel
and once outside it.

#### Whether any Onshape account can approve the app before it is public

To be learned: whether Onshape lets every account approve an app that is not yet in its
App Store. What depends on it: if it does not, the sign-in is closed to strangers by
Onshape until the app is public, and what
[Who may sign in](#who-may-sign-in) accepts does not arise before then.

#### Which allowance the owner's account has

To be learned: which kind of account owns the app. 2,500 calls a year is Onshape's
figure for a free or education account. Why it matters: every count of calls in this
guide is set against that figure. What depends on it: the design spends so little that
only a much smaller figure would change anything. One app serves both the hosted service
and development, so a sign-in against real Onshape during development is counted with the
users' sign-ins, which is one more reason the development identity and the stand-in exist.

#### Whether renewing a token counts as a call

Seen on Sun 2026-12-06: Onshape does not count a request it answers with a failure of its
own (fifty such requests raised the count by seventeen at most). To be learned: whether
renewing Onshape's hour-long token counts against the allowance, and whether the download
an export's redirect points to does. Each renewal and each
download is a line of its own in the log, and the log's count of the year's calls gives
the downloads apart, so either answer can be read off. What depends on it: if renewing
counts, each working hour in the panel costs one call beyond the calls for parts; if the
download counts, each part costs one more.

#### What Onshape answers for an account with no company or classroom

To be learned: what Onshape returns for such an account. Why it matters: signing in is
open to anyone, so such accounts will arrive, and each is a group of one, named by the
user's own Onshape id. What depends on it: only how the sign-in recognises the case; it
must reach a group of one from whatever the answer is.

#### Replacing the Onshape app's secret

To be learned: whether the old secret stops working the moment Onshape issues a new
one, and whether, from phase 4, tokens issued under the old secret can still be
renewed. What depends on it: if the old one stops at once, sign-ins fail from then
until the front server has restarted with the new one, and the written procedure for
replacing the secret must say so; if the tokens cannot be renewed, users in the middle
of work with Onshape parts make the trip to Onshape again.

#### Whether the cookie fits

Decided: the cookie always fits for a user's groups. A browser cookie holds about 4 kB,
and this one carries the identity, the user's groups by id and name, and two tokens, all
encrypted, which adds size. A cookie that is too large is silently dropped by the browser,
so the cookie keeps the user's groups in Onshape's order for as long as it stays under
3,800 bytes and drops the rest, with a line in the log saying how many
([A user in very many groups](#groups-and-the-current-group)). Real users are in two or
three groups, which always fit; a user in more groups than fit signs in with the first
ones. The one case the cap cannot help is the first group alone passing the line, which
only very long tokens could cause: it is kept, so that a sign-in never ends with no group,
and the log says the cookie's size.

To be learned, with a real account in phase 3: how long Onshape's tokens are. Tokens of
1,000 characters each would take about 2,700 bytes of the cookie and leave room for few
groups. If they do, the next step is to take the tokens out of the cookie until phase 4
needs them, which removes most of its size; any design that keeps part of the sign-in on
the server instead would give up "no sessions" for that part. Since phase 4 follows soon
and needs the tokens, they are kept in the cookie as built; the calibration run records
their real lengths and the cookie's size before anyone else signs in.

### Left open by the design

#### The figures for users at once

Three figures are this guide's proposal and have not been ruled on: about fifty idle
connectors served, forty pages following a slice job or a print at once, and at most four
progress streams for one user. They are sized to the 100 threads: 50 + 40 + 3 for the
front server's own following of slice jobs + 7 for uploads, downloads and short
requests = 100
([How many users at once](#how-many-users-at-once-and-what-happens-when-the-threads-run-out)).
Why it matters: past the target a request waits for a free thread, which a user sees
as a slow server, and a user's fifth stream on a slice not already followed is refused,
so the figures decide when a
user first meets a limit; the use intended at first is far below all three. What depends on them: the test that holds the target
open, the refusal of a fifth stream, and what the fifth tab shows
([The fifth progress stream](#the-fifth-progress-stream)). Changing a figure changes
nothing else in the design, provided the sum stays within the 100 threads; whether 100
is itself safe waits on [The front server's memory](#the-front-servers-memory).

#### A configuration that names a profile the catalog has lost

A configuration names Orca's profiles by Orca's names, and the profile catalog belongs
to the Orca version the slice service runs. The question is who notices a configuration
that names a profile the catalog no longer has, and what a user of that group then
sees. It arises only when Orca is upgraded, because that is the only time a name can
leave the catalog. Until then the catalog does not change, so no configuration can lose
a profile, and nothing needs to notice. As designed, nothing compares the two: such a
group's slices would fail with the slice service's sentence that the profile is not
accepted. The question is settled at the first Orca upgrade; the slice service's guide
holds it from its side
([Who notices a configuration that names a profile the catalog has lost](../slice/README.md#who-notices-a-configuration-that-names-a-profile-the-catalog-has-lost)).

#### The one-line description of a plate

The description that other users of a group read while a plate prints ("8 instances of
Gusset Plate") is written either by the page, with its send, or by the front server,
from the plate configuration. The item is the wizard's, with both options
([Who writes the one-line description of a plate](../wizard/README.md#who-writes-the-one-line-description-of-a-plate)),
and its recommendation is the front server, so that another user's panel never shows
text a page made up. That recommendation is what is built: the front server writes the
description from the plate configuration when the plate is submitted, keeps it beside the
sliced file until the send, and hands it to the relay with the send; the page sends none.
The owner may overrule it.

#### The fifth progress stream

The front server refuses a user's fifth progress stream when it is on a slice the user
does not already follow (one on a slice already followed replaces the user's oldest
stream on that slice, as
[How many users at once](#how-many-users-at-once-and-what-happens-when-the-threads-run-out)
says). With a plate for each tab, a
user with several tabs slicing or following a print could meet that limit, and what the
fifth tab shows is not designed. The item is the wizard's to settle
([its guide](../wizard/README.md#open-items-of-the-other-guides-that-would-change-the-panel)).
One answer costs
the front server nothing new: the page without a stream asks for the latest progress
report by short requests, as in the fallback under
[Whether progress arrives as it is sent](#whether-progress-arrives-as-it-is-sent), and
the user sees progress up to two seconds late.
