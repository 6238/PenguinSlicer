# A printer the printer connector cannot reach: design

The printer connector finds out why it cannot reach the printer and finds it again at a new
address; the panel says what happened, since when and what to check; and a changed access
code is entered in the printer details.

This design owns the states `offline` and `unreachable` of
[the printer object](../../contracts/wizard-front-server.md#the-printer-object);
`not_understood` keeps the contract's rule.
[The design of the last print and the printer's state](2026-12-07-last-print-and-printer-state-design.md)
owns the printer-status icon's words (here "Offline", unchanged), the forms of a time, and how
the last print ended.

Terms: an **outage** is a stretch in which a running, paired printer connector cannot talk to
the printer; the **time of loss** is when the printer's last message reached it before the
outage; **answered before** means the printer has answered a running printer connector under
the pairing that holds now; the **probe** is the printer connector's look at the network when
a try fails; the **reach case** is what the probe concludes; the **identity check** is the
test that a device is the paired printer; a **connection value** is a value the printer
connector uses to reach one printer (the access code; the address is the likely next), and a
**connection change** is a set of them entered in the page for one printer.

## The probe

| Evidence | How | Mark |
|---|---|---|
| The printer's two ports: open, refused or silent | A TCP connect to each, 5 s | seen |
| A ping answered | The system's `ping`, one echo, 2 s; on Windows only a reply with `TTL=` counts | believed |
| A device at the address | The neighbour table after the ping, counting only an entry marked answered since (a stale one outlives a printer switched off); the printer's own hardware address is kept on that computer from each working connection | believed |
| The computer's network | The prefix of the interface the system picks for the printer, kept on that computer from each working connection; no prefix, no conclusion | believed |
| The printer's announcement | `run` listens on UDP 2021 for the paired serial number | not yet heard from the H2S |
| The printer elsewhere | The search, below | believed |

The probe runs on its own thread at an outage's first failed try, when the library's reason
changes, and at most every ten minutes; a failed tool gives "not known". Every interval and
limit is a setting the suites set near zero; each system's tool output is recorded in a
calibration run.

**The search.** While the reach case is `no_answer` or `ports_closed` and the computer's
network is the recorded one, the printer connector opens the status port at each address of
that network, fifty at a time, 1 s each (a /24 in about six seconds; none over 1,024
addresses, *proposed*), applies the identity check where one opens, and sends nothing else.
It runs at the outage's first probe and every 30 minutes (*proposed*); a network's monitoring
may notice the burst.

## The reach cases

Tried in order. Names, times and addresses are examples. "Since" is the time of loss ("since
at least" when not known). The incident of Sun 2026-12-06 met `access_code` (six refusals
in the first minute, cause not known), `no_answer` (a guest network at the same address), then
`access_code` again (the owner's account).

| Reach case | Told by | Mark | What happened (printer details) | Things to check, in order |
|---|---|---|---|---|
| `blocked_on_computer` | "No route" on the computer's own network while the system's own tool opens the port | seen at the [first setup](../orchestration/printer/first-setup-at-the-h2s.md) | "macOS on the computer running the printer connector is keeping it from Shop H2S, since 2:15 pm." | In System Settings, Privacy & Security, Local Network, allow the terminal app. Start the printer connector from a new window |
| `access_code` | The printer refuses the access code, at any time | seen (the incident) | "Shop H2S refused the access code the printer connector has, at 2:16 pm." With answered before: "It worked until 2:15 pm." | Compare the access code on the printer's screen; if it differs, enter it with Change the access code. If the printer has just restarted, wait a minute |
| `identity_changed` | The device at the address fails the identity check | believed | "The device at 192.168.1.40 is not Shop H2S: its serial number is not the one Shop H2S was set up with. The printer connector did not connect to it." | Compare the address on the printer's screen with 192.168.1.40; then as [owner's choice 1](#owners-choice-1-what-the-identity-check-rests-on) gives |
| `other_network` | The printer connector reads the computer's own network (its own address and prefix, which it can always read) and finds it is not the one the computer was on at the last working connection. This is a fact about the computer, not the printer: it says nothing of whether the printer is on, and is shown first because the printer cannot be reached from the wrong network whatever its state | believed | "The computer running the printer connector is on a different network from the one it last reached Shop H2S on, at 2:15 pm. It was on 192.168.1.0/24 and is now on 10.0.0.0/24." | Connect the computer running the printer connector to the network it was on before. If the printer was moved to the new network on purpose, enter its new address with Change the address |
| `ports_closed` | A ping or an answered neighbour entry, while the printer's ports are silent or refuse | believed | The printer's hardware address: "Shop H2S answers at 192.168.1.40, but its printer ports do not, since 2:15 pm." Another's: "Another device now answers at Shop H2S's address, 192.168.1.40." Not known: "Something answers at Shop H2S's address, 192.168.1.40, but the printer's ports do not, since 2:15 pm." | Compare the address on the printer's screen with 192.168.1.40 (last when the hardware address is the printer's). On the printer's screen, check that LAN-only mode is on (believed). Check for a firewall between the computer running the printer connector and the printer |
| `no_answer`, answered before | Every try times out or finds no route; no ping, no answered neighbour entry | timeouts seen; ping and neighbour believed | "Shop H2S stopped answering the printer connector at 2:15 pm." After a refusal in the outage: "It refused the access code at 2:15 pm before it stopped answering." | Check that the printer is switched on. On the printer's screen, check that it is on the same network as the computer running the printer connector, not a guest network, which can keep the address yet cut the printer off. Compare the address on the printer's screen with 192.168.1.40 |
| `no_answer`, never | The same, never answered before; "since" is the pairing's time | believed | "The printer at 192.168.1.40 (serial number ending 4F2A) has not answered the printer connector since it was paired at 2:15 pm." The sentence names the printer by the address and serial number it was set up with, because a printer that has never answered has given no name: a name is known only when the printer announced itself during setup, and a printer whose address was typed is otherwise called "Bambu Lab printer" | Compare the address and the serial number on the printer's screen with the ones shown; then as above; then check that the printer connector runs on the computer it was paired from |
| `not_known` | Anything else (a failed secure connection, a name not found, a login with no message), an old printer connector or relay, no probe yet | | "The printer connector cannot reach Shop H2S, since 2:15 pm." | As `no_answer` |

A printer found at a new address, by its announcement or the search, that passes the identity
check is followed: the printer connector logs in there, writes the address to its settings
file and notes `printer_followed`; the printer details keep for a day: "Shop H2S's address
changed from 192.168.1.40 to 192.168.1.57 at 2:16 pm." One that fails is not followed: "A
device at 192.168.1.57 announces Shop H2S's serial number, but gives a different serial number
when the printer connector connects to it. The printer connector still uses 192.168.1.40." and "Compare the address on the printer's screen."

**Offline**, the printer connector silent: "No news from the printer connector since 2:15
pm." and "Check that the computer running the printer connector is on and awake, and that the
printer connector is running."

**The printer-status icon** gives the sentence to a screen reader. **The printer details**
show the sentence, "Things to check:" with the list, then the facts in grey. **The Send step**
shows the sentence ending ", so Send waits.", the first thing to check, and "Your sliced plate
stays ready, or download the file." Send is off throughout.

**The facts for whoever fixes it:** the address and how it was found; when it last answered;
the failed tries, the last one's age and reason in plain words; the ping and the ports; the
computer's network as a prefix ("192.168.1.0/24") and whether it is the recorded one. Every
user of a group can pair the printer anyway, and a private address names nothing outside the
building. A public address reads "an address on the internet"; the computer's own address,
host name, Wi-Fi name and hardware addresses are never sent.

## The identity check

The access code is sent only to a device that passes the identity check, inside the handshake
of every connection that carries it (status port and file port), before the login. The
certificate names the serial number (seen once); its stability across a restart, a network
reset, an access-code change and a firmware update, and its uniqueness, are not known. Each
working connection notes `printer_identity` (the serial named, the issuer, a digest of the
public key) in the log, so real use settles them.

## Changing the access code from the page

**Where.** The printer details offer "Change the access code" for a paired printer, first
under `access_code`. A field takes the code as the printer's screen shows it; "Use this code"
submits it. While Offline the field says "The printer connector is not heard from now: the
code waits up to ten minutes for it."

The printer details offer "Change the address" the same way, first under `no_answer`,
`ports_closed` and `other_network`: the address as the printer's screen shows it travels as a
second connection value, `address` (an IP address or host name; ability
`connection_value_address`). The printer connector tries it through the identity check and
keeps it only when the paired printer answers there; otherwise it stays at the old address
and the result is `refused`. Unlike the access code, the address is not a secret and may be
logged and shown.

**How it travels.**

1. `POST /api/printer/connection-change` carries `printer` (the printer object's new opaque
   `id`; nothing assumes one printer per printer connector) and `values`
   (`{"access_code": "…"}`, 4 to 32 printable ASCII characters, *proposed*). The relay
   checks the printer is the group's and paired and its printer connector lists the abilities
   `connection_change` and `connection_value_access_code` (one not heard since the relay
   started is waited for), and holds the change in memory, replacing any earlier one.
2. Every sync answer carries `connection_change` (`{"id", "printer": <serial number>,
   "values"}`) until the `id` is named; a held sync is answered at once. It travels as the
   token does, plain HTTP included.
3. The printer connector adds the code to the secrets it replaces, for its whole run, and
   tries it through the identity check at each try for ten minutes. Accepted, it writes it to
   its settings file and reconnects, with no restart. Its next sync, at once, names the `id`
   with a result per value (`applied`, `refused`, `not_tried`, `unknown`); the relay forgets
   the values.

**Across a deploy.** The page tab keeps the code and `id` in its own memory, never the
browser's storage, until a result. When two status answers in a row no longer name the `id`,
it sends the change again, unasked, within ten minutes of the entry, then forgets the code.
A code applied twice changes nothing; a result for an unknown `id` is logged and dropped.

**What the user sees.** The printer object gains `connection_change` (`id`, `state`,
`results`, `by`, `asked_at`), never a value; the page matches the `id` to its own request.

| State | The sentence |
|---|---|
| `waiting` | "Waiting for the printer connector to collect the new access code." |
| `applied` | "Shop H2S accepted the new access code." |
| `refused` | "Shop H2S refused that access code too. Compare it with the one on the printer's screen and enter it again." |
| `not_tried` | "Shop H2S did not answer, so the new access code could not be tried. Enter it again once the printer answers." |
| `lapsed` | "The printer connector did not collect the new access code. Check that the computer running the printer connector is on, then enter the code again." |
| Out of date | "This printer connector is out of date and cannot take an access code from here. Restart it on the computer running the printer connector, then enter the code again." |
| Another user's | "Alex Chen entered a new access code at 2:20 pm. Shop H2S refused it." (each state alike) |

**Who may, and the limits.** Every user of the group, as for pairing. New is that the page
tells whether a code is right, so the relay allows five refused codes a printer an hour
(*proposed*), out of reach of guessing an 8-digit code even reset at each deploy; nothing
else counts. Past it: `delivery.connection_change_limited`, "Too many access codes were
refused for Shop H2S in the last hour." and "Enter it again after 3:40 pm." A wrong shape is
`front.bad_request`; a printer not the group's or not paired, the existing codes.

**The access code outside the printer connector** exists only in flight: the page tab's
memory, the request, the relay's memory (ten minutes at most), the sync answers. It is never
written to the state bucket, the log, telemetry or a page. A stolen bucket or log holds none;
a stolen running front server, at most codes of the last ten minutes. The printer connector
replaces every access code it holds, old, new or being tried, in all it passes on.

A later "add a printer from the page" would reuse this route, its wait and its results, with
the serial number, address and access code as connection values; it would still need a
printer connector holding several printers and a name for a printer that has never connected
([Several printers for a group](../plans/penguin-slicer-plan.md#known-future-work)).

## What travels

**In [the sync](../../contracts/connector-relay.md#post-printerconnectorsync)'s snapshot,**
with `state` `unreachable`, a key `unreachable`: `reach_case`, `reach_case_age_s`,
`last_message_age_s`, `tries`, `last_reason`, `last_try_age_s`, `refused_earlier_age_s`,
`address` (private only), `found_by`, `ping`, `ports`, `neighbour`, `network`; and
`connection_change` (`{"id", "results"}`). Ages, not times; a sleep before the outage's first
sync is added from the printer connector's sleep detection (believed). A change of reach case
or a result makes a sync due at once. A relay of before drops what it does not list
([Old and new together](../../contracts/connector-relay.md#old-and-new-together)).

**In the printer object:** `unreachable` (those fields, `answered_before`, `lost_at`,
`lost_age_s` read on the page's clock), the printer's `id`, `connection_change`. A page of
before ignores them; a page of now without them shows `not_known`.

**In the paired-printer record**, as a silence's time is
([How long a printer has been silent](../../delivery/README-details.md#how-long-a-printer-has-been-silent)):
`printer_lost_at`, written once at an outage's first sync (the relay's time less
`last_message_age_s`, else the last reachable sync), kept through restarts, cleared when the
printer answers; `printer_answered_at`, once a pairing. Unpairing clears both.

**In the log:** each probe as a `note` `printer_probe` with eight fields (`reach_case`,
`ping`, `ports`, `neighbour`, `network_same`, `network`, `found_at`, `took_ms`);
`printer_identity`; `printer_followed` and its refusal; the relay's `printer_unreachable`,
`printer_reach_case` and `printer_reachable`; `connection_change` with names and states,
never a value.

## Tests

None joined: nothing here needs real processes together.

| Level | What it holds |
|---|---|
| Printer connector (fake clock, `link_faults`, recorded tool output) | Each reach case, "not known" included; the incident's order; a stale neighbour entry ignored; the rhythms; no access code before the identity check; each result of a connection change; the secret guard on addresses and every access code |
| Simulated printer (`test-sim`) | A refused login, closed ports, another serial's certificate, a new code accepted |
| Relay (fake clock, the bench's restart and overlap) | The record fields; a connection change's life, limit and absence from store and log |
| Front server, contract | No code in a line or error report; examples to be built; `check_user_words.py` |
| Wizard, Node, fake clock | Each reach case and state; the tab's resend and forgetting |

## Owner's choice 1: what the identity check rests on

**What it is.** How the printer connector decides that a device is the paired printer before
it sends the access code, and what a device that fails does.

**What the code does today.** Any certificate is accepted on both ports, by design.

| Option | What a user sees | Security and cost |
|---|---|---|
| The serial number in the certificate, chained to Bambu's issuing certificates shipped with the printer connector | `identity_changed` only for another device | Holds against a forger and a reissued certificate; the issuers vary by model or firmware (believed, from a published integration), so a new one refuses a real printer until the list is updated |
| The serial number, and the public key recorded at the pairing's first working connection | As above, and the real printer becomes `identity_changed` if its key changes (not known when), cured only by pairing again at the computer running the printer connector | Holds against a forger; nothing shipped |
| The serial number alone | Nothing | Stops an accident, not a forger |

Each option checks inside both connections the printer library makes: the status port
through its paho client, which the printer connector already reaches into; the file port
through a wrapper of the library's file-transfer class, a closer use of upstream code than
today.

**Recommendation:** the serial number and the chain, with the key noted in the log. **Not
known:** the H2S's issuer and its stability.

## Owner's choice 2: where a connection change waits

**What it is.** Where an entered access code waits until the printer connector collects it.

**What the code does today.** The access code changes only by `pair` at the computer running
the printer connector, which rewrites its settings file.

| Option | What a user sees | What it costs |
|---|---|---|
| The relay's memory, ten minutes, sent again by the page tab | A deploy is unseen while the tab is open; a printer connector off longer lapses, and the code is entered again | Nothing stored |
| The relay's memory alone | A deploy during the wait drops it; the code is entered again | Nothing stored |
| The record, until collected or a day | A printer connector off for hours still collects it | The code rests in the state bucket; the relay's key, in the same service's settings, protects it little, and the printer connector has no public-key library to encrypt to |

**Recommendation:** the first. **Not known:** how often a printer connector is off when its
code changes.

## Differences from the code as built

- **The printer connector:** everything of the probe, the search, following, the identity
  check and the connection change.
- **Contracts, under "To be built":** [the connector and the relay](../../contracts/connector-relay.md)
  (the keys, the abilities, a fifth cause answering a held sync);
  [the wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object)
  (the fields, the route, its errors, its place among the counted requests);
  [the relay and its caller](../../contracts/relay-caller.md) (the call, the record fields).
- **Printer delivery's details:** "Not handled, by design" and "Patches" on the certificate;
  the rule on the access code.
- **The wizard** ([its guide](../../wizard/README.md#the-printer-status-icon)): the sentences,
  the facts, the field.
- **[The architecture](../architecture.md):** the state table and the security section.
- **The plan's entry** "Several printers for a group": the connection change.
- **The session at the H2S:** a restart, a guest network, changed address and access code, a
  firmware update, LAN-only mode off, the announcement.

## Adversarial review (folded in)

A review on Mon 2026-12-07 found 6 must-fix, 16 should-fix and 7 minor problems, all folded
in: the search, the identity check with honest marks, `ports_closed` by hardware address,
`not_tried`, the tab's resend across a deploy, the incident's order, `not_known`, and the
sentences. A second word on the printer-status icon was left to the sister design.
