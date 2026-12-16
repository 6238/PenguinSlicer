# Feedback round 2: review of the whole set after the editor's pass

Written Tue 2026-12-15 20:53 PT (the container's clock; the documents date the feedback
Wed 2026-12-16). Read: the six specs, the top document, section 6 of
[the owner's feedback](../owner-feedback.md), [the editor's report](../feedback-round-2-applied.md),
[the rulings](../rulings-after-review.md), the Rules of the error report's contract in the main
checkout, and the several printers details file where a spec had to be checked against it.

Short names: **S** `docs/specs/2026-12-15-several-printers-design.md`, **E**
`…-editing-a-groups-configuration-design.md`, **C** `…-wider-profile-catalog-design.md`, **G**
`…-group-profiles-design.md`, **O** `…-other-bambu-models-design.md`, **Y**
`…-sentry-design.md`, **S-d** the several printers details file, **top**
`docs/plans/2026-12-15-before-other-groups.md`. "Line" is the line in the file as it stands.

Counts: 7 must-fix, 19 should-fix, 14 notes.

## Findings

### Must-fix

1. **must-fix. The IP address and the whole serial number still rest on the server, in the log
   bucket, and the top document says both that they do and that they do not.**
   top:84-85 "the IP address is on neither the server nor the page (the owner, Wed
   2026-12-16)"; top:35-36 "only the printer messages kept in R2 for calibration runs hold a
   whole serial number and an address"; S:302 "The printer's own messages whole and the printer
   connector's lines, so serial numbers and IP addresses ... the owner decided everything may
   go to R2". The owner's "Never the IP address on the server or the page ... possibly
   sensitive" (section 6) is later than "everything may go to R2" (Tue 2026-12-15) and carries
   no exception; section 6 says later entries override. Keeping the exception is a decision the
   owner did not make. *Fix:* give it its own section "The owner's choice" in S (what the log
   bucket holds today, what replacing addresses at the printer connector costs calibration
   runs, what a field report could still be understood from), and make top:84-85 name the
   exception or its removal.

2. **must-fix. "Nozzle not known" is greyed in the printer choice, but by both definitions of
   "supported" such a printer is not supported and so must be absent.**
   S:22-26 "A printer is **supported** when its model is known, its model and nozzle select an
   offered printer profile ... The **printer choice** is the list of supported printers";
   O:24-26 "supported when its standing is seen or believed and the profile catalog slices for
   its nozzle"; against S:94 "Nozzle not known | Greyed" and C:247 "Greyed: "Shop H2S · Nozzle
   not known"". S-d:55 has the escape ("a known `nozzle` only"); the two specs do not. Nothing
   says whether the printer-status icon counts it ("2 of 3 free"). The two definitions also
   differ: S says "offered", O says "the profile catalog slices for", and C:156 makes a printer
   profile in the catalog but not offered "not supported". *Fix:* one definition, in S, which O
   and C link to: not supported means model not known, outside the profile catalog or not
   offered, two nozzles, the P2S; a printer whose nozzle is not yet known is supported and
   greyed, and the icon counts it as not free.

3. **must-fix. A quoted sentence still calls the user's work a plate.**
   E:245-246 "The plate now uses PLA · Standard." The editor kept it as built ("which this work
   does not change"). The orchestrator's exception covers only the plate-clear line, which
   names the printer's physical plate; this one names the user's work, which is the owner's
   rule (d). *Fix:* either stop quoting it (say "with today's notification" and add the built
   sentence to the backlog entry on "plate"), or write the new words ("These parts now print
   with PLA · Standard.") and list the change under Differences.

4. **must-fix. Removing a printer: the sender of a delivery job that has not started reads
   that a print is going.**
   S:241-243 "A print going on it keeps printing ... the sender's print card reads "Garage H2S
   was removed, so PenguinSlicer no longer follows this print. Check the printer's screen to
   see how it ends."" S-d:189-191 ends *each live* delivery job with that one report, and
   S-d:259-260 says "a job collected before the removal never starts". For a job still being
   fetched or uploaded there is no print and nothing on the printer's screen to check, so the
   sentence uses what is not true in that case. S states no case for it. *Fix:* a second
   ending for a job not started ("Sam Rivera removed Garage H2S before the print started.
   Choose another printer and send again."), stated in S beside the first.

5. **must-fix. What a user sees when the printer a plate is laid out for, or the printer
   chosen at the Send step, is removed or stops being supported is stated nowhere in S.**
   S:66-67 "A plate keeps its target once it has one." S:238-239 "The printer leaves the page
   at once: the printer choice, the icon, the printer details and the printers' screen." S:142
   covers a changed nozzle only when the new nozzle is supported. E:246-248 gives a sentence
   for "A printer profile the Onshape group no longer slices for" and says the rule is S's; S
   has no such rule (only S-d:34-35). Story (ii) stops here for every other user with that
   printer chosen. *Fix:* one paragraph in S: the target falls back by the rule, the sentence
   the user reads (naming who removed the printer), and what happens to a sliced plate waiting
   at the Send step.

6. **must-fix. A removed printer connector does not always clear its settings file, though S
   says it does.**
   S:249-251 "When it next runs it is told it was removed, clears its printers from its
   settings file". S-d:275-278: the record is kept 90 days *proposed*; "After the 90 days the
   record is deleted; the connector then meets a bare `403`", and S-d:272-273 "A bare `403
   unpaired` makes it stop and say so on its screen, its settings file unchanged." So a
   computer switched on after 90 days keeps every serial number, address and access code, and
   the requirement S:277 "a removal asked once always completes" fails. *Fix:* keep the
   removed record until the printer connector has been told (no time limit), or say the limit
   and its consequence in S.

7. **must-fix. A late refusal can undo a new pairing: the protocol guards a re-added printer
   but not a re-paired printer connector.**
   S:282-283 "a removal never undoes a later addition of the same printer" is stated for
   printers only. S:321 "Pairing the same computer again gives a new pairing under the same
   id"; S-d:267-269 on `403 ... "removed": true` "it forgets every printer and its token". A
   request the printer connector made with its old token (a telemetry upload, a held sync)
   that is answered after the computer was paired again and a printer added makes it forget
   the new printers and the new token. S-d:297's orderings ("Online, offline, offline across a
   deploy; back within the 90 days ... and after") do not hold this one. *Fix:* require that a
   removal is honoured only when it answers a request made with the token now held, state the
   requirement in S for printer connectors too, and add the ordering "removed, paired again,
   a printer added, then the old token's answer arrives".

### Should-fix

8. **should-fix. The two requirements on an addition contradict each other for the case the
   section opens with.** S:273-274 "a printer connector at a home may lose its network for a
   moment or a day"; S:277 "An addition or a removal asked once always completes, whatever the
   order of ... a lost answer ... and a reconnect"; S:287 "An addition nobody completes ends
   after 10 minutes". An addition collected just before the network is lost for 11 minutes
   does not complete. *Fix:* reword the first requirement: an addition asked once ends either
   added in both places or not added in both, never half; a removal asked once always
   completes.

9. **should-fix. After every deploy, printers would leave the main screens for some seconds.**
   O:240-241 "After a deploy, until the relay hears from a printer connector, its printers'
   standing is not known and the page offers no Send to them"; a printer of unknown standing
   is not supported, so by S:104-110 it is absent from the printer choice, the icon's counts
   and the printer details. S:300 keeps "the model and nozzle last reported" in the state
   bucket, from which standing follows. *Fix:* O says standing is read from the model kept in
   the printer record, so a deploy changes nothing on the page.

10. **should-fix. A believed model's caution still shows on a main screen.** O:165-167 "For a
    believed model the printer details add: "PenguinSlicer has not printed on a Bambu Lab P1S
    before. The people who run PenguinSlicer read these messages to add this status."" The
    owner confirmed the caution "moves off the Send step into pairing and the configuration
    area"; the printer details are neither. *Fix:* drop the first sentence there, or put the
    case to the owner (see the list for item 2).

11. **should-fix. Nothing says what the main screens show when every printer of the Onshape
    group is not supported.** Story (iii) with the H2D as the only printer: the icon "counts
    supported printers only" (S:168) and its table starts at one printer; the Send step's
    built screen for no printer invites the user to pair one. Neither S nor S-d names the
    case. *Fix:* one sentence in S: with no supported printer the icon and the Send step read
    as with no printer, and the Send step's line links to the printers' screen.

12. **should-fix. The top document still says the printer is chosen at the Send step only,
    and that the serial number leaves the server.** top:78-79 "the Send step is where a user
    says which printer"; top:129-130 "A user says which printer at the Send step"; against
    S:53 "on the Layout step or at the Send step" (the owner's decision). top:145-146 "the
    printer's serial number, which this design takes off the server" against top:34-35 "the
    last four characters of each serial number rest in the state bucket". *Fix:* add the
    Layout step to both sentences; "of which this design keeps only the last four characters".

13. **should-fix. The printer states table and the model table do not agree word for word.**
    S:91-95 gives "Chosen" as the value of "In the printer choice" (it reads as "is the
    selected one"; "Can be chosen" is meant), and "Chosen, as any printer" for a believed
    model; O:124 gives "Yes, as any printer". O's table (O:122-127) has no row for "Outside
    the profile catalog", which it gives as prose (O:129-132). S:97 names its row "Outside the
    profile catalog: a model, a nozzle or a printer profile not offered", but in C's terms
    (C:34-37) a printer profile that is not offered is inside the catalog. *Fix:* "Can be
    chosen" in both tables; add O's row linking to C; rename S's row "No printer profile:
    outside the profile catalog, or not offered".

14. **should-fix. "Nozzle not known (added, not yet reached)" cannot happen as described.**
    C:247, against S:217-218 "The printer is added only once the printer connector has
    connected to it". *Fix:* say when the state arises (a printer carried over at the deploy
    before its printer connector restarts, if that is the case) or drop the parenthesis.

15. **should-fix. The person who removes a printer is not told a print is going on it.**
    S:237-238 "Remove Garage H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is
    added again." The owner asked for "what a user sees of a print going on a removed
    printer"; only the sender's card says it. This is not a confirmation that blocks: one more
    sentence in the same question when a print is going ("Alex Chen's print on it keeps
    printing, and PenguinSlicer stops following it."). The same for a printer connector
    (S:245-247).

16. **should-fix. A dangling sentence left by the two-nozzle cut.** O:285-287 "A page found by
    a search gives 22E for the P2S ... Without the printer's announcement those models depend
    on the model question". "Those models" now refers to nothing, and "the printer's
    announcement" is never defined in O. *Fix:* "A printer whose serial prefix is not in the
    table depends on its answer to the model question, ...".

17. **should-fix. The body of S describes the change, not the design.** S:310-313 ""What never
    rests on the server" grows: the IP address leaves the state bucket, the relay's records
    and the page". *Fix:* state the rule as it is to be ("No IP address rests in ..."); the
    difference is already at S:388-391.

18. **should-fix. The body of E tells the reload glyph's history.** E:54-59 "with a faint
    reload glyph, which today reads the configuration again ... It becomes the configuration
    button"; E:66 "Nothing the reload glyph did is lost"; E:239 "as the reload glyph's read is
    today". *Fix:* the body says what the gear is and when the page reads the configuration;
    the glyph goes to Differences (E:390 already has it).

19. **should-fix. The removal sentence breaks two Rules.** S:242-243 "Garage H2S was removed,
    so PenguinSlicer no longer follows this print." The passive hides an actor the server
    knows, and "so" glues two clauses (Rules: "No passive that hides the actor ... no colon,
    semicolon or "so" gluing two clauses"). *Fix:* "Sam Rivera removed Garage H2S. PenguinSlicer
    no longer follows this print."

20. **should-fix. "Garage H2S was not added. Add it again." says neither who nor what was
    seen.** S:287-288. What the relay knows is that the printer connector reported no result
    within 10 minutes. *Fix:* "The printer connector "Shop" did not finish adding Garage H2S
    within 10 minutes. Press Add printer again."

21. **should-fix. A printer's row reads "Not for this printer".** S:133-134 ""Alex's X1C · Not
    for this printer"". Under a filament (C:167-168) the words say the filament is not for the
    chosen printer; on a printer's own row they say the printer is not for itself. *Fix:* the
    row names the filament: "Alex's X1C · Not for G-Flex PETG".

22. **should-fix. Three more quoted sentences against the Rules.** S:92 "Send comes back when
    the printer is free; nothing queues." (a semicolon gluing two clauses, a button given a
    will); S:338-340 "The print did not start: the printer connector needs a restart to take
    PenguinSlicer's update." (a colon gluing two clauses); E:247-248 "Bambu Lab X1 Carbon, 0.4
    mm nozzle is no longer one this group slices for." (not said as a person says it: "This
    group no longer slices for a Bambu Lab X1 Carbon with a 0.4 mm nozzle."). *Fix:* two short
    sentences each.

23. **should-fix. "…has not told PenguinSlicer which Bambu Lab model it is" is false in one of
    its cases.** O:195-197 "When both are known and disagree, the model is not known", and
    O:238-239 gives that case the same line (S:96, O:125). The printer did answer. *Fix:* a
    second sentence for the disagreement ("PenguinSlicer cannot tell which Bambu Lab model
    Garage printer is."), or use that wording for both.

24. **should-fix. One name, "print settings", for two things.** C:27-28 "Screens call them
    "print settings"" (a process profile; so E:46, G:28, C:230 "the print settings 0.24mm
    Balanced Quality"); G:16 "any of 334 print settings", G:32 "the print settings it
    replaces", G:43 the tab **Print settings** (single settings; top:224 calls these "process
    settings"). *Fix:* the owner sees both on screen, so name them apart in the specs' prose
    (a process profile's screen name against "a print setting") and say in G which the tab
    holds.

25. **should-fix. Things with two names across the seven documents.**
    - The screen of printers: "the printers' screen" (S:184, O:119) and "the Printers
      section" / "Printers" (C:182, E:86, S:65).
    - What a plate is laid out and sliced for: "the plate's target" (S:26), "the plate's
      printer" (S:53, top), "the plate's printer profile" (C:305, G:386), "the printer profile
      a plate starts on" (E:217).
    - Who runs it: "the people who run PenguinSlicer" (O:127, O:141, O:166) and "the people
      who run the service" (C:328, E:380, top:64).
    - "IP address" and "address" for one value (S:240 "address", S:194 "IP address", top:33,
      Y:240; Y:240-241 also lists "a network address" beside "a printer's address").
    - "printer connector" and bare "connector" (top:147).
    *Fix:* pick the first of each and replace the others.

26. **should-fix. Names used for two things.** "Standing": a model's standing (O:22) and a
    standing failure, "the faults standing now" (Y:18, Y:205). "Seen": shown by a calibration
    run at a printer (O:17) and seen at the mirror against real Sentry (Y:9). "Offered": on
    the offered list (C:34) and "offered for slicing" / "the page offers no Send" (O:45,
    O:241). *Fix:* Y says "a repeating failure" or keeps "standing" and O's term becomes "a
    model's status"; O's loose "offered" becomes "can be sliced for".

### Notes

27. **note. The editor's report disagrees with the files in two places.** It says the
    plate-clear line was renamed "bed-clear line" with "print bed" (item 6 and "Questions");
    S:158-160 keeps "the plate-clear line" and "Check that the plate of Alex's X1C", as the
    orchestrator ruled, and only S names the line, so the specs are consistent. It says (item
    14) the H2S's answer to the model question was left as "never yet seen answered"; S:349-350
    and O:287 both say "seen once (Sun 2026-12-13)", and agree with each other. *Fix:* correct
    the report so nobody applies it twice.

28. **note. 233 and 234 catalog filaments are explained and consistent.** C:69 "234 catalog
    filaments (233 from Orca, plus G-Flex PETG)", C:9 "among 234", C:288 "the 233 aliases".
    The other figures agree: nine models and 57 printer profiles (C:63, O:64, top:189), 150
    process profiles (C:71, top:189), 21 + 48 + 530 left out against top:187-190 (78, 198,
    1,997 less 57, 150, 1,467). Only ruling 2 of the rulings file still says "of which there
    are 233".

29. **note. The contract's Rules do not yet hold the two rules, and name "the plate" as a
    subject the user knows** (`contracts/error-report.md`, Rules: "the printer, the part, the
    plate, the sign-in"). Outside the documents under review; it is step 2 of the owner
    feedback's "To do at "go"".

30. **note. The line for two nozzles still reads as a limit.** O:126 "PenguinSlicer cannot
    slice for or send to a Bambu Lab H2D yet, because the H2D has two nozzles." The owner's
    complaint was that the row read "as a limit of PenguinSlicer, not as a choice". *Fix:*
    "PenguinSlicer does not slice for or send to printers with two nozzles yet."

31. **note. An unsupported printer's messages.** O:81-82 says a P2S "sends its messages to the
    log bucket like any printer"; nothing says so for an H2D, whose messages (up to 1 GB a day,
    Y:62) serve no calibration run that is planned. *Fix:* say it in O.

32. **note. Story (ii), the print after the printer is added to another printer connector.**
    S-d:409-410: a printer connector finds a print "by its file name carrying the job's id".
    The second printer connector may find a job that ended as removed. Nothing says what the
    new printer's row reads for that print. *Fix:* S-d says the print is read as a print seen
    at the printer, with no sender.

33. **note. The day's ceiling is counted in memory.** S:354-356 says a test and a hosted line
    show the per-printer count. The count starts again at each deploy (the repository's notes
    for agents: "the day's ceiling ... is in memory"), so the hourly line can understate a
    day. *Fix:* S says so in the risk.

34. **note. S:195-196 "both are on the printer's own screen and its printer connector's"**,
    but S:209-210 says the printer connector's screen lists each printer "by the Onshape
    group's name with its IP address", no serial number.

35. **note. S:349-350 "The three values' places are seen on the H2S."** "The three values" is
    not said (the serial number, IP address and access code on the printer's screen).

36. **note. The owner's choice in O lacks what a user sees under option 2** (O:312-314); a
    sentence: the user reads Bambu Lab's sentence for the fault beside the code.

37. **note. Options not taken, in the body.** C:192-193 "so the note's idea 10 is not taken";
    Y:160-162 "the fourth ... does not fit a front server that serves from a pool of threads".
    Each is one clause with its reason; move to Differences or leave.

38. **note. "students of FRC Team 6238"** (top:50, top:269, top:430 "A student's printer"),
    against the repository's rule never to say "student"; S:39-40 and O:35 say "people of the
    Onshape group". Prose, not a sentence a user reads.

39. **note. top:153-155, 169-172, 193-215, 234-249, 272-283, 362-390 "What the design must
    settle"** reads as open after the specs settled each item. Status out of date; one line at
    the head of "The six designs" saying each list is settled in its spec would do.

40. **note. G:312-315 "1,022 list two variants ... and 996 list one or inherit their list"**
    sum to more than the 1,467 filament profiles the catalog keeps (top:190); the population
    counted (files, with parents) is not said.

## Item 1, entry by entry

- (a) "Onshape group": applied. Defined at first use in S:13, E:12, C:7, G:3, O:13, Y:13,
  top:4. No bare "group" in prose but the wizard's element "group details" (E:63) and "setting
  groups" (E:79). No phrase reads as "a group of printers" (S:79 "each supported printer of the
  Onshape group"). Quoted sentences keep "this group" / "the group" (S:267, E:248, C:170,
  G:136, G:229): see the list below.
- (b) Unsupported printers: applied in S:104-110, O:117-120, C:239-240; findings 2, 9, 10, 11,
  13, 14.
- (c) Two nozzles: applied; no leftover assuming slicing, download or sending. Figures
  consistent (finding 28). Notes 30, 31.
- (d) "plate": finding 3; the plate-clear line is consistent (note 27).
- (e) Distance: applied (S:15, S:204, E:200-201); no other sentence places the computer.
- (f) Removal at any time: applied; findings 4, 5, 6, 7, 8, 15, 19.
- (g) Last four characters: applied; "What is kept where" (S:297-304) and Y:238-242, Y:261-264
  agree. Finding 1 on the IP address in the log bucket.
- (h) The warning: applied (S:197-202, S:224 via "the same line follows", S:351-353).
- (i) No rollback designed: applied; one line each at S:342-343 and top:139-140.
- (j) Per-printer ceiling and its check: applied (S:354-357, Y:62, Y:186, top:366-367); note 33.
- (k) The shortened message: applied (S:96, O:125); finding 23.

## Item 2: decisions the editor made that the owner did not

Named in the editor's report:

- **A believed model's choice section removed from O** (option 1 taken as settled). Safe: the
  owner's "Confirmed" entry says it.
- **The button "Close configuration"** (E:92). Safe as a default; it goes to the mockup round.
- **"Bed-clear line" / "print bed".** Not in the files any more (note 27); nothing to decide.
- **Which states count as not supported**, with "Nozzle not known" greyed. The list is the
  owner's own reading in section 6; the greyed state contradicts the definition (finding 2).
  Safe once the definition is fixed.
- **A two-nozzle printer's first report still mails the owner** (O:212-216). Safe.
- **Quoted sentences keep "this group".** Put to the owner: the owner said "text a user reads
  on the page is a separate matter", which leaves it open, and five new sentences now say it.

Not named in the report:

- **The log bucket keeps whole serial numbers and IP addresses** (S:302, top:35-36). Put to the
  owner (finding 1).
- **"The plate now uses PLA · Standard." kept** (E:245). Put right without the owner (finding 3).
- **The Layout step's line of figures drops the word "plate"** (S:70; built "plate 340 × 320
  mm"), though it names the printer's plate as the plate-clear line does. Safe; mockup round.
- **A removal ends the delivery job and writes no last ending for that printer** (S-d:189-191).
  Safe.
- **A removed printer connector's record is kept 90 days, after which the computer's settings
  file is never cleared** (S-d:275-278, *proposed*). Put right without the owner (finding 6).
- **The warning shows on both printers and after "Added"**, compares the typed serial's last
  four characters, and is worked out on the page (S:197-202, S-d:148). Safe.
- **A believed model's line in the printer details** (O:165-167). Put to the owner, or drop
  (finding 10).
- **The P2S printer is absent everywhere but configuration and is sliced for only through
  "For download"** (O:83-84, O:127). Safe: it follows the owner's rule for printers not
  supported.
- **The words of every new sentence**: the removal question, the print card after a removal,
  the warning, "was not added". Safe as defaults for the mockup round once findings 15 and 19
  to 23 are applied.
- **The hosted line `printer_messages_day`, once an hour** (S-d:369-373, *proposed*). Safe.
- **The last four characters never go to Sentry** (Y:238-240). The agent's default in section
  6; safe.

## Item 3: design-document rules

- No "used to", no mention of feedback rounds, no rollback design. "No longer" outside the
  defined term and quoted sentences only for events at run time (C:37, C:172, G:218, G:222,
  E:246) and in S's Differences (S:382).
- History in the body: findings 17, 18; note 37.
- Differences from the code as built: one section in each spec. The top document keeps a
  "Today" paragraph in each design's section, which is its form.
- Choices left to the owner, each with its own section holding what it is, today, options with
  cost and what a user sees, a recommendation and what is not known: E "Put back"; C two; G
  three; O one (note 36); Y one. Missing: finding 1.
- One name per thing: findings 2, 24, 25, 26.

## Item 5: the three stories

- **(i) A new Onshape group, a P1S at one home and an A1 at another.** Pairing, adding (each
  with the first-prints paragraph), the default's filaments (G-Flex PETG greyed), the target
  rule, the Layout step's menu, the slice, the change at the Send step ("The parts are sliced
  again for it."), the refusals for a storage card, and the plate-clear line naming the place
  all join. It breaks at: a deploy during the session (finding 9); the caution in the printer
  details (finding 10); the state "Nozzle not known" (findings 2, 14). The blue line never
  shows between these two printers, since they never select one printer profile; the menu is
  the way, which the spec allows.
- **(ii) Remove a printer whose printer connector is offline and mid-print, then add it to
  another printer connector.** The removal, the History entries, `forget` at the first printer
  connector's return and the new id hold. It breaks at: other users with that printer as their
  plate's target or chosen at the Send step (finding 5); the sender's card if the job had not
  started (finding 4); the print as the second printer connector reads it (note 32); and, for
  the variant where the printer connector itself is removed, findings 6 and 7.
- **(iii) Someone adds an H2D.** "Garage H2D is added." with O:126's line; the line under it on
  the printers' screen; absent from both printer choices, the icon and the printer details; no
  printer profile to enable for download; one mail to the owner. It breaks at: an Onshape
  group whose only printer it is (finding 11); notes 30 and 31.

## Item 6: lengths and links

E 398, G 399, O 352, Y 400, S 400, C 400 lines. Every relative link and anchor in the seven
documents and the six details files resolves (checked by script: 0 missing files, 0 missing
anchors), the renamed anchors `#editing-an-onshape-groups-configuration` and
`#the-owners-choice-how-an-onshape-groups-filament-profile-is-named-and-kept` among them.

## By lens

- **Lens 1, the set agrees with itself:** findings 1, 2, 5, 6, 8, 9, 12, 13, 14, 24, 25, 26;
  notes 27, 34, 39, 40. Figures of the catalog pass (note 28).
- **Lens 2, nothing assumed beyond the prerequisites:** finding 16 ("the printer's
  announcement", "those models"); note 35; Y uses "early warning" at Y:35 and Y:100 before its
  definition at Y:182, and "a model not yet seen" (Y:58, Y:97) without saying what "seen"
  means for a model, which only O defines. "Onshape group" is defined at first use in all
  seven.
- **Lens 3, the facts that matter, in prose:** pass, but for finding 11 (a case with no
  statement) and note 40 (a figure whose population is not said). No passage piles up
  identifiers; code names stay in the details files.
- **Lens 4, each thing explained once:** the set has no document map naming what each main
  document explains and what to read after; the top document's list "The specs" (top:522-545)
  is the nearest. Owners are named in the text and hold: S owns the states table, with O
  (O:122-127) and C (C:242-247) supplying words in tables of their own, which repeat S's
  columns; the definition of "supported" is given in full twice (finding 2). E:195-211
  restates S's adding steps as a count of presses, which is its point.
