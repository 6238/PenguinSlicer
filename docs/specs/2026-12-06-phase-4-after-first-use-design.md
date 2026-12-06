# Phase 4 after its first use in Onshape

Written Sun 2026-12-06, Pacific time. The owner used the panel in real Onshape that morning
([the design of phase 4](2026-12-06-phase-4-onshape-panel-design.md)). A click in a Part
Studio and in an ordinary Assembly worked end to end. This document is the design of what
that use showed must change. The owner decided each choice in it the same morning.

## What was seen

- A click's shape: `selectionType` `BODY`, the part's id in `selectionId`, the workspace's
  microversion in `workspaceMicroversionId`, and in an Assembly `occurrencePath`, a list of
  instance ids from the top level down to the part. An instance id may hold a slash.
- Stopping the request is answered by two messages, a `REQUESTED_SELECTION` with status
  `STOPPED` and a `STOPPED_REQUEST`.
- The panel's address carried the user and the company, and the company was the user's group.
- The export's redirect pointed to `cad-usw2.onshape.com/modelexport`, which took the token.
- A linked part was exported from its own document at the version the assembly names.
- A first click cost 4 calls and one download, as designed.
- For one very large assembly with linked sub-assemblies, Onshape answered the definition
  call with `500` every time, under the owner's own Onshape session too. Its bill of
  materials answered.
- Onshape refused (`400`) to renew the tokens of a cookie made the night before. The cause
  is not known.
- A failing click was sent again about once a second, some 50 times in two minutes.
- Onshape's count of the year's calls rose by 17 at most across those 50 calls answered
  `500`: answers of `500` are not counted.

## Retrying: one policy

This holds for every part of PenguinSlicer that a user or a printer depends on: the page,
the front server, the slice service and the printer connector. It does not hold for the
commands used to deploy or develop PenguinSlicer.

**A retry** is a request made again because it failed. Asking a healthy thing for news on a
timer (the printer's status, the small sign-in window being watched) is not a retry.

1. **The waits grow.** After each failure the wait before the next attempt is the one
   before it times 1.414, from a first wait of about one second, each spread by up to a
   tenth either way. So: 1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45 seconds.
2. **The ceiling is 60 seconds.** From there a retry is made every 60 seconds.
3. **Inside PenguinSlicer a retry may go on for ever.** The page asking the front server,
   the front server asking the slice service or the buckets, the connector asking the front
   server or the printer: each may keep trying at the ceiling for as long as it runs. Where
   the page today stops after 300 seconds and offers Try again, it still does.
4. **A request to an outside service ends within about 300 seconds.** Onshape is the one
   outside service; the printer and the buckets follow rule 3 (the owner's decision).
5. **A request that spends a call to Onshape is tried at most three times,** then fails,
   and the user is told which part and to click it again later. The one exception is the
   bill of materials of an assembly whose definition Onshape cannot give: it is tried up to
   five times, each try waiting 60 seconds for an answer, within rule 4's 300 seconds.
6. **An answer of `5xx` from Onshape is a failure of that call.** It is retried under
   rule 5, and never treated as the front server being out of reach.
7. **One request's answer may wake a waiting one once.** When some request of the page is
   answered, a request waiting to retry is sent at once, a single time in that request's
   life. After that only its own growing waits, the user's Try now, or the user's Try again
   send it. A request stopped at 300 seconds is not woken at all.
8. **No sequence is fast for long.** Whatever else happens on the page, one failing request
   makes at most 12 attempts in any 60 seconds. A test holds this for the page with other
   requests being answered every second.
9. **A person may hurry a long wait or stop it.** While the wait before the next attempt is
   longer than 15 seconds, the panel's amber line, which already counts down, offers two
   links: **Try now**, which makes the attempt at once, and **Stop**, which ends the retries
   of everything waiting and shows the red line with Try again, as after 300 seconds. The
   printer connector, which nobody sits in front of, has neither.

**What changes to meet it.**

- The page: the waits and ceiling above in place of 1, 2, 4, 8, 16, 30; rule 7 in place of
  waking every waiting request at every answer; rules 5 and 8; rule 9's two links; the same
  waits for sending a plate again while the slice service stops and for opening a progress
  stream again.
- The front server: the same waits and ceiling for following a slice job, storing a sliced
  file and collecting at start, which go on as now until they succeed or the server stops.
  Rule 6 for a pick.
- The printer connector: the same first wait, ratio and ceiling for its requests of the
  front server, its acknowledgements and its telemetry, in place of 5 seconds doubling to
  60. They never end, as now. Its download, upload and start, which already end, keep
  their ends and take the same waits.
- The figures live in one place for each language (the page's constants, a Python module
  the front server and the connector's code each hold), with one test in each that the
  sequence is the one above.

## A click in an assembly whose definition Onshape cannot give

When Onshape answers the definition call with `5xx`, the front server resolves the click
another way, in the same request:

1. It asks for the assembly's bill of materials, top level only. Each row names the
   instance it stands for (`relatedOccurrences`) and where its source is (`itemSource`: the
   document, the version or workspace, the element, the part id when the row is a part, the
   configuration, whether it is standard content).
2. The row whose instance is the first id of the click's path is the click's branch. If the
   row is a part and the path has one id, that is the part.
3. Otherwise the row is a sub-assembly: the front server asks for that sub-assembly's
   definition and walks the rest of the path in it, as it walks a whole path today.
4. If that definition fails too, or no row matches, the click fails with the sentence for a
   part PenguinSlicer could not find, and the line says which step failed.

This costs two more calls for the first click in such an assembly. Both answers are kept as
the others are. That a sub-assembly's definition answers, and holds the levels below it, is
believed.

## The sign-in is checked when the panel opens

The page in the panel does not listen for clicks until it knows the user's sign-in can
reach Onshape. Its opening request of who the user is, made from the panel, has the front
server renew the user's tokens when their hour has passed or is within five minutes of
passing. Renewed: the answer carries the new cookie. Refused: the answer is "not signed in"
and the page shows Connect at once, before the Parts step asks Onshape's page for a click.
A renewal is believed not to be counted against the year's calls; the log shows each one.

**The renewal's form** is brought to exactly what PenguinCAM sends in production, since
that is seen to work. The reason Onshape gave for a refusal is kept in the line, without
any token.

## Connect in place of a step

The Connect button, where it replaces a step's content in an open page, sits as it does on
the Connect page: centred in the step's area, with its sentence above it, at every width
from 320 px.

## A repeat click that costs nothing

The page remembers, for each part on the plate that came from Onshape, what the click that
brought it said: the document, the workspace or version, the element, the configuration,
the part's id, the occurrence path and the workspace's microversion. A later click that
says the same raises that part's quantity and flashes its row, with no request to the
front server and no call to Onshape. Any difference, the microversion's included, is a new
click and is exported. The memory is kept with the stored plate.

## A row that is waiting says so

An arriving row whose request is being retried shows the retry's words, as a part being
uploaded does ("Taking longer than usual; still trying…"). When the tries are spent the row
goes and a notification, in the Onshape integration's sentences, names the part when its
name is known and says that Onshape did not answer and to click the part again later.

## The fake Onshape, corrected by what was seen

Every behaviour in "What was seen" is marked seen in the fake Onshape's interface and page
and in the reading tables, with this date. The fake gains the bill of materials, a
definition that answers `500`, an instance id with a slash, and the two messages that
answer a stop. The owner's saved bill of materials becomes the example it plays, with every
name and id replaced.

## What is believed still

| Believed | If wrong |
|---|---|
| A renewal is not counted | One call for each panel opened more than an hour after the last use |
| A second selection request while one is open cancels the open one | The page keeps one open at most whatever Onshape does; an answer for another request asks nothing again |
| An instance id beginning with `I` is one a pattern made, followed to its seed | The click fails with `onshape.path_not_followed`, which tells the user to click the part in its Part Studio; the line's `walk` says where the walk stopped |
| The microversion in a click changes whenever the part changes | A changed part would keep its old shape on a repeat click; removing it and clicking again mends it |

## Differences from the documents as they stand

- The wizard's guide and details, "Retrying": the waits, the ceiling, the single wake, the
  two links, three tries for a call to Onshape.
- The contract of the wizard and the front server: the same figures; the opening request
  that renews.
- The contract of the Onshape integration and the front server: the second route for an
  assembly, its two new steps in the lines, the three tries, what an Onshape `5xx` answers.
- The front server's guide and details: the three loops' waits; the renewal at opening.
- Printer delivery's guide and details, and the contract of the connector and the relay
  where it gives waits: the connector's waits.
- The plan: the standing requirements gain "Retrying", which points here.
- The design of phase 4: its list of what is believed loses what is now seen.
