# The final review, round 3: the wizard

Thu 12-03 01:48 to 02:05 PT, on branch `feedback/phase-2-review` in the worktree `fb-integrate`.
The findings and what was done with each are in
[the final review's record](final-review.md#round-3-wizard); the pictures are in
[look/wizard-r3](../look/wizard-r3/README.md).

## What was built

- **The panel line takes no room (blocking, items 11 and 13).** The line is drawn over the top
  of the body, hanging from the header's lower edge (`wizard/src/css/wizard.css`), so the header
  keeps its height when it comes and goes, for a reason of any number of lines; a press passes
  through it but for its link and button. New browser test, at 320 and 680 px:
  `test_the_panel_line_coming_and_going_never_moves_the_view_and_the_handle_turns_at_the_next_press`,
  seen failing first (the view went from 270.3 to 293.1 px at 320, 271.0 to 310.5 at 680).
- **A check in flight across a removal (minor, item 12).** `dropInstances` moves `version` and a
  count of removals (`drops`); `runCheck` takes no answer asked before a removal and asks again.
  `forgetRemoved` publishes at once, so what holds Next is that of the instances left from the
  first telling. Node test with the check answer worked out before the removal and delivered
  after it, seen failing first with the finding's exact sentence ("Bracket #1 and Box #1 are
  0 mm apart; …"). The fake worker gained `hold(op, { workedOut: true })`.
- **Round 2's fixes held by tests (minor, items 12 and 21).** Two Node tests read the model at the
  first telling after a removal (three instances, the first removed; an instance too long for the
  plate keeping Turn it to fit), and a slicing test of a slice seen only `queued` whose
  cancelled report counts time run.
- **Documents.** The wizard's details no longer tell a speed-up's history; the slice service's
  details state the placing bound's figures as what the bound prevents; the wizard's guide says
  the two counts of places are fixed as built and settings from phase 3; guides and details
  describe the panel line over the step and the removal rule.

## Decisions made

1. The panel line is drawn over the top of the body rather than given a kept height in the
   header: a kept height would leave an empty row under the tabs on every step and still grow for
   a reason of several lines. It departs from the mockup, whose line grows the header; the
   owner's "nothing moves by itself" rules. It covers the plate summary while shown.
2. The line takes no press but for its link and button, so the press that ends the passing use
   reaches the view at once (the rotation handle or an instance under the pointer).
3. The redundant guard in `problemMessages` (`q.instances.every((n) => instances[n])`) was
   removed: with no outdated answer ever taken, the filter in `dropInstances` is the one rule, and
   the tests now kill its mutant (`every` to `some`).
4. `parked.delete` in `dropInstances` stays without a test: instance ids are never reused
   (`nextId++`), so it only keeps the set small and no behaviour shows it.
5. `forgetRemoved` publishes instead of only telling, so `layoutProblem` is never a removed
   instance's sentence between the removal and the next check's answer.

## Mutants checked by hand

Killed by the new tests, each run then restored: `every` to `some` in the problems' filter; the
problems' instance numbers not moved; bounds and shapes not picked; heights alone not picked;
`fits` not remapped; `began() || r.elapsed_s > 0` cut to `began()`.

## Suites run

- `make -C wizard test`: 1,392 page tests and 320 tool tests, all passed.
- The wizard's browser suite (`tests_browser`): 349 passed.

## Targets missed, not done, needed from another lane

None.

## For the owner to look at

- The panel line now lies over the top of the step for as long as it shows (8 seconds or the
  next move; while the server is slow, until a request is answered), covering the plate summary
  ([pictures](../look/wizard-r3/README.md)).
