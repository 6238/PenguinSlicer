# Feedback round 2: the second check

Written Tue 2026-12-15 21:24 PT (the container's clock). The second and last adversarial
check of the documents as they read after
[the fixes](../feedback-round-2-fixes.md) to
[the protocol review](feedback-round-2-protocol-review.md) and
[the whole-set review](feedback-round-2-whole-set-review.md). Nothing but this file was
changed.

Short names, each for one file:

- **S**: [several printers, the design](../../../specs/2026-12-15-several-printers-design.md)
- **S-d**: [several printers, the details](../../../specs/2026-12-15-several-printers-design-details.md)
- **top**: [the plan for before other Onshape groups](../../../plans/2026-12-15-before-other-groups.md)
- **the contract**: `contracts/connector-relay.md`, as built

Code and contract read where a claim rests on them: the contract's table of answers every
route with a token may give (lines 74 to 81: `429`, then `401 repair`, then `503`, then
`403 unpaired`), and `delivery/relay/penguin_delivery_relay/service.py`
(`read_token_and_key` at 3680, `paired_connector` at 3788, `_may_offer` at 3808).

Severity: **must-fix** (a user is told something false, a credential is lost or outlives its
removal unstated, a record never settles, or two documents contradict each other on what
gets built), **should-fix** (a gap a builder would fill by guessing, or a missing ordering),
**note**.

Counts: 6 must-fix (1 to 6), 8 should-fix (7 to 14), 5 notes (15 to 19).

## The protocol review's findings, as the documents now read

| Finding | Verdict | Why |
|---|---|---|
| F1, a lost `202` makes two additions | Closed | The page makes the addition id, the printer id is made from it (S-d rule 1, line 309 to 325). What a repeat is checked against is not said: finding 8 |
| F2, `forget` during the check | Closed by a rule that opens a new hole | Closed for a check that is running and for `forget`. Open for an addition collected and waiting behind another check, and for a check in progress when the printer connector is cleared by a `403` or by `pair`: finding 6 |
| F3, a removed printer connector keeps the access codes | Closed by a rule that opens a new hole | The 90 days are gone, `pair` clears, a `removed` record never blocks a pairing. The rule "any `403` to the current token clears every printer" can wipe a healthy printer connector (finding 1); the `401` path is not covered, so the removed computer can still keep the values unstated (finding 2); a pairing under an id whose record is still `paired` is not specified (finding 3) |
| F4, a removed printer connector's printers stay `removing` | Closed by a rule that opens a new hole | Straight to `ended` (rule 9). The several writes are not one write, and no repeat or tick finishes them after a restart: finding 4 |
| F5, expiry and completion both decided | Closed | `asked_at` in the record, both transitions conditional on one marker (rules 4, 5), the ordering listed. S and S-d disagree on when the 10 minutes start: finding 7 |
| F6, the sender of a job that never started | Closed | Three endings, by the job's record at the removal's write (S line 242 to 246, S-d line 234) |
| F7, a start after the gate said yes | Closed | S line 296 to 298 states what holds; rule 6 and the row at S-d line 435. One ordering is missing: finding 12 |
| F8, the two-relay cases | Closed | Every deciding check reads the store (S-d line 298 to 307); the rows at lines 432, 435 and 438 list each case |
| F9, "an addition always completes" | Closed | S line 287 to 290 |
| F10, a late repeat removes a later pairing | Closed | The removal names `paired.at` (rule 9, the contract row at S-d line 637). What the stale tab then shows: finding 16 |
| F11, several writers of the settings file | Closed | One writer (rule 10), for one process; `pair` run beside a running `run` is a second process: finding 18 |

The protocol review's must-fix findings were F1 to F7 only; all are in the table.

## New findings

### Must-fix

**1. A bare `403` to its current token makes a healthy printer connector delete every access
code, and the documents name three ways it happens.** S-d rule 8, line 381 to 385 ("or is no
longer paired (bare)"), S-d line 618 to 619 and line 793; against S line 302 to 304 ("forgets
a printer only when told that it, or the printer connector itself, was removed, or when it
starts a new pairing"). A bare `403` is answered whenever the token verifies and no record
names its pairing (the contract, line 81). That is the case (a) after a state bucket restored
from an older copy, the very case rule 11 (S-d line 409 to 413) keeps orphans for, "since a
restored state bucket must not make printer connectors drop real printers" (the fixes, line
230 to 231): rule 8 drops all of them there; (b) at this release's deploy, when a printer
connector paired through the new front server is answered by the previous front server
during the overlap, which reads only the paired-printer record; (c) whenever a connector
record is lost or written wrong. The Onshape group still has those printers, and S line 363
says the settings file is the only copy. *Fix:* only `403` with `removed: true` (a record
that says this pairing was removed) clears the printers; a bare `403` to the current token
drops the token, keeps the printers and shows a pairing code, and the printers are cleared
or kept when the new pairing is made (finding 2). S line 302 to 304 and the row at S-d line
793 then agree with rule 8. Ordering to add: a bare `403` to the current token (no printer
forgotten).

**2. The `401` answer is not in the protocol, so "a new pairing always begins with an empty
list" and "whenever it next runs, however late, it is told it was removed" are both false on
that path.** S line 257 to 261; S-d rule 8 and line 444 to 446. As built, a token that
verifies under neither of the relay's two keys is answered `401 {"error": "repair"}` before
the record is read (the contract, line 74 to 81), and the printer connector forgets the
token and shows a new pairing code. Rule 8 names no `401`, so its printers stay. Two
results: a printer connector removed while away, whose token is two key changes old when it
returns (S promises "however late", and the record has no time limit), is never told, and
pairs into any Onshape group still holding the removed printers' access codes; and any
printer connector that meets a `401` pairs again with its printers, into the same Onshape
group or another. *Fix:* state the `401` in rule 8, and make the clearing a property of the
new pairing, not of the refusal: when a printer connector collects the token of a new
pairing, by any path, it forgets every printer except those the relay's records hold `added`
for that connector in that Onshape group, named once in the answer that gives the token.
S line 259 to 261 states the cases left: a computer that never runs the printer connector
again, or never pairs again. Orderings to add: removed while offline, then `401` at its
return, then paired into the same Onshape group and into another; a `401` to a printer
connector that was never removed, then paired again into its Onshape group (its printers
kept, each still `added`).

**3. A new pairing under a printer connector id whose record is still `paired` is not
specified, and it leaves printers on the page that the printer connector no longer holds.**
S-d rule 9, line 402 to 404, covers only a record `removed`; `delivery.already_paired` is
retired (line 246). `pair` run at a healthy computer forgets every printer first (rule 8),
and the orphan's own screen line tells a person to "Run pair to start again" (line 411 to
412); a `401` leads there too. The relay still holds the printers `added` under that
printer connector. Either the offer is refused, and the computer is stuck until someone
removes it on the page, or it is accepted, and the printers stay on the page for good, Not
connected, in the records and not in the settings file. That breaks the ending every test
asserts (line 419 to 421) and S line 261. *Fix:* pairing an id whose record in that Onshape
group is `paired` first ends that pairing as rule 9 does (its printers' records `ended`
unless the answer of finding 2 keeps them, their jobs ended, one History entry), then writes
the new pairing; a record in another Onshape group is left, and shows Offline until removed.
Ordering to add: `pair` run at a paired, online printer connector with two printers, paired
again into the same Onshape group and into another.

**4. A removal is several writes, and after a restart between them nothing finishes it.**
S-d rule 9, line 393 to 396, writes the connector record `removed`, then each printer
record `ended`, then ends the jobs; rule 6, line 353 to 356, writes the printer record, then
ends its jobs. A front server stopped after the first write: the repeat of a connector's
removal names a pairing that is no longer the current one and "changes nothing" (line 391
to 392), and the repeat of a printer's removal finds the record `removing` and "changes
nothing" (line 355 to 356). The connector's printers then stay `added`: listed on the page
under a printer connector that is gone, taking sends that nothing collects; its `removing`
printers never settle (the printer connector never syncs again); the live jobs never read
`delivery.printer_removed`. S line 291 to 293 promises "always completes, and its record
always settles". The table lists this ordering only for the History entry (line 436).
*Fix:* a repeat and every tick finish what a record's state requires: each printer record
naming a connector record `removed` with that pairing is written `ended`, and each live job
on a printer whose record is not `added` is ended. Orderings to add: a front server stopped
between the connector record's write and its printers' records, and between a removal's
write and its jobs' endings, each with and without a repeat.

**5. A rename can be refused with "Sam Rivera renamed Garage H2S a moment ago." when nobody
renamed it.** S line 275 to 276; S-d line 231 and line 286 to 288: `revision` grows "at each
write", and a rename whose `based_on` is not the record's is `delivery.record_changed`. The
printer record is now written for `asked_at`, `history_written`, `model`, `nozzle`,
`last_ending`, `print_stop` and the times of loss (line 481 to 488). The relay's own
`history_written` mark after a user's rename moves the revision the page just received, so
that user's next rename (a typing mistake put right) is refused with that sentence; so is a
rename as a print ends. No field holds who renamed last, so the sentence's name has no
source. *Fix:* `based_on` compares a counter that only a rename advances (or the name the
page showed), and the record keeps who renamed it last. A relay test: a rename after a
write of each other field is accepted.

**6. An addition the printer connector has collected can still be written into the settings
file after its record ended or after the printer connector was cleared.** Two ways.
(a) S-d rule 3, line 332 to 333, lists an addition in `checking` "while a check runs", and
checks run one at a time (line 289 to 291), so an addition collected and waiting behind
another is in neither `printers` nor `checking`. Its record `removing` (a user's Remove, a
failed result, expiry) is written `ended` by the first sync (line 369 to 372); if that
sync's answer is lost, the next carries no `forget` (the record is no longer `removing`,
against the row at line 434, "the next answer carries it again"), the check runs and the
printer is written with its access code, with no record. (b) Rule 3's guard is "the ids it
was told to forget in this run" (line 333 to 336). A `403` or `pair` forgets "every
printer" (line 381 to 385), and a check in progress has no printer yet: it finishes and
writes one into the cleared file. Both leave an access code after the removal, which S line
293 to 295 says cannot happen. *Fix:* `checking` names every addition collected and neither
reported nor abandoned; a `403` to the current token, `pair` and a new token each abandon
every check, and the writer takes no addition collected under an earlier token. Orderings
to add: a removal of the second of two additions collected together, the answer carrying
`forget` lost; a printer connector removed while a check runs.

### Should-fix

**7. When the 10 minutes start differs between S and S-d, and one reading gives 20.** S line
288 to 289 and line 341 ("the last press"); S-d rule 1, line 317 to 319, the result
`not_added` at line 270, rule 5 at line 346 and the figure at line 696 ("the last press or
repeat"); the tab repeats until 10 minutes after the press (line 178 to 180). A repeat at
minute 9 moves the expiry to minute 19, while the sentence says "within 10 minutes" and the
tab has stopped repeating. *Fix:* `asked_at` is written once, at the first request of an
addition id (one id is one press); a repeat does not move it.

**8. What a repeat of an addition is checked against is not said, and the order as written
gives a wrong answer.** S-d rule 1, line 309 to 313, checks the printer connector paired and
online before it reads the record. A repeat after `applied`, the printer connector now
offline, answers `delivery.connector_offline` ("Start it, then press Add printer again.")
for a printer that is added. The name check counts `adding` records (line 164 to 167),
which include the repeat's own. A repeat whose name, printer connector or values differ
(every user reads the id in `additions[].id`, line 663) is not covered. *Fix:* the record is
read first; when it exists the answer comes from it alone, the repeat's name and printer
connector are ignored and its values taken only if none are held; every other check applies
only when the record is absent. Add "a repeat after `applied` with the printer connector
offline" to the row at line 429.

**9. A failed or expired addition whose printer connector is away is in no list.** S-d line
193 to 196: `additions` holds records `adding` and those `ended` with a recent result;
`removed` holds removals. A record with the result `not_added` or `rejected` is `removing`
until its printer connector next syncs (rule 4, rule 5), and `not_added` is typically the
case of a printer connector that went away. Another user, or the same user after a reload,
sees nothing; and "10 minutes after the addition ended" (line 183 to 185, line 699) then
starts when the printer connector returns, perhaps a day later. *Fix:* `additions` lists
every record with a result, whatever its state, for 10 minutes from the moment the result
was written.

**10. The History entry's retry cannot rebuild what it must write.** S-d line 209 to 217.
(a) The entry's id is made from "the revision of the write", and its lines need `old_name`;
a tick after a restart has only the record, whose revision has moved and whose old name is
gone. (b) Printer records written `ended` by a connector's removal, and records ended by
expiry or a failed result, carry no `history_written`, so "calls it again for a record
without the mark ... at each tick" writes an entry for each: S line 266 says a connector's
removal is one entry, and a printer never added has none. (c) One mark cannot cover two
changes in a row. *Fix:* the write that makes the change stores the entry to be written
(its id and lines) in the record, cleared once the writer answered; a record with nothing
stored gets no entry.

**11. The sentence for a target that aged out has no source for its name.** S-d line 43 to
44: "<name> is no longer in this group's printers." The stored target is `{"printer":
<id>}` (line 21), and the record is deleted 24 hours after the removal (line 378 to 380).
*Fix:* the stored target keeps the name it showed, or the sentence names no printer.

**12. The ordering of the gate's yes against the removal's ending of the job is not
listed.** S-d line 435. The sender's ending is true only if the gate's grant and the
removal's ending of the job are both conditional writes on the job's record, so that a
grant decided at one relay as the other ends the job `not_started` loses; else the sender
reads "removed before the print started ... send again" while a start goes out. *Fix:* say
so in rule 6 and add the ordering, in both orders.

**13. The top document says two things S does not.** top line 131 to 133: "of them the
server keeps the last four characters of the serial number in the state bucket, and the
whole values only in the printer messages kept in the log bucket": "them" is the three
values, so it says the access code rests in the log bucket. top line 35 to 37 and line 87
to 90 name "the printer messages" as the one place; S line 319 and S-d line 510 to 514 add
the printer connector's lines about reaching a printer and the note of a believed model's
answer. *Fix:* top says "the whole serial number and IP address, never the access code, in
what the printer connector passes on to the log bucket: the printer's messages and its own
lines about reaching a printer".

**14. The table of required orderings has no row for rule 7, rule 11 or findings 1 to 6.**
S-d line 425 to 440. Missing beside those named above: an `ended` record deleted after 24
hours on the fake clock, and an addition's repeat meeting an `ended` record before that
(rule 7); a printer the relay has no record of, kept and shown (rule 11). No listed test
waits on a real interval. S line 306 to 310 ("each order the details list") is true once
they are added.

### Notes

**15.** S-d line 178 to 180: the tab resends when status answers "show it `forgotten`". An
addition has no such state or result (line 259 to 273); a leftover of the connection
change.

**16.** A removal of a printer connector from a tab that lists an earlier pairing answers
`200` with nothing changed (S-d line 391 to 392), and the page drops it on `200` (S line
237 to 238 by analogy); it returns at the next poll. The answer could say whether anything
was removed.

**17.** A `removed` connector record is kept for good when that computer never pairs into
the same Onshape group again (pairing into another replaces nothing, since the path holds
the Onshape group). Stated in S and harmless; the count of such records has no bound.

**18.** Rule 10's one writer is one process. `pair` run in a second terminal while `run`
runs is a second writer of the settings file: say that `pair` refuses, or stops the other,
when one is running.

**19.** Rule 8 and S-d line 618 to 619 should say the printer connector acts only on the
relay's own JSON body, as the contract already does for a `404` (line 86 to 89), so a `403`
page from a proxy or a challenge clears nothing.

## Part 2: the six specs and the top document

No new contradiction found on these, each checked by search and by reading the lines:

- **"Supported"** is defined once, in other Bambu Lab models' Terms (line 25 to 34); S line
  19 to 22 and the catalog design line 238 to 240 link to it; S-d states the function once
  (line 64 to 71) and it agrees. S's model rows (line 98 to 102) and the other-models
  design's table (line 131 to 137) hold the same five rows.
- **The last four characters** rest in the state bucket and show on the page (S line 317,
  321; top line 86 to 87) and never go to Sentry (S line 320; the Sentry design line 237 to
  239).
- **Two-nozzle printers** are left out in the catalog design (line 67 to 69, 92), the
  other-models design (line 72 to 76, 86, 136) and top (line 47 to 48, 185, 196).
- **"Plate"** is in no quoted sentence this work adds or changes; the plate-clear line (S
  line 160) and the built "The plate now uses PLA · Standard." (the editing design line 244)
  keep their words, as ruled.
- **"Onshape group"** in prose: the only bare uses are quoted sentences ("this group"),
  backlog entries' titles and the built "group details" (the editing design line 61).
- **Length:** the six specs have 399, 400, 364, 400, 400 and 400 lines.

Where a whole serial number or IP address may rest is stated the same in S, the other-models
design (line 279 to 281) and the Sentry design; the top document's wording is finding 13.
