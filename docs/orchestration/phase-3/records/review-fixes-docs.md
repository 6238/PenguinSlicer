# Phase 3, lane `review-fixes-docs`: the documents' fixes of the final review

Done Sat 2026-12-05, evening, Pacific time, on the branch `phase-3/review-fixes-docs` from
`phase-3/hosting` at `742b11a`, by an agent with no owner present. Documents only: no code,
test, Makefile or setting changed. The lane `review-fixes-code` changed the code at the same
time ([its record](review-fixes-code.md)); where a document names one of its things, it uses
its names: `PENGUIN_ONSHAPE_CLIENT_ID` (a setting in `deploy/settings.toml`) and
`PENGUIN_ONSHAPE_CLIENT_SECRET` (given at Railway from `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`),
port 6238 for the Onshape calibration run, the R2 calibration run on an agent's own bucket,
the setup command trying the owner's credentials and checking at its start that everything
is present, failed sign-ins limited. That lane owns `front/README-details.md`'s "Signing
in", "Secrets and settings" and "The calibration run", `front/Makefile`'s comments,
`deploy/README.md` and the commands in `docs/guides/hosting.md`; this lane left them alone.

The closing guide is [the guide for the owner's review of phase 3](../../../phase-3-review-guide.md),
linked from [the plan](../../../plans/penguin-slicer-plan.md#where-things-stand), the root
[README.md](../../../../README.md) and [CLAUDE.md](../../../../CLAUDE.md).

## Each finding, and what was done

The documents lens's findings (M, S, N) and the security lens's F8 and notes.

| Finding | What was done |
|---|---|
| M1 | The code lane's. Here: [front-signin's record](front-signin.md) marks its calibration steps superseded (port 6238, PenguinSlicer's own names); the spec's "Onshape" names the two settings and port 6238 |
| M2 | Spec "What the owner does": the identifier is given and written into the settings file, and the section links [the owner's steps](../owner-steps.md). [The access guide](../access-for-the-agent.md): its table and step 7 store only the secret, the identifier pasted. [The front server's guide](../../../../front/README.md), "Secrets": the identifier is a setting, not a secret |
| M3 | "The address Railway's edge reports" in [the relay and its caller](../../../../contracts/relay-caller.md), [printer delivery's guide](../../../../delivery/README.md) and its details |
| S1 | The code lane's. Here: the spec's "What is not known", the hosting plan's Verification and [the owner's steps](../owner-steps.md), "What happens next", say the R2 calibration run is an agent's on its own bucket and that the setup command tries the owner's credentials |
| S2 | The two empty `staging` entries: in the spec's "What the trials leave behind" and its term "the environment", and a new section of [the hosting guide](../../../guides/hosting.md#the-two-empty-entries-in-staging) with the clicks Railway's documentation gives, what it leaves open, and the cost to production if a delete reached it; the slice service's details say where the measurement ran and where the service runs |
| S3 | The front server's guide, "A deploy that fails": worked from the records, the previous release put back first only when users are harmed |
| S4 | The front server's guide: the limits row of the stopping slice service's wait (one machine and hosted), the image built from what the deploy command uploads, the section "Whether a second Onshape app shares the allowance" removed (one app) with its two references in the details. The slice service's guide: what the host has shown. The architecture: one Onshape app; "What is undecided" names what starts a deploy and the private network. The wizard's guide: joined with the real front server's sign-in |
| S5 | Spec: the setup command, not the deploy check, refuses a public domain on the slice service; what each image's check is and where it has run |
| S6 | Spec "Differences": rows for the two contracts, the architecture's "Keeping it true", "Secrets" and "Security", and the root README. [The decision map](../../hosted-architecture/decision-map.md): D379 (the identifier a setting, one app) and D380 (a failed deploy check worked from the records). The root README names `deploy/` and the hosting guide |
| S7 | A dated line at the head of [front-signin](front-signin.md), [front-hosting](front-hosting.md) and [slice-image](slice-image.md), and a mark at each superseded ruling itself, with a link to what replaced it; [slice](slice.md) and [hosting](hosting.md) marked at the ruling |
| S8 | The hosting guide: Railway's command-line tool needed by the deploy command; the relay's key command run inside the front service's container from `railway ssh` (that its shell holds the variables is believed, said so); the development copy and PenguinCAM's development server cannot share port 6238. The front server's details: the new cookie key by `token_hex(32)`, the Onshape secret replaced through the Keychain and the setup command, both pointing at the hosting guide. The setup command's order of checks is the code lane's |
| S10 | "Deploy check", "the setup command", "hosted address", "release" and "the slice service" brought to one name in the spec, architecture, plan, both contracts, the front server's and slice service's guides and details, the hosting guide and the owner's steps. Not changed: the front row of [CLAUDE.md](../../../../CLAUDE.md), one long line the code lane may also edit (it says "the check after each deploy" twice); the code lane's `front/Makefile` comment |
| S11 | The access guide: the decided owner of the Onshape app stated in place of the choice; the date Sat 2026-12-05; no spending limit at all; it now points to the owner's steps as the steps to follow |
| S12 | Spec, Option A: the Cloudflare account's id, Railway's command-line tool and the front server's environment on GitHub's machine |
| N1 | Spec: "Adversarial review (folded in)" became "Reviews", saying briefly what each review added; the draining time stated once |
| N2 | Code spans naming Markdown files made links in the records of slice, slice-image, wizard, front-signin and front-hosting |
| N3 | `CLAUDE.md`'s wizard row names `measure-progress-hosted` |
| N4 | The front server's guide: no GitHub connection; the deploy command uploads the files |
| N5 | The hosting plan's Verification: rows for the development identity's refusal, IPv6 with IPv4, and the images' Unix users |
| F8 | The spec's "Cloudflare" and a new section [What the private network lets through](../../../specs/2026-12-05-phase-3-hosting-design.md#what-the-private-network-lets-through), and the architecture's "Security": what a flaw in Orca reaches (the Railway project's other services in the environment, the internet), and that the other services reach the slice service's interface, which has no sign-in; each closing with its cost; what is not known; left to the owner |
| F9 (note) | The spec's "What is not known": a client's IPv6 address through Railway's edge and the limit on pairing-code offers |

**Dates.** Several documents dated work of Sat 2026-12-05 evening (Pacific) as
"Sun 2026-12-06", the date in UTC: corrected in the slice service's and the front server's
details, and the documents lens's own report carried the same slip.

## Rulings

- **The private network is a known limit, not a decision.** Closing it has a cost each way
  (Orca's own network, a seventh secret and a contract change, or a Railway project of its
  own against the owner's decision), so the spec states the options with their costs and
  leaves it to the owner, with no recommendation. That the private network spans the Railway
  project's environment is believed from Railway's documentation, marked so.
- **The staging entries are left, and the guide says leaving them costs nothing known.**
  Railway's documentation does not say whether a delete made in one environment reaches
  `production`; removing them is the Railway project's owner's.
- **D380 is dated with the owner's decision of Sat 2026-12-05** (D377), since the spec's rule
  for a failed deploy check is "as the owner decided".
- **The access guide is kept as the record of the trials' access**, its open choice replaced
  by the decision; it points to the owner's steps.
- **The closing guide repeats the first deploy's commands** and says the hosting guide's are
  right where they differ, since the code lane may change them.
- **The development copy's port** (6238, shared with PenguinCAM's development server) is
  stated as a limit in the spec and the hosting guide.

## Not verified here

- Railway's dashboard clicks for the staging entries (from Railway's documentation, read
  Sat 2026-12-05 evening: services guide, project members, environments, the CLI page).
- That `railway ssh` into the front service gives the service's variables.
- The code lane's names and behaviour as merged: this lane wrote them as the design.

## Checks

```
python3 contracts/scripts/check_user_words.py
python3 contracts/scripts/check_to_be_built.py
python3 contracts/scripts/check_no_old_name.py
python3 contracts/scripts/make_nesting_plates.py --check
python3 contracts/scripts/make_settings_bounds.py --check
```

All five passed, Sat 2026-12-05 evening. The suites hold no test of the documents' links; the
relative links and anchors of every changed Markdown file were checked with a throwaway
script outside the repository: all resolve but the link to the code lane's record (written
by that lane) and four links to `#shadows` in the slice service's details, which were broken
before this lane.
