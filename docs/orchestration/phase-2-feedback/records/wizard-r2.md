# The final review, round 2: the wizard

Worktree `.worktrees/fb-integrate`, branch `feedback/phase-2-review`, Thu 2026-12-03 00:20 to
01:08 PT (the end is the time of the round's last commit). Each finding, what was found and what was done, is in
[the final review's record, "Round 2, wizard"](final-review.md#round-2-wizard). This record
holds the decisions and what is left.

## What was built

- Removing instances (a part removed, a quantity lowered) keeps the last placement check's
  answer for the instances left, so the Layout step's model never reads a check older than
  its instance list; a listener of the layout that throws stops nothing (`4a671d2`).
- The Layout step keeps its last line's margin inside its kept height (`83a6a10`).
- "This slice began again from the start." only for a slice that had begun (`d1f2817`).
- The documents say the Layout step's status line is cut with "…" at 320 px (`26031c3`).
- "Remove all parts" in comments, test names and the details (`79d156c`).
- A shadow asks once whether a side is covered for edges one above another, and the first
  check's cost on made-up parts at the limit is stated (`f2caed9`).
- The guide's sentence on the estimate's error matches the others (`f8f8976`).
- The details file follows the code (`4a07f2a`); pictures in
  [look/wizard-r2](../look/wizard-r2/README.md), made by `make -C wizard look-wizard-r2`.

## Decisions made

1. Removed instances take their problems out of the last check, and the problems of the
   instances left stay shown until the new check answers. Emptying the check would have
   flashed a green "fits" line until then.
2. A listener's fault goes to `reportError`, the browser's own way to raise the page's error
   event without throwing, so the page's reports about itself send it. Where there is no
   `reportError`, as on Node, the fault is thrown in a microtask.
3. The status line keeps one line with "…" at 320 px, and the documents say so. Short words
   only at narrow widths would give each problem a second sentence, and the whole sentence is
   already under the view and in the tooltip.
4. A slice is said to have begun again only when the page knows it had begun: a running
   report came for it, its card already said so, or, on a page that came back, its cancelled
   report counts time run. The front server no longer knowing a slice tells a page that came
   back nothing, so its card does not say it.
5. The method `newPlate` keeps its name, since it does begin the plate again with a new
   plate_id, and its comment says once that it is Remove all parts.
6. The 8 px finding was fixed at the cause it names, which was measured, though the move
   itself was not reproduced. The new test checks that cause directly.

## Targets missed

- The comb of 13,000 teeth still takes 1.0 to 1.9 s for its first check of a lie, and the
  column with uneven walls about 1.5 s. Both are made-up parts built to be hard; no real part
  of the repository comes near.

## Not done

Nothing.

## Needed from another lane

Nothing.

## For the owner to look at

- The Layout step's status line at 320 px, cut with "…" for most problems
  ([decision 3](../../../phase-2-feedback-review-guide.md)).
- A page reopened after the slice service restarted no longer says "This slice began again
  from the start.", since it cannot know whether the slice had begun.
