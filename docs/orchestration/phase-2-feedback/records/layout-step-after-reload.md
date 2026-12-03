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

At its cause, in `wizard/src/layout.js`:

- Entering the Layout step joins nothing before the stored plate is taken up (`loaded`); the
  join for a page opened on the Layout step is `resume()`'s own.
- `resume()` drops any check's answer from before the stored instances were taken up, and any
  check still in flight is not taken but asked again: the stored instances are unchecked until
  a check about them answers. The join that follows then checks them, and the check's answer
  tells the view and the step.

Either change alone ends the fault seen here; both are kept, since the second also covers any
other way a check could answer before the stored plate is taken up. `wizard/src/panel/layout-view.js`
gains a test hook, `placed(id)`, the turn and position of an instance's mesh as drawn.

**The other steps, checked for the same cause** (a view or a check told only on a change and
never once the stored plate and its parts are ready): the Settings step is drawn again when the
stored changes are taken up (`settings.resume()` tells its listeners); the Parts step when the
stored parts are (`parts.resume()`, and each part's drawing as it is read); the Preview step
waits for the opening, every part, the layout's catch-up and its work before it reads the plate
(`ready()`), and with this fix the catch-up checks the stored plate; the Send step is drawn from
the slicing and sending state and on every change of step. None had the fault. One reading for
the future: the Layout view draws an instance only when its part's mesh has arrived and is told
again only by the layout. That holds because the worker answers in order and every part is
read before the layout asks the worker anything; were that to change, the view would want
telling when a part's drawing arrives.

## Rulings

- **The moment between opening and the check's answer.** Until the stored plate's check answers
  (a few tens of milliseconds on these parts), the step shows what it showed before and Next is
  not held. Not changed: the Preview step waits for the check before it reads the plate and
  sends a plate that breaks a rule back to the Layout step, so nothing is submitted, and holding
  Next for that moment would need a new sentence for the panel line.
- **A part still arriving** at the reload keeps its place in the order of parts; its instances
  join when it arrives, as for a part added on the step. The stored instances of the parts
  already read are checked and drawn meanwhile.

## Tests

Each fails on `main` and passes with the fix (the browser tests fail at their wait for every
instance to be checked and drawn).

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
    too: kept so that it stays so).
- `wizard/tests/layout.test.js`: "a page opened again on the Layout step checks the stored
  instances and tells its listeners: a plate that breaks a rule holds Next", the opening's order
  held as in the page (the test's `openPage` now makes the modules before the opening sets the
  store, as `main.js` does).
- `wizard/tests_browser/test_layout_selection.py`: the test that recorded the fault now waits for
  every instance to be checked and drawn without telling the view.

## For the owner

- Nothing to decide. The two rulings above are small and can be overruled.

## Suites

On an aarch64 Linux machine, Thu 2026-12-03:

- `make -C wizard test`, twice in random order (seeds 1234681689 and 2817029813): 1,416 of the
  page's tests and 320 of the tools' tests passed each time.
- `make -C wizard test-browser`, once: 367 passed.
- Mutation by hand: with `wizard/src/layout.js` as on `main`, the new test of
  `tests/layout.test.js` and four of the five new browser tests fail (the fifth, the page opened
  on another step, passes on `main` as said above).
