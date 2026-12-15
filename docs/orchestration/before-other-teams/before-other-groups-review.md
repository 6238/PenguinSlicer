# Review of "Before other groups use PenguinSlicer: what is left"

Reviewed Tue 2026-12-15, Pacific time, by the four lenses, as the project's owner (manager,
tech lead and product manager at once) who knows
[the plan](../../plans/penguin-slicer-plan.md) and reads
[the document](../../plans/2026-12-15-before-other-groups.md) to decide what is specified
next. The document was read once, top to bottom. Its figures and backlog entry names were
then compared with the plan's sections "Terms" and "Known future work", with
[the ledger of looks](../../error-looks.md) and, by search, with the five briefs. Below,
`doc` stands for `docs/plans/2026-12-15-before-other-groups.md`.

## Lens 1: the set agrees with itself

Checked: every figure that appears twice in the document or also in the plan, the ledger or
the briefs (2,500 and 257; 137, 16, 27, 48, 198 and 1,997; 334; 366 kB; 2,600 and 6,000 MB;
fifty; 90 days; 103, 99 and 4; five of sixteen process profiles); the quoted backlog entry
names; the counts "four features", "three designs", "four choices", "five briefs"; the
dates. The figures and the entry names agree. Findings:

- doc:18 — "A second group can sign in today" — line 31 says "Whether a person outside the owner's Onshape account can use the Onshape app has never been seen" and line 115 that no record shows a second person's account approving it, so the lead claim of the short answer is believed, not seen, and the two bullets read as a contradiction — write the first bullet as what the code allows ("Nothing in the code stops a second group signing in, and no second person's account has been seen to do it") or say in it which part has been seen.
- doc:23 — "The four features asked for are three designs." — "The specs proposed" (line 299) says "One spec for each design" and lists five, of which "Editing a group's configuration, and who may" is a fourth design for the four features and "Errors to Sentry" a fifth — give one count: say in the short answer that the features need four specs (three designs and the edit screens they rest on) and that Sentry is a fifth, or change line 299.
- doc:177 — "103 errors in 5 groups" — "group" is the plan's term for the users who share a configuration and is used so everywhere else in the document, while here it is the ledger's word for a grouping of like errors (the ledger says "met by 2 users"), so the line reads as five groups of users having met errors — write "103 errors of 5 kinds, met by 2 users".
- doc:26 — "a decision on who may use them" — the short answer names this decision as missing and spec 2 is titled "and who may", yet "The owner's choices" says four choices are needed "before a spec can be written" and none of the four is who may edit a group's configuration (choice 1 is who enables catalog entries) — either add it as a fifth choice with its backing, or say that it is settled inside spec 2 and is not the owner's to make beforehand.
- doc:89 — "2.5 is also where Orca keeps standard and High Flow speeds apart" — the plan's entry "Profiles for the real printer" says this comes from Orca's release notes and "is not verified, since nobody has sliced with Orca 2.5 here"; line 291 repeats it as a consequence of taking 2.5.x — mark it believed in both places ("by Orca's release notes, not verified by slicing").
- doc:38 — "the PenguinSlicer team" — the same people are "the people who run the service" at lines 230, 234 and 240, and the document never says the two are one — keep "the people who run the service" throughout, and at line 169 quote the product's sentence so that "team" is seen to be its wording.
- doc:7 — "It gives no order of work" — "The specs proposed" is a numbered list, 1 to 5, and line 304 says "The two specs below rest on it" when three specs are below it, so the list reads as an order and the dependency is ambiguous — make the list unnumbered, or say that the numbers are labels, and name the two specs ("the wider profile catalog and a profile saved from advanced settings rest on it").
- doc:98 — "kept in the browser for 12 hours" — the slicing brief says a stored plate is dropped 12 hours after its last use, which is a different span from 12 hours — write "until 12 hours after the plate was last used".

## Lens 2: nothing is assumed beyond the declared prerequisites

Checked: each term at its first use against the plan's "Terms", the architecture's terms the
plan points to, and the plan's backlog. Group, configuration, profile catalog, relay,
delivery job, paired-printer record, held wait, table of settings, advanced settings,
printer-status icon, AMS, calibration run and memory ceiling are all given there. Findings:

- doc:45 — "a printer connector that only pairs" — the feature is named in the short answer, in this heading and in spec 1, and is never said in a sentence: the reader must infer from "typed at its own computer by its `pair` command" and "the start of setup on the web" that it means a printer connector whose only step at its computer is pairing, every printer's address, serial number and access code then being entered on the page — add that sentence at line 47.
- doc:183 — "the DSN a plain setting" — DSN is never defined here or in the plan's "Terms" — add a clause ("the DSN, the address errors are sent to, which is no secret").
- doc:207 — "two of the wizard's picture targets stop before their last picture" — "picture target" is a builder's label (the commands that draw the wizard's screens beside the mockup's) — say what a user of the documents loses: "two of the commands that draw the wizard's screens beside the mockup's fail before they finish, so those screens have no current pictures".
- doc:124 — "A user removed from an Onshape company keeps the group until the app is public." — nothing says why publishing the app changes this, or for how long the user keeps the group today — add the one fact (what the service reads about a user's companies now, and what it could read once public).

## Lens 3: the facts that matter, in prose

Checked: each section for a conclusion and the facts under it, each figure for what it
measures, and each item of "What the records leave open" and "Testing still owed" for where
it lands in "The owner's choices" or "The specs proposed". Findings:

- doc:311 — "Outside the specs, as work of their own:" — the list names six things, and the document raises others that reach no spec, no choice, no item of this list and no named backlog entry: the terms never examined (line 154), the log's 90 days of names with no removal of one user's lines (line 150), every user being an administrator beyond what spec 2 takes "as far as the other specs need" (line 121), capacity (lines 159 to 164), the two faults never closed (line 202), the measurements never made (line 205) and Chrome only (line 125); the owner cannot tell whether each was left out on purpose — add one sentence saying where these stand (a named backlog entry each, or "recorded here, with nothing proposed"), and add the missing backlog entries.
- doc:34 — "Much that is built has never met the real printer or real Onshape:" — every example after the colon is of the printer, none of Onshape — add the Onshape cases from line 196 (a second person's account, very complicated assemblies), or drop "or real Onshape" and leave it to the bullet above.
- doc:82 — "366 kB today for 16 process profiles" — the figure is the size of the part of the table of settings that holds each process profile's values, which the sentence does not say, and no figure says what it grows to — say what it measures and the size it would reach (198 process profiles at the same rate is about 4.5 MB), or say that the growth is not measured.
- doc:284 — "### 4. The catalog on Orca 2.4.2, or Orca 2.5.x first" — this choice has no "What it is" and no "Not known", unlike the other three, and its recommendation is a third course that is not in its table (examine the packed file, then choose) — add the examination as a row with its cost, and state what is not known (the packed file's format, and whether 2.5 prints at High Flow speeds).
- doc:251 — "Printer delivery pairs with any model and warns for one that is not the H2S" — the short answer says "printer delivery reads the H2S only" and option 1 adds "a rule that Send is off for a model not yet seen", but the page never says what a send to another model does today (allowed after the warning, if its nozzle is the 0.6 mm High Flow) — add that sentence under "Today", since it is what each option changes.

## Lens 4: each thing explained once

The document is a single main document with the plan as its prerequisite; there is no
document map naming an owner for each mechanism, table and list, so it was judged with the
plan's "Known future work" as the owner of every backlog entry. No passage restates a
backlog entry at more than a gist, and the Sentry patterns at lines 182 to 185 repeat the
plan's entry "Errors to Sentry" in one sentence. Findings:

- doc:47 — "the plan already holds three backlog entries for it" — backlog entries are cited by quoted name only, here and at lines 87, 123, 160 and 187, with no link, and several gists name no entry at all: lines 134 to 137 ("Other Bambu Lab models"), 138 to 140 ("The guide page for the printer connector, tried on each system"), 141 to 142 ("The build plate a slice is for", "Whether the plate is clear when a print starts", "A group's own label for a filament source"), 88 ("Taking Orca 2.5.x") and the whole section at line 95, whose own entry is "Profiles made and edited from advanced settings, and advanced settings turned off for some users" — link each to [Known future work](../../plans/penguin-slicer-plan.md#known-future-work) and name the entry, as the repository's rule for the one backlog asks.
- doc:173 — "Over the seven days before it, 103 errors in 5 groups, none a fault of the service: 99 came from..." — the look's counts are restated beside a link to their owner, the ledger; only "none a fault of the service" and "the week says nothing yet about capacity" bear on this document — keep those two statements and the link, and drop the breakdown.
