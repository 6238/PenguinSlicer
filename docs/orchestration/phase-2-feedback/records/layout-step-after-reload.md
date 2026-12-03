# The Layout step after a reload

A fault found on Thu 2026-12-03 while item 30 was built
([layout-selection-and-shared-orientation](layout-selection-and-shared-orientation.md#the-reviewers-reload-an-existing-fault-on-main-as-here)),
fixed on the branch `fix/layout-step-after-reload` on Thu 2026-12-03 (Pacific time). The guide to
the build says how to see it: [The Layout step after a reload](../../../phase-2-feedback-review-guide.md#the-layout-step-after-a-reload-a-fault-fixed).

## The fault

Reproduced in Chromium on `origin/main` (300d96a) with the real parts `inner-spacer.stl` (three)
and `pulley-v3.stl` (two), one spacer moved 1 mm from another so that the pair is too close, the
plate stored, then the page reloaded on the Layout step. Once the page had opened, and still after
every part was read and the layout had nothing in hand:

- **Drawn:** the plate and its figures line, and no instance at all: the view had no mesh for any
  of the five, though every part's mesh had arrived in the page.
- **Checked:** nothing. No instance had a footprint, so no outline, no handle, no red and no
  message. The layout's own status said "All 5 instances fit the plate.", and the status line
  drawn on the step said, in green, "No instances yet: add parts on the Parts step.", the words
  of the empty plate it was last drawn from. Nothing held Next.
- **How long:** until the next change of the layout (a click, a drag, Arrange, leaving the step
  and coming back, a setting that changes the spacing); nothing else ends it.
- **A sign-in trip** that comes back to the Layout step (the fake front server's cookie key
  changed, so the page goes to sign in and comes back): the same.
- **A second part still arriving** (its upload unanswered at the reload, and again after it):
  the same for the instances already on the plate, until the arriving part arrives; its
  instances then join, and the join checks the plate and tells the view, which ends the fault.
- **Opened on another step, the Layout step opened after:** not affected. The plate was drawn,
  checked and held Next as before the reload.
- **On to the Preview step:** with Next not held, Next took the user to the Preview step, which
  submitted the plate (on the fake front server, a `POST /api/slices` and a sliced file). The
  real slice service refuses such a plate before Orca runs, with its own placement check
  (`slice.placement_too_close`, or `slice.placement_off_plate` or `slice.placement_too_tall`;
  `slice/src/penguin_slice/service.py`, `PLACEMENT_CODES`, tested in `slice/tests/test_service.py`),
  and the Preview step shows that failure with its button back to the Layout step. So nothing
  that breaks a rule could be sliced or downloaded, but a user could get as far as a refused
  slice on a plate the Layout step had shown as fine. The Preview step's own wait for the Layout
  step's work (`ready()`) did not catch it, since the layout had no check left to run.

## When it entered

With the stored layout itself: pull request #43, merged as f0566a8 on Fri 2026-11-27 23:23,
which built the Layout step's behaviour. A probe run on each source (`git archive`, built, one
browser test) shows the fault on f0566a8, on 995539a just before the review commit 275f4ec
(Fri 2026-11-27 22:52, "a page opened again … is checked before it says anything fits"), on
275f4ec itself, and on 300d96a, `main` before this fix. The review commit's check before
anything fits worked for a page opened on another step, and never for one opened on the Layout
step, for the reason below.

## The cause

The opening sets the stored step in the store before the stored plate's parts and instances are
taken up (`main.js`: `openWizard`, then `settings.resume()`, `parts.resume()`, `layout.resume()`).
The Layout step's behaviour hears the step change to `layout` and joins the instances to the parts
at once. At that moment it holds no instances, so that join runs the placement check on an empty
plate, which answers at once and marks the check as done (`checked.at`), and tells the step,
which draws the empty plate's status line. `layout.resume()` then takes up the stored instances
and joins again: no instance is added or removed, and the check is marked as done, so the join
neither checks nor tells anyone. The view, which draws the instances only when the layout tells
it, is never told; and nothing holds Next, since the Layout step's problem in the store is
written only when a check answers.

## The fix

At its cause, in `wizard/src/layout.js`: entering the Layout step joins nothing before the
stored plate is taken up (`loaded`), so no check is asked and nothing is told before then; the
join for a page opened on the Layout step is `resume()`'s own. `wizard/src/panel/layout-view.js`
gains a test hook, `placed(id)`, the turn and position of an instance's mesh as drawn.

The first version of this fix also had `resume()` throw away any check's answer from before
the stored instances were taken up. The review found that no test failed without it, and with
the guard above it covers nothing: every way a check is asked (entering the step, a change of
the parts, the Preview step's catch-up) waits for `loaded`, and the rechecks on a change of
configuration or settings run only with instances, which exist only once the stored plate is
taken up. So nothing can be checked before `resume()`, and the reset was taken out. The guard has
its own test: "nothing joins, checks or tells before the stored plate is taken up, though the
opening sets the Layout step first", which fails without it.

### The wait before the stored plate's check answers

The review measured it from a reload to the stored plate's problem in the store: 45 to 322 ms on
two real parts, 669 to 698 ms on all eight (logs under `/var/tmp/fb-review-layout-reload/`).
In that wait the first fix still showed a green "No instances yet: add parts on the Parts step.",
an empty view, "0 instances on the plate" and an open Next, and Next or the Preview tab led to a
Preview step with only its heading until the page came back. The orchestrator ruled it a fault,
overruling this record's first ruling. Now:

- The opening says in the store that the stored plate's instances are not checked yet
  (`layoutChecking`, set when the stored plate has instances). The layout's model says so too
  until a check of them answers (`checking`): the status line reads "Checking the layout…" in
  grey on no ground (no sentence for a check in progress existed; class `checking`), the
  selection line is empty, no message shows, and `whyNotLeave` holds Next and the tabs past the
  step with "Layout first: the layout is being checked.".
- `resume()` tells the view at once, so each stored instance is drawn where it was as soon as its
  part's mesh is there; the Layout step syncs the view on every change of the parts, so a part
  read later is drawn when it arrives.
- `resume()` on another step forgets the instances of parts gone while the page was closed and
  checks the rest, so the wait ends there too (the stored plate's problem then holds the tabs
  past the Layout step from the Parts step, where before it was found only at the Preview step).
- Nothing waits for ever: an empty stored plate is never waited for; a part that cannot be read
  is refused, its instances forgotten and the rest checked; a plate all beside the plate is
  checked and held as usual; a worker that fails ends the wait in its failure's words, which
  hold Next. Left: an opening that throws after the store is set never takes up the stored
  plate, and its Layout step would say "Checking the layout…" for good; the page is then marked
  failed and reported as `page_failed`.

### A check's answer about a plate that is no longer the plate

The review's order: reload on the Layout step; Remove all parts before the stored plate's check
answers; add a new part; click the Preview tab. The panel line said "Layout first: part #1 and
part #2 are 0 mm apart; …", naming parts gone, until the Layout step was opened. Two causes, both
fixed:

- The check's answer was taken and published after Remove all had cleared the Layout step's
  problem, since the removal's own turn waited behind the join that asked the check. Now an
  answer is taken only about the plate it was asked of (`stale()` in `runCheck`): one about a
  part no longer listed stops as superseded, and the removal that follows checks again; one
  asked before the plate's `plateId` changed is asked again.
- Publishing kept the old problem whenever the user was off the Layout step and no instance was
  left. Now the problem in the store is always the plate's as it is now: a plate with no instance
  holds nothing. This alone was a fault without any race: a plate breaking a rule, its last part
  removed on the Parts step, a new part added, and the Preview tab was held by the old message.

Without a reload the race happens too: with the worker's answer worked out when asked and
delivered late, as the real worker does, a lay's check answered after Remove all published the
old plate's problem. Both orders are tested.

**The other steps, checked for the same cause** (a view or a check told only on a change and
never once the stored plate and its parts are ready): the Settings step is drawn again when the
stored changes are taken up (`settings.resume()` tells its listeners); the Parts step when the
stored parts are (`parts.resume()`, and each part's drawing as it is read); the Preview step
waits for the opening, every part, the layout's catch-up and its work before it reads the plate
(`ready()`), and with this fix the catch-up checks the stored plate; the Send step is drawn from
the slicing and sending state and on every change of step. None had the fault.

## Rulings

- **The wait before the stored plate's check answers** is held, as above (the orchestrator's
  ruling, which replaced this record's first one: the step showed what it showed before and Next
  was not held). The sentence "Checking the layout…" and the panel line's reason "the layout is
  being checked." are new, since the wizard had none for a check in progress.
- **A part still arriving** at the reload keeps its place in the order of parts; its instances
  join when it arrives, as for a part added on the step. The stored instances of the parts
  already read are checked and drawn meanwhile.

## Tests

Each was seen failing before its fix and passes with it (the first browser tests fail on `main`
at their wait for every instance to be checked and drawn).

- `wizard/tests_browser/test_layout_reload.py`, in Chromium on the real clock, waiting on events
  only:
  - after a reload, and after a sign-in trip, that land on the Layout step: every stored instance
    drawn with its lay, turn and place as before the reload (the mesh's quaternion and position),
    checked, in the same colours with the same red ones; the same messages, a red status line, the
    same Layout step problem, and Next held;
  - after a reload: Next and the Preview and Send tabs held with the panel line's "Layout first:",
    and no slice submitted;
  - a reload with a third part still arriving: the plate checked and drawn and Next held while it
    arrives, the part joining when its upload is answered, the stored instances where they were;
  - the page opened on the Parts step and the Layout step opened after (passed before the fix
    too: kept so that it stays so);
  - with the worker's answer to the check held in the page: "Checking the layout…" in its
    neutral style, an empty selection line, no message, Next held, the Preview and Send tabs held
    with "Layout first: the layout is being checked."; then, released, the plate drawn, checked
    and held as before the reload, and no slice submitted;
  - the review's order: the check held, Remove all parts, the answer released, a new part, the
    Preview tab: no problem of the old plate in the store at any moment, and no "Layout first:".
- `wizard/tests/layout.test.js`, the opening's order held as in the page (the test's `openPage`
  now makes the modules before the opening sets the store, as `main.js` does, and sets
  `layoutChecking` as the opening does), the worker's `check` held and worked out when asked:
  - "a page opened again on the Layout step checks the stored instances and tells its
    listeners: a plate that breaks a rule holds Next";
  - nothing joined, asked of the worker or told before the stored plate is taken up (fails
    without the guard);
  - the wait's model (status, selection line, problems) and store, settled by the answer;
  - the wait ended on a page opened on another step, for an empty stored plate, for a plate all
    beside the plate, for a part whose stored bytes cannot be read, and by a worker that fails;
  - an answer after Remove all never published, after a reload and with the Layout step left
    during a lay's check (each fails without `stale()`);
  - the last part removed on the Parts step clears the step's problem (fails with the old
    publishing).
- `wizard/tests/drawing-summaries.test.js`: its fake parts gain `subscribe`.
- `wizard/tests_browser/test_layout_selection.py`: the test that recorded the fault now waits for
  every instance to be checked and drawn without telling the view.

## For the owner

- Nothing to decide. "Checking the layout…" is a new sentence on the step, and a page opened on
  another step now holds the tabs past the Layout step with the stored plate's problem; both
  can be overruled.

## Suites

On an aarch64 Linux machine, Thu 2026-12-03, after the review's four points (Pacific time, the
last run about 13:00):

- `make -C wizard test`, twice in random order (seeds 4259889901 and 2681992964): 1,426 of the
  page's tests and 320 of the tools' tests passed each time.
- `make -C wizard test-browser`, once: 369 passed.
- Mutation by hand: without the guard, five tests of `tests/layout.test.js` fail; without
  `stale()`, the two Remove all tests; with the old publishing, the last-part test; with
  `wizard/src` as before the review, the two new browser tests with the check held and seven of
  the new Node tests.
