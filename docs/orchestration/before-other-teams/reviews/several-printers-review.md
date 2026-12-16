# Adversarial review: several printers

A working file. Reviewed: [the design](../../../specs/2026-12-15-several-printers-design.md)
("the spec", 362 lines) and
[the design's details](../../../specs/2026-12-15-several-printers-design-details.md) ("the
details", 451 lines), against the code in this worktree, the contracts,
[the architecture](../../../architecture.md), [the owner's feedback](../owner-feedback.md)
and [the writers' brief](../spec-writers-brief.md). Nothing was run; the code was read.

Severities: **must fix** before the owner reads the spec; **should fix**; **note**.
Counts: 6 must fix, 14 should fix, 11 notes.

## Must fix

### M1. The spec says the three values rest "nowhere on the server"; its own table and the code say the serial number and the IP address rest in the log bucket for 90 days

- Spec lines 42-43: "Those three rest on the printer connector and nowhere on the server."
  Spec lines 247-248: "It keeps 'never logged, never stored' for the access code and adds
  the serial number to it." Details line 413: the adversary is "Whoever reads the state
  bucket or the log".
- Spec line 239 (same document) says the printer's own messages are kept whole in the log
  bucket and "carry the serial number where the printer writes it". Details line 273 adds
  `printer` (the id) to every `printer_messages` entry. So the log bucket holds, side by
  side, each printer's id and its whole serial number: the reader of the log gets the very
  mapping the design removes from the state bucket.
- The IP address is worse, and the spec does not admit it. Spec line 239 says "Lines name
  the printer by its id, never by a typed value." The connector's events carry the address
  by name today and the details keep them, adding only `printer`:
  `delivery/relay/penguin_delivery_relay/telemetry.py:138`
  `'printer_connecting': _row('info', True, attempt=INT, printer_address=TEXT, found_by=...{'typed', ..., 'entered', ...})`,
  line 207 `printer_followed` (`from`, `to`), line 210 `printer_follow_refused`
  (`address`), line 201 `printer_probe` (`address_now`, `address_then`). After an addition
  the first `printer_connecting` line holds the typed address. The printer's own messages
  also carry network values (`delivery/simulator/scenarios/README.md:129-143`: "network
  masks, hardware and e-mail addresses ... every address"). The details' rule (line 275)
  replaces only "each printer's access code and its whole serial", never the address.
- Also on the server all the time, not "in passing": the relay's memory holds the IP
  address and 7 of the serial number's 15 characters (`serial_mark`), and gives the address
  and the last four to every page of the group. The spec says this in its table (line 238)
  but its "Security rules" paragraph says the serial number "leaves ... the relay's memory".
- **Fix.** State the truth in one place and make every other sentence agree with it:
  the access code rests nowhere on the server; the serial number and the IP address leave
  the state bucket; the log bucket still holds the whole serial number (printer messages)
  and the IP address (connector events and printer messages) for 90 days, and the relay's
  memory holds the address and the serial number's mark. Then either (a) strip the address
  from the connector's event lines and say the printer messages are the one exception, or
  (b) keep them and say so. Which of the two is the owner's to choose: his words were that
  the three "do not live on the server", and section 4 of his feedback lets "everything"
  go to R2 for calibration runs. That is a trade-off between his two statements and it
  needs its own section with backing (what each line is used for in a calibration run, what
  a reader of the log bucket learns, who can read the log bucket: architecture lines
  508-518). Correct the adversary row in the details to say what the reader of the log still
  gets.

### M2. An addition is not safe across a deploy or a restart of the relay; "the user does not notice" is not shown

Spec lines 219-221; details lines 98-101, 155-162, 213-216, 127-128, 270.

The printer's id is made by the relay at `add_printer`, the record is written "on
`applied`", the connector forgets any printer absent from the answer's `printers`, and an
addition "is final at its first try". Put a restart of the relay (or the second front
server of a deploy's overlap, whose relay has its own memory) between the connector
collecting the addition and the relay taking its result, a window of up to 35 s (15 s
serial check plus 20 s first status):

1. The connector has added the printer under id P1 and written its settings file.
2. The relay that answers its next sync holds no addition and no record of P1. It drops the
   result (as `service.py:2819-2833` does for a change it does not hold) and its `printers`
   lacks P1, so the connector forgets P1's serial number, IP address and access code.
3. The tab sends the addition again. If that resend arrives before step 2's sync, the
   connector still holds the serial under P1 and answers `already_added` with `existing`
   P1, which the relay has no record of. That result is final, the tab forgets what was
   typed, the screen says "already has this printer, as" an unknown name, and one sync
   later the connector forgets the printer. The user must type all three again, and was told
   something false.
4. If the tab is closed, the printer was added, checked, and silently removed.

Even with no restart the order is unsafe as written: the answer to the very sync that
reports `applied` must already list P1, and nothing says the record's write is finished
(or what happens when the state bucket refuses it) before that answer is built.

Today's connection change survives the same loss only because applying it twice is
harmless. An addition is not that.

**Fix.** In the details: (a) a resend carries the same addition id and yields the same
printer id (give the printer id to the tab in the `202`, or derive it from the addition
id); (b) the connector answers a repeated addition id for the printer it added under that
id with `applied`, never `already_added`; (c) a relay that receives `applied` for an
addition it holds only through a resend writes the record; (d) the answer's `printers`
includes the id of every addition held and not ended, and the record is written before the
`applied` sync is answered, a refused write being tried again at the next sync; (e) the
connector does not forget a printer whose addition result the relay has not yet taken.
Name the test: both halves together, the relay replaced between collection and result, in
both orders of resend and sync. In the spec, keep the claim only if the details make it
true.

### M3. Forgetting on absence can destroy the only copy of a printer's access code

Details lines 127-128 ("A printer absent from the answer's `printers` is forgotten"), line
270 ("`printers` ... always present"), lines 224-229 (the upgrade's records written at
`start()`), lines 240-243.

Under this design the connector's settings file is the only place the three values exist.
The rule deletes them whenever one answer lists fewer printers than the connector holds.
Cases where that answer is wrong, not a removal:

- the upgrade's write of the printer record failed or has not happened yet (the state
  bucket refused it at `start()`), and the restarted connector's first sync gets
  `printers: []`: the owner's one printer is forgotten at the moment of the upgrade, and the
  spec's promise (lines 272-274, "it keeps the printer's serial number, IP address and
  access code") is broken;
- the relay has not yet read the group's records after a start (the code has a notion of
  this, `_all_read`, `service.py:659`), or a listing of the bucket failed;
- a rollback after the paired-printer record was removed (see S3): the old relay answers
  `403 unpaired` and the connector "forgets its token and every printer";
- a printer record lost or damaged in the bucket.

**Fix.** Forget only on an explicit word. Cheapest sufficient form: the answer carries
`printers` only when the relay has read the group's records from the store since its start
and the read succeeded, and leaves the key out otherwise (the details already say an
answer without the key changes nothing, which contradicts "always present" at line 270);
and for a legacy printer, never forget before an `assign` or an explicit removal. State in
the spec, under "Risks", that the connector's file is the only copy and what a person does
when it is lost (adds the printers again at the printers' screen). Add the tests: an answer
without the key, an upgrade whose record write was refused.

### M4. Changing printer says nothing of the user's changed settings, of a slice that fails for the other printer, or of the way back

Spec lines 74-82; details lines 45-57.

- "slices the same parts, layout and profile for that printer": a plate configuration also
  holds the settings the user changed in advanced settings. Their bounds depend on the
  printer profile (a layer height allowed for a 0.6 mm nozzle is refused for a 0.2 mm one;
  the shared bounds file exists for exactly this, `contracts/scripts/make_settings_bounds.py`).
  The spec does not say whether they are kept, dropped, or checked, nor what the user reads
  when one is out of bounds for the other printer.
- A slice for the other printer can fail (the details' own assumption row, line 429: "Seen
  for the H2S's four profiles only"). The spec gives no words for that and no way back.
- The way back exists only on the Layout path ("Go back to Shop H2S"), and it vanishes
  "until the user moves an instance or leaves the step" (details line 56). On the "Slice
  for" path the plate's printer has already changed; choosing the first printer again reads,
  by the table's own rule, as "another model or nozzle" and offers a second slice, although
  the first sliced plate is still stored under the two-hour rule (details line 48). The
  owner's case is the reverse of that: the busy printer becomes free and the user goes back.
- **Fix.** Add three sentences to the spec and their shapes to the details: what happens to
  changed settings (recommend: kept when within the other printer's bounds, and the line
  under the menu names each one that is not, with the button opening the Settings step);
  the page keeps the sliced plate of each printer profile it sliced for this plate, so
  going back to a printer already sliced for sends that plate with no slice; a failed slice
  for the other printer shows the Preview step's failure with a link back to the printer
  the plate was sliced for. Name the wizard tests.

### M5. The plate's printer cannot be chosen before the Send step, and its default ignores whether a printer is ever on

Spec lines 55-59; details lines 24-28.

A new plate is laid out and sliced for "the printer this user last sent to in this group,
and otherwise the group's first printer by name". In the case the owner designs for (a
shop H2S and other models at homes, often off), a user who wants the X1C must lay out on
the wrong plate, slice for the wrong printer, reach Send, switch, and slice again; and a
user who never sent gets whichever printer sorts first, "Alex's X1C" before "Shop H2S".
The spec then never says so: there is no sentence telling the reader that the only place
to change the plate's printer is the Send step. The owner did say "sending a print is where
a user says which printer", so the placement is his direction; the cost of the default is
a trade-off a user feels on every plate, and the writer made it silently.

**Fix.** Give it a short owner's choice with backing: the default for a new plate (first by
name; first connected by name; a printer the group marks as its usual one on the printers'
screen), what a user sees and wastes under each, and a recommendation. Say in "While
slicing" that the plate's printer is changed only at the Send step, and what the
configuration's printer profile is for once a group has printers (line 58 implies it is
ignored; the spec for editing a group's configuration needs to hear that).

### M6. The upgrade leaves a send in flight, and writes made during the overlap, unaccounted for

Spec lines 262-279; details lines 224-246.

- **A delivery job in flight at the deploy.** The old connector, mid upload or waiting at
  the start gate, is answered "`200` with no job and no change ... It takes nothing else
  from it" (details lines 236-238). The spec covers only a print already going. It does not
  say what the sender sees for a job that was fetching, uploading or about to start, when
  that job ends, or whether its record blocks Remove afterwards. The standing requirement
  is that a deploy interrupts no user; the owner waived old and new together for the
  connector, not a send that silently never starts. Say what the sender's card reads and
  how the job ends (recommend: the relay ends it with a stated sentence when its connector
  syncs without the ability).
- **The overlap.** The new relay copies the paired-printer record at `start()` and removes
  it after the overlap. The previous front server keeps writing to the paired-printer
  record during the overlap (a last ending, a print stop, the time the printer was lost:
  `service.py:2443`, `2359`, `2835-2848`). Nothing copies those again, so an ending read by
  the previous front server during the overlap is lost. Copy the moved fields again at the
  end of the overlap, before the removal, and test it.
- **Delivery job records without `printer`** are read as "the printer of its group whose
  `connector` equals the record's" (details lines 231-232). That is exactly one only until
  a second printer is added to that connector, and records live a day after a job ends.
  Read such a record as the upgraded printer (the one whose id follows today's rule), or
  write `printer` into each record at the upgrade.
- **The name.** The upgrade names the connector "Printer connector", which gives the
  sentences 'The printer connector "Printer connector" needs a restart ...' and 'The
  printer connector "Printer connector" is offline.' (spec line 271). Choose a default that
  reads as a name (for example the name of the user who paired it and the computer's
  system, both in the record: "Sam Rivera's Windows computer").

## Should fix

- **S1. Sentry can receive the three values.** Spec line 344 asks the Sentry design only
  that a printer be named by its id. The values pass through the front server's process in
  a request body and in local variables. Sentry's Python integration attaches request
  bodies and the local variables of each frame to an error by default (believed, from its
  documentation, not seen here). The Sentry spec speaks of serial numbers in fields, not of
  bodies or frame variables. Ask it, under "What this design needs from the others", that
  no request body and no frame variable of the addition and connection change routes
  reaches Sentry, with a test that plants a made-up access code.
- **S2. Waiting 10 minutes for an offline connector keeps the three values in the server's
  memory for convenience only** (spec line 171, details line 341). The person adding a
  printer stands at it, beside the connector's computer. Refusing at once when the
  connector is known offline ("Start the printer connector, then press Add printer again";
  the tab keeps the fields) removes a state, a resend and ten minutes of an access code in
  memory. If the wait stays, say why it is worth that. Either way it is a cost the owner
  should see.
- **S3. A rollback after the paired-printer record is removed** leaves the group with no
  printer and, by `403 unpaired`, a connector that forgets everything (details line 332
  covers the connector's body only). Keep the paired-printer record, without its serial
  number, until the retirement of the old route, or state that a rollback past the overlap
  needs the printers added again.
- **S4. Name uniqueness cannot rest on the conditional write** (details lines 96-97:
  "checked again by the conditional write that creates the record"). Each record's path is
  its id, so `if_absent` on two different ids never sees two equal names; two front servers
  in a deploy's overlap can each accept one. Either add one index object per group written
  conditionally, or say plainly that names are unique by a check in one process and that a
  duplicate made during a deploy is shown as it is (the cheaper answer: the id, not the
  name, is the identifier).
- **S5. The free-printer line ignores the filament.** Spec lines 69-72 and details lines
  62-63 call a printer one that "takes this plate as it is" by model and nozzle alone. The
  printer object already carries `for_plate` for a plate (details line 284), which holds the
  refusal for a nozzle and the filament sources. Offer the line only for a printer whose
  `for_plate` has no refusal, or the line sends a user to a printer loaded with another
  filament.
- **S6. A greyed entry with no remedy.** "Structural is not set up for Alex's X1C." (spec
  line 82) cannot be chosen and says nothing to do. The error report's rules ask for what
  to do next. Add the sentence and where it leads (the configuration area's profile screen,
  owned by the group profiles design).
- **S7. Spec and details disagree on how long the typed fields are kept.** Spec lines
  173-174: until "the printer is added or the 10 minutes end", so that a mistyped IP
  address does not cost the access code again. Details lines 98-101: until "the addition's
  final result", and every result is final (line 161). Under the details a rejected IP
  address clears the access code. Make the details follow the spec.
- **S8. The required tests contradict the design.** Details lines 354-356 and 375-377 ask
  that no line hold a made-up serial number and that a serial typed in Chromium reach "only
  the connector's settings file (none in the log folder ...)". The printer messages in the
  log folder hold the whole serial by design. State the exception in the test (searched
  everywhere but the `printer_messages` lines), or the builder will either break the
  calibration evidence or weaken the search silently.
- **S9. Where the connector checks an addition is not said.** Additions are taken "one at a
  time" (details line 175), each up to 35 s, and the sync is one for the connector (line
  131). If the check runs in the sync's loop, a print stop or a start gate of another
  printer waits behind it. Require the check off the sync loop and name the test (a print
  stop for printer A answered while printer B's addition is being checked).
- **S10. Remove can be held for ever.** Remove is off while a delivery job on the printer
  has not ended (spec lines 204-206). A connector at a home that never comes back leaves
  its live job unended. Say how such a job ends or let Remove of the connector end it with
  a second question. Not verified in the code how a silent connector's job ends today;
  `delivery.unpair_while_printing` (`service.py:3270`) is the present rule.
- **S11. The body leans on "as today" where the reader was not there.** "today's four amber
  lines" (line 88), "Today's nine cases and their texts" (line 202), "as they are today"
  (line 127), "The pairing form and Unpair leave the printer details" (lines 128-129),
  "moved here from the printer details" (line 177), "as for Unpair today" (line 207), "as it
  does for a change of the access code today" (line 220). The brief asks for the design as
  it is to be, with today's state only in "Differences from the code as built". State each
  behaviour or link the section of the guide that owns it; move "leave" and "moved" to the
  differences.
- **S12. Length: 362 lines against 200 to 300.** To cut or move to the details: the outcome
  table of adding a printer down to three rows in the spec (added, a typing mistake caught
  with one example, connector offline), the rest to the details (about 8 lines); "The
  printer connector's own computer" into two sentences under adding a printer connector
  (6); the two-users bullet down to its first sentence (5); the mermaid diagram or the
  table of what is kept where, not both (8); "The moment this ships" pages paragraph to the
  details (4); the risks "The log's size" and the threads figure to the details (5); the
  icon's screen-reader sentence and the longest-word argument to the details (4); the last
  bullet of "Differences" (guides to rewrite) is in the details already (2). M1, M4 and M5
  add text, so cut harder.
- **S13. An unmarked belief about the printer.** Spec line 291: sends through two connectors
  "would meet the printer's own refusal of a second print". The details' table has the
  logins row (line 428, believed, not tested) but no row for the refusal. Add the row with
  what follows if it is wrong (a second print command during a print), and mark the
  sentence in the spec as believed. The relay does hold the last four characters and the
  model's mark of every connected printer, so it could warn when two printers of a group
  share them; say whether it does.
- **S14. The old route's retirement is a step someone must remember** (details lines
  245-246: retired "in the first release after the log shows no request to it for 7
  days"). Put it in the plan's Known future work as an entry with its condition, as the
  repository's rule for deferred work says, and name what reports the count.

## Notes

- **N1.** Details lines 195-199 say `_changes` is keyed by `(group, connector)` today. It is
  keyed by the group alone: `service.py:2938` `self._changes[asker.group] = made`.
- **N2.** Details do not say the relay drops an addition's `values` at collection, as it does
  for a change today (`service.py:2806` `change.values = None`). Say so, so that "at most
  10 minutes" means "until collected, at most 10 minutes".
- **N3.** Today the sync answer's connection change carries the whole serial from the relay
  (`connection_change.py:112` `'printer': self.serial`). The details' new shape
  (`"printer"` the id) removes it; say that the connector checks against the serial in its
  own settings file, so the builder does not keep the old key.
- **N4.** The connector's own name is in no contract change, yet its screen says "Paired with
  PenguinSlicer as "Alex's house"" (spec line 191). Add it to the answer that gives the
  token and to the sync answer (for a rename).
- **N5.** What the connector does after `403 unpaired` is not said: the spec says it "says on
  its own screen that it was removed" (line 185); `run` with no token offers a pairing code
  (details line 108). Today it stops. State which.
- **N6.** `pair --fresh` "accepted and ignored" (details line 110) is a flag kept with no end.
  Remove it; one connector exists and the guide is rewritten in the same work.
- **N7.** Error sentences that do not fit every case they are used for:
  `delivery.record_changed` says "renamed this printer" for a connector too;
  `delivery.name_invalid`'s remedy "Type a shorter name." is wrong for an empty name or a
  refused character; "Printers can be set up again in a moment." (details line 329) names
  nobody who does anything.
- **N8.** The result sentences name the IP address ("The printer at 192.168.1.40 rejected
  ..."). The value exists only in the tab that typed it; an addition as the server gives it
  has "never a value" (details line 309). Say what the screen reads after a reload, or for
  another user looking at the same addition.
- **N9.** Whether adding, renaming and removing printers appear in the record of who changed
  what (owned by the design for editing a group's configuration) is not said. The printers'
  screen "does not go through the configuration's save" (details line 91). State what is
  needed from that design, or that there is no such record for printers beyond
  `added_by`.
- **N10.** A user of the group can make a connector at another person's home try any address
  and learn whether something answers there and the last four of another printer's serial
  (`address_silent`, `not_accepting`, `other_serial_end`). The same holds today for a
  connection change, and the adversary is a user of the same group, so no mechanism is
  asked for. One sentence under "who can see it" would be honest, since the homes are new.
- **N11.** The mermaid diagram's nodes say "Connector's settings file" and "serial"; the
  spec's terms are "printer connector" and "serial number". "Lay out for" keeps its link
  back only until the user moves one instance (details line 56); a user who nudges one part
  loses the earlier layout. Consider keeping the link until the plate is sliced.

## Statements about today's code that were checked and hold

- A second pairing is refused (`service.py:3143`, `_already_paired`).
- The paired-printer record holds the whole serial (`service.py:2705-2706`), and each sync
  names it (`printer.serial`).
- `address_entered` holds who and when, never the address (`service.py:2814`).
- A connection change is held in memory only, with one resend by the tab
  (`contracts/wizard-front-server.md:2413-2419`), for 10 minutes
  (`connection_change_hold_s`).
- The printer's id today is made of group, connector and `paired_at` (`outage.py:231-235`).
- The fault tables and the model's name read only the serial's first three characters
  (`faults.py:127`, `printer_reading.py:306`), so `model_mark` is enough.
- Nine cases today: eight of the connector's and `connector_offline` (`outage.py:19-23`).
- The sync body's bound: 65,536 + 9 × 53,248 = 544,768.

## Dispositions: the standing lenses

1. **Identity and entities.** The spec has the section, with entity, identifier, lifetime
   and rename. Findings: M2 (the printer id is not stable across a resend of one addition),
   M6 (a record without `printer` resolved by the connector, which stops being unique), S4
   (the name treated as unique by a mechanism that cannot hold it). The upgraded printer's
   derived id is documented and no rule derives an id afterwards: checked, sound.
2. **Single source of knowledge.** Findings: S7 (the tab's rule in two files, differing).
   Checked: plate sizes come from the catalog's selection and no second table is made; the
   placement check reuses the shared plates; the retry figures are not copied. The
   connector's settings file as the one home of the three values is the design's point,
   and M3 is its cost.
3. **State and caching.** Findings: M2 and M3 (state in memory and a destructive rule read
   from one answer), M6 (writes during the overlap lost), S4 (uniqueness across objects),
   S14 (a remembered step). Checked: the spec says for each kind of state where it lives
   and what a restart does; records use conditional writes and a `revision`.
4. **Config, secrets, environment.** No new secret and no new environment value; the new
   limits are relay settings with figures. Pass, with S2 (the access code's time in
   memory) as the one concern.
5. **Layering and placement.** Checked: the relay owns printers and connectors, the page
   owns the fit check, the catalog owns the profile selection, the configuration area's
   frame is asked for and not designed. Findings: N9 (the record of changes), M5 (what the
   configuration's printer profile is for is left between two specs).
6. **Succession.** The details list what retires (the paired-printer record, two routes,
   two codes, the prompts) and the narrative sweep. Findings: S14, N6, S3.
7. **Vocabulary.** Shared words are used as the brief lists them; "not connected" and
   "offline" are defined and kept apart. Findings: N7, N11, the upgrade's name in M6. No
   "student", "mentor" or "team" in any sentence a user reads; no contraction found.
8. **Security invariants.** The spec names the rules it touches. Findings: M1 (the claim is
   wider than the design), S1 (Sentry), S2, S8. Checked: the access code is replaced by the
   connector before anything is passed on; the front server validates the body's shape
   before the relay; names refuse control and direction characters, which also covers the
   connector's terminal; the serial check before the access code is kept for an addition.
9. **Proportionality.** Checked each mechanism against the details' adversary table: none
   defends against the owner or a user of the same group, and option 2 of the owner's
   choice is correctly described as a guard against a slip and not recommended. Findings:
   S2 (a 10-minute hold that a refusal would replace), S4 (recommend the cheaper answer),
   M3 (forgetting on absence is stricter than its adversary needs). Costs the hand-off must
   name: one restart of the connector by the owner; the limits of 20, 10 and 5; the old
   route's retirement.

## Dispositions: the brief's checks

- **Statements about today's code:** checked above; one wrong (N1).
- **Assumptions about outside systems:** the details' table marks each seen or believed;
  missing S13; S1 rests on Sentry's documentation, not on an observation.
- **Failure modes:** restart and deploy M2, M3, M6, S3; two users S4; connector off S2,
  S10; a request repeated M2; hostile input checked under lens 8; left behind halfway M2,
  M6.
- **The owner's direction:** configuration is off the main screen and reached from the
  configuration area; every user is an administrator; adding is typing the three values
  and naming the connector; no old and new together for the connector. Departures: M1 (the
  three values and the server), M5 (the cost of choosing only at Send).
- **Ownership:** the spec designs only its own; needs are stated for five specs. Gaps: S1,
  N9, M5.
- **The spec as a document:** no command, route, function or setting name found in the
  spec. Length S12. An owner's choice made silently: M5, and the choice inside M1 and S2.

## Dispositions: the lenses for a document a person reads (the spec file)

- **Lens 1, the set agrees with itself.** Findings: M1 (lines 42-43 and 247-248 against line
  239 and line 238), S7 (spec lines 173-174 against details lines 98-101), details line 270
  against lines 127-128 (M3).
- **Lens 2, nothing assumed.** Findings: S11 ("today's four amber lines", "Today's nine
  cases", "the two-hour rule" is not used in the spec but "how long the sliced plate is
  kept" is, undefined; "last ending", "print stop", "sync" and "relay" are used without a
  definition at lines 44, 219 and 229). Add each to the terms paragraph in one sentence.
- **Lens 3, the facts that matter.** Findings: S12 lists what supports no decision in the
  spec. A conclusion without its fact: "so the user does not notice" (line 221, M2); "about
  fifty fit" (line 296) has no statement of what was measured.
- **Lens 4, each thing explained once.** Pass: the configuration area, the profile
  selection and the words for other models are each left to their owning spec with a link;
  no mechanism of another spec is restated.
