# A printer that PenguinSlicer cannot connect to: reference

The builder's half of
[the design](2026-12-07-printer-unreachable-design.md). That file holds the cases, every word
a user reads. This one holds the mechanisms, what travels, the tests,
and the three tables the cases rest on:
[which values exist](#appendix-a-which-values-exist-and-from-when),
[what can be observed](#appendix-b-what-can-be-observed) and
[what can have happened](#appendix-c-what-can-have-happened). The two files use the same
names.

## Terms

The design defines the connector, an outage, a case and the serial check. Further:

- The **address** is the printer's IP address as the connector holds it.
- The **status port** is the printer's port 8883, which carries its status and commands. The
  **file port** is its port 990, which takes the sliced file.
- A **try** is one attempt by the connector to connect to the printer at the address.
- The **last connection** is the last moment a message from the printer reached the connector.
- An **observation** is one thing the connector measured. An observation whose tool failed is
  **not read**. The **probe** is the set of observations the connector makes when a try fails.
- The **search** tries every address of the network the computer running the connector is on.
  **Following** is the connector moving to a new address where the serial check passed.
- A **connection value** is the access code or the address. A **connection change** is a set
  of connection values a user entered on the page for one printer.

## How a case is decided

The connector decides the case from its last try and its last probe, never from an earlier
one: a printer that rejected the access code and then stopped responding is `no_answer`, with
the rejection kept as a fact (`rejected_age_s`). The order is the design's table:
`access_code_rejected`, `connected_no_status`, `connector_computer_moved`, `other_device`,
`blocked_on_computer`, `printer_not_accepting`, `no_answer`, `not_known`. A case whose
definition needs an observation that is not read does not hold. `connector_offline` is the
relay's and holds whenever the state is `offline`.

`access_code_rejected` and `connected_no_status` come first because both mean the serial check
passed and the paired printer answered: the computer's network is then beside the point.
`connector_computer_moved` comes before `other_device` so that a computer taken to a network
where another printer has the same address is told about the network, not about the other
printer.

## The mechanisms

### The probe

The connector makes the observations of appendix B on a thread of its own: at an outage's
first failed try, when the reason of a failed try changes, and every 10 minutes (*proposed*)
while the outage lasts. Every interval and limit is a setting of the connector that the suites
set near zero.

**The file of the last connection.** At each working connection, at most once a minute, the
connector writes to a file in its home, beside its settings file: the time, the printer's
hardware address when the system gives one, the computer's own IP address toward the printer
with the size of its network, and the router's hardware address. `pair` writes the same file
when the printer answers it, marked as written by `pair`. The cases compare with this file.

### The search

While the case is `no_answer`, `other_device`, `printer_not_accepting` or
`connector_computer_moved`, the connector opens the status port at each address of the network
the computer is on now, 50 at a time, 1 second each. Where the port opens it makes the secure
connection, reads the certificate and runs the serial check. It sends nothing else: no login,
no access code. A network of 254 addresses takes about 6 seconds. A network of more than 1,022
addresses is not searched (*proposed*).

**When.** At 1, 2, 5 and 10 minutes into the outage, then every 30 minutes (*proposed*). A
printer gets a new address mostly by restarting, and a restarting printer's status port is
closed while it starts; a search at the outage's first second would find nothing. "Found"
takes an open status port and a certificate with the paired serial number, so the printer is
followed at the first search after it finished starting. How long the H2S takes to start is
not known.

While an outage lasts the connector also listens for the printer's announcement on UDP port
2021, which costs nothing and has not yet been heard from the H2S. An announcement that names
the paired serial number starts a serial check at the announced address at once.

### Following

A device at another address that passes the serial check is the paired printer. The connector
logs in there with the access code it has, writes the address to its settings file, notes
`printer_followed` and reports it. If the printer rejects the access code there, the case is
`access_code_rejected` at the new address.

An announcement alone moves nothing: it is not signed. An announced address that fails the
serial check is noted in the log (`printer_follow_refused`) and shown to nobody, since no user
can act on it.

### The serial check

The printer's certificate holds its serial number as the certificate's common name (seen once,
at [the first setup](../orchestration/printer/first-setup-at-the-h2s.md); believed for every
printer, from [a published library](https://docs.rs/crate/bambu-rs/0.1.0/source/src/tls.rs)).
The serial check reads it inside the handshake of every connection that carries the access
code, on the status port and the file port, before the login.

- The connector and the printer library use no verification today, and Python then gives the
  certificate only in its binary form. Reading the common name needs a small reader of that
  form, or a library.
- On the status port, the library's client completes the handshake, then calls its
  socket-open callback, then sends the login. The connector sets that client to swallow
  exceptions, so the check cannot stop the login by raising: it closes the socket, or replaces
  the socket's factory.
- On the file port, the check stands in a wrapper of the library's file-transfer class.

The check demands the serial number and nothing more, so it can never refuse a real printer.
It stops accidents, not a forger on the same network. Whether to also demand a known issuer or
an unchanged key waits on what the log shows.

Each working connection notes `printer_certificate` in the log: the serial number's last 4
characters, the issuer's name and a digest of the public key. Issuers named by users are
"BBL CA" and, on an H2C,
["BBL CA2 RSA"](https://forum.bambulab.com/t/mqtt-and-certificates-bbl-ca2-rsa/252942).

### A connection change

1. **The page** sends `POST /api/printer/connection-change` with `printer` (the printer
   object's new opaque `id`; nothing assumes one printer for each connector) and `values`:
   `{"access_code": "…"}` (4 to 32 printable ASCII characters, *proposed*) or
   `{"address": "…"}` (an IP address or a host name), or both.
2. **The relay** checks that the printer is the group's and paired, and that its connector
   lists the abilities `connection_change` and the value's own (`connection_value_access_code`,
   `connection_value_address`). A connector not heard from since the relay started is waited
   for, not called too old. The relay holds the change in memory for 10 minutes, replacing any
   earlier one for that printer.
3. **Every sync answer** carries `connection_change` (`{"id", "printer": <serial number>,
   "values"}`) until a sync names the `id`. A held sync is answered at once.
4. **The connector** names the `id` in its next sync, and the relay forgets the values. The
   connector adds an access code to the secrets it replaces in everything it passes on, for
   its whole run, before any try.
   - **An address** is tried at once, for 15 seconds. The connector keeps it only when a device
     there passes the serial check; otherwise it stays at the address it had.
   - **An access code** is tried at once on a connection of its own, a login and nothing more,
     whether or not the printer is connected (the connection check's login, built). Accepted,
     it is written to the settings file, and the standing connection is made again with it.
     Rejected, nothing changes. When the status port does not open, the connector keeps the new
     access code in memory, until its process ends, and tries it first at the next try the
     printer answers.
5. **The result** travels in the sync's snapshot as `connection_change` (`{"id", "results"}`),
   one result for each value: `applied`, `rejected`, `pending` (the status port does not
   open), `address_silent`, `address_other_serial`. A result makes a sync due at once.

**The printer object** carries `connection_change`: `id`, `state`, `results`, `by`, `asked_at`,
and for `address_other_serial` the other serial number's last 4 characters; never a value.
`state` is `sending`, `collected`, `done`, `not_collected` (10 minutes passed) or `forgotten`
(the connector's first sync of a new run names no `id` while a change was pending).

**Across a deploy, and two users.** The relay's memory does not survive a deploy, and for close
to a minute two relays answer. The page's tab keeps the values and the `id` in its own memory,
never in the browser's storage, until a result.

- When two status answers in a row carry **no** `connection_change`, the tab sends its change
  again, unasked, within 10 minutes of the entry. Then it forgets the values.
- When a status answer carries **another** `id`, another user's change replaced this one. The
  tab forgets its values at once, sends nothing, and shows the line for a change that was
  replaced.
- A change applied twice changes nothing. A result for an `id` the relay does not hold is
  logged and dropped.

**Refusals, and no limit of its own.** A wrong shape is `front.bad_request`; a printer not
the group's or not paired gets the existing codes. The route is counted with the other changes
a user makes to the printer, as every printer request is. The relay keeps no count of rejected
access codes and refuses no change because earlier ones were rejected: limiting tries is the
printer's job.

**Later: adding a printer from the page.** That feature would send the serial number, the
address and the access code as the connection values of a printer the connector does not hold
yet, by this route, with this wait and these results. Still needed: a connector that holds
several printers, and the name a printer has before it ever connected
([Several printers for a group](../plans/penguin-slicer-plan.md#known-future-work)).

### Security

- **Who may.** Every user of the group, as for pairing and unpairing. The route follows the
  rules of every printer request: signed in, the current group, the wizard's mark, which
  refuses a page of another site.
- **What is new.** The page now says whether an access code is right. PenguinSlicer leaves the
  limiting of access-code tries to the printer and sets none of its own. The relay's
  `connection_change` line records each try: the user, the time, the printer, the value's name
  and the result, never the access code. A run of rejections is therefore visible in the log.
  The ordinary limits of every printer request and the loop guard still apply. Whether the
  printer slows repeated wrong logins is not known.
- **Where the access code is.** Outside the connector, only in flight: the tab's memory, the
  request, the relay's memory for at most 10 minutes, the sync answers. It is never written to
  the state bucket, the log, telemetry or a page, and never sent back to a browser. A stolen
  bucket or log holds none. A stolen running front server holds at most those of the last 10
  minutes.
- **A new access code kept until the printer responds** stays in the connector's memory, where
  the access code in use already is. It adds one thing: a value any user of the group entered
  hours earlier is tried first when the printer returns, at the cost of one rejected login.
- **On the way to the connector** the access code travels as the token does. A connector given
  an `http://` address receives it in the clear, as it receives its token.
- **A wrong value cannot displace a working one.** The connector writes a value only after the
  printer accepted it, or after the serial check passed at the address.
- **The address** is not a secret. A public one is shown as "a public IP address" and left out
  of what travels.

### What travels

**In [the sync](../../contracts/connector-relay.md#post-printerconnectorsync)'s snapshot,**
with `state` `unreachable`, a key `outage`:

| Field | Meaning |
|---|---|
| `case`, `case_age_s` | The case's name, and seconds since it began to hold |
| `last_message_age_s`, `last_message_from` | Seconds since the last connection, and `run` (a message arrived in this run), `file` (from the file of the last connection, written by `run`) or `pair` (written by `pair`); both `null` when there is none |
| `tries`, `last_try_age_s`, `last_reason` | The failed tries of this outage, the last one's age and its reason |
| `rejected_age_s` | Seconds since the printer first rejected the access code in this outage, or `null` |
| `address`, `found_by` | The address in use (a private one only) and `typed`, `discovered` (both built), `entered` or `searched` |
| `ports`, `ping`, `device` | Each port `open`, `refused`, `silent` or `no_route`; `answered`, `silent` or `not_read`; `printer`, `other`, `none` or `not_read` |
| `computer` | `{"address_now", "address_then", "same_network", "same_router"}`, each `null` when not read |
| `other_serial_end` | The last 4 characters of another serial number read at the address, or `null` |
| `search` | `{"age_s", "addresses", "found"}` of the last search, or `null` |

Beside it, in any state: `followed` (`{"from", "to", "age_s"}`, for 24 hours), `model` and
`name` when the printer gave them, `os` (the system's name, as telemetry already has it) and
`connection_change`. Ages, not times, so a wrong clock on the computer changes nothing. The
connector's clock does not count a sleep on every system; it adds the sleep it detects
(`computer_slept`, built). A change of case, a result and a following each make a sync due at
once. A relay of an earlier version drops the keys it does not list
([Old and new together](../../contracts/connector-relay.md#old-and-new-together)).

**In the printer object:** `id`, `serial_end`, `address`, `outage` (the fields above, with
`lost_at` and `lost_at_least`, and the ages as of the answer), `followed`, `connection_change`,
`connector.os`, and `paired` (`{"by": {"name", "you"}, "at"}`, from the record's `paired_by`
and `paired_at`, built). With `offline`, `outage` holds only `case` `connector_offline`; the
time is the existing `silent_for_s` and `silent_at_least`.

**In the paired-printer record:** `printer_serial`; the model and the name the printer gave;
`connector_os`; `printer_lost_at` and `printer_lost_at_least`, written once at an outage's
first sync, kept through restarts as a silence's time is
([How long a printer has been silent](../../delivery/README-details.md#how-long-a-printer-has-been-silent))
and cleared when the printer is connected. Unpairing clears all of them.

**The time of loss.** `printer_lost_at` is the relay's time less `last_message_age_s` when the
connector sends one. From a connector of an earlier version it is the relay's time less the
snapshot's `report_age_s` only when the relay saw that connector connected in the same run
(the same `boot`); `report_age_s` of a run in which no message arrived counts from the
connector's start, and would show a false time. In every other case it is the relay's time
with `printer_lost_at_least`, and the page shows the third last-connected sentence.

### What is logged

So that a case nobody foresaw is understood from the server alone:

- **The connector** sends each probe as an event of its own, `printer_probe`, with every
  observation raw (each port's result and time, the ping's, the device's standing, the
  computer's addresses then and now, whether network and router are the same, the search's
  count and result, the case concluded). Also `printer_certificate`, `printer_followed`,
  `printer_follow_refused`, and `connection_change` with the `id`, the value's name and the
  result.
- **The relay** writes `printer_outage` when an outage begins, `printer_case` at each change
  of case, `printer_connected` when it ends, and `connection_change` at each change of its
  state with the user, the value's name and the result.
- **The page** writes one of its lines when it first shows a case's text, with the case.
- **No line holds an access code.** A hardware address is logged as a digest, enough to see
  that it changed. The existing lines `printer_connecting`, `printer_connect_failed` and
  `printer_connection_lost` stay as they are.

### Old and new versions together

| Pairing | What a user sees |
|---|---|
| A connector of an earlier version, a relay of now | `not_known`, with the time of loss by the rule above. The fields for a connection change answer "This printer connector is too old…" |
| A connector of now, a relay of an earlier version | The relay drops the new keys. The page shows what it shows today |
| A page of an earlier version | It ignores the new fields |
| A page of now, a front server of an earlier version | No `outage`: `not_known` without a time, and no connection change |
| Two front servers during a deploy, one of an earlier version | The page keeps the last `outage` it was given until two answers in a row lack one, so the text does not flicker |
| A connector of now with a home written by an earlier version | No file of the last connection: `last_message_from` is `null` until the printer next connects, and the cases that compare with the last connection do not hold |

### Tests

At the lowest level; no joined test, since nothing here needs real processes together.

| Level | What it holds |
|---|---|
| The connector (fake clock, the link's faults, recorded tool output for each system) | Each case from its observations, "not read" included; the order of the cases; the incident's lines replayed give `access_code_rejected`, then `no_answer` with the earlier rejection; the probe's and the search's rhythm; no access code sent before the serial check; following; each result of a connection change, with the printer connected and not; the secret guard on every access code, tried or kept |
| The simulated printer | A rejected login, closed ports, a status port that opens late, a certificate with another serial number, a new access code accepted, a second address |
| The relay (fake clock, the bench's restart and overlap) | The record's fields; the time of loss for each kind of connector; a connection change's life, its log line for each try with no value in it, and its absence from the store; each pairing of old and new |
| The front server, the contracts | No access code in a line or an error report; the examples under "To be built"; the words check |
| The wizard, on Node (fake clock) | Every text and step of every case, with each value present and absent; the tab's resend, and its forgetting when another `id` appears; the design's worked examples as fixtures |

The recorded tool output does not exist yet. It is made in a calibration run on each system,
and until then every row of appendix B that names a tool stays believed.

## Differences from the code as built

- **The connector:** the probe, the file of the last connection (written by `pair` and `run`),
  the search, following, the serial check on both ports, the connection change, the question
  for the model, the listener during `run`, the events of
  [What is logged](#what-is-logged), a sync made due by a change of case, `found_by` gaining
  `entered` and `searched`.
- **The relay:** the key `outage` kept and passed on, the record's new fields, the time of
  loss, the connection change, the lines.
- **The contracts, under "To be built":**
  [the connector and the relay](../../contracts/connector-relay.md) (the snapshot's keys, the
  answer's `connection_change`, three abilities, a fifth cause that answers a held sync, the
  event `printer_probe`);
  [the wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object)
  (the printer object's fields, the rule for `name`, the icon's word, the route, its error
  reports, its place among the counted requests);
  [the relay and its caller](../../contracts/relay-caller.md) (the call, the record's fields).
- **Printer delivery's guide and details:** "Not handled, by design" and the patches' list on
  the certificate; the rule that nothing outside the connector holds the access code, which
  gains "but in flight, for a connection change".
- **The wizard** ([its guide](../../wizard/README.md#the-printer-status-icon)): every text of
  the design in place of the two sentences of today; the heading's second line; the two
  fields; the troubleshooting details; the Send step's four lines.
- **[How to pair a printer](../guides/how-to-pair-a-printer.md):** a section on a changed
  access code or IP address, which now needs no visit to the computer; an anchor for starting
  the connector, which the steps link to.
- **[The architecture](../architecture.md):** the table of state and the security section.
- **The plan's entry** "Several printers for a group": the connection change as the route for
  adding a printer.
- **[The session at the H2S](../guides/session-at-the-h2s.md):** every row marked believed in
  appendices B and C, and the two places on the screen the design marks believed.

## Appendix A: which values exist, and from when

A sentence may use a value only in a case where this table shows it exists, and uses the
stand-in otherwise.

| Value | Where it comes from in the code | Exists from | Stand-in before then |
|---|---|---|---|
| The printer's name | The announcement heard by `pair` (`discover`, whose header names are provisional, not confirmed on the H2S), saved as `printer_name` and sent with the pairing code. Empty for a typed address, as in the incident | Pairing, only when the printer was chosen from the list of printers heard. In this design also from an announcement heard later | "Bambu Lab" and the model; else "Bambu Lab printer". Never used inside a sentence |
| The model | The announcement; else the relay's table from the serial number's first 3 characters (the row for the H2S is itself believed), at a sync, in memory only | The connector's first sync after each start of the front server. In this design asked of the printer and kept in the record | "Bambu Lab printer" |
| The serial number | Typed at `pair`, or taken from the announcement chosen; in every snapshot. `pair` finishes only when a message arrives under it, so it is the printer's own | Pairing, on the connector. On the relay from the first sync; in this design kept in the record | The heading's second line is left out |
| The address | Typed at `pair` or taken from the announcement; saved as `printer_ip` | Pairing | None needed: it exists in every case the connector observes |
| The printer's hardware address | Not read today. In this design: the neighbour table at each working connection | The first working connection of a connector of this version, when the printer is on the computer's own network | Not read: `other_device` by hardware address does not hold, and `printer_not_accepting` uses its second first sentence |
| The time the printer answered `pair` | Not kept today. In this design `pair` writes it to the file of the last connection | Pairing with a connector of this version | The third last-connected sentence |
| The time of the last connection | In memory (`PrinterLink._document_at`); sent as `report_age_s`. Lost when the connector restarts. In this design also in the file of the last connection | The printer's first message in the running connector; with this design, pairing | The third last-connected sentence |
| The time the access code was first rejected | The try's reason `access_code`, in memory | The first rejected try of the outage | The line is left out |
| The computer's IP address and network, now and at the last connection | Not read today | The first working connection of a connector of this version | `connector_computer_moved` does not hold |
| The computer's system | Telemetry's `os`; in this design also in the snapshot and the record | The connector's first report | The sentence is left out |
| Who paired, and when | The record's `paired_by` and `paired_at` | The moment the pairing code was typed on the page | None needed |
| Another serial number at the address | Not read today. In this design: the certificate | A try or a search in which a device completed the secure connection | The second form of `other_device` |
| The time the connector was last heard | The relay's memory; `silent_since` in the record once offline | The connector's first sync | "for at least" (built: `silent_at_least`) |
| When the sliced plate is deleted | The sliced file's `expires_in_s` | The slice's end | None needed on the Send step |
| The access code | Typed at `pair`; saved in the settings file; never leaves the connector | Pairing | Never shown |

**What a user typed or saw when the printer was paired.** At the computer, `pair` either listed
the printers it heard (model, name, serial number, IP address) to choose from, or asked for
"printer IP address" and "printer serial". Then it asked for "printer LAN access code",
connected, and showed a pairing code, which the user typed into the printer details. So
"serial number", "IP address" and "access code" are words every person who paired a printer
has read and typed; a name is not.

## Appendix B: what can be observed

Observations, not conclusions. Every row works for a program started by an ordinary user.

| Observation | How | Cost | Mark |
|---|---|---|---|
| The result of each try: connected; login rejected with "not authorized"; timed out; refused; no route; secure connection failed; name not found; other | The printer library's callbacks | None: built | seen: rejected and timed out in the incident (Windows); no route at the first setup (macOS) |
| A connection that closed, and the age of the last message | `printer_connection_lost` | None: built | seen |
| Each of the two ports: opens, refuses, silent, no route | A TCP connection to each, 5 seconds | Up to 10 s | seen (the connection check) |
| The serial number in the device's certificate | The secure connection on the status port, the certificate read without verifying it | Under 1 s | seen once; believed for every printer |
| The login: accepted, rejected, no answer | MQTT's answer; codes 4, 5, 134 and 135 are a rejection | 0.1 to 0.3 s in the incident | seen |
| A status message under the serial number after the login | Subscribing and asking for a whole report, 10 seconds | Up to 10 s | seen (the connection check) |
| A ping answered | The system's `ping`, one echo, 2 seconds. On Windows only a line with `TTL=` counts, since its `ping` also exits 0 for "destination host unreachable" | 2 s | believed |
| Which hardware address answers at the address | After the ping, the neighbour table. Linux: `ip neigh`, counting only REACHABLE. Windows: `netsh interface ipv4 show neighbors`, counting only Reachable (`arp -a` shows no standing). macOS: `arp -n`, which shows no standing, so the hardware address counts only when the ping was answered. A stale entry outlives a printer that was turned off, and must never read as "the printer answers". Means something only on the computer's own network | One process | believed; to be confirmed on each system |
| The computer's own IP address toward the printer | A UDP socket connected to the address, then its own name; nothing is sent | None | believed; whether macOS's block also fails this is not known, and if so it is not read |
| The size of the computer's network | `ipconfig` on Windows, `ifconfig` on macOS, `ip -o addr` on Linux | One process | believed |
| The router and its hardware address | `route print` on Windows, `netstat -rn` on macOS, `ip route` on Linux; then the neighbour table | Two processes | believed |
| The same at the last working connection | The file of the last connection | None | to be built |
| The printer's announcement | Listening on UDP 2021 (the printers also use 1990, by [Bambu Lab's list of ports](https://wiki.bambulab.com/en/general/printer-network-ports)). Windows' firewall may ask or block; macOS needs the Local Network permission; a slicer on the same computer listens on the same port; the announcement does not cross a router | None | not yet heard from the H2S |
| The search's result | [The search](#the-search) | 6 s for 254 addresses | believed |
| macOS blocking the connector | "No route" at once while `/usr/bin/nc` opens the same port | Up to 5 s | seen; macOS only |
| The computer slept | Two clocks compared around a wait | None: built | seen in the code |
| The connector's silence | The relay: no sync for 2 minutes | None: built | seen |

**What cannot be observed.** Whether the printer has power. Which Wi-Fi network the printer is
on. Why an access code changed. Whether a print or a firmware update is running during an
outage. Anything about the printer while the connector is offline. Whether a network with the
same address range and the same router is the same network.

## Appendix C: what can have happened

"Silent" means every try times out or finds no route, no ping is answered and no hardware
address answers.

| Situation | Observations | Case | Mark |
|---|---|---|---|
| The printer is turned off | Silent | `no_answer` | believed |
| The printer's screen sleeps | None: the network stays up | No outage | believed |
| The printer lost its Wi-Fi | Silent | `no_answer` | believed |
| The printer restarted, same address | A closed connection; tries that fail until it has started | `no_answer` or `printer_not_accepting` for as long as it starts, then connected | believed |
| The printer restarted and got a new address on the computer's network | Silent, or another device, at the old address; a search finds the serial number elsewhere | `no_answer` or `other_device` until the first search after it started; then followed | believed |
| The printer joined a guest network or another isolated network, same address | Silent. If the network passes pings: a ping answered, ports silent | `no_answer`. If pings pass: `printer_not_accepting`, whose step 2 is the Wi-Fi network | timeouts seen (the incident); the rest believed |
| The same, at another address | Silent at the old address; the search finds nothing | `no_answer` | believed |
| The printer has a new address on a network the computer can connect to but is not on | Silent at the old address; the search does not look there | `no_answer`; step 3 cures it | believed |
| LAN Only Mode was turned off | Ports closed while the printer answers pings (Bambu Lab lists 8883 and 990 as ports of LAN mode); or a login accepted and no status | `printer_not_accepting` or `connected_no_status` | believed |
| Developer Mode was turned off | A login accepted and no status, or status with every command refused | `connected_no_status`; a refused command is the send's own failure | believed |
| The access code was changed on the printer's screen | Login rejected | `access_code_rejected` | seen |
| The access code changed by itself after a restart or a firmware update | Login rejected. Users report it; Bambu Lab documents no rule ([a host's guide](https://help.simplyprint.io/en/article/how-to-update-bambu-lab-firmware-in-lan-only-mode-jsw77c/), [a forum thread](https://forum.bambulab.com/t/make-accesscode-static/92637)) | `access_code_rejected` | seen (the incident), cause not known |
| The printer is updating its firmware or still starting | A ping answered, ports closed; or a port open and no answer to the login; or logins rejected for a short time | `printer_not_accepting`; `access_code_rejected` cannot rule it out | believed |
| Another printer now has the address | Its certificate holds another serial number | `other_device` | believed |
| Another device that is not a printer now has the address | Another hardware address; ports refused or silent | `other_device`; without the printer's hardware address, `printer_not_accepting` in its second form | believed |
| Two printers of the same model | Nothing: every comparison is by serial number | None; the heading's serial number tells them apart | |
| The computer moved to another network that has internet | Its own IP address is in another network, or its router differs | `connector_computer_moved`, also when another printer has the same address there | believed |
| The same, where both networks use one address range and the router is not read | Silent | `no_answer`; step 4 | believed |
| The computer turned on a VPN | Its own IP address toward the printer changes; if not, silent | `connector_computer_moved`; else `no_answer`, step 4 | believed |
| The computer is asleep, off, without internet, or the connector is not running | The relay hears nothing | `connector_offline` | seen |
| macOS's Local Network permission blocks the connector | "No route" at once; the system's tool connects | `blocked_on_computer` | seen |
| A firewall on the computer, or between it and the printer, drops the connections | Silent, or a ping answered and ports silent | `no_answer` or `printer_not_accepting` | believed |
| The router restarted | The connector offline for a minute; then connected, or the printer followed | `connector_offline`, then none | believed |
| The address, serial number or access code was typed wrong at `pair` | `pair` does not finish: its own screen says which step failed | None on the page | seen in the code |
| A wrong value entered in a connection change | The connector keeps the value it had; the line under the field says so | The case that held before | to be built |
| The printer's main board was replaced | Its certificate holds another serial number | `other_device`, first form, step 4 | believed |

### The incident of Sun 2026-12-06, through the cases

From the connector's lines of that day (Windows, the address typed at `pair`). Times are
Pacific.

| Time | What the connector logged | Case under this design | What the page would have said |
|---|---|---|---|
| Until 14:15:22 | Status messages from the printer | Connected | Free |
| 14:15:38 | The connection closed; the last message was under a second old | The outage begins; the last connection is 2:15 pm | |
| 14:15:39 to 14:16:42 | Six tries, each rejected with "Not authorized" in 0.1 to 0.3 seconds | `access_code_rejected` | "The printer rejected the access code. The printer was last connected at 2:15 pm." |
| 14:17:51 | The first try that timed out, after 5 seconds | The probe runs; searches at 14:16, 14:17, 14:20 and 14:25. With no ping answered and nothing found: `no_answer` | The design's worked example 1 |
| 14:19 to 21:54 | 219 more tries, every 2 minutes, each timed out | `no_answer`; a probe every 10 minutes, a search every 30 | The same |
| Later (the owner's account; not in the file) | The printer was moved back to its network and rejected the access code | `access_code_rejected` | The design's worked example 2 |

The printer answered the first rejected login within a second of the connection closing, so at
that moment it was running and on the network. Whether it had already changed its access code,
or rejects logins while it restarts, is not known. No line of that day holds a ping, a hardware
address or the computer's network, so the `no_answer` of this table is what the design would
conclude if those were silent, as a guest network makes them. Had a user entered the new access
code on the page at any time that afternoon, the connector would have kept it and used it when
the printer came back.
