# Running PenguinSlicer at Railway: the hosting guide

For the owner, and for anyone who has to fix PenguinSlicer where it is hosted. Written
Sat 2026-12-05, Pacific time. It says, with the exact clicks and commands, how the hosted
service is set up, deployed, checked, put back, given new secrets and read.
[The hosting design](../specs/2026-12-05-phase-3-hosting-design.md) says why it is built
this way.

## What runs where

- **One hosted environment.** PenguinSlicer runs at `https://penguinslicer.popcornpenguins.com`
  in the `production` environment of the Railway project "Popcorn Penguins", which belongs to
  a co-lead of FRC Team 6238 and also runs the Popcorn Penguins' website, PenguinCAM and two
  other services. There is no staging environment: a release goes straight to production,
  and the suites inside the container are what stands before it.
- **Two Railway services.** `penguinslicer-front` runs the front server (the wizard's pages,
  sign-in, the relay for printers). `penguinslicer-slice` runs the slice service; it has no
  public address and is called only by the front server, over Railway's private network,
  which it shares with the Railway project's other services
  ([what that lets through](../specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through)).
- **Two buckets at Cloudflare R2.** `penguinslicer-state` holds sliced files and records;
  `penguinslicer-log` holds the log, kept ninety days. A third, `penguinslicer-connector`, is the
  deploy command's alone: it keeps the programs of the printer connector that GitHub built
  ([The printer connector's programs](#the-printer-connectors-programs)).
- **Cloudflare** holds the DNS for `popcornpenguins.com` and passes requests on to Railway.
- **Sentry** keeps the errors and the lines of long work that both services send, in one
  project, `penguinslicer`, in the Sentry organisation the statbotics mirror also uses, and
  mails the owner about each new fault. The log bucket still keeps every line
  ([Sentry](#sentry)).
- **Claude, for who is let in.** The front server's image also holds Node, which runs the plate engine beside
  the front server ([Who may use Claude](#who-may-use-claude)).
- **Every setting that is not a secret** is written in one file, `deploy/settings.toml`. A
  setting changed by hand at Railway is put back the next time the setup command runs, so a
  setting is changed in that file, by pull request, and then the setup command is run. The
  setup command changes a variable without a deploy, and a deploy of a release builds only
  the services whose folders changed (`deploy/` belongs to neither), so **a changed setting
  reaches the running containers only with a deploy of every service**: run
  `python3 -m penguin_deploy setup`, then
  `python3 -m penguin_deploy deploy --commit <the commit that runs> --every-service`. The
  setup command lists, and leaves, any variable at Railway the settings file does not name.
  The DNS zone and the hosted address are also written into the commands themselves, which
  refuse a settings file naming any other.

- **The development copy** runs on one machine at `http://localhost:6238`, the second
  redirect address of the Onshape app. PenguinCAM's development server is pinned to the
  same port by its own Onshape app, so on one machine the two cannot run at the same time
  when the development copy signs in with Onshape. The Onshape calibration run
  (`make -C front onshape-calibration`) serves on that port too, and stops, saying so, when
  something already holds it.

### The PenguinSlicer Onshape app

Registered by the owner on Sat 2026-12-05, on the owner's own Onshape account. As Onshape's
page of the app shows it:

| Field | Value |
|---|---|
| Primary format | `com.popcornpenguins.penguinslicer` |
| Type | Integrated cloud app |
| Scopes | `OAuth2ReadPII`, `OAuth2Read` |
| Redirect addresses | `https://penguinslicer.popcornpenguins.com/signin/callback` and `http://localhost:6238/signin/callback` |
| Supports collaboration | No |
| OAuth URL | none |
| Admin team | none |
| Client identifier | `DGRQIKS4MU7OR7WQKI2OJAFE33FCK3M25FK3KYA=` (not a secret; its closing `=` is part of it), written in `deploy/settings.toml` as `PENGUIN_ONSHAPE_CLIENT_ID` |

Its secret is stored by the owner as `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, and given to the
front server as `PENGUIN_ONSHAPE_CLIENT_SECRET`. The front server reads only those
`PENGUIN_ONSHAPE_` names: `ONSHAPE_CLIENT_ID` and `ONSHAPE_CLIENT_SECRET` carry PenguinCAM's
credentials in the owner's shells and the agents' containers, and nothing of PenguinSlicer's
reads them.

- **The development copy** runs on one machine at `http://localhost:6238`, the second
  redirect address of the Onshape app. PenguinCAM's development server is pinned to the
  same port by its own Onshape app, so on one machine the two cannot run at the same time
  when the development copy signs in with Onshape.

Never touch the Railway project's other services, their variables, volumes or domains. The
commands in `deploy/` refuse every name but PenguinSlicer's own. The full limits on what
may be touched at Railway and at Cloudflare are in
[the notes for agents](../../CLAUDE.md#limits-at-railway-and-cloudflare).

## The commands

### What you need

Run from a checkout of the repository with Python 3.12, in the folder `deploy/`, after
`make -C front install` once (the deploy check and the credential check run in the front
server's environment, and the walk has the front server's own code make its cookie). The deploy command uploads each release with Railway's own
command-line tool, `railway`, which must be installed and on the path where it runs, as
[Railway's documentation](https://docs.railway.com/cli) says. Each command first checks that
everything it needs is there (each variable below, the tool, the front server's environment)
and stops, naming what is missing, before it changes anything.

```
cd deploy
python3 -m penguin_deploy release --pr <number>   # release a pull request
python3 -m penguin_deploy setup              # bring Railway and Cloudflare to the settings file
python3 -m penguin_deploy deploy --commit <commit of main>
python3 -m penguin_deploy check              # the deploy check alone
python3 -m penguin_deploy check-credentials  # the owner's R2 credential tried alone
python3 -m penguin_deploy r2-calibration     # an agent's calibration run of the fake of R2
python3 -m penguin_deploy walk               # the walk alone
```

`make -C deploy setup`, `make -C deploy deploy COMMIT=<commit>`, `make -C deploy check`,
`make -C deploy check-credentials`, `make -C deploy r2-calibration` and `make -C deploy walk`
do the same. The Sentry commands are listed in
[the deploy command's README](../../deploy/README.md#sentry) and used below, under
[Sentry](#sentry).

The deploy command uploads each release to Railway with Railway's own command-line tool,
`railway`, so it must be installed and on the path where the deploy command runs, as
[Railway's documentation](https://docs.railway.com/cli) says; the setup command and the
deploy check do not use it.

They read everything from the shell's environment, and ask nothing, so a GitHub workflow can
run them:

| Variable | What it is | Needed by |
|---|---|---|
| `RAILWAY_API_TOKEN` | A Railway account token of someone who is a member of the Railway project | setup, deploy, check, the walk (it reads the cookie key with it) |
| `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN` | The agents' Cloudflare token, with "Workers R2 Storage: Edit" on the account and "DNS: Edit" on the zone | setup, the R2 calibration run, reading the log; deploy, for the printer connector's programs |
| `POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID` | The Cloudflare account's id (on the account's R2 page, "Account Details") | setup, the credential check, the R2 calibration run, reading the log; deploy, for the printer connector's programs |
| `GH_TOKEN` | The agents' GitHub token: it reads the printer connector's builds and can start one, and for a release it reads the pull request and its checks and merges it | release; deploy, for the printer connector's programs |
| `PENGUINSLICER_ONSHAPE_CLIENT_SECRET` | The PenguinSlicer Onshape app's secret | setup |
| `PENGUINSLICER_R2_ACCESS_KEY_ID`, `PENGUINSLICER_R2_SECRET_ACCESS_KEY` | The R2 credential that reads and writes the two buckets, the front server's | setup, the credential check |
| `SENTRY_AUTH_TOKEN` | The agents' Sentry token, which the owner made for the organisation: it creates the project, reads its DSN, reads errors and lines and resolves issues. No service holds it | every Sentry command; setup, to read the DSN; deploy, to send its own lines and print the month's use |
| `SENTRY_ORG` (optional) | The Sentry organisation's slug | the Sentry commands, only when the token does not name it and Sentry does not list exactly one organisation for it |
| `SENTRY_HOST` (optional) | The address of Sentry's interface for the organisation, `https` with no path | the Sentry commands, only when the token does not name it and Sentry does not list exactly one organisation for it |

The deploy check and the walk need Railway's token alone: the deploy check reads no bucket and
holds no credential. A deploy needs Railway's token too, and stops without it. Without
Cloudflare's token, its account id or GitHub's token, a deploy goes on and leaves the printer
connector's programs as they are. Without `SENTRY_AUTH_TOKEN`, setup leaves each service's
DSN as it was (and ends with status 1, naming the service, when one holds none yet), and a
deploy goes on without its own Sentry lines.

`deploy/settings.toml` leaves the Sentry organisation's slug and host empty, because the
repository is public. A Sentry command finds each in `SENTRY_ORG` and `SENTRY_HOST` when they
are set, and otherwise in what `SENTRY_AUTH_TOKEN` names when it is an organisation token
(believed: not yet tried with a real one). A user token, like the one stored now, names
neither; the command then asks Sentry once which organisations the token can see, and when
Sentry lists exactly one it uses that one and its address. When Sentry lists none or
several, or cannot be asked, the command stops before changing anything, says how many it
found (naming them only when there are several), and asks for `SENTRY_ORG` and
`SENTRY_HOST`; set both in the shell and run it again.

When one is absent, the command stops and names it. On the owner's Mac, each is stored in the
Keychain with `make secret-set SCOPE=popcornpenguins NAME=<variable>` in `~/agents/control`,
and reaches an agent's container when its shell is next entered.

The Onshape app's client identifier is not a secret (every user who signs in sees it in the
address bar, and the log may show it): it is the setting `PENGUIN_ONSHAPE_CLIENT_ID` in
`deploy/settings.toml`. While it is empty there, the setup command stops and names it.

What each command answers: status 0 when done; 1 when something failed or is missing (a
deploy, a check, the walk, a secret, the tool, Railway or Cloudflare refusing); 2 when it
refused to act (a name, an argument, or a state it will not correct by itself, such as a
public domain or a TCP proxy on the slice service); 3 when the walk could not finish because
the slicer was busy with a user's slice, which is not a failure of the release; 4 when the
deploy passed, and the printer connector's programs of its commit could not be had. The setup
command's output names no secret and not the Cloudflare account's id, so it may be pasted
into a record.

**Railway's limit on requests.** A Railway token may make 1,000 requests an hour, shared by
everyone and every agent using it, and asking too often once locked the token out for forty
minutes. The commands ask for a deploy's state once every ten seconds, read how many requests
are left from each answer, and stop with a plain message when fewer than 100 are left or
Railway refuses for asking too often. Run the command again after the hour turns.

## The owner's secrets

The owner does two things by hand, once, click by click as
[the owner's steps](../orchestration/phase-3/owner-steps.md) say:

- **Registers the PenguinSlicer Onshape app** on the owner's Onshape account, with the two
  redirect addresses `https://penguinslicer.popcornpenguins.com/signin/callback` and
  `http://localhost:6238/signin/callback`; stores its secret as
  `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, and gives its client identifier, which is not a
  secret, to be written into `deploy/settings.toml` as `PENGUIN_ONSHAPE_CLIENT_ID` (done:
  [the app](#the-penguinslicer-onshape-app)).
- **Makes one R2 credential** at Cloudflare, limited to the two buckets, that reads and
  writes `penguinslicer-state` and `penguinslicer-log` (stored as
  `PENGUINSLICER_R2_ACCESS_KEY_ID` and `PENGUINSLICER_R2_SECRET_ACCESS_KEY`). The agents'
  Cloudflare token cannot make credentials, on purpose.

Before it gives Railway anything, the setup command tries that credential
(`check-credentials`): it writes one small file under `credential-check/` in each bucket and
deletes it, and prints a line per bucket, `ok` or `FAILED` with R2's answer. A credential that
fails stops the setup command with nothing given to Railway.

There is no credential of its own for reading the log: the agents read the log bucket with
keys derived from their Cloudflare token (the owner's decision of Sat 2026-12-05). That
token can also write to and empty every R2 bucket of the account and edit the zone's DNS; an
agent reading the log holds all of that. The owner accepted that cost.

Never use `ONSHAPE_CLIENT_ID` or `ONSHAPE_CLIENT_SECRET` from an agent's container's
environment: those are PenguinCAM's.

## Who may use Claude

Three settings of the front server decide what there is of
[printing with Claude](../specs/2027-01-01-claude-prints-design.md):

| Setting | Value | Without it |
|---|---|---|
| `PENGUIN_ENGINE` | The path of Node in the image, in `deploy/settings.toml` | The plate engine cannot run, and nothing of Claude is offered |
| `PENGUIN_CLAUDE_USERS` | The ids of the users let in, separated by commas, or `everyone` | Nobody is let in: there is no Claude screen and no address for Claude |
| `PENGUIN_CLAUDE_FILES` | `on`, once the listing in Claude's directory is published and its address approved there for files | Claude sends files by an upload address |

The ids identify people, so they are never written in the repository. The setup command takes them from the
variable `PENGUINSLICER_CLAUDE_USERS` of the shell it runs in, and leaves what is at Railway alone when that is not
given. To let somebody in, or take somebody off:

1. Find the person's user id in the log's line of their sign-in.
2. Run the setup command with the whole list in `PENGUINSLICER_CLAUDE_USERS`, since the value replaces the one
   before.
3. Deploy every service, as for any changed setting.

Somebody taken off is refused at Claude's next tool call after the deploy, and keeps their Claude connections on
record. Once everybody may use it, `PENGUIN_CLAUDE_USERS = "everyone"` goes into the settings file.

**To switch Claude off for everybody:**

1. If the settings file holds `PENGUIN_CLAUDE_USERS = "everyone"`, put the line under `private_variables` back in its
   place, in a pull request.
2. Run `PENGUINSLICER_CLAUDE_USERS=none make -C deploy setup`. It removes `PENGUIN_CLAUDE_USERS` at Railway and says
   `PENGUIN_CLAUDE_USERS removed`. Left empty, the variable counts as not given and changes nothing. The removal has run
   against the stand-in for Railway only: if it fails, delete the variable in Railway's dashboard, under Variables of
   `penguinslicer-front`.
3. Run `make -C deploy deploy COMMIT=<the commit that runs> ARGS=--every-service`. The front server that runs goes on
   letting people in until this deploy has replaced it.
4. Open `https://penguinslicer.popcornpenguins.com/.well-known/oauth-protected-resource/mcp`. It answers `404` once
   Claude is off, and the Claude screen is gone from the wizard.

A print that is going goes on, and is stopped in the wizard or at the printer.

## Setting it up from nothing

1. Make sure `RAILWAY_API_TOKEN`, `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`,
   `POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID` and `SENTRY_AUTH_TOKEN` are in the shell.
2. Run `make -C deploy sentry-setup`. It makes the Sentry project `penguinslicer` and its mail
   rule, or finds them ([Setting up Sentry](#setting-up-sentry)). Setup reads the project's
   DSN in the next step, so the project must exist first.
3. Run `python3 -m penguin_deploy setup` in `deploy/`. It creates the two buckets with their
   rules for deleting old files, the bucket for the printer connector's programs, the two services in `production` (or gives an existing
   service an instance there), every setting and non-secret variable, the cookie key and the
   relay's secret key (made at random, sent straight to Railway and never shown), the custom
   domain `penguinslicer.popcornpenguins.com` at Railway and its two DNS records at
   Cloudflare (a proxied CNAME and a TXT that verifies it), and each service's Sentry DSN,
   read from Sentry and never shown. Each value the owner makes that is not yet given it
   names, with what the front server will lack, and goes on.
4. Deploy (below) with `--every-service`. Without the owner's values the front server runs
   its **reduced form** ([below](#the-reduced-form)).
5. The owner's steps (above). Once their values reach the shell, run
   `python3 -m penguin_deploy setup` again (it tries the R2 credential, then copies the
   owner's secrets into the front service and changes nothing else) and deploy with
   `--every-service`: the reduced form ends.

### The reduced form

By the owner's decision of Sat 2026-12-05, so that production can be brought up and tested
before the owner's values exist, the hosted front server starts without them:

- **Without the Onshape app's secret or client identifier**, signing in is not set up. A
  browser that already holds a valid sign-in goes on working; a sign-in is answered at once
  with the failed sign-in page ("Something went wrong inside PenguinSlicer."), and nothing is
  sent to Onshape.
- **Without the R2 credential** (both its values absent), both buckets are kept on the
  container's own disk. Nothing outlasts a deploy or a restart of the container: sliced
  files, configurations, paired printers, delivery jobs, and the log beyond Railway's own log
  view, which still shows every line.

It is never silent. The front server writes one warning line (`reduced_form`) for each at
every start, sends a Sentry error for it (once, then counted as a repeat), its report of
its joints names each, and the deploy check prints each at the
top of its report, as `WARNING  reduced: ...` lines before its steps, and still passes. Once
the shell holds the owner's three values, the deploy command makes the check fail a front
server that runs reduced (its `whole` step), so a release can never quietly fall back. The
cookie key, the relay's secret key, and one of the R2 credential's values without the other
still stop the start, naming the variable.

The setup command can be run at any time; when everything is as the settings file says it
changes nothing and prints only that the hosting is set up. It makes the cookie key and the
relay's secret key, both in one change, only for a front service that has never been
deployed (one it has just created, or one a run cut short left without them); if either is
absent from a front service that has been deployed, it stops rather than make a new one,
since a new cookie key signs every user out and a new relay key unpairs every printer.
Replace them as [Replacing a secret](#replacing-a-secret) says.

It fails if either service can be reached from outside but through the front service's one
address: a public domain or a TCP proxy on the slice service, a TCP proxy on the front
service, or an answer of Railway's about them it cannot read. Remove the domain or the proxy
in Railway's dashboard (the service, **Settings**, **Networking**, its menu, **Delete**) and
run it again: the slice service's interface has no sign-in.

## The first time the owner's secrets exist

The hosted service is set up and both images are built; the front server refuses to start
until it has the owner's secrets, and the health check keeps the refusal from taking over.
Once the three values above are stored, a new shell is entered, and the client identifier is
written into `deploy/settings.toml`:

```
make -C front install
cd deploy
python3 -m penguin_deploy setup
python3 -m penguin_deploy deploy --commit <the commit to release> --every-service
```

The deploy command builds both services again, waits for each, and runs the deploy check.
Then make the first real sign-in (below).

## Deploying

A change is released by one command, given its pull request:

```
make -C deploy release PR=<number>
```

It reads the checks at GitHub, merges, deploys and verifies what then runs, and ends in one line that
says `release: ok`, or where it stopped, whether the change is merged and deployed, and what to do.
After a stop, run the same command again: it goes on from where the release is. With
`ARGS=--dry-run` it looks at everything and changes nothing. Its steps are in
[the deploy command's README](../../deploy/README.md#the-release-command).

The rest of this section is the deploy command, which the release command runs for you. By itself
it is for putting an earlier release back and for the cases this guide names:

```
python3 -m penguin_deploy deploy --commit <commit of main>
```

1. It refuses a commit that is not on `main` unless given `--allow-unmerged`.
2. It reads, on each service at Railway, the variable `PENGUIN_DEPLOYED_COMMIT`: the commit
   the service runs, written only once Railway reported that commit's deploy succeeded. A
   service whose folders (written in `deploy/settings.toml`) changed between that commit and
   the new one (every path git lists, a moved file under both its paths) is deployed; one
   with no record is deployed; the other is left alone. `--every-service` deploys both.
3. The slice service first, then the front service. For each: it writes the new commit into
   `PENGUIN_RELEASE_COMMIT` (the image's build reads it for the version), uploads exactly the
   commit's files with `railway up`, and waits for Railway's outcome, asking every ten
   seconds for at most twenty minutes. On success it writes the commit into
   `PENGUIN_DEPLOYED_COMMIT`.
4. A deploy Railway marks failed stops the command. The previous release goes on serving:
   a new container whose health check never answers never takes over. The slice service
   answers its health check only once it has sliced one small plate of its own at start, the
   way a user's slice is sliced (built Thu 2026-12-17,
   [the start-up slice](../../slice/README-details.md#the-start-up-slice)), so a new slice
   service that cannot slice never takes over either: Railway keeps the previous release and
   marks the deploy failed after its health check's 300 seconds, and the slice service's log
   at Railway and Sentry ("Slice service failed at start: start_slice") say why. That slice
   takes well under a second. A deploy cut short
   (Ctrl-C, a refusal, Railway's limit on requests) leaves `PENGUIN_DEPLOYED_COMMIT` at what
   still runs, so the same command run again deploys that service again, slice service
   first.
5. Then the deploy check, given the commit each service runs and which of the printer
   connector's programs should be served.
6. Once the deploy check passes, the walk (below).
7. Last, the month's use of Sentry: one line with PenguinSlicer's errors and the
   organisation's together, against the 5,000 a month, and a warning line past 2,500. The
   line says Sentry counts late: errors sent in the last minutes, the deploy's own among
   them, may not be in it yet. When Sentry does not answer, it prints
   `sentry: month's use not read`.

Throughout, with `SENTRY_AUTH_TOKEN` in the shell, the deploy command sends its own lines to
Sentry: a start line, a progress line every minute and a finish line, and one Sentry error
for a step that failed, holding the step's name, exit code and time, never its output.
Sentry not answering never stops a deploy or changes its outcome; without the DSN it prints
`sentry: not sent: no DSN` and goes on.

**A deploy that ships a fix** for a fault Sentry reported: once it passes, mark the fault's
issue resolved with `make -C deploy sentry-resolve ISSUE=<issue>`. Sentry mails again only for
an error on an issue marked resolved (seen, [Sentry](#sentry)), so a fault that comes back
after an issue left open mails nobody; the regular look for errors would still find it, since it lists open
issues that received an error after the last deploy.

Nothing is rolled back by itself.

**What starts a deploy** is the owner's choice, still open
([the design](../specs/2026-12-05-phase-3-hosting-design.md#the-owners-choice-what-starts-a-deploy)).
Until it is made, the owner or an agent runs the release command for each pull request.

### The printer connector's programs

The printer connector is one program for each of Mac, Windows and
Linux. GitHub builds the three when a change to them reaches `main`. A deploy takes them from
GitHub, checks them, keeps them in the bucket `penguinslicer-connector` and sends them to Railway
with the front server. The first deploy that carried them was on Mon 2026-12-28, and since then the
documentation has everyone install them.

**An ordinary deploy never waits for them and never fails because of them.** When the programs of
its commit cannot be had, because GitHub is still building, the build failed, or GitHub or
Cloudflare does not answer, the front server goes on offering the ones it offers now. The deploy
says why, and ends with status 4 when everything else passed. Deploy again once the cause is gone.
A line beginning `WARNING` says that no programs could be had at all: nobody can then download
one until a later deploy ships them.

**New programs reach users only once you have signed them.** The release puts them up for your signature and
does not wait for it: until then downloads and updates give the ones you signed last. The release's last line
says `WAITS FOR A SIGNATURE` when some do. You sign them on your Mac with one script, at any time
([Signing a connector version](../../deploy/README.md#signing-a-connector-version)), and PenguinSlicer
offers them from that moment, with no other release. To undo programs already signed, undo the change in a
new pull request, release it and sign the result: printer connectors never go back to an earlier build.

**When GitHub had no Mac free,** the release goes on without the new programs. To bring them out, run the
release command again later for the same pull request.

The release command waits for them by itself when their code changed.
**A deploy by hand meant to ship a change to them** is given one more option:

```
python3 -m penguin_deploy deploy --commit <commit of main> --require-connector
```

It then waits up to 30 minutes for GitHub's build, asks for one when GitHub no longer has it, and
stops before touching either service when the programs cannot be had. When it names a failed
build, read that build at GitHub under Actions, the workflow Connector. Mend the cause, or run the
build again there, and then deploy again.

Putting an earlier release back leaves the programs you signed last on offer. A release from
before these programs existed has none, and the addresses they are downloaded from then answer that there is
nothing there.

## Reading the deploy check's report

The deploy check asks the hosted service only what needs no sign-in; it reads no bucket and
holds no credential. It prints one line a step, `ok` or `FAIL` with what it saw, then a
sentence:

| Step | What `ok` means |
|---|---|
| `health` | The front server answers its health route with a version ending in the front service's commit |
| `page` | The wizard's address sends a visitor not signed in to sign in |
| `file` | A wizard file is refused without a sign-in, and the connector's file is served naming the hosted address |
| `mark` | A changing request without the wizard's mark, from another site, is refused |
| `signed-out` | A request without a sign-in is answered "not signed in" |
| `docs` | The documentation site's contents page answers with no sign-in, of the release expected and under its locked-down page policy, and the stylesheet it names answers with a year's cache. Well, it prints `ok    docs: GET /docs answered 200 under the page policy; GET /docs/assets/docs.<hash>.css answered 200 with a year's cache`; a `FAIL` names what differed, such as a policy other than the page policy or an asset without the year's cache |
| `connector` | The printer connector's programs are the ones this deploy shipped, each downloading whole; or, when the release has none, their addresses say so. Asked only by a deploy that knows which to expect |
| `joints` | The front server's report of its own joints (asked with no sign-in, every moment in it by the front server's own clock) shows: it is of the front service's commit and does the background work; a write to the state bucket answered since it started; a file of the log written since it started, or not yet due (150 seconds after the start); the slice service's version of its commit heard over the private network within five minutes, its log read within the last minute. Asked again every ten seconds for at most 150 seconds; a `FAIL` names each joint still broken, such as "the front server cannot reach R2" or "does not reach the slice service" |

Run it alone at any time with `python3 -m penguin_deploy check`.

## Reading the walk's report

The walk uses the hosted service as a signed-in user would, after every deploy, so that
nobody has to try production by hand. It signs in as **the test identity**, a made-up user
with one group of its own that no real user can be or belong to: it reads the cookie key from
the front service's variables at Railway with the same Railway token, and the front server's
own code seals the cookie. Nobody signs in to Onshape, and nothing new is made or kept by
anyone. The key and the cookie are never printed. It never starts a sign-in, so it passes
against the front server's reduced form too, before the owner's values exist: a cookie made
with the key signs in there as anywhere, and signing out and "not signed in" work as ever.

A walk that passes prints two lines: its total time, against its target of 30 seconds when
the slicer is free, its three slowest steps, and the sliced file it made. A walk over the
target still passes; read the slowest steps for where the time went.

A walk that fails says at which step, then lists every step so far with its time, `ok` or
`FAIL`, and for the failure what was expected and what came back: the status, the error's
code and its two sentences, and the detail the service logged.

| Step | What `ok` means |
|---|---|
| `key` | The front service has its cookie key at Railway |
| `cookie` | The front server's own code made the test identity's cookie (`make -C front install` was run) |
| `me` | The front server reads the cookie: the test identity is signed in. A refusal here, "not signed in", means the key at Railway is not the one the front server runs with: most likely it was changed at Railway and the front service not yet deployed |
| `configuration`, `settings-table` | The configuration and the table of settings are served |
| `page`, `asset` | The wizard's page and one of its files are served to a signed-in user |
| `part` | The tiny part (a 10 by 10 by 2 mm box) is uploaded and checked |
| `submit` | A plate of one instance of it is accepted for slicing |
| `progress` | The slice ends done, its progress followed on its stream, the reports arriving as they are written; "held back" means Cloudflare or Railway's edge kept the stream's events and sent them together. The tiny part slices in a few tenths of a second, usually too quickly to tell, which the step then says; whether a long slice's progress arrives unheld is measured by hand with `make -C wizard measure-progress-hosted` |
| `summary`, `file` | The sliced file's details are served, and the sliced file downloads whole and holds the plate's G-code |
| `mark` | A request that changes something without the wizard's mark is refused |
| `sign-out`, `signed-out` | Signing out removes the cookie, and the next request is answered "not signed in" |

**The slicer was busy.** The slice service slices one plate at a time, with four waiting, and
a user's slice may be ahead of the walk's. The walk waits its turn for up to three minutes,
then stops with status 3 and says the slicer was busy: not a failure of the release. Run
`python3 -m penguin_deploy walk` again a little later.

**What it leaves behind.** Its part and slice job, gone two hours after their last use; its
sliced file, refused and deleted two hours after the slice; its lines in the log bucket,
kept ninety days and left out of the log's reports of who uses the service. It changes no
configuration.

## When the walk fails

The release is in production, as when the deploy check fails, and the same steps apply
(below): read the walk's report and the log bucket for that time, put the previous release
back first if users are harmed, then find where a fake differs from the real service. The
walk's own fake of the front server is `deploy/tests/front_standin.py`; the front server's
fakes are those listed below. The walk's lines in the log carry the test identity's user
key, `penguinslicer-walk`: read them with `make -C front log ARGS="--user penguinslicer-walk
--since 1h"`.

## When the deploy check fails

The release is in production. The owner's rule: work from the records, not from guesses.

1. **Read the records.** The check's report says which step failed and what it saw; its
   `joints` step prints the front server's failure check, naming any background work that is
   late or failing. Sentry holds the errors and the lines of the services' long work, each
   error with an incident id that leads to its whole line in the log bucket
   ([Reading Sentry](#reading-sentry)). The log bucket holds every component's lines (below,
   [Reading the log](#reading-the-log)).
   Railway's own log view holds what never reached the bucket: open the Railway project,
   the service, **Deployments**, the deployment, **View logs** (kept seven days). A front
   server that refused to start says which setting in a line `start_refused`.
2. **If users are harmed meanwhile, put the previous release back first** (below).
3. **Find where a fake and the real service differ.** Every outside system is stood in for in
   the suites by a fake (Railway's and Cloudflare's in `deploy/tests/fakes.py`, R2's in
   `front/tests/r2_fake.py`, Onshape's in `front/tests/onshape_standin.py`, the slice
   service's in `front/tests/slice_standin.py`), each behaviour marked as seen or believed.
   The believed ones are the first suspects.
4. **Correct the fake with a test made from the evidence**, so the suite fails as production
   did, and mark the behaviour seen, with where it was seen.
5. **Then fix the code**, and release the fix as the next release.

## Putting the previous release back

```
python3 -m penguin_deploy deploy --commit <the earlier commit> --every-service
```

This builds the earlier code again with a new build moment, so its version is newer than the
faulty one's and every open page reloads onto it. The variables at Railway stay as they are.
Find the earlier commit in `git log main`, or in Railway's dashboard (each deployment's
message is `release <commit>`).

For Sentry, putting a release back is a new release like any other. Each standing fault
sends one more Sentry error after it, because a fault last seen before the running release
started counts as new. An issue whose fix the faulty release carried and that was marked
resolved mails again if the earlier code meets that fault again, which is what should
happen. A release from before Sentry was built ignores the services' Sentry settings and
sends nothing; the settings stay at Railway for the next release.

Railway also keeps earlier deployments for a time (believed, from its documentation: 72
hours on this plan) and can redeploy one: the service, **Deployments**, the deployment's menu,
**Redeploy**. That brings back that deployment's variables and an older version that open
pages will not reload onto, so it is for when the build itself cannot be made. Afterwards set
`PENGUIN_DEPLOYED_COMMIT` on the service to the commit that runs (the service,
**Variables**), or delete it, which makes the next deploy deploy that service.

## Replacing a secret

Each replacement follows [the architecture's table](../architecture.md#security). A planned
replacement interrupts nobody; an emergency one (a secret has leaked) does not keep the old
one. Every change of a variable at Railway below is made in the front service's
**Variables** tab, and takes effect at the next deploy of the front service: run
`python3 -m penguin_deploy deploy --commit <the commit it runs> --every-service`, or click
**Deploy** on the staged change.

### The cookie key

1. Copy the value of `PENGUIN_COOKIE_KEY` into a new variable `PENGUIN_COOKIE_KEY_PREVIOUS`.
2. Set `PENGUIN_COOKIE_KEY` to a new value: in a terminal,
   `python3 -c "import secrets; print(secrets.token_hex(32))" | pbcopy` on the Mac, then
   paste it into Railway. Do not keep it anywhere else. The front server refuses to start
   with a cookie key, current or previous, that is not 64 hexadecimal digits, naming the
   variable.
3. Deploy. A cookie made with the previous key is read and written back with the new one.
4. One week later, delete `PENGUIN_COOKIE_KEY_PREVIOUS` and deploy. Anyone who has not used
   PenguinSlicer in that week signs in again.

In an emergency, skip step 1 and step 4: everyone signs in again.

### The relay's secret key

As [the relay's procedure](../../delivery/README-details.md#replacing-the-relays-secret-key)
says: move `PENGUIN_RELAY_SECRET_KEY` to `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`, set a new
64-hexadecimal-digit value (made as for the cookie key), deploy, and once
`python -m penguin_front previous-key-connectors` lists no connector, or after one week,
delete the previous key and deploy. The command reads the front server's settings and its
state bucket, so it runs inside the front service's container, from a shell Railway opens
there. `railway ssh` needs an SSH key registered with Railway first: load the key into an
`ssh-agent` (with `SSH_AUTH_SOCK` set in the shell), then register it with
`railway ssh keys add`, naming the key by its comment or its fingerprint. Giving it the path
of a `.pub` file (`--key <path>`) does not work: Railway answers `Key not found` (seen Wed
2026-12-16). Remove the key afterwards with `railway ssh keys remove <fingerprint>`.

```
railway ssh --project 5efcca6a-ec51-449a-8bd2-e5d42569d74f --environment production --service penguinslicer-front -- /app/front/.venv/bin/python -m penguin_front previous-key-connectors
```

That a shell opened this way holds the service's variables is believed, not yet tried: if
the command stops naming a missing setting, it did not. A connector switched off for that whole week must be paired again. In an
emergency, no previous key: every printer is paired again.

### The R2 credential

1. Make a new credential at Cloudflare, as
   [the owner's steps](../orchestration/phase-3/owner-steps.md) say.
2. Store its two values in the Keychain under the same names, and enter a new shell.
3. Run `python3 -m penguin_deploy setup` (it tries the new credential, then copies it into
   the front service) and deploy the front service.
4. Check the deploy check passes, then delete the old credential at Cloudflare (R2,
   **Manage** API tokens, the old token's menu, **Delete**).

### The Onshape app's secret

1. In Onshape's developer portal (`https://cad.onshape.com/appstore/dev-portal`), **OAuth
   applications**, PenguinSlicer, **Keys and secret**, make a new secret. It is shown once.
2. Store it as `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, enter a new shell, run
   `python3 -m penguin_deploy setup` and deploy the front service.

No cookie depends on it, so nobody is signed out. Whether sign-ins fail between Onshape
making the new secret and the front server having it is not known; do it at a quiet time
and note in the front server's record what was seen.

### The Sentry DSN

The DSN is the address both services send to. Anyone holding it can send to the project and
spend the organisation's 5,000 errors a month, so a leaked one is replaced at once. An agent
does it, and nobody who uses PenguinSlicer notices:

1. `make -C deploy sentry-setup ARGS=--new-key` makes a new client key for the project.
2. `python3 -m penguin_deploy setup` writes its DSN to both services.
3. `python3 -m penguin_deploy deploy --commit <the commit it runs> --every-service`.
4. `make -C deploy sentry-revoke-key KEY=<the old key>` revokes the old key. It refuses the
   key the services hold at Railway.

To stop sends with a leaked DSN before step 3, `make -C deploy sentry-key-disable` stops
every send at once ([Turning Sentry off](#turning-sentry-off)).

### The agents' tokens

The Railway token is made at `https://railway.com/account/tokens` and the Cloudflare token
at Cloudflare, **My Profile**, **API Tokens**; each is stored in the Keychain under its name
and the old one deleted. Nothing at Railway or Cloudflare holds them. The Sentry token is
made in Sentry's organisation settings and stored as `SENTRY_AUTH_TOKEN` the same way;
nothing at Railway holds it.

## Reading the log

```
make -C front install
make -C front log ARGS="--since 2h"
```

It reads `penguinslicer-log` with R2 keys derived from the agents' Cloudflare token
(`POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`, with `POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID` for the
address): the access key id is the token's id, which Cloudflare's check of the token gives,
and the secret the SHA-256 of its value. It prints the reports the front server's details
describe, in Pacific time
([the front server's details](../../front/README-details.md#running-hosted)). The command only
reads, but the token it holds could write to and empty the buckets: an agent reading the log
is trusted with that, by the owner's decision.

`PENGUIN_LOG_IN_FULL` in `deploy/settings.toml` names, by id and separated by commas, the Onshape
groups whose record is kept in full
([The record of a group](../../front/README-details.md#the-record-of-a-group)). A printer's fault that
the reduced record does not explain may need the printer's messages: with the agreement of the
Onshape group, its id is added there for a while, in a pull request and a release like any other
change, and taken out again. Only lines written meanwhile are whole.

The log's reader counts no errors: Sentry does that. To read error lines raw from the
log bucket, for a span older than Sentry keeps (believed 30 days) or when its month is spent, use
`--event error`, `--code <error code>` or `--incident <incident id>` with a span, for example
`make -C front log ARGS="--incident 3f9a0c1b2d4e --since 7d"`.

## Sentry

Sentry is where faults are heard; the log bucket is where everything is kept. Both services
send to one Sentry project, `penguinslicer`, in the Sentry organisation the owner already
uses for the statbotics mirror. The organisation's free plan allows 5,000 errors a month,
shared by both projects, and 5 GB of log lines. Sentry mails the owner when an error starts a
new issue, and again when an error arrives on an issue marked resolved: such an error reopens
the issue, which Sentry calls "regressed", and mails as a new issue does. Both were seen in
the owner's mailbox after the calibration run of Wed 2026-12-16. One exception was seen too:
an issue resolved within a couple of minutes of its error, as a test error's issue is when it
is resolved straight after the test, may never mail at all. So resolve a test's issue only
once its mail has arrived. No command reads when the mail rule fired
([the backlog's entry](../plans/penguin-slicer-plan.md#reading-the-alerts-fire-history)); a
log line never mails.
What is sent, and what never is, is under
[the architecture's "Reading what happened"](../architecture.md#reading-what-happened) and
[its "Security"](../architecture.md#security).

**The calibration run** ([the plan's section](../plans/2026-12-16-sentry-plan.md#the-calibration-run)),
made by an agent after the first deploy that carried Sentry, reached its step 3 on Wed
2026-12-16 ([its record](../orchestration/sentry/records/2026-12-16-calibration.md)): the
test error and line of the front server, the slice service and the deploy command were sent
and read back, with none of the values the tests plant arriving. What this section says
about Sentry's own behaviour is believed unless it says it was seen. One thing seen: Sentry's
count of the month's errors runs behind what it accepted (three errors raised it by one within
minutes), so a figure read soon after sending may leave the newest errors out.

The services' settings, each a Railway variable of the service:

| Variable | Service | What it is |
|---|---|---|
| `PENGUIN_SENTRY_DSN` | both | The project's address, the DSN: the one secret of Sentry each service holds. Written by setup, read from Sentry; never in `deploy/settings.toml`, never printed. Empty or absent: the service sends nothing |
| `PENGUIN_SENTRY_REQUIRED` | both | `"1"` in `deploy/settings.toml`: the service refuses to start without a DSN of the hosted form, naming `PENGUIN_SENTRY_DSN`, so a deploy lacking it fails its check and the running release keeps serving. Setup writes it only once the service holds a DSN. `"0"` in the off state |
| `PENGUIN_SENTRY_LOG_FLUSH_S` | both | Seconds the services wait to send a batch of log lines; more than 0, at most 60, 5 by default. Not set at Railway |
| `PENGUIN_SENTRY_SLOW_S` | front | Each request type's threshold for a slow-request line, as `type=seconds,...`; a type left out keeps its default (a page's ordinary request 1 s, the page's first load and the sign-in trip 2 s, an upload or a download 10 s, a call to Onshape 5 s, and the others in [the contract](../../contracts/sentry-events.md#request-types)). Not set at Railway |
| `PENGUIN_SENTRY_SUMMARY_S` | front | Seconds between two summary lines of the requests; more than 0, at most 3,600, 300 by default. Not set at Railway |
| `PENGUIN_SLICE_SENTRY_PROGRESS_S` | slice | Seconds between two progress lines of a running slice job, a whole number from 1 to 3,600, 5 by default. Not set at Railway |

Which services take the DSN is `sentry_dsn = true` or `false` under each service in
`deploy/settings.toml`; both are `true`. A refused value stops the service at its start,
naming the variable, as for its other settings.

### Setting up Sentry

An agent does it; the owner has nothing to do.

1. With `SENTRY_AUTH_TOKEN` in the shell, run `make -C deploy sentry-setup`. It makes the
   project (with Sentry's scrubbing of IP addresses on) and its mail rule,
   `penguinslicer: mail on a new issue`, and prints `found`, `created` or `changed` for
   each. Run again, it prints `found` for everything. It refuses to create, change or delete
   anything whose name does not begin `penguinslicer`, so the mirror's project, rules and
   monitor are only ever read, and it refuses to go on if the organisation has more than one
   member. If the organisation refuses another project or the token lacks a permission, it
   prints `refused` with what was refused: tell the owner, and ship in the off state
   ([Turning Sentry off](#turning-sentry-off)) until it is settled.
2. Run `python3 -m penguin_deploy setup`. For each service it writes the DSN first, then
   `PENGUIN_SENTRY_REQUIRED`. The release already running ignores both until the next deploy.
3. Deploy with `--every-service`.

### Reading Sentry

With `SENTRY_AUTH_TOKEN` in the shell, from the repository's root; every time printed is in
Pacific time:

```
make -C deploy sentry-repeating HOURS=24   # faults that keep happening, read first
make -C deploy sentry-recent MIN=1440      # issues with an error in the span, new or reopened
make -C deploy failures HOURS=24           # failures users could act on, by code
make -C deploy sentry-logs MIN=60 QUERY="kind:early_warning"
make -C deploy runs HOURS=24               # slice jobs, delivery jobs, sweeps and deploys
make -C deploy requests HOURS=24           # how fast each type of request was answered
make -C deploy sentry-usage                # the month's errors, of the shared 5,000
make -C deploy sentry-resolve ISSUE=<issue>
```

- **A mail from Sentry** names what happened, to what, and where, with the error code as the
  fault's stable name, for example "Slice job failed inside the service: slice.orca_crashed
  (slice service)". The error carries an incident id; the whole line is in the log bucket
  under it (`--incident`, above).
- **A fault that keeps happening** is sent as an error once and then counted by a repeat line
  at most once a minute, so `sentry-repeating` is where its size shows. It sends another
  error after seven quiet days, after a new release, and once a week while it stands.
- **An open issue with an error after the last deploy** is marked `reopened after deploy, not
  resolved` by `sentry-recent`: a fault back after a fix whose issue was never resolved, which
  mailed nobody.
- **A slice job** is read from its lines in `runs`: the slice service's start, progress and
  finish lines, with Orca's reason on a failure, and the front server's accepted line with
  the group, the user and the profile's name, joined by the slice job's id. A slice job lost
  with its slice service process shows as a finish line `lost`.

The regular look for errors reads these commands for the span since the last look
([the command](../../.claude/commands/error-look.md)).

### Turning Sentry off

There is one off state. It stops both services sending and holds through every later setup
and deploy:

1. By pull request, under both `[services.penguinslicer-front]` and
   `[services.penguinslicer-slice]` of `deploy/settings.toml`: `sentry_dsn = false`, and in
   each service's `variables` table `PENGUIN_SENTRY_REQUIRED = "0"`.
2. Once merged, run `python3 -m penguin_deploy setup` from `main`. It writes the requirement
   `0` first, then removes `PENGUIN_SENTRY_DSN` from both services, in that order so that
   neither is ever left requiring a DSN it lacks. Run again, it changes nothing.
3. Deploy `main` with `--every-service`. Railway gives a variable to a container only when
   the container starts, so the running containers keep sending until this deploy.

The deploy command never writes these variables, so a later deploy keeps the state. Turning
Sentry on again is the same three steps with `true` and `"1"`.

**To stop sending at once**, before that deploy or without it: `make -C deploy
sentry-key-disable` marks the project's keys inactive, so Sentry refuses every send; the
services count the refusals as drops and change nothing else. `make -C deploy
sentry-key-enable` undoes it.

## The R2 calibration run

The fake of R2 the suites use (`front/tests/r2_fake.py`) is compared with the real R2 by the
bucket interface's own tests, run against a bucket of R2's. That run is an agent's, made when
the fake is being extended or there is evidence it and R2 differ:

```
make -C front install
make -C deploy r2-calibration
```

It makes a throwaway bucket of its own, `penguinslicer-calibration-` and eight random
hexadecimal digits, with the agents' Cloudflare token, derives R2 keys from the token as
above, runs the tests (`make -C front test-r2`) with those keys, which stay on that machine
and never reach Railway, and deletes the bucket, which the tests leave empty. It never names
the state bucket or the log bucket. A bucket it could not delete is named, to delete by hand.

## The first real sign-in

The sign-in was built against a stand-in for Onshape. The first real sign-in, in production,
is a calibration run of that stand-in: what real Onshape must confirm, most doubtful first,
is listed in [the front server's sign-in record](../orchestration/phase-3/records/front-signin.md).

1. Once the deploy check passes with the owner's secrets in place, open
   `https://penguinslicer.popcornpenguins.com/app` in Chrome on the Mac.
2. Sign in to Onshape if asked, and allow the PenguinSlicer app.
3. The wizard opens, signed in. If it does not, note the page's words and the time.
4. Ask an agent to read the log for that time (`--since 30m`): the lines of the sign-in,
   with their sizes and Onshape's answers, show how real Onshape differs from the stand-in.
   The agent corrects the stand-in with a test made from them and marks each behaviour seen.
5. Once more, with an Onshape account of someone outside the owner's: whether another
   account can approve an app not yet in Onshape's App Store is the most doubtful item.

Each sign-in spends two calls of the owner's 2,500 a year.

## Fixing it at Railway

Anyone who is a member of the Railway project can open it at `https://railway.com`, project
"Popcorn Penguins", environment **production**, and see `penguinslicer-front` and
`penguinslicer-slice`: their deployments, logs, metrics and variables. Members can read the
front service's secrets there; that follows from the owner's decision to run PenguinSlicer
where others can help.

- **A service is down.** Its **Deployments** tab shows the failed deployment and its logs.
  The previous deployment goes on serving while a new one cannot pass its health check. A
  new slice service that cannot slice stays unhealthy: its health route answers `503` with
  the reason, and its log holds the line `slice_service_start_failed` with the slicer's words.
- **A container misbehaves.** **Restart** on the deployment's menu restarts it in place
  (several seconds with nothing answering); a redeploy starts a new container first.
- **The slice container's own checks** run inside it:
  `railway ssh --project 5efcca6a-ec51-449a-8bd2-e5d42569d74f --environment production --service penguinslicer-slice -- /app/slice/container/check-container.sh`
  ([the slice service's checks](../../slice/README-details.md#the-slice-containers-checks)).
- **The front container's checks** are the image's, run where docker runs
  (`make -C front image-check`), and, at Railway, the deploy check from outside, whose
  report of the joints says what only the running container can show; there is no script to
  run inside the front container.
- **Change no setting by hand** but to stop harm: the next setup puts it back. Change
  `deploy/settings.toml` by pull request.

### The two empty entries in staging

`penguinslicer-front` and `penguinslicer-slice` each still have an entry in the Railway
project's `staging` environment, left from the evening of Sat 2026-12-05 before the owner
decided against staging. Each is empty: no deployment, domain, variable or volume, so it
runs nothing, serves nothing and, by Railway's billing by use, should cost nothing. Nothing
of PenguinSlicer's reads or needs them.

A Railway service is one object across a project's environments. Deleting one was refused
to the owner's token ("Not Authorized"), with the environment named and without it, and
Railway's documentation says a project's editors cannot delete services: only the Railway
project's owner, the co-lead, can remove them. They may also be left as they are.

To remove them, the Railway project's owner:

1. Opens `https://railway.com`, the project "Popcorn Penguins", and switches the
   environment (at the top of the project's page) to **staging**. Never do this in
   **production**: there the same two services are PenguinSlicer.
2. For each of the two, opens the service, its **Settings** tab, and at the bottom, in the
   danger section, deletes it. Railway's documentation gives only that path ("Delete a
   service by opening the project's settings and scrolling to the danger section") and
   does not say whether a delete made with `staging` open removes the service from that
   environment alone; its command-line tool documents `railway service delete` as "Delete a
   service from an environment".
3. Switches back to **production** and checks that `penguinslicer-front` and
   `penguinslicer-slice` are still there, with their deployments. If they are gone, run the
   setup command and then the deploy command with `--every-service`: the setup command
   makes both again, with new keys, which signs every user out and unpairs every printer.

Leaving the two entries costs nothing known; removing them risks that cost until Railway's
behaviour is known.
