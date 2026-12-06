# Trial: Onshape's approval page for the PenguinSlicer app, Sat 2026-12-05 about 20:20 PT

Made by the owner in Chrome, signed in to Onshape, with no secret and nothing running at the
return address. The question: can an app of type "Integrated cloud app" start a sign-in
from a page outside Onshape? Onshape's documentation describes the type only as how an app
is shown to users ([the documentation brief](../research/onshape-docs-brief.md)).

The address opened: `https://cad.onshape.com/oauth/authorize` with `response_type=code`, the
app's client identifier (its trailing `=` sent as `%3D`), `redirect_uri` of
`http://localhost:6238/signin/callback`, `scope` of `OAuth2ReadPII OAuth2Read` and a `state`.

| Question | What Onshape did (seen) |
|---|---|
| Does an Integrated cloud app's sign-in start from outside Onshape | Yes. Onshape showed its page "Authorize application" |
| What the approval page shows | The app's name twice, its summary, the signed-in account's email address, and the two permissions as "Application can read your profile information" and "Application can read your documents", with the buttons "Authorize application" and "Deny" |
| The authorize address at `cad.onshape.com` (the one PenguinCAM's code uses) | Accepted |
| A return address of `http://localhost:<port>` for this type of app | Accepted: after approval the browser went to `http://localhost:6238/signin/callback?code=<code>&state=<the state sent>` |
| The code's form | 24 letters and digits |
| The state | Returned unchanged |

Not seen by this trial: the exchange of the code for tokens (it needs the secret), the
tokens' lengths, the answers about the user and their groups, an account other than the
app owner's approving the app, and the approval page on a second sign-in (whether it is
shown again).

# Calibration run: the first real sign-ins, Sat 2026-12-05 21:58 and 22:01 PT

Made by the owner in Chrome with the app owner's own Onshape account, twice: at the hosted
address (`https://penguinslicer.popcornpenguins.com/signin`, release `ec29848`, read from the
front service's log at Railway) and, three minutes later, at the development address with the
calibration command (`make -C front onshape-calibration`), whose record of shapes and lengths
is [onshape-calibration.json](onshape-calibration.json). Both signed in. No token, code, name
or id is recorded here.

| Question | What Onshape did (seen) |
|---|---|
| The exchange of the code for tokens at `https://cad.onshape.com/oauth/token`, HTTP Basic client authentication | 200, in 0.9 s at the hosted address |
| The token answer's fields | `access_token`, `refresh_token`, `expires_in`, `token_type` (`bearer`, lower case), `scope` (`OAuth2ReadPII OAuth2Read`), and no other |
| The tokens' lengths | Access token 24 characters, refresh token 32 |
| `expires_in` | 3437 at the second sign-in, 163 s after the first: what was left of the first sign-in's hour, not a new 3600. Whether the access token itself was the same one was not recorded |
| The code and the `state` in the callback | The code 24 characters; the `state` (43 characters) returned unchanged |
| `/users/sessioninfo` under the two scopes | 200, with `id` (24 characters) and `name`, and `email`, `firstName`, `lastName`, `oauth2Scopes` (4097) and some thirty fields in all; `jsonType` `BTUserOAuth2SummaryInfo` |
| `/companies?activeOnly=true&includeAll=false` for an account in one group | 200, `items` of one entry with `id` (24 characters), `name`, `type` 0, `admin`, `state` and more; `next` and `previous` null |
| The calls of one sign-in | Two (`/users/sessioninfo`, `/companies`), each about 50 ms, besides the token exchange |
| The owner's groups | One, "Popcorn Penguins"; kept 1, dropped 0 |
| The cookie's size | 435 bytes hosted, 428 at the development address, against its limit of 3,800 |
| The approval page on a sign-in by an account that had already granted the app | Believed not shown at the hosted address, from the log alone: the callback came one second after the browser was sent to Onshape. Nobody recorded what the browser showed |

**The stand-in corrected from this run:** its tokens were 22 characters each and are now 24
(access) and 32 (refresh); its `token_type` was `Bearer` and is `bearer`; the token answer's
fields and the two calls' fields are marked seen.

**The stand-in differs still, and says so:** it always answers `expires_in` 3600.

**Not seen by this run:** an account other than the app owner's approving the app (the most
doubtful item, and the next sign-in to make); an account in no company or classroom; whether
`/companies` lists a classroom (the group seen has `type` 0, and what a classroom's `type` is
was not seen); whether the token exchange counts against the yearly allowance (Onshape's
usage view shows it: two calls for each sign-in if not, three if so); a refused approval; how
long a code is good for; an account of an Onshape Enterprise.
