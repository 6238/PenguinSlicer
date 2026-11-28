# Batch owner-review-guide: the guide for the owner's review of phase 2

Built on Sat 11-28 (Pacific time), from 09:58 PT, on the branch `phase-2/owner-review-guide`
from `origin/main` at 3d84761 (the merge of closing-leftovers), by one builder with nobody to
ask. The batch writes [the guide for the owner's review](../../../phase-2-review-guide.md),
the folder's [README](../README.md) listing the records, the two seam files and the look
folders, and links to the guide from [the plan](../../../plans/penguin-slicer-plan.md)'s
phase 2 section (twice: "Where things stand" and "How the building runs") and from
[the root README](../../../../README.md).

Sources read: every record in this folder (each one's decisions, targets missed, not done and
what to look at), the two seam files, the final review's files outside the repository
(`/var/tmp/penguin-final-review/`: `findings.json`, the five `findings-*.md` and
`completeness-summary.md`), the four final-fixes records and closing-leftovers, and the
living documents. Each statement taken from the final review's files, written before the final
fixes, was checked against those five records and against `main` before it went into the
guide; the checks made on `main` are named under decision 4.

The batch changes only Markdown. Its check is a link checker, a throwaway script outside the
repository that resolves every relative link and anchor of the changed files: run before the
record existed, it failed on the folder README's link to this record (1 broken), and it passes
on the batch as committed. The wizard's fast suite ran twice in random order before the
first commit (944 page tests and 184 tool tests each; Node seeds 3063628481 and 4292400249,
pytest seeds 3823910733 and 4215619683) and again after merging `origin/main`.

## Decisions made

1. **Which owner's choices get a full section in the guide.** The task named eight and said to
   find the rest in the records. Chosen: the two that a living document already holds in
   full, with options, costs and a recommendation (the slice service's lines at a deploy, in
   the architecture; a quick change off its menu, in the wizard's guide), get one paragraph
   and a link; every other gets a section with what it is, what the code does, the options, a
   recommendation and what is not known. The first version also gave the five proposals and
   the cookie of a user in sixty groups only a paragraph, saying their living documents held
   them in full; the review showed they do not (the slice service's guide only lists the
   five rules, and the front server's guide names what depends on the cookie's size with no
   options or recommendation), so both now have full sections (decision 13). Added from the records, since each is left for the owner there with no
   target or rule to settle it: the slicing card frozen while the slice service is down
   (closing-leftovers, decision 6), the remedies that offer a retry on a failure marked not
   worth repeating (final-fixes-slice-contracts, Targets missed), the four text settings of one
   character (slice-2) and the High Flow speeds Orca does not use (slice-2, For the owner). To
   overrule: move any of them to Part 3 as a decision only.
2. **The recommendations are this batch's where the records give none.** The records give a
   way to overrule each of the added choices and of the three figures near their targets, but
   no recommendation; the owner's rule for a choice asks for one. Chosen: a recommendation in
   each, said to be the guide's own where a record gave none (mismatch 4 is the one where the
   seam record gives two readings and no choice). To overrule: strike the recommendation; the
   options stand alone.
3. **Mismatch 3 of the wizard and front server seam is reported fixed, not left.** The task
   listed "the two mismatches of the wizard and front server seam that were left". Checked on
   `main`: [slice-done.json](../../../../contracts/examples/wizard-front/slice-done.json) has no
   stage, label or fraction, since batch final-fixes-slice-contracts corrected the three
   examples (its finding 6). Mismatch 4 is still true (the slice service's first running report
   carries no stage, `slice/src/penguin_slice/jobs.py`), and is the one choice. To overrule:
   nothing to change but the wording.
4. **What was checked on `main` before it was stated.** Besides the records: the text settings'
   one-character limit in the table of settings; mismatch 4 in the slice service's code; the
   expired message hiding only the Send button; the examples of a part's record and of a progress
   report; that no sentence of the slice service still says "mentor" or "print server"; that the
   front server still does not catch a deeply nested answer in its client and still acts on a
   record's own slice field; the start commands, the make targets named, the look folders and
   every link and anchor. To overrule: none; it is how the figures were sourced.
5. **Where two records give different figures, the later is given and the earlier named.**
   The front server's fast suite is given as 7.4 to 9.7 s (closing-leftovers), with the earlier
   7.3 to 7.7 s on one worker (check-last-fixes-servers) named; the task's "5 to 8 s" is not a
   figure of any one record. The hold at a drag's start is given as wizard-9's 0.28 to 0.29 s,
   with wizard-5b's 0.39 to 0.49 s named. To overrule: give the range over every record.
6. **The slice service's reworded sentences are named by when they are shown, not by their
   error codes.** The guide keeps code-level names out of its prose; the table's first column
   says in words which failure each sentence belongs to. Two rows were added to the table of
   final-fixes-slice-contracts: the sliced file over the limit (closing-leftovers) and the
   settings Orca refuses together (final-fixes-slice-contracts, finding 1). To overrule: add a
   column with the codes, from the record's own table.
7. **The trial page for the Mac's frame rate inside the container.** The documents say to run
   `make -C wizard trials-serve` on the Mac, on 127.0.0.1:8610, and the Mac reaches only the
   container's published ports. Chosen: the guide gives both ways: on the Mac from its own
   checkout, with the sliced files made as the trial's README says (they are not in git), or in
   the container on port 6238 once the running copy there is stopped. To overrule: publish
   another port for the trials.
8. **No fresh reviewer sub-agent.** The skill reviewing-a-document asks for a fresh reviewer on
   Fable, given only the documents. This batch had no tool to start one. Chosen: the guide was
   read against the skill's four lenses by its builder, and the batch's own reviewer, who did
   not write it, is the fresh reader the task asks for. To overrule: run the skill's review on
   the guide before the owner reads it.
9. **The folder README lists the records in the order their batches merged,** with each one's
   time range, since the guide reads them by component and the merge order is the one fact that
   orders them all. To overrule: list them by component.
10. **Thirty-five batches, this one among them.** The folder holds 34 records before this one.
    The guide says "thirty-five batches built phase 2, this guide's among them". To overrule:
    count without this batch.
11. **A time in one record is not quoted.** The record of final-fixes-wizard gives its last
    browser runs as "16:04 to 16:17 Pacific", after its pull request merged at 08:30 PT; the
    figure reads as UTC (08:04 to 08:17 PT). The guide gives that record's results without the
    time. To overrule: none needed; the record is a builder's account of its day and is not
    edited.
12. **"How it was built and checked" draws the order of the work as a diagram** (a mermaid
    flowchart, top to bottom, six short nodes), since the order is the point of the section.
    To overrule: drop the diagram; the paragraph above it says the same.

### The review of pull request #56, and its fixes (Sat 11-28)

A reviewer who did not write the guide found five blocking and seven minor findings. Each was
checked against `main` before anything changed; all twelve were real and all were fixed, none
declined. The batch changes only Markdown, so no test of a component could fail for any of
them; each fix's check is named below.

13. **Blocking 4: the five proposals and the cookie get full sections.** The guide's Part 4
    now sets out each with what it is, what the code does, the options with their cost and
    what a user sees, a recommendation and what is not known. The cookie's figures beyond
    front-2's 10,360 bytes were worked out for the guide with the front server's own sealing,
    by a script outside the repository run from the front server's environment: without the
    tokens the same cookie is 10,224 bytes; with only the groups' ids, 3,960; under 4,096
    bytes fit 22 groups of 80-character names, 32 of 40 and 42 of 20, with 40-character
    tokens; two tokens of 1,000 characters take about 2,700 bytes. These show the groups, not
    the tokens, take the room, so the recommendation (measure in phase 3; if too large, keep
    only the groups' ids) differs from the front server's guide's "the tokens leave the
    cookie". The plate configuration's size at 150 instances (about 18 KB) is worked out from
    the contract's example and said to be so. To overrule: strike the worked figures; they are
    the guide's, not a record's.
14. **Blocking 1: the walk is described as it was taken.** Section 1.2 now gives the 14-step
    path of [the walk's page](../look/final/README.md) as seven steps to take, says a script
    drove Chromium at 320 and 680 px, and lists separately, as the guide's own additions that
    no walk took, the Layout step's drag, turn (with the round handle; Shift snaps to 45°, as
    the wizard's guide says), patches and Arrange, the layer bar, the colour key and the "?",
    the 9 mm first layer (whose failure the real-Orca suite slices over HTTP, checked in
    `slice/tests_orca/test_orca.py`) and another width. Part 5 now says the walk was driven by
    a script. Checked against `walk-320.json`, the walk's page and closing-leftovers'
    decision 11.
15. **Blocking 2: five remedies offer a retry, not three.** Checked every code of the slice
    service's table on `main` (`slice/src/penguin_slice/errors.py`): with `retryable` false
    and a remedy that says to try or slice again unchanged are `slice.profile_unreadable`,
    `slice.output_unwritable`, `slice.bad_request`, `slice.no_user_key` and
    `slice.unexpected`. Not counted: remedies that ask for a change first ("Choose a printer
    … and slice again", "Try another orientation …") and "Send the slice again" for a slice
    job the slice service does not know, which is a new submission, not the same request.
    The guide's row, the section's table, the options and the recommendation (reword the
    five; the failure nobody foresaw needs a sentence of its own, since it shares one with
    four codes that are retryable) now say so.
16. **Blocking 3: the table of settings' example is listed.** Checked on `main` against the
    slice service's real table (`slice/src/penguin_slice/settings/table.json`): the real
    outer wall speed at 0.30 mm Standard is 120, no setting is marked as varying with the
    nozzle, and the infill group is "Infill". Added with a link to slice-2, Targets missed 3.
17. **Blocking 5: the order of the work and the two merge times.** From `git log` of
    `origin/main` in Pacific time: together-1 merged Fri 11-27 23:16, check-last-fixes-servers
    Sat 11-28 04:34, check-last-fixes-wizard 04:38, together-2 05:23 (7c91112, the commit the
    final review read). Part 5's paragraph and diagram now follow that order, with a sentence
    saying the wizard's batches 5b to 9 merged between the joining's two steps. Part 3's
    "before the wizard's steps existed" now says before the Preview and Send steps were built.
18. **The minor findings.** The drag hold's third figure is named as that of a made-up part of
    150,000 triangles (wizard-9); the quick change's menu section gives the two commands that
    put the hand-written configuration where the front server reads it, checked by starting a
    front server on a scratch state folder and port 27431 and reading the configuration it
    served (the hand-written one, PETG-CF with 35 percent infill), then stopping it; the layer
    preview's typical frame rate is 15 to 20 on the three heavy plates and 29.9 on a small one
    (wizard-7's table, which the wizard's details file follows; wizard-7's "15 to 30" in its
    Targets missed spans the small plate too); "Not measured" gains the time to find the faces
    in Chromium on a large part whose faces are dropped; Part 3 says only the sentences in its
    table were reworded (checked: no sentence of the slice service's code says "mentor" or
    "print server"); the web framework is no longer named.
19. **The diagram was rendered and checked** (minor 7). The guide was served by the house
    viewer (`viewer-http`, which renders Mermaid 11.17.2 with the dark theme) and opened in
    headless Chromium at 1,200 px: the one mermaid fence produced an SVG with its eight nodes,
    no "Syntax error", and the page's scroll width equalled its client width.

## Targets missed

- **"A short guide."** The guide is about 1,100 lines (about 950 before the review's fixes
  gave two more owner's choices their full sections). The task asked for every target missed,
  every decision of the kinds it named with its backing, a full section for each owner's
  choice, the mismatches in two tables and the fifteen findings, which together do not fit a
  short page. Each part opens with what it holds, and the decisions of a proposed name or
  figure are reached through the records' list rather than listed.
- **The review by a fresh reviewer sub-agent** that the skill reviewing-a-document asks for was
  not made (decision 8).

## Not done

- **The guide's own commands were not all run in this batch.** The start commands, the walk
  and the suites were run by closing-leftovers on Sat 11-28 and are quoted from its record; this
  batch ran the wizard's fast suite and the link checker only. The oracle test and the real-Orca
  suites were not run, so that the shared lock for the real Orca stayed free for builders who
  needed it.
- **The running copy at http://localhost:6238/** is the orchestrator's to start; this batch did
  not start or check it.
- **The steps the guide adds to the walk** (section 1.2: dragging, turning, laying on a patch,
  Arrange, the layer bar, the colour key and the "?", the 9 mm first layer, another width)
  were not walked against the real servers by this batch or any other; the guide says so.

## For the owner to look at

- [The guide for the owner's review](../../../phase-2-review-guide.md), from its first line.
- The folder's [README](../README.md): the records, the two seam files and the look folders.
