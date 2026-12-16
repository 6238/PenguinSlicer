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
   are 234: 233 from Orca and G-Flex PETG), never one printer's filament profile. For a plate, the slice service takes the
   filament profile of that catalog filament that fits the plate's printer profile. **A
   group's filament profile's parent is a catalog filament** too, so it has a form on every
   printer profile the catalog filament fits; its checks at a save run for each printer
   profile the group slices for. E's "Add a filament" asks for no filament profile per
   printer profile. (M3)
3. **The printer profiles a group slices for come from its printers:** each printer's
   reported model and nozzle select one (C's rule). Nobody adds a real printer's printer
   profile by hand, and adding a printer does not write the configuration document. The
   configuration document lists only the printer profiles a group enabled **for download**
   (a group with no printer, or one that downloads for a printer it has not paired). A
   group that never saved and has no printer slices for the built-in default's printer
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
5. **A profile always has a form for every printer profile.** A configuration profile
   holds its name, its purpose, its replaced settings, and a process profile for each
   printer profile where a user chose one. Where none is chosen, C's rule fills it when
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
   group's filaments, the catalog's and the group's own filament profiles alike; "Add a
   filament" opens C's search of the catalog filaments, the one way a filament is added;
   rename, colour, place and remove live here), **Profiles** (G's screen: the entries of
   the Profile menu under their filament; rename, remove, and each profile's process
   profile for each printer profile, chosen from C's list), **Uploaded files** and
   **History**. There is no "Slicer profiles", "Profiles made here" or "Print settings"
   section and no tabs named like a section. Removing a filament names the profiles that
   go with it and asks once. (M6, P2, P7)
7. **E owns the document's shape and every save.** One shape (E's format 2, revised to
   rulings 1 to 5), hidden identifiers for a filament, a profile and a group's filament
   profile so that a rename changes only the name shown, one list for the group's filament
   profiles with one limit (40), and no list no spec fills. G writes into that shape. One
   rule when another user saved first, E's: the screen keeps the user's entries and says
   who saved and when, with "Save again"; nothing merges silently, from any screen. A save
   that adds or changes a group's filament profile, a profile's replaced settings or its
   chosen process profiles is checked by the slice service before it is written (every
   other save needs no check), and is refused while the slice service cannot be reached; E's details say so.
   (M1, M7)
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
   profile, each with what the user does next). G follows C. (M9)
10. **One printer connector release, one restart.** The changes S, O and Y make to the
    printer connector ship together; S's section on the upgrade owns it and says what the
    relay does with a printer connector of before; O and Y link to it. The top document
    says so. (M10)
11. **What may go to Sentry.** Never: a part's name, any part of a printer's serial number
    (its last four characters included), a printer's address, an access code, free text of an error (an exception's message,
    Orca's sentences, a failed step's output). Allowed, as the owner allowed a user's name
    and a document's name: the names a group gives its printers, printer connectors,
    filaments and profiles. Y's fixed list of fields names each allowed field; its
    planted-value test plants a part name and a serial number in every other field. A
    deploy step that fails sends its name and exit code, not its output. (M12, Y's review
    M3)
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
    "the people who run PenguinSlicer", "process setting" for one value of a process profile
    (the screens' "print settings" naming a process profile), Y's "repeating failure" and
    mark "observed" (O's "standing" and "seen" are a model's), "can be sliced for" in O.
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

## Choices to put to the owner, each in its spec with its backing

Each as its own section: what it is, what the code does today with figures, each option
with its cost and what a user sees, a recommendation, what is not known.

- **S:** none left. Decided by the owner on Wed 2026-12-16: the plate's printer is also
  chosen on the Layout step's line of figures; no limit on who sends to a printer at a home,
  the place named at the press.
- **E:** "Put back" in the History (already there). The gear in place of the reload glyph
  stays decided and goes to the mockup round; say what the reload glyph did.
- **C:** whether process profiles are enabled one by one (already there); **a filament
  with no High Flow form on a High Flow nozzle** (hidden, against offered with the
  standard form as Orca does, with the count of filaments lost on a P1S 0.4 mm High Flow
  nozzle and Generic PLA and Generic PETG among them) (C's review M3).
- **G:** one value or one for each nozzle kind (already there; correct its backing with
  the review's counts); **how a group's filament profile is named and kept** (named by
  the page and removed with the last profile that uses it, against named and kept by the
  user as a thing of its own) (G's review M6); **a temperature far past what a printer
  takes** (a line of warning only, against a refusal past a stated bound) (P3).
- **O:** fault sentences for the X1, P1 and A1. Decided by the owner on Wed 2026-12-16:
  two-nozzle models are left out; a believed model is sent to, its caution off the Send
  step (which settles the choice on sending to a believed model as its option 1).
- **Y:** **one Sentry project with the front server the only sender, against two projects
  with the page sending for itself as on the statbotics mirror,** with what each loses
  (Y's review M4).

Decided here, not put to the owner: the link to the printers' screen from the printer
details stays (P4); a printer is added only while it is on and its printer connector
reaches it, and S's "What the owner must do" says so for the printers at people's houses.
Decided by an editor and kept as the design, listed for the owner in
[the fixes of feedback round 2](feedback-round-2-fixes.md): see its section "For the owner".

## For every reviser

Apply every must-fix and should-fix finding of your spec's own review and every finding of
the whole-set review that names your spec, as ruled above; apply a note where it is cheap.
Where a finding and a ruling differ, the ruling wins. Where a finding needs a decision
that neither the review nor these rulings make and that a user would feel, make it an
owner's choice with its backing; otherwise decide it and say so in your final message.
Keep the spec to 400 lines at most, moving builder's detail to the details file. Keep the
two files agreeing. After editing, read both files once from the top.
