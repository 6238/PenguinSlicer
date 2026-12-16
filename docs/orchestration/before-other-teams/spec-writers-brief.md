# Brief for the writers of the six specs

A working file for sub-agents. Root of the repository for this work (read and write only
here): `/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs`.

## What you are writing

One design spec, as two files in `docs/specs/`:

- `2026-12-15-<topic>-design.md`: **the spec the owner reads and approves.** The reader is
  one person acting as product manager, user interface designer and tech lead. Aim for
  200 to 300 lines. It says: the problem; what the work does; what a user sees and does,
  screen by screen in words, with the exact words shown on screen; how it behaves when
  things fail; what is kept where and who can see it; what an older page or printer
  connector does where that matters; risks and what is not known; what the owner must do
  (as near nothing as possible: only what an agent cannot do); and any choice that is the
  owner's, each in its own section with what it is, what the code does today with
  figures, each option with its cost and what a user sees under it, a recommendation and
  what is not known. No commands, no file paths inside the code, no route paths, no
  function or setting names, no requirement numbers, no step lists for builders.
- `2026-12-15-<topic>-design-details.md`: **for the agents who build it,** sectioned like
  the spec and linked from it once, marked as not needed for approval. It holds the
  code-level names, the shapes that pass between components (as changes to the named
  contracts under `contracts/`, written as "To be built"), figures and limits, error
  codes, the tests required and at which level, the fakes and what each must do, and the
  three lists the design process asks for: (1) which stated principles the design touches
  (the plan's standing requirements, the architecture's security section) and whether it
  conforms or amends; (2) which adversary each mechanism defends against (a mechanism
  that defends against the owner or a user of the same group is removed); (3) every
  load-bearing assumption about an outside system (the printer, Orca, Onshape, Sentry,
  Railway, R2), what it rests on, whether it is seen in a calibration run or believed,
  and what follows if it is wrong.

Both files end with a section **"Differences from the code as built"**: the one place
that says what exists today and must change. The body states the design as it is to be:
no "used to", no "goes away", no options considered and rejected (a choice still open for
the owner is the exception, in its own section).

If the design adds a durable entity, a kind of identifier or an id's form, the spec has a
section **"New entities and identifiers"**. If it touches a security rule (what never
rests on the server, who may do what, what reaches a log), the spec says which. If it
adds a step for the people who run the service, it says so.

Do not draw a user interface mockup and do not write HTML. Describe screens in words.
Do not write a build plan. Do not change code or contracts; edit only your two files (and
a research note where your prompt names one).

## Read first

1. `CLAUDE.md` (terms, the quality bar, the contracts' list).
2. `docs/plans/2026-12-15-before-other-groups.md`: the top-level direction.
3. `docs/orchestration/before-other-teams/owner-feedback.md`: **the owner's feedback,
   which wins wherever the document above still differs from it.**
4. `docs/orchestration/before-other-teams/code-brief.md`: how the code works today, with
   files and lines; then the brief of your area (`printer-brief.md`, `slicing-brief.md`,
   `hosting-brief.md`, `sentry-brief.md`).
5. The code and the contracts of your area. Verify every statement about today's code in
   the code itself; a brief may be wrong.
6. `docs/specs/2026-12-13-g-flex-petg-filament-design.md` as an example of a spec's form
   in this repository (it is longer than yours should be).

## The owner's direction, for every spec

- **Uncommon operations stay off the main screen.** Adding and removing printers, editing
  the configuration, choosing which profiles a group uses, making a profile, and even
  advanced settings are rare. A user slices and sends without thinking about any of them.
  All configuration is reached from one button or menu item.
- **Every user of a group is an administrator;** no user has more rights than another.
- **Less security-sensitive information on the server:** a printer's serial number,
  address and access code do not live on the server; they stay on the printer connector.
- **No old and new together for the printer connector in this work:** one printer
  connector exists and the owner upgrades it when the change ships. A deploy at any moment
  must still interrupt no user of the page (the plan's standing requirement "Deploys").
- **LAN Only Mode with Developer Mode is the only way to a printer.**
- **Orca 2.4.2 stays.**
- **No very large files:** a tree of files, grouped where it helps.
- **Sentry is for alerts and the log of the running service;** printer messages and the
  evidence for calibration runs stay in R2. Part names and printer serial numbers never
  go to Sentry; a user's name and a document's name may.
- **PenguinSlicer is not only for FRC teams:** no "student", "mentor" or "team" in any
  sentence a user reads.

## Who owns what, so six specs agree

Write only what your spec owns. Where you need something another spec owns, say what you
need from it in one or two sentences under a heading "What this design needs from the
others" and link the other spec's file by its name below; do not design it yourself.

| Spec (file topic) | Owns |
|---|---|
| `several-printers` | Printer connectors (named, several for a group) and printers (several on a connector): their identifiers and names; pairing a printer connector; adding, changing and removing a printer from the page with its serial number, address and access code passing to the printer connector and resting nowhere on the server; a printer's own status, delivery job, print stop and last ending; choosing the printer at the Send step and changing it without losing the plate; the printer-status icon for several printers; the printers' screens inside the configuration area |
| `editing-a-groups-configuration` | The one entry point to all configuration (the button or menu item) and the configuration area's frame that the other specs' screens sit in; the configuration document's shape and how it grows for the other specs; saving, two users saving at once, the record of who changed what; what an open plate does when the configuration changed under it |
| `wider-profile-catalog` | The profile catalog's reach on Orca 2.4.2 (models, standard and High Flow, filaments, process profiles) and its files; the list of what PenguinSlicer offers (a file in the repository); searching and enabling or disabling entries for a group (the screen sits in the configuration area); which printer profile a printer's model and nozzle select; a configuration that names an entry the catalog or the list has lost |
| `group-profiles` | A group's own filament profiles and process profiles: what each holds, saving one from advanced settings, editing and removing, filament settings in advanced settings and in the table of settings, how the slice service builds a group's filament profile, what the printer is told about the filament at Send |
| `other-bambu-models` | Printer delivery for Bambu Lab models other than the H2S: per-model tables from Orca's source (read, never copied), merged reports, what a user of a model never seen is told, the calibration run a first printer of a model becomes, which models can be sent to (Developer Mode) |
| `sentry` | Errors, the log of the running service, slow requests, the progress and the start and finish of long work, in Sentry; what stays in R2; what is withheld; the printer connector's lines through the relay; the regular look for errors |

Shared words (one name per thing, in every spec): group, user, administrator, printer
connector, printer, configuration, configuration area (the place all configuration is
reached from), profile catalog, offered list (the file of what PenguinSlicer offers), own
filament profile (one PenguinSlicer ships), group's filament profile, group's process
profile, plate, plate configuration, slice job, delivery job, Send step, printer-status
icon, calibration run, the people who run the service.

## How to write

The owner's prompt for prose a person reads, to follow exactly in the spec file:

> Be complete and write for a person acting as product manager, user interface designer
> and tech lead of PenguinSlicer. Be careful to not sound like AI: use active voice, be
> specific, keep sentence structure simpler.
>
> Write in a direct, practical, conversational style with understated confidence. Use plain
> English, active voice, and concrete examples. Explain not just what something does, but why
> it matters or how to think about it. Be intellectually honest about limitations, nuances,
> and trade-offs.
>
> Assume the reader is intelligent but may be unfamiliar with the subject. Use concise
> paragraphs, descriptive headings, and bullets where they improve readability.
>
> Avoid marketing hype, corporate jargon, filler, excessive emphasis, and generic
> AI-sounding language. Sound like an experienced, thoughtful person explaining something to
> a colleague rather than a marketer selling a product. Prioritize clarity over cleverness
> and substance over polish.

Sentences a user reads on screen follow the rules under "Rules" in
`contracts/error-report.md`: name who does what, plain words, what was seen and not a
guessed cause, only values that exist in that case, no contraction.

Also: impersonal documents (no author, no "we"); no time estimates, no priorities and no
order of work; state requirements and how each is verified, leaving technique to the
builder where the technique does not matter to the owner; dates with weekday and date,
Pacific; a reference to another Markdown file is a real Markdown link; a diagram is a
` ```mermaid ` block (`flowchart TB`, short node text, no styling), never ASCII art; one
name per thing throughout.

The reviewer of your spec will read `/home/agent/.claude/skills/reviewing-a-document/lenses.md`
and `/home/agent/.claude/skills/designing-a-feature/adversarial-review-lenses.md`; read
both before you write and meet them.

## Rules for commands

Read-only outside your two files. One plain command with absolute paths per call; no
`cd ... &&` chains; no `rm`; no file edits through an interpreter or heredoc (use Write
and Edit); do not run the suites, Orca, the deploy commands or anything that reaches
Railway, Cloudflare, Onshape, Sentry or a printer. Do not commit.

Your final message: the two paths, the owner's choices your spec holds (one line each),
what you need from other specs (one line each), and anything you could not settle, in at
most 20 lines.
