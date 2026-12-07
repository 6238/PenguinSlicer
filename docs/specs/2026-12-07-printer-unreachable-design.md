# A printer the printer connector cannot reach: design

When the printer connector cannot talk to the printer, the panel says one sentence for every
cause. In this design the printer connector finds out why, follows a printer that changed its
address, and the header chip, the printer details and the Send step say what happened, since
when in the user's own time zone, and what to check. A changed access code is typed in the
printer details and reaches the printer connector without anyone going to its computer.

Terms, as in [the design of the last print and the printer's state](2026-12-07-last-print-and-printer-state-design.md):
the **header chip** and the **printer details**. New here: an **outage** is a stretch during
which a running, paired printer connector cannot talk to the printer; the **time of loss** is
when the printer last answered it before the outage; **answered before** means the printer has
answered a running printer connector under the pairing that holds now; the **probe** is the
printer connector's look at the network when a try fails; the **finding** is the case the
probe concludes; a **settings change** is a set of named settings for one printer, typed in
the page and on its way to the printer connector, of which the access code is the first
setting.

## The probe

[The connection check](../../delivery/README-details.md#the-connection-check) runs at `pair`
and `status` only; during `run` the printer connector learns only the printer library's
reason for each failed try. The probe adds what an unprivileged program learns cheaply on
Windows, macOS and Linux:

| Evidence | How | Mark |
|---|---|---|
| Each of the printer's two ports: open, refused or silent | A TCP connect to each, 5 s, as the connection check's first step | seen |
| A ping answered | The system's own `ping`, one echo, 2 s; on Windows only a reply holding `TTL=` counts | believed |
| A device holding the address | The system's neighbour table: no entry, the printer's own hardware address (kept on that computer, never sent), or another | believed |
| The address on one of the computer's networks | The local address the system picks to reach the printer and that interface's prefix from the system's tool; a /24 when it gives none | believed |
| The printer announcing itself | `run` listens on UDP 2021, as `pair` does, for the paired serial number | believed |

It runs on its own thread at an outage's first failed try, when the library's reason changes,
and at most every ten minutes after. A tool missing or failing gives "not known", never an
error.

## The cases

Tried in order; the first that holds is the finding. "Shop H2S", the times and the addresses
are examples. "Since" is the time of loss, shown by the page in the browser's time zone:
"2:15 pm" on its day, "Sun 2:15 pm" after. The incident of Sun 2026-12-06 met two in turn:
the printer restarted onto a guest network at the same address (`no_answer`), then, moved
back, refused the old access code (`access_code`).

| Finding | Told by | Mark | What happened (printer details) | Things to check, most likely first |
|---|---|---|---|---|
| `blocked_on_computer` | "No route" to an address on the computer's own network while the system's own tool opens the port | seen at the [first setup](../orchestration/printer/first-setup-at-the-h2s.md) | "macOS on the computer running the printer connector is keeping it from Shop H2S, since 2:15 pm." | Allow the terminal app under System Settings, Privacy & Security, Local Network; start the printer connector from a new window |
| `access_code` | The printer refuses the access code, at any time | seen (the incident, and at pairing) | "Shop H2S refused the printer connector's access code at 2:16 pm." With answered before: "…, after working until 2:15 pm." | The access code shown on the printer's screen may have changed: type the new one here (below); if the printer has just restarted, wait a minute |
| `other_network` | The printer's address is outside every network of the computer | believed | "The computer running the printer connector is not on Shop H2S's network, since 2:15 pm." | The computer joined another network: connect it to the printer's |
| `not_the_printer` | A port refuses, or a ping or another device answers at the address, while the printer's ports do not open | believed | "Something at Shop H2S's address, 192.168.1.40, answers, but not as the printer, since 2:15 pm." | Another device took the address; the printer is still starting; LAN-only mode was turned off |
| `no_answer`, answered before | Every try times out or finds no route; no ping, no device in the neighbour table | seen (the incident: the address on the computer's network, nothing answering) | "Shop H2S stopped answering the printer connector at 2:15 pm." | The printer is switched off; it joined another network, such as a guest network, which can keep the address but cuts the printer off from other computers; its address changed |
| `no_answer`, never | The same, never answered before; "since" is the pairing's time | believed | "Shop H2S has not answered the printer connector since it was paired at 2:15 pm." | The printer is switched off; the printer connector runs on another computer or network than it was paired from; the address changed |
| none | An old printer connector or relay, or no probe yet | | As `no_answer` | As `no_answer` |

A printer heard announcing the paired serial number at another address is followed (below)
and makes no case unless following fails. A computer with no network at all is Offline, not a
case; for Offline the printer details give the same "since" from the silence's recorded time
("No news from the printer connector since 2:15 pm."), with "at least" when not known.

**The header chip** keeps "Offline" and gives the finding's sentence to a screen reader.
**The printer details** show the sentence, "Things to check:" with the list, then the facts
below in grey. **The Send step** shows the sentence ending ", so Send waits.", the first thing
to check, and "Your sliced plate stays ready, or download the file." Send is off throughout.

**The facts for whoever fixes it:** the printer's address and how it was found; when it last
answered; the tries failed since, the last one's age and reason in plain words; whether the
address answers a ping and the ports answer; the computer's network as a prefix
("192.168.1.0/24") and whether the address is on it. Every user of a group sees them, and
every user is an administrator who can pair the printer. A private address names nothing
outside the building's network and is on the printer's screen, so it is shown; a public
address would locate the building, so it is sent as "an address on the internet". The
computer's own address, host name, Wi-Fi name and any hardware address are never sent.

## Following the printer to a new address

When an announcement names the paired serial number at another address, the printer
connector opens the secure connection there and compares the printer's certificate with the
one recorded at the last working connection (the H2S's certificate names its serial number,
seen at the first setup, and its private key stays in the printer). The same certificate: it
logs in there, writes the new address to its settings, and notes `printer_followed` with both
addresses; the printer details keep one grey line for a day, "Shop H2S moved to 192.168.1.57
at 2:16 pm." A different certificate: it stays at the old address, notes the refusal, and the
printer details say "Shop H2S announces itself at 192.168.1.57 but did not prove it is the
same printer. Pair it again there." The check matters because an announcement is unsigned:
without it, any device on the network could claim the serial number and be sent the access
code and every print. The same check at the old address closes that gap there too. The
certificate is recorded at a pairing's first working connection.

## Typing a new access code in the printer details

**Where.** The printer details offer "Type the new access code" under the `access_code`
finding, and as a quieter link, "Change the access code", in every other state of a paired
printer. A field takes the code as the printer's screen shows it; Send code submits it.

**How it travels,** as a settings change: one general route, of which the access code is
the first setting and the address the likely second.

1. The page sends `POST /api/printer/settings-change` with `printer` (the printer object's
   new opaque `id`, never assuming one printer per printer connector) and `settings`
   (`{"access_code": "…"}`). The relay checks that the printer is the group's, paired, and
   that its printer connector lists the ability `settings_change` with each setting named,
   and holds the settings change in memory, replacing any earlier one for that printer.
2. The printer connector's next sync answer carries `settings_change`
   (`{"id", "printer": <its serial number>, "settings"}`); a held sync is answered at once.
3. The printer connector applies each setting it knows. For the access code it tries a login
   at the printer's address. Accepted: it writes the code to its settings in place of the
   old, adds it to the secrets it replaces in everything it passes on, and reconnects with
   it, with no restart. Refused: it keeps the old code. Its next sync names the change's `id`
   with a result for each setting (`applied`, `refused`, `unknown`), and the relay forgets the
   values at that sync.

**What the user sees.** The printer object gains `settings_change`, `{"state", "results",
"by", "asked_at"}`, never a value. `waiting`: "Waiting for the printer connector to collect
the new access code." `applied`: "Shop H2S accepted the new access code." and the printer
comes back. `refused`: "Shop H2S refused that access code too. Check the one on the
printer's screen and type it again." `lapsed`, when no sync collected it within ten minutes:
"The printer connector did not collect the new access code. Check that the computer running
it is on, then type the code again." A printer connector without the ability: "This printer
connector is out of date and cannot take an access code from here. Restart it to update it,
then type the code again."

**Later, adding a printer from the page** would reuse this route, its memory-only wait and
its results, with the serial number, address and access code as settings for a printer the
printer connector does not yet hold. It would still need a printer connector holding several
printers, each with its own settings and connection, and a way to name a printer before it
has ever connected, which the relay today learns from the printer connector's first sync.

**Who may.** Every user of the group, as for pairing. A user who can unpair and pair the
printer already chooses which printer connector and access code it uses, so this gives no
new power; the code is never shown back, so it cannot be read either.

**Limits.** Five settings changes a printer an hour (*proposed*). The printer connector
reports the access code applied or refused, which would otherwise let a user of the group guess the
printer's code through it; at five an hour an 8-digit code is out of reach.

**What changes in the rule that nothing outside the printer connector holds the access
code.** It becomes: outside the printer connector, a new access code exists only in flight,
in the page's request, the relay's memory until the printer connector names the change's
`id` (ten minutes at most), and that sync answer, over the front server's HTTPS. It is never
written to the state bucket, the log, any telemetry or any page; the request's line names
the route and status only. A stolen state bucket or log holds no access code; a stolen
running front server's memory holds at most a code typed in the last ten minutes. The rest of
the rule stands: the printer connector replaces every access code it holds, old and new, in
every message it passes on. The address is not yet a setting of the route: following the
printer covers a changed address, and a typed one would need its own probe and certificate
check before it is applied.

## Owner's choice: where a settings change waits

**What it is.** Whether the code waits only in the relay's memory or in the group's record
until the printer connector collects it.

**What this design does.** Memory only, ten minutes. A held sync collects it in seconds; an
idle printer connector syncs at least every 75 s.

| Option | What a user sees | What it costs |
|---|---|---|
| Memory, ten minutes | A code typed while the printer connector is off, or just before a deploy or while two relays run, lapses; the user types it again | Nothing stored; a stolen bucket reveals nothing |
| The record, until collected or a day | A code typed while the printer connector is off is collected when it comes back; deploys lose nothing | The code rests in the state bucket, readable to whoever holds the bucket. Encrypting it with the relay's key protects little, since the key sits in the same service's settings; encrypting it to the printer connector needs a public-key library the printer connector does not have |

**Recommendation: memory, ten minutes.** The case is rare and the cost of typing again is
small; an access code at rest is a lasting exposure for every group.

**Not known:** how often a printer connector is off when its code is changed.

## What travels, in the existing shapes

**Printer connector to relay**, in [the sync](../../contracts/connector-relay.md#post-printerconnectorsync)'s
snapshot: with `state` `unreachable`, a new key `unreachable` holding `finding`, `lost_age_s`
(seconds since the connection closed, on its own clock; `null` when not answered in this
run), `tries`, `last_reason`, `last_try_age_s`, `address` (private only), `found_by`, and the
probe's `ping`, `ports`, `on_network` and `computer_network`; and, after a settings change,
`settings_change` (`{"id", "results"}`). Ages, not times, so a wrong clock changes nothing. A
relay of before keeps only the snapshot's listed fields
([Old and new together](../../contracts/connector-relay.md#old-and-new-together)); the sync
answer's `settings_change` goes only to a printer connector listing the abilities
`settings_change` and, for each setting it carries, `setting_<name>` (here
`setting_access_code`), so a later setting is one more ability.

**Relay to page**, in [the printer object](../../contracts/wizard-front-server.md#the-printer-object):
`unreachable`, `null` but with `state` `unreachable`, holding `finding`, `answered_before`,
`lost_at` and `lost_age_s` (as of the answer, read on the page's clock), and the fields
above; the printer's opaque `id`; and `settings_change`, or `null`. A page of before ignores
them; a page of this
design without them shows the row "none" and no access code link.

## Where the time of loss lives

In the group's paired-printer record, as a silence's time does
([How long a printer has been silent](../../delivery/README-details.md#how-long-a-printer-has-been-silent)):
`printer_lost_at`, written once at an outage's first sync (the relay's time less
`lost_age_s`, else the last sync with the printer reachable), kept through restarts of the
printer connector and of the front server, cleared by the first sync with the printer
reachable; and `printer_answered_at`, written once a pairing. A refused write is retried at
the next sync. A settings change's results live in the relay's memory for an hour.

## What the log keeps

Each probe as a `note` of kind `printer_probe` with its raw evidence, which a relay of any
version passes through; `printer_followed` and its refusal; the relay's lines
`printer_unreachable`, `printer_finding` at each change and `printer_reachable` with
`out_for_s` and the findings passed through; `settings_change` with `group`, `by`, `id`,
the setting names and each state, never a value; and the reports of each try, unchanged.

## Tests

None joined: nothing here needs real processes together.

| Level | What it holds |
|---|---|
| Printer connector (fake clock, `link_faults`, recorded tool output) | Every row from its evidence; the incident's order gives `no_answer` then `access_code`; each system's `ping`, neighbour table and prefix; probes at most every ten minutes; following on the same certificate and not on another, the access code never sent before the check; a settings change's access code accepted, saved and reconnected with no restart, and refused with the old kept; the secret guard failing on a public address, the computer's own, or either access code in any line or report |
| Simulated printer (`test-sim`) | Controls to refuse the login with code 5 and to close its ports; a new code accepted through the real library |
| Relay (fake clock, store in memory) | `printer_lost_at` and `printer_answered_at` written once and kept across restarts; a settings change given only to a printer connector listing the ability and each setting, a setting it does not know answered `unknown`, forgotten at its `id`, lapsed at ten minutes, refused past five an hour, and absent from every store write and line |
| Front server | The request's line and every error report hold no code |
| Contract | Examples to be built for each finding and each settings change state; sentences through `check_user_words.py` |
| Wizard, Node, fake clock | Each row and state in the printer details and the Send step; "since" on its day and another in a set time zone; the code field emptied after Send code |

## Differences from the code as built

- **The printer connector:** the probe and the finding; the listener and following; the
  certificate and hardware address kept in its home; the ability `settings_change`;
  taking a new access code without a restart.
- **[The connector and the relay](../../contracts/connector-relay.md)** and
  **[the wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object):**
  the new fields, the new route and the new ability under "To be built", with examples.
- **The relay:** the two record fields, the settings change in memory, the lines.
- **The wizard** ([its guide](../../wizard/README.md#the-printer-status-icon)): the
  `unreachable` sentences replaced, the facts, the access code field, Offline's "since".
- **The rule on the access code** (the repository's CLAUDE.md, printer delivery's details,
  "Printer messages"): reworded as above.
- **[The simulated printer](../../delivery/README-details.md#the-simulated-printer):** the
  controls.
- **[The session at the H2S](../guides/session-at-the-h2s.md):** a restart, a guest network,
  a changed address and access code, and a firmware update, each read against the findings.
