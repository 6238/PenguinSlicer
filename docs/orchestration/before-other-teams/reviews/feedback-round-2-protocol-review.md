# Feedback round 2: review of the protocol for adding and removing, the details files and security

Written Wed 2026-12-16. An adversarial review of the documents as edited for section 6 of
[the owner's feedback](../owner-feedback.md). Nothing but this file was changed.

Short names used below, each for one file:

- **S**: [several printers, the design](../../../specs/2026-12-15-several-printers-design.md)
- **S-d**: [several printers, the details](../../../specs/2026-12-15-several-printers-design-details.md)
- **O**: [other Bambu Lab models, the design](../../../specs/2026-12-15-other-bambu-models-design.md)
- **O-d**: [other Bambu Lab models, the details](../../../specs/2026-12-15-other-bambu-models-design-details.md)
- **C**: [the wider profile catalog, the design](../../../specs/2026-12-15-wider-profile-catalog-design.md)
- **C-d**: [the wider profile catalog, the details](../../../specs/2026-12-15-wider-profile-catalog-design-details.md)

Code read where a claim rests on it: `delivery/relay/penguin_delivery_relay/service.py`
(the connection change at lines 2744 to 2869, `paired_connector` at 3788, `start_gate` at
3930, `_others_may_write` at 636, `pair` at 3086), `telemetry.py` (the day's ceiling at 622
to 662), `delivery/connector/penguin_delivery_connector/config.py` (`save_config`,
`save_token`), `pairing.py`, `printer_report.py` (`KEEP`), and
`contracts/connector-relay.md` (the `403` rows).

Severity: **must-fix** (a user is told something false, a removed printer keeps its
credential or can be sent to, a printer is lost, the state never settles, or two texts
contradict each other on a shape a builder must build), **should-fix** (a gap a builder
would fill by guessing, or a missing ordering), **note**.

Counts: 7 must-fix (F1 to F7), 23 should-fix, 9 notes. F35 points back to F2 and F3 and is
not counted.

## The protocol as the documents state it

Reconstructed from S lines 204 to 293 and S-d lines 226 to 298.

**Records.** A printer connector record (`paired`, `removed`) and a printer record
(`adding`, `added`, `removing`), both in the state bucket, which both relays of a deploy's
overlap share. The relay's memory holds an addition's typed values until the printer
connector names the addition in a later sync (as the connection change does today,
`service.py:2803` to `2807`), at most 600 s.

**Adding.** The page posts the name and the three values. The relay checks the printer
connector synced within 120 s, makes a printer id and an addition id, writes the printer
record `adding`, holds the values and answers `202` with both ids. The printer connector
takes the addition from a sync answer, checks it off its sync loop (the certificate's serial
number, then the login), writes the printer into its settings file under the printer id and
reports `applied`. The record becomes `added` on the `applied` result or on any sync that
lists the printer id. The tab resends the same ids when two status answers lack the
addition. A record `adding` for 600 s with nothing held becomes `removing` with
`why: "not_added"`.

**Removing a printer.** The relay writes the record `removing`, ends the printer's live
delivery jobs with `delivery.printer_removed`, then answers. Every sync answer to that
printer connector carries `forget` for each of its `removing` records, read from the store.
The printer connector forgets the printer and its next sync no longer lists it. The relay
then deletes the record.

**Removing a printer connector.** The relay writes its record `removed` (kept 90 days), its
printers' records `removing`, and answers its token `403 unpaired, removed: true`. The
printer connector then forgets every printer and its token and shows a new pairing code.
After the 90 days the token meets a bare `403`, and the settings file is left unchanged.

**The printer connector forgets** only on `forget` naming an id or on `403 removed`. A
printer it holds that the relay has no record of is kept.

## Part 1: the protocol, attacked

What each case makes happen, in one table. "F" numbers are the findings below.

| Case | What the documents make happen | Holds? |
|---|---|---|
| The page's add request lost | The tab posts again; no ids were given yet, so it is a first request again | Holds |
| The relay's `202` lost | The tab cannot "resend the same ids": it never received them. A second post makes a second record | **Breaks, F1** |
| The sync answer carrying the addition lost | The values stay held until a sync names the addition; handed out again | Holds |
| The sync reporting `applied` lost | Sent again; the listing of the printer id completes it anyway | Holds |
| The same add request twice after `applied` | A record `added` answers `202`, shown `applied` | Holds |
| The addition handed out twice (two relays, or a resend) while the check runs | Not stated for a check in progress, only for a printer already held | **Gap, F8** |
| Printer connector restart between collecting and the result | As built the addition reads `forgotten`; the tab resends. With the tab closed: `not_added` after 600 s | Holds, but S's "always completes" is false, F9 |
| Printer connector restart between writing the settings file and reporting | The next sync lists the printer; the record becomes `added` | Holds |
| Front server restart before collection | The values are lost with the memory; the tab resends; tab closed: `not_added` | Holds, F9 |
| Front server restart after `applied` | The record is the truth | Holds |
| Two relays, different views | Each holds its own additions; results reported to the one that does not hold the addition are dropped; expiry and completion can both be decided, one on each relay | **Breaks, F5, F8** |
| A connection that drops and returns within one operation | `forget` is carried on every answer; the listing completes an addition | Holds for these two; see F2 for the one ordering that breaks |
| A `forget` arriving while the same printer's addition is still being checked | The printer connector holds nothing yet, forgets nothing, its next sync omits the id, the relay deletes the record, the check then succeeds and the printer is written. The relay has no record; the rule "kept, never forgotten" keeps it for good | **Breaks, F2** |
| Remove, then add the same printer on the same printer connector before its next contact | New id; `forget` before the addition in one answer | Holds, tested |
| Remove on A (offline), add on B, A returns | A connects to the printer at its start, before its first sync; then forgets. What A reports about the printer meanwhile is not said | Gap, F14 |
| Remove a printer connector that is offline for good | Its record goes after 90 days; its printers' records stay `removing` for ever | **Never settles, F4** |
| Remove a printer connector, then pair the same computer again | Not stated what a `removed` record does to the new pairing; as built `pair` writes `if_absent` | **Gap, F3** |
| The computer's person runs `pair` before the removed printer connector ever met its `403 removed` | The token is forgotten, the printers are kept; paired into another Onshape group, nothing ever tells it to forget them | **Credential outlives removal, F3** |
| A removed printer connector first runs after 90 days | Bare `403`: the settings file is unchanged | **Credential outlives removal, S says otherwise, F3** |
| Two users, two tabs: both remove | The second answers `200` | Holds |
| Two users: one removes a printer still `adding` | Not stated: the held values may still be handed out | Gap, F2 |
| A late repeat of a printer connector's removal after it was paired again | The removal names only the id, which the new pairing keeps: it removes the new pairing | **Breaks, F10** |
| Removal while a delivery job uploads or waits to start | The job ends `printer_removed`; the sender reads "no longer follows this print. Check the printer's screen to see how it ends." though no print exists | **A user told something false, F6** |
| Removal just after the start gate said yes | The print starts on a removed printer; the tests' ending "no print started on a removed printer" cannot hold | **Gap in the requirement, F7** |
| Removal while printing | The print goes on unfollowed; the sentence is true | Holds |
| Removal while a print stop is on its way | Not stated | Gap, F13 |
| Send pressed in a tab that still lists the removed printer | `404 delivery.printer_unknown`, whose built sentence is about the printer details | Wrong words, F15 |
| The History entry when the removal is half done | The record is written, then the history writer called; a restart between loses the entry, and the repeat answers `200` without writing it | Gap, F16 |
| An addition expiring at 600 s while the printer connector did add the printer | Single relay, network lost: the record stays `removing`, the returning sync lists the printer, `forget` removes it, the page said "not added": consistent. With `applied` arriving at the other relay at the same moment: both results can show | Holds in the first form; **breaks in the second, F5** |

### Findings

**F1. must-fix. A lost `202` cannot be resent with "the same ids", so one press makes two
additions.** S-d line 232 to 236 and 378 to 380 have the relay make both ids and return
them in the `202`; S-d line 140 to 142 and the test row at line 291 ("the relay's `202`
lost (the tab resends the same ids)") assume the tab already has them. With the `202` lost,
the tab's second post carries no id: the relay makes a second record `adding` under the same
name and answers `delivery.printer_name_taken` (names count `adding` records, S-d line
133 to 134). The user pressed Add once and reads "Another printer of this group is named
Garage H2S." while the first addition goes on unseen and may add the printer. With another
name typed, the printer connector answers `already_added`, which S line 280 to 281 says
never happens for one addition sent twice. *Fix:* require that the page can repeat its
first request and get the same printer (the page supplies the addition's id with the first
request, or the relay answers a repeat from the same user with the same name and
printer connector with the first request's ids). Test the ordering: `202` lost, the same
request posted again, one record, one printer, the result `applied`.

**F2. must-fix. A `forget` that arrives while the same printer's addition is being checked
leaves the printer on the printer connector for good.** S-d step 3 (line 243 to 247) checks
an addition off the sync loop, for up to 35 s (line 514). Step 6 (line 263 to 266) deletes
a `removing` record at the first sync that does not list the printer. Step 7 (line 273 to
274) keeps any printer the relay has no record of. Order: the record `adding`; the printer
connector collects the addition and starts the check; the record becomes `removing` (a user
presses Remove on the row, or step 5's expiry); the answer carries `forget`, and nothing is
held yet; the next sync omits the id and the relay deletes the record; the check succeeds
and the printer connector writes the printer with its access code. No record names it, no
page shows it, nothing can remove it, and the printer connector keeps a live connection to
it. This breaks "a credential never outlives its removal", "both or neither" (S line 291 to
293) and settles never. The same follows when the relay hands out an addition whose record
another relay already wrote `removing`. *Fix, as requirements:* a printer connector told to
forget an id never afterwards writes a printer under that id (an addition in progress for
it is abandoned); the relay hands out an addition only while its record is `adding`, read
from the store; the relay deletes a `removing` record only after a sync that both omits the
printer and reports no addition in progress for it. Orderings to test: `forget` arriving
during the check, by removal and by expiry; a removal of a printer still `adding` with the
values held by the other relay.

**F3. must-fix. A removed printer connector can keep every printer's access code for good,
in three ways the design does not state, and pairing the same computer again is not
specified.** S line 248 to 251 says the removed printer connector "When it next runs ... is
told it was removed, clears its printers". The adversary table (S-d line 599) rests on it.
(a) S-d step 8 (line 275 to 278) deletes the record after 90 days, after which the printer
connector meets a bare `403` and keeps its file (line 272 to 273, test row line 297): S
never mentions the 90 days. (b) S-d line 303: `pair` at the computer "forgets the pairing
and shows a new code", and nothing says it forgets the printers. A person who runs it
before the printer connector has met its `403 removed` keeps every printer; paired into
another Onshape group, no record there names them, so by line 273 to 274 they are kept and
connected to for good, and their messages go to the log bucket under the new Onshape group.
(c) Any other bare `403` (the record lost, a token of an earlier pairing after the computer
was paired again) keeps the file. Separately, S line 321 says "Pairing the same computer
again gives a new pairing under the same id", but S-d never says what `pair_connector` does
when the record at `printer/connectors/<group>/<connector>.json` exists in state `removed`;
the code as built writes the pairing `if_absent` (`service.py:3162`), which would refuse the
same computer for 90 days. *Fix, as requirements:* a printer connector that starts a new
pairing holds no printer from before it (a new pairing begins with an empty list, whether
it came by `403 removed` or by `pair`); S states the one case left, a computer that never
runs the printer connector again, and drops or states the 90 days; a `removed` record never
blocks an offer or a pairing under the same id, and a token of the earlier pairing is
refused after it (the `paired` claim, as built at `service.py:3806`). Orderings to test:
removed while offline then `pair` run before any contact, into the same Onshape group and
into another; removed, then paired again within the 90 days, the old token tried after.

**F4. must-fix. A removed printer connector's printers stay `removing` for ever.** S-d step
8 writes each printer's record `removing`, and step 6 deletes a `removing` record only
when a sync of that printer connector omits the printer. A removed printer connector never
syncs again: its token is refused, online or offline. So every removal of a printer
connector leaves its printers' records in the state bucket for good, each still naming the
last four characters of a serial number. Nothing says whether a `removing` record counts
toward a name being taken (S-d line 133 to 134 names only `adding`), the 10 printers of a
printer connector, or the `forget` list of a later pairing of the same id. *Fix:* require
that a removed printer connector's printer records are deleted with it (the `403 removed`
answer covers them, no `forget` is needed), and state that a `removing` record counts
toward no name and no limit. Test: a printer connector removed offline for good; after the
removal no printer record of it remains and its printers' names can be used again.

**F5. must-fix. Expiry and completion of one addition can both be decided, one on each
relay, and the page can say "added" for a printer that is then forgotten.** S-d step 5
(line 252 to 254) expires a record when "no addition [is] held and none reported for 600 s
since the last press or resend", decided from one relay's memory; step 4 completes it on
`applied`. During a deploy's overlap, the relay that holds no addition expires the record
at 600 s while the other hands the addition out at 590 s and hears `applied` at 610 s. The
second relay's `additions[]` shows `applied` ("Garage H2S is added."), the record is
`removing`, and the next answer makes the printer connector forget the printer. Where "the
last press or resend" is kept for a relay that started later is not said either: a new
relay knows no press. *Fix:* require that the moment of the last press or resend rests in
the record, that `adding` to `added` and `adding` to `removing` are both conditional writes
of which exactly one wins, and that the page's result is the record's, never one relay's
memory. Ordering to test: `applied` reaching one relay as the other writes the expiry, in
both orders, the page ending on the winner's sentence.

**F6. must-fix. The sender of a job that never started is told to watch a print that does
not exist.** S line 241 to 243 and S-d line 181 give one sentence for
`delivery.printer_removed`: "Garage H2S was removed, so PenguinSlicer no longer follows this
print. Check the printer's screen to see how it ends." S-d line 189 to 191 ends *each live
delivery job* with it, and line 258 to 260 says a job collected before the removal never
starts. A sender whose file was uploading or waiting reads that a print is going. *Fix:*
two endings, by whether the start was sent: not started ("The print did not start: Garage
H2S was removed.") and started (the sentence as written); for a start sent and not yet
shown, a sentence that says the printer may have started it. One test for each.

**F7. must-fix. "No removed printer is ever sent to, from the moment its removal is asked"
cannot hold for a start already allowed, and the tests' ending assumes it does.** S line
282 to 283; S-d line 258 to 260 and the ending at line 283 to 285 ("no print started on a
removed printer"). The start gate's yes is written before it is answered
(`service.py:3930` to `3961`); a removal written a moment later ends the job, and the
printer connector, yes in hand, starts the print. Nothing says the printer connector checks
again. *Fix:* state the guarantee exactly: a start asked at the gate after the removal's
write is refused by whichever relay is asked; a printer connector that has been told to
forget a printer sends it no start, yes in hand or not; a start sent before the `forget`
arrived goes on unfollowed, and the sender reads F6's sentence for it. Orderings to test:
the gate granted, then `forget` before the start command is sent (no start); the gate asked
of the relay that did not write the removal (refused).

**F8. should-fix. The two-relay cases that the table of orderings does not list.** S-d
line 229 to 230 says the store is the one truth; the code as built reads the store again at
each need only while `_others_may_write` (`service.py:636` to `643`), and answers a yes
from memory otherwise (`paired_connector`, `service.py:3795` to `3797`). The rows at line
293 to 295 test a removal "on two relays" only for the removal call itself. Missing, each
with what it must show: a send asked of relay B after relay A wrote the removal (refused);
a sync held by relay B when relay A removes the printer connector (answered `403 removed`
at the end of the hold, never `200` with a job); every route that takes the removed token
at relay B, the acknowledgement, the start gate and telemetry among them (refused or
unverified); the same addition handed out by both relays while its check runs (one check,
one printer); a failed result (`rejected`) reported to the relay that does not hold the
addition (the page still learns it, or the tab's resend is what shows it: say which).

**F9. should-fix. "An addition ... asked once always completes" contradicts the technique.**
S line 277 to 279 against S line 287 to 288 and S-d line 137 to 142, 206 to 208: the typed
values live only in the relay's memory and the tab's, so a front server restart with the
tab closed ends the addition `not_added` by design (test row "expiry with the tab closed").
*Fix:* S states what is true: a removal asked once always completes; an addition asked once
ends either added or, when the tab that asked is closed before the printer connector took
it, not added and said so, never half done.

**F10. should-fix. A late repeat of a printer connector's removal removes a later pairing
of the same computer.** The id is the computer's for good (S line 321) and
`remove_connector` names only the id (S-d line 460). A page's retry of a removal whose
answer was lost, arriving after another user paired the computer again, removes the new
pairing. S line 282 to 283 promises this for printers ("a removal never undoes a later
addition"), where new ids give it; a printer connector has no new id. *Fix:* the removal
names the pairing it removes (its `revision` or pairing time); a repeat that names an
earlier pairing answers `200` and changes nothing. Test that ordering.

**F11. should-fix. The settings file is the only copy of every access code, and several
writers now write it whole.** S-d line 314 to 315 ("Written whole") and line 318 to 320
(one run loop for each printer, additions off the sync loop). As built `save_token` reads
the file and writes it back (`config.py:194` to `203`), and a printer followed to a new IP
address writes its address. With several printers a follow's write can put back a printer
that `forget` just removed, or drop one an addition just wrote. *Fix:* require one writer
of the settings file, so that no write loses or restores a printer. Orderings to test: a
followed address written while `forget` is applied; while an addition is written.

**F12. should-fix. An orphan has no way out.** S-d line 273 to 274: a printer the relay has
no record of is "kept and logged, never forgotten". Beyond F2 and F3, a state bucket
restored from an older copy produces the same. The printer connector keeps a connection
and an access code that no page lists. *Fix:* state what a person does about it (at the
computer) and that the printer connector's own screen lists such a printer as unknown to
PenguinSlicer, with a line in the hosted log and a Sentry error by the printer's id.

**F13. should-fix. A print stop on its way when the printer is removed.** S-d line 333 to
339 moves `print_stop` to the printer record; nothing says what the user who pressed Stop
sees when another user removes the printer before the printer connector took the stop. The
print goes on though a stop was asked. *Fix:* a sentence for the stopper ("Garage H2S was
removed before the stop reached it. Stop the print at the printer's screen.") and its test.

**F14. should-fix. What a printer connector reports about a printer whose record is
`removing` must change nothing.** A returning printer connector connects to its printers
before its first sync, and that sync carries the printer's snapshot, its printer messages
and perhaps a print seen at the printer. S-d line 189 to 191 says only that the removal
itself writes no last ending. *Fix:* require that a snapshot, an ending or a sighting for a
`removing` printer writes no record and shows on no page; say whether its printer messages
are still written to the log bucket and under which key they count (F27).

**F15. should-fix. A send from a tab that still lists the removed printer reads the wrong
words.** S-d line 187 reuses `delivery.printer_unknown`, whose built sentence is "This
printer is no longer paired with this group." "Close the printer details and open them
again." (`errors.py:166` to `168`): "paired" is the retired word and the remedy is not the
Send step's. S says nothing of this case under "What a user sees". S-d line 502 keeps the
last printers list "until two answers in a row lack it", so every removal leaves the
printer on other tabs for two polls. *Fix:* S states what the stale tab shows ("Garage H2S
was removed. Choose another printer.", the name from the `removing` record) and that the
menu drops it at once on that answer.

**F16. should-fix. The History entry of a removal can be lost or doubled.** S line 253 to
256 says each removal is an entry; S-d line 158 to 164 calls the history writer after the
record's write, and a repeat of a removal already `removing` answers `200` (line 256 to
257). A restart between the write and the call loses the entry; nothing says the repeat
writes it, or that two relays do not both write it. Nor is it said whether removing a
printer connector writes one entry or one for each printer, or whether removing a printer
still `adding` (never "Added") writes one. *Fix:* state each; say the loss is accepted and
logged, as the editing design does for a save, or mark the record once the entry is
written so a repeat writes it once.

**F17. should-fix. Removal answers contradict each other.** S-d line 179 lists `remove
connector` among the routes answering `404 delivery.connector_unknown`, and line 187 gives
`delivery.printer_unknown` to "send, rename, remove"; line 256 to 257 and the contract
table at line 460 and 463 say an unknown or already removed printer or printer connector
answers `200`. *Fix:* take "remove" out of both `404` rows.

**F18. should-fix. Which record states `GET /api/printers` lists is not said.** S-d line
145 to 146 includes `adding` records in the page's comparison; line 475 to 481 gives the
printer object no `state` of the record. A `removing` record must never be listed (S line
238 to 239, "leaves the page at once"); an `adding` one has no model and no state of a
printer. *Fix:* state it: `removing` never listed; `adding` listed only on the printers'
screen, marked as such.

**F19. should-fix. Step 4 completes a record on any sync that lists its id.** S-d line 248
to 251 does not require the syncing printer connector to be the record's `connector`.
*Fix:* say so; a relay test with another printer connector of the same Onshape group
listing the id.

**F20. note. A removal that fails.** S line 238 to 239 says the printer "leaves the page at
once". S-d gives no sentence for a removal whose write the store refused; say the printer
leaves the page when the server answered, and name the failure's sentence.

**F21. note. How long "Garage H2S was not added." shows.** S line 287 to 288. The result
comes from a record that is deleted as soon as the printer connector's next sync omits the
printer (often seconds), and from memory that a restart empties. Say how long it is shown
and that a reload may no longer show it.

**F22. note. Files of a removed printer.** After `forget` the printer connector has no
access code, so a file it uploaded stays on the printer and the relay's `remove` list for
that printer can never be served. Say so in S, and that the list is dropped with the record.

## Part 2: the details files against their specs

**F23. should-fix. "Supported" is defined three ways.** S line 22 to 24: the model is
known, "its model and nozzle select an offered printer profile", and the model can be sent
to. By that, a printer whose nozzle is not known is not supported, yet S's own table (line
94) and C line 246 show it greyed in the printer choice. O line 24 to 26: "its standing is
seen or believed and the profile catalog slices for its nozzle". S-d states the function
twice: line 29 to 32 (the plate's target; no offered printer profile, no exception) and
line 52 to 55 ("a known `nozzle` only"). And `printer(asker)` for pages of before (S-d
line 457) answers "the Onshape group's first supported printer by name", which the relay
cannot work out: the selection lives in the wizard (C-d line 197 to 216, "the only place
the mapping lives"); line 500 says "the first printer by name". *Fix:* one definition in S
(a known nozzle that selects nothing; an unknown nozzle is supported and greyed), O and C
linking to it, S-d stating the function once, and `GET /api/printer` choosing by standing
alone.

**F24. should-fix. The states' mapping leaves out `not_heard_from`, which then reads
"Free".** S-d line 58 to 60: "first match wins: `nozzle` `null`; `state` `offline` or
`unreachable`; a `current` print; `free`". The printer state `not_heard_from` is built
(`contracts/wizard-front-server.md` line 1288, 1988: every printer for up to two minutes
after a front server restart), and S-d line 29 to 30 knows it for "connected". By the
mapping as written such a printer falls through to Free after every deploy. *Fix:* the
mapping names every state the printer object can hold, with a table test that fails on an
unmapped state.

**F25. should-fix. A printer that is not supported appears on the main screens for seconds
after every deploy.** O line 240 to 241 and O-d line 93: `model_standing` is `null` until
the relay hears from the printer connector. S-d line 52 to 55 leaves a printer out only
for four named standings, so `null` counts as supported: an H2D or a printer of unknown
model enters the printer choice, the icon's count and the printer details until its
printer connector syncs. S line 109 to 110 promises a user "never meets a printer that
cannot be used", and the built wizard promises no flicker during a deploy. The record
already holds the model (S line 300). *Fix:* the standing is worked out from the record's
model at once; `null` is not a value a restart produces. Test: a new relay's first answer
gives each printer its standing.

**F26. should-fix. A printer with no model is given the wrong line by the catalog's
function, and the model's form is still hedged.** C-d line 201: "No model, or a model not
in the catalog: reason `model_not_in_catalog`", whose sentence is "PenguinSlicer cannot
slice for a <model>."; S line 96 and O line 125 give a printer of unknown model its own
line. C-d line 211 to 214 says the function adds "Bambu Lab " "unless that spec fixes
Orca's form"; S-d line 21 fixes it ("Bambu Lab H2S"), so the hedge is stale and a builder
could add the prefix twice. S-d line 321 to 323 says the printer connector reports the
model "as the relay's model name", which line 21 says is without the prefix: say which
form travels in the sync body. *Fix:* C-d rule 1 split (no model: reason
`model_not_known`); C-d line 211 to 214 replaced by the form S-d fixes.

**F27. should-fix. The ceiling for each printer can be escaped, resets at every deploy, and
its line does not say so.** S-d line 365 to 374. (a) The count is keyed by a printer id
that the printer connector supplies; ids the relay has no record of (an orphan of F2, a
`removing` printer of F14, any made-up id) each get their own 1 GB, so one printer
connector is no longer bounded. (b) The count is in memory (the repository's gotcha "A
printer message may be written twice across a restart": "the day's ceiling ... is in
memory"), so `bytes_today` starts at nothing after each deploy and two relays count apart;
the line then understates and a reader of the hosted log cannot tell. (c) The test (line
368 to 370) covers neither. *Fix:* messages under an id with no `added` record count under
the printer connector's own key, as the legacy printer's do; the line gains the moment the
count began (`counted_since`); the test adds an id with no record, and a count read after
a new relay starts. The line's name is read by a command (`--event printer_messages_day`),
so fix it in the contract and drop *proposed*.

**F28. should-fix. Two nozzles: "omitted entirely" against the owner being mailed that a
calibration run is waiting.** O line 212 to 216 and O-d line 191 to 198 write
`printer_model_not_yet_seen`, and so one Sentry error and one mail, for "a model with two
nozzles"; O says of it "a calibration run is waiting". No run is planned for a model left
out of the catalog, of slicing and of sending (O line 64 to 67; the owner: "omit two
nozzle functionality for now"). *Fix:* either leave two-nozzle models out of that line, or
say in O that the mail records interest for the backlog entry and is no calibration run.
Smaller leftovers of the same kind: C line 268 gives the catalog's size "with the
two-nozzle models", which the catalog no longer holds; O line 299 to 300 still counts the
fault table 094 (the H2D's) among what PenguinSlicer holds without saying it serves no
supported model.

**F29. should-fix. The History line's shape differs between two details files.** S-d line
161 to 162: `"connector_name"?`; the editing design's details line 266 to 267:
`"connector"?`. One function takes it. *Fix:* one name in both.

**F30. should-fix. The H2S's answer to the model question is still marked believed or
never seen in five places.** The hosted log showed it on Sun 2026-12-13 08:41 PT, once
(`get_version`, module `ota`, `product_name` "Bambu Lab H2S"); S line 349 to 350 and O
line 285 to 287 say so. Still not saying so:

| File and line | Text |
|---|---|
| S-d line 613 | "The printer answers the model question \| The 2026-12-07 design \| Believed" |
| S-d line 568 to 569 | the simulated printer: "Marked believed: the model answer" |
| O-d line 76 to 77 | "the printer's answer to the model question (`product_name`, claim)" |
| O-d line 293 | "The printer answers the model question with `product_name` \| OpenBambuAPI; ha-bambulab \| claim; never seen" |
| O-d line 246 to 247 | the scenarios' key `model_answer`: "Every behaviour is marked believed" |

*Fix:* each reads "seen once on the H2S (Sun 2026-12-13, the hosted log); believed for
every other model". O-d's family table (line 48 to 58) has no row for the model question;
add one, the H2 cell seen.

**F31. note. Retired names still referenced.** `other_serial_end` is retired (S-d line
206, 348) and still listed in the Sentry design's details, line 445, among fields never
read: harmless, and stale. `delivery.not_paired` is still named at S-d line 464 with no
word on what it means once an Onshape group has printers and printer connectors (no
printer at all, presumably): say so. `pending` is retired for an addition (line 206) and
stays a result word of a connection change (`contracts/relay-caller.md` line 761): say
that it stays there.

**F32. note. `serial_end` at the upgrade can be empty for good.** S-d line 334 to 336 takes
it from the paired-printer record; the tests (line 523) cover a record without
`printer_serial`; the printer connector "never sends any part of the serial" (line 324).
Such a printer shows no "Serial number ending" for ever, and the warning of one printer on
two printer connectors never fires for it. Say what the row shows.

**F33. note. The warning's "(records in state `adding` included)" does nothing.** S-d line
145 to 149 compares only where `model` is not `null`; an `adding` record has no model until
its printer connector's first sync lists it, which may come after the `applied` result. So
"The same line follows the 'Added' sentence" (S line 200 to 201) can miss. Say that the
line appears once the model is known.

**F34. note. Rollback.** The three statements agree (S line 342 to 343, S-d line 417 to
418, the top document line 139). One thing stays that only a failed deploy uses: the older
relay taking the work up again (`take_up`, S-d line 393). That is fine, since the
paired-printer record is removed only at the end of the overlap; say in one sentence that
this is the overlap's mechanism, not a rollback.

No contradiction was found on: the model table's rows between S line 89 to 99, O line 122
to 127 and C line 242 to 247; `serial_end` and the absence of an address in the printer
object (S-d line 120 to 123, 352 to 356); the two-nozzle models' absence from the catalog's
build (C-d line 35 to 38, 51 to 56, 114 to 116, 201 to 202); the ceiling's figure.

## Part 3: security

**F35. The same defects as F2 and F3, must-fix there.** The whole serial number,
the address and the access code outlive a removal on the printer connector in the cases of
F2 and F3 without S saying so. Not counted again.

**F36. should-fix. A refused addition may echo a typed value.** S-d line 177
(`delivery.serial_invalid`) and the `422` for an address or an access code. The built
refusals write a `detail` built from what they refused. S-d's planted-values test (line
531 to 533) plants values the relay accepts. *Fix:* state that no error report, `detail`
or line of a refused addition holds any part of a typed value, and plant the values in
refused additions too (too long, a control character, an address that is not one).

**F37. should-fix. The whole serial number stays in the state bucket if the retired
record's removal fails.** S-d line 400 to 404 removes the paired-printer record, which
holds `printer_serial` (`contracts/relay-caller.md` line 742), "at the end of the
overlap", once; line 398 to 399 retries the first writes "at each tick" and says nothing of
this removal. *Fix:* the removal is tried again until it succeeds, with a line when it
does, and a test with the store refusing it once.

**F38. should-fix. The exception for the log is wider than the owner's words, and where
those lines are printed is not said.** The owner's exception is the printer's own messages
in the log bucket. S line 302 and S-d line 361 to 363 add "the printer connector's lines"
(events with addresses), and O-d line 174 to 178 adds a `note` with "the model question's
answer whole", which on the H2S holds an `sn` for each of eight modules (the brief on the
H2S's answer, line 13). Ruling 12 records the wider reading. Two things are missing: that
these lines go to the log bucket only and are never printed to the service's own log at
Railway, where deletion is not under the owner's control (the built rule for printer
messages, not stated for the printer connector's events and notes); and that the front
server's withholding of fields named `serial` (S-d line 358) does not catch `sn`. *Fix:*
state both; the front server's test searches the printed output for the planted serial
number and address.

**F39. note. Names are the Onshape group's, and go to Sentry and the History.** S line 303
and 253 to 256. A user can name a printer by its address or serial number ("Garage
192.168.1.20"). Nothing guards it, which is consistent with "inside an Onshape group there
is no further limit"; say so in the row for Sentry, since Sentry is outside the Onshape
group.

**F40. note. "Never an IP address on the server" means the printer's.** The relay's lines
keep the address each printer connector's request came from (`contracts/relay-caller.md`
line 392), which is a home's public address. S line 310 to 313 should say the rule is about
the printer's address on its own network, so the two are not read as one.

Checked and found sound:

- **The last-four warning compares only within one Onshape group.** S-d line 145 to 150:
  the page compares the printers of `GET /api/printers`, which holds one Onshape group's;
  the relay compares nothing. No path leads from one Onshape group's `serial_end` to
  another's.
- **No record, sync body or printer object holds a whole serial number or an address:**
  S-d line 333 to 356, 426 to 434. The report kept in the sync body (`printer_report.KEEP`)
  holds no network field.
- **Sentry:** `serial_end` is in no field list (S-d line 355 to 356; the Sentry design's
  details line 414 to 415, 445).
- **A removed printer connector's token** verifies and is refused from the record: the
  sync, by S-d step 8. What the documents do not state is the other routes and the other
  relay (F8), and that the token of an earlier pairing stays refused after the same
  computer pairs again (F3). A job's download address handed out before the removal:
  say that it stops answering when the job ends `printer_removed`.

## Do the required orderings cover the failures found?

No. The table at S-d line 287 to 298 lacks an ordering for F1 (it lists one that cannot
happen as written), F2, F3, F4, F5, F7, F8, F10 and F11. Each finding above names the
ordering to add. The ending every test asserts (line 283 to 285) needs F7's exact
guarantee in place of "no print started on a removed printer", and should add: no printer
on the printer connector without a record, and no record `removing` once the printer
connector has been heard from or removed.
