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
   find the rest in the records. Chosen: the three that a living document already holds in
   full (the slice service's lines at a deploy, a quick change off its menu, the five
   proposals) and the cookie of a user in sixty groups get one paragraph and a link; the
   others get a section with what it is, what the code does, the options, a recommendation and
   what is not known. Added from the records, since each is left for the owner there with no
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

## Targets missed

- **"A short guide."** The guide is about 950 lines. The task asked for every target missed,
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

## For the owner to look at

- [The guide for the owner's review](../../../phase-2-review-guide.md), from its first line.
- The folder's [README](../README.md): the records, the two seam files and the look folders.
