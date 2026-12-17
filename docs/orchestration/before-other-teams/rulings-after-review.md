# Rulings after the first review of the six specs

A working file for the sub-agents who revise the specs. The six specs were written apart
and disagree where they meet. These rulings settle each meeting point; every spec is
revised to them. Where a ruling and a spec's text differ, the ruling wins. The reviews are
in `reviews/` beside this file; `reviews/whole-set-review.md` is cited as M1 to M12 (must
fix), H (should fix) and P (decisions to put to the owner). Letters for the specs: S several
printers, E editing a group's configuration, C wider profile catalog, G group profiles,
O other Bambu Lab models, Y Sentry.

The owner has said a spec may run to 400 lines; set aside findings that ask for cuts only
to reach 300.

## The model the six specs share

1. **A printer profile** is an Orca printer profile together with a nozzle flow (standard
   or High Flow): C's definition, in every spec, stored as two fields wherever one is
   stored. "Orca printer profile" is the name for Orca's own profile alone. (M2)
2. **A group's filament names a catalog filament** (C's folded filament, of which there
   are 233, all Orca's), never one printer's filament profile. For a plate, the slice service
   takes the filament profile of that catalog filament that fits the plate's printer profile.
   **A profile holds the filament settings it changes itself**, beside the print settings it
   changes, one value for each nozzle flow; there is no separately named filament profile of a
   group, no list of them and no limit of 40 (the owner, Wed 2026-12-16). The changes have a
   form on every printer profile the catalog filament fits; their checks at a save run for each
   printer profile the group slices for. E's "Add a filament" asks for no filament profile per
   printer profile. **G-Flex PETG** is an entry of the built-in default in that same shape, a
   filament on Generic PETG whose profile Standard holds every one of the 29 values its own
   filament profile replaces today, the filament id PMPE20, the vendor and the range included:
   a built-in default profile may hold any filament setting, and the slice service accepts one
   the page does not offer only with the value the built-in default holds. G-Flex PETG loses
   nothing a user sees or prints with; it fits every printer profile Generic PETG fits, and its
   sliced file names the filament profile "Generic PETG @BBL H2S" (both put to the owner). Its
   own filament profile leaves the catalog in the release after the one that stops serving
   pages of before. A value a user typed is kept as typed, never dropped for equalling Orca's;
   a save never removes a setting it did not touch. (M3; the orchestrator, round 3)
3. **The printer profiles a group slices for come from its printers:** each printer's
   reported model and nozzle select one (C's rule). Nobody adds a real printer's printer
   profile by hand, and adding a printer does not write the configuration document. The
   configuration document lists only the printer profiles a group enabled **for download**
   (a group with no printer, or one that downloads for a printer it has not paired). A
   group with no printer and none for download slices for the built-in default's printer
   profile, the H2S with the 0.6 mm High Flow nozzle, as today. (M11)
4. **S owns the one rule for the printer profile a plate is laid out and sliced for,** for
   groups with printers and without: the printer this user last sent to in this group if it
   still exists; else the group's first printer by name that is connected; else its first
   printer by name; else the first printer profile enabled for download; else the built-in
   default's. A printer PenguinSlicer does not support (ruling 8) is skipped at every step.
   S's printer choice lists the printer profiles for download beside the printers. E and C
   link to S's rule and state none of their own. The plate's printer is chosen on the Layout
   step's line of figures before any slice, and at the Send step after (the owner, Wed
   2026-12-16). (M5)
5. **A profile always has a form for every printer profile.** A profile (the one name for an
   entry of the Profile menu; "configuration profile" is not used) holds its name, its
   purpose, the print settings and filament settings it changes, and a process profile for
   each printer profile where a user chose one. Every process profile Orca ships for a printer
   profile can be chosen; none is enabled one by one (the owner, Wed 2026-12-16). Where none is chosen, C's rule fills it when
   needed, without saving: the process profile of the same name before " @" where one fits
   that printer profile, else Orca's default process profile for that printer profile; the
   replaced settings are kept. When the rule falls back to the default, the Settings step
   says so in one line (C writes the sentence). No sentence anywhere says a profile "is not
   set up" for a printer, and no printer is greyed for that reason. E owns the shape, C the
   rule, G the screen where a user sees and changes a profile's process profile for a
   printer profile. (M4)
6. **The configuration area's sections, owned and named by E:** **Printers** (S's screen:
   printer connectors and printers; under each printer C's line of the printer profile it
   selects; then C's list of printer profiles enabled for download), **Filaments** (the
   group's filaments; "Add a filament" opens C's search of the catalog filaments, the one way
   a filament is added;
   rename, colour, place and remove live here), **Profiles** (G's screen: the entries of
   the Profile menu under their filament; rename, remove, and each profile's process
   profile for each printer profile, chosen from C's list), **Uploaded files** and
   **History**. There is no "Slicer profiles", "Profiles made here" or "Print settings"
   section and no tabs named like a section. Removing a filament names the profiles that
   go with it and asks once. (M6, P2, P7)
7. **E owns the document's shape and every save.** The configuration stores a group's
   **differences from the built-in default** (what it added, removed and changed), in files
   with conditional writes, not a database (reconsidered when one change must span several
   files or a question span groups). One entry shape for a profile, in the built-in default
   and in the differences alike; hidden identifiers for a filament and a profile, so that a
   rename changes only the name shown (the built-in default's fixed in the repository, of a
   form the page never makes); no list no spec fills. G writes into that shape. An item
   PenguinSlicer adds to the built-in default appears for every group that has not removed it;
   a history entry "PenguinSlicer added ..." is shown to a group only when the change appeared
   in its configuration, never naming another group or a person. What a group removed stays
   removed; a field a group changed keeps its value, a field being as small as a user changes
   it (one setting, one printer profile's process profile, a name), so the default's later
   values for the others still reach it. Of two items of one name, the one holding the group's
   differences shows; a dropped item stays (marked "No longer offered") also where it would
   leave no filament or a filament with no profile. A group that never saved and one that has
   behave alike. One rule when another user saved
   first, E's: the screen keeps the user's entries and says who saved and when, with "Save
   again"; nothing merges silently, from any screen. A save that adds or changes a profile's
   changed settings or its chosen process profiles is checked by the slice service before it
   is written (every other save needs no check), and is refused while the slice service cannot
   be reached. **Put back** is the design: the history keeps 100 entries, each save's with the
   group's differences after it; Put back restores those differences over the built-in default
   as it is now, and its question and history line say "this Onshape group's changes as they
   were", adding "PenguinSlicer's own changes since then stay." when the default moved; it is
   not checked by the slice service nor refused by a limit. The one configuration saved whole
   today is turned into differences at each read until its first save, compared with today's
   format 1 default file, its G-Flex PETG matched by name to the built-in default's; tested.
   (M1, M7; the owner, Wed 2026-12-16; the orchestrator, round 3)
8. **S owns one table of a printer's states in the printer choice** (free, printing, not
   connected, nozzle not known, a believed model, model not known, no printer profile, two
   nozzles, the P2S), with for each: whether it can be chosen, what its row reads and the
   line shown, the same in a group with one printer and with several. O and C supply the
   words for their rows in their own specs and place nothing themselves; O's table of models
   has the same rows as S's, row for row, in the same words ("Can be chosen"). **Supported**
   is defined once, in O's Terms (O owns which models); S and C link to it, and S owns where
   a printer that is not supported shows. A printer whose nozzle is not yet known is
   supported: greyed in the printer choice, counted as not free by the icon. **A printer
   PenguinSlicer does not support** (model not known, outside the profile catalog or not
   offered, two nozzles, the P2S) appears only when it
   is added and on the printers' screen in the configuration area, with its line; it is
   absent from the Send step's and the Layout step's printer choice, the printer-status
   icon's counts and the printer details. A believed model (X1, P1, A1) is supported: it
   appears and can be sent to, and its caution that PenguinSlicer has not printed on it yet
   shows when it is added and on the printers' screen, never at the Send step. **Two-nozzle
   printers** (H2D, H2D Pro, X2D) are left out entirely: not in the catalog, never sliced
   for, downloaded or sent to (the owner, Wed 2026-12-16). (M8)
9. **Only an entry the profile catalog no longer holds is refused.** An entry the offered
   list dropped still slices for a group that uses it, marked "No longer offered"; the
   slice service does not read the offered list. The lost state reads "PenguinSlicer can no
   longer slice with this filament." (and the like for a process profile and a printer
   profile, each with what the user does next). G follows C. An entry the built-in default
   drops follows the "No longer offered" rule for a group whose differences use it, and
   simply leaves for the others. A filament with no High Flow form on a High Flow nozzle is
   offered with its standard values, as Orca does (the owner, Wed 2026-12-16). (M9)
10. **One printer connector release, one restart.** The changes S, O and Y make to the
    printer connector ship together; S's section on the upgrade owns it and says what the
    relay does with a printer connector of before; O and Y link to it. The top document
    says so. (M10)
11. **What may go to Sentry, and who sends it** (the owner, Wed 2026-12-16). A short never
    list: the inside of a user's documents (part and instance names, geometry, the contents
    of uploaded parts and sliced files), secrets (access codes, pairing codes, tokens,
    cookies, keys), whole printer serial numbers and IP addresses. Everything else an error
    or a line carries may go: error free text (Orca's reason and warnings, the printer's
    fault text, an exception's message and traceback), ids, user names and document names,
    the names an Onshape group gives its printers, printer connectors and profiles, and the
    last four characters of a printer's serial number. Free text can occasionally quote a
    part name, and it is sent: the one known limit. Two senders, one Sentry project: the
    front server sends for itself, the relay, the page and the printer connector (the page
    and the printer connector never talk to Sentry); the slice service sends for itself; the
    deploy command sends its own deploy's lines. The component where a thing happens reports
    it, and nothing is reported twice. Y holds the never list by field in each sender and by
    a planted-values test in each. A deploy step that fails sends its name and exit code,
    not its output. (M12, Y's review M3)
12. **What rests where, said plainly in S.** A printer's serial number, address and
    access code rest in its printer connector's settings file. The state bucket and the
    relay's records hold none of them whole: of the serial number, its last four characters
    rest in the printer record and show on the printers' screen and in the printer details,
    to tell printers apart (the owner, Wed 2026-12-16). The relay's memory holds an IP
    address, an access code or a typed serial number only while a change passes through. No
    whole serial number, IP address or access code is in the state bucket, the relay's
    records, the history, Sentry or on the page. The log bucket in R2 is the one place a whole
    serial number or IP address rests: it keeps the printer's own messages whole and the
    printer connector's lines about reaching a printer, by the owner's decision (section 4 of
    owner-feedback.md: everything may go to R2 for calibration runs, where deletion is under
    control; the backlog entry "Keeping fewer printer messages"). This is the owner's
    decision, not an exception to put back to the owner. Those lines are never printed to the
    service's own log at Railway. S says this once, in "What is kept where", and no sentence
    says "neither on the server" without it. The rule about IP addresses is about the
    printer's address on its own network, not the public address of a printer connector's
    request. (S's review M1)
13. **Changes to printers are in the History** (who added, renamed or removed which
    printer or printer connector, by name; never a serial number, address or access code).
    S writes them through the record E owns. (P5)
14. **The first report of a printer whose model is not yet seen sends one Sentry error,**
    so the owner is mailed once for each such model: for a believed or slicing-only model a
    calibration run is waiting; for a two-nozzle model it records interest for the backlog
    entry, with no calibration run planned. (P6)
15. **Removal at any time** (the owner, Wed 2026-12-16). A printer is removed printing or
    not, its printer connector online or offline; a printer connector is removed online or
    offline. Remove is never off. A removed printer leaves the page once the server answered
    and its printer connector drops it at its next contact. The sender of a delivery job on
    it reads one of three endings: not started, starting (check the printer's screen), or
    printing (PenguinSlicer stops following it); only the last says a print goes on. A
    removed printer connector loses its access at once; when it next reaches PenguinSlicer
    with its token, or is paired again, it is told its pairing was removed and clears that
    pairing's printers (the record of removal is kept until that computer pairs again). A
    removed printer connector that never reaches PenguinSlicer again, or whose record the
    server lost, keeps its printers' values until someone deletes its folder; the removal's
    confirmation says what to do at that computer. Both are History entries (ruling 13), each
    written once.
16. **Adding and removing hold through restarts and a network that comes and goes.** S
    states the requirements and their verification; S's details hold a table of required
    orderings, each a test with fakes that hold, drop or repeat each request and answer in an
    exact order on a moved clock. **The requirements and the table are the fixed part;** the
    technique in S's details (rules 1 to 11) is *proposed*, the builder's to settle, and the
    names and shapes between components are fixed in the contracts at build time. The
    requirements: one press adds one printer however often the request or its answer is lost
    or repeated (the page names the addition; the 10 minutes run from the press); an addition
    ends added or not added in both places, never half, and its expiry and completion cannot
    both win; a removal is one decision recorded once, and everything that follows from it is
    completed from that record by whichever relay next reads it, each step safe to repeat, so
    a restart between any two writes leaves nothing half done; an addition in flight
    (collected and waiting, or being checked) when its printer is removed or its printer
    connector is told its pairing was removed never writes an access code afterwards; no start
    after a removal is written; a removal never undoes a later addition or pairing. Rulings 23
    to 25 settle the printer connector's side.
17. **One printer on two printer connectors is warned of, never refused,** when two
    printers of a group have the same model and the same last four characters.
18. **The day's ceiling on printer messages counts per printer,** with a test that one
    printer at its ceiling cuts nothing of another's and a log line giving each printer's
    count against the ceiling and since when it counts (the count is in memory and starts
    again at each deploy). Messages under an id with no record `added` count under the
    printer connector's own key. S owns the ceiling; Y counts its early warning per printer.
19. **No rollback is designed for:** PenguinSlicer is in early development and the owner is
    its one real user. S's section on the moment this ships says so in one line.
20. **"Plate" in sentences a user reads.** The built plate-clear line keeps its built words
    ("Check that the plate of ... is clear"): it names the printer's physical plate. A built
    sentence the wizard already says ("The plate now uses PLA · Standard.") may stay only
    where the spec says this work does not change it; the backlog entry on the word check
    covers rewording built sentences. Every sentence this work adds or changes says no
    "plate".
21. **The H2S answering the model question** was seen once in the hosted log on Sun
    2026-12-13 (`get_version`, module `ota`, `product_name` "Bambu Lab H2S"); every row about
    it says so. Other models stay believed.
22. **One name per thing across the set:** "the printers' screen" (the section Printers of
    the configuration area), "the plate's target", "IP address" for a printer's address,
    "printer connector" in prose (bare "connector" only as a code term in details files),
    "PenguinSlicer developers" (never "the people who run PenguinSlicer"), "profile" for an
    item of the Profile menu, "process setting" for one value of a process profile, Y's
    "repeating failure" and mark "observed" (O's "standing" and "seen" are a model's), "can be
    sliced for" in O, "entry" for a history entry only ("item" for a filament, profile or
    printer profile for download). **On the page** (the orchestrator, round 3): "Profile" is
    only what a user picks on the Settings step; a process profile reads "Print settings"
    wherever the page shows it (advanced settings' tab "Print settings" shows the plate's);
    "Advanced settings" is the per-plate editing; a printer profile reads "Bambu Lab X1
    Carbon, 0.4 mm standard nozzle" or "…, 0.6 mm High Flow nozzle", always with its flow
    word, and is a "printer type" where the page needs a noun; no page sentence says "profile"
    for a filament profile or a printer profile.
23. **A printer connector never clears printers on a refusal** (the orchestrator, after the
    second check). Not on a bare `403`, not on `401 repair`, not on anything a server fault, a
    deploy overlap, a restored state bucket, a lost record or a rotated key could produce. It
    forgets a printer only on an explicit word naming that printer, and clears itself only on
    an explicit word that its pairing was removed, naming that pairing, which it checks
    against its own. When in doubt, keep. On `401 repair` it forgets its token (as built),
    keeps its printers and shows a pairing code, removed or not; its next pairing tells.
24. **Pairing again.** The pair command clears no printer. Pairing an id whose record is still
    `paired` gives a new pairing under the same id and keeps its printers; after a removal the
    server still records, the answer says so and the printer connector clears that earlier
    pairing's printers and starts empty; when the server holds no such record, it keeps its
    printers as unknown to PenguinSlicer, its screen says so and the page shows nothing for
    them. At the first sync of a new pairing, a printer the records still hold that the
    printer connector no longer has is ended, so no printer stays on the page in no settings
    file.
25. **A rename is last write wins:** never refused because the record changed; both renames
    are History entries.
26. **Text on the page** (the owner, Wed 2026-12-16): every quoted sentence says "Onshape
    group", never "group" alone, and "your Onshape group" when the page does not know the
    name; E states it once as a requirement and lists the built sentences this work rewords,
    the wizard's fallback and the service's "Tell the PenguinSlicer team …", which becomes
    "Tell PenguinSlicer developers …", among them. A sentence names a sender only when
    PenguinSlicer knows one; a print not sent from PenguinSlicer has its own form. Sentences are short: what was seen, then what to do. The page
    says what PenguinSlicer needs and what to do; how a Bambu Lab product works goes on a
    guide page the page links (O names the new guide page "Getting a Bambu Lab printer ready
    for PenguinSlicer"; its content is listed in O's details).
27. **G's profile copied into the built-in default:** the shape a page-made profile is saved
    in is the built-in default's; a command (proposed in G's details) writes a named profile of
    a group into the built-in default; a test round-trips one. With ruling 7 it then reaches
    every group that has not removed its filament. The command refuses, each with a sentence,
    a name the built-in default already holds in that place and a profile whose catalog
    filament or print settings the catalog does not hold or offer; its tests cover the round
    trip under an existing and a new filament and each refusal. **Every built-in default
    profile meets the checks of a save** in the fast suite, and the real-Orca suite slices each
    once on a printer profile it names.
28. **Fault sentences for the X1, P1 and A1** come from Bambu Lab's server, fetched once by a
    command at a release and committed, never by a running service; whose terms cover the
    tables stays a risk in O; a code with no sentence shows today's sentence with the code
    ("The printer reports 0500-8061 and gives no description of it.").
29. **Temperatures:** a value past the fixed ceiling (nozzle 350 °C, bed 120 °C, chamber
    70 °C) is refused as typed, with the note outside the recommended range (the profile's own
    where it sets one, else the catalog filament's) (the owner, Wed 2026-12-16).
30. **One value for each nozzle flow** (the orchestrator, round 3): for a setting Orca keeps for
    each flow, the profile's screen in Profiles shows one field for each nozzle flow among the
    group's printer profiles; a save from a plate sets the plate's flow and leaves the other,
    and the dialog says which; the Settings step says in one line when the chosen profile sets
    a value for the other flow only. The part-cooling fan settings are one value for both
    flows, read in the pinned Orca's source.

## Choices to put to the owner, each in its spec with its backing

Each as its own section: what it is, what the code does today with figures, each option
with its cost and what a user sees, a recommendation, what is not known.

- **S, E, C, G, O, Y:** none left. Y's was decided by the owner on Wed 2026-12-16: one
  Sentry project, the slice service sending for itself and the front server for everything
  else (ruling 11). The others' were decided by the owner the same day: the plate's printer is
  also chosen on the Layout step's line of figures; no limit on who sends to a printer at a
  home; Put back in the History; process profiles follow the printer; a filament with no High
  Flow form offered with its standard values; filament changes stored in the profile; one
  value for each nozzle flow; the temperature ceiling; fault sentences from Bambu Lab's
  server; two-nozzle models left out; a believed model sent to, its caution off the Send step.
  The gear in place of the reload glyph stays decided and goes to the mockup round.

Decided here, not put to the owner: the link to the printers' screen from the printer
details stays (P4); a printer is added only while it is on and its printer connector
reaches it, and S's "What the owner must do" says so for the printers at people's houses.
Decided by an editor and kept as the design, listed for the owner in
[the fixes of feedback round 2](feedback-round-2-fixes.md): see its section "For the owner";
and those of round 3 in [the fixes of feedback round 3](feedback-round-3-fixes.md), section
"Decisions the owner did not make".

## For every reviser

Apply every must-fix and should-fix finding of your spec's own review and every finding of
the whole-set review that names your spec, as ruled above; apply a note where it is cheap.
Where a finding and a ruling differ, the ruling wins. Where a finding needs a decision
that neither the review nor these rulings make and that a user would feel, make it an
owner's choice with its backing; otherwise decide it and say so in your final message.
Keep the spec to 400 lines at most, moving builder's detail to the details file. Keep the
two files agreeing. After editing, read both files once from the top.
