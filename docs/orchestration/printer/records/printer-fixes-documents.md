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
   lists daemons). Fixed, each; the architecture's clearing of the recorded time was fixed
   at first only in its section on restarts and its section on secrets, leaving the terms
   table and the table of state saying undecided, and its row of a print after a restart
   saying a print card keeps its last figures. The second review found them (its blocking
   finding 1), and they are fixed now.
10. **[blocking] contract-gaps.md states an open mismatch that main has closed, and calls
    telemetry unbuilt.** Fixed: the short answer, the lead, and entries 10 and 26; entries 22
    and 33 already said joined, and the short answer now says so.
11. **[minor] What this work changed in the two reviewed guides.** Fixed:
    [changes-to-reviewed-guides.md](../changes-to-reviewed-guides.md), fourteen entries for
    the wizard and ten for the front server (three added after the second review), checked
    against `git diff 0df33aa` of each guide.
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
    is not" rewritten. Not whole at first: the wizard's guide still called the limit on wrong
    codes unset and four of printer delivery's built items undecided, and the front server's
    guide left two built items as only open; the second review found them (its blocking
    finding 2), and they are fixed now.
18. **[blocking, completeness] The written walk for the session at the H2S does not exist.**
    Left: another agent is writing that walk at this moment, in its own worktree, by the
    orchestration's division of the work; this batch only corrected what the plan and the
    details file say about the relay the walk needs (decision 5).
19. **[minor, completeness] CLAUDE.md's wizard row omits three make targets, and a dead link
    is still in the decision map.** Fixed, both.

## The second review's findings, each with what was done

Pull request #75 was reviewed by someone who did not write it; three blocking findings and
four minor. Each was checked against the code on `main` (bfac62a) before anything changed.
The changes are to documents only, so there was no failing test to write first; each was
checked by the search the finding named, run again after the fix.

1. **[blocking] The architecture contradicts itself about the recorded time of silence and
   the key note.** Fixed. The terms table now says the record notes which key signed the
   token the daemon is known to use, moved to the current key once the daemon has used a
   token signed with it (the relay's `key_used`), and that the time is cleared at the next
   sync, built so as the recommendation of an item still open; the table of state says the
   same, with the retry at each following sync. The restart row of a running print now says
   that a card that has shown Heating or Printing stays at that stage with no figure until the
   printer's own word comes back, never going back to Starting (printer-join-2 decision 22,
   the wizard's guide under "After Send", which it now links). `grep -n 'undecided\|last
   issued' docs/architecture.md` finds only the slice service's lines at a deploy, which is
   undecided.
2. **[blocking] The wizard's guide calls built behaviours undecided or unset.** Fixed: the
   limit on wrong codes is built at ten a minute (`wrong_codes_per_minute = 10` in the relay's
   `contract.py`) in the table of pairing answers and in its open item, which quotes the
   relay's sentence; the four open items of printer delivery's guide (the repeated send,
   unpairing while a print is followed, pairing again, an old daemon) each say what is built,
   checked in the relay's `errors.py` and `service.py` and the wizard's `printer-model.js`;
   the sentence after Stop following now says the line the printer details carry
   (`STOPPED_FOLLOWING`, `GAVE_UP`) and that it is the built recommendation; the requirement
   that every request can be sent twice says what a repeated send is answered with. In the
   front server's guide, the repeated send and the one-line description of a plate (written
   at submission, `description.describe_bytes` in `slices.py`) now say what is built. Two
   more of the same kind were found and fixed: the wizard's "recorded in phase 5" of what a
   printer reports (now the session at the H2S), and its fifth progress stream, which the
   front server refuses as built.
3. **[blocking] The record misstates what it fixed.** Fixed: findings 9 and 17 above now say
   what was left at first and that the second review's fixes completed them, and
   "Targets missed" names how far the search reached.
4. **[minor] changes-to-reviewed-guides.md leaves out three changes.** Fixed: wizard entries
   13 (the "has not finished pairing" line, which came with the printer-0 batch's contract in
   commit 1d7bafa and whose wording no record decides) and 14 (the full stop after "Pair a
   printer", wizard-p2 decision 29), and front server entry 10 (a relay that fails to start
   stops the front server's start, front-p3 decision 9), each checked in `git diff 0df33aa`
   of its guide.
5. **[minor] "A version 1.0.0 daemon never asks" is not exact.** Fixed: the guide now says
   "a daemon that never asks, as the first daemons built did (none is installed)", in the
   three places it named version 1.0.0 for the held wait or the fields added since. The
   refusal of an old daemon keeps "version 1.0.0", since the refusal and version 1.1.0 came
   together in delivery-5.
6. **[minor] Two stale phrases in the details files.** Fixed: printer delivery's details now
   say what is built until each measurement is made; the front server's details say which
   tests run against the stand-in and which against the real relay.
7. **[minor] The guide never says when an address is typed.** Fixed, from the daemon's
   `__main__.py`: the pair command learns the model only from the printer's announcement,
   and an address is typed when no printer was heard, when the printer is not on the list,
   and always with the simulated printer. The finding's "only with printer ports given" is
   narrower than the code, which also asks for a typed address when nothing is heard.

The fast suites after the second review's fixes, each run twice in random order on two
workers: the front server's 1,827 passed, printer delivery's 1,754, the wizard's 1,248 page
tests and 320 tool tests. `origin/main` had not moved from bfac62a, so the merge before the
push changed nothing.

## The third review's findings, each with what was done

One blocking finding and two minor. Each was checked against the code on `main` before
anything changed; the changes are to documents only, so there was no failing test to write
first, and each was checked by the search the finding named, run again after the fix.

1. **[blocking] The Layout step's line of figures is to name the paired printer in phase 5;
   it is not built, and no document says so.** Real: `wizard/src/layout.js` gives the plate's
   `name` as `state.configuration?.printer ?? p.name`, and nothing in `wizard/src` hands the
   printer's status to the Layout step. Fixed by listing it as the one phase 5 item of the
   wizard not built (decision 15): in the wizard's guide, the Layout step's figures line, the
   lead, "What is to be built, by phase" (a last bullet, "every item but one", and the phase 5
   row of its table); in the details, the figures line's paragraph (no longer *proposed*), the
   Layout step's built text, the opening paragraph and a new item 10 of "Phase 5, the real
   printer" with its test; CLAUDE.md's wizard row; the plan's state of the wizard and its
   phase 5 components; and the Layout row of the phase 2 review guide's departures from the
   mockup. Found by the same search: the details' advanced mode said "PenguinSlicer" stood
   alone in its name line "until phase 5 brings the printer-status icon"; it now says the icon
   is at its right, as `panel/printer-icon.js` places it. `grep -rn 'until phase 5'` over the
   wizard's two documents now finds nothing.
2. **[minor] The wizard's table of what tests cannot prove says "The real printer, in phase
   5".** Fixed: "The session at the H2S".
3. **[minor] The row "Still open:" of the screens after a print is no longer followed does
   not say that its recommendation is built.** Fixed: "Still open to the owner, with its
   recommendation built:", which is what its item says ("What is built is the first, on both
   sides").

After the third review's fixes the wizard's fast suite (the only one whose tests read these
documents) passed twice in random order, its 320 tool tests and its page tests each time; the
link check below, run again, found no broken link or anchor in the 46 Markdown files changed
since 0df33aa; `origin/main` had not moved, so the merge changed nothing.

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
After the second review's fixes a second script, written afresh in the same way (code spans
removed before links are read, links joined across lines), read the 46 Markdown files changed
since 0df33aa and found no broken link or anchor.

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
13. **"The first daemons built" for a daemon without the held wait.** The second review found
    "version 1.0.0" inexact for the held wait, which came in delivery-4 while the version
    moved to 1.1.0 only in delivery-5; the documents give no name for the daemons built
    before delivery-4. Chosen: "the first daemons built", with "none is installed" at the
    first use, since no version number names them. To overrule: give such a daemon a version
    of its own in the daemon's history.
14. **A built open item of another guide, in the wizard's and front server's guides.** The
    documents say what the owning guide decides; they are silent on how a guide that only
    points to it says what is built. Chosen: the built behaviour stated in the present,
    followed by "that is printer delivery's recommendation, and what is built" and the link,
    so the item stays visibly open to the owner. To overrule: drop the items from the
    pointing guides' lists of what is open.
15. **The paired printer's name on the Layout step: documented as not built, not built
    here.** The reviewer offered either saying it is unbuilt everywhere or listing it as a
    remaining item; the documents give the design (the name the printer reports) and are silent
    on the case with no printer paired, which the details had *proposed* as the profile's name.
    Chosen: the design kept, the case with no printer settled as the profile's name (as built
    today), and the naming of the paired printer listed as item 10 of the details' phase 5 list,
    not built, with its test. Not built in this batch because this batch changes documents only
    and another agent is changing the wizard's code at this moment; building it there would
    collide. To overrule: build item 10 (the Layout step reads the printer's status for the
    paired printer's `name`), then mark it built in the same places.

## Targets missed

- The mechanical check is an approximation of GitHub's anchors: it does not read links that
  span two lines (a search for each renamed anchor covered those) and takes a link inside a
  code span for a link (one false finding). Not checked: reference-style links.
- 83 broken links remain in Markdown files not changed since 0df33aa (old briefs and reviews
  under `docs/orchestration/`), outside this batch's task.
- The front server's details file, the wizard's details file and the two seams were searched
  for stale built and unbuilt statements by phrase, not read whole (each over 1,500 lines but
  the seams); their openings were read and agree with the guides.
- The architecture (about 860 lines) and the wizard's, front server's and printer delivery's
  guides (each over 1,500 lines) were not read whole either: the first pass fixed the places
  the first review named and missed others of the same kind in the architecture and the
  wizard's guide (the second review's blocking findings 1 and 2). After the second review
  they were searched for "undecided", "not decided", "to be decided", "proposed", "not set",
  "is open", "so far" and "phase 5" beside a future verb, and every hit about the printer
  read against the code. What remains under those words is either an item still open to the
  owner whose text says what is built, or not about the printer. A sentence that calls built
  work unbuilt in other words would not have been found. The searches missed the reverse case
  too, a design sentence "from phase 5" whose behaviour is unbuilt while the documents called
  phase 5 built; the third review found one (the Layout step's figures line), and after it
  every "until phase 5" and "from phase 5" in the wizard's two documents was read against the
  code. Those in the other components' documents were not.
- The wizard's design asks that the Layout step's line of figures name the paired printer;
  as built it names the printer profile ("Bambu Lab H2S 0.6 nozzle: plate 340 × 320 mm, …")
  with a printer paired or not (decision 15).

## Not done

- **The written walk for the session at the H2S** (finding 18): another batch writes it at
  this moment.
- **The pairing guide's command and the daemon's default address** (finding 2, its first
  half): another batch changes the default and owns its description.
- **The owner's review guide for the printer work**: a later batch writes it, by the task.
- **The paired printer's name on the Layout step** (the third review's finding 1): a change
  to the wizard's code, which another agent is changing at this moment; documented as the
  wizard's item 10 of phase 5, not built (decision 15).

## For the owner to look at

- [Printer delivery's guide](../../../../delivery/README.md), never read by the owner: its lead,
  "What is built and what is not" and the open items, which now say what is built.
- [What the printer work changed in the two reviewed guides](../changes-to-reviewed-guides.md).
- [The printer work's index](../README.md) of records and seams.
- [The top of the phase 2 review guide](../../../phase-2-review-guide.md), which now names the
  commit it describes.
