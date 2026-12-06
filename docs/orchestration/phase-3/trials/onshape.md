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
