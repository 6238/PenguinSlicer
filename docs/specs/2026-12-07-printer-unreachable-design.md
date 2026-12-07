# A printer the printer connector cannot reach: design

When the printer connector cannot talk to the printer, the panel says one sentence for every
cause. It does not say whether the printer worked before, when it stopped, or what is likely
wrong, though the printer connector knows much of that. In this design the printer connector
finds out why, the page is told, and the header chip, the printer details and the Send step
say it, with the time the printer was last heard in the user's own time zone.

Terms, as in [the design of the last print and the printer's state](2026-12-07-last-print-and-printer-state-design.md):
the **header chip** and the **printer details**. New here: an **outage** is a stretch during
which a running, paired printer connector cannot talk to the printer; the **time of loss** is
when the printer last answered the printer connector before the outage; **answered before**
means the printer has answered a running printer connector under the pairing that holds now;
the **probe** is the printer connector's look at the network when a try fails; the
**finding** is the case the probe concludes.

## The probe

[The connection check](../../delivery/README-details.md#the-connection-check) runs at `pair`
and `status` only; during `run` the printer connector learns only the printer library's
reason for each failed try (`timeout`, `refused`, `access_code`, `no_route`). The probe adds
what an unprivileged program learns cheaply on Windows, macOS and Linux:

| Evidence | How | Mark |
|---|---|---|
| Each of the printer's two ports: open, refused or silent | A TCP connect to each, 5 s, as the connection check's first step | seen |
| A ping answered | The system's own `ping`, one echo, 2 s; on Windows only a reply holding `TTL=` counts, since a router's "destination unreachable" exits 0 | believed |
| A device holding the address | The system's neighbour table after the connect: no entry, the printer's own hardware address (kept on that computer from each working connection, never sent), or another | believed |
| The address on one of the computer's networks | The local address the system picks to reach the printer (a UDP socket connected, nothing sent) and that interface's prefix from the system's tool; a /24 when it gives none | believed |
| The printer announcing itself elsewhere | `run` listens on UDP 2021, as `pair` does, and keeps the latest address heard for the paired serial number | believed |

The probe runs on its own thread at an outage's first failed try, when the library's reason
changes, and at most every ten minutes after: about fifty probes in an eight-hour outage. A
tool missing or failing gives "not known" for its row, never an error.

## The cases

Tried in order; the first that holds is the finding. "Shop H2S", the times and the addresses
are examples. "Since" is the time of loss, shown by the page in the browser's time zone:
"2:15 pm" on its day, "Sun 2:15 pm" after.

| Finding | Told by | Mark | What happened (printer details) | Things to check, most likely first |
|---|---|---|---|---|
| `blocked_on_computer` | "No route" to an address on the computer's own network while the system's own tool opens the port (the connection check's macOS row) | seen at the [first setup](../orchestration/printer/first-setup-at-the-h2s.md) | "macOS on the computer running the printer connector is keeping it from Shop H2S, since 2:15 pm." | Allow the terminal app under System Settings, Privacy & Security, Local Network; start the printer connector from a new window |
| `restarting` | The access code or the connection refused within five minutes (*proposed*) of a working connection closing in this run | seen once (refusals for under a minute) | "Shop H2S stopped answering at 2:15 pm and appears to be restarting." | Wait a few minutes; then look at the printer's screen |
| `access_code` | The access code refused at any other time | seen at pairing | "Shop H2S refuses the printer connector's access code, since 2:15 pm." | The access code on the printer's screen changed: unpair the printer and pair it again with the new one |
| `moved` | The paired serial number announced from another address | believed | "Shop H2S now announces itself at 192.168.1.57, not 192.168.1.40." | Pair the printer again at the new address, unless the printer connector follows it ([the owner's choice](#owners-choice-whether-the-printer-connector-follows-the-printer)) |
| `other_network` | The printer's address is outside every network of the computer | believed | "The computer running the printer connector is not on Shop H2S's network, since 2:15 pm." | The computer joined another network, such as a guest network: connect it to the printer's |
| `not_the_printer` | A port refuses, or a ping or another device answers at the address, while the printer's ports do not open | believed | "Something at Shop H2S's address, 192.168.1.40, answers, but not as the printer, since 2:15 pm." | Another device took the printer's address (compare the printer's screen); the printer is still starting; LAN-only mode was turned off |
| `no_answer`, answered before | Every try times out or finds no route; no ping, no device in the neighbour table | seen (the incident) | "Shop H2S stopped answering the printer connector at 2:15 pm." | The printer is switched off; it joined another network, such as a guest network; its address changed (compare the printer's screen) |
| `no_answer`, never | The same, with the printer never answered before; "since" is the pairing's time, as pairing needs the printer to answer | believed | "Shop H2S has not answered the printer connector since it was paired at 2:15 pm." | The printer is switched off; the printer connector runs on another computer or network than it was paired from; the printer's address changed |
| none | An old printer connector or relay, or no probe yet | | As `no_answer` by answered before | As `no_answer` |

The computer having no network at all is not a case: the printer connector then cannot reach
PenguinSlicer either, and the printer is Offline. For Offline the printer details give the
same "since" from the silence's recorded time ("No news from the printer connector since
2:15 pm."), with "at least" when the front server does not know it.

**The header chip** keeps the word and dot of its availability, "Offline", and gives the
finding's sentence to a screen reader. **The printer details** show the sentence, "Things to
check:" with the list, then the facts below in grey. **The Send step** shows the sentence
ending ", so Send waits.", the first thing to check, and "Your sliced plate stays ready, or
download the file." Send is off in every case.

**The facts for whoever fixes it:** the printer's address and how it was found ("typed at
pairing", "found on the network"); when it last answered; how many tries have failed since,
the last one's age and its reason in plain words ("no answer within 5 seconds"); whether the
address answers a ping and the printer's ports answer; the network of the computer running
the printer connector as a prefix ("192.168.1.0/24") and whether the printer's address is on
it; the address the printer announces itself at, when heard.

Every user of a group sees these, and every user of a group is an administrator who can unpair
and pair the printer. A private address (the private and link-local ranges) names nothing
outside the building's network and is on the printer's own screen, so it is shown. A public
address would locate the building to anyone a screenshot reaches, so it is never sent: the
facts say "an address on the internet". The computer's own address, its host name, its Wi-Fi
network's name and any hardware address are never sent.

## What travels

**Printer connector to relay:** in [the sync](../../contracts/connector-relay.md#post-printerconnectorsync)'s
snapshot, with `state` `unreachable`, a new key `unreachable`: `finding` (a word above, or
`null` before the first probe); `lost_age_s` (seconds since the connection closed, on the
printer connector's own clock, `null` when the printer has not answered in this run);
`tries`, `last_reason` (the words of `printer_connect_failed`), `last_try_age_s`; `address`
(private only, else `null`) and `found_by`; and the probe's `ping`, `ports`, `on_network`,
`computer_network` (a private prefix or `null`) and `announced_at`. Ages, not times, so a
wrong clock on that computer changes nothing. A relay of before this design keeps only the
snapshot's listed fields and drops the key, so no ability is needed
([Old and new together](../../contracts/connector-relay.md#old-and-new-together)).

**Relay to page:** in [the printer object](../../contracts/wizard-front-server.md#the-printer-object),
a new field `unreachable`, `null` but with `state` `unreachable`: `finding`,
`answered_before`, `lost_at` and `lost_age_s` (as of the answer, read on the page's clock as
the other design reads `ended_age_s`; both `null` when not known), and the printer
connector's fields above. A page of before ignores it; a page of this design without the
field shows the row "none". An old printer connector against a new relay gives `finding`
`null`, while answered before and the time of loss still come from the relay's record.

## Where the time of loss lives

In the group's paired-printer record, as a silence's time does
([How long a printer has been silent](../../delivery/README-details.md#how-long-a-printer-has-been-silent)):

- `printer_lost_at`, written once at the first sync of an outage: the relay's time less
  `lost_age_s` when given, else the relay's time of the last sync with the printer
  reachable. It stands through restarts of the printer connector (which then sends
  `lost_age_s` `null`) and of the front server, and the first sync with the printer reachable
  clears it.
- `printer_answered_at`, written once a pairing at the first sync with the printer reachable.

A refused write is logged and tried at the next sync, the relay's memory holding the time.

## What the log keeps

So that a case nobody foresaw is still read from the server: each probe as a `note` of kind
`printer_probe` with its raw evidence (each port, the ping, the neighbour table's `none`,
`printer` or `other`, the prefix, the announcement, the finding), which a relay of any
version passes through; the relay's lines `printer_unreachable` at the record's write,
`printer_finding` at each change of finding, and `printer_reachable` (`out_for_s` and the
findings passed through) at the clearing; and the existing reports of each try, unchanged.

## Tests

None joined: nothing here needs real processes together.

| Level | What it holds |
|---|---|
| Printer connector, the finding as a table | Every row from its evidence; a refusal at exactly five minutes after the loss is `restarting`, past it `access_code`, with no loss in this run `access_code`; the incident's order gives `restarting` then `no_answer` |
| Printer connector, the probe (recorded tool output) | `ping` on each system, Windows' exit 0 without `TTL=` read as silent; each system's neighbour table and prefix, /24 without it; a missing or slow tool gives not known; only the paired serial's announcement kept |
| Printer connector, rhythm (fake clock, `link_faults`) | Probes at the first failure, a change of reason and every ten minutes, never more; the snapshot key and the note; the secret guard extended to fail on a public address or the computer's own |
| Simulated printer (`test-sim`) | New controls, a login refused with code 5 and closed ports, give `restarting` and `not_the_printer` through the real library; timeouts stay at the fast level, since loopback cannot make them |
| Relay (fake clock, store in memory) | `printer_lost_at` from `lost_age_s` or the last reachable sync, written once, kept across both restarts, cleared once; `printer_answered_at` once a pairing; a refused write retried; the three lines; no key gives `finding` `null` |
| Contract | An example to be built per finding and one without the field, through `check_to_be_built.py`; every sentence through `check_user_words.py` |
| Wizard, Node, fake clock | Each row in the printer details and the Send step; "since" on its day and another, in a time zone the test sets; Offline's "since"; no field gives the row "none" |

## Owner's choice: whether the printer connector follows the printer

**What it is.** When the paired serial number announces itself at another address, whether the
printer connector moves there by itself.

**What the code does today.** The address of pairing is used until the printer is paired
again; nothing listens during `run`. The secure connection checks no certificate, so whatever
device holds the address is sent the access code.

**The risk.** An announcement is unsigned: any device on the network can claim the serial
number, and following it blindly hands that device the access code and every print. The
printer's certificate names its serial number (seen at the first setup), and its private key
stays in the printer.

| Option | What a user sees | Security |
|---|---|---|
| Follow once the new address presents the certificate recorded at the last working connection | The address changes by itself; one grey line in the printer details for a day, "Shop H2S moved to 192.168.1.57 at 2:16 pm."; Send back within a probe | A forged announcement fails before the access code is sent; the same check at the old address closes today's gap |
| Do not follow | The `moved` row: pair again at the new address | Today's gap stays |
| Follow on the serial number alone | As the first | Any device on the network takes the prints and the access code |

**Recommendation: follow after the certificate check,** recording the certificate at a
pairing's first working connection.

**Not known:** whether the H2S keeps its certificate across a firmware update (if not, it is
not followed and the user sees `moved`); whether its announcements reach the printer
connector on the networks in use; whether listening on UDP 2021 clashes with Bambu Studio on
the same computer.

## Differences from the code as built

- **The printer connector:** the probe, its rhythm and the finding; the snapshot key; the
  `printer_probe` note; the listener in `run`; the hardware address and certificate kept in
  its home; following, if chosen; `status` saying the finding.
- **[The connector and the relay](../../contracts/connector-relay.md)** and
  **[the wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object):**
  the two new fields under "To be built", with examples.
- **The relay:** the two record fields, the printer object's field, the three lines.
- **The wizard** ([its guide](../../wizard/README.md#the-printer-status-icon) and details):
  the `unreachable` sentences of `printer-sentences.js` replaced by the rows above, the facts,
  Offline's "since"; `printer-model.js` reading the field.
- **[The simulated printer](../../delivery/README-details.md#the-simulated-printer):** the two
  controls.
- **[The session at the H2S](../guides/session-at-the-h2s.md):** a restart, the printer moved
  to another network, its address changed and a firmware update, each read against the
  findings, to turn believed rows into seen ones.
