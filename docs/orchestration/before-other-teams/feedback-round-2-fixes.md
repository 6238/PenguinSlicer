# Feedback round 2: the fixes applied from the two reviews

Written Tue 2026-12-15 21:17 PT (the container's clock; the documents date the feedback
Wed 2026-12-16). Applies [the review of the whole set](reviews/feedback-round-2-whole-set-review.md)
and [the review of the protocol](reviews/feedback-round-2-protocol-review.md) under the
orchestrator's rulings A to G. Short names as in the reviews: **S**, **S-d** several printers
and its details; **O**, **O-d** other Bambu Lab models; **C**, **C-d** the wider profile
catalog; **G**, **G-d** Onshape group profiles; **E**, **E-d** editing an Onshape group's
configuration; **Y**, **Y-d** Sentry; **top** the plan for before other Onshape groups. S was
rewritten whole (Write), every other file edited in place.

## The whole-set review, finding by finding

1. Ruling A applied. S "What is kept where": the log bucket row and one paragraph say the log
   bucket is the one place a whole serial number or IP address rests, by the owner's decision
   (section 4, backlog entry "Keeping fewer printer messages"); history, Sentry, state bucket,
   records and page hold none. top "Short answer", "What holds for every design" (bullet on
   less information), "Several printers" paragraph and "Today" paragraph made consistent; no
   sentence says "neither on the server" any more. Ruling 12 rewritten. No owner's-choice
   section, per ruling A.
2. Ruling C. "Supported" defined once in O's Terms (with "not yet seen"); S's Terms and C's
   rows link to it; S-d states `supported(printer)` once (nozzle `null` supported). A printer
   whose nozzle is not known is supported, greyed, counted as not free by the icon (S icon
   section, S-d icon rules). Ruling 8 updated.
3. Not changed, by ruling B: E keeps "The plate now uses PLA · Standard." where it says this
   work does not change it. The plan's backlog entry "The word check refusing "plate"" now
   names that sentence and says the plate-clear line stays; its claim narrowed to sentences
   the specs add or change. New ruling 20.
4. S "Removing a printer": a table of three endings (not started, starting, printing); S-d
   `delivery.printer_removed` gives the three sentences by the job's record at the removal.
5. S new paragraph "When a plate's target goes" (Layout step sentence naming the remover, or
   the nozzle sentence; Send step "... is chosen in its place." then the usual change); S-d
   "A stored plate" holds the sentences and the poll that triggers them.
6. S "Removing a printer connector": the record of removal is kept until that computer pairs
   again, so it is told however late; only a computer that never runs it again keeps the
   values. S-d rule 9 and the figures table (no time limit; the 90 days are gone).
7. S requirement "A removal never undoes a later addition or pairing"; S-d rules 8 and 9 (a
   `403` acted on only for the token held now; `403 removed` only for the removed pairing's
   token); ordering "removed, paired again, a printer added, then the old token's answer".
8. S requirement reworded: an addition ends added or not added in both places, never half;
   a removal always completes. Same as protocol F9.
9. O "When things fail": after a deploy nothing changes, standing is worked out from the
   record's model; O-d `model_standing` never `null`, with a test. Same as F25.
10. O "What PenguinSlicer cannot read": the believed model's printer-details sentence removed.
11. S "When a plate's target goes" ends with the case of no supported printer; S-d gives the
    Send step's line "No printer of this group can be sent to." with the link Printers.
12. top: "the Layout step and the Send step are where a user says which printer"; "says which
    printer on the Layout step or at the Send step"; "of which this design keeps only the last
    four characters in the state bucket".
13. "Can be chosen" in both tables; O gains the row "No printer profile: outside the profile
    catalog, or not offered" linking to C's rows; S's row renamed the same.
14. C's row now reads "Nozzle not known (supported; no report has named it yet)"; S says when
    the state holds (the printer carried over at the upgrade until its printer connector
    reports, or a model whose report carries none).
15. S: the removal question adds "Alex Chen's print on it keeps printing, and PenguinSlicer
    stops following it." when a print is going; the connector's question adds one per print.
16. O risk "Serial prefixes" reworded: "A printer whose serial prefix is not in the table
    depends on its answer to the model question".
17. S "Security rules" folded into the "one place" paragraph as the rule as it is, no "grows".
18. E "The configuration button" and "A plate that is open...": the glyph's history left the
    body; E Differences now says what the glyph does today.
19. "Sam Rivera removed Garage H2S. PenguinSlicer no longer follows this print." in S and S-d.
20. "The printer connector "Shop" did not finish adding Garage H2S within 10 minutes." "Press
    Add printer again." in S's outcomes table and S-d's results.
21. "Alex's X1C · Not for G-Flex PETG" in S and S-d.
22. S Printing line: "Shop H2S can take a new print once this one ends. PenguinSlicer does not
    queue prints."; S and S-d: "The print did not start. The printer connector needs a restart
    to take PenguinSlicer's update."; E: "This group no longer slices for a Bambu Lab X1 Carbon
    with a 0.4 mm nozzle."
23. S and O: a second sentence for the disagreement, "PenguinSlicer cannot tell which Bambu Lab
    model Garage printer is."
24. "Process setting" defined in C's Terms and G's Terms for one value; G's prose, G-d and G's
    Differences use it; G says the tab **Print settings** holds the process settings. The
    screens' "print settings" still names a process profile.
25. "The printers' screen" in S, C, C-d, E (the section's on-screen name Printers kept in
    tables and button labels); "the plate's target" in S, C, E, G; "the people who run
    PenguinSlicer" in C, E, top, O-d; "IP address" in S, E, O, Y, top; "printer connector" at
    top:147. Ruling 22 records the names.
26. Y: "standing failure" became "repeating failure" (Y, Y-d, top), its mark "seen" became
    "observed"; O's "offered for slicing" became "can be sliced for"; O's "the page offers no
    Send" sentence is gone (finding 9).
27. Not changed: the report it names, [feedback-round-2-applied.md](feedback-round-2-applied.md),
    is outside the files this pass may edit. It is wrong in two places: the plate-clear line was
    not renamed "bed-clear line", and the H2S's answer to the model question is recorded as seen
    once (Sun 2026-12-13), not "never yet seen". Nobody should apply those two lines again.
28. Ruling 2 says 234 catalog filaments (233 from Orca and G-Flex PETG).
29. Not changed: outside these documents (the contract's Rules; step 2 of the owner's "To do at
    go").
30. O's two-nozzle line: "Garage H2D has two nozzles, and PenguinSlicer does not slice for or
    send to printers with two nozzles yet."
31. O "The P2S is slicing only...": a two-nozzle printer's messages go to the log bucket like
    any printer's, within its own day's ceiling.
32. S-d "A connector without several_printers": a print whose job already ended is read as a
    print seen at the printer, with no sender.
33. S risk "The log's size": the count is in memory, starts again at each deploy, and the line
    says since when; S-d `counted_since`. Same as F27(b).
34. S printers' screen: "the printer's own screen shows both, and the printer connector's screen
    shows the IP address."
35. S risk: "Where the H2S's screen shows its serial number, IP address and access code is seen."
36. O option 2: "A user reads Bambu Lab's sentence for the fault beside the code."
37. C: "so the note's idea 10 is not taken" removed; Y: the fourth kind of request line now a
    short parenthesis with its reason.
38. top: "students" became "people of FRC Team 6238" (three places).
39. top "The six designs" opens with one sentence: each "What the design must settle" is settled
    in that design's spec.
40. G: the figures say they count files (more than the 1,997 filament profiles, since files
    others inherit from count too) and add the X2D's 180 files with four variants, from the
    group profiles review's count.

Lens notes without a number: Y's "early warning" and "not yet seen" are defined in Y's Terms
(lens 2). No document map was added (lens 4): the top document's list "The specs" stays the
nearest; adding one is a change of the set's front door, left to the orchestrator.

## The protocol review, finding by finding

- **F1.** The page makes the addition id at the press and sends it with every repeat; the
  printer id is made from it (SHA-256 of `<group> <addition>`), so a lost `202` and a repeat
  reach one record (S-d rule 1, the printers' screen, the entities, the contract rows); ordering
  added.
- **F2.** S-d rules 2, 3 and 6: hand-outs only while the record is `adding` (read from the
  store); the connector never writes an id it was told to forget and abandons the check; the
  relay settles `removing` only after a sync with no `checking` entry for it (new sync body
  field `checking`). Orderings added (by Remove and by expiry; values held by the other relay).
- **F3.** S-d rule 8: `pair` forgets every printer; any `403` to the token held now clears the
  printers; rule 9: the removed record never blocks an offer or pairing under the same id,
  the earlier token stays refused; the 90 days are gone; S says the one case left (a computer
  that never runs it again). Orderings added (pair before contact, into the same and another
  Onshape group; paired again then the old token).
- **F4.** S-d rule 9 writes a removed connector's printers' records straight to `ended`;
  `removing` and `ended` count toward no name and no limit (the printers' screen, Names).
- **F5.** `asked_at` rests in the record; expiry and completion are conditional writes on one
  marker; the page's result is the record's (rules 1, 4, 5); ordering added in both orders.
- **F6.** Three endings (S table, S-d `delivery.printer_removed` with `detail`).
- **F7.** S requirement "No start after a removal" says exactly what holds; S-d: the gate reads
  the record from the store; a connector told to forget sends no start, yes in hand or not; a
  start sent before goes on, the sender reads the `starting` ending. Orderings added.
- **F8.** S-d: every check reads the store, the `paired_connector` memory shortcut not used for
  these records; orderings added for a send at relay B, a held sync at B, the other routes with
  the removed token at B, one addition handed out by both relays, `rejected` at the other relay
  (results written into the record).
- **F9.** S requirement reworded (same as whole-set 8).
- **F10.** `remove_connector` names the pairing (`paired.at`); a repeat naming an earlier one
  answers `200` and changes nothing (S-d rule 9, contract row); ordering added.
- **F11.** S-d rule 10: one writer of the settings file; ordering added.
- **F12.** S-d rule 11: the connector's screen lists the orphan with "Run pair to start again,
  or add it on the page.", the line `printer_unknown_to_relay` and a Sentry error by printer id
  (added to Y-d's table).
- **F13.** S and S-d: `delivery.stop_after_removal`, "Sam Rivera removed Garage H2S before the
  stop reached it." "Stop the print on the printer's screen."; ordering added.
- **F14.** S-d rule 6: a report for a printer whose record is not `added` writes no record and
  shows nowhere; its messages still go to the log bucket, counted under the connector's key.
- **F15.** S: a send from a stale tab is refused "Sam Rivera removed Garage H2S. Choose another
  printer, then send." and the menu drops it; S-d `delivery.printer_was_removed`, `removed` in
  `GET /api/printers`, the two-front-servers row.
- **F16.** S-d History: the entry id is made from the record and the change, so the writer
  writes once; `history_written` marks the record and the relay retries until set; a
  connector's removal is one entry; removing a printer still `adding` writes one; E-d's
  function takes the entry id. Ordering added.
- **F17.** "remove" taken out of both `404` rows; removals answer `200`.
- **F18.** S-d "What `GET /api/printers` lists": `printers` holds `added` only; `additions`
  holds `adding` and recent results; `removed` for the sentences.
- **F19.** S-d rule 4: only the record's own connector completes it; another's listing is logged.
- **F20.** S-d: a refused removal is `StoreUnavailable` with the service's two sentences; the
  printer leaves the page once the server answered (S says so too).
- **F21.** S-d: a result shows in the asking tab until it closes and to every user for 10
  minutes *proposed*, from the record.
- **F22.** S: "Files already on the printer stay there."; S-d rule 6 drops the `remove` list.
- **F23.** One definition (O), one function (S-d); `GET /api/printer` chooses by standing alone.
- **F24.** S-d states mapping names every `state` of the contract (`not_heard_from` with its
  built line, `not_understood`, the printing states) with a table test that fails on an
  unmapped one.
- **F25.** Same as whole-set 9.
- **F26.** C-d rule 1 split (`model_not_known`); the hedge replaced: the relay adds "Bambu Lab "
  once when it writes the record; S-d says the connector sends the short form.
- **F27.** S-d: messages under any id without an `added` record count under the connector's
  key; the line gains `counted_since`; the test adds an id with no record and a count after a
  new relay; the line is fixed in the relay-caller contract changes, no longer *proposed*.
- **F28.** O and O-d: for a two-nozzle model the mail records interest for the backlog entry,
  no calibration run; C's catalog size says it is a bound counted with those models; O says
  fault table 094 (the H2D's) serves no supported model.
- **F29.** One shape: `connector_name` in E-d and S-d.
- **F30.** All five places now read seen once on the H2S (Sun 2026-12-13, the hosted log) and
  believed for other models (S-d assumptions table and simulated printer; O-d model identity,
  scenarios' key, assumptions table); O-d's family table gains the model question row.
- **F31.** `other_serial_end` removed from Y-d; S-d says `delivery.not_paired` is for an Onshape
  group with no printer at all, and `pending` stays a connection change's result word.
- **F32.** S-d: a printer with `serial_end` `null` shows no "Serial number ending", the warning
  cannot compare it, and removing and adding it gives it one.
- **F33.** S and S-d: the warning after "Added" appears once the model is known.
- **F34.** S-d: `take_up` is the overlap's own mechanism, not a rollback.
- **F35.** Covered by F2 and F3.
- **F36.** S-d: no refusal of an addition holds any part of a typed value; the planted-values
  test plants them in refused additions too.
- **F37.** S-d: the retired record's removal is retried each tick with the line
  `paired_printer_record_removed`, and a test has the store refuse it once.
- **F38.** Ruling A decides the scope. S-d: those lines (including the believed model's note
  with `sn`) go to the log files only, never printed to the service's output; `sn` is not caught
  by the withholding of `serial`, which is why; a front server test searches the printed output
  for a planted serial number and IP address. S's log bucket row says the printer connector's
  lines name the IP address tried.
- **F39.** S's Sentry row: names "which nothing checks"; Y: a name could hold a serial number or
  IP address; nothing checks them, as nothing limits a user inside an Onshape group.
- **F40.** S: the rule is about the printer's IP address on its own network; the relay's lines
  keep the public address of a printer connector's request, as today.

## The rules chosen under D

Where the review proposed a rule it is taken. Where it proposed none, the simplest rule that
makes the requirement hold was chosen:

- **Printer id from the addition id** (F1): one store write, no index; a repeat names one record.
- **Ended records kept 24 hours** *proposed* (F1, F15): a record that ends keeps only its id,
  addition, name, connector, remover and result, so a late repeat of an addition (the tab
  repeats for at most 10 minutes) cannot re-create it, and a stale tab's send can name who
  removed the printer.
- **Expiry writes `removing`, not a final state** (F5): if the printer connector did add the
  printer, the `forget` that follows makes both sides end without it.
- **A failed result also goes to `removing`** (F8): harmless, and it settles at once.
- **Any `403` to the token held now clears every printer** (F3c): no case where a refused
  printer connector keeps values; a `403` to an older token is ignored (finding 7).
- **The removed connector record has no time limit** (finding 6): it goes only when the same
  id pairs again.
- **The removal of a connector names the pairing** by its `paired.at` (F10).
- **History entry id made from the record and the change** (F16), with a retry mark.
- **The ending of a removed job is chosen by the job's record at the removal's write** (F6):
  gate not granted, granted and print not seen, print seen.
- **Results shown to every user for 10 minutes** *proposed* (F21).
- **The `checking` field in the sync body** (F2): the simplest way for the relay to know a
  check is in progress before it settles a removal.
- **Orphans** (F12): the connector's screen and `pair`; nothing forgets them automatically,
  since a restored state bucket must not make printer connectors drop real printers.

## For the owner: decisions an editor made that the owner did not

Kept as the design, each safe as a default by the whole-set review unless marked; the
orchestrator puts them to the owner.

- The button "Close configuration" in the configuration area (E).
- Quoted sentences say "this group", as the built page does (the relay's sentences "No printer
  is paired with this group yet." and others, the front server's "You are not in that group.");
  the backlog entry "Renaming "group" to "Onshape group" everywhere else" says the page's words
  stay unless the owner decides otherwise. The whole-set review asked for this to be put to the
  owner.
- A two-nozzle printer's first report still sends one Sentry error and one mail, now worded as
  a record of interest for the backlog entry, not a calibration run (O).
- A two-nozzle printer's messages go to the log bucket like any printer's (O, note 31).
- The Layout step's line of figures drops the built word "plate" ("Shop H2S: 340 × 320 mm")
  (S); goes to the mockup round.
- A removal ends the delivery job and writes no last ending for that printer (S-d).
- The warning of one printer on two printer connectors shows on both printers and after
  "Added", compares the last four characters of the typed serial, and is worked out on the page.
- The P2S is absent everywhere but the configuration area and is sliced for only through a
  printer profile for download.
- The words of every new sentence: the removal question and its print sentence, the three
  endings, the stop sentence, the stale-send sentence, "removed before it was added", the
  "did not finish adding" sentence, the target-gone sentences, "No printer of this group can be
  sent to.", the orphan line on the printer connector's screen. Defaults for the mockup round.
- The line `printer_messages_day`, once an hour per printer, with `counted_since`.
- The last four characters of a serial number never go to Sentry.
- A believed model's line in the printer details was dropped (finding 10), so its caution shows
  only at adding and on the printers' screen.
- The rules under D above, chosen by this pass: ended records for 24 hours, results listed for
  10 minutes, no time limit on a removed connector's record, any `403` to the current token
  clearing the printer connector, `pair` clearing it, removal naming the pairing.
- `GET /api/printer` for pages of before answers for the first printer by name whose standing
  is seen or believed (S-d).

## The checks

`python3 contracts/scripts/check_no_old_name.py` (from ROOT): `ok`, exit 0.
`python3 contracts/scripts/check_user_words.py` (from ROOT): `ok`, exit 0.

`wc -l` of the six specs:

```
   399 docs/specs/2026-12-15-editing-a-groups-configuration-design.md
   400 docs/specs/2026-12-15-group-profiles-design.md
   364 docs/specs/2026-12-15-other-bambu-models-design.md
   400 docs/specs/2026-12-15-sentry-design.md
   400 docs/specs/2026-12-15-several-printers-design.md
   400 docs/specs/2026-12-15-wider-profile-catalog-design.md
```

Every relative link and anchor in the twelve spec files, the top document, the plan and the
rulings file resolves (a script in the scratch folder; 0 missing).

## Second check

Written Tue 2026-12-15 21:34 PT. Applies [the second check](reviews/feedback-round-2-second-check.md)
under the orchestrator's rulings 1 to 7 of that pass, which replace these rules chosen under D
above: "any `403` to the token held now clears every printer", "`pair` clears printers", and
the History mark `history_written`. Rulings 23 to 25 of the rulings file record them; rulings
15 and 16 were rewritten.

1. A bare `403` keeps the token and every printer, says so on the printer connector's screen
   and retries by the retry policy (S-d rule 8); only `403 removed` naming the printer
   connector's own pairing clears that pairing's printers. S's requirement "forgets a printer
   only on an explicit word" and the adversary row agree. Ordering added.
2. `401 repair` is in rule 8: the token is forgotten as built, every printer kept, a pairing
   code shown, the same for a removed and a not-removed printer connector; the answer to the
   next pairing (`kept`, `earlier_removed`, neither) decides (rule 9). S states the cases left:
   a removed printer connector that never reaches PenguinSlicer again, or whose record was lost,
   keeps the values until its folder is deleted; the removal's confirmation says what to do.
   Orderings added (removed, `401`, paired into the same and another Onshape group; `401` never
   removed, paired again, printers kept).
3. Pairing an id whose record is `paired` replaces the pairing and keeps its printers (rule 9,
   `kept`); into another Onshape group the first record stays Offline and the printers are kept
   as unknown; at the first sync of a new pairing, records the printer connector no longer lists
   end `not_on_connector`. S "Pairing the same computer again". Orderings added.
4. A removal is one write; its printers' records, job endings, history entry and the word to
   the printer connector are completed from that record by whichever relay next reads it (rules
   6, 9); S requirement "A removal is one decision, recorded once". Orderings added.
5. Renames are last write wins (ruling 5's simpler choice): no `based_on`, no
   `delivery.record_changed`; the record keeps `renamed_by` and `renamed_at`; S "Two users at
   once". Ordering added.
6. `checking` lists every addition collected and neither reported nor abandoned; any `forget`,
   removal word or change of token abandons every collected addition, and the writer takes none
   collected under an earlier token (rule 3). S requirement "An addition in flight never writes
   an access code after a removal". Orderings added.
7. `asked_at` is written once, at the first request; S says "within 10 minutes of the press";
   the figures row and rule 7 match.
8. Rule 1 reads the record first and answers from it alone; other checks only when it is
   absent. Ordering "a repeat after `applied` with the printer connector offline" added.
9. `additions` lists every record whose `result_at` is within 10 minutes, whatever its state.
10. `history_due` holds the entry (id, user, lines with `old_name`) written with the change,
    cleared once written; records with nothing due get no entry.
11. The stored target keeps the name it last showed (`{"printer", "name"}`), used by the
    aged-out sentence.
12. Rule 6: the gate's grant and the job's ending are both conditional on the job record;
    ordering in both orders added.
13. The top document now says the log bucket holds the whole serial number and IP address, never
    the access code, in the printer's messages and the printer connector's lines (three places).
14. Rows added for rule 7, rule 11 and findings 1 to 6 (and 5, 8, 12).

Notes: 15, the `forgotten` leftover removed. 16, removals answer `{"removed": true|false}` and
the page drops the entry only on `true`. 17, unchanged: a `removed` record left by a computer
that never pairs into that Onshape group again stays, and rule 9 says so; it has no bound, and
none is designed. 18, `pair` refuses while `run` runs (rule 10). 19, the printer connector acts
only on the relay's own JSON body (rule 8).

Ruling 7: S-d's section now says rules 1 to 11 are *proposed*, the builder's to settle, and the
requirements and the table of required orderings are the fixed part; names and shapes between
components are fixed in the contracts at build time (one sentence there, one in the contract
changes, one in S's "How it is verified").

**Open, stated plainly:** a removed printer connector that never reaches PenguinSlicer again, or
whose record the server lost, keeps its printers' serial numbers, IP addresses and access codes
until a person deletes its folder; this is the owner's bias to keep, said in S and in the
removal's confirmation, not closed by design. Nothing else is left open by this pass. The new
default sentences (the bare-`403` screen line, "Garage H2S is no longer on the printer connector
"Shop". Add it again.", the unknown-printer line, the removal confirmation's folder sentence) are
defaults for the mockup round and join the list "For the owner".

Checks after this pass: `check_no_old_name.py` `ok`; `check_user_words.py` `ok`; `wc -l` 399,
400, 364, 400, 400, 400 (editing, group profiles, other models, Sentry, several printers,
catalog); links and anchors 0 missing.
