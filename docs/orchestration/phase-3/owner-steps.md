# Phase 3: what the owner does before the first deploy

Written Sat 2026-12-05, Pacific time. Two things only you can do, in either order: register
the PenguinSlicer Onshape app, and make two credentials at Cloudflare R2. Each ends with
values stored in the Keychain, and one value, the Onshape app's client identifier, given to
the agent in the conversation. When both are done the agent can bring PenguinSlicer up at
`https://penguinslicer.popcornpenguins.com`.

PenguinSlicer has one hosted environment, production (your decision of Sat 2026-12-05).
Where this guide and
[the earlier access guide](access-for-the-agent.md) differ, this one is right.

## What ends up in the Keychain

Five values, each stored with `make secret-set` in `~/agents/control` on the Mac, under
exactly these names:

| Name | What it is | From |
|---|---|---|
| `PENGUINSLICER_ONSHAPE_CLIENT_SECRET` | The Onshape app's secret | Part 1 |
| `PENGUINSLICER_R2_ACCESS_KEY_ID` | The front server's credential for its two buckets: its id | Part 2 |
| `PENGUINSLICER_R2_SECRET_ACCESS_KEY` | The same credential: its secret | Part 2 |
| `PENGUINSLICER_LOG_R2_ACCESS_KEY_ID` | The credential that only reads the log bucket: its id | Part 2 |
| `PENGUINSLICER_LOG_R2_SECRET_ACCESS_KEY` | The same credential: its secret | Part 2 |

For each: `make secret-set SCOPE=popcornpenguins NAME=<the name>` and paste the value when
asked. Use the same scope you used for `RAILWAY_API_TOKEN`, which reached the agent.

Three of the five are secrets in the full sense: the Onshape app's secret and the two secret
access keys. The two access key ids are identifiers, useless without their secret keys; they
are stored the same way only because each is copied from the same Cloudflare page as its
secret, as one pair.

The Onshape app's **client identifier is not a secret**: it appears in the address bar of
every user who signs in. Paste it to the agent in the conversation; it is kept as a plain
setting in the repository.

The names start with `PENGUINSLICER_` because the agent's container already holds
`ONSHAPE_CLIENT_ID` and `ONSHAPE_CLIENT_SECRET` for PenguinCAM's development app, and the
two products' secrets must not be mixed up.

When all five are stored, re-enter the agent's shell from the Mac and resume the session, as
you did for the Railway token: secrets reach the agent only when its shell starts.

## Part 1. Register the PenguinSlicer Onshape app

1. Sign in at `https://cad.onshape.com` with your own Onshape account.
2. Open `https://cad.onshape.com/appstore/dev-portal`, or click your account icon at the top
   right, then **My account**, then **Developer**.
3. Open **OAuth applications** and click **Create new OAuth application**.
4. Fill in the form:

   | Field | Value |
   |---|---|
   | Name | `PenguinSlicer` |
   | Primary format | `com.popcornpenguins.penguinslicer` |
   | Summary | `Slices parts and sends them to a 3D printer.` |
   | Redirect URLs | `https://penguinslicer.popcornpenguins.com/signin/callback` and `http://localhost:6238/signin/callback` |
   | Type | The same type PenguinCAM's app has, if the form shows it; otherwise **Integrated Cloud App** |
   | OAuth URL | Leave blank |
   | Permissions | Tick **Read profile information** and **Read documents**. Leave every other box unticked |

5. Click to create the application. Onshape shows the secret once and never again: store it
   straight away as `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`.
6. The client identifier is on the app's **Keys and secret** tab. Paste it to the agent in
   the conversation; it is not a secret.

Notes on the form:

- **Name and Summary** are what a user sees when Onshape asks them to approve the app.
- **Primary format** is an identifier users never see. Onshape's help says it cannot be
  changed after the app is registered. The value above is a suggestion; any unique name in
  that style works.
- **Redirect URLs** must be entered exactly as written, with no slash at the end: Onshape
  refuses a sign-in whose return address is not on the list. The first is the hosted
  service. The second is the copy that runs from the Mac at port 6238. Whether an address
  can be added later is not stated in Onshape's documentation, so enter both now.
- **Type**: Onshape's documentation does not say which type suits a web service that will
  later run in Onshape's right panel. Tell the agent which you chose.
- **Permissions**: PenguinSlicer never writes to Onshape. Reading documents is not used
  until PenguinSlicer runs in the panel; it is asked for now so that nobody has to approve
  the app a second time.

## Part 2. Make two credentials at Cloudflare R2

The two buckets already exist: `penguinslicer-state` and `penguinslicer-log`. You make two
credentials, each limited to named buckets. The agent's own Cloudflare token cannot make
credentials, on purpose.

### Where the page is

1. Log in to the Cloudflare dashboard with the account that holds `popcornpenguins.com`.
2. In the left menu go to **Storage & databases**, then **R2**, then **Overview**.
3. On that page find **Account Details**, and beside **API Tokens** click **Manage**.

The dashboard may word these slightly differently from Cloudflare's documentation, which is
where these steps come from. You are in the right place when you see a button to create an
API token and a list of R2 tokens.

### Credential 1: the front server's

1. Click the button that creates an **Account API token**. (If only a user token is offered,
   that works too. An account token keeps working if your own user is ever removed from the
   account, which is why it is preferred.)
2. Name it `penguinslicer front server`.
3. Permission: **Object Read & Write**.
4. Choose to apply it to **specific buckets only**, and select both `penguinslicer-state` and
   `penguinslicer-log`. Select no other bucket.
5. Leave the expiry (TTL) at "forever" and the address filter empty.
6. Create it. The next page shows the values once:
   - **Access Key ID**: store as `PENGUINSLICER_R2_ACCESS_KEY_ID`.
   - **Secret Access Key**: store as `PENGUINSLICER_R2_SECRET_ACCESS_KEY`.

   The same page shows a token value and an endpoint address. Neither needs storing: the
   agent already knows the endpoint.

### Credential 2: the one that only reads the log bucket

1. Create another **Account API token** the same way.
2. Name it `penguinslicer log reader`.
3. Permission: **Object Read only**.
4. Apply it to **specific buckets only**, and select `penguinslicer-log` alone.
5. Create it, and store:
   - **Access Key ID** as `PENGUINSLICER_LOG_R2_ACCESS_KEY_ID`.
   - **Secret Access Key** as `PENGUINSLICER_LOG_R2_SECRET_ACCESS_KEY`.

This second credential is what an agent uses to read what happened: the command that reads
the log bucket, and the deploy check. It cannot read the state bucket
and cannot write anywhere.

### If you see a third bucket

`penguinslicer-trial-1206` is a leftover of the agent's trial, kept for a few days to see
when R2 deletes old files. Do not select it for either credential. The agent removes it.

## What happens next

Once the five values and the client identifier have reached the agent, it:

1. Writes the client identifier into the repository's settings file and runs the setup
   command, which first checks that every value it needs is present, then tries each
   credential before anything is deployed: with the front server's, it writes and deletes
   one small file in each bucket; with the read-only one, it lists the log bucket and makes
   sure a write is refused. A credential that fails stops it there, naming it.
2. The setup command gives the front server its secrets at Railway, and the agent deploys.
3. Asks you to make the first real sign-in: you open
   `https://penguinslicer.popcornpenguins.com` in Chrome and approve the app at Onshape. That
   first sign-in is also how the agent learns what real Onshape answers, which until then is
   known only from Onshape's documentation and PenguinCAM's code.

Still yours to decide, with no hurry: what starts a deploy when a change merges. The choice
and its options are in
[the hosting design](../../specs/2026-12-05-phase-3-hosting-design.md), under "The owner's
choice: what starts a deploy".
