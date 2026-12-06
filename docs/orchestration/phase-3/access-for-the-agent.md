# Phase 3: the access the agent needs

Written Thu 2026-12-03, Pacific time, for the owner. Phase 3 hosts PenguinSlicer on
Railway, behind Cloudflare, at `https://penguinslicer.popcornpenguins.com/`
([the plan](../../plans/penguin-slicer-plan.md#phase-3-the-same-hosted)). Before its design
spec is written, the agent runs trials on the real services, because
[the architecture](../../architecture.md#to-confirm-before-building-on-it) rests on things
that were believed and never observed. This guide says what access the agent needs for
those trials, and walks through getting each piece at Railway, Cloudflare and Onshape.

Every step is taken from the services' public documentation as read on Thu 2026-12-03,
and from what the agent could observe with the access it has now. A dashboard may name a
menu slightly differently from its documentation; where the documentation is silent, this
guide says so.

## Short answer

Four things, in the order to do them. The first three unblock the trials; the fourth can
follow.

| # | Where | What you do | What reaches the agent |
|---|---|---|---|
| 1 | Railway | Make an account token in your co-lead's Railway account | `RAILWAY_API_TOKEN` |
| 2 | Cloudflare | Enable R2 on the account | Nothing new |
| 3 | Cloudflare | Add two permissions to the Cloudflare token the agent already holds | The same `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`, with more scope |
| 4 | Onshape | Register the PenguinSlicer Onshape app | `PENGUINSLICER_ONSHAPE_CLIENT_ID`, `PENGUINSLICER_ONSHAPE_CLIENT_SECRET` |

Each secret goes into the Keychain with `make secret-set` and reaches the agent as an
environment variable when its shell is next entered from the Mac. The agent never needs a
secret pasted into the conversation or written to a file.

One choice in this guide is yours:
[who owns the PenguinSlicer Onshape app](#your-choice-who-owns-the-penguinslicer-onshape-app).

## Terms

| Term | Meaning |
|---|---|
| **the agent** | The coding agent working on phase 3 in the agent container. |
| **the trials** | The throwaway experiments on Railway, Cloudflare and Onshape that answer the open questions before the design spec is written. Nothing built for them is kept. |
| **the trial project** | The Railway project the agent creates for the trials and deletes when they end. It is separate from the project that will later run PenguinSlicer. |
| **the Railway token** | The Railway account token you make in step 1. |
| **the Cloudflare token** | The Cloudflare API token the agent already holds as `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`. |
| **the PenguinSlicer Onshape app** | The OAuth application you register at Onshape in step 4, used by the hosted service and by development. It is not PenguinCAM's app. |

## What the agent can reach today

Observed from the agent container on Thu 2026-12-03:

- **Cloudflare DNS, read only.** The Cloudflare token reads the zone
  `popcornpenguins.com` (Free plan) and its DNS records. The zone's SSL/TLS mode is
  already "Full", which is the mode Railway's documentation requires, and seven other
  names in the zone (`penguincam`, `www`, `qualscharts` and others) are already proxied
  CNAMEs to Railway, each with a `_railway-verify` TXT record. So PenguinSlicer's name
  follows a pattern that already works in this zone, and no zone-wide setting has to
  change.
- **No record for `penguinslicer.popcornpenguins.com`** exists yet.
- **R2: refused.** The Cloudflare token gets "Authentication error" when it lists R2
  buckets. That answer fits both a token without an R2 permission and an account where R2
  was never enabled; steps 2 and 3 cover both.
- **Bot settings: refused.** The Cloudflare token cannot read whether Bot Fight Mode is
  on. Step 3 asks you to look.
- **Railway: nothing.** There is no Railway token and no Railway command-line tool in the
  container. The agent installs the tool itself once it has the Railway token.
- **Onshape:** the container holds `ONSHAPE_CLIENT_ID` and `ONSHAPE_CLIENT_SECRET`, which
  belong to PenguinCAM's development app. The agent will not use them for PenguinSlicer.
- **A dead secret.** `CLOUDFLARE_API_TOKEN` (without the prefix) is in the environment
  and Cloudflare answers that it is invalid. Nothing here needs it; you may want to
  remove it from the Keychain.

## Step 1. Railway

PenguinSlicer runs in the Railway account of your co-lead, which is on the Hobby plan and
which you reach without access to its plan or billing settings (your decision of Sun
2026-12-06). So there is one thing to do, making the Railway token, and three things to
know first.

### 1a. What the Hobby plan gives

By Railway's documentation: custom domains, services that stay running (the Free plan
puts every idle service to sleep, which would lose the slice jobs in a slice container's
memory), and up to 48 GB of memory and 48 processors for a service. What was seen on
Sat 2026-12-05: a container in the Railway project "Popcorn Penguins" has 8 GB and 8
processors; your own Railway workspace is a trial, capped at 1 GB a container, too small for
the slice service, so PenguinSlicer and the trials that need memory run in the Railway
project ([the hosting design](../../specs/2026-12-05-phase-3-hosting-design.md)), in its
`production` environment only.

Use is billed by the minute on top of the plan's $5 a month, which includes $5 of use:
memory at $10 for each GB held for a month, processor at $20 for each processor used for
a month. A container that is idle and small costs cents a day. A trial that slices a
heavy plate at 6 GB for a few minutes costs well under a cent a minute. The trials' cost
goes on the account's bill.

### 1b. No hard spending limit on this account

Railway offers a hard limit on a workspace's spending, and when it is reached Railway
takes every service in the workspace offline. In an account that runs other live sites
that would take them down too, so no hard limit is set for the trials. The agent bounds
the cost itself instead: every trial container is small unless a measurement needs
memory, and each is stopped as soon as its measurement is taken. Whoever can open the
account's usage page (`https://railway.com/workspace/usage`) can set an email alert there,
which costs nothing and stops nothing.

### 1c. What else is in the account

The Railway token reaches everything you can reach in the account, not only PenguinSlicer.
The zone's DNS shows other names pointing at Railway (`penguincam`, `www`, `qualscharts`,
`vibescout` and the main site). The agent reads the list of projects once, to know what
is there, and touches none of them: it works only in the trial project, which it creates
and names itself.

### 1d. Make the Railway token

1. Open `https://railway.com/account/tokens`.
2. Give the token a name that says who holds it, such as `agent container`.
3. In the workspace dropdown choose **No workspace**. That makes an account token, which
   can do whatever you can do in the account.
4. Create it and copy the value. Railway shows it once.
5. On the Mac, in `~/agents/control`:
   `make secret-set SCOPE=popcornpenguins NAME=RAILWAY_API_TOKEN`
   and paste the value when asked. (The scope name is the agent's guess from the name of
   the secret it already holds; use whichever scope reaches the popcornpenguins
   container.)
6. Re-enter the agent's shell from the Mac so the variable arrives.

The name must be `RAILWAY_API_TOKEN` exactly: it is the variable Railway's command-line
tool reads for an account token. `RAILWAY_TOKEN` is a different thing (a token for one
project), and the tool refuses to run when both are set.

Railway's documentation does not say whether a token expires or how one is cancelled. The
tokens page lists your tokens; expect a delete control there.

### What the agent does with the Railway token

- Installs Railway's command-line tool in the container.
- Creates the trial project, with small throwaway containers in it.
- Deploys to them from the container with `railway up`, which uploads files directly. No
  connection between Railway and GitHub is needed for the trials.
- Reads their logs and measures what Railway does at a deploy.
- Deletes the trial project when the trials end, and tells you it has.

The agent creates nothing outside the trial project, changes no other project in the
account, and does not touch a custom domain without saying so first. Since Sat 2026-12-05
it also creates and changes, in the Railway project "Popcorn Penguins", PenguinSlicer's two
services in `production` and nothing else of that project, through the commands of
[the hosting guide](../../guides/hosting.md).

### Not needed yet: connecting Railway to GitHub

Deploying continuously from the repository will need Railway's GitHub app installed on
the `6238` organization with access to `PenguinSlicer`, which an owner of the
organization approves. Whether deploys come from that connection or from another trigger
is for the design spec. Nothing to do now.

## Step 2. Cloudflare: enable R2

R2 is Cloudflare's object store, where the state bucket and the log bucket will live. It
has to be switched on once for the account.

1. Log in to the Cloudflare dashboard with the account that holds `popcornpenguins.com`.
2. In the left menu go to **Storage & databases**, then **R2**, then **Overview**.
3. If R2 was never enabled, the page offers to add it. Finish the checkout flow, which
   adds an R2 subscription to the account. Expect to be asked for a payment method;
   Cloudflare's R2 pages do not say whether one is required, and its billing pages say
   one is needed to add any product.
4. If the page instead shows a list of buckets (possibly empty), R2 is already enabled
   and there is nothing to do.

What it costs, by Cloudflare's price page: nothing up to 10 GB stored, a million writes
and ten million reads a month. PenguinSlicer holds a few hours of sliced files and some
small records, far below that. Beyond the free amounts storage is $0.015 for each GB a
month, and sending data out is never charged.

Do not create any bucket. The agent creates trial buckets itself, and the real buckets'
names are for the design spec.

## Step 3. Cloudflare: give the Cloudflare token more scope

The agent needs two more permissions on the Cloudflare token: to manage R2 buckets, and
to write DNS records.

### 3a. Edit the Cloudflare token

The Cloudflare token is a user token (Cloudflare verifies it as one), so it is under your
profile.

1. In the Cloudflare dashboard, click the person icon at the top right, then **My
   Profile**, then **API Tokens**.
2. Find the token whose value is in the Keychain as
   `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`. If you cannot tell which it is, skip to
   [If you would rather make a new token](#if-you-would-rather-make-a-new-token).
3. Open its menu (three dots) and choose **Edit**.
4. Under **Permissions**, keep what is there and add:

   | Type | Item | Level | What it lets the agent do |
   |---|---|---|---|
   | Account | Workers R2 Storage | Edit | Create and delete buckets, set a bucket's rule for deleting old files, and read and write objects |
   | Zone | DNS | Edit | Add the `penguinslicer` CNAME record and its `_railway-verify` TXT record |

   If Zone, DNS is already there at **Read**, change it to **Edit** rather than adding a
   second line.
5. Under **Account Resources**, include the account that holds the zone. Under **Zone
   Resources**, keep it to the one zone, `popcornpenguins.com`.
6. Continue to the summary and save.

Cloudflare's documentation says a token can be edited after it is made and does not say
whether its value changes. If the dashboard shows a new value after saving, store it with
`make secret-set` under the same name; if it shows none, the value in the Keychain still
works and nothing else is needed. (Rolling a token is a different control, and it does
replace the value.)

A change to a token's permissions can take up to a minute to apply.

Deliberately left out:

- **Zone Settings, Edit.** The zone's SSL/TLS mode is already "Full", so the agent has no
  zone-wide setting to change, and a zone-wide change would touch every other site in the
  zone.
- **API Tokens, Edit.** A token that can make tokens can give itself any permission. The
  two credentials the hosted service will hold (one that reads and writes exactly the two
  buckets, one that only reads the log bucket) are made by you in the dashboard when the
  buckets exist; the design spec will give those steps.

### 3b. Look at one setting for the agent

The agent cannot read the zone's bot settings, and one of them matters. Cloudflare's
documentation says Bot Fight Mode "may challenge API or mobile app traffic" and cannot be
skipped by a rule on the Free plan. A daemon beside a printer is exactly that kind of
traffic, and a challenge would stop it.

1. In the Cloudflare dashboard open the zone `popcornpenguins.com`.
2. Go to **Security**, then **Settings**, and find **Bot traffic** (the page may call the
   section "Bots").
3. Tell the agent whether **Bot Fight Mode** is on or off. Change nothing.

If it is on, the design spec will have to deal with it: turning it off affects every site
in the zone, so that would be a choice of yours with the trade-off written out.

### If you would rather make a new token

Making a new token instead of editing the old one is just as good.

1. **My Profile**, **API Tokens**, **Create Token**, then **Create Custom Token** (start
   from scratch, no template).
2. Name it, for example `popcornpenguins agent`.
3. Add these permissions:

   | Type | Item | Level |
   |---|---|---|
   | Account | Workers R2 Storage | Edit |
   | Zone | DNS | Edit |
   | Zone | Zone | Read |
   | Zone | Zone Settings | Read |

4. Account Resources: the one account. Zone Resources: **Specific zone**,
   `popcornpenguins.com`.
5. Leave the expiry and the address filter empty, continue to the summary, create the
   token and copy the value, which is shown once.
6. `make secret-set SCOPE=popcornpenguins NAME=CLOUDFLARE_API_TOKEN` in
   `~/agents/control`, re-enter the agent's shell, and delete the old token in the
   dashboard once the agent confirms the new one works.

### What the agent does with the wider Cloudflare token

- Creates trial buckets in R2, and tries on them what the design relies on: writing a
  file only if it has not changed, the rule that deletes old files, and whether storing a
  file again restarts that rule's count.
- Reaches the trial buckets through R2's S3 interface with keys derived from the same
  token, as Cloudflare documents, so no second credential is needed for the trials.
- Later, and only after telling you, adds the CNAME and TXT records for
  `penguinslicer.popcornpenguins.com`. That name is new, so no existing site is affected.
- Deletes the trial buckets when the trials end.

## Step 4. Onshape: the PenguinSlicer Onshape app

Every user of the hosted service signs in with Onshape, so PenguinSlicer needs an OAuth
application of its own registered at Onshape. The trials use it to learn three things the
architecture lists as unknown: how long Onshape's tokens are (which decides whether the
sign-in cookie fits), what Onshape answers for an account in no company or classroom, and
whether an Onshape account other than yours can approve an app that is not yet in
Onshape's App Store.

This step does not block the Railway and Cloudflare trials. Do it when convenient.

### Register the app

1. Sign in at `https://cad.onshape.com` with the account that will own the app (see
   [the choice below](#your-choice-who-owns-the-penguinslicer-onshape-app); the steps
   here are for your own account).
2. Open `https://cad.onshape.com/appstore/dev-portal`, or click your account icon at the
   top right, then **My account**, then **Developer**.
3. Open **OAuth applications** and click **Create new OAuth application**.
4. Fill in the form:

   | Field | Value | Notes |
   |---|---|---|
   | Name | `PenguinSlicer` | Users see it when asked to approve the app |
   | Primary format | `com.popcornpenguins.penguinslicer` | A unique identifier that users never see. Onshape's help says it cannot be changed after registering, so choose it with care; this value is a suggestion |
   | Summary | One sentence, such as "Slices parts and sends them to a 3D printer." | Users see it when asked to approve the app |
   | Redirect URLs | `https://penguinslicer.popcornpenguins.com/signin/callback` and `http://localhost:6238/signin/callback` | The first is the hosted service (the only hosted environment: there is no staging). The second is for the copy you run from the Mac at port 6238. Enter both exactly; Onshape refuses a sign-in whose address is not on the list |
   | Type | The same type PenguinCAM's app has, if the form shows it; otherwise **Integrated Cloud App** | Onshape's documentation does not say which type a web service that later runs in Onshape's panel should pick. Tell the agent which you chose |
   | OAuth URL | Leave blank | It can be added later |
   | Permissions | Tick **Read profile information** and **Read documents** only | Leave write, delete, purchase and share unticked. PenguinSlicer never writes to Onshape. Reading documents is not used until phase 4, and is asked for now so that nobody has to approve the app a second time |

5. Create the application. Onshape shows the secret once ("You will not be able to access
   this secret key again"): copy it straight into the Keychain.
6. The client identifier is on the app's **Keys and secret** tab.
7. On the Mac, in `~/agents/control`:
   `make secret-set SCOPE=popcornpenguins NAME=PENGUINSLICER_ONSHAPE_CLIENT_ID` and
   `make secret-set SCOPE=popcornpenguins NAME=PENGUINSLICER_ONSHAPE_CLIENT_SECRET`.

The two names carry the prefix `PENGUINSLICER_` because the container already holds
`ONSHAPE_CLIENT_ID` and `ONSHAPE_CLIENT_SECRET` for PenguinCAM's development app, and the
two apps must not be confused. (The hosted front server will read its own copies as
settings in Railway, under the names its guide gives.)

Whether a redirect URL can be added or changed after registering is not stated in
Onshape's documentation. PenguinCAM's app was registered with two, so entering both now
is known to work.

### What the trials cost in Onshape calls

Onshape counts calls made through an app that is not in its App Store against the app
owner's yearly allowance: 2,500 a year for a Free, Standard or student account. Only
calls that succeed count. A sign-in makes two. The trials need on the order of ten
sign-ins, so tens of calls. The Developer page has an API usage view showing the year's
count.

One question in the architecture is answered by the documentation: two apps owned by the
same account draw on the same allowance, because calls count against the owner, not the
app.

### What you will be asked to do during the Onshape trial

The agent cannot sign in to Onshape for you. When the trial is ready, the agent gives you
an address to open in your browser; you approve the app at Onshape, and the agent records
what comes back. To learn whether another account can approve the app, the same address
is opened once by someone with a different Onshape account, or by you with a second
account if you have one.

### Your choice: who owns the PenguinSlicer Onshape app

**What this is.** An Onshape OAuth app belongs either to a person or to a company or
classroom. The owner decides whose yearly allowance the app's calls are counted against,
and who can edit the app and replace its secret.

**What is true today.** PenguinSlicer has no app. PenguinCAM's development app is
registered somewhere the agent cannot see. The architecture's figures: the hosted service
makes two calls at each sign-in and none otherwise until phase 4, so twenty people each
signing in from two browsers spend about 80 calls of a 2,500 allowance.

**Option A: your own account** (the Developer page, as in the steps above).

- Calls count against your personal allowance: 2,500 a year on a Free, Standard or
  student account.
- Only you can edit the app or replace its secret.
- Any other app you own, PenguinCAM's development app included if it is yours, draws on
  the same 2,500.

**Option B: a company or classroom** (its settings page, Developer section, by one of its
administrators).

- Calls count against the company's or classroom's allowance. For an educator's classroom
  Onshape's table gives 2,500 a year for the whole classroom, shared with every other use
  of the API in it; for a Professional company, 5,000 for each user.
- Its administrators can edit the app, so the app does not depend on one person.
- If PenguinCAM's production app lives there, the two products share that allowance.

**Under either option** a user who signs in spends nothing of their own allowance, and
the allowance stops mattering once the app is public in Onshape's App Store, which you
intend.

**Recommendation.** Option A. It needs nobody else, phase 3's use is a small part of
2,500, and the app's owner matters less once the app is public.

**What is not known.** Which kind of Onshape account you have and so which allowance
applies; where PenguinCAM's apps are registered and how much of that allowance they
spend; and whether an app can be moved from a person to a company later (Onshape's
documentation does not say). If it cannot, publishing from a personal account ties the
public app to that account.

## What the trials will find out

For reference: what the documentation already answers, and what is left for the trials.

**Railway, at a deploy.** The documentation answers the main question, and the answer is
the one the architecture hoped not to get.

- Railway starts the new container first and stops the old one only after the new one is
  up. With a health check configured, "up" means the health check answered; without one,
  it means the container started.
- By default a stopping container gets no time at all: it is signalled to stop and killed
  at once. A setting gives it time to finish; the documentation gives no upper limit for
  it.
- So during a deploy of the slice container, two slice service processes exist for a
  while. The one case the documentation gives where Railway stops the old container
  first is a service with a volume (a persistent disk) attached.
- A push that changes only one service's folders does leave the other service alone, when
  each service is given its folders to watch.

Left for the trials: how long a stopping container can really be given; which of the two
containers the private address reaches while both exist; whether attaching a volume does
give stop-then-start, and how long the gap is; whether the old container keeps serving
when the new one fails to start; what Railway's machines are (processor type and count);
how large a request body Railway passes; and whether progress streams arrive unheld.

**Cloudflare.** The documentation confirms the limits the design uses (100 MB for a
request, 125 seconds without data), that R2 writes a file only if it has not changed, and
that its listings are immediately consistent. Left for the trials: whether progress
streams pass the proxy unheld on the Free plan, whether a daemon's requests are
challenged, whether storing a file again restarts the count of the rule that deletes old
files, and the smallest age that rule accepts.

**Onshape.** Left for the trials: the three questions at the top of step 4, and which
permission each of the two sign-in calls needs.

## When you are done

Tell the agent which steps are finished. It checks each piece of access with a harmless
read (who the Railway token belongs to, the list of R2 buckets, a dry look at the DNS
zone) before it creates anything, and reports what it found.
