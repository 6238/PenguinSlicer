# Record of batch printer-fixes-documents

The final review's findings on the documents as a set, after the printer work (the plan's
phase 5, built against the simulated printer: everything on `main` after 0df33aa). Built Sun
2026-11-29 on the branch `printer/printer-fixes-documents`, from `main` at bfac62a. The
findings are the nineteen of the final review's documents file and the completeness
reviewer's four lists; neither is in the repository, so each finding is named below by its
title and what it asked.

The rule applied to every document: it states the design as built, in the present; what is
built against the simulated printer is said to be so; what only the session at the H2S can
settle is said plainly; the plan's phase 5 is not declared done. Every statement of what is
built was checked in the code on `main` before it was written (the relay's `contract.py`,
`service.py`, `errors.py`, `telemetry.py` and `daemon_app.py`; the daemon's `__main__.py`;
the front server's `daemon_routes.py`, `settings.py`, `description.py` and `pyproject.toml`;
`together/tests/test_printer.py` and `test_browser_printer.py`; the contracts).

## The findings, each with what was done

1. **[blocking] Three documents still describe the state before the printer work** (the
   plan's "Words", the pairing guide's opening, the root README's table). Fixed.
2. **[minor] The pairing guide's command does not work as written, and the daemon states as
   fact what the guide calls unconfirmed.** The Developer Mode half: fixed (the guide now
   says the program states it as a fact, and that it is unconfirmed). The command half: left,
   because another batch is changing the daemon's default address at this moment and owns
   the description of that change (decision 8).
3. **[blocking] Printer delivery's guide says the front server does not run the relay and
   the wizard's printer half is unbuilt** (seven places). Fixed, each place.
4. **[blocking] Printer delivery's details file says the same, and its "To be built" holds
   only built items.** Fixed: the five statements corrected, the section renamed "The items
   of phase 5", and a new "To be built" holds only item 17, the key-list command and what
   waits for a host (decision 2).
5. **[blocking] Printer delivery's guide leaves three built behaviours as undecided**
   (the endings of Stop following, who writes the description, the relay's refusal to
   unpair and the three cases of pairing again). Fixed: each says what is built and that the
   owner may overrule it; the false sentence about Stop following's ending is replaced by the
   two endings the relay reports.
6. **[blocking] The wizard's guide opens by saying none of the printer work has met the real
   front server or relay.** Fixed, in the lead and in "What is to be built, by phase" ("has
   begun" and "so far" gone).
7. **[blocking] The pairing guide says the whole chain has never been tried together.**
   Fixed.
8. **[blocking] The plan's phase 5 section says the wizard's needs are not provided and that
   a design spec will settle the pairing messages** (and telemetry tested against fakes only,
   and "new design" among the risks). Fixed, each.
9. **[blocking] The root README, the plan's short answer and the architecture's lead were not
   updated** (and "depend only on contracts/", the joined suite's servers, three walks with
   the real Orca, the architecture's clearing of the recorded time and its command that
   lists daemons). Fixed, each.
10. **[blocking] contract-gaps.md states an open mismatch that main has closed, and calls
    telemetry unbuilt.** Fixed: the short answer, the lead, and entries 10 and 26; entries 22
    and 33 already said joined, and the short answer now says so.
11. **[minor] What this work changed in the two reviewed guides.** Fixed:
    [changes-to-reviewed-guides.md](../changes-to-reviewed-guides.md), twelve entries for the
    wizard and nine for the front server, checked against `git diff 0df33aa` of each guide.
12. **[minor] Where a first reader cannot follow printer delivery's guide.** Fixed: the four
    headings without "in phase 5" (decision 1); "phase 5 keeps it" gone; the history in the
    flow rewritten as present facts about versions 1.0.0 and 1.1.0 (decision 11); "the
    together run", "the loopback server", "the start gate" and "the stand-in caller" defined
    before or at their first use; "the hosted front server of phase 5" now phase 3's; the
    forty-odd restarts said to be the relay rebuilt on the same records in printer delivery's
    own tests, with the joined suite's real restarts beside them; the key procedure says the
    command does not exist (decision 4). Declined in part: the "Built" markers stay in the body
    (decision 7).
13. **[minor] The front server's guide: lead not updated, and phase 5 still future in its
    by-phase list** (and line 549's "is open"). Fixed, all three, and the two "phase 5
    builds" sentences now say what is built.
14. **[minor] The phase 2 review guide is no longer true of main in three places.** Fixed: a
    paragraph at its top names the commit it was written against, 0df33aa, and the three
    changes, and each place is marked where it stands (decision 6).
15. **[minor] CLAUDE.md's table and the records' index** (the three look targets, the
    delivery row, the records' index, the front environment's gotcha). Fixed: the three
    targets and a delivery note in the table, a gotcha for the front environment,
    [the printer work's index](../README.md), and the phase 2 index pointing to it.
16. **[minor] Broken anchors and bare references in Markdown changed since 0df33aa.** Fixed:
    every broken link and anchor found by the mechanical check (below), and the seven bare
    references the reviewer named but two (decision 12).
17. **[blocking, completeness] Living documents still say built printer work is not built.**
    Fixed: the same places as findings 1 and 3 to 10, and delivery's "What is built and what
    is not" rewritten.
18. **[blocking, completeness] The written walk for the session at the H2S does not exist.**
    Left: another agent is writing that walk at this moment, in its own worktree, by the
    orchestration's division of the work; this batch only corrected what the plan and the
    details file say about the relay the walk needs (decision 5).
19. **[minor, completeness] CLAUDE.md's wizard row omits three make targets, and a dead link
    is still in the decision map.** Fixed, both.

## The mechanical check of links

A throwaway script outside the repository (in the session's scratchpad, not committed)
read every Markdown file changed since 0df33aa (44 files, this batch's three new ones
included), took every inline link outside fenced code, resolved its file, and for a link with
an anchor computed GitHub's slugs of the target's headings (lower case, punctuation but
hyphens and underscores dropped, spaces to hyphens, a repeated heading numbered) and checked
the anchor among them. It also listed every code span naming a `.md` file outside a link.
Before the fixes it found 35 broken links: 26 to the four headings this batch renamed in
printer delivery's guide (then found with a search, 28 places including two links that span
two lines, all followed), the decision map's two named in the finding, and 7 that came of
the script's own error with `<slice>` in a heading, which a second run without that error
cleared. After the fixes it finds one: `[name](new_empty_store)` inside a code span in
[delivery-2](delivery-2-relay-and-calls.md), which is code, not a link. A run over every
Markdown file of the repository found 83 broken links in files not changed since 0df33aa
(old briefs and reviews under `docs/orchestration/`), none to an anchor this batch renamed.

## Decisions made

1. **Four headings of printer delivery's guide renamed.** The finding asked that headings
   lose "in phase 5"; the documents are silent on new names. Chosen: "How a group and a daemon
   are paired", "The rhythms", "The rate limits", "How the daemon's fetch of the sliced file
   is authorised"; every link to the old anchors in the repository followed, records
   included (their text otherwise untouched), and the labels of links in living documents
   changed to match. Reason: a heading names what the section describes, not when it came.
   To overrule: rename again and follow the anchors the same way.
2. **The details file's "To be built".** CLAUDE.md says everything outside "To be built" is
   true of the code; the section held built items. Chosen: the old section renamed "The
   items of phase 5", its intro saying every item but the session is built; "By phase" kept
   there with item 17 marked not built; "Phase 5: the relay inside the front server" renamed
   "The relay inside the front server"; a new "To be built" before "Layout" holding item 17,
   the key-list command and what waits for the hosted front server. The details file's own
   headings with "in phase 5" are kept, since it is the builder's document and records link
   to them. To overrule: move "To be built" or split its third bullet into phase 3's lists.
3. **How a built open item is worded.** The documents ask that each open item say what is
   built; they give no wording. Chosen: at first mention, "the recommendation of an item still
   open to the owner", and in the item itself, "What is built is that recommendation" (or what
   else is built, for printed files, where the first option is built). Reason: one wording
   for one thing. To overrule: change the phrase in each.
4. **The command that lists daemons still on the previous key.** It is built nowhere; the
   documents said it existed. Chosen: stated as not built in printer delivery's guide, its
   details (procedure steps 3 and 4: the previous key is removed after the week, the log's
   `previous_key_used` lines the only sign), the architecture and the front server's guide,
   and listed in the details' "To be built" with no phase. Reason: the completeness reviewer
   lists whether it is wanted, and in which phase, as the owner's. To overrule: give it a
   phase in the front server's details and build it.
5. **A relay the daemon reaches from another computer.** The documents said it needed the
   hosted front server of phase 5. The front server takes `--host` and the daemon `--backend`
   and `--dev`, so a front server started by hand on the printer's network might serve; none
   has tried it. Chosen: every document says the hosted front server (phase 3) or one started
   by hand on the printer's network, untried. The walk for the session, which another batch
   writes, settles which. To overrule: say only the hosted front server.
6. **The phase 2 review guide.** The finding offered a line naming the commit or a list in the
   new guide. Chosen: both a paragraph at the top naming 0df33aa and the three changes, and a
   note at each of the three places, linking to the changes file. Reason: the owner reads
   that guide against `main`. To overrule: drop the in-place notes.
7. **"Built" markers kept in printer delivery's guide.** The reviewer read them as build
   history against the rule for design documents. The task asks that what is built against
   the simulated printer be said to be so. Chosen: keep "Built" and "Built, on both halves",
   drop "meanwhile" and every "in phase 5", "has begun" and "is gone". To overrule: move every
   such marker into "What is built and what is not".
8. **The pairing guide's command left as it stands.** The command as written reaches
   PenguinCAM's address by default; another batch changes the daemon's default address and
   name at this moment and updates its documents for it. Chosen: leave the command and its
   "not yet settled" sentence to that batch. To overrule: write the address into the guide
   once that batch has merged.
9. **Records edited for links only.** The records are history; their links were broken by
   this batch's renames and by bare references the reviewer named. Chosen: change only the
   anchors and turn the named code spans into links, nothing else of their text. To
   overrule: none needed.
10. **The changes file names its sources plainly.** Two entries (the already-paired
    sentence's place, a returning page's delay) have no deciding record, as the reviewer
    found; the file says so rather than naming a record. Decision numbers are those of each
    record's "Decisions made", each checked there; three the completeness reviewer's list gave
    were corrected (wizard-p1 11 for the GitHub link, join-1 16 alone for the stop's bound,
    front-p3 11 for the guard).
11. **Versions in place of history.** "A daemon of an earlier version" and "the daemon made
    for the previous version" became "version 1.0.0", and "a daemon of phase 5" became
    "version 1.1.0" (the daemon's `__init__.py`). Reason: a version is a present fact a first
    reader can check. To overrule: none needed.
12. **Two bare references and the decision map's code spans left.** The reviewer named seven
    bare references; five are links now. Left: delivery-1's
    `README-details.md#first-the-tests-on-a-fake-clock`, which quotes an anchor in a sentence
    about it, and the plan's and CLAUDE.md's `README.md`, which name a kind of file, not one
    file. The decision map's 579 code spans naming documents in its table are its own style
    from before this work and were not among the findings. To overrule: make each a link.

## Targets missed

- The mechanical check is an approximation of GitHub's anchors: it does not read links that
  span two lines (a search for each renamed anchor covered those) and takes a link inside a
  code span for a link (one false finding). Not checked: reference-style links.
- 83 broken links remain in Markdown files not changed since 0df33aa (old briefs and reviews
  under `docs/orchestration/`), outside this batch's task.
- The front server's details file, the wizard's details file and the two seams were searched
  for stale built and unbuilt statements by phrase, not read whole (each over 1,500 lines but
  the seams); their openings were read and agree with the guides.

## Not done

- **The written walk for the session at the H2S** (finding 18): another batch writes it at
  this moment.
- **The pairing guide's command and the daemon's default address** (finding 2, its first
  half): another batch changes the default and owns its description.
- **The owner's review guide for the printer work**: a later batch writes it, by the task.

## For the owner to look at

- [Printer delivery's guide](../../../../delivery/README.md), never read by the owner: its lead,
  "What is built and what is not" and the open items, which now say what is built.
- [What the printer work changed in the two reviewed guides](../changes-to-reviewed-guides.md).
- [The printer work's index](../README.md) of records and seams.
- [The top of the phase 2 review guide](../../../phase-2-review-guide.md), which now names the
  commit it describes.
