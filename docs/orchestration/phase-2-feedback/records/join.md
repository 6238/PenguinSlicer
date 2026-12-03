# Record of batch join

The joining of the four lanes that built the owner's feedback on the phase 2 review
([the feedback](../../../phase-2-review-feedback.md)) on the branch `feedback/phase-2-review`, in
the worktree `.worktrees/fb-integrate`. Begun Wed 12-02 19:45 PT; this record written Wed 12-02
20:25 PT and completed Wed 12-02 20:42 PT, when the last suite ended.

## The pull requests

All four into `feedback/phase-2-review`, each merged with a merge commit, in this order:

| Pull request | Branch | Items | Merged (PT) | Conflicts |
|---|---|---|---|---|
| [#82](https://github.com/6238/PenguinSlicer/pull/82) | `feedback/slice` | 14, 18, 19, 20, 21, 23, 27 (the slice service's half) | Wed 12-02 19:45 | none |
| [#83](https://github.com/6238/PenguinSlicer/pull/83) | `feedback/front` | 19, 20, 21, 24, 25 | Wed 12-02 19:45 | none |
| [#84](https://github.com/6238/PenguinSlicer/pull/84) | `feedback/wizard-panel` | 1 to 9, 15, 17, 20, 21, 27 (the wizard's half) | Wed 12-02 19:46 | none |
| [#85](https://github.com/6238/PenguinSlicer/pull/85) | `feedback/wizard-layout` | 11, 12, 13, 14 (the wizard's half) | Wed 12-02 19:47 | `wizard/README.md`, resolved in the lane's worktree (commit `860d284`) |

### The one conflict: `wizard/README.md`

Two hunks, both in the guide's account of the placement check, between the panel lane (item 2:
the step's messages and the instances in trouble) and the layout lane (item 14: true outlines).

1. **The paragraph "The placement check".** The panel lane had it colour "the instances in
   trouble and write the step's messages"; the layout lane had it colour "the status line" and
   measure "the spacing between true outlines" over a shared set of plates that names nested
   corners, a ring's hole and overhanging shelves. Kept both true statements: the panel lane's
   account of what the check drives, the layout lane's account of what it measures and of the
   shared plates.
2. **The rows "The placement check" and "The Layout view" of the table of figures.** Kept the
   panel lane's purpose ("The instances in trouble turning red while the user moves things"),
   the layout lane's measured figures (true outlines, the nested L's, the shared-machine runs),
   and the panel lane's limit of 157,284 triangles "(measured at 150,000)", as item 20's
   overruling says. The panel lane's "turned at 17 to 20" was dropped, since the layout lane
   showed that a turn draws a frame only at each whole degree and replaced it with that account.

The layout lane's merged branch passed the wizard's page tests (1,335) before it was pushed.

## What joining found

Each mismatch, which side departed and how it was fixed.

1. **The status line during a drag (items 2 and 13 together; the wizard).** The layout lane
   (item 13) showed the problem in the status line during a drag, at once, with the instances
   red. The panel lane (item 2, review round 2) moved the messages above the view and froze the
   status line and the messages while the pointer is held, so the view never moves under it.
   Joined, a drag onto a neighbour showed the instances red under a green "✓ All 2 instances fit
   the plate.", the opposite of the owner's "the colour and the message always agree". Two
   browser tests of the layout lane failed on it. The panel lane's freeze departed from item 13.
   Fixed in `wizard/src/panel/layout-step.js` and `wizard/src/css/wizard.css` (commit `a1b7b69`):
   while held, a status line that showed at the press keeps its one-line place and is drawn at
   every change, turning red there (class `held`); the messages still wait for the release. The
   drag test now also holds the view's top still while the line turns red. Guide and details
   updated; pictures in [look/join](../look/join/README.md).
2. **The joined suite's figures (together/).** No lane owned `together/`; each item that crosses
   the seam left it behind:
   - item 18: the busy test filled two waiting places; it now fills four and the fifth is busy;
   - item 20: the size test sent 7,500,085 bytes as over the limit, which the front server now
     passes; it sends 7,864,321, checks "7.5 MB" in the sentence and that 7,864,320 is not refused
     for its size;
   - item 27: the bounds test expected 338 settings and tried text settings; the table holds 334
     and none of kind text;
   - item 21: the restart test quoted "The slicer restarted, so this slice began again."; the
     wizard says "This slice began again from the start.".
3. **Printer delivery's sentences (item 21; delivery/).** No lane owned `delivery/`. Its fast
   suite failed 3 tests against the contract's example files at joining: the two rate-limited
   sentences said "requests", and `delivery.daemon_never_reported` the old sentence. Printer
   delivery departed from the contract. Fixed (commit `0675c44`), with `delivery.request_too_large`
   now in the service's words, and the words tests allowing "the PenguinSlicer team" and nothing
   else with "team".
4. **Links between guides.** The front server's guide linked a heading of the slice service's
   guide that the slice lane removed ("The slice service's last lines at a deploy"); now
   [The log](../../../../slice/README.md#the-log). Three links to the wizard's
   `#advanced-mode` (kept as an anchor) now name `#advanced-settings`. The plan's open item
   "the five proposals nobody has ruled on" pointed at a removed section; the owner ruled on
   them (item 23) and the item is gone.

No mismatch was found between the slice service's and the wizard's placement checks: the eight
shared plates of nested parts give the contract's answer through the real slice service, and the
same corners nested by hand pass both checks (below).

## What was built here

- **The joined suite** (`together/`), for the feedback:
  - four slice jobs wait and the fifth is told the slicer is busy (`tests/test_failures.py`);
  - the part's limit in bytes, the megabyte of 1,048,576 bytes and the reworded sentence
    (`tests/test_failures.py`); the triangles' limit is the slice service's own check of a
    part's contents and is tried in its own suite;
  - a slice service stopped just after writing lines exits only once the front server has
    gathered them, and every line, the last included, is in the front server's log folder, each
    once (`tests/test_log.py`). Mutated by hand: with the slice service's wait for the receipt
    taken out, the test fails, the log folder holding only the first line;
  - the eight shared plates of nested parts submitted through the front server to the real
    slice service, answered as the contract expects, and three corners nested by hand that the
    wizard shows green and the real slice service slices, then one moved to 4 mm that the
    wizard names and holds and the slice service refuses for the same pair
    (`tests/test_nesting.py`, new);
  - in the walk, a slicing card held at its stage showing the percentage, the stage and the time
    elapsed and no time left or expected time, while the slice service still logs its seconds
    expected; and the Send step with no printer paired showing "Sliced file cannot be sent
    directly to printer." and the one linked sentence to the pairing instructions on GitHub, in
    a new tab, with no word of Orca Slicer or Bambu Studio (`tests/test_browser_walk.py`);
  - the gathering every 5 seconds is stated in the log test and the guide.
- **Printer delivery**, item 21's sentences, as above.
- **The contracts**: every *to be built* mark of the feedback removed (items 14, 15, 18, 19, 20,
  21, 24, 27), since each is now built in every component. Added to
  [The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows):
  how the slice service decides at exactly the figure less 1e-6 mm, and "A bound on the work",
  which lets a check decide near pairs by their footprints past a bound on the pairs compared,
  the outline pieces made and the outlines placed (the slice lane's decisions R2, R5, R7).
  `received` in "Gathered before it exits" now counts no further than the last line written
  when the request arrived.
- **The term "advanced settings"** (item 9) in the plan, the architecture, the front server's
  guide and details, the joined suite and the repository's `CLAUDE.md`.
- **`CLAUDE.md`** lists the wizard's new picture targets `look-panel-feedback` and `look-panel-2`.

## Decisions

1. The general rate-limited sentence of printer delivery, which had to lose "requests", reads
   "Too many questions reached PenguinSlicer in a short time.", in the words of the two
   rate-limited sentences beside it.
2. During a held drag, when the red messages already showed at the press, the status line stays
   hidden and the messages stay until the release: showing the line would push the view down
   under the pointer. In that case a new problem made by the drag is red in the view before it
   is in words. See "For the owner to look at".
3. The Layout step's own sentences keep "lower the quantities and print the rest on a new
   plate" (the panel lane's question): there the advice is to make a second plate for the
   instances that do not fit, which the Parts step's "print the rest later" does not say.
4. The plan's open item about the five proposals is removed, not reworded: the owner's ruling is
   in the slice service's guide.
5. A shared plate of nested parts is submitted with the configuration's first profile and the
   shared plate's own `enable_support`, since a plate through the front server must name a
   profile the configuration offers; whether supports are on is all the spacing rule reads.
6. `wizard/src/css/panel.css` keeps "Advanced mode" in three comments: the file must equal the
   mockup's byte for byte (`tests/page.test.js`).

## Suites

All in `.worktrees/fb-integrate` at the branch's head, on Wed 12-02 (PT).

| Suite | Result | Time |
|---|---|---|
| `make -C slice test-parallel WORKERS=2`, random order, twice (Wed 12-02 19:47 PT, Wed 12-02 20:22 PT) | 2,094 passed each time | 17.7 s, 16.6 s |
| `make -C front test-parallel WORKERS=2`, twice | 2,028 passed each time | 12.6 s, 10.3 s |
| `make -C delivery test-parallel` | 3 failed, 1,930 passed at joining; after the fix 1,936 passed, twice | 11.8 s; 9.5 s, 12.4 s |
| `make -C wizard test` (page tests, random order; tools) | 1,335 and 320 passed, three times | about 10 s and 16 s |
| `make -C wizard test-browser`, under the browser lock | 2 failed, 335 passed at joining (item 13's tests, above); after the fix 337 passed | 145 s; 137 s |
| `make -C slice test-upstream`, under the real-Orca lock (Wed 12-02 20:05 PT) | 128 passed | 217 s |
| `make -C together test-orca` (takes the real-Orca lock itself), under the browser lock (Wed 12-02 20:22 PT) | 3 passed | 38 s |
| `make -C together test`, under the browser lock, first run (Wed 12-02 19:58 PT to Wed 12-02 20:17 PT) | 2 failed, 80 passed (the restart sentence; the 338 settings) | 1,138 s |
| `make -C together test`, the changed files alone after the fixes | 16 passed; `tests/test_nesting.py` alone three times, 9 passed each | 39 s; about 5 s each |
| `make -C together test`, whole, second run, under the browser lock (Wed 12-02 20:23 PT to Wed 12-02 20:41 PT) | 91 passed | 1,091 s |
| `contracts/scripts/check_user_words.py` | ok | |

## Targets missed

- None of the suites' limits was met short: the joined suite's whole run took 1,091 s with 91
  tests, under its 1,800 s limit, which is unchanged.
- Not measured again: the Layout step's hold at the start of a drag (the layout lane's record
  says it stays over 250 ms on the real mix); the change here draws one line more while a
  pointer is held.

## Not done

- No picture of printer delivery's three reworded sentences: they were already the contract's
  example files, which the wizard's browser suite answers with and its pictures show.
- Railway's tests that a deploy of both containers loses no log line are phase 3's, entered in
  the plan by the lanes (item 19).

## Rule slips

- `delivery/relay/tests/test_relay_limits.py` was edited once with `sed -i` (the two quoted
  rate-limited sentences); its backup file was removed by its literal path.

## Needed from another lane

None. Every entry in the lanes' records was acted on here or was already built by another lane:
the front server's gathering every 5 seconds (built on `feedback/front`), item 14's slice half
(built on `feedback/slice`), the stale 7,500,085 in `wizard/src/units.js` (gone on
`feedback/wizard-panel`), Slice again for a failure of the service only when retryable (built on
`feedback/wizard-panel`).

## For the owner to look at

- **A drag that adds a problem while red messages already show** turns the instances red at
  once, but its words arrive only at the release (decision 2).
- From the slice lane: nested plates that print well carry Orca's warning "… is too close to
  others, and collisions may be caused." in the sliced file's summary; a part tucked wholly under
  another's overhang is refused, since their shadows overlap; and a plate made only to defeat
  the check is refused as "closer than 5 mm" once it passes a bound on the check's work, though
  its shadows may keep the spacing. No real plate comes near the bounds.
- From the layout lane: the dashed outline is barely visible under flat parts.
