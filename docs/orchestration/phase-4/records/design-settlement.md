# Phase 4: the record of settling the design

Written Sun 2026-12-06, Pacific time. What was decided while the review's findings were
folded into [the design](../../../specs/2026-12-06-phase-4-onshape-panel-design.md) and
the shapes were fixed in
[the Onshape integration and the front server](../../../../contracts/onshape-front-server.md),
[the wizard and the front server](../../../../contracts/wizard-front-server.md) and
[the plan of the phase](../../../plans/2026-12-06-phase-4-onshape-panel-plan.md). No
question was asked of the owner; where something was open, the design's recommendation was
taken, else the simplest thing that fits.

## Decisions

| What | Decided | Why |
|---|---|---|
| The review's findings | All 29 taken; two in their cheaper form and one departure for privacy (below) | Each was checked against the code it cites |
| The design's length | 643 lines, 158 more than before, against an aim of about 80 | Two blockers and sixteen material findings each needed text in the body; the review's section was cut to a short list, by group and not one line a finding |
| "The user's own group" | Read as the group a tab would open in | A group of the user's own exists only for a user in no company or classroom |
| The id of a load | One id, the page id: made by the front server at `GET /?in=onshape`, written into the page, used as the reports' `page` | Two findings asked for the reports' `page` and for an id a page whose code never runs still has; this gives both |
| The Connect page reloading | It adds `after=<page id>` to its address | So the Connect page's lines join the wizard's that follow |
| The answer to a pick | The STL's bytes as the body, the name, units and hash in headers | No byte is changed or encoded, and a 7.5 MB part is not decoded on the page's main thread |
| The codes of a pick | A prefix of their own, `onshape.*`, written by the front server | They are the Onshape integration's sentences; the two check scripts were taught the prefix |
| A renewal refused | `front.sign_in_renewing`, a code of the front server's | `GET /api/me` can meet it too, and that request is the page's contract's |
| Telling a second refusal from a first | The front server remembers a refused renewal token for 600 seconds | The page needs no new rule; a second front server costs one more quiet retry |
| 30 picks a minute | Answered with the existing `front.too_many_requests` | Its sentence already fits a part sent too fast |
| An unfilled configuration | Recorded in the pick's line and believed filled; no call to read the element's configuration | The cheaper of the review's two forms; the call is an entry of Known future work |
| An older front server during a deploy | Nothing built | It can happen only at the one deploy that brings the phase, before the extension is registered |
| A sign-in's answers in the log | Not kept whole | They hold the user's e-mail address, and their shape was seen in phase 3 |
| The small scripts | At `/open/<file>`, unhashed, from a folder the wizard's build writes; the front server writes the two pages' markup, fixed in the contract | The scripts are the Onshape integration's and the pages the front server's; the markup is the seam |
| Lines without a sign-in | Four kinds, 120 an hour for an address and 2,000 for all | The pattern of failed sign-ins |
| The development identity and a pick | `onshape.export_failed`, its detail saying there are no tokens | It never signs in with Onshape; the joined test signs in with the stand-in |
| "To be built" | Not used: the new contract says it is built with phase 4 | The convention is for shapes that reach `main` before their code; these reach it in one pull request |
| The fake Onshape's answers | Files under `contracts/examples/onshape-interface/`, every row BELIEVED | One place for a calibration run to correct |
| The part set's contract | Its two sentences that waited for this design now state it; no shape changed | They said the split was open |

## Not done here

- No test was run but the contracts' five check scripts, which pass.
- The guides and details files of the components, the architecture, the plan and
  `CLAUDE.md` are unchanged: the plan gives each to a unit.
- [The owner's guide](../../../guides/onshape-panel-setup.md) is unit JOIN's to write; the
  design and the plan link to it before it exists.
