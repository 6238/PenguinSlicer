# Batch final-fixes-documents: the final review's findings on the documents as a set

Built Sat 2026-11-28 on the branch `phase-2/final-fixes-documents`, from `origin/main` at
7c91112. The batch fixes the findings of the final review on
[the plan](../../../plans/penguin-slicer-plan.md), [the architecture](../../../architecture.md),
the root [README.md](../../../../README.md) and [CLAUDE.md](../../../../CLAUDE.md), and the
records. Other batches were at the same time fixing the wizard, the front server, the slice
service and the contracts, each in its own folder and its own two documents; this batch kept
to `docs/`, the root README.md and CLAUDE.md.

## The findings, one by one

The findings are the reviewers' six sections, numbered here in their order.

1. **The plan, the root README and CLAUDE.md say the wizard's steps and the front server
   are unbuilt** (blocking, lens: documents).
   - The plan's "Short answer": fixed. It says phase 2 is built and awaits the owner's
     review, what waits for a second release, and that whether phase 2 is done is the
     owner's to say.
   - The plan's "The repository", the wizard and the front server: fixed.
   - "Where things stand" headed Fri 2026-11-27 while reporting Sat 2026-11-28: fixed; it is
     headed Sat 2026-11-28 and opens with phase 2 built and awaiting the owner's review. The
     joined suite has a line of its own.
   - The slice service "except Deploys, which its guide lists as still to be built": fixed;
     it says Deploys is met as far as one machine can show it, and hosting's part is
     phase 3's, as [its guide](../../../../slice/README.md#what-is-built-and-what-is-not)
     says.
   - The root README's table: fixed for the wizard and the front server; it also says, under
     the link to the plan, that phase 2 is built and awaits the owner's review.
   - CLAUDE.md's row for `front/`: fixed, in the same form as the wizard's row.
   - "What phase 2 builds is marked in each [contract] as to be built": fixed in CLAUDE.md
     and in the plan (twice: "The repository" and phase 2's list of components). Left in
     [contracts/README.md](../../../../contracts/README.md): the contracts are another
     batch's folder.
2. **The architecture says a deploy loses no log lines** (blocking, lens: documents).
   - The architecture's sentence under "What a restart does": fixed. It says what each kind
     of restart loses: a crash of either container up to a minute of lines, a deploy of the
     front server none, a deploy of the slice container up to a minute of the slice
     service's lines. The row of "All the state, in one table" for the log says the same.
   - The owner's choice: fixed, in a new section of the architecture,
     [What is undecided](../../../architecture.md#the-slice-services-lines-at-a-deploy),
     with what it is, what the code does today with its figures, options A to D with their
     cost and what a user and a reader of the log see, the seam record's recommendation (C),
     and what is not known. The plan's list "Needing an answer from the owner" names it,
     and the seam record's mismatch 5 links to it.
   - In the slice service's or the front server's "What is undecided or unmeasured": left;
     those guides are other batches' documents, and the choice spans the two components,
     which is what the architecture is for (decision 1).
3. **The details files of the front server and the wizard have no "To be built" section,
   which CLAUDE.md's rule relies on** (minor).
   - CLAUDE.md's rule against the two files: fixed, by changing the rule (decision 2).
   - The slice service's details file: eighteen "Built: see ..." stubs under "To be built",
     line 13's STL files, line 26's date: left; the file is the slice service batch's.
4. **Three broken links in the records** (minor).
   - [wizard-3-identity-storage-worker.md](wizard-3-identity-storage-worker.md) line 254 and
     [wizard-4-parts-step.md](wizard-4-parts-step.md) lines 155 and 204: fixed; they go one
     folder up to `look/`, not two.
   - The bare file names in code spans in [oracle-offered-faces.md](oracle-offered-faces.md)
     (two), [wizard-1b-trial-geometry.md](wizard-1b-trial-geometry.md) and
     [wizard-7-layer-preview-view.md](wizard-7-layer-preview-view.md): fixed, each made a
     link.
5. **The architecture's wording of what is built, and one figure repeated in four
   documents** (minor).
   - "Most of this design is not built yet": fixed; the architecture says what of the
     design is built (what runs on one machine) and what is not (hosting, signing in with
     Onshape, printers). The plan's "Where things stand" says the same of the hosted
     architecture.
   - The joined suite "is written by the front server's builder once the three components
     exist": fixed; it says the suite is built and links to its README.
   - "A sliced file is 8.8 to 14.1 MB": fixed in the architecture, to 0.08 to 14.1 MB, the
     range of the slice service's table of measurements, with a link to it (decision 4).
     Left in [front/README.md](../../../../front/README.md),
     [front/README-details.md](../../../../front/README-details.md) and
     [wizard/README.md](../../../../wizard/README.md): those are other batches' documents.
6. **The plan's short answer and the root README say the wizard's steps are not built and
   the front server is not started** (blocking, lens: completeness): the same as finding 1,
   fixed there.
7. **Smaller stale statements of what is built** (minor, lens: completeness).
   - (a) CLAUDE.md's row for `front/`: fixed (finding 1).
   - (b) [contracts/settings-table.md](../../../../contracts/settings-table.md) line 3: left;
     the contracts batch's folder.
   - (c) [contracts/plate-configuration.md](../../../../contracts/plate-configuration.md)'s
     "To be built" marked "Partly built in phase 2": left; the contracts batch's folder.
   - (d) the plan's line 131: fixed; contracts/README.md line 18: left (finding 1).
   - (e) [wizard/README-details.md](../../../../wizard/README-details.md) listing the stored
     work cleared for a different user under phase 3: left; the wizard batch's document.

Beyond the findings, a throwaway script outside the repository checked every link and
anchor of every Markdown file changed since commit 329ef5a (56 files on this branch). Before
the batch it found exactly the three broken links of finding 4 (its first form also flagged
six anchors to headings that hold a code span with angle brackets, which was the script's
fault: inside a code span the text is kept in the anchor; it was corrected). After the batch
it finds none.

## Decisions made

1. **Where the owner's choice about the slice service's lines at a deploy is written.** The
   task allowed the front server's guide or the architecture; the reviewers suggested the
   slice service's or the front server's guide. I put it in a new last section of the
   architecture, "What is undecided", and named it in the plan's list. Reason: the choice
   spans two components (option B changes the slice service, option C the front server), the
   architecture is the document of what spans components, and the two guides were being
   edited by other batches at the same moment. To overrule: move the section into either
   guide's "What is undecided or unmeasured" and leave a link in the architecture.
2. **CLAUDE.md's rule changed, not the two details files.** CLAUDE.md said everything
   outside "To be built" is true of the code as built; the wizard's and the front server's
   details files instead name their built sections in an opening paragraph and list the work
   of each phase under "By phase", with the design of later phases in their body. The task
   said to change whichever is cheaper and still true. Restructuring two files of 2,921 and
   3,736 lines, which other batches were editing, would cost far more than three
   sentences, so the rule now names both forms and says what to do when an item of either is
   built. To overrule: give the two files a "To be built" section and put the old rule back.
3. **The sentence about the contracts in CLAUDE.md and the plan.** The documents said what
   phase 2 builds is marked in each contract as to be built; most contracts no longer mark
   it and one still does. I wrote "each describes the code as built unless it says
   otherwise", which is true whatever the contracts batch does with the plate
   configuration's "To be built". To overrule: name the contracts that still mark work for a
   later phase.
4. **The range of a sliced file's size.** The architecture said 8.8 to 14.1 MB, the range of
   two heavy plates. I took the slice service's own table, 0.08 MB (one real part alone) to
   14.1 MB (twelve of the largest block with supports, a run with the ceiling raised), and
   linked to it. To overrule: state the range of a named set of plates instead.
5. **Phase 2's state.** The documents now say phase 2 "is built and awaits the owner's
   review", with its "Done when" the owner's to declare, as the task requires; the plan
   names the guide for the owner that ends the phase without linking to it, since a later
   batch writes it. To overrule: nothing to change but the wording.
6. **The slice service and the standing requirement Deploys.** Its guide says everything
   phase 2 asks of it is built, and its phase 3 adds settings and the measurements on the
   slice container, not a missing piece of Deploys. I wrote that it meets Deploys "as far as
   one machine can show it", with its half of each row of the restart table built and
   tested. Printer delivery's line, still "except Deploys", is unchanged: no finding named
   it and its guide still lists that work for phase 5. To overrule: name what of Deploys the
   slice service still lacks.
7. **What is the batch's to fix.** Findings in the contracts, in the slice service's,
   wizard's and front server's own documents were left to the batches fixing those folders
   at the same moment, as the task's scope set. Each is listed above as left.

## Targets missed

None.

## Not done

- The findings left to other batches' folders, each listed above: contracts/README.md's
  sentence on what is marked as to be built, settings-table.md line 3, plate-configuration.md's
  "To be built", the slice service's details file (the stubs, the STL files of line 13, the
  date of line 26), the sliced file's range in front/README.md, front/README-details.md and
  wizard/README.md, wizard/README-details.md's phase 3 item already built, and the choice
  about the log in the slice service's and the front server's guides. If those batches did
  not fix them, a later batch must.
- No component's fast suite was run: the batch changes only Markdown, and no test reads any
  file it changed (the only references are comments). The link checker was its check, run
  twice before the pull request and again after merging `origin/main`.

## For the owner to look at

- The new section [What is undecided](../../../architecture.md#what-is-undecided) at the end
  of the architecture, which holds the choice about the slice service's lines at a deploy.
- CLAUDE.md's rule on what of a details file is true of the code as built, under
  "Working here".
