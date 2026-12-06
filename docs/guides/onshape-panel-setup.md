# PenguinSlicer in Onshape's right panel: setting it up and trying it

This guide is for the owner of the PenguinSlicer app in Onshape. It says how to add the
right panel to the app, how to open it, and what to try first, in order. Nothing in
PenguinSlicer's own tests has met real Onshape: everything it knows of Onshape's panel is
believed, and the first use is what shows it. Each step below says what is believed and what
to tell the agent when Onshape does something else. The last section is for the agent who
reads the record afterwards.

## Adding the right panel to the app

The panel is added to the existing PenguinSlicer app, the one that already signs users in to
`https://penguinslicer.popcornpenguins.com`. No new app is made.

1. Open Onshape's developer portal (`https://cad.onshape.com/appstore/dev-portal`), choose
   **OAuth applications**, and open the PenguinSlicer app.
2. Open its **Extensions** tab and choose **Add extension**.
3. Fill in the form:
   - **Name:** PenguinSlicer
   - **Description:** Lay out and slice parts for the 3D printer
   - **Location:** Element right panel
   - **Context:** Inside Part Studio. If the form takes one context only, save this
     extension and make a second, the same in every field, with the context Inside assembly.
   - **Action URL:** exactly this, on one line:

     ```
     https://penguinslicer.popcornpenguins.com/?in=onshape&documentId={$documentId}&workspaceId={$workspaceId}&versionId={$versionId}&workspaceOrVersion={$workspaceOrVersion}&workspaceOrVersionId={$workspaceOrVersionId}&elementId={$elementId}&configuration={$configuration}
     ```

     The dollar sign goes inside the braces. The address names the workspace twice on
     purpose: Onshape's documentation calls one form old while PenguinCAM's working panel
     uses it, and PenguinSlicer takes whichever Onshape fills in.
   - **Icon:** optional.
4. Save. If the app must be subscribed to before its extensions show, subscribe the company
   or classroom you test in, as PenguinCAM's extension needed.

**Believed:** that a right panel can be added to an app made as PenguinSlicer's was, and that
it opens in a Part Studio and an Assembly. **If the portal refuses** the location, the
context or the address, tell the agent the portal's exact words and which field. Nothing
built is lost.

## Opening the panel

Open a document in Chrome, open a Part Studio, and find PenguinSlicer's icon among the panels
at the right edge of the window. Click it.

## What to try, in order

Work through these in order and note the time of each (Pacific time is fine). If a step
goes wrong, stop there and tell the agent what you saw and the time: the record of each
load of the panel is kept, and the time finds it.

1. **Open it in a Part Studio.** The first time in this browser the panel shows one
   button, Connect. *Believed:* the panel loads at all inside Onshape. *If the panel is
   blank or shows an error,* tell the agent; the record says whether the page arrived and
   whether its code ran.
2. **Press Connect.** A small window opens, goes to Onshape (it may ask you to approve
   PenguinSlicer), then says you are signed in and closes by itself. The panel then shows
   the wizard on the Parts step, with "Click a part in Onshape." *Believed:* a small window
   can be opened from Onshape's panel, and the panel keeps the sign-in afterwards. *If the
   browser blocks the window,* the panel says so and how to allow it; allow it and press
   Connect again. *If Connect comes back after you are signed in,* tell the agent: the
   browser did not keep the sign-in for the panel.
3. **Click a part** in the graphics area. A row saying "Arriving from Onshape…" appears,
   and a few seconds later the part's name and picture, in the document's units.
   *Believed:* how Onshape reports a click on a whole part, how its interface lists parts,
   and how it exports one. *If nothing happens,* or the panel says it could not tell which
   part was clicked, tell the agent: the record holds Onshape's message whole.
4. **Click the same part again.** The row's count goes to 2. *Believed:* two exports of
   one part give the same bytes. *If a second row appears instead,* tell the agent.
5. **Click another part.** A second row appears.
6. **Go on to Layout, slice, and download,** as outside Onshape. Nothing after the Parts
   step is new. *If the panel is too narrow to use,* drag its edge wider and tell the agent
   how wide it would go.
7. **Open it in an Assembly** and click a part inside it, then a part inside a
   sub-assembly. Each arrives under its own name, without Onshape's number in angle
   brackets. *Believed:* how a click in an Assembly says where the part sits, and how
   Onshape's interface describes an assembly. *If either fails,* tell the agent.
8. **Open a document of another company, or a public document.** A part from it still
   arrives; the plate is your own group's. *Believed:* which company Onshape names for a
   document. *If PenguinSlicer says it may not read the document,* tell the agent whether
   Onshape itself lets you open and export that part.
9. **Open the panel in a second Chrome profile** signed in to Onshape as someone else, or
   in the same profile after signing in to Onshape as another person. The panel asks for
   Connect again rather than working as the first person. *Believed:* the id Onshape gives
   the panel for its user is the same id the sign-in reads. *If the panel keeps asking for
   Connect after every sign-in,* tell the agent: PenguinSlicer then stops comparing the
   two and works as the person signed in, and the record says so.

Every call PenguinSlicer makes to Onshape counts against the app's yearly allowance. A part
costs about four calls the first time in a Part Studio and one or two after; the steps above
cost a few dozen in all.

## For the agent who reads the record

Every load of the page in Onshape's panel has a page id. The front server records the load
itself, the sign-in's trip, every pick with every call it made and every answer of Onshape's
but the STL, and the page sends its own lines: every message heard from and sent to
Onshape's page whole, the small window's steps, the group chosen, each pick heard, sent and
ended. No token, code, cookie or secret is in any line.

The story command prints, for each page id in a span, its lines in order, one line each,
with the calls to Onshape counted. The Connect page's load and the wizard's that followed it
are tied by the second's heading. From the front server's folder:

```
make -C front log ARGS="--report panel --since 2h"
make -C front log ARGS="--report panel --since 2026-12-07T19:00:00-08:00 --until 2026-12-07T20:00:00-08:00"
make -C front log ARGS="--report panel --since 1h --folder /path/to/a/log/folder"
make -C front log ARGS="--event panel_message_heard --since 2h --json"
make -C front log ARGS="--report onshape"
```

The first three print stories; the fourth prints one kind of line whole, for a message the
story cuts short; the last is the year's calls, the downloads after an export's redirect
counted apart.

Every reading of Onshape is a table or a file, each row marked believed, so that a
correction from the record is a change of a row, not of the code around it:

| What is believed | Where it is read |
|---|---|
| The names under which a click names its part, and an Assembly's path to it | `front/src/penguin_front/pick_reading.py`, `PART_ID_ROWS` and `PATH_ROWS` |
| The kind of an element, a Part Studio's parts, an assembly's definition, the instance's number in its name, the units | `front/src/penguin_front/pick_reading.py`: `element_kind`, `part_in_studio`, `walk`, `INSTANCE_NUMBER`, `units_of` |
| The export's parameters and the redirect it answers | `front/src/penguin_front/picks.py`: `EXPORT_ACCEPT`, `EXPORT_UNITS`, `may_follow`, `token_may_go` |
| The fake Onshape's answers to those calls | `contracts/examples/onshape-interface/`, with its README marking each |
| The messages with Onshape's page: asking for a whole part, the answer, a pending answer | `onshape/src/onshape-panel.js`, its opening comment; the fake's in `onshape/fake/fake-onshape.js` and `contracts/examples/onshape-front/selection-answer-*.json` |
| The address's parameters and their forms | `onshape/src/open/open-context.js`, `PARAMETERS` |
| The panel's user is the signed-in user; the panel's company is a group | `wizard/src/panel-user-guard.js`, `wizard/src/panel-group.js` |

A calibration run compares a recorded message or answer with the fake's and corrects the
fake's file and the reading's row together, as
[the contract's section on the fake Onshape](../../contracts/onshape-front-server.md#the-fake-onshape)
says.
