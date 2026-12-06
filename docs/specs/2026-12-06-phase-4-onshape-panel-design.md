# Phase 4: PenguinSlicer in Onshape's right panel

Written Sun 2026-12-06, Pacific time. This is the design of phase 4 of
[the plan](../plans/penguin-slicer-plan.md#phase-4-inside-onshape): the wizard in Onshape's
right panel and the Onshape integration. It settles what the guides and contracts left to
this design. Where the guides already decide something (the Connect button, the group that
follows the document, a click that adds one part), this document says so in a line and
does not repeat the reasoning. The names and shapes that pass between the page and the
front server are fixed in
[the Onshape integration and the front server](../../contracts/onshape-front-server.md) and
[the wizard and the front server](../../contracts/wizard-front-server.md); how the work is
divided is [the plan of this phase](../plans/2026-12-06-phase-4-onshape-panel-plan.md).

The owner's direction for this phase (Sat 2026-12-05, late evening): write the design and
build it without a probe of real Onshape first, with every behaviour of Onshape that has
not been seen **marked as believed**; use the code in PenguinCAM as the guide; deploy it to
the hosted service so that the owner can test it there; and record enough of what happens
in Onshape's panel that a fault is understood from the log, with little testing by the
owner and few rounds of change and deploy.

## Short answer

- The wizard's page is registered with the PenguinSlicer Onshape app as an **Element right
  panel** extension, at the hosted address with `in=onshape`. No new page is written: it is
  the wizard, in its second home.
- The **Onshape integration** has two halves. Its **browser half** (new, in `onshape/`)
  talks to Onshape's page: it announces itself, asks for a click on a whole part, and reads
  the answer into a **pick**. The **front server** makes every call to Onshape's interface,
  with the tokens in the user's cookie: it resolves a pick to one part and exports that
  part's STL in the document's units.
- A pick becomes a part set of one part, quantity 1, which the wizard treats as it treats
  an uploaded file. Nothing after the Parts step changes.
- A part costs 4 calls to Onshape the first time in an element (5 if the download after
  the export's redirect is counted), and 1 for each further part (2 if so). A repeat click
  on a part already on the plate costs the same as a new part, since only the export shows
  that the bytes are the same.
- Sign-in in Onshape's panel is the Connect button and a small window, as PenguinCAM does
  it in production. The group is the document's company when the user belongs to it, and
  otherwise the group a tab would open in (the owner's decision, Sat 2026-12-05).
- **Everything Onshape says is recorded.** Every message Onshape's page sends, every
  parameter the page is opened with, and every answer of Onshape's interface to a pick but
  an STL's bytes is kept in the log, with one id that ties a page's lines together. One
  command prints the story of a page in Onshape's panel. A page that cannot sign in, or
  whose code never runs, still leaves lines.
- No ceiling on calls is enforced (the owner's decision, Sat 2026-12-05). Every call is
  counted, as now.
- One step is the owner's: adding the extension to the app in Onshape's developer portal
  ([the guide](../guides/onshape-panel-setup.md), written with this phase).

## Terms

Terms of [the plan](../plans/penguin-slicer-plan.md#terms) and
[the architecture](../architecture.md#terms) keep their meaning; **panel** alone stays the
wizard's word for the area it draws in. This design adds:

| Term | Meaning |
|---|---|
| **Onshape's panel** | Onshape's right panel showing the wizard's page. |
| **panel context** | What Onshape tells the page when it opens it in Onshape's panel: the document, the workspace or version, the element, the configuration, Onshape's address, the user and the company. |
| **Onshape's page** | The Onshape document page that embeds Onshape's panel, which the page exchanges messages with. |
| **message** | One `postMessage` between the page and Onshape's page. |
| **pick** | One part the user clicked in Onshape, as Onshape's page reported it: the entry of its selection answer, kept whole. |
| **resolving** | Finding, for a pick, the one part of one Part Studio it means, with its name. |
| **export** | Fetching that part's STL from Onshape. |
| **Onshape's interface** | Onshape's REST API. A **call** is one request to it. |
| **the fake Onshape** | The stand-in for Onshape used by every test: its sign-in and interface (a server), and its page (a page that embeds the wizard's page and answers messages). |
| **page id** | The id of one load of the page in Onshape's panel, carried on every line that load causes in the log. It is the `page` of the page's reports about itself. |
| **the group a tab would open in** | The group of the page's own stored plate while the user still has it, else the user's stored choice, else the first of the user's groups. |

## What was read, and what it rests on

- **PenguinCAM's CNC panel, in production** (`static/source_onshape.js`,
  `frc_cam_gui_app.py`, `onshape_integration.py` on `main` of `6238/PenguinCAM`): the
  page's address and its parameters, `applicationInit`, `requestSelection` for a face,
  the `REQUESTED_SELECTION` answer, the Connect button with its small window, the cookie of
  the embedded kind, and the framing header. These are **seen**.
- **PenguinCAM's print prototype** (`feature/onshape-test-bed`: `print/static/print_onshape.js`,
  `print/onshape_parts.py`): asking for a whole part, resolving a pick in a Part Studio and
  in an Assembly, and the STL export. The owner recalls it working in real Onshape for a
  Part Studio or an Assembly; the notes kept with it say it had not yet run there. It is
  taken as the best guide there is, and everything from it is **believed**.
- **Onshape's documentation**, read Sat 2026-12-05 (the extensions and client messaging
  pages, the limits page, and the public description of the interface): the right panel's
  parameters, the list of messages, the STL export's parameters and its redirect, the units
  call, the assembly definition, and what counts against the allowance. **Believed** until
  seen.

## The address Onshape opens

The extension is registered with the PenguinSlicer app (the one app that already signs
users in) with location **Element right panel**, for the contexts Part Studio and
Assembly, and this address:

```
https://penguinslicer.popcornpenguins.com/?in=onshape&documentId={$documentId}&workspaceId={$workspaceId}&versionId={$versionId}&workspaceOrVersion={$workspaceOrVersion}&workspaceOrVersionId={$workspaceOrVersionId}&elementId={$elementId}&configuration={$configuration}
```

Onshape is believed to add `server`, `companyId`, `userId`, `locale` and `clientId` by
itself. The address names the workspace both ways because Onshape's documentation calls
`{$workspaceId}` and `{$versionId}` deprecated while PenguinCAM's production panel uses
them: whichever Onshape fills in is used.

The page reads the panel context from its own address:

- A value that still holds `{` or `$` was not filled in by Onshape and is treated as
  absent for every use but one: every message to Onshape's page carries the document,
  workspace and element ids as they arrived, because Onshape's page refuses an empty
  workspace id and accepts the unfilled text (seen in PenguinCAM, for a panel opened on a
  version).
- An id (document, workspace, version, element, company, user) is taken only when it is
  24 hexadecimal characters; anything else is absent, and is recorded.
- The configuration is taken as it arrived, cut to 2,000 characters. Unfilled, it is
  absent, and the pick's line says so: a configured Part Studio is then exported in its
  default configuration (a believed row below).
- With no document or no element the page still opens and the Parts step says that
  PenguinSlicer was opened without a document, with what to do (close the panel and open
  it from a Part Studio or an Assembly).

The page keeps the panel context in memory. It is not stored: a reload has it again from
the address.

## Framing and the cookie

- Every page the front server serves may be framed by any `https` host under
  `onshape.com` (PenguinCAM's rule, seen in production; a company on Onshape's Enterprise
  plan uses a host of its own under that name). One more origin, the fake Onshape's page,
  is added by a setting that a hosted front server refuses.
- **The rule for an Onshape host** (`https`, the host `onshape.com` or one ending
  `.onshape.com`, no port) is used in three places: framing, the origin messages go to, and
  the origin a message is heard from. The front server writes the setting's extra origin
  into the page it serves, so the page holds no second list.
- The cookie is unchanged: hosted, it is already the kind a browser sends to an embedded
  page.

## Signing in, in Onshape's panel

As [the wizard's guide](../../wizard/README.md#signing-in) and
[the contract](../../contracts/wizard-front-server.md#inside-onshapes-panel) say: a page
opened in Onshape's panel with no sign-in is the front server's **Connect page**; Connect
opens a small window that makes the trip; an open page whose sign-in runs out shows
Connect in place of the step.

**The Connect page and the small window's last page each run one small script**, since a
button that opens and watches a window needs one. The scripts are the Onshape
integration's, hold none of the wizard's code, and are served at a path of their own that
needs no sign-in. One module of the same folder makes the trip for both the Connect page
and an open page of the wizard.

How the page learns the outcome is settled here. The small window tells its opener when
it can, and the page never depends on that, because a trip through another site can cut
the window off from its opener (PenguinCAM's experience, which is why its panel watches
the window instead):

- Connect opens the small window in the click itself, before any request, so that the
  browser counts it as the user's own act; what happened is recorded afterwards.
- The small window's last page sends its opener the contract's message and closes itself.
- The page also watches the small window. When it has closed, the page asks the front
  server who is signed in. Signed in: the Connect page loads the wizard, and an open page
  goes on with what was refused. Not signed in: the failed sign-in's message, with Connect.
- After 180 seconds with the window still open the page asks once, then goes on watching
  for as long as the window stays open (a first approval of the app may take longer). It
  shows the failure only once the window has closed.
- When the browser blocks the small window, the page says so in place: "Your browser
  blocked the sign-in window. Allow pop-ups for Onshape (the icon at the right of the
  address bar) and press Connect again." The browser keeps that permission for the Onshape
  tab, not for PenguinSlicer.

The unseen trip (no button and no window) is not tried in this phase.

**A different person at the same browser.** The page sends the user Onshape names in the
panel context with every request, and the front server answers a mismatch with the cookie
as not signed in, as the contract says. Because the form of that id is only believed to
equal the id the sign-in reads, the page protects against a loop: if, straight after a
sign-in made by Connect, the front server's user is still not the one the panel context
names, the page stops sending that user, records the two ids' shapes, and works as the
signed-in user. It keeps that finding in the browser's storage for thirty days, for that
pair of ids, so that a later load does not ask for Connect again; each use of the kept
finding is recorded.

## The group

The panel context's company is the document's company (believed). The page chooses the
current group when it opens, before it takes up a stored plate:

1. The page asks who the user is, naming the panel context's company. When the cookie does
   not list that company, this one request makes the front server read the user's groups
   again from Onshape (one call) and keep the company, if the user is in it, in the cookie
   straight after the first group, so that a user in many groups does not lose it again.
   No other request causes a fresh read.
2. The company is among the user's groups: it is the current group.
3. Otherwise (the company is absent, or the user is not in it): the current group is the
   group a tab would open in, without asking the user. The page remembers for 24 hours, in
   the browser's storage, that this user is not in that company, and does not name the
   company again in that time, so that a shared or public document costs its one call once
   a day at most.

Every request then carries the current group, as in a tab. The header names the group in
use, as everywhere. A stored plate of another group is not shown: the page opens the
user's most recent plate of the current group, as in a tab.

The owner's words were "the user's own group". A group of the user's own exists only for a
user in no company or classroom, so the decision is read as step 3.

## The exchange with Onshape's page

The browser half does what PenguinCAM's production panel does, asking for a whole part
where that asks for a face.

```mermaid
sequenceDiagram
    participant O as Onshape's page
    participant P as page
    participant F as front server
    participant I as Onshape's interface
    P->>O: applicationInit
    P->>O: requestSelection, one solid body
    O-->>P: REQUESTED_SELECTION, the pick
    P->>F: the pick, with the panel context
    F->>I: resolve (cached for the element)
    F->>I: export the part's STL
    I-->>F: redirect, then the bytes
    F-->>P: the bytes, the name, the units
    P->>O: requestSelection again
    P->>F: the part, as any part (upload)
```

- **Every message sent** carries the document, workspace and element ids as they arrived
  (Onshape's documentation asks for them on each; PenguinCAM sends them).
- **Sent on load:** `applicationInit`. Onshape's page sends nothing until it has had it.
- **Sent on the Parts step:** `requestSelection` with a message id of its own, a simple
  filter for one entity of type `BODY` and body type `SOLID`. It is sent again after every
  answer, so the next click is heard. Leaving the Parts step sends `stopRequest`; coming
  back sends `requestSelection`.
- **Heard:** `REQUESTED_SELECTION`. An answer whose status is pending is not a pick. Each
  entry of its list of selections is a pick.
- **Every other message** from Onshape's page (`SELECTION` among them) is recorded and
  otherwise ignored.
- **Where messages go.** The target is the origin of the page that embeds this one, as the
  browser gives it, when it passes the rule for an Onshape host; else the panel context's
  `server` when that passes; else any origin, as PenguinCAM's production panel sends. The
  messages carry ids only. The browser drops a message sent to a wrong origin in silence,
  and Onshape's page would then never answer, so `server` alone is not relied on.
- **Whom the page listens to:** a message from the window that embeds the page, whose
  origin passes the rule for an Onshape host. Every message heard, from any origin, is
  recorded.
- **No keep-alive** is sent, as in PenguinCAM. If the record shows Onshape closing an idle
  panel, one is added.

**Reading a pick is one table.** What a `REQUESTED_SELECTION` entry holds for a whole part
is not documented. The browser half does not interpret it: it sends the entry whole to the
front server, whose reader looks for the part's id under each name in a table
(`partId`, `bodyId`, then the others the prototype guessed) and for an Assembly's
occurrence path likewise (`occurrencePath`, `occurrence.path`, `path`). Every row of the
table is marked believed until the record shows it. A calibration run changes rows of the
table, never the code around it.

**The prompt** above the Parts step's list is "Click a part in Onshape." in a Part Studio
and an Assembly alike, since telling the two apart before the first click would cost a
call each time the page opens. The upload area is not shown in Onshape's panel.

**One pick at a time.** The browser half sends the front server one pick, waits for its
answer, then sends the next, in the order clicked.

**A row while a part arrives.** The moment a pick is heard the Parts step shows a row,
"Arriving from Onshape…", with no name and no picture yet; when the bytes come, the row
becomes the part's, or merges into the row of a part already on the plate, raising its
quantity and flashing it. A pick that fails removes the row and shows its notification.
That row is held in memory only: it has no hash yet, so it is never written to the stored
plate. It counts among the parts still arriving, so the Preview step waits for it. A
reload while a pick is in flight loses only that row; the pick's line records it.

## From a pick to a part: the front server's calls

The page sends the pick and the panel context in one request. The front server answers
with the STL's bytes, and with the part's name and units beside them. It makes these calls,
each through its one client for Onshape, so each writes its line and is counted:

| Step | Call | When | Kept |
|---|---|---|---|
| The element's kind | The document's list of elements, asked for this one element | Once for an element | For as long as the front server runs |
| A Part Studio's parts | The Part Studio's list of parts, for the name and to refuse what is not a solid | Once for an element and configuration | 10 minutes |
| An Assembly's instances | The assembly's definition, to walk the pick's occurrence path to one instance of one part | Once for an element and configuration | 10 minutes |
| The units | The document's units | Once for a document and workspace | 10 minutes |
| The export | The part's STL, binary, in the document's units | Every pick | Never |

What is kept is kept in the front server's memory, for at most 256 elements. It is only a
saving: a restart, or a second front server during a deploy, asks again. A pick whose part
is not in a kept list makes the front server ask for that list again, once.

**Calls for each part:**

| Case | Calls |
|---|---|
| First part picked in a Part Studio | 4: kind, parts, units, export |
| First part picked in an Assembly | 4: kind, definition, units, export |
| Each further part in the same element within 10 minutes | 1: export |
| A click on a part already on the plate | The same as a new part |
| If the download after the export's redirect is counted | 1 more for each export |
| A user whose hour-long token has run out | No call: renewing is the token exchange, believed not counted |
| The group of a company the cookie does not list | 1, once a day for that user and company |
| A Connect | 2: who the user is, and their groups |

So a session that picks ten different parts from one Part Studio spends 13 calls, or 23 if
the redirect's download counts. The record settles which.

**Resolving** (ported from the prototype, believed throughout):

- In a Part Studio the pick's part id names a part of the list; its name is the list's.
  A part whose body type is not solid is refused. The configuration is the panel
  context's.
- In an Assembly the pick's occurrence path is walked through the definition's instances
  and sub-assemblies to its last instance, which must be an instance of a part. The
  definition is asked with the panel context's configuration (the assembly's); the part is
  exported with the instance's own configuration, cut to 2,000 characters. The part is
  exported from its own Part Studio, in that Part Studio's own position, and the
  assembly's placement is not applied: the wizard lays parts out itself. The name is the
  instance's, without the number Onshape adds (`Gusset <2>` gives `Gusset`). Onshape's
  standard content (a bolt from its library) is refused.
- Where an Assembly's part is exported from: a part of the open document, from the
  workspace or version the page was opened on; a part of another document, from the
  version the instance names, else from the microversion it names, with the open document
  named as the link document, so that a user who reads the other document only through
  the assembly is not refused.
- No id reaches an address of Onshape's interface unless it is 24 hexadecimal characters.
  A part id is 1 to 100 characters of letters, digits, `_`, `:`, `+`, `=` and `-` (the
  prototype's set, with no `/`), and is percent-encoded as one segment of the path with no
  character left as it is.

**The units.** The document's units call is believed to answer a list of quantity and
unit pairs. Inches give a part in inches, exported in inches; every other answer, an
unreadable answer and a failed call give a part in millimetres, exported in millimetres,
with the reason recorded. The export always names its units, since Onshape's own default
is inches whatever the document says.

**The export** is the prototype's, a second method of the front server's client that
writes the same counted line: the single part's STL, binary, asked with the prototype's
`Accept` value for a stream of bytes on the call and on every hop, and with the tolerances
as Onshape takes them, a chord tolerance of 0.00005 (metres: 0.05 mm) and an angle
tolerance of 0.1309 (radians: 7.5 degrees). Onshape answers with a redirect; the front
server follows up to three by hand, each hop with a line of its own, sending the user's
token only to an `https` host under `onshape.com`, and stops reading at 7.5 MB. A larger
part is refused with the wizard's existing words for a part too detailed; it is not
exported again more coarsely
([Known future work](../plans/penguin-slicer-plan.md#known-future-work) gains an entry).

**The time a pick may take.** The front server gives all of a pick's calls together 60
seconds; past that it answers a failure of its own that the page does not send again by
itself. The page gives one attempt of this request 90 seconds, longer than the front
server's bound, so that it never abandons a pick the front server is still making and
never pays for an export twice.

**Renewing the tokens.** Onshape spends a renewal token when it is used, so two renewals
of one pair, or an old pair written back over a new one, would end the sign-in. So:

- The front server renews before a call when the cookie's own expiry time for the token is
  within 5 minutes or past (PenguinCAM's margin), and once more when Onshape answers a
  call as not authorised.
- Within one front server a user's renewals run one at a time, and it remembers for 2
  minutes which pair replaced a spent renewal token: a second request holding the spent
  token is given the same new pair without asking Onshape.
- An answer that only moves the cookie's thirty days on keeps the newest pair this front
  server holds for the user, never the pair its request arrived with.
- When Onshape refuses a renewal (another front server spent the token first), the page
  is answered a failure it retries quietly; the retry carries the browser's newest cookie.
  Only a renewal token refused a second time answers not signed in, and Connect is shown.

Each renewal, and which of these cases it was, is recorded.

**One limit:** a user may send at most 30 picks a minute. It is the kind of limit every
route has against a page gone wrong, not a ceiling on the allowance, which has none.

## What a user reads when a pick fails

These are the Onshape integration's sentences, the only ones that name Onshape. Each is
an error report with its own code and a test that produces it; the codes and the exact
sentences are in [the contract](../../contracts/onshape-front-server.md#the-refusals).

| What happened | The user reads |
|---|---|
| Onshape refuses or fails the export | "Onshape could not export Shooter Hood Rib, so it was not added." and what to check, as [the wizard's guide](../../wizard/README.md#a-part-that-cannot-be-used) has it |
| The pick is a surface, a sketch or several bodies | That only a solid part can be printed, naming it when it has a name |
| The pick is Onshape's standard content | That parts from Onshape's standard content cannot be added, naming it |
| The pick names no part the front server can find | That PenguinSlicer could not tell which part was clicked, and to click it again; the failure is also a fault to fix, and its line says so |
| The part is over 7.5 MB | The wizard's words for a part too detailed, with "Onshape" for "your CAD program" |
| Onshape does not answer | A quiet retry; then that Onshape did not answer while exporting the part, naming it when it has a name |
| Onshape says it is asked too often (429) | A quiet retry, after the wait Onshape names; the line holds Onshape's own count of what is left |
| The pick's calls together take over 60 seconds | That Onshape took too long to export the part, and to click it again |
| Onshape says the user may not read the document | That Onshape did not let PenguinSlicer read this document, and to check that the document is shared with the user |
| The year's allowance of calls is spent (Onshape answers 402) | The service's two sentences for a failure of the service; the line names the cause |

## What is recorded

The aim: a fault met by the owner in Onshape's panel is understood from the log alone. So,
to begin with, everything is kept; it is cut back only when volume or privacy gives a
reason. Every line a load of the page causes carries its **page id**.

**From the front server itself**, so that a page whose code never runs, or that cannot
sign in, still leaves a record:

| Line | When | Holds |
|---|---|---|
| The page asked for | Every load of the address with `in=onshape` | The page id it made; which page it answered (the wizard, the Connect page, the page for Safari); whether a cookie came and whether it could be read; every parameter's name, each id's value, and for anything else its length and character set and whether it was unfilled; what the browser said of the embedding (the fetch headers and the referring origin); the browser |
| The sign-in's trip | The small window's start and its ending | The page id of the page that opened it, with what the sign-in's lines hold now |
| The user did not match | As it happens | The two ids' shapes, never a name |
| A pick | Each pick, at its end | The pick whole, the panel context, the part found and which rows of the reader's table found it, the units and why, the bytes and triangles, the hash of all the bytes and of the bytes after the STL's 80-byte header, whether the configuration was filled, the calls made, the time taken, or the failure's code |
| A call | Every call to Onshape, as now | The endpoint, the status, the time, and now the page id, which step it served, the hop of a redirect, and Onshape's count of calls left for that endpoint |
| An answer | Every answer of Onshape's interface to a pick or to the fresh read of the groups, but an STL's bytes | The answer whole up to 64 kB (a longer one cut, and marked cut); for a redirect, the host and path it points to, without its query |
| A token renewed | Each renewal | Which case it was, the status and the time, never a token |

The answers of a sign-in (who the user is) are not kept whole: they hold the user's
e-mail address, their shape was seen in phase 3, and the sign-in's own line already says
what was read.

**From the page**, sent in batches:

| Line | When | Holds |
|---|---|---|
| The page opened | Each load, by the wizard's page and by the Connect page | The parameters as the page read them; the page's width; whether the browser gave it its storage; the embedding page's origin; the origin chosen for messages, and why |
| A message heard, a message sent | Every message, from or to any origin | The message whole, up to 16 kB, with its origin and whether it was accepted; a message equal to the one before it is counted, not repeated |
| The sign-in window | Connect pressed; the window opened, blocked, its message heard, closed; each check of who is signed in | Which, how long since Connect was pressed, and the outcome |
| The loop guard, the group chosen | When each happens | The two ids' shapes; which step chose the group |
| A pick heard, sent and ended | Each pick | The pick whole, and at its end the outcome and the time |
| The page's width | When it changes, at most once in 5 seconds | The width |
| A fault of a script | When one of the small scripts fails | Where, cut short |

No token, code, cookie or secret is in any line. Names of parts, documents and companies
are in the answers kept, which is new: until now the log held ids and hashes only. That is
accepted for this phase, and revisited when the Onshape app is made public.

The page's lines reach the front server at most once every 2 seconds, in a batch of at
most 50 lines and 64 kB. The front server keeps at most 600 lines for a page id in an
hour, and at most 3,000 for a user across every page id, since the page id is the
browser's to send; what is over is counted and dropped, never retried.

**Without a sign-in** the same request takes a reduced set: the page opened, the sign-in
window's lines and a fault of a script. Their fields are a fixed list and their values are
cut short; no message and nothing of Onshape's is taken. They are counted for each client
address, as failed sign-ins are, and for all addresses together.

**Reading it.** One command prints the story of a page: given a time span, each page id's
lines in order, one line each, with the calls counted. It is a report of the command that
reads the log bucket. A line of the front server's for a page with no line of the page's
own after it says the page's code did not run. The year's count of calls reports the
redirects' downloads separately, so that either answer to "is the download counted" can be
read off.

**Kept for the fake.** The lines above are the evidence the fake Onshape is corrected
from: a calibration run compares a recorded message or answer with the fake's and changes
the fake, and the reader's table, to match.

## The fake Onshape

Every test uses the fake Onshape; none reaches Onshape.

- **Its interface** extends the stand-in that already plays the sign-in
  (`front/tests/onshape_standin.py`): the list of elements, a Part Studio's parts, an
  assembly's definition with a sub-assembly, an instance with a configuration of its own
  and an instance of another document, the units, and the STL export with its redirect, a
  token that has run out and its renewal, and each refusal in the table above. **Its
  answers are one set of files** under `contracts/examples/onshape-interface/`, each
  marked seen or believed with where the belief comes from; the front server's stand-in
  and the joined suite's both serve those files, so a calibration run corrects one place.
- **Its page** is new, in `onshape/`, outside the folder the wizard's build takes: a page
  that embeds the wizard's page as Onshape does, with the parameters in the address,
  answers `applicationInit` and `requestSelection` in the believed shapes, refuses a
  message without the three ids, and lets a test click a part. It also plays the shapes
  the reader's table must survive: an answer under each believed name, a pending answer, a
  message from another origin, an unreadable answer.

## Where the code lives

- **`onshape/`** (new): the browser half in `onshape/src/` (the panel context, the
  messages, picks sent one at a time, the part set made from the front server's answer,
  the page's lines, the trip by Connect and the two small scripts), the fake Onshape's
  page in `onshape/fake/`, and its guide and details file. Plain JavaScript, tested on
  Node's own test runner as the wizard is. The wizard's build takes `onshape/src/` as a
  third source beside its own two, and a test of the build shows that nothing of
  `onshape/fake/` reaches the built page.
- **The wizard**: a home for Onshape's panel beside the tab's (the trip by Connect, no
  Sign out link, the group as above, the headers of a page in Onshape's panel); the Parts
  step's prompt and arriving row there; nothing else.
- **The front server**: the Connect page; the small window's ending; the path that serves
  the small scripts; the headers of a page in Onshape's panel, with the group read again
  and the different user; renewing tokens; the request that turns a pick into a part; the
  request that takes the page's lines; the framing rule; the report of a page's story.
- **`contracts/`**: a new contract, the Onshape integration and the front server (the two
  requests, the pick's shape, the small scripts' pages, the lines, and the browser half's
  interface to the wizard); the wizard and the front server's contract brought up to this
  design; the part set's contract unchanged in its shapes, saying now where its part sets
  are made.
- **The joined suite**: one test, the page in Chromium inside the fake Onshape's page,
  over the real front server and the fake's interface: Connect, the small window, a click
  on a part, the part on the Parts step. The fake's page runs on another port of the same
  loopback host, so it is another origin and the same site. What the test shows that no
  fast test can: that a real second window makes the trip and tells a real opener, and
  that a real message crosses two origins both ways. It does not show the cookie of a page
  embedded in another site, which stays a believed row, shown by the front server's own
  line at the first hosted use.

A component still depends only on `contracts/`. The wizard's build takes the Onshape
integration's files as it takes its own, and the two meet in the browser through what the
new contract fixes: the panel context, the events of the Parts step, a pick heard and
ended, and the part set.

## New entities and identifiers

| Identifier | Form | Made by | Lives | Used for |
|---|---|---|---|---|
| Page id | The form of the page's own random id (a version 4 UUID) | The front server, at each load of the address with `in=onshape`, written into the page it serves; the page uses it as its reports' `page` | The page's memory; the log | Tying a load's lines together. It grants nothing: no request is accepted or refused by it |
| Message id of a selection request | `penguinslicer-<n>`, counting from 1 in a page | The browser half | The page's memory | Matching Onshape's answer to the request |

Onshape's own ids (document, workspace, version, element, part, company, user) are
Onshape's; PenguinSlicer checks their form and makes none.

## Security

- **Who is defended against:** another site's page, and a stranger with no sign-in. The
  user, the owner and the users of a group are not defended against.
- **The pick and the panel context come from the browser and prove nothing.** They can
  only make the front server ask Onshape, with the user's own tokens, for something that
  user may read; Onshape decides. The checks of each id's form keep a crafted value out
  of the address of a call.
- **The tokens stay in the cookie**, read only by the front server; the page never holds
  one, and makes no request to Onshape.
- **The request that turns a pick into a part** changes nothing but spends calls: it
  needs the sign-in, the wizard's mark and the current group, as every changing request.
- **A redirect** is followed only to `https`, at most three times, with the token only to
  Onshape's own hosts, and with the size limit.
- **Framing** is allowed to Onshape's hosts only. The invariant "only Onshape may embed
  the pages" is kept, widened from one host to Onshape's hosts.
- **Two things now work without a sign-in**, each a stated change to "no browser without a
  signed-in user receives the wizard's code" and "every request needs a signed-in user":
  the small scripts, which hold none of the wizard's code and no secret; and the reduced
  set of the page's lines, which needs the wizard's mark and the origin check, takes a
  fixed list of short fields, and is counted for each address.
- **Messages** carry ids only. They are heard only from the embedding window at an Onshape
  host, and sent to the embedding page's own origin when the browser gives it.
- **The log** holds more than before (above); it holds no secret.

## Restarts and deploys

- A pick in flight when the front server stops is finished or answered as stopping, and
  the page's retry sends it again: a pick is safe to repeat.
- What the front server keeps about elements, and about spent renewal tokens, is lost at a
  restart and asked again; a renewal refused because of it is the quiet retry above.
- A page loaded before this phase's deploy has no home for Onshape's panel and is not in
  one. Only during the one deploy that brings this phase can a page in Onshape's panel
  meet a front server that does not know the two new requests; the extension is not
  registered until after it, so nothing is built for that case.
- The tab's page is unchanged.

## What is believed, and what follows if it is wrong

Each is recorded when it happens, so the first use of Onshape's panel shows it.

| Believed | From | If wrong |
|---|---|---|
| A right panel may be registered on an app made as PenguinSlicer's was, and opens in a Part Studio and an Assembly | Onshape's documentation; PenguinCAM's panel | The owner's step fails in the developer portal; nothing built is lost |
| Onshape adds `server`, `companyId`, `userId` to the address | Documentation | Without the user, a different person is followed only at the next sign-in; without the company, the group a tab would open in is used |
| Onshape's page has the origin `server` names | Documentation | Nothing: the embedding page's own origin is used first |
| `userId` is the id the sign-in reads | Belief | The loop guard above; the header is dropped |
| `companyId` is one of the user's groups' ids for a company's document | Belief | The group a tab would open in is used, and the record shows the two forms |
| `requestSelection` for a body is answered as it is for a face | The prototype; the documentation lists `BODY` | The reader's table is corrected; if Onshape gives no part id at all, the pick is resolved by another route (the select dialog, which the documentation describes) |
| A pick in an Assembly carries an occurrence path | The prototype | The same |
| `{$configuration}` is filled in for a configured Part Studio | Documentation's list of parameters | The default configuration is exported; the pick's line says the configuration was unfilled, and the element's configuration is then read at one more call |
| The parts list, assembly definition and units answer as the documentation says | Documentation | The reader of that answer is corrected from the kept answer |
| The STL export wants the prototype's `Accept` value and names its units `millimeter` and `inch` | The prototype | The export is refused; the kept answer says how |
| The STL export answers with a redirect to an Onshape host that takes the token | Documentation; the prototype | The follow rule is corrected from the kept redirect |
| Two exports of one part, configuration and units give the same bytes | None | A repeat click adds a row instead of raising the quantity. The two hashes in a pick's line show whether only the 80-byte header differs; if so the Onshape integration writes a fixed header, which needs a change to the part set's rule that bytes are never changed |
| The token exchange and a renewal are not counted | Documentation's list of what counts | The count of calls for a session rises by one an hour |
| Chrome sends the cookie and keeps the storage for the embedded page | PenguinCAM in production | The Connect page comes back after every sign-in; the front server's line for the load says no cookie came |
| A small window can be opened from Onshape's panel | PenguinCAM in production | The blocked-window message |

## Outside this phase

Each is an entry of [Known future work](../plans/penguin-slicer-plan.md#known-future-work):
the development copy inside Onshape's panel; a trip to Onshape the user never sees;
exporting an over-size part again more coarsely; adding every part of an assembly at once,
with its counts; a part's quantity read from an assembly; a keep-alive, if the record
shows a need; reading a Part Studio's configuration when the address gives none; cutting
back what the log keeps of Onshape's answers.

## Differences from the documents as they stand

This is the list of what changes elsewhere with this phase.

- **The wizard's guide and details:** the Parts step's prompt in Onshape's panel is one
  sentence, "Click a part in Onshape.", not one for a Part Studio and one for an Assembly.
  The page learns a sign-in's outcome by watching the small window as well as by its
  message. The group in a document of a company the user is not in is the group a tab
  would open in. The row of a pick is in memory only until its bytes come.
- **The front server's guide and details:** the same decision on the group, in place of a
  refusal ("What Onshape tells a panel"); framing allowed to every Onshape host; the
  table of calls filled in with the figures above; renewing tokens built, in place of "Two
  requests renewing the tokens at once"; the names of parts in the log; plain pages that
  run a script; the docstrings that say renewing is not built and that a plain page holds
  no script.
- **The contract of the wizard and the front server:** the section on Onshape's panel
  brought up to the above. `X-PenguinSlicer-Group` there is the current group, as in a
  tab, not the document's company; the company travels only on the request that asks who
  the user is, in a header of its own, and only that request causes a fresh read; the rule
  that a request without the group header makes the front server find the document's
  company from Onshape is removed. The page id's header. The path of the small scripts,
  open without a sign-in, beside the rule that every file of the wizard needs one. The
  framing rule's value. The code for a renewal that must be tried again.
- **A new contract:** the Onshape integration and the front server.
- **The error report's contract:** the Onshape integration's codes, with their kinds.
- **The architecture:** "To confirm before building on it" loses what this design settles
  and keeps what only use will show; the log's section gains the new lines.
- **The plan:** phase 4's state, the Onshape integration's component, and the new entries
  of Known future work.
- **`CLAUDE.md`:** the `onshape/` component's row, and how a page's story is read.
- **The mockup** is unchanged.

## Adversarial review (folded in)

Two reviews against the code, nine lenses each. Every finding was taken into the body:

- Blockers: the Connect page could not run or be recorded (the small scripts, the front
  server's line for every load, the reduced lines without a sign-in); messages went only
  to `server` (the embedding page's origin first).
- Tokens: renewals racing, and an old pair written back (the four rules of renewing).
- The group: the request that reads again named; the company kept after the first group;
  "the user's own group" read as the group a tab would open in.
- A pick: the 60 second bound under a 90 second attempt; the arriving row in memory only;
  a code of its own when Onshape does not answer; an Assembly's configuration and linked
  documents as the prototype has them; the export as a second method of the client.
- Names: **panel** keeps the wizard's meaning; the page id is the reports' `page`, made by
  the front server.
- The seam between the wizard and the browser half fixed in the new contract.
- Beliefs added: the same bytes from two exports; the `Accept` value; `server`'s origin.
- The loop guard kept across loads; a Connect's 2 calls counted.
- Minor, taken: the 180 seconds, the blocked-window sentence, the part id's form, the
  tolerances as sent, 429, the three ids on every message, the cap on a user's lines, the
  fake's answers in one set of files, what the joined test shows.
- Minor, in its cheaper form: an unfilled configuration is recorded and believed filled,
  not read at a call; an older front server during a deploy is accepted.
- One departure from the first design, for privacy: a sign-in's answers are not kept whole.

By lens: identity, single source, state and concurrency, layering, succession and
vocabulary each had findings, all taken; configuration and secrets, security and
proportionality pass, with the two things that work without a sign-in stated under
Security.
