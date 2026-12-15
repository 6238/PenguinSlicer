# Second review of "Before other groups use PenguinSlicer: what is left"

Reviewed Tue 2026-12-15, Pacific time, by the four lenses, as the project's owner (manager,
tech lead and product manager at once) who knows
[the plan](../../plans/penguin-slicer-plan.md) and reads
[the document](../../plans/2026-12-15-before-other-groups.md) to decide what is specified
next. The document was read once, top to bottom. Its counts, its terms and its backlog
entry names were then compared with the plan's sections "Terms" and "Known future work".
The briefs were not read again; the figures
[the first review](before-other-groups-review.md) compared with them are unchanged. Below,
`doc` stands for `docs/plans/2026-12-15-before-other-groups.md`.

The findings of the first review are answered in the document as it stands, and none is
repeated here.

## Lens 1: the set agrees with itself

Checked: the counts (four features, five designs, five specs, five choices, five briefs)
between the short answer, the sections and "The specs proposed"; every backlog entry name
in a link against the plan's "Known future work" (all 27 exist under the name quoted);
the figures stated twice (2,500 and 257, 0.6 mm High Flow, 90 days, 2,600 and 6,000 MB,
the dates of the first look for errors); the terms "group", "administrator", "the people
who run the service", "printer connector", "profile catalog". Findings:

- doc:375 — "each item with a backlog entry linked where it is raised above, and these, which have none:" — the first item of the list that follows, "The Onshape app made public", carries a link to its backlog entry "Making the Onshape app public", so the list is not what its lead says, and the owner cannot tell which of the sixteen items still need a backlog entry written — move that item out of the list (or say "these, of which only the first has one"), and say in the lead whether the items with no entry are to be added to the plan's "Known future work", which the repository's rule of one backlog asks.
- doc:33 — "every call counts against a yearly allowance of 2,500" — line 221 lists "which calls count against the allowance" as a test still owed, and the plan's entry "Which calls Onshape counts against the yearly allowance" says three kinds of call are believed not counted, so "every call" states as fact what the document elsewhere says is not known — write "calls to Onshape count against a yearly allowance of 2,500".
- doc:368 — "and what a user without advanced settings sees" — the recommendation of choice 5 (line 354) "leaves advanced settings turned off for some users unbuilt", so the spec as listed holds a part that the recommended choice removes; read alone, the list makes the spec look larger than the document recommends — write "and, if the owner's choice 5 gives a group users who are not administrators, what a user without advanced settings sees".
- doc:23 — "a printer reporting any other nozzle is refused every send" (and line 145) — the plan's entry "Nozzle options" gives the rule as "a send is refused for a nozzle the plate was not sliced for", and every plate is sliced for the 0.6 mm High Flow nozzle today; as written, the refusal reads as a fixed rule of printer delivery that the wider profile catalog would have to change, when it follows the slice — at line 145 state the rule ("a send is refused when the printer's nozzle is not the one the plate was sliced for, and every plate is sliced for the 0.6 mm High Flow") so that the owner sees slicing for another nozzle is the whole change.
- doc:362 — "is in no order" beside line 368 "The wider profile catalog and a profile saved from advanced settings rest on it" — not a contradiction, but the dependency is all the order the owner is given and it is stated only inside the second bullet; the first spec's pull request is also given a task at lines 245 and 403 without saying which spec is first — no change needed to the list; at lines 245 and 403 write "with the pull request of whichever spec is written first".

## Lens 2: nothing is assumed beyond the declared prerequisites

Checked: each term at its first use against the page and the plan's "Terms" and backlog.
"A printer connector that only pairs", "DSN" and the picture commands are now said on the
page. Findings:

- doc:322 — "High Flow nozzles slice at standard speeds for five process profiles, as today" — this is the first and only mention on the page that slicing for the High Flow nozzle uses the standard nozzle's speeds today; it is the fact that gives choice 4 its weight, it sits in a table cell, and "Today" (line 316) does not carry it; the plan holds it only inside the backlog entry "Profiles for the real printer" — add it to "Today" in one sentence ("five of the sixteen process profiles have faster speeds for the High Flow nozzle, which Orca 2.4.2 does not use") with a link to that entry.
- doc:309 — "the cooling experiment on PETG (backlog)" — the entry is not named or linked, unlike every other backlog reference on the page — write it as a link to [Cooling for stronger PETG layers](../../plans/penguin-slicer-plan.md#known-future-work).
- doc:281 — "Its readings are tables, each row marked believed" — "Its" follows a sentence about a user of an unsupported printer, so the readings read as that printer's or that user's; they are printer delivery's readings of the printer's messages — write "Printer delivery's readings of a printer's messages are tables".
- doc:137 — "A user removed from an Onshape company keeps the group until the app is public" — the sentence after it says the service reads a user's companies and classrooms at sign-in, which means the user loses the group at the next sign-in, not when the app is made public; the bold lead and its explanation disagree, and how long a sign-in lasts is not given — write "keeps the group until that user next signs in" and give how long a sign-in lasts, or say why a new sign-in does not remove the group.

## Lens 3: the facts that matter, in prose

Checked: each section for a conclusion and its facts; each of the five choices for what it
is, today, options, recommendation and what is not known; each item of "What the records
leave open" and "Testing still owed" for where it lands in "The specs proposed". Findings:

- doc:29 — "Other printer models are the largest unknown." — the short answer calls this the largest unknown, and "The specs proposed" places it nowhere by name: spec 3 takes only "Send for a model not yet seen", and the work that would make a send to another model possible (reports merged, the tables for each model, signed commands) falls under the catch-all "each item with a backlog entry linked where it is raised above"; the owner deciding what is specified next cannot see that the largest unknown is in no spec, on purpose — say so in one sentence under spec 3 or in the list outside the specs ("Sending to other models stays the backlog entry 'Other Bambu Lab models' and waits for a calibration run at a group that owns one").
- doc:265 — "Both, built as the second with a shipped list of entries the service offers" — the table's row "Both" costs "Both of the above", which includes a new kind of person and a page, while the recommendation is a cheaper fourth form (a file in the repository, no new role, no page) that has no row; the owner comparing the rows sees the recommended course priced as the dearest — add the recommended form as its own row with its cost (a file changed by pull request) and what a user sees.
- doc:296 — "### 3. What a saved profile holds" — this choice has no "Today" paragraph, unlike the other four; what the code does today is in lines 109 to 114 only — add a "Today" of one or two sentences (advanced settings hold 334 process settings and no filament setting; an own filament profile is a file in the repository shipped with a release) or a link to that section.
- doc:278 — "The pair command warns, without refusing, when it learns from the printer's announcement that the model is another" — "Today" still does not say what a send to another model does now; the next sentence says what a user "would see" (refused or reported wrongly), which leaves open whether anything stops the send — say plainly "nothing refuses a send for the model".

## Lens 4: each thing explained once

The document is a single main document with the plan as its prerequisite and no document
map; the plan's "Known future work" was taken as the owner of every backlog entry.

- doc:399 — "The two faults never closed", "The measurements never made" (line 400), "The two broken picture commands" (line 402), "The documents that disagree with what happened" (line 403) — each of these restates in the list outside the specs what lines 229 to 245 already say in full (the measurements' four items word for word); the owner reads each twice with nothing added — in the list keep the name and what is proposed ("each reproduced and fixed"), and link to the section that describes it.

Otherwise Lens 4: pass. No passage restates a backlog entry at more than a gist, and the
five choices are each stated once, with links from the sections that depend on them.
