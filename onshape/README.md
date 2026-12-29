# The Onshape integration

The Onshape integration is the part of PenguinSlicer that makes it work inside Onshape's right
panel. It has two halves. The **browser half**, in this folder, runs in the page shown in
Onshape's panel: it reads what Onshape tells the page when it opens it, talks with Onshape's
page around it, sends each part the user clicks to PenguinSlicer's server, and hands the wizard
the part that comes back. The **server half** is in the front server, which makes every call to
Onshape's interface with the user's own sign-in; it is described in
[the front server's guide](../front/README.md). The design is
[the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md), and what
passes between the halves is fixed in
[the Onshape integration and the front server](../contracts/onshape-front-server.md). The
builder's names and figures are in [README-details.md](README-details.md).

## What it does for the user

The user opens PenguinSlicer from a Part Studio or an Assembly in Onshape, and the wizard
appears in Onshape's right panel. The first time in a browser the panel shows one button,
**Connect**, which opens a small window where the user signs in with Onshape; the window
closes itself and the wizard appears. After that the user only ever sees the wizard.

On the Parts step the panel says "Click a part in Onshape." Each click on a whole part in
Onshape's graphics area or list adds that part to the plate, with quantity 1; a second click
on the same part raises its quantity. The part arrives in the units of its document, inches
or millimetres, so the user never says which. A row saying "Arriving from Onshape…" appears
the moment the click is heard, and becomes the part when its file has come; while its
request is being tried again, the row says "Taking longer than usual; still trying…".

A click that says exactly what an earlier click on a part of the plate said (the same
document, place, element, configuration, part, instance and state of the workspace) costs
nothing: the part's quantity rises and its row flashes at once, and nothing is asked of the
server or of Onshape. Any difference, a change to the part included, makes it a new click,
whose part is fetched again. The page keeps that memory with the plate in the browser.

The panel asks Onshape for a click only once the user's sign-in is known to work: when the
panel opens, the server renews the sign-in if its hour is ending, and when that fails the
panel shows Connect at once, centred where the step would be with its sentence above it, as
on the Connect page.

A click that cannot become a part says why in a sentence of this integration's, which are the
only sentences of PenguinSlicer that name Onshape: a surface or several bodies is not a solid
part; a part from Onshape's standard content cannot be added; a part too detailed to print
here; Onshape not answering or not letting PenguinSlicer read the document; and so on, each
with what to do. Since every try costs calls against Onshape's yearly allowance, a click is
tried at most three times when it fails after reaching the server, whatever the failure; then
its row goes and the panel says
that Onshape did not answer about the part, naming it when its name is known, and to click it
again later. When Onshape asks PenguinSlicer to wait, the panel waits that long, says so with the
time in the user's own time zone, and asks again by itself.

## How it is built, and why

- **The browser half never calls Onshape and holds no secret.** It talks only to PenguinSlicer's
  own server, at its own address, which holds the user's Onshape sign-in in its encrypted
  cookie. So nothing in the page can be used to reach a user's Onshape account.
- **It reads as little of Onshape's messages as it can.** What Onshape's page says about a
  clicked part is not documented. The browser half does not interpret it: it sends the whole
  entry to the server, whose one table of names finds the part in it. When real Onshape is
  seen to say it differently, that table changes, not the code around it.
- **Up to three clicks are fetched at once,** a further one waiting its turn, and the parts
  join the list in the order the clicks were made, whatever order they come back in. A click
  on a part still being fetched raises that part's count and fetches nothing more. Each
  click's work at the server is bounded (a minute, five for a very large assembly read through
  its bill of materials), and the server answers every request within a minute and a half, under
  the hosting's limit on a silent request: "still reading" when the work goes on, after which
  the page asks again and its request joins the same work, so a click is read once however
  many times it is sent; after five seconds its
  row says it is still waiting for Onshape. A click refused shows one red line of its own, with
  Try again only when trying again could help; the same click refused the same way again
  replaces that line rather than adding another. A part whose
  bytes do not match what the server says it sent is asked for once more.
- **One request for a click is open with Onshape at a time,** and one that Onshape ends
  without a click is asked again only after the retry policy's growing waits, so that no
  answer of Onshape's can make the panel send messages in a tight loop.
- **Signing in is the way PenguinCAM's panel signs in, which is known to work in Onshape.**
  The Connect button opens a small window in the press itself, so that the browser counts it
  as the user's own act. The page learns how the trip ended both from the window's message
  and by watching the window close, since a trip through another site can cut the window
  off from the page. After three minutes with the window still open the page asks once who
  is signed in, and keeps watching. When the browser blocks the window the page says so, and
  how to allow it.
- **A browser may keep the sign-in from the panel,** as Safari, Firefox and Brave do. The Connect
  page then asks the browser for it at a second press of Connect. Where the browser refuses, the
  page says so and offers PenguinSlicer in its own tab.
- **Two small scripts run without a sign-in:** the Connect page's and the small window's last
  page's. They hold none of the wizard's code and no secret, and are served at a path of
  their own, so that a browser without a sign-in still receives nothing of the wizard. The
  Connect page, like the wizard's page, greets Onshape's page with the opening message as it
  loads, as PenguinCAM's panel does whether or not anyone is signed in: what Onshape does
  with a panel that stays silent is not known.
- **Messages to Onshape's page go to the origin the browser says embeds the page,** when it is
  an Onshape address; else to the address Onshape named; else to any, as PenguinCAM's panel
  sends, since a message sent to a wrong origin is dropped in silence. Messages carry ids only.
  The page listens only to the window that embeds it, at an Onshape address.

## Everything that happens is recorded

The owner's first requirement is that a fault met in someone's Onshape can be understood
from the server's log alone. So the page records, in lines it sends to the server in batches,
every message it hears from or sends to Onshape's page (whole, up to 16 kB, a run of identical
ones counted rather than repeated), what it was opened with (the names of what Onshape filled
in, its width, whether it is framed and by whom, whether the browser gave it its storage),
each step of a sign-in by Connect, the loop guard and the choice of group, each click from
heard to sent to ended, the panel's width when it changes (at most once in five seconds), and
any fault of its scripts. Lines go at most every two seconds, at most fifty and 64 kB at a
time, each batch once and never again, and at once when the page is hidden or left. A page
holding more than 200 unsent lines drops the newest and says how many. No token, code of a
sign-in, cookie or secret is ever in a line; the values in the page's address are not, only
the names of the ones it took. Without a sign-in only five kinds are kept: the page opened,
the messages sent to Onshape's page, the sign-in window's steps, the checks of who is signed
in, and a fault of a script.

## The fake Onshape's page

No test reaches Onshape, whose calls are counted against a yearly allowance. Tests use the
fake Onshape: its interface stands in the front server's suite, and its page is here, a
plain page that embeds the wizard's page in a frame as Onshape's panel does, answers its
messages in the shapes Onshape uses, and has a button for each click a test can play: a part in
a Part Studio, a part in an Assembly, the same part after a change, a pending answer, an
answer with no part in it, a message from another origin, and the part named in each of the
other ways the server's table tries. It answers a stop as Onshape does, with two messages, and
always gives the panel a user and a company. It refuses, and lists, any message that lacks the
three ids Onshape asks for. Every behaviour of Onshape it plays is marked as seen (in
PenguinCAM's panel in use, or in the owner's first use of this panel in real Onshape on Sun
2026-12-06) or believed, with where the belief comes from.

## What is believed, and what follows if it is wrong

The owner's first use in real Onshape, on Sun 2026-12-06, showed a click's shape in a Part
Studio and in an Assembly (the part, the instance path in an Assembly, the workspace's state),
the two answers to a stop, and the user and company in the panel's address. What is still
believed, each recorded at its use so that the log shows which way it went:

| Believed | If wrong |
|---|---|
| The user Onshape names is the user the sign-in reads | The loop guard stops naming the user, and the page works as the person signed in |
| A small window can be opened from Onshape's panel, and Chrome gives the embedded page its cookie and storage | The blocked-window sentences; Connect each time, which the server's line for the load shows |
| The workspace's state in a click changes whenever the part changes | A changed part keeps its old shape on a repeat click; removing it and clicking it again mends that |
| The browser's file chooser opens from the page inside Onshape's panel, for the History's Put back from a file (stage 3 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)); no test reaches real Onshape to try it | The chooser does not open, and the user puts the file back from PenguinSlicer in a browser tab, as the wizard's guide says. Each press writes a line to the server's log saying how it ended (a file, none, or no answer before the user left), the file's size and whether it could be read, never its name or contents, so the first use shows which way it went |
| The History's Download saves a file from inside the panel, by the same link as the sliced file's Download, which was seen working there | The file is not saved, and a browser tab downloads it. No line records the file's request, so only the user sees whether it worked ([the backlog's entry](../docs/plans/penguin-slicer-plan.md#small-leftovers-of-stage-3s-page)) |

## Limits

| Limit | Figure |
|---|---|
| One attempt of a click, from sending until the answer begins | 120 seconds (the server answers within 90, "still reading" when it must) |
| All the work on one click, however many times it is sent | 300 seconds |
| Clicks fetched at once | 3 |
| A click still being fetched before its row says it is waiting | 5 seconds |
| Tries of a click when Onshape does not answer | 3 |
| Clicks remembered for one part | The 20 newest |
| Lines held unsent | 200 |
| A batch of lines | 50 lines and 64 kB, at most every 2 seconds |
| A message kept in a line | Its first 16,384 characters |
| The width recorded | At most once in 5 seconds |
| The small window | 520 by 720; asked about once after 180 seconds open |
