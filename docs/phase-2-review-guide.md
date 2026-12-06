# Phase 2: the guide for the owner's review

What the owner's review of Wed 2026-12-02 asked for is built, and is described in [the guide to the build of the review's feedback](phase-2-feedback-review-guide.md).

**Read this guide first.** The printer work built after it, from 0df33aa on, has a guide of
its own, read after this one:
[the guide for the owner's review of the printer work](printer-review-guide.md). Its opening
lists the statements of this guide the printer work has since changed.

Phase 2 is the wizard and the front server outside Onshape, on one machine, with the slice
service. Its "Done when", in [the plan](plans/penguin-slicer-plan.md#phase-2-the-wizard-and-the-front-server-outside-onshape-on-one-machine),
is: a user on one machine opens the wizard in a browser, adds parts from STL files, lays them
out, slices them through the slice service on that machine, inspects the preview and
downloads the sliced file from the Send step. Whether the phase is done is the owner's to say.
This guide says what to look at, what falls short, and which builders' decisions the owner
may want to overrule.

The building ran from Fri 11-27 15:20 PT to Sat 11-28 09:55 PT, when the last batch before
this guide merged (`main` at 3d84761). Every figure below comes from a batch's record and is named with it.

**Written against `main` at 0df33aa** (Sat 11-28 10:39 PT). The printer work of phase 5,
built since against a simulated printer, changes three things this guide describes, each
marked where it stands: the front server's command now runs the relay as well, so the
header shows the printer-status icon reading "No printer" and the Send step says that no
printer is paired ([1.1](#11-see-it-running)); the header is as tall as the
mockup's; and the Send button has its caret and menu when a printer is paired (both in
[the wizard's departures from the mockup](#the-wizard-departures-from-the-mockup)). Nothing
else here is changed by it; what it changed in the wizard's and the front server's guides is
listed in [the changes to the reviewed guides](orchestration/printer/changes-to-reviewed-guides.md).

**Words used here.** A **batch** is one piece of the building, done by one builder agent on
its own branch and merged through one pull request. Each batch wrote a **record** under
[orchestration/phase-2/records/](orchestration/phase-2/records/), with its decisions, the
targets it missed, what it left undone and what the owner should look at. A **review round**
is one reading of a batch's pull request by an agent that did not write it. A **fast suite**
is a component's own `make test`: no real Orca, no network beyond the machine, no fixed
ports. The **joined suite** is [together/](../together/README.md), which runs the real front
server and the real slice service together and drives the real wizard over them in Chromium.
The **stand-in Orca** is the slice service's small program that pretends to be Orca in tests;
the **real Orca** is Orca Slicer 2.4.2, the pinned version. The **mockup** is
[the print wizard mockup](mockups/print-wizard/index.html), version 8, the reference for the
look. All other terms are those of [the plan's Terms](plans/penguin-slicer-plan.md#terms).

The guide has five parts:

1. [What to look at, and in what order](#1-what-to-look-at-and-in-what-order)
2. [What falls short of a target](#2-what-falls-short-of-a-target)
3. [Decisions the owner may want to overrule](#3-decisions-the-owner-may-want-to-overrule)
4. [Choices that are the owner's](#4-choices-that-are-the-owners)
5. [How it was built and checked](#5-how-it-was-built-and-checked)

## 1. What to look at, and in what order

### 1.1 See it running

**Inside the agent container.** The owner's Mac reaches only the container's published
ports, so the documented addresses (`127.0.0.1:8600` for the front server, `127.0.0.1:8640`
for the slice service) cannot be opened from the Mac. The orchestrator starts a running copy
for the owner on a published port: open **http://localhost:6238/** in Chrome on the Mac.

**On any other machine,** start the three components as
[Running phase 2 on one machine](../front/README-details.md#running-phase-2-on-one-machine)
says, from the repository's root, in two terminals. Batch together-2 ran these commands from
a clean checkout and batch closing-leftovers ran them again before its walk; both found that
they work as written
([together-2, decision 15](orchestration/phase-2/records/together-2-browser-and-wizard-seam.md#decisions-made),
[the walk's page](orchestration/phase-2/look/final/README.md)).

```
make -C slice install
make -C wizard install
make -C front install
```

Terminal 1, the slice service (stays running, on `127.0.0.1:8640`):

```
uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice
```

Terminal 2, the wizard's build, then the front server (stays running, on `127.0.0.1:8600`):

```
make -C wizard build
PENGUIN_DEV_IDENTITY=1 uv run --project front python -m penguin_front serve
```

Then open `http://127.0.0.1:8600/` in Chrome. Ctrl-C stops each server. The front server
signs in a made-up user, "Development User", at once; there is no Onshape and no printer.
(On `main` since 0df33aa the same command also runs printer delivery's relay, so the header
shows the printer-status icon reading "No printer", and the Send step says that no printer
is paired beside its Download.)

### 1.2 The walk to take as a user

The real parts of the Popcorn Penguins' robot are in
[contracts/examples/parts/real/](../contracts/examples/parts/real/).

**The walk batch closing-leftovers took.** On Sat 11-28 08:53 to 08:54 PT a script drove
Chromium through this path with the real Orca, once with the panel at 320 px and once at
680 px; nobody walked it by hand
([the walk's page](orchestration/phase-2/look/final/README.md),
[closing-leftovers, decision 11](orchestration/phase-2/records/closing-leftovers.md#decisions-made)).
To take it as a user:

1. On the Parts step, with "millimetres" chosen, add `elevator-block-bottom-inner.stl` and
   `pulley-v3.stl`; raise the block's quantity to 4.
2. Press Next to the Settings step and leave it as it is; press Next to the Layout step,
   where the page has placed the five instances. Leave them where they are.
3. Press Next to the Preview step. While the slicing card runs (about 5.5 s with the real
   Orca), refresh the tab: the page comes back on the Preview step, says the plate was still
   slicing when you left, and follows the same slice job.
4. Look at the result: the layer preview of the real sliced file (344 layers).
5. Press Next to the Send step and press "Download the sliced file". The browser saves it;
   the notification reads "Downloaded the sliced file of 5 instances (4.2 MB)."
6. Go back to Parts and raise the pulley to 2, then press the Send step's circle: the page
   stays and says "Preview first: the plate is not sliced yet." Press the Preview circle: the
   new pulley is placed clear of the blocks and the six instances are sliced again.
7. Press Next to the Send step and download again: "Downloaded the sliced file of 6
   instances (4.3 MB)."

**Steps this guide adds, which no walk of phase 2 took.** Each was built and tested in its
own batch, and none was walked against the real servers:

- On the Layout step: drag an instance; turn one with the round handle beside the selection
  (holding Shift snaps it to 45°); select one and click one of the blue patches its faces
  show to lay it there; press Arrange
  ([the wizard's guide, Moving, turning and looking](../wizard/README.md#moving-turning-and-looking)).
- On the result: drag the layer bar, open the colour key and the "?".
- In advanced mode, set First layer height to 9 mm and slice: the failure says "The slicer
  cannot use these print settings together on this printer. This plate changes First layer
  height from the profile.", with Back to Settings. The real-Orca suite slices this case
  ([final-fixes-slice-contracts, For the owner to look at](orchestration/phase-2/records/final-fixes-slice-contracts.md#for-the-owner-to-look-at)).
- Walk it again at another panel width; the script took it at 320 px and 680 px only.

### 1.3 The pictures of each step beside the mockup

Look first at [look/final/](orchestration/phase-2/look/final/README.md): the walk above at
320 px and 680 px, every step pictured beside the mockup's picture of the same step,
made on Sat 11-28 08:53 PT with the real Orca. Then each step's own folder, made by the
batch that built the step, at 320, 480, 520 and 680 px, mockup on the left, built page on
the right:

| Folder | What it shows | Made again by |
|---|---|---|
| [look/wizard-2/](orchestration/phase-2/look/wizard-2/index.html) | The panel as a whole: header, step tabs, panel line, tooltips, notifications, the confirmation, the retry lines | `make -C wizard look` |
| [look/wizard-3/](orchestration/phase-2/look/wizard-3/) | Each kept part's picture as its row shows it | `make -C wizard look-parts` |
| [look/wizard-4/](orchestration/phase-2/look/wizard-4/index.html) | The Parts step in each state | `make -C wizard look-parts-step` |
| [look/wizard-5a/](orchestration/phase-2/look/wizard-5a/index.html) | The Settings step and advanced mode | `make -C wizard look-settings-step` |
| [look/wizard-5b/](orchestration/phase-2/look/wizard-5b/index.html) | The Layout step, with its frame rates in `frame-rate.json` | `make -C wizard look-layout-step` |
| [look/wizard-6/](orchestration/phase-2/look/wizard-6/index.html) | The slicing card and the failures | `make -C wizard look-preview-step` |
| [look/wizard-7/](orchestration/phase-2/look/wizard-7/index.html) | The layer preview's renders and figures on the first trial's plates | `make -C wizard measure-preview` |
| [look/wizard-8/](orchestration/phase-2/look/wizard-8/index.html) | The result, the expired message and the Send step | `make -C wizard look-result-send` |
| [look/together-2/](orchestration/phase-2/look/together-2/) | The first walk against the real servers, at 520 px | by hand |

Where the built page differs from the mockup on purpose, Part 3 lists it
([Departures from the mockup](#the-wizard-departures-from-the-mockup)).

### 1.4 The owner's part of each of the two trials

Phase 2 opened with two trials, the risks the wizard's guide named
([The risks to try first in phase 2](../wizard/README.md#the-risks-to-try-first-in-phase-2)).
A builder ran each and did not wait for the owner's part.

**The first trial: the layer preview without a graphics card.** One method of drawing met
the target on all three heavy plates and the Preview step is built on it
([wizard-1a, The answer](orchestration/phase-2/records/wizard-1a-trial-preview.md#the-answer)).
The owner's part:

- Look at the renders, one by one, in
  [wizard/trials/preview/report.html](../wizard/trials/preview/report.html) (judge the chosen
  method, C, only from C's renders), and at the built view's renders in
  [look/wizard-7/](orchestration/phase-2/look/wizard-7/index.html).
- Measure the frame rate in Chrome on the Mac, whose target is 30 frames a second with a
  graphics card. Run `make -C wizard trials-serve` on the Mac, then open
  `http://127.0.0.1:8610/preview/c-progressive.html?plate=blocks-12-supports` and run
  `window.trial.turn(60)` and `window.trial.dragLayers(60)` in the console
  ([the trial's README](../wizard/trials/preview/README.md)). The three sliced files are not
  in the repository (git ignores `wizard/trials/sliced/`); the trial's README says how to make
  them with the real Orca. Inside the container the page must be served on a published port
  instead (`make -C wizard trials-serve HOST=0.0.0.0 PORT=6238`), which the running copy holds
  until it is stopped.
- The same 30 frames a second for the Layout step: start phase 2, add the eight real parts
  with quantities making 150 instances, and drag one in Chrome on the Mac
  ([wizard-5b, For the owner to look at](orchestration/phase-2/records/wizard-5b-layout-step.md#for-the-owner-to-look-at)).

**The second trial: laying on a face, auto-orient and Arrange on real parts.** All three met
their times. The owner's part:

- Look at each real part's picture in
  [wizard/trials/geometry/pictures/](../wizard/trials/geometry/pictures/), with the table
  "Each part, as a person would see it" in [the trial's notes](../wizard/trials/geometry/README.md),
  and say whether the chosen orientation and the patches are what a person would choose.
  Look first at [Elevator Block Bottom Inner](../wizard/trials/geometry/pictures/elevator-block-bottom-inner.png):
  auto-orient turns it upside down, 82.6 mm tall, and its builder was not sure a person would
  ([wizard-1b](orchestration/phase-2/records/wizard-1b-trial-geometry.md#for-the-owner-to-look-at)).
  The three elevator blocks are the parts whose offered faces changed after the oracle test
  (below).
- Look at the two arranged plates of 150 instances,
  [the spacers](../wizard/trials/geometry/pictures/arrange-spacers-150.png) and
  [the mix](../wizard/trials/geometry/pictures/arrange-mix-150.png): they pass, and the
  packing is uneven.
- **Still wanted from the owner:** round parts exported from Onshape at its coarse and fine
  settings. Until they arrive, the pulley is the only real round side the rules have met.

### 1.5 The oracle test

The oracle test uses the real Orca, in a test and never in the product, to check that every
face the wizard offers to lay a part on slices. It slices every offered pose of the eight
real parts, one instance alone, with the default profiles and supports off. On its last run
all 56 poses sliced, 0.5 to 1.6 s each
([check-last-fixes-wizard, item 8](orchestration/phase-2/records/check-last-fixes-wizard.md#the-findings)).
Run it from the repository's root, after `make -C slice install`; it takes about 80 s:

```
flock /var/tmp/penguin-locks/real-orca.lock slice/.venv/bin/python -m pytest -s -p no:randomly slice/tests_orca/test_offered_faces.py
```

Each pose prints its outcome and time. What it changed in the wizard is in Part 3
([Faces offered](#faces-offered-to-lay-a-part-on)).

### 1.6 The joined suite, and how to run it

The joined suite runs the real front server and the real slice service, each started from
its own start command on a port the system chooses, and drives them as the wizard does: over
HTTP, and in Chromium with the real wizard. It covers the phase's "Done when", every row of
the architecture's table "The slice container restarts"
([What a restart does](architecture.md#what-a-restart-does)), and the scenarios listed in
[the record of the seam between the wizard and the front server](orchestration/phase-2/seam-wizard-front.md#which-scenarios-the-joined-suite-adds).
From the repository's root:

```
make -C together install
make -C together test
make -C together test-orca
```

`test` uses the stand-in Orca and builds the wizard first: 37 tests, 80.7 to 85.5 s in three
runs ([closing-leftovers, The suites](orchestration/phase-2/records/closing-leftovers.md#the-suites)).
`test-orca` is the two walks with the real Orca, one over HTTP and one in Chromium; it takes
the shared lock for the real Orca itself: 2 tests in 4.8 s. Each server's output is kept in
`slice.log` and `front.log` in the test's temporary folder.

### 1.7 Which documents to read, in this order

1. This guide.
2. [The plan, phase 2](plans/penguin-slicer-plan.md#phase-2-the-wizard-and-the-front-server-outside-onshape-on-one-machine)
   and its [Standing requirements](plans/penguin-slicer-plan.md#standing-requirements).
3. [The wizard's guide](../wizard/README.md), above all
   [How well it must do it](../wizard/README.md#how-well-it-must-do-it) (every figure against
   its target) and [What is undecided or unmeasured](../wizard/README.md#what-is-undecided-or-unmeasured).
4. [The front server's guide](../front/README.md) and
   [the slice service's guide](../slice/README.md), each from its section "What is undecided
   or unmeasured".
5. [The architecture](architecture.md), for [What a restart does](architecture.md#what-a-restart-does)
   and [What is undecided](architecture.md#what-is-undecided).
6. The two records of the seams:
   [the front server and the slice service](orchestration/phase-2/seam-front-slice.md) and
   [the wizard and the front server](orchestration/phase-2/seam-wizard-front.md).
7. [The joined suite's README](../together/README.md).
8. The batches' records, listed in
   [orchestration/phase-2/README.md](orchestration/phase-2/README.md), for any decision
   below.

## 2. What falls short of a target

Each item gives the figure, the target, where it was measured and whether anything a user
does is affected. Every measurement was made on an aarch64 Linux machine of 8 processors,
shared with up to three other builders, with no graphics card, in headless Chromium 159,
unless the item says otherwise. Items whose figure is close to its target and whose fix is
a choice are set out in full in Part 4.

### The wizard

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| The main thread held at the press that starts a drag, 150 instances of the real parts | 0.28 to 0.29 s, three runs ([wizard-9](orchestration/phase-2/records/wizard-9-back-reload-reports-whole.md#targets-missed); 0.39 to 0.49 s earlier in [wizard-5b](orchestration/phase-2/records/wizard-5b-layout-step.md#targets-missed)) | never over 250 ms | `make -C wizard measure-layout` | A short stall as a drag starts on a full plate of large parts. On 150 spacers 0.21 to 0.23 s, met. See [Part 4](#the-layout-steps-hold-at-the-start-of-a-drag) |
| The main thread held by the layer preview of the heaviest plate | over 250 ms in two runs of five: 251 ms loading, 340 ms turning ([wizard-7](orchestration/phase-2/records/wizard-7-layer-preview-view.md#targets-missed)) | never over 250 ms | `make -C wizard measure-preview` | A short stall now and then on the heaviest plate |
| The page's memory at the heaviest plate | 992 to 1,016 MiB over five runs ([wizard-7](orchestration/phase-2/records/wizard-7-layer-preview-view.md#targets-missed)) | under 1,024 MiB | the layer preview alone, not inside the Preview step | Met with 8 to 32 MiB to spare; see [Part 4](#the-layer-previews-memory-at-the-heaviest-plate) |
| The first layer drawn within 5 s of opening the Preview step | not measured from the step's opening; 0.8 to 1.7 s from the fetch of the sliced file | 5 s | the view alone | Unknown; the time the Preview step spends before the fetch is not in the figure ([final-fixes-wizard, Targets missed 3](orchestration/phase-2/records/final-fixes-wizard.md#targets-missed)) |
| The layer preview's worst frame rate | 8.6 frames a second on two paths ([wizard-7](orchestration/phase-2/records/wizard-7-layer-preview-view.md#targets-missed)) | 10 typical (met: 15 to 20 on the three heavy plates, 29.9 on a small one); no target for the worst | `make -C wizard measure-preview` | A frame or two that lag |
| The full look at rest of the heaviest plate | 6.5 s from opening, 1.1 s after a turn | none set | the same | The finer look arrives after the first layer, which comes in 1.7 s |
| The look while the view moves | infill shows on the sides of round parts | the full look, at rest | by eye | Only while turning or dragging the layer bar |
| 30 frames a second with a graphics card, in both 3D views | not measured | 30 | only on the Mac | The owner's part ([1.4](#14-the-owners-part-of-each-of-the-two-trials)) |
| Sending the largest part | needs about 1 Mbit/s of upload speed, or each attempt is cut at 60 s and tried again without end ([wizard-2, Targets missed 9](orchestration/phase-2/records/wizard-2-skeleton-panel.md#targets-missed)) | none set | worked out: 7.5 MB in 60 s | A user on a slow connection sees "Taking longer than usual; still trying…" for good |
| The slicing card while the slice service is down | keeps its last figure, with no line, for up to 30 s after the slice service is back ([closing-leftovers](orchestration/phase-2/records/closing-leftovers.md#targets-missed)) | none set | the final review's walk: down 22 s, frozen 31 s | Yes; see [Part 4](#the-slicing-card-frozen-while-the-slice-service-is-down) |
| "Where to look on the part" under Details of the two empty-layers failures | not shown ([wizard-6, Targets missed 3](orchestration/phase-2/records/wizard-6-submit-follow-failures.md#targets-missed)) | the guide's Details | by reading | The slice service sends no such sentence |
| Each filament's colour in the open Filament menu | only the chosen filament's colour shows, in the closed menu ([wizard-5a](orchestration/phase-2/records/wizard-5a-settings-step.md#targets-missed)) | the guide | the pictures | Slightly |
| A part's warning split into what is wrong and what to do | the first sentence can end early at an abbreviation followed by a capital ("e.g. PLA") ([wizard-4](orchestration/phase-2/records/wizard-4-parts-step.md#targets-missed)) | the guide | by reading | None on `main`: no warning of the slice service holds one |
| A failed sign-in trip | shows the refusal where the request was made, not the phase 3 message; the quiet moment the trip waits for does not count an open menu or confirmation ([together-2](orchestration/phase-2/records/together-2-browser-and-wizard-seam.md#targets-missed)) | the phase 3 form in the guide | the joined suite | Only if the trip fails, which on one machine it does not |

### The faces offered to lay a part on

- **Three faces the real Orca slices are no longer offered**: a 606 mm² face of each of the
  three elevator blocks, whose first layer is under one line across
  ([oracle-offered-faces](orchestration/phase-2/records/oracle-offered-faces.md#targets-missed)).
  The target is the plan's "an instance laid on any face of its part's convex hull". A user
  cannot lay those blocks on those faces. Part 3 has the decision.
- **The slice service still refuses some poses the wizard offers**, all on made shapes, none
  on a real part: a twelve-pointed star prism is offered four patches of its bounding box on
  which it rests on its tips; the slice service then names the instance and says to lay it on
  a face of its own or to use supports with a raft. The pinned Orca refuses a part resting
  only on edges unless supports and a raft of two layers are on
  ([slice-5, Targets missed 1](orchestration/phase-2/records/slice-5-stop-log-restarts.md#targets-missed)).
- **No rule and no test** for a round side of fewer than 18 facets or a part modelled at an
  angle to its axes: no part in the repository has either
  ([wizard-1b](orchestration/phase-2/records/wizard-1b-trial-geometry.md#not-done)).
- The oracle test is run with the default profiles and supports off only.

### The front server

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| The fast suite's time | 7.4 to 9.7 s, three runs ([closing-leftovers](orchestration/phase-2/records/closing-leftovers.md#the-suites); 7.3 to 7.7 s on one worker earlier, [check-last-fixes-servers](orchestration/phase-2/records/check-last-fixes-servers.md#targets-missed)) | "finishes in seconds" | `make -C front test` | No; see [Part 4](#the-front-servers-fast-suite-at-7-to-10-seconds) |
| The version and "do not cache" on every answer | missing on the web server's own answer to a request it cannot read at all (a malformed request line, headers over its limit) ([front-1](orchestration/phase-2/records/front-1-project-and-rules.md#targets-missed)) | every answer, whatever its status | by reading | No: the page retries such an answer quietly |
| "Refused before the body is read" | a body of up to 7.5 MB is received whole, onto the front server's disk, before its own checks see it; a plate configuration's limit is 1 MB ([final-fixes-front](orchestration/phase-2/records/final-fixes-front.md#targets-missed)) | refused before it is read | a test | No; a bound for each route is phase 3's, at the host |
| Idle connections | past 400 the front server accepts no more until one closes | none set | by reading | Only under abuse; phase 3 limits one client at the host |
| When a slice ended | the moment its "done" report reached the front server: within milliseconds on an open stream, up to 30 s late when the stream had to be opened again ([front-3](orchestration/phase-2/records/front-3-parts-and-slices.md#targets-missed)) | the slice's end | by reading | A sliced file may be kept up to 30 s past its two hours |
| Another user's slice job in the log | the attempt is logged, but named as another user's only when the front server follows that slice job ([front-4](orchestration/phase-2/records/front-4-streams-files-two-hours.md#targets-missed)) | told apart | by reading | No; the log only |
| The fast suite, any number of times | one run of about thirty failed one test under load; the test is not known and was not caught again in 29 more runs ([final-fixes-front](orchestration/phase-2/records/final-fixes-front.md#targets-missed)) | never fails | `make -C front test` | No |
| The front server's stop while it follows a quiet slice | 5.1 s ([together-1](orchestration/phase-2/records/together-1-front-slice-seam.md#targets-missed)) | none in phase 2 | the joined suite | No: the next front server follows the slice again |
| A user in sixty groups | a cookie of 10,360 bytes against a browser's limit of about 4,096 ([front-2](orchestration/phase-2/records/front-2-identity-pages-configuration.md#targets-missed)) | it must fit | a test with made-up figures | Not in phase 2, which has one made-up user; see [Part 4](#a-user-in-sixty-groups-whose-cookie-passes-4-kb) |

Two faults found by batch check-last-fixes-servers are left, both checked on `main`: an
answer of the slice service nested deeper than Python's reader goes would raise an error the
front server does not catch where it reads the slice service's answers and progress streams;
and a stored record that names another slice job of the same user makes the sweep delete that
other slice job's sliced file early. The front server never writes such a record and the
slice service never sends such an answer
([check-last-fixes-servers, Not done](orchestration/phase-2/records/check-last-fixes-servers.md#not-done)).

### The slice service

| What | Figure | Target | Where measured | A user affected |
|---|---|---|---|---|
| The four text settings (notes, extra solid infill layers, the two infill rotation templates) | accept at most one character each ([slice-2](orchestration/phase-2/records/slice-2-settings.md#targets-missed)) | "keep every slicing setting reachable" | the table of settings | Yes, in advanced mode; see [Part 4](#the-four-text-settings-take-one-character) |
| A value inside a setting's bounds that Orca refuses against another setting | now answered with the slice service's own sentence naming the settings the plate changes, and Back to Settings; only one such refusal of Orca's was measured (a first layer higher than the nozzle is wide) ([final-fixes-slice-contracts](orchestration/phase-2/records/final-fixes-slice-contracts.md#targets-missed)) | "fails at once, not inside Orca" | the real-Orca suite | The failure comes after Orca has started, and does not say which setting Orca refused |
| A remedy that offers to try again on a failure the contract marks not worth repeating | five remedies (profiles that cannot be read, a sliced file that cannot be saved, a request not offered, a request that names no user, a failure nobody foresaw), checked on `main` | "a remedy never proposes an action that cannot help" | by reading | Yes, rarely; see [Part 4](#remedies-that-offer-to-try-again) |
| A deploy of the slice container | loses up to 60 s of the slice service's lines from the log bucket ([together-1](orchestration/phase-2/records/together-1-front-slice-seam.md#targets-missed)) | lines lost only at a crash | the joined suite | No; the owner's choice, [Part 4](#the-slice-services-lines-at-a-deploy) |
| The part store's limit of 1,024 MB | chosen without a measurement; the disk the part store takes is not measured ([slice-1](orchestration/phase-2/records/slice-1-parts-arrive.md#targets-missed)) | measured before phase 3 | none | No, on one machine |
| The shared set of plates for the placement checks | the height plates sit 0 and 1 mm from the 340 mm figure, not 0.01 mm; the margin plates try the left edge only ([slice-0](orchestration/phase-2/records/slice-0-shared-plates.md#targets-missed)) | each plate 0.01 mm from its rule's figure | the set | No; a check with a fault there would not be caught |
| Five "Standard" process profiles | the pinned Orca prints some walls and infill at the standard nozzle's speed on the High Flow nozzle (outer wall 120 mm/s, not 500, at 0.30 mm) ([slice-2](orchestration/phase-2/records/slice-2-settings.md#for-the-owner-to-look-at)) | not a target of the documents | real slices | Prints slower than those profiles say; see [Part 4](#the-high-flow-speeds-orca-does-not-use) |

### The contracts' examples

Checked on `main`: the example of a part's record
([part-record.json](../contracts/examples/wizard-front/part-record.json)) gives a volume of
9,910.4 mm³ beside a warning that the part is not watertight, where the contract says the
volume of such a part is empty, and its warning's sentence is not the one the slice service
writes ([closing-leftovers, decision 3](orchestration/phase-2/records/closing-leftovers.md#decisions-made));
and the example of a progress report
([progress-report.json](../contracts/examples/progress-report.json)) names the stage
"Generating supports" where the contract's table says "Checking and generating supports";
and the example of the table of settings
([settings-table.json](../contracts/examples/settings-table.json)) differs from the real
table: it gives the 0.30 mm Standard profile an outer wall speed of 500 mm/s where the real
table has 120, marks the outer wall speed as varying with the nozzle where the real table
does not, and uses labels and groups of its own ("Sparse infill" where Orca says "Infill").
That example is written by hand, and its test holds it to the real table's kinds, forms,
fields and names only
([slice-2, Targets missed 3](orchestration/phase-2/records/slice-2-settings.md#targets-missed)).
None of the three is read by anything a user meets.

### Tests written after their code

The plan asks that each test be written first and seen to fail. Several records say this was
not met for some of their tests, and say what they did in its place (checks broken by hand to
see a test fail): [slice-1](orchestration/phase-2/records/slice-1-parts-arrive.md#targets-missed),
[slice-5](orchestration/phase-2/records/slice-5-stop-log-restarts.md#targets-missed),
[front-1](orchestration/phase-2/records/front-1-project-and-rules.md#targets-missed),
[front-3](orchestration/phase-2/records/front-3-parts-and-slices.md#targets-missed),
[front-4](orchestration/phase-2/records/front-4-streams-files-two-hours.md#targets-missed),
[oracle-offered-faces](orchestration/phase-2/records/oracle-offered-faces.md#targets-missed) and
[final-fixes-slice-contracts](orchestration/phase-2/records/final-fixes-slice-contracts.md#targets-missed).
The joined suite's browser half runs the page on its own real clock behind a 60 s backstop,
since the two servers are real processes with no fake clock, and one joined test waits about
16 s for the slice service's real 15 s keep-alive
([together-1, decision 20](orchestration/phase-2/records/together-1-front-slice-seam.md#decisions-made)).

### What was not built, or not measured

- **The tests of the previous release's page and the previous slice service against the new
  front server** (the wizard's and the front server's last items): they need a second
  release, and none has been made.
- **A report of the 3D views' frame rates when the tab is closed**: a report goes when the
  user leaves the step, none when the tab closes, so the log counts fewer uses than there
  were ([final-fixes-wizard, Not done 1](orchestration/phase-2/records/final-fixes-wizard.md#not-done)).
- **A notification** when a stored setting change is dropped, and for a page whose opening
  fails: no document gives a sentence for either.
- **Not shown in the joined suite**, only against a fake: a sliced file expiring at two
  hours, a user's fifth progress stream, the limits on how fast, a report of the views' frame
  rates, the part store forgetting a part after two hours or past its limit, and the front
  server's restart rows that need a page other than the sign-in. The walk of
  [look/final/](orchestration/phase-2/look/final/README.md) is a script kept with its
  pictures, not a test.
- **Not measured:** the layer preview at 150 instances of large parts; several tabs' full
  plates in the browser's storage, and Chrome on the Mac at all; advanced mode's drawing time
  for the 338 settings; a second run of the browser tests in Edge (there is no Edge on the
  machine); a late part's notification in Chromium (tested in the wizard's fast suite only);
the time to find the faces to lay a part on, in Chromium, for a large part whose faces the
new step of the oracle test's fix drops (on Node, 0.31 to 0.39 s for a 144,048-triangle
star prism, against auto-orient's target of 1 s;
[oracle-offered-faces, Not done](orchestration/phase-2/records/oracle-offered-faces.md#not-done)).
- **The plate configuration's contract** still holds its form before phase 2 beside the form
  built in phase 2, marked as such
  ([final-fixes-slice-contracts, decision 7](orchestration/phase-2/records/final-fixes-slice-contracts.md#decisions-made)).
- **No plate of one outline inside another** was added to the shared set of plates; the
  fault that needed it was fixed in the wizard with two tests of its own
  ([closing-leftovers, decision 4](orchestration/phase-2/records/closing-leftovers.md#decisions-made)).

## 3. Decisions the owner may want to overrule

These are the builders' decisions that depart from a guide the owner reviewed or from the
mockup, that a user sees, or that changed a contract or a requirement. Each gives what was
decided, why, and what would have to change to overrule it, with a link to its record. Every
other decision (a name or a figure a details file marked *proposed*, settled by its builder)
is in the records, listed in [orchestration/phase-2/README.md](orchestration/phase-2/README.md).

### Across the components

#### Faces offered to lay a part on

The wizard no longer offers every face of a part's convex hull. It drops a hull face on which
the part would rest on no face of its own, by the slice service's own rule and figures: less
than 0.01 mm² of the part's surface on the plate, and no room for one line of the default
first layer (0.62 mm wide) half a layer up. **Why:** the oracle test found one offered face
of 60 that the real Orca refuses; the rule makes the wizard and the slice service agree
exactly. **The cost:** it also drops three faces the real Orca slices, the 606 mm² faces of
Elevator Block Bottom Inner, Elevator Block Carriage and Elevator Block Top. Testing the face
area alone would have dropped 21 faces, 20 of which slice. **To overrule:** drop the new step
(the one refused face is offered again), or use the area alone, or give the wizard a looser
first layer and accept that the slice service may refuse a face the wizard offered
([oracle-offered-faces, decision 4](orchestration/phase-2/records/oracle-offered-faces.md#decisions-made)).

#### A megabyte is a million bytes

Every file size a user reads counts a megabyte as 1,000,000 bytes and a kilobyte as 1,000.
The limit on a sliced file stays 52,428,800 bytes, the contracts' "50 MB", and the two
sentences a user can read about it now say "52.4 MB". **Why:** a part's row and the refusal
"up to 7.5 MB" are the sizes a user meets first, and the wizard's guide asks for one
megabyte on the panel; batch wizard-8 had counted 1,048,576 bytes in Download's
notification, so the panel showed "MB" with two meanings. The memory target alone is counted
in megabytes of 1,048,576 bytes (MiB), as memory is measured. **To overrule:** count
1,048,576 bytes everywhere, so a 7.5 MB part reads 7.2 MB, and put "50 MB" back in the two
sentences
([closing-leftovers, decision 5](orchestration/phase-2/records/closing-leftovers.md#decisions-made);
[final-fixes-wizard, decision 6](orchestration/phase-2/records/final-fixes-wizard.md#decisions-made)).

#### The slice service's failure sentences reworded

The slice service's sentences and remedies in the table below were reworded in phase 2, so
that none of its sentences still says "ask a mentor" or "the print server"; its other
sentences were already free of both and are unchanged. The plan had listed this as known future work; the
wizard shows these sentences to a user unchanged, so phase 2 is the first time a user reads
them. The rule followed: the slice service is "the slicer", the machine is "the server", no
sentence names a person to ask, and where nothing on the plate can help, the remedy says what
the user can still do and then that the server needs fixing. Each sentence can be changed on
its own
([final-fixes-slice-contracts, decision 9](orchestration/phase-2/records/final-fixes-slice-contracts.md#decisions-made)).

| When | Old sentence | New sentence |
|---|---|---|
| The remedy when the slicer was stopped, crashed in an unexpected way, or wrote no output, an unreadable one or one without G-code (five failures) | Slice again; if it fails again, ask a mentor to check the print server. | Slice again; if it fails again, the server needs fixing. |
| The remedy for a printer not in the list | Choose a printer from the list, or ask a mentor to add this one. | Choose a printer from the list, and slice again. |
| The remedy when the printer's profiles cannot be read | Ask a mentor to check the print server's profiles; `make upgrade-orca` with the pinned version writes them again. | Slice again later; if it fails again, the server needs fixing. |
| The message when the printer's profiles cannot be read | The print server's settings for this printer could not be read. | The slicer could not read its settings for this printer. |
| The remedy when the slicer's working files cannot be written | Ask a mentor to check the print server's free disk space and its work folder, then slice again. | Slice again in a few minutes; if it fails again, the server needs more free disk space. |
| The message when the slicer's working files cannot be written | The print server could not write the slicer's working files. | The slicer could not write its working files. |
| The remedy when the slicer is missing or will not start (two failures) | Ask a mentor to check the print server; slicing is not set up on it. / … the slicer will not start on it. | Nothing on the plate can fix this: the server needs fixing before anything can be sliced. |
| The remedy when the slicer crashed | Try another orientation or other print settings; if it crashes again, ask a mentor to check the part. | Try another orientation or other print settings; if it crashes again, check the part in CAD. |
| The message when something stopped the slicer | Something on the print server stopped the slicer before it finished. | Something on the server stopped the slicer before it finished. |
| The message when the slicer ran out of memory | This plate is too large to slice: the slicer needed more than the 2,000 MB of memory the print server allows. | This plate is too large to slice: the slicer needed more than the 2,000 MB of memory it may use. |
| The remedy when the sliced file cannot be saved | Ask a mentor to check that the print server can write to its output folder, then slice again. | Slice again in a few minutes; if it fails again, the server needs fixing. |
| The message when the sliced file cannot be saved | The print server could not save the sliced file. | The slicer could not save the sliced file. |
| The remedy for a request the slice service does not offer | Ask a mentor to check the program that sent this request; the print server does not offer it. | Try again; if it happens again, the server needs fixing. |
| The message for a request the slice service does not offer | The print server does not offer GET /nothing. | The slicer does not offer GET /nothing. |
| The message for a slice the slice service does not know | The print server does not know this slice; it may have expired. | The slicer does not know this slice; it may have expired. |
| The message when the sliced file has gone | The sliced file is no longer on the print server. | The slicer no longer has the sliced file. |
| The message when the sliced file is over the limit ([closing-leftovers](orchestration/phase-2/records/closing-leftovers.md#decisions-made)) | The sliced file of this plate is larger than the 50 MB a sliced file may be. | The sliced file of this plate is larger than the 52.4 MB a sliced file may be. |
| Settings Orca refuses together, such as a 9 mm first layer on a 0.6 mm nozzle | The slicer could not slice this plate. Try another orientation or other print settings, and slice again. (with Slice again and Back to Layout) | The slicer cannot use these print settings together on this printer. This plate changes First layer height from the profile. (with Back to Settings) |

For the last row, the slice service names the settings the plate changes from its profile, at
most five, because it cannot tell which one Orca refused; Orca's own reason ("Layer height
cannot exceed nozzle diameter.") goes to the log only, since the plan lets Orca's words reach
a user in only two failures. **To overrule:** a new code for this failure in the error
report's contract and the wizard, or Orca's reason added to the failures that quote Orca
([final-fixes-slice-contracts, decisions 1 to 3](orchestration/phase-2/records/final-fixes-slice-contracts.md#decisions-made)).
The refusals of an upload had already been given remedies that say what to do on the Parts
step ([slice-1, decision 26](orchestration/phase-2/records/slice-1-parts-arrive.md#decisions-made)).
The slice service still says "in CAD" where the wizard's guide also allows "your CAD program"
([closing-leftovers, decision 2](orchestration/phase-2/records/closing-leftovers.md#decisions-made)).

#### The joined suite: two steps, more scenarios, the real Orca

- **Built in two steps.** Batch together-1 (Fri 11-27) joined the front server and the slice
  service over HTTP, before the wizard's Preview and Send steps were built; batch together-2 (Sat 11-28) added the
  real wizard in Chromium over them. Each wrote the record of its seam.
- **More scenarios than the two or three asked for.** Beside the "Done when" and the restart
  rows, the browser half has the owner's three (a slice that fails, with its action; a plate
  changed while it slices and after; a page reloaded while its slice runs), a fourth (settings
  changed in advanced mode, and every setting of the real table tried at its bounds, 1,299
  values in 17 s, since the wizard's and the slice service's checks of a value had never been
  compared), and the tests of a lost sign-in, added because the joining found that fault. The
  review of together-2 asked for fewer; the builder kept them. **To overrule:** delete
  `together/tests/test_browser_settings.py`, or a test of
  `together/tests/test_browser_scenarios.py`
  ([together-2, decision 6 and The review's findings](orchestration/phase-2/records/together-2-browser-and-wizard-seam.md#the-reviews-findings)).
- **The real Orca in the joined suite.** The front server's details put nothing with the real
  Orca in the joined suite; `make -C together test-orca` adds two walks with it, one over HTTP
  (the clamp plate; the owner agreed to this walk) and one in Chromium (the pulley, with a setting
  changed in advanced mode that is checked inside the real sliced file). It is outside
  `make -C together test` and takes the lock for the real Orca itself. **To overrule:** remove
  the target
  ([together-1, decision 1](orchestration/phase-2/records/together-1-front-slice-seam.md#decisions-made);
  [together-2, decision 12](orchestration/phase-2/records/together-2-browser-and-wizard-seam.md#decisions-made)).
- **The limit on a sliced file tried across the seam**: the stand-in Orca's file is padded to
  exactly 52,428,800 bytes (done, stored, downloaded) and one byte more (refused)
  ([final-fixes-front, decision on the joined check](orchestration/phase-2/records/final-fixes-front.md#decisions-made)).

#### The contracts' words changed to match what both sides build

- **The answer to a submission carries the slice job's latest progress report,** not its
  first: a slice with nothing ahead starts at once, so the answer often says "running". Both
  sides built "latest"; the contracts said "first".
- **The rule of whole seconds** now excepts the progress reports' times and the summary's
  print time, which the slice service writes with a fraction and the front server passes on
  unchanged.
- **While the slice service stops,** a submission whose body cannot be read is refused as at
  any other time, not answered "stopping".
- **The plate configuration's contract** opens by saying the slice service reads the phase 2
  form; its old example is renamed
  [plate-configuration-before-phase-2.json](../contracts/examples/plate-configuration-before-phase-2.json).
- **The error report's contract** gains a row for a part that rests on an edge: Back to
  Layout, and no Slice again
  ([oracle-offered-faces, decision 10](orchestration/phase-2/records/oracle-offered-faces.md#decisions-made)).

Sources: [together-1, decisions 9 and 10](orchestration/phase-2/records/together-1-front-slice-seam.md#decisions-made),
[the seam's mismatch 8](orchestration/phase-2/seam-front-slice.md#8-while-stopping-a-body-that-cannot-be-read-as-json),
[final-fixes-slice-contracts, decisions 6, 7 and 10](orchestration/phase-2/records/final-fixes-slice-contracts.md#decisions-made).
To overrule any of them, the side named in the record changes and the contract's words go
back.

#### The mismatches the two seam reviews found

[The seam between the front server and the slice service](orchestration/phase-2/seam-front-slice.md#mismatches),
batch together-1, Fri 11-27:

| # | The mismatch | Which side departed | What became of it |
|---|---|---|---|
| 1 | The report in the answer to a submission: "first" or "latest" | The contracts' words | Fixed in the words (above) |
| 2 | Times with a fraction where the wizard's contract says whole seconds | The contract's general rule | Fixed in the words (above) |
| 3 | Parts that no instance names were listed as missing | The front server's stand-in for the slice service | Fixed in that stand-in |
| 4 | The repeat and the "stopping" answer given before the plate's form is read | The front server's stand-in for the slice service | Fixed in that stand-in |
| 5 | The slice service's last lines before it stops never reach the log bucket | Neither contract; the architecture's promise | Left: the owner's choice ([Part 4](#the-slice-services-lines-at-a-deploy)) |
| 6 | A stopping slice service exited before answering the request that let it stop, so the page waited for a new slice service | The slice service | Fixed: it waits up to 10 s for the answers it is writing |
| 7 | A stop at the moment the front server said it listened ended it without its stop line or its gathered log | The front server | Fixed |
| 8 | While stopping, a body that cannot be read: refused, or "stopping" | The front server's stand-in for the slice service; the contract was silent | Fixed in that stand-in and the words |

[The seam between the wizard and the front server](orchestration/phase-2/seam-wizard-front.md#mismatches),
batch together-2, Sat 11-28:

| # | The mismatch | Which side departed | What became of it |
|---|---|---|---|
| 1 | An open page whose sign-in was lost showed "You are not signed in" with two buttons that cannot help, instead of signing in again | The wizard | Fixed: the page makes the sign-in trip at a quiet moment and comes back to its step |
| 2 | The stand-in Orca's sliced file had no layers the layer preview could draw | The stand-in Orca | Fixed |
| 3 | The hand-written examples of a finished slice carry a stage the real report never has | The examples | Left by together-2, then fixed on Sat 11-28 by batch final-fixes-slice-contracts, which corrected the three examples (checked on `main`) |
| 4 | The slice service's first "running" report has no stage, so the slicing card's stage line is blank for a moment | Neither: the contract is silent | Left: [Part 4](#the-slicing-cards-blank-stage-line-for-a-moment) |
| 5 | A page brought back by its own sign-in trip said "Back where you were" | The wizard | Fixed: it says nothing |

#### The documents

- **The rule of CLAUDE.md on what of a details file is true of the code** now names both forms
  the details files take, instead of the wizard's and the front server's details files being
  rebuilt round a section "To be built"
  ([final-fixes-documents, decision 2](orchestration/phase-2/records/final-fixes-documents.md#decisions-made)).
- **Three decisions of the approved design were corrected** in the living documents (the
  design itself is not edited): a deploy of the slice container loses up to a minute of the
  slice service's lines (its decisions D228 and D214), and a sliced file is 0.08 to 14.1 MB,
  not 8.8 to 14.1 MB (D89). The map of decisions gains rows D370 to D372
  ([final-fixes-documents, decision 8](orchestration/phase-2/records/final-fixes-documents.md#decisions-made)).

### The wizard

#### Behaviour

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| New plate is hidden on an empty plate, so it always asks first; the guide's sentence was changed to say so | A button on an empty plate would do nothing visible | Show it always, acting at once on an empty plate | [wizard-4, decision 7](orchestration/phase-2/records/wizard-4-parts-step.md#decisions-made) |
| Advanced mode has six sections (Multimaterial added) and 338 settings, where the guide said five and "about 295"; the guide was corrected | The sections are the table of settings', which the pinned Orca gives | Nothing to choose: the figures are Orca's | [wizard-5a, decision 17](orchestration/phase-2/records/wizard-5a-settings-step.md#decisions-made), [slice-2](orchestration/phase-2/records/slice-2-settings.md#targets-missed) |
| A quick change whose value is not on its menu shows that value as one more entry at the menu's top | The guide's recommendation, built until the owner answers | [Part 4](#a-quick-change-whose-value-is-not-on-its-menu) | [wizard-5a, decision 1](orchestration/phase-2/records/wizard-5a-settings-step.md#decisions-made) |
| A setting's refusal ("Kept 0.3 mm.") goes once the value it names as kept changes under it | The sentence would then be false | Keep it until the user types again | [wizard-5a, decision 23](orchestration/phase-2/records/wizard-5a-settings-step.md#decisions-made) |
| "Many instances too close" means two pairs or more | The guide gives the sentence for two and for many, with no threshold | Change the threshold | [wizard-5b, decision 4](orchestration/phase-2/records/wizard-5b-layout-step.md#decisions-made) |
| An instance dragged wholly off the plate is counted neither on the plate nor beside it, "wholly off" judged by its footprint's box; the guide says so | The line then says nothing false and needs no new sentence; the instance's own message names it | Count it on the plate again, or add a third count with a new sentence | [check-last-fixes-wizard, decisions 1 and 4](orchestration/phase-2/records/check-last-fixes-wizard.md#decisions-made) |
| The Layout view draws coarse copies of the parts while it moves on a plate of more than 250,000 triangles, and at rest from 250,000 too, not the details' 500,000; the selected instances are drawn whole | Without them 150 real parts dragged at 3 to 4 frames a second against 10; at 500,000 the hold at a drag's start was worse | Raise the two figures, accepting a slower view | [wizard-5b, decision 14](orchestration/phase-2/records/wizard-5b-layout-step.md#decisions-made), [wizard-9, decision 17](orchestration/phase-2/records/wizard-9-back-reload-reports-whole.md#decisions-made) |
| A quantity changed after slicing makes the plate "changed": the Send step is held until the plate is sliced again, and the Preview step places the new instances itself, from whatever step the user came | The final review found the old sliced file offered for download; Orca places an added copy at once | Hold the user on the Layout step until the instances match the quantities | [final-fixes-wizard, decisions 1 and 2](orchestration/phase-2/records/final-fixes-wizard.md#decisions-made) |
| The expired message replaces the Send button, and the Send step's card stays above it | The guide says the message replaces Send, not the card | Hide the card too | [wizard-8, decision 19](orchestration/phase-2/records/wizard-8-result-expiry-send.md#decisions-made) |
| Orca's warnings: the first three show, the rest fold under "8 more warnings" | A plate of 12 real parts gave 11 warnings, one for each instance, pushing the layer preview off the screen; grouping them would rewrite Orca's sentences | Show more, or group them if edited warnings are accepted | [final-fixes-wizard, decision 5](orchestration/phase-2/records/final-fixes-wizard.md#decisions-made) |
| At 320 px, while the sliced file is read, the two small buttons beside the readout are hidden | "Reading the sliced file: 37%" pushed the "?" 7 px past the panel's edge | Shorten the reading words instead | [final-fixes-wizard, decision 3](orchestration/phase-2/records/final-fixes-wizard.md#decisions-made) |
| The slicing card ticks "Slicing the plate" at 1%, and does not strike out the supports stage when supports are off; the final review asked for both | The stage names are the progress report's contract; Orca runs the supports stage either way | Rename the stage in the contract and the slice service | [final-fixes-wizard, decisions 7 and 8](orchestration/phase-2/records/final-fixes-wizard.md#decisions-made) |
| The sign-in trip on "not signed in" is built in phase 2, where the wizard's details put it in phase 3; a page back from its own trip says nothing | On one machine every restart of the front server makes the cookie unreadable; the guides say the page makes the trip | Keep the cookie key across restarts on one machine, which needs a secret on disk | [together-2, decisions 8 and 16](orchestration/phase-2/records/together-2-browser-and-wizard-seam.md#decisions-made) |
| A progress stream silent for 45 s counts as a request already failing for 20 s, so the panel line shows amber at once and red 280 s later | The documents do not say when the 300 s of a silent stream start | Count from the moment of silence | [wizard-6, decision 2](orchestration/phase-2/records/wizard-6-submit-follow-failures.md#decisions-made) |
| A progress stream that closes is opened again at once only when it brought a newer report; otherwise after retrying's waits (1, 2, 4 s and on) | A stream that closed after repeating what the page held was reopened about 36 times a second | Reopen at once after any event, with another guard | [closing-leftovers, decision 1](orchestration/phase-2/records/closing-leftovers.md#decisions-made) |
| The last retry is made at 300 s, by shortening the wait before it; an answer to any request makes every waiting request try again at once | Without it there was nothing to count down to between 271 and 300 s | Show something else in that gap | [wizard-2, decisions 23 and 7](orchestration/phase-2/records/wizard-2-skeleton-panel.md#decisions-made) |
| A part whose bytes the browser refused to store is gone after a refresh, with nothing asking for its file again | The guide says only "a refresh will lose it" | Keep its row and ask for the file | [wizard-3, decision 7](orchestration/phase-2/records/wizard-3-identity-storage-worker.md#decisions-made) |
| Sentences of its own for a filament or profile gone from the configuration: "PETG-CF is no longer in the configuration." then "The plate now uses PETG · Standard." | The guide says "a notification says which" and gives no sentence | Change the three sentences | [wizard-3, decision 13](orchestration/phase-2/records/wizard-3-identity-storage-worker.md#decisions-made) |
| The table of settings is asked for first, before who the user is, where the contract says "beside the configuration" | It is the largest answer and acts for no group | Ask it with the configuration | [wizard-3, decision 15](orchestration/phase-2/records/wizard-3-identity-storage-worker.md#decisions-made) |
| A report of a view's frame rates is sent when the user leaves the step, none when the tab closes | The contract says "when the user leaves the view"; a report at closing needs a request that outlives the page | Build that request | [wizard-9, decision 13](orchestration/phase-2/records/wizard-9-back-reload-reports-whole.md#decisions-made) |

#### The wizard: departures from the mockup

The mockup is the reference for the look. These differences were looked at and kept; those
marked "guide" are ones the wizard's guide itself orders.

| Where | The difference | Record |
|---|---|---|
| Header | The configuration's name is plain grey text, not a blue link (guide); no printer-status icon (phase 5), so the header is 2 px shorter (on `main` since 0df33aa the icon is built and the header is as tall as the mockup's); a favicon added | [wizard-2](orchestration/phase-2/records/wizard-2-skeleton-panel.md#targets-missed) |
| Confirmation | Its look is the wizard's own (the mockup has none), and the browser's focus ring shows on Keep as it opens | [wizard-2, decision 18](orchestration/phase-2/records/wizard-2-skeleton-panel.md#decisions-made) |
| Parts step | "Drop STL files here, or click to choose" (STL only, guide); the units are two radio buttons (guide); a New plate button; Next on while the only part is still arriving (guide); the arriving bar moves to and fro, since the page knows no progress; a refused part's notification starts with the part's name | [wizard-4](orchestration/phase-2/records/wizard-4-parts-step.md#targets-missed) |
| Settings step | No "Default (…)" entry in the quick changes (guide); an on-and-off setting is an Off/On menu, not a box (guide); Reset all asks in a confirmation (guide); the filament's colour only in the closed menu; the plate summary names the filament as the configuration does; a setting in "mm or %" sits further left than its neighbours | [wizard-5a](orchestration/phase-2/records/wizard-5a-settings-step.md#targets-missed) |
| Layout step | Plate and grid a little darker and bluer, flat shading; a paler selection tint; patches with sharp corners; the camera does not follow an instance dragged to an edge; the rotation handle starts above the selection; no smoothing of edges without a graphics card; the printer named by its profile ("Bambu Lab H2S 0.6 nozzle"), also with a printer paired: naming the paired printer there is an item of phase 5 that is not built | [wizard-5b](orchestration/phase-2/records/wizard-5b-layout-step.md#targets-missed) |
| Slicing card | The contract's 13 stages, not the mockup's 8, so about 100 px taller; no stage struck through with supports off; no Cancel slice (guide); no yellow "reconnecting" box inside the card (guide: the panel line says it); the ring's layers lit by the fraction; failure sentences are the slice service's | [wizard-6](orchestration/phase-2/records/wizard-6-submit-follow-failures.md#targets-missed) |
| Result and Send step | Download's notification is a card at the top of the step, not a grey box under the card (guide); the line under the result has no layer height; the row under the view is tighter below 480 px and the readout does not wrap at 320 px; the Send button has no caret or menu (phase 5; on `main` since 0df33aa it has both when a printer is paired) | [wizard-8](orchestration/phase-2/records/wizard-8-result-expiry-send.md#targets-missed) |

### The front server

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| A finished slice job whose sliced file was lost before it was stored is answered "unknown" to every page, so the page slices again by itself | The contract has no answer for a file that can never be had; the final review found such a slice shown as running for two hours | A new error code in the wizard's contract and its row | [final-fixes-front, decisions](orchestration/phase-2/records/final-fixes-front.md#decisions-made) |
| The two hours a sliced file is kept count from the moment the front server heard the slice was done; a slice collected at start takes the slice service's own end time | The "done" report carries no time; asking for it on every slice adds a request and a failure | Ask the slice service for the end time on every slice | [front-3, decision 13](orchestration/phase-2/records/front-3-parts-and-slices.md#decisions-made), [final-fixes-front, item 11](orchestration/phase-2/records/final-fixes-front.md#the-findings-one-by-one) |
| The test of users at once holds forty progress streams for ten users and ten followings, not three followings; a paragraph was added to the guide | One user may hold four streams, so forty streams need ten users | Change the test | [front-5, decision 17](orchestration/phase-2/records/front-5-start-log-whole.md#decisions-made) |
| Part of phase 3's stop is built: a stop closes each page's stream saying it is stopping, signals are taken before the start line, a second stop is ignored, and a sliced file being stored is given up to 10 s to finish | Each was found by the joining or the final review, as a fault a user or the log would meet | Let a second stop end the process at once | [together-1, decisions 13 and 24](orchestration/phase-2/records/together-1-front-slice-seam.md#decisions-made), [final-fixes-front, decisions](orchestration/phase-2/records/final-fixes-front.md#decisions-made) |
| A body of 7,500,085 bytes or more is refused before it is read, with the refusal that request's own check gives; at most 400 connections | Any client could make the front server write up to 1 GiB to disk for each request | Change the two figures | [final-fixes-front, decisions](orchestration/phase-2/records/final-fixes-front.md#decisions-made) |
| Each user may send thirty reports about the page a minute, beside the contract's six for each page | A page names itself, so the limit for each page limited nobody | Change or remove the figure | [final-fixes-front, decisions](orchestration/phase-2/records/final-fixes-front.md#decisions-made) |
| A write cut short by a stop is removed ten minutes after it was made | The final review found part of a sliced file left on disk for good | Change the figure | [final-fixes-front, decisions](orchestration/phase-2/records/final-fixes-front.md#decisions-made) |
| The details of a slice that failed, or was replaced, are answered "not ready" | The contract is silent on a slice job that ended without a sliced file | Name another answer in the contract | [together-1, decision 23](orchestration/phase-2/records/together-1-front-slice-seam.md#decisions-made) |

### The slice service

| What was decided | Why | To overrule | Record |
|---|---|---|---|
| Each of the four text settings takes at most one character | The rule as written: the longest value in the profile catalog, and no catalog profile gives one | [Part 4](#the-four-text-settings-take-one-character) | [slice-2, decision 9](orchestration/phase-2/records/slice-2-settings.md#decisions-made) |
| Orca's quoted sentence, in the two failures that quote Orca, is the line that names the gap; a line over 300 characters is left out rather than cut | A cut quotation is no longer Orca's words | Take Orca's first line whatever it holds, or cut it at 300 | [slice-4, decision 7](orchestration/phase-2/records/slice-4-remembered-listed.md#decisions-made) |
| A stopping slice service waits up to 10 s for the answers it is writing before it exits | Mismatch 6 of the seam | Change the figure | [together-1, decision 12](orchestration/phase-2/records/together-1-front-slice-seam.md#decisions-made) |
| The web server's access lines are dropped from the slice service's output; every refusal writes a line of its own | The output mixed plain lines with colour codes among the log's lines | Write each access line as a log line | [final-fixes-slice-contracts, decisions 5 and 11](orchestration/phase-2/records/final-fixes-slice-contracts.md#decisions-made) |
| The part store holds at most 1,024 MB on one machine | About five full plates of the largest parts; the slice container's figure waits for a measurement | Change the figure | [slice-1, decision 3](orchestration/phase-2/records/slice-1-parts-arrive.md#decisions-made) |

## 4. Choices that are the owner's

Each section says what the thing is, what the code on `main` does, the options with their costs
and what a user sees, the recommendation, and what is not known. Where a living document
already carries the choice in full, the section gives one paragraph and the link. Until the
owner decides, what is built stays as it is.

### The slice service's lines at a deploy

At a deploy of the slice container, the slice service's log lines of up to the last minute
before it stops never reach the log bucket: the front server gathers them every 60 s, and the
slice service exits without waiting to be gathered. They stay in Railway's log view for seven
days, not ninety. Nothing a user sees changes under any option. The options are to accept it,
to make the slice service wait at a stop until its lines are gathered (up to a minute longer
for each deploy), to have the front server gather every 5 s (twelve times the requests on the
private network), or both. The recommendation is to gather every 5 s. The whole choice is in
[the architecture, The slice service's lines at a deploy](architecture.md#the-slice-services-lines-at-a-deploy).

### A quick change whose value is not on its menu

Each quick change on the Settings step offers a short list (Infill 15, 25, 40, 60, 100
percent, and so on), while the setting can hold any value. When the profile's value or a
change made in advanced mode is off the list, the menu as built shows that value as one more
entry at its top, chosen; the other options are a line sending the user to advanced mode, or
the nearest value on the list. None of the pinned Orca's 16 process profiles meets the case;
it comes from a configuration's own profile (the hand-written example's 35 percent infill) and
from advanced mode. To see it on one machine, put the hand-written configuration where the
front server reads its group's configuration before starting the front server (it serves the
built-in default when nothing is there), from the repository's root:

```
mkdir -p /var/tmp/penguin-front/state/config
cp contracts/examples/configuration-hand-written.json /var/tmp/penguin-front/state/config/dev-group.json
```

Then choose PETG-CF on the Settings step: the Infill menu shows 35 percent at its top. That
configuration starts the Parts step in inches; delete the copied file to go back to the
default. The whole choice is in
[the wizard's guide](../wizard/README.md#a-quick-change-whose-value-is-not-on-its-menu).

### The five proposals of the slice service's guide

**What it is.** Five small rules of the slice service's guide are written as proposals: each
is stated in the guide's body as the design and is what is built until the owner rules on
it, and each can change without changing anything else (the owner has since ruled on all
five; the slice service's guide states each in its own section, linked below, and what is
still open in
[What is undecided or unmeasured](../slice/README.md#what-is-undecided-or-unmeasured)). For
each, what the code does on `main`, the other way, its cost and what a user sees:

1. **A part is checked on arrival against the largest printer of the profile catalog.** A
   part arrives before any plate names a printer, so the fit test on arrival uses the
   largest printer the slice service knows, 340 by 320 by 340 mm on `main`, and runs again
   against the plate's own printer when a plate names the part
   ([Check a part when it arrives](../slice/README.md#check-a-part-when-it-arrives)). A part
   too large for every printer is refused on the Parts step; one too large only for the
   plate's printer is refused when the plate is sliced. *The other way:* the upload names the
   group's printer and the part is tested against it on arrival. It needs a new field in the
   upload, a change to two contracts and to the wizard; a user then learns on the Parts step
   that a part is too large for the group's printer. *On `main` the two are the same:* the
   default configuration and the hand-written example both name the H2S.
2. **A part that arrives without a units label is refused,** not read as millimetres
   ([Units](../slice/README.md#units)). The wizard always sends a label (the user's choice
   on the Parts step), so no user meets the refusal. *The other way:* read a missing label
   as millimetres. Nothing to build but the rule; a part in inches sent without a label
   would then be sliced 25.4 times too small, without a word.
3. **No warning that every side is under 5 mm for a part labelled in inches.** The warning
   exists to catch a file in inches read as millimetres, and a part labelled in inches
   cannot be that ([Units](../slice/README.md#units)). *The other way:* warn whatever the
   label. One rule; a user with a truly tiny part in inches is warned about a mistake they
   cannot have made.
4. **A plate configuration without its files is at most 1 MB** (1,048,576 bytes), chosen
   without a measurement ([The limits](../slice/README.md#the-limits)). No plate of 150
   instances has been measured against it. Worked out from
   [the example](../contracts/examples/plate-configuration-phase-2.json), not measured: an
   instance turned by a rotation takes about 120 bytes, so 150 instances take about 18 KB,
   and the settings a plate changes add tens of bytes each. *The other way:* a lower or
   higher figure. One figure, in the slice service and the front server's own check; a user
   meets the refusal only past it.
5. **The memory ceiling on the hosted slice service starts at 6,000 MB** of the slice
   container's 8 GB. 6,000 MB, plus the 502 MB Orca can rise between two readings, plus
   400 MB for the slice service, is 6,902 MB, under the 8 GB (a calculation, not a
   measurement; [The limits](../slice/README.md#the-limits)). A plate whose slice passes the
   ceiling fails with "This plate is too large to slice", and a container that passes 8 GB is
   stopped by Railway with every slice job in it. On one machine the ceiling is 2,000 MB.
   *The other way:* a lower ceiling, such as two slices at about 3,000 MB each, so two users
   slice at once and the largest plates are refused. The figure is one setting of the slice
   container.

**The recommendation.** Rule on the first four as built: each is cheap to change later, and
the other ways either need new fields between components (1) or hide a mistake from a user
(2, 3), while the figure of 4 is far above any plate worked out. Leave the fifth open until
phase 3 measures the slice container, as its guide says
([Unmeasured](../slice/README.md#unmeasured)).

**What is not known.** The size of a real heavy plate configuration (4, never measured); how
much memory a slice takes on the slice container and what Orca does with its processors
there (5); and whether a group will ever name a printer smaller than the largest in the
profile catalog (1), which happens only when the catalog gains printers.

### The slicing card's blank stage line for a moment

**What it is.** When a slice starts, the slice service sends one "running" progress report
with no stage, then "Building the plate". The progress report's contract says nothing of a
running report without a stage. Mismatch 4 of
[the seam between the wizard and the front server](orchestration/phase-2/seam-wizard-front.md#4-the-slice-services-first-running-report-has-no-stage).

**What the code does on `main`.** The wizard reads the report as a stage it does not know, so for
that moment the slicing card's stage line is blank and its list marks only the first stage.
With the stand-in Orca it lasts milliseconds; with the real Orca a fraction of a second on a
small plate. The answer to a submission often carries that report.

**The options.**

- **Leave it.** Nothing to build. A user may see a blank stage line for a moment.
- **The slice service names "Building the plate" from its first running report.** One change
  in the slice service and the tests that read its reports. No blank line.
- **The wizard keeps the last stage it showed until a report names one.** One change in the
  wizard. No blank line; the card shows "Waiting for the slicer" a moment longer.

**Recommendation.** The second: the report then says what the slice job is doing, for every
reader of it, not only the wizard. The record of the seam gives both readings without a
recommendation; this one is this guide's.

**What is not known.** How long the moment lasts on a large plate with the real Orca on the
hosted machine.

The other mismatch together-2 left, the hand-written examples of a finished slice, has since
been fixed (Part 3).

### A user in sixty groups whose cookie passes 4 KB

**What it is.** The front server keeps nothing about a sign-in on the server: the whole
sign-in is a cookie, encrypted, carrying the user's identity, every group's id and name, and
the two tokens Onshape issues. A browser silently drops a cookie over about 4,096 bytes, so a
user whose cookie is larger could never sign in. The front server's guide leaves the size to
be learned with a real account
([Whether the cookie fits](../front/README.md#whether-the-cookie-fits)).

**What the code does on `main`.** A user in sixty groups with 80-character names and two
40-character tokens (made-up figures) gets a cookie of 10,360 bytes; the front server sets it
anyway and writes a log line for any cookie over 3,800 bytes
([front-2](orchestration/phase-2/records/front-2-identity-pages-configuration.md#targets-missed)).
Phase 2 has one made-up user in one group, well under the line, so no user meets it before
phase 3 signs in through Onshape. Worked out for this guide with the front server's own
sealing (a script outside the repository, on Sat 11-28): the groups' names take most of the
room. Without the tokens the same user's cookie is still 10,224 bytes. Under 4,096 bytes fit
at most 22 groups of 80-character names, 32 of 40-character names, or 42 of 20-character
names, with tokens of 40 characters; two tokens of 1,000 characters each take about 2,700
bytes on their own. With the groups' names left out and the same tokens, the sixty-group
user's cookie is 3,960 bytes.

**The options.**

- **Leave it and measure in phase 3.** Nothing to build now. If real accounts stay within
  the figures above, nobody is affected.
- **Take the tokens out of the cookie until phase 4 needs them,** as the front server's guide
  says. Saves only what the tokens take: 136 bytes with 40-character tokens, about 2,700
  with tokens of 1,000 characters. A user in many groups with long names still cannot sign
  in.
- **Keep only the groups' ids in the cookie** and ask Onshape for the names when a page
  needs them. The sixty-group user's cookie falls from 10,360 to 3,960 bytes, just under the
  limit; one more request to Onshape for each page opened, and a page that cannot name the
  groups while Onshape does not answer.
- **Split the cookie into several cookies.** Browsers keep many cookies for one address, so
  a user of any group count can sign in. Every request then carries the whole sign-in, up to
  about 10 KB for the sixty-group user, against the host's limit on a request's headers.
- **Keep the group list on the server,** in the state bucket, under the user key. The cookie
  stays small whatever the groups; the front server gives up "no sessions" for that part, and
  each request reads the bucket.

**Recommendation.** Leave it and measure in phase 3 with real accounts, as the front server's
guide says; if a real cookie passes 3,800 bytes, keep only the groups' ids in the cookie,
since the groups, not the tokens, take the room. That holds to about sixty groups; a user in
more would need the group list kept on the server.

**What is not known.** How long Onshape's tokens are, how many groups a real user is in and
how long their names are; and the host's limit on a request's headers, which bounds the
split cookie.

### The front server's fast suite at 7 to 10 seconds

**What it is.** The plan's standing requirement "Tests" says the fast suite "finishes in
seconds".

**What the code does on `main`.** The front server's fast suite has 1,121 tests and took 9.7,
7.6 and 7.4 s in three runs on Sat 11-28, at a load of about 2 to 3
([closing-leftovers](orchestration/phase-2/records/closing-leftovers.md#the-suites)). Earlier,
batch check-last-fixes-servers measured 7.3 to 7.7 s on one worker and 4.6 to 4.8 s on two, and
11.8 s and once 27.9 s while other builders ran. No test takes more than 0.6 s: the time is
spread over the tests: when the suite had 1,084, 752 of them built the application (2.8 ms
each) and about 700 started a stand-in server
([check-last-fixes-servers, decision 5](orchestration/phase-2/records/check-last-fixes-servers.md#decisions-made)).
The slice service's fast suite takes 18 to 20 s and the wizard's 18 to 21 s, for comparison.

**The options.**

- **Accept 7 to 10 s as "seconds".** Nothing to build. A builder waits that long for each run.
- **Run it on two workers by default.** 4.6 to 4.8 s, measured at 1,084 tests. The suite already passes so; the cost is
  two processors for each run on a shared machine.
- **Cut the time of building the application.** Keeping the web framework's prepared routes
  between tests would save about 1.2 s for the application and as much for the stand-ins, by
  replacing part of the framework's routing under every test with the suite's own code,
  against a private interface of the library that may change at any release.
- **Build the stand-ins' applications once for each run.** Saves part of the stand-ins'
  share; needs care that no test changes a shared stand-in.

**Recommendation.** Accept it and set a figure: "finishes in seconds" is met in the plain
sense, and the cuts found are worth less than their risk. If a figure is wanted, 10 s on one
worker on a quiet machine is what the suite meets on `main`.

**What is not known.** How the time grows with phase 3's tests.

### The Layout step's hold at the start of a drag

**What it is.** The wizard's guide sets a target: the main thread is never held for more than
250 ms, on any step, with any plate up to the limits, on a machine without a graphics card
([How well it must do it](../wizard/README.md#how-well-it-must-do-it)).

**What the code does on `main`.** At 150 instances of the robot's real parts, the press that
starts a drag holds the main thread 0.28 to 0.29 s, three runs on Sat 11-28
([wizard-9](orchestration/phase-2/records/wizard-9-back-reload-reports-whole.md#targets-missed)).
The press draws two frames at rest back to back (the selection, then its patches), of 150 and
133 ms. Once the drag runs, the view keeps 19 to 20 frames a second against a target of 10. On
150 spacers the hold is 0.21 to 0.23 s, and on 150 instances of a made-up part of 150,000
triangles 0.07 to 0.09 s, both met.
A profile of an earlier run put over 95 % of the main thread's time outside the page's own
code, most likely in Chromium's drawing
([wizard-5b](orchestration/phase-2/records/wizard-5b-layout-step.md#targets-missed)).

**The options.**

- **Accept the miss on this plate.** Nothing to build. A user dragging on a full plate of
  large real parts on a machine without a graphics card sees the view pause about a quarter
  of a second as the drag starts.
- **Draw the patches in the frame after the selection, not in the same moment.** A change in
  the Layout view. Measured apart, the two frames took 150 and 133 ms, each under 250 ms. The
  patches appear one frame later.
- **Draw coarser copies at rest on such a plate.** A lower figure than the 250,000 triangles
  at which coarse copies start; the parts at rest look coarser on large plates.

**Recommendation.** The second: it keeps the look and targets the cause measured.

**What is not known.** The figure on a machine with a graphics card (the Mac), where the
frames should be far shorter; whether splitting the two frames brings the hold under 250 ms,
since the hold was measured on the press as a whole; and the figure on a busier machine.

### The layer preview's memory at the heaviest plate

**What it is.** The wizard's guide sets the page's memory under 1 GB at the largest plate,
with the layer preview of a 14.1 MB sliced file open, so that a laptop with 8 GB does not
close the page. The guide counts the gigabyte as 1,024 MiB.

**What the code does on `main`.** 992 to 1,016 MiB over five runs, 8 to 32 MiB under the target
(1,040 to 1,065 in megabytes of a million bytes, over a decimal gigabyte). The first trial
measured 839 MiB with its simpler page. It was measured on the view alone, not with the result
around it on the Preview step
([wizard-7](orchestration/phase-2/records/wizard-7-layer-preview-view.md#targets-missed)).
The heaviest plate is twelve of the largest block with supports; the slice service's memory
ceiling of 2,000 MB stops that plate as the slice service is set up on one machine, and was raised to 3,000 MB to make it.

**The options.**

- **Accept it.** Nothing to build. The largest sliced file the slice service lets through
  on one machine is 10.8 MB, against this plate's 14.1 MB
  ([final-fixes-documents](orchestration/phase-2/records/final-fixes-documents.md#the-review-of-the-pull-request)).
- **Drop the kept copy of the boxes.** Saves about 140 MiB; after a lost drawing context the
  page must read the sliced file again before it can draw.
- **Draw a coarser look at rest on very large files.** Saves memory by an amount not
  measured; the full look is coarser.

**Recommendation.** Measure it inside the Preview step first; if it passes 1,024 MiB there,
drop the kept copy.

**What is not known.** The figure inside the Preview step, with the result around the view,
and in Chrome on the Mac.

### The slicing card frozen while the slice service is down

**What it is.** When the slice service dies in the middle of a slice, the slicing card keeps
its last figure until the new slice service process says it does not know the slice job.
No document sets how long that may take.

**What the code does on `main`.** The front server opens the slice service's stream again after
waits growing by 1.414 from 1 s to 60 s (1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23 s, and so on),
and keeps the page's stream alive meanwhile, so the page sees no failure. In the final
review's walk the slice service was down 22 s and the card stood at "7%" for 31 s, then said
"The slicer restarted, so this slice began again." and finished by itself. Had it been down
32 s, the next try would have come about 36 s after the loss, 4 s after the slice service was
back
([closing-leftovers, Targets missed](orchestration/phase-2/records/closing-leftovers.md#targets-missed)).
Nothing is lost.

**The options.**

- **Accept it.** Nothing to build. The card's figure stands still for up to 30 s after the
  slice service is back, while its time line counts on.
- **Cap the front server's waits lower while a slice job is running,** for example at 5 s.
  One figure; a few more requests while the slice service is down.
- **The front server tells the pages "no news" while it cannot reach the slice service.** The
  card then shows its no-news line, as it does when the page loses the front server. A new
  event for the stream, so a change to the contract between the wizard and the front server.

**Recommendation.** The second: cheap, and it cuts the frozen time to about the restart's own.

**What is not known.** How long a new slice service takes to start on Railway.

### Remedies that offer to try again

**What it is.** The error report's contract says a remedy never proposes an action that
cannot help, and each report says whether the same request may succeed if sent again
unchanged. Five of the slice service's remedies offer a retry on a failure marked not worth
repeating. Checked on `main`, in the slice service's table of every failure it can report:

| The failure | Its remedy | Reworded in phase 2 |
|---|---|---|
| The printer's profiles cannot be read | "Slice again later; if it fails again, the server needs fixing." | Yes |
| The sliced file cannot be saved | "Slice again in a few minutes; if it fails again, the server needs fixing." | Yes |
| A request the slice service does not offer | "Try again; if it happens again, the server needs fixing." | Yes |
| A request that names no user | "Try again; if it happens again, the server needs fixing." | No: written so by batch slice-1 |
| A failure nobody foresaw | "Slice again; if it fails again, the server needs fixing." | Yes |

The last shares its sentence with four failures that are marked worth repeating (the slicer
stopped by something on the server, and the three where the slicer wrote no output, an
unreadable one or one without G-code); for those the retry is right. A user meets any of the
five only through a fault on the server's side: the profiles or the output folder broken, a
fault in the front server's requests, or a fault in the slice service's own code.

**What the code does on `main`.** The sentences are as above. The reviewer of batch
final-fixes-slice-contracts found three of them; the builder declined, since "slice again
later" can help a user once the server is mended, and left it for the owner
([final-fixes-slice-contracts, Targets missed](orchestration/phase-2/records/final-fixes-slice-contracts.md#targets-missed)).
The other two were not named by any review; this guide found them on `main`.

**The options.**

- **Keep the sentences.** Nothing to build. A user may slice again and meet the same failure
  until the server is mended.
- **Reword the five to say only that the server needs fixing,** as the remedy of a slicer
  that is missing already does ("Nothing on the plate can fix this: the server needs fixing
  before anything can be sliced."). Five sentences in the slice service and the tests that
  state them; the failure nobody foresaw gets a sentence of its own, apart from the four that
  keep "Slice again". The user is not told to retry.
- **Mark the failures where a retry can help as worth repeating,** for example the two of the
  server's folders and the failure nobody foresaw. The user is offered a retry the contract
  then allows; a change to the error codes' table, its tests, and the wizard's handling of
  those codes. The other two still need new words.

**Recommendation.** The second: five sentences, no change to a contract, and it keeps the
contract's rule for every code.

**What is not known.** Nothing that bears on it.

### The four text settings take one character

**What it is.** Advanced mode offers every setting of the table of settings. Four are text:
notes, extra solid infill layers ("insert solid layers at 5,10,15"), and the two infill
rotation templates. The table limits each text to the longest value the profile catalog
gives it, never less than one character, and no catalog profile gives these four a value.

**What the code does on `main`.** Each accepts at most one character, so none of them can be
given a useful value ([slice-2](orchestration/phase-2/records/slice-2-settings.md#targets-missed)).
"Keep every slicing setting reachable" holds for them in name only.

**The options.**

- **Keep the rule.** A user cannot set these four.
- **A fixed limit for text settings,** such as 1,000 characters, checked as the other texts
  are. One rule in the slice service's table, and its tests. The slice service would not
  check a template's form, so Orca would be the first to judge it.
- **Leave the four out of advanced mode,** as "not offered", with the reason.

**Recommendation.** The second, since the plan asks for every slicing setting.

**What is not known.** What Orca does with a malformed template: refuse it before slicing, or
fail while slicing.

### The High Flow speeds Orca does not use

**What it is.** Five of the sixteen process profiles (the "Standard" ones at 0.16, 0.20, 0.24,
0.30 and 0.40 mm) give some walls and infill a faster speed for the High Flow nozzle. The
pinned Orca reads only the standard nozzle's value, even on the High Flow nozzle of the
default printer.

**What the code does on `main`.** Those profiles print at the standard nozzle's speed (outer wall
120 mm/s, not 500, at 0.30 mm). The table of settings shows the speed Orca really uses. The
default set's 0.24 mm Balanced Quality profile is not affected
([slice-2, For the owner to look at](orchestration/phase-2/records/slice-2-settings.md#for-the-owner-to-look-at);
[the slice service's guide](../slice/README.md#accept-settings)).

**The options.**

- **Leave it.** Prints with those profiles take longer than the profile's authors meant.
- **The slice service writes the High Flow values itself** when the printer has a High Flow
  nozzle. A rule of its own beside Orca's, tested by slicing.
- **Wait for an Orca version that reads them.** Nothing to build now.

**Recommendation.** Leave it until Orca is next upgraded, and look again then; no
configuration of phase 2 uses those profiles by default.

**What is not known.** Whether a newer Orca reads the High Flow values.

## 5. How it was built and checked

Thirty-five batches built phase 2, this guide's among them, from Fri 11-27 15:20 PT to
Sat 11-28. Each batch was built by one agent on its own branch, test first, and reviewed by
an agent that did not write it, in up to three review rounds; the builder fixed each round's
findings. The fixes of a third round merged without a fourth reading.

The components were joined in two steps. Batch together-1 joined the front server and the
slice service over HTTP and merged Fri 11-27 23:16 PT. Two batches then looked again at every fix that had merged after a third
round: check-last-fixes-servers (merged Sat 11-28 04:34 PT) and check-last-fixes-wizard
(merged Sat 11-28 04:38 PT). Each fix was undone by hand to see a test fail, and where a fix
was missing or untested it was made, test first. Batch together-2 then added the real wizard
in Chromium and merged Sat 11-28 05:23 PT. Four reviewers, each reading from its own angle
(running it, the documents, the code, and completeness against the plan), read the whole of
`main` at 7c91112, the merge of together-2. Their fifteen blocking findings were fixed by four
batches working at once, one each for the wizard, the front server, the slice service with
the contracts, and the documents; batch closing-leftovers then took what those four left to
one another, walked the path as a user with a script driving Chromium and the real Orca, and
ran every suite.

```mermaid
flowchart TB
  A["Batches, each built and reviewed<br/>up to three rounds"] --> B["Joining, step 1:<br/>front server and slice service"]
  B --> C["Third-round fixes<br/>checked again"]
  C --> D["Joining, step 2:<br/>the wizard in Chromium"]
  D --> E["Final review: four reviewers"]
  E --> F["Final fixes: four batches"]
  F --> G["Closing leftovers:<br/>walk and every suite"]
  G --> H["This guide"]
```

The diagram simplifies one point: the wizard's batches 5b to 9 merged after together-1,
between the first step of the joining and the checks of the third-round fixes.

### The final review's fifteen blocking findings

| # | The finding | What became of it |
|---|---|---|
| 1 | A quantity changed after slicing left the plate "sliced", and the Send step offered the old sliced file | Fixed: such a plate is changed and the Send step is held; the walk's step 11 shows it ([final-fixes-wizard](orchestration/phase-2/records/final-fixes-wizard.md#the-findings-one-by-one)) |
| 2 | A browser test failed about one run in four: at 320 px the row under the layer preview overflowed the panel while the sliced file was read | Fixed in the page (decision on the reading words, Part 3) |
| 3 | Six tests of the front server's fast suite used the fixed default address of the slice service and reached a real one when it ran | Fixed: every test now fails on a connection to either default port ([final-fixes-front](orchestration/phase-2/records/final-fixes-front.md#the-findings-one-by-one)) |
| 4 | The limit on a sliced file was two byte counts: 52,428,800 in the slice service, 50,000,000 in the front server | Fixed: 52,428,800 on both sides, tried across the seam by the joined suite |
| 5 | The plan, the root README and CLAUDE.md said the wizard's steps and the front server were not built | Fixed ([final-fixes-documents](orchestration/phase-2/records/final-fixes-documents.md#the-findings-one-by-one)) |
| 6 | The plate configuration's contract opened with a false statement of what is built, and its main example was refused | Fixed: the opening rewritten, the old example renamed, and a test reads every current example ([final-fixes-slice-contracts](orchestration/phase-2/records/final-fixes-slice-contracts.md#the-findings-one-by-one)) |
| 7 | The architecture said a deploy loses no log lines; it loses up to a minute, and the owner's choice was in no guide | Fixed: the architecture says so and holds the choice ([Part 4](#the-slice-services-lines-at-a-deploy)); the two guides point to it |
| 8 | The front server refused sliced files the contract allows (the same fault as 4, found from the code) | Fixed with 4 |
| 9 | A finished slice job whose sliced file was gone showed as running for up to two hours while the page reopened its stream about 36 times a second | Fixed: the front server answers it unknown, so the page slices again; the page waits before reopening a stream that brought nothing new ([closing-leftovers, item 1](orchestration/phase-2/records/closing-leftovers.md#the-items-one-by-one)) |
| 10 | A front server stopped while storing a sliced file left part of it on disk for good | Fixed: such writes are removed after ten minutes, and a stop lets a storing finish |
| 11 | The plan's short answer and the root README (the same fault as 5, found from completeness) | Fixed with 5 |
| 12 | The wizard's guide and details listed built things as still to be built by other components | Fixed, in three rounds ([final-fixes-wizard](orchestration/phase-2/records/final-fixes-wizard.md#the-third-round-the-reviewers-findings-on-this-pull-request)) |
| 13 | A required test was never written: no part's bytes in the state or log bucket after the front server's whole fast suite | Fixed: a watch on every test |
| 14 | A required test was never written: a plate taken from Parts to Send by keyboard alone | Fixed; it found nothing to change in the page |
| 15 | The wizard's browser suite was not repeatable on a busy machine | Fixed at three causes (the overflow of 2, the browser's file chooser, the machine's clock stepping 104 ms every 30 s); six runs of six passed, three of them under load |

### The suites on the final code

Run by batch closing-leftovers on Sat 11-28 between 08:54 and 09:16 PT, on `main` with that
batch's changes, each fast suite three times in random order
([closing-leftovers, The suites](orchestration/phase-2/records/closing-leftovers.md#the-suites)).
No test failed in any run, and none was retried.

| Suite | Tests | Time |
|---|---|---|
| `make -C front test` | 1,121 | 7.4 to 9.7 s |
| `make -C slice test` | 1,758 | 18.2 to 19.8 s |
| `make -C wizard test` | 944 page tests and 184 tool tests | 18.4 to 20.5 s |
| `make -C wizard test-browser` | 199 | 85.6 to 94.6 s quiet; 131.8 to 137.3 s with four processors kept busy |
| `make -C together test` | 37 | 80.7 to 85.5 s |
| `make -C slice test-upstream` (the real Orca) | 122 | 203.4 s |
| `make -C together test-orca` (the real Orca) | 2 | 4.8 s |

The fixes of closing-leftovers' own third review round (one page test, one test fake and
documents) merged after this without a further review; the fast suites passed on them twice
more.
