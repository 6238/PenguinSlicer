# Adversarial review: sending to other Bambu Lab models

Reviewed on Wed 2026-12-16 (Pacific): [the spec](../../../specs/2026-12-15-other-bambu-models-design.md)
(397 lines) and [its details](../../../specs/2026-12-15-other-bambu-models-design-details.md)
(295 lines), against the code in this worktree, the sibling specs of the same date, and the
web. "Spec" below is the `-design.md` file, "details" the `-design-details.md` file.

Counts: 9 must fix before the owner reads it, 14 should fix, 6 notes.

## What was checked on the web, and what it gave

Every result here is believed, not seen: it is a page or a source file, not a printer.

| Claim in the spec or details | Checked how | Result |
|---|---|---|
| Orca 2.4.2 ships fault tables for four prefixes only | GitHub's listing of `resources/hms` at `v2.4.2` | Holds: 093, 094, 22E, 239 |
| The X1 Carbon needs no storage card (`support_print_without_sd`) | `resources/printers/BL-P001.json` at `v2.4.2` | Holds: `true`; no `ftp_folder` |
| ha-bambulab reads signing from `fun` bit `0x20000000` | ha-bambulab `pybambu/const.py` and `models.py`, main | Holds, and it reads `flag3` bit `0x10` when `fun` is empty, which the details drop |
| ha-bambulab claims the P2S "always" needs signing | the same `models.py`, `Features.MQTT_ENCRYPTION_FIRMWARE` | Misread: that feature says the firmware can ask for signing; whether it does is the `fun` bit. No disagreement about the P2S exists in that source |
| The X1E is like the X1 for Developer Mode | the same lines | Not supported: the source says "Do not know if the X1E requires this"; Bambu Lab's post names "X1, P1, A1, and A1 Mini" |
| The card's state has four values, 3 read-only | ha-bambulab `Home_Flag_Values` and `sdcard_status` | ha-bambulab reads two separate bits (present `0x100`, abnormal `0x200`) as missing, normal, abnormal; it has no read-only value |
| X1, P1, A1 start with `file:///sdcard/` (claim, ha-bambulab) | three ha-bambulab files fetched; a web search | Not confirmed: none of the three files holds that address; community posts found by the search disagree for the X1 (the root and `/cache` against `sdcard`) |
| No serial prefix is known for the P2S or H2D Pro | a web search | Contradicted by its summary: a decoder on Bambu Lab's forum gives 22E for the P2S and 239 for the H2D Pro, and Bambu Lab's own wiki page on finding the serial number gives 239 for the H2D Pro. Pages not opened |
| A printer with Developer Mode off is silent to a start | a web search | Community posts show an answer: `project_file`, `result` failed, `reason` "mqtt message verify failed" |
| Developer Mode exists for the P and A series | a forum thread at Tom's Hardware of Sun 2025-06-08 | Holds as a claim: outside Developer Mode the P and A series' commands are refused, reading still works |

Bambu Lab's wiki still refused nothing to the search engine: its summaries quote the
Developer Mode page ("the printer will accept all control commands without verifying their
source", "will not allow the printer to be connected to Bambu Cloud"). The pages were not
fetched here.

## Must fix before the owner reads it

### M1. Standing is a model's in the spec and a family's in the details

- Spec lines 226 to 230: "A model becomes seen once a calibration run shows one whole print
  on it". Spec line 98: "a model PenguinSlicer has not printed on yet".
- Details line 45 puts `standing` on the family row, and line 180: "the family's `standing`
  changes to `seen` once one whole print is read right". Details line 187 lists "each model
  with its standing in words: 'printed on'".

Under the details, one print on a P1P makes the P1S, and one on an A1 mini the A1, read
"printed on", and removes the note from a model nobody printed on. That is a false sentence
to a user, on the page and on the guide page.

Fix: decide which it is and say it in both files. If rows are a family's and standing a
model's (the safer reading, and the one the user's sentence promises), the table holds a
standing for each model, and the spec says in one sentence that a calibration run on one
model corrects the family's rows and marks only that model seen.

### M2. A report with no mark replaces everything held, and the "if wrong" row hides it

- Spec line 162: "A report with no mark is whole, as Orca treats it." Details line 132.
- Details line 30 says of Orca: no `msg` is whole "at LAN mode", and line 268 that Orca's
  merge (`diff2all`) "was not read".
- Details line 267, the assumption's "If wrong": "The merge keeps working on whole reports;
  changes in another form read as unread lines".

That consequence is wrong. If any model sends a partial report without the mark, rule 1
throws away the held report and keeps a fragment: the main state, the nozzle and the
filament sources vanish until the next whole report. Replacing is the unsafe direction and
merging the safe one; today's code already has a safer test of a whole report, whether it
carries the main state (`printer.py`, `_carries_main_state`).

Fix: state the requirement as "nothing held is dropped on a belief": an unmarked report
replaces only when it is shown whole by its content, otherwise it merges; rewrite the "if
wrong" cell honestly; add a fast test of an unmarked fragment.

### M3. On a changes-only printer the filament sources can be stale at the moment of a send

- Spec lines 160 to 165: a change is merged "objects key by key and lists of AMS units and
  slots by their number", and a whole report is asked for only "at each connection, or after
  a change report with no whole report before it".
- Details line 134 to 137: an entry is merged or appended; nothing removes one.
- Details line 268: "If wrong: Slots read as gone until the next whole report".

Two things follow that the spec does not say. A slot emptied or an AMS unplugged is never
removed, and a slot's old material stays under a change that names only the slot, because
keys are only ever added. And the "next whole report" may never come: a connection can last
days. So the Send step can offer, preselect and start from a source that is gone. The "if
wrong" cell states the opposite failure (slots gone) to the likely one (slots kept).

Fix: require a whole report read after the user presses Send and before the start, on every
family whose reports are changes (one request, inside the family's least gap or waiting for
it), and say what the page shows while it waits. Correct the cell.

### M4. The P2S is promised sending with most of its row not known, and no fake

- Spec line 60: P2S "believed", sendable. Spec lines 188 to 195: its reports "not known",
  idle stage "not known", fault prefix "not known".
- Details "Fakes", lines 221 to 232: families `p1`, `a1`, `x1`, `signed_only`; no P2S
  scenario. Its `whole_report_every_s` is "none: the safe figure" (line 51).
- Spec line 296 and details line 265: "The community claims disagree for the P2S", resting
  on a misreading of ha-bambulab (table above).

A believed model here means a row from sources and a hand-written scenario. The P2S has
neither, so nothing in any suite exercises it, yet its user is told "You can send to it".
This is the clearest case of sending promised on a model nobody can test.

Fix: either give the P2S its own standing in words the owner can weigh ("not known: nothing
read about how it reports") inside the owner's choice on models not yet seen, or fill the
row from a named source and add its scenario. Remove the claimed disagreement, and take the
P2S's prefix (22E) and the H2D Pro's (239) from the sources the search found, marked claim.

### M5. Three statements about today's code are wrong, and the least gap cannot hold

- Spec lines 385 to 387: the connector "never asks for a whole report after connecting,
  beyond what the printer library sends by itself". The code asks:
  `printer.py` line 816, `request_report` ("Ask the printer for its whole status document
  now (the library's `pushall`)"), called from `run_loop.py` at lines 1647, 1663, 1895 and
  2100, every `REPORT_REQUEST_SECONDS = 10.0` (line 115) while a delivery job waits on a
  quiet printer. The research note also records that the printer library asks again "after
  60 s without data when asked for a value".
- Spec line 165 and details line 145: a whole report "never more often than
  `whole_report_every_s`", 300 s on a P1. The design binds only its own new request. The
  three existing askers (the run loop's, the library's, the connection check's `PUSHALL`)
  are not named, so a P1 would be asked every 10 s during a wait.
- Details lines 218 to 221 add a `--family` switch whose `p1` sends "only changed keys, a
  whole report only on `pushall`". The simulated printer already does this from a scenario's
  own key: `simulator/printer.py` lines 328 to 330, "`changes`: the whole status only in
  answer to a pushall, and after that only the keys that changed".
- The connector already tracks whether a whole report arrived since the connection
  (`_whole_since_connect`) and already asks the model question at each connection
  (`_ask_model`); the "Differences" sections name neither.

Fix: correct "Differences" in both files; state the requirement as "every request for a
whole report, whoever makes it, goes through one gate that keeps the family's least gap",
with its test; extend the scenario's existing `reports` key instead of a second switch, or
say why a switch is needed beside it.

### M6. The warning with no place breaks the page of the previous version

- Spec lines 257 to 260: an older page "shows the refusals in the error report's own
  sentences" and "ignores the printer object's new field".
- Details line 100: the signed-commands warning is "an entry of `for_plate.warnings` with
  `place` `null` (To be built: today every warning names a place)".
- `wizard/src/printer-model.js` line 110: `const isWarning = (w) => isObject(w) &&
  isPlace(w.place) && isString(w.message);` and line 120: `if (!Array.isArray(v.warnings) ||
  !v.warnings.every(isWarning)) return null;`.

A page of the previous version, open during the deploy, reads the whole verdict on the
plate as unreadable when one warning has no place. So that user loses Send, the refusals and
the preselected source on that printer until the page reloads: a deploy that interrupts a
user, against the plan's standing requirement.

Fix: carry the warning in a new field the older page ignores (a list of warnings about the
printer, beside the sources' warnings), and say so under "Older pages".

### M7. Four disagreements with the sibling specs

- **A model not known.** This spec, lines 109 to 117: the row reads "Download only" and "can
  be chosen"; "You can download the sliced file". Several printers, line 84: such a printer
  "is greyed with 'Waiting to hear the nozzle of Alex's X1C.'", and line 284: "A printer
  whose model is not known cannot be sliced for until it reports one."
- **Two-nozzle models.** This spec, line 115: "PenguinSlicer can slice for a Bambu Lab H2D".
  The wider profile catalog, its risks: "until then those printer profiles are not offered"
  (which nozzle prints a one-filament plate "has not been seen").
- **A model the catalog lacks.** This spec, line 116: "Shop H2C is a Bambu Lab H2C.
  PenguinSlicer cannot slice for this model or send to it yet." The wider profile catalog,
  line 109: "PenguinSlicer cannot slice for a Bambu Lab H2C." Two sentences, two owners.
- **The note to the owner.** This spec, line 217 and details lines 166 to 170: a line
  `printer_model_not_yet_seen`, once a printer for each start of the front server, "one note
  per deploy". Sentry's details, lines 239 to 241: kind `model-never-seen`, "sent once while
  it stands and remembered 7 quiet days in the sent-faults record".

Fix: settle each with the other writer and keep one owner for each sentence and each name.
With a download offered for "model not known" and "not offered", also say which model the
downloaded plate was sliced for (see S9).

### M8. The spec is 397 lines against 200 to 300, and its body takes the owner's choice

The body states choice 2 as decided before the owner reads it: line 44, "A model not yet
seen can be sent to, with a note", and the whole of "A printer of a model not yet seen".
Nothing says the body is written under the recommendations, or what changes under the other
option.

Fix, to reach the length:

- Move "What differs by model family" (lines 182 to 195) to the details, which already hold
  the fuller table, leaving two sentences: what differs and that every cell but the H2S's is
  believed.
- Cut "One reading for every model" to four one-line requirements; the "Shown by" tests are
  in the details already.
- Fold "Signed commands" into the Send table's last row and one risk; fold "A state the
  tables do not understand" and "A fault the printer gives no sentence for" into one short
  section, since the second repeats the owner's choice below it.
- Cut the mermaid diagram or the five bullets under it: they say the same thing twice.
- Add one sentence under "What the work does": the body assumes the three recommendations,
  with a link to each choice.

Code-level text to take out of the spec: "`ftp://`" (line 388), "the printer object's new
field" (line 260), "both idle stage values (-1 and 255)" (line 171).

### M9. The licence line says "never copied" while the fault tables are copied files

- Spec line 40: "The facts come from Orca's source, read and never copied (Orca is AGPL,
  PenguinSlicer MIT)".
- The seven fault tables are files taken whole from Orca's repository:
  `delivery/relay/pyproject.toml` line 23, `orca-fault-tables = "v2.5.3"`, written by
  `make -C delivery fault-tables` into `fault_tables/*.json`, sentence for sentence
  ("The heatbed temperature is abnormal; the heater may have a short circuit.").
- The owner's choice on fault sentences (lines 350 to 366) raises terms only for Bambu Lab's
  server: "Bambu Lab's terms for that server have not been read."

The same question already stands for what PenguinSlicer ships today: the sentences are
Bambu Lab's text, redistributed in an AGPL repository, and held in an MIT one. The owner
cannot weigh option 2 without knowing that option 1 rests on the same unread terms.

Fix: in the choice's "Today", say where the seven tables come from, at which Orca version,
that they are data files taken whole and not code, and that the terms covering Bambu Lab's
text have not been read for either source. Narrow line 40 to what is true: code is never
copied; two data sets (the table of settings, the fault tables) are taken from Orca's
repository by a command. Add to "Not known" what a reading of those terms would settle.

## Should fix

### S1. A model the printer names and the table does not list is told it gave no answer

Details line 61: `model_not_known` "when `printer_reading.model_name` gives None". That is
also the case of a printer that answers "Bambu Lab P3C" (ha-bambulab already lists P3C and
H3C). The user then reads spec line 117, "The printer has not told PenguinSlicer which
Bambu Lab model it is", which is false, and line 120, "The line goes as soon as the printer
answers", which never happens. Fix: a sixth case with its own sentence naming the model as
the printer gave it, and a log line that carries the name.

### S2. The model's identity is believed, and the one guard against a wrong plate rests on it

The refusal "This plate was sliced for a Bambu Lab H2S, and Shop P1S is a Bambu Lab P1S"
compares the plate with a model that may come from the first three characters of the serial
number, a table the code marks "believed: community lists" on every row
(`printer_reading.py` lines 284 to 294). A wrong row passes a plate sliced for another
printer's bed. The spec does not say which source wins when the printer's answer and the
serial prefix disagree, or that a model taken from the prefix alone is weaker. Fix: state
the order, what happens on a disagreement (model not known, with a log line), and add the
assumption to the list with its "if wrong".

### S3. The X1 row contradicts itself, and its start address was not confirmed

Spec lines 190 to 191: X1, storage card needed "no", start address "on the card". An X1
with no card is then refused nothing and started at an address on a card it does not have.
Details line 49 cites "claim, ha-bambulab" for the address; the three ha-bambulab files
fetched for this review hold no such address, and community posts disagree for the X1.
Fix: mark the X1's start address not known, say what an X1 with no card meets, and name the
file and line of the claim.

### S4. The X1E, and "No model in the catalog is reported to lack Developer Mode"

Spec line 57 puts the X1E in the row that rests on Bambu Lab's post; the post names "X1,
P1, A1, and A1 Mini", and ha-bambulab says it does not know about the X1E. Spec line 63
reads as assurance, but it is the absence of a report, from a search in which Bambu Lab's
own page was not read. Fix: give the X1E its own line (no source read names it) and reword
line 63 to "no source read says so; Bambu Lab's own page was not read".

### S5. A printer that refuses a command says so; the design waits for silence

Spec lines 238 to 240 and 285 to 286: a refused start ends as "start not shown". Details
line 226: the `signed_only` fake "ignores the start". Community posts show the printer
answering `result` failed, `reason` "mqtt message verify failed", and the connector already
reads those fields of a stop's answer (`printer.py` line 1101, `STOP_ANSWER_FIELDS`). An
answer names the cause at once; "start not shown" names none and is reached by a wait. Fix:
read the start's answer; a refusal for verification ends the delivery job with the Developer
Mode steps as what was seen; mark the answer's form claim; make the fake answer that way.

### S6. The amber sentence states a believed bit as the printer's word

Spec line 129: "Shop P1S reports that it takes commands only from Bambu Lab's own apps."
The reading is one community library's, seen only clear, on one printer. On a model never
seen, a wrong reading shows a false statement on a printer that prints, against the error
report's rule to say what was seen. The details also drop the fallback the research note
recorded (`flag3` bit `0x10` when `fun` is empty), so older firmware gets no warning. Fix:
word it as a possibility ("may be set to take commands only from..."), or show it only
where the bit's reading is seen for that family; say what a printer with no `fun` gets.

### S7. The start becomes the connector's own message, for the H2S too

Details lines 148 to 152 replace the library's start with the connector's own publish. That
changes the one path seen at a real printer. The tests list only "the start message's `url`
for each `start_address`" (line 199). Fix: require a fast test that the H2S's message equals,
field for field, the start recorded from the real H2S, and list as assumptions that the
other fields (the bed type, the AMS mapping's form, the AMS Lite) are the same for every
model. They are sent to every model and marked nowhere.

### S8. Assumptions the design leans on that the list leaves out

Details "Load-bearing assumptions" (lines 262 to 276) omits: the main state's values being
the same on every model (spec line 242, "every source gives the same", no source named);
the upload's port and form; the certificate carrying the serial number, which the connector
checks "before any access code is sent" and CLAUDE.md marks believed; removing a printed
file from a card. `support_ssl_for_mqtt` is read (details line 28: absent for the X1, P1 and
A1) and then used for nothing: say what it means for those families or drop it.

### S9. "Download only" on a printer PenguinSlicer cannot slice for

Spec lines 110 to 116: a not-offered H2C's row reads "Shop H2C · Download only" and
"Download stays", beside "PenguinSlicer cannot slice for this model". The download is then
a plate sliced for some other model, offered under the H2C's name. Fix: for "not offered",
no Download under that printer, and another label than "Download only".

### S10. The cost paragraph makes two promises nobody has checked

Spec lines 82 to 85: "Turning LAN Only Mode off brings them back" is unmarked, and whether
the printer must be signed in to the account again is not said. The H2S can show it, so it
can be seen, not believed. The paragraph also leaves out a cost the spec itself names at
line 291: firmware updates stop arriving by themselves. Fix: mark the sentence believed
until checked at the H2S; add the firmware sentence or say why a user need not hear it.

### S11. What the connector's notes carry for a model not yet seen

Spec lines 213 to 216: the answer to the model question "whole" and "the storage listing".
The answer holds each module's serial number; the listing holds the names of every file on
a person's card, which are other prints' part names. Both may rest in R2 by the owner's
direction, but the Sentry spec sends the connector's errors and warnings to Sentry. Fix: say
these notes are never at a level Sentry takes, and keep of the listing only the entry of
the file just sent.

### S12. The three choices: what each still lacks

- **Two-nozzle models** (lines 311 to 331): "Today" has no figure (how many such models, of
  twelve) and does not say what a user of an H2D sees today. It does not say that option 1
  depends on the catalog offering their profiles at all (M7).
- **A model not yet seen** (lines 333 to 348): "Today. Nothing refuses any model." gives no
  figure and no user's view. Option 1's cost is understated: beyond a print "reported
  wrongly", a stop from PenguinSlicer may not work, a source may be stale (M3), and the P2S
  is in it with nothing known (M4). An option between the two is missing: sending allowed
  for a model only after its first printer's owner agrees on the page to be the first.
- **Fault sentences** (lines 350 to 366): M9. Option 1's sentence "Bambu Lab's website
  explains each code." is unchecked (the wiki was not read). "Not known" should say which
  families a user is likely to bring, since that sets what option 1 costs.

### S13. Terms a reader of the spec is not given

Used and never defined on the page: "the main state" (line 241), "the model question"
(lines 215, 245, 299), "AMS" (line 27), "serial prefix" (line 150), "idle stage", "start
address" and "the file store" (table, lines 189 to 191), "the relay" (line 166). "The family
table" is used at line 134 and explained at line 174. Fix: one sentence each at first use,
or cut with the table (M8).

### S14. The card's four values rest on a definition nobody read

Details lines 158 to 160: "believed from the order of Orca's `DevStorage::SdcardState`,
whose definition was not read". ha-bambulab reads two separate bits and has no read-only
value. The user's sentence (spec line 128) says the card "cannot be written to" for both
abnormal and read-only, which is more than an abnormal card shows. Fix: read the definition
(it is one enum), and word the sentence as what is reported: "reports a problem with its
storage card".

## Notes

- **N1.** A note for each believed printer at each start of the front server, under
  continuous deployment, is many notes a day until someone runs the calibration run. The
  Sentry spec's rule (once, remembered 7 quiet days) is the cheaper sufficient one; take it
  (M7) and drop the set in the relay's memory.
- **N2.** Details line 28 lists eleven model ids fetched; the X1's (`BL-P002`) is not among
  them, though the spec counts twelve models.
- **N3.** `model_standing` is `null` "while the relay has no sync since the front server
  started" (details line 76). Say that the page then offers no Send, so that a slicing-only
  printer is not sendable for the seconds after a deploy.
- **N4.** "No old and new together" is the owner's direction and is met. A connector that is
  running at the deploy keeps its old code until it starts again, so for that interval the
  relay's refusals hold and the merge and the start address do not. Only the H2S exists, so
  nothing follows now; say it in one sentence.
- **N5.** "Seen" has no firmware version. A row seen on one firmware is believed on the
  next. Record the firmware with the mark; it costs one field.
- **N6.** Spec line 195: the H2S is "named by" its "serial number (seen)"; the code marks
  that row "believed: Orca keeps the H2S's fault table under 093". Make them agree.

## Dispositions: the nine standing lenses

1. **Identity and entities.** Pass, with S2. Checked: the spec has "New entities and
   identifiers"; the family table is keyed by Bambu Lab's model names, which the relay's
   tables already use; no new id form. The model's identity itself is weak (S2).
2. **Single source of knowledge.** Findings M5 (a second switch for changes-only reports),
   M7 (one sentence and one line name in two specs). Checked and passing: the connector
   holds no family table, the guide page's list is checked against the relay's table.
3. **State and caching.** Findings M2, M3 (the merged report is a cache of the printer with
   no rule that refreshes it before it gates a send). Standing lives in the repository and
   changes by pull request: pass. A restart at any moment resets the merge and asks again:
   pass.
4. **Config, secrets and environment.** Pass. Checked: one new setting of the connector's,
   hidden from its help as the others are; no new secret; a model not known fails closed
   (Send off).
5. **Layering and placement.** Finding S7 (the start moves out of the library into the
   connector, reasoned, but untested for the seen path). The posture toward the printer is
   right: attempt and read the answer, which S5 asks the design to do fully.
6. **Succession.** Finding M5: "Differences" misses what exists (`request_report`,
   `_whole_since_connect`, the scenario key `reports`). The pairing warning, the guide and
   the backlog entry are retired by name: pass.
7. **Vocabulary.** Findings M1 (standing of a model or of a family), M7 (two names for one
   line), S13. No "student", "mentor" or "team" in a sentence a user reads: checked, pass;
   "Students of the team" at spec line 24 is document prose, not a user's sentence.
8. **Security invariants.** Finding S11. Checked and passing: no serial number, address or
   access code rests on the server; the spec names the rule it adds (never signing, never
   the plugin). Owner-visible: the added rule, and M9's licence question.
9. **Proportionality.** No mechanism defends against the owner or a user of the same group.
   Real but not worth more than a sentence: N3, N4, N5. The property test of random change
   sequences earns its place: the merge is the one new algorithm.

## Dispositions: the four document lenses

- **Lens 1, the set agrees with itself:** findings M1, M7, N2, N6, and S3 (the X1's row).
- **Lens 2, nothing assumed beyond the prerequisites:** finding S13.
- **Lens 3, the facts that matter, in prose:** findings M8 (the family table piles figures
  the details own), S12 (choices lacking the figure that carries them), S8 (a fact read and
  used for nothing).
- **Lens 4, each thing explained once:** finding M8 (the path from believed to seen is told
  by a diagram and again by bullets; fault sentences are explained in the body and again in
  the choice). The document set has no front door naming each spec's owner beyond the
  writers' brief; judged against that brief's table.

## Dispositions: the brief's own checks

- **Statements about today's code:** M5, M6 wrong or incomplete. Checked and right: the
  pairing warning and `SUPPORTED_MODEL`; the merge replacing lists whole; the start through
  the library; the relay comparing only the nozzle; no model in the sliced file's summary;
  seven fault tables from a later Orca; both idle values read as no stage; today's two
  sentences quoted at lines 138 and 149.
- **Assumptions about outside systems:** most are marked with a source. Unmarked or
  misstated: M2, M3, M4, S3, S4, S6, S8, S10, S14.
- **Failure modes:** a restart, pass; a deploy, M6; a printer connector off, unchanged and
  the sibling spec's; a request repeated, pass (nothing is sent a second time); hostile
  input from a printer, pass for the merge (a `msg` of another value, a `fun` of another
  form and an unlisted slot each have a rule), with M2 the gap; left behind halfway, pass.
- **Could a print start wrongly, or be reported wrongly, on a model never seen:** started
  wrongly through M3 (a stale source), S2 (a wrong model passing the plate guard) and S3 (an
  X1 with no card); reported wrongly through M1 (a model called printed on that was not)
  and M2.
- **Sending promised on models nobody can test:** M4 for the P2S; M8 and S12 for the body
  taking the choice.
- **The details file:** an agent could build from it once M2, M3 and M5 are settled. The
  tests are named at the lowest level and none waits on real time or leaves the container:
  pass.
