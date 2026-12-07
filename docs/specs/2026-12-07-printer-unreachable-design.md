# A printer that PenguinSlicer cannot connect to: design

When PenguinSlicer cannot connect to the paired printer, the printer details say what was
observed, when the printer was last connected, and what to check, in that order. The printer
connector finds a printer whose IP address changed and reconnects by itself. A user changes
the access code or the IP address from the page, without going to the computer running the
printer connector.

This design owns what the page shows in the states `offline` and `unreachable` of
[the printer object](../../contracts/wizard-front-server.md#the-printer-object).
[The design of the last print and the printer's state](2026-12-07-last-print-and-printer-state-design.md)
owns the forms a time is shown in ("2:15 pm", "Sat 2:15 pm", "28 Nov, 2:15 pm"), the badge and
how the last print ended. It leaves the printer-status icon of a printer that cannot be reached
to this design.

The order of this document: the cases and the exact text a user reads come first. The tables
the cases rest on (which values exist when, what the connector can observe, what can have
happened in the world) are appendices [A](#appendix-a-which-values-exist-and-from-when),
[B](#appendix-b-what-can-be-observed) and [C](#appendix-c-what-can-have-happened).

## Terms

- The **connector** is the printer connector, the program that links PenguinSlicer to the
  printer. A user reads "the printer connector" and "the computer running the printer
  connector".
- The **address** is the printer's IP address as the connector holds it. A user reads "IP
  address".
- A **try** is one attempt by the connector to connect to the printer at the address.
- An **outage** is a stretch in which a running, paired connector has no connection to the
  printer.
- The **last connection** is the last moment a message from the printer reached the connector.
  A user reads "last connected".
- An **observation** is one thing the connector measured, such as "port 8883 did not respond".
  The **probe** is the set of observations the connector makes when a try fails.
- A **case** is a set of situations in the world that give the same observations. The
  connector cannot tell the situations of one case apart, so one case has one text.
- The **serial check** compares the serial number in a device's certificate with the paired
  printer's serial number.
- The **search** tries every address of the network the computer running the connector is on.
  **Following** is the connector moving to a new address where the serial check passed.
- A **connection value** is a value the connector needs to connect to one printer: the access
  code or the address. A **connection change** is a set of connection values a user entered on
  the page for one printer.

Marks: **seen** means seen in the code or in real use; **believed** means read from a source
or reasoned, and not yet seen at the H2S. Example values are used throughout: the address
192.168.1.40, the new address 192.168.1.57, serial numbers ending in 4F2A and 9C31, the user
Alex Chen.

## How a printer is named

Every message calls the paired printer "the printer". A group has one printer, and each
message stands under that printer's heading, so the words are never ambiguous and never need
a value that might not exist.

The heading of the printer details carries what tells this printer from another:

```
Bambu Lab H2S
Serial number ending in 4F2A · IP address 192.168.1.40
```

- **The name** is, in order: the name the printer announced on the network ("Shop H2S"); else
  "Bambu Lab" and the model ("Bambu Lab H2S"); else "Bambu Lab printer". It is never empty. A
  printer set up by a typed IP address has announced nothing, so it is "Bambu Lab H2S" once
  the model is known from its serial number, which is at the connector's first sync.
- **The serial number** is the one a user typed, or chose from a list, when the printer was
  set up. On the H2S's screen it is under Settings, on the page Device and Serial Number
  (seen). Only its last 4 characters are shown.
- **The IP address** is the one the connector uses now. On the H2S's screen it is under
  Settings, on the page LAN Only, with the access code and the switches for LAN Only Mode and
  Developer Mode (seen).

When the connector is connected, it asks the printer for its model and keeps the answer, and
it keeps the name from any announcement it hears. Both are written to the paired-printer
record, so the name does not fall back to "Bambu Lab printer" after a restart of the front
server ([owner's choice 5](#owners-choice-5-how-a-printer-is-named)).

A line of the heading is left out when its value does not exist
([appendix A](#appendix-a-which-values-exist-and-from-when)). The printer-status icon's
sentence for a screen reader is the only message that uses the name: "Bambu Lab H2S is
offline." followed by the case's first sentence.

## The cases

There are nine. The first is observed by the front server; the others by the connector. They
are tried in the order of the table and the first that holds decides. Each row says what
defines the case, which situations it covers, and what it cannot rule out.
[Appendix C](#appendix-c-what-can-have-happened) shows that every situation falls in a case.

| Case | Defined by these observations | Situations it covers | Cannot rule out | Mark |
|---|---|---|---|---|
| `connector_offline` | The front server has had no sync from the connector for 2 minutes | The computer is off, asleep or without internet. The connector is not running. The computer moved to a network with no internet | Anything about the printer, which nothing is watching | seen |
| `access_code_rejected` | The printer answered the login at the address with "not authorized" | The access code was changed on the printer's screen. The access code changed after a restart or a firmware update. A wrong access code was entered | A printer that rejects logins for a short time while it starts | seen (the incident) |
| `connected_no_status` | The printer accepted the login and sent no status within 10 seconds | LAN Only Mode or Developer Mode is off. The printer is still starting | Which of the two | believed |
| `other_device` | A device answers at the address, and either its certificate holds another serial number, or its hardware address is not the printer's and the computer has not changed networks | Another printer or device was given the address. Two devices use one address | Where the paired printer is now, unless the search finds it | believed |
| `computer_network_changed` | No device answers the login, and the computer's own IP address is in another network than at the last connection, or its router has another hardware address | The computer was taken to another network or changed Wi-Fi. A VPN was turned on. The router was replaced | Whether the printer is also off | believed |
| `blocked_on_computer` | macOS only: the try ends at once with "no route", and the system's own tool opens the same port | macOS's Local Network permission is off for the terminal app, or the terminal session is older than the permission | Nothing known | seen (the first setup) |
| `printer_not_accepting` | The address answers a ping, or the printer's own hardware address answers there, or a port refuses; and the status port does not open | The printer is starting or updating its firmware. LAN Only Mode is off. A firewall or an isolated network passes pings and blocks the ports | Without the printer's hardware address: that the device is not the printer | believed |
| `no_answer` | Every try times out or finds no route; no ping is answered; no hardware address answers at the address; the computer's network is unchanged; the search found nothing | The printer is off. The printer lost its Wi-Fi. The printer joined a guest network or another isolated network, at the same address or another. The printer has a new address outside the computer's network. The router is restarting | Which of these. A computer that moved to a network with the same address range and a router the connector cannot read | timeouts seen (the incident); the rest believed |
| `not_known` | Anything else: a failed secure connection, an address that is a name and is not found, a connector of an earlier version, no probe yet | | Everything | |

Three situations are no case because no outage follows. A printer that restarted and got a new
address on the computer's network is found by the search and followed, usually within a
minute. A printer that restarted at the same address reconnects at the next try. A router that
restarted is first `connector_offline`, then one of the two.

**Why each case exists.** A case stays only if it sends the user somewhere different:

| Case | Where the user goes |
|---|---|
| `connector_offline` | To the computer running the connector |
| `access_code_rejected` | To the printer's screen for the access code, then the field on the page |
| `connected_no_status` | To the printer's screen for two switches |
| `other_device` | To the printer's screen for the IP address, then the field on the page |
| `computer_network_changed` | To the computer's Wi-Fi or VPN |
| `blocked_on_computer` | To macOS's settings on the computer |
| `printer_not_accepting` | To wait, then to the printer's switches |
| `no_answer` | To the printer's power, then its Wi-Fi, then its IP address |
| `not_known` | The same as `no_answer`, with the reason shown for whoever is fixing it |

**What is not a case.** "The printer was turned off" and "the printer joined a guest network"
give the same observations, so they are one case, `no_answer`, whose list starts with the more
likely. "The printer never worked" is not a case either: `pair` saves a printer only after the
printer answered it, so every paired printer was connected at least once, at setup
([appendix A](#appendix-a-which-values-exist-and-from-when)). The difference is in the second
sentence of the text.

## What a user reads

### The second sentence: when the printer was last connected

Every case but `connector_offline` has this as its second sentence. The time is in the
browser's time zone, in the sister design's forms.

| What is known | The sentence |
|---|---|
| A message from the printer reached the running connector | "The printer was last connected at 2:15 pm." |
| The printer answered at setup and has not connected since | "The printer has not been connected since it was set up at 2:15 pm." |
| No time of a last connection (a connector of an earlier version that restarted during the outage) | "The printer has been disconnected since at least 2:15 pm." |

In the third row the time is when the front server first learned of the outage.

### The text of each case

The printer details show, in order: the heading; the first sentence and the second sentence;
the heading "What to check" with a numbered list; the fields for a connection change; then
"Troubleshooting details" in grey.

**`connector_offline`**

> The printer connector is offline. PenguinSlicer last heard from it at 2:15 pm.
>
> The printer connector is the program that links PenguinSlicer to the printer. PenguinSlicer
> cannot tell whether the printer is on until the printer connector is back online.
>
> What to check
> 1. Check that the computer running the printer connector is on, awake and connected to the
>    internet.
> 2. Check that the printer connector is still running on that computer. If its window was
>    closed, start it again.

When the front server has no time of the last sync, the second sentence of the first line is
"PenguinSlicer has not heard from it for at least 12 minutes."

**`access_code_rejected`**

> The printer rejected the access code. The printer was last connected at 2:15 pm.
>
> What to check
> 1. On the printer's screen, open Settings, then LAN Only, and read the access code.
> 2. Enter it under "Change the access code" below.

The field for the access code is open.

**`connected_no_status`**

> PenguinSlicer connected to the printer, but the printer is not sending its status. The
> printer was last connected at 2:15 pm.
>
> What to check
> 1. On the printer's screen, open Settings, then LAN Only. Check that LAN Only Mode and
>    Developer Mode are both on.
> 2. If both are on, turn the printer off and on.

**`other_device`**, when the certificate holds another serial number:

> A different printer is at IP address 192.168.1.40. Its serial number ends in 9C31.
> PenguinSlicer is paired with the printer whose serial number ends in 4F2A. That printer was
> last connected at 2:15 pm.
>
> What to check
> 1. On the paired printer's screen, open Settings, then LAN Only, and read the IP address.
> 2. If it is not 192.168.1.40, enter it under "Change the IP address" below.
> 3. If it is 192.168.1.40, this printer is not the one that was paired. Unpair the printer
>    below, then pair this one.

**`other_device`**, when only the hardware address differs:

> A different device is now at IP address 192.168.1.40. The printer was last connected there
> at 2:15 pm.
>
> What to check
> 1. On the printer's screen, open Settings, then LAN Only, and read the IP address.
> 2. If it is not 192.168.1.40, enter it under "Change the IP address" below.
> 3. If it is 192.168.1.40, two devices are using the same IP address. Turn off the other
>    device, or give it another IP address.

**`computer_network_changed`**, when the computer's IP address is in another network:

> The computer running the printer connector changed networks. Its IP address was
> 192.168.1.23 when the printer was last connected at 2:15 pm. Its IP address is now
> 10.0.0.57.
>
> What to check
> 1. Connect that computer to the network the printer is on.
> 2. If that computer uses a VPN, turn the VPN off.
> 3. If the printer was moved to the new network too, read its IP address on the printer's
>    screen (Settings, then LAN Only). Enter it under "Change the IP address" below.

When only the router differs, the first lines are: "The computer running the printer connector
is using a different router than when the printer was last connected at 2:15 pm." The list is
the same.

**`blocked_on_computer`**

> macOS is blocking the printer connector from the local network. The printer was last
> connected at 2:15 pm.
>
> What to check
> 1. On the computer running the printer connector, open System Settings, then Privacy &
>    Security, then Local Network. Turn on the switch for the terminal app that runs the
>    printer connector.
> 2. Open a new terminal window and start the printer connector again from there.

**`printer_not_accepting`**, when the printer's own hardware address answers:

> The printer is on the network at IP address 192.168.1.40, but it is not accepting
> connections. The printer was last connected at 2:15 pm.
>
> What to check
> 1. If the printer was just turned on, or is updating its firmware, wait 2 minutes.
> 2. On the printer's screen, open Settings, then LAN Only. Check that LAN Only Mode and
>    Developer Mode are both on.
> 3. On the same page, read the IP address. If it is not 192.168.1.40, enter it under "Change
>    the IP address" below.
> 4. Turn the printer off and on.

When the hardware address is not known, the first sentence is: "A device responds at IP address
192.168.1.40, but it is not accepting connections. It may be the printer or another device."
The list is the same.

**`no_answer`**

> PenguinSlicer cannot connect to the printer. Nothing responds at its IP address,
> 192.168.1.40. The printer was last connected at 2:15 pm.
>
> What to check
> 1. Check that the printer is turned on.
> 2. On the printer's screen, check which Wi-Fi network the printer is on. It must be the same
>    network as the computer running the printer connector. A guest network will not work.
> 3. On the printer's screen, open Settings, then LAN Only, and read the IP address. If it is
>    not 192.168.1.40, enter it under "Change the IP address" below.
> 4. Check that the computer running the printer connector is on its usual network and is not
>    using a VPN.

When the printer rejected the access code earlier in the same outage, one line follows the
second sentence: "At 2:16 pm the printer rejected the access code. Check the access code when
the printer is back online." It would have told the user of the incident, six hours early,
that the access code would be rejected again.

**`not_known`**

> PenguinSlicer cannot connect to the printer. The printer was last connected at 2:15 pm.

The list is that of `no_answer`.

### The printer-status icon

The icon reads "Offline" with its red dot in all nine cases
([owner's choice 4](#owners-choice-4-the-icons-word)). A screen reader hears the name and the
case's first sentence: "Bambu Lab H2S is offline. The printer rejected the access code." When
an ending is news, the sister design's badge and sentence follow.

### The Send step

Send is off in all nine cases. The step shows four lines:

1. The case's first sentence.
2. "Send is off until the printer is connected."
3. The first item of "What to check".
4. "Your sliced plate stays ready. You can also download the file."

For `connector_offline`, line 2 is "Send is off until the printer connector is back online."

### Troubleshooting details

Under the list, in grey, for whoever is fixing the problem. Each line is shown only when its
value exists.

| Line | Example |
|---|---|
| The tries | "Tries since 2:15 pm: 4. Last try at 2:23 pm: no response after 5 seconds." |
| The ports | "Port 8883: no response. Port 990: no response." (or "open", "refused") |
| The ping | "Ping: no response." (or "Ping: response in 3 ms.") |
| The device at the address | "Device at 192.168.1.40: the printer." (or "another device", "none") |
| The computer | "Computer running the printer connector: 192.168.1.23, the same network as at 2:15 pm." |
| The search | "Searched 254 addresses at 2:18 pm. The printer was not found." |
| How the address is known | "IP address typed at setup." (or "found on the network", "entered here by Alex Chen at 2:30 pm", "found by the search at 2:16 pm") |

The last try's reason is one of: "no response after 5 seconds", "connection refused", "no
route to that address", "the printer rejected the access code", "the secure connection
failed", "the address was not found".

Every user of a group can pair the printer, so these lines show a user nothing a user could
not already learn. An IP address that is not a private one is shown as "a public IP address".
The computer's name, its Wi-Fi network's name and every hardware address stay on the computer
and in no line.

### A printer that was followed

Not an outage. After the connector followed the printer, the printer details show for 24
hours, under the printer's status:

> The printer's IP address changed from 192.168.1.40 to 192.168.1.57 at 2:16 pm. PenguinSlicer
> found the printer by its serial number and reconnected.

### Worked examples

The whole printer details as a user sees them.

**1. The incident, at 2:20 pm.** The printer rejected six logins in the first minute, then
stopped responding.

```
Bambu Lab H2S                                              Offline
Serial number ending in 4F2A · IP address 192.168.1.40

PenguinSlicer cannot connect to the printer. Nothing responds at its
IP address, 192.168.1.40. The printer was last connected at 2:15 pm.

At 2:16 pm the printer rejected the access code. Check the access code
when the printer is back online.

What to check
1. Check that the printer is turned on.
2. On the printer's screen, check which Wi-Fi network the printer is
   on. It must be the same network as the computer running the printer
   connector. A guest network will not work.
3. On the printer's screen, open Settings, then LAN Only, and read the
   IP address. If it is not 192.168.1.40, enter it under "Change the
   IP address" below.
4. Check that the computer running the printer connector is on its
   usual network and is not using a VPN.

Change the IP address        Change the access code

Troubleshooting details
Tries since 2:15 pm: 8. Last try at 2:20 pm: no response after 5 seconds.
Port 8883: no response. Port 990: no response.
Ping: no response.
Device at 192.168.1.40: none.
Computer running the printer connector: 192.168.1.23, the same network
as at 2:15 pm.
Searched 254 addresses at 2:18 pm. The printer was not found.
IP address typed at setup.

Last print finished 10:18 am (Alex Chen)
```

Item 2 is what was wrong.

**2. The incident, after the printer was moved back to its network.**

```
Bambu Lab H2S                                              Offline
Serial number ending in 4F2A · IP address 192.168.1.40

The printer rejected the access code. The printer was last connected
at 2:15 pm.

What to check
1. On the printer's screen, open Settings, then LAN Only, and read the
   access code.
2. Enter it under "Change the access code" below.

Change the access code
New access code  [________]   Save

Change the IP address

Troubleshooting details
Tries since 2:15 pm: 229. Last try at 10:02 pm: the printer rejected
the access code.
Port 8883: open. Port 990: open.
IP address typed at setup.
```

After Save: "Sending the new access code to the printer connector.", then "The printer
accepted the new access code." and the icon reads Free.

**3. A printer that was set up and has not connected since.** The connector was started later,
on another day.

```
Bambu Lab H2S                                              Offline
Serial number ending in 4F2A · IP address 192.168.1.40

PenguinSlicer cannot connect to the printer. Nothing responds at its
IP address, 192.168.1.40. The printer has not been connected since it
was set up Sat 2:15 pm.

What to check
(the four items of example 1)
```

The name is "Bambu Lab H2S" because the serial number's first characters name the model. Before
the connector's first sync after a restart of the front server, a record written by an earlier
version reads "Bambu Lab printer", and the line with the serial number is left out.

## Changing the access code or the IP address from the page

The printer details offer "Change the access code" and "Change the IP address" for every paired
printer. Each opens a field and a Save button. The access code's field is open under
`access_code_rejected`.

| Field | Label | Under the field |
|---|---|---|
| Access code | "New access code" | "The access code is on the printer's screen under Settings, then LAN Only." |
| IP address | "New IP address" | "The IP address is on the printer's screen under Settings, then LAN Only." |

**What the user reads after Save.** One line under the field, replaced as the connection change
moves on.

| What happened | The line |
|---|---|
| The front server holds it; the connector has not collected it | "Sending the new access code to the printer connector." |
| The same, and the connector is offline | "The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes." |
| The connector did not collect it in 10 minutes | "The printer connector stayed offline, and the new access code was not sent. Check that the computer running the printer connector is on. Then enter the access code again." |
| The printer accepted the access code | "The printer accepted the new access code." |
| The printer rejected it | "The printer rejected that access code too. Compare it with the access code on the printer's screen and enter it again." |
| The connector has it and cannot connect to the printer | "PenguinSlicer cannot connect to the printer right now. It will try the new access code when the printer is back online." |
| The connector restarted before it could try the access code | "The printer connector restarted before it could try the new access code. Enter the access code again." |
| The paired printer answered at the new address | "The printer is connected at 192.168.1.57." |
| Nothing answered at the new address | "PenguinSlicer could not find a printer at 192.168.1.57. It is still using 192.168.1.40. Compare the IP address with the printer's screen and enter it again." |
| A device with another serial number answered there | "The printer at 192.168.1.57 has a different serial number, ending in 9C31. PenguinSlicer is still using 192.168.1.40." |
| The connector is of an earlier version | "This printer connector is too old to take changes from this page. Restart the printer connector on its computer. Then enter the access code again." |
| Five access codes were rejected within the hour | "The printer rejected 5 access codes in the last hour. Wait until 3:40 pm. Then enter the access code again." |
| Another user's change | "Alex Chen entered a new access code at 2:20 pm. The printer rejected it." (each outcome alike) |

For the IP address the lines read "the new IP address" where these read "the new access code".

## How the messages are written

These rules hold for every sentence above and for every sentence added later. They sit beside
the rules of [the error report](../../contracts/error-report.md): what happened first, then one
thing to do; no contractions; "the computer running the printer connector"; no word of the
inside of the service.

1. **Write what a support engineer would say aloud to a person standing at the printer.**
2. **The subject is the thing that acted, and it does a plain thing.** The printer is off. The
   printer rejected the access code. PenguinSlicer cannot connect.
3. **Say what was observed, not a guess at its cause.** The causes are the items of "What to
   check".
4. **Use the words people use:** offline, online, connect, connected, rejected, turned off,
   restart, Wi-Fi, network, IP address, access code, serial number. Never: identity, prove,
   reach, state, answer as a verb for a device, "no news", "is not heard from".
5. **Two short sentences, not one joined by a colon, a semicolon or "so".**
6. **Never describe the mechanism.** If a wait matters, say what PenguinSlicer will do and for
   how long.
7. **Numbers are digits.** Times are in the reader's time zone.
8. **A sentence uses only values that exist in its case**
   ([appendix A](#appendix-a-which-values-exist-and-from-when)). The printer is "the printer".
9. **Each item of "What to check" is one action**, with where to find the thing: the screen's
   page, the switch's name.
10. **Read each message alone and ask whether a person would say it.** Rewrite it if not.

Sentences of the first draft of this design, and what replaced them:

| Before | After |
|---|---|
| "The printer connector is not heard from now: the code waits up to ten minutes for it." | "The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes." |
| "The device at Shop H2S's address, 192.168.1.40, did not prove it is Shop H2S, so the printer connector sent it nothing." | "A different printer is at IP address 192.168.1.40. Its serial number ends in 9C31." |
| "No news from the printer connector since 2:15 pm." | "The printer connector is offline. PenguinSlicer last heard from it at 2:15 pm." |
| "macOS on the computer running the printer connector is keeping it from Shop H2S, since 2:15 pm." | "macOS is blocking the printer connector from the local network." |
| "Shop H2S has not answered the printer connector since it was paired at 2:15 pm." | "The printer has not been connected since it was set up at 2:15 pm." |
| "Shop H2S refused the access code the printer connector has, at 2:16 pm." | "The printer rejected the access code." |
| "The computer running the printer connector moved to another network after 2:15 pm." | "The computer running the printer connector changed networks. Its IP address was 192.168.1.23 when the printer was last connected at 2:15 pm. Its IP address is now 10.0.0.57." |
| "Bambu Lab H2S does not answer the computer the printer connector runs on. Check that the printer is switched on and on its network." | "PenguinSlicer cannot connect to the printer. Nothing responds at its IP address, 192.168.1.40." and the list of `no_answer` |

## The mechanisms

### The probe

The connector makes the observations of [appendix B](#appendix-b-what-can-be-observed) on a
thread of its own: at an outage's first failed try, when the reason of a failed try changes,
and every 10 minutes (*proposed*) while the outage lasts. A tool that fails or is missing gives
"not known" for its observation, and a case whose definition needs that observation does not
hold. Every interval and limit is a setting of the connector that the suites set near zero.

At each working connection the connector writes to a file in its home, beside its settings
file: the time, the printer's hardware address when the system gives one, the computer's own
IP address toward the printer with its network, and the router's hardware address. `pair`
writes the same file when the printer answers it. These are what the cases compare with.

### The search

While the case is `no_answer`, `other_device`, `printer_not_accepting` or
`computer_network_changed`, the connector opens the status port at each address of the network
the computer is on now, 50 at a time, 1 second each. Where the port opens it makes the secure
connection, reads the certificate and runs the serial check. It sends nothing else: no login,
no access code. A network of 254 addresses takes about 6 seconds. A network of more than 1,022
addresses is not searched (*proposed*). The search runs at the outage's first probe and every
30 minutes (*proposed*). A network's monitoring may notice it
([owner's choice 3](#owners-choice-3-whether-the-connector-searches-its-network)).

While it runs, the connector also listens for the printer's announcement on UDP port 2021,
which costs nothing and has not yet been heard from the H2S.

### Following

A device at another address that passes the serial check is the paired printer. The connector
logs in there with the access code it has, writes the address to its settings file, notes
`printer_followed` and reports the change. If the printer rejects the access code there, the
case is `access_code_rejected` at the new address.

An announcement alone moves nothing: it is not signed, so the connector goes to the announced
address and runs the serial check first. An announcement whose address fails the serial check
is noted in the log (`printer_follow_refused`) and shown to nobody, since no user can act on
it.

### The serial check

The printer's certificate holds its serial number as the certificate's common name (seen once,
at [the first setup](../orchestration/printer/first-setup-at-the-h2s.md); believed for every
printer, from a published library). The serial check reads it inside the handshake of every
connection that carries the access code, on the status port and the file port, before the
login. A device whose certificate holds another serial number, or none, never receives the
access code. What more the check should demand is
[owner's choice 1](#owners-choice-1-what-the-serial-check-demands).

Each working connection notes `printer_certificate` in the log: the serial number's last 4
characters, the issuer's name and a digest of the public key. Real use then shows whether the
key is the same after a restart, a firmware update and a change of the access code, none of
which is known.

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
   "values"}`) until a sync names the `id`. A held sync is answered at once. It travels as the
   connector's token does.
4. **The connector** names the `id` in its next sync, and the relay forgets the values. The
   connector adds an access code to the secrets it replaces in everything it passes on, for
   its whole run, before any try.
   - **An address** is tried at once, for 15 seconds. The connector keeps it only when a device
     there passes the serial check. Otherwise it stays at the address it had.
   - **An access code** is tried at the next connection the printer answers, before the access
     code the connector has. Accepted, it is written to the settings file. Rejected, the
     connector goes back to the one it had. Until the printer answers, the connector keeps the
     new access code in memory only, until its process ends.
5. **The result** travels in the sync's snapshot as `connection_change` (`{"id", "results"}`),
   one result for each value: `applied`, `rejected`, `pending` (the printer has not answered
   yet), `no_answer` and `other_device` (an address). A result makes a sync due at once.

**What the printer object carries.** `connection_change`: `id`, `state`, `results`, `by`,
`asked_at`, and for a refused address the other serial number's last 4 characters; never a
value. `state` is `sending`, `collected`, `done`, `not_collected` (10 minutes passed) or
`forgotten` (the connector restarted with the change pending: its first sync of a new run
names no `id`). The page compares the `id` with its own request to tell its user's change from
another user's.

**Across a deploy.** The relay's memory does not survive a deploy, and for close to a minute
two relays answer. So the page's tab keeps the values and the `id` in its own memory, never in
the browser's storage, until a result. When two status answers in a row no longer name the
`id`, the tab sends the change again, unasked, within 10 minutes of the entry. Then it forgets
the values. A change applied twice changes nothing. A result for an `id` the relay does not
hold is logged and dropped; the printer coming back online is the user's sign.

**Later: adding a printer from the page.** That feature would send the serial number, the
address and the access code as the connection values of a printer the connector does not hold
yet, by this route, with this wait and these results. The route already names its printer and
carries a set of values. Still needed: a connector that holds several printers, and the name a
printer has before it ever connected
([Several printers for a group](../plans/penguin-slicer-plan.md#known-future-work)).

### Security

- **Who may.** Every user of the group, as for pairing and unpairing. The route follows the
  rules of every printer request: signed in, the current group, the wizard's mark.
- **What is new.** The page now says whether an access code is right. The relay allows 5
  rejected access codes for a printer in an hour (*proposed*). That is far from enough to
  guess an 8-character code, even if the count starts again at each deploy. Only a rejection
  counts, so a deploy or an offline connector uses none up.
- **Where the access code is.** Outside the connector, only in flight: the tab's memory, the
  request, the relay's memory for at most 10 minutes, the sync answers. It is never written to
  the state bucket, the log, telemetry or a page, and never sent back to a browser. A stolen
  bucket or log holds no access code. A stolen running front server holds at most the access
  codes of the last 10 minutes.
- **On the way to the connector** the access code travels as the token does. A connector set
  up with an `http://` address receives it in the clear, as it receives its token.
- **A wrong value cannot displace a working one.** The connector writes a value only after the
  printer accepted it, or after the serial check passed at the address.
- **The serial check** keeps the access code from a device that is not the paired printer, as
  far as [owner's choice 1](#owners-choice-1-what-the-serial-check-demands) reaches.
- **The address** is not a secret. It may be logged and shown, with the rule above for a
  public one.

### What travels

**In [the sync](../../contracts/connector-relay.md#post-printerconnectorsync)'s snapshot,**
with `state` `unreachable`, a key `outage`:

| Field | Meaning |
|---|---|
| `case`, `case_age_s` | The case's name, and seconds since it began to hold |
| `last_message_age_s`, `last_message_from` | Seconds since the last connection, and `run` or `setup`; both `null` when not known |
| `tries`, `last_try_age_s`, `last_reason` | The failed tries of this outage, the last one's age and its reason |
| `rejected_age_s` | Seconds since the printer first rejected the access code in this outage, or `null` |
| `address`, `found_by` | The address in use (a private one only) and `typed`, `announced`, `entered` or `searched` |
| `ports`, `ping`, `device` | The observations: each port `open`, `refused`, `silent` or `no_route`; `answered`, `silent` or `not_known`; `printer`, `other`, `none` or `not_known` |
| `computer` | `{"address_now", "address_then", "same_network", "same_router"}`, each `null` when not known |
| `other_serial_end` | The last 4 characters of another serial number read at the address, or `null` |
| `search` | `{"age_s", "addresses", "found"}` of the last search, or `null` |

Beside it, in any state: `followed` (`{"from", "to", "age_s"}`, for 24 hours), `model` and
`name` when the printer gave them, and `connection_change`. Ages, not times, so a wrong clock
on the computer changes nothing. The connector's clock does not count a sleep on every system;
it adds the sleep it detects (`computer_slept`, built). A change of case, a result and a
following each make a sync due at once. A relay of an earlier version drops the keys it does
not list ([Old and new together](../../contracts/connector-relay.md#old-and-new-together)).

**In the printer object:** `id`, `serial_end`, `address`, `outage` (the fields above, with
`lost_at` and `lost_at_least`, and the ages as of the answer), `followed`,
`connection_change`. With `offline`, `outage` holds only `case` `connector_offline`; the time
is the existing `silent_for_s` and `silent_at_least`.

**In the paired-printer record:** `printer_serial`; the model and the name the printer gave;
`printer_lost_at`, written once at an outage's first sync (the relay's time less
`last_message_age_s`, else less the snapshot's `report_age_s`, else the relay's time with
`lost_at_least`), kept through restarts as a silence's time is
([How long a printer has been silent](../../delivery/README-details.md#how-long-a-printer-has-been-silent))
and cleared when the printer is connected. Unpairing clears all of them.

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
  state with the user and the value's name.
- **No line holds an access code.** A hardware address is logged as a digest, enough to see
  that it changed. The existing lines `printer_connecting`, `printer_connect_failed` and
  `printer_connection_lost` stay as they are.

### Old and new versions together

| Pairing | What a user sees |
|---|---|
| A connector of an earlier version, a relay of now | `not_known`, with the time of loss from the snapshot's `report_age_s` or "since at least". The fields for a connection change answer "This printer connector is too old…" |
| A connector of now, a relay of an earlier version | The relay drops the new keys. The page shows what it shows today |
| A page of an earlier version | It ignores the new fields |
| A page of now, a front server of an earlier version | No `outage`: the page shows `not_known` without a time, and offers no connection change |
| A connector of now with a home written by an earlier version | No file of the last connection: `last_message_from` is `null` until the printer next connects, and the cases that compare with the last connection do not hold |

### Tests

At the lowest level; no joined test, since nothing here needs real processes together.

| Level | What it holds |
|---|---|
| The connector (fake clock, the link's faults, recorded tool output for each system) | Each case from its observations, "not known" included; the order of the cases; the incident's lines replayed give `access_code_rejected`, then `no_answer` with the earlier rejection; the probe's and the search's rhythm; no access code sent before the serial check; following; each result of a connection change; the secret guard on every access code, tried or kept |
| The simulated printer | A rejected login, closed ports, a certificate with another serial number, a new access code accepted, a second address |
| The relay (fake clock, the bench's restart and overlap) | The record's fields; a connection change's life, its limit and its absence from store and log; each pairing of old and new |
| The front server, the contracts | No access code in a line or an error report; the examples under "To be built"; the words check |
| The wizard, on Node (fake clock) | Every text of every case, with each value present and absent; the tab's resend and forgetting; the worked examples above as fixtures |

The recorded tool output does not exist yet. It is made in a calibration run on each system,
and until then every row of appendix B that names a tool stays believed.

## Owner's choice 1: what the serial check demands

**What it is.** How the connector decides that a device is the paired printer before it sends
the access code or follows the printer to a new address.

**What the code does today.** Nothing is checked. The connector and the printer library accept
any certificate on both ports, and send the access code to whatever answers at the address
(`connection_check.py`, `_context`; printer delivery's details list it under "Not handled, by
design").

| Option | What a user sees | Security and cost |
|---|---|---|
| A. The serial number in the certificate | `other_device` only when another printer or device is at the address | Stops every accident: a second printer, a reused address. Does not stop a person on the same network who forges a certificate with the right serial number. That person can already take over the address today |
| B. A, and the certificate must be issued by one of Bambu Lab's issuers shipped with the connector | The same, and a real printer is refused when its issuer is not in the shipped list, until the list is updated | Stops a forger. The issuers differ by model or firmware ("BBL CA", and "BBL CA2 RSA" reported on an H2C). The H2S's issuer is not known, and no public copy of the second was found |
| C. A, and the public key must be the one recorded at the pairing's first connection | The same, and the real printer is refused if its key ever changes, cured only by pairing again at the computer | Stops a forger after the first connection. When a printer's key changes is not known |

Each option checks inside both connections the printer library makes. The status port goes
through the library's own client, which the connector already reaches into. The file port
needs a wrapper of the library's file-transfer class. Reading a serial number from a
certificate that is not verified needs a small reader of the certificate's form, or a library.

**Recommendation: A now,** with the issuer and the key's digest logged at every connection. It
removes the accidents, which are the cases users meet, and can never lock a real printer out.
B or C follows as its own change once the log shows the H2S's issuer and whether its key is
stable.

**Not known:** the H2S's issuer; whether the key survives a restart, a firmware update and a
change of the access code; whether two printers can hold one serial number in their
certificates.

## Owner's choice 2: where a connection change waits

**What it is.** Where an entered access code waits until the connector collects it.

**What the code does today.** The access code and the address change only through `pair` at the
computer running the connector, which writes the whole settings file. Nothing travels.

| Option | What a user sees | What it costs |
|---|---|---|
| The relay's memory for 10 minutes, sent again by the page's tab after a deploy | A deploy is not noticed while the tab is open. A connector offline for longer never gets the change, and the user enters it again | Nothing stored |
| The relay's memory alone | A deploy during the wait drops the change. The user sees the line go away and enters it again | Nothing stored |
| The paired-printer record, until collected or for a day | A connector that is offline for hours still collects the change | The access code rests in the state bucket. The relay's key is in the same service's settings and protects it little. The connector has no public-key library to encrypt to |

**Recommendation: the first.** Once the connector has collected the change, it keeps it until
the printer answers, so the long wait of the incident (a printer away for eight hours) is
covered without storing anything on the server.

**Not known:** how often a connector is offline at the moment an access code changes.

## Owner's choice 3: whether the connector searches its network

**What it is.** How the connector finds a printer whose address changed.

**What the code does today.** `pair` listens 5 seconds for the printer's announcement. `run`
never looks: it tries the address it was given, for ever.

| Option | What a user sees | What it costs |
|---|---|---|
| Listen for the announcement only | Following works only on networks that pass the announcement. The network of the incident did not at setup (the address was typed) | Nothing sent. On Windows the firewall may ask or block; on macOS it needs the Local Network permission |
| Listen, and search the computer's own network | A printer with a new address on that network is found within a minute, with no one acting | Up to 1,022 connection attempts in a burst, every 30 minutes during an outage. A school's or a company's network monitoring may flag the computer |
| Neither | The user reads the new address on the printer's screen and enters it on the page | Nothing |

**Recommendation: listen and search.** The owner's requirement is that the connector finds the
printer at a new address when the serial number matches, and only the search does that on the
one network known. The search runs only during an outage, and only on the computer's own
network.

**Not known:** whether the H2S's announcement reaches the connector on any network; how a
managed network reacts to the burst.

## Owner's choice 4: the icon's word

**What it is.** The word on the printer-status icon while PenguinSlicer cannot connect to the
printer.

**What the code does today.** "Offline" with a red dot, both when the connector is silent and
when the connector reports that it cannot connect to the printer.

| Option | What a user sees | What it costs |
|---|---|---|
| "Offline" in every case | One word in the header. The difference is in the printer details and on the Send step | Nothing |
| "Offline", and "Access code" in amber for `access_code_rejected` | The one case a user can fix from the page stands out in the header | One more icon state, one more word to fit the header at 320 px, a departure from the mockup |
| A word for each side: "Offline" for the printer, "No connector" for `connector_offline` | The header says which side to look at | The same costs, and a word ("connector") that many users of a group have not met |

**Recommendation: "Offline" in every case.** The header says that the printer cannot be used;
the details say why. A second word is cheap to add later if users do not open the details.

**Not known:** whether users open the printer details when the icon reads "Offline". The
page's own lines will show it.

## Owner's choice 5: how a printer is named

**What it is.** The name in the heading of the printer details and on the Send button.

**What the code does today.** The name the printer announced when `pair` found it. A printer
set up by a typed address has none: it is "Bambu Lab printer" until a sync names a model the
relay's tables know from the serial number, and again after every restart of the front server
until the connector's next sync. The H2S of the first setup calls itself by a name of its own
on its screen, and PenguinSlicer has never shown it.

| Option | What a user sees | What it costs |
|---|---|---|
| As today | "Bambu Lab printer" at times, for the same printer that is "Bambu Lab H2S" at others | Nothing |
| Learn from the printer, and keep it | "Bambu Lab H2S" always; the printer's own name when an announcement is ever heard. Two printers of one model differ only by the serial number's ending | One question to the printer at each connection; two fields in the record |
| The same, and a user may give the printer a name on the page | A name the group chose, such as "Shop H2S" | A field, a route and a place in the record. Needed in any case once a group has several printers |

**Recommendation: learn from the printer and keep it** in this design. A name a user gives
belongs to
[Several printers for a group](../plans/penguin-slicer-plan.md#known-future-work).

**Not known:** whether the H2S tells its model when asked (other models do, in a field of
their version answer; believed); whether its own name can be read without the announcement.

## Differences from the code as built

- **The connector:** the probe, the file of the last connection (written by `pair` and `run`),
  the search, following, the serial check on both ports, the connection change, the question
  for the model, the listener during `run`, the events of
  [What is logged](#what-is-logged), a sync made due by a change of case.
- **The relay:** the key `outage` kept and passed on, the record's new fields, the connection
  change with its limit, the lines.
- **The contracts, under "To be built":**
  [the connector and the relay](../../contracts/connector-relay.md) (the snapshot's keys, the
  answer's `connection_change`, four abilities, a fifth cause that answers a held sync, the
  event `printer_probe`);
  [the wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object)
  (the printer object's fields, the rule for `name`, the route, its error reports, its place
  among the counted requests);
  [the relay and its caller](../../contracts/relay-caller.md) (the call, the record's fields).
- **Printer delivery's guide and details:** "Not handled, by design" and the patches' list on
  the certificate; the rule that nothing outside the connector holds the access code, which
  gains "but in flight, for a connection change".
- **The wizard** ([its guide](../../wizard/README.md#the-printer-status-icon)): every text of
  this design in place of the two sentences of today ("…does not answer the computer the
  printer connector runs on…", "Not heard from for 12 minutes."); the heading's second line;
  the two fields; the troubleshooting details.
- **[How to pair a printer](../guides/how-to-pair-a-printer.md):** a section on a changed
  access code or IP address, which now needs no visit to the computer.
- **[The architecture](../architecture.md):** the table of state and the security section.
- **The plan's entry** "Several printers for a group": the connection change as the route for
  adding a printer.
- **[The session at the H2S](../guides/session-at-the-h2s.md):** every row marked believed in
  appendix B and appendix C, most of all a restart, a guest network, LAN Only Mode off,
  Developer Mode off, a firmware update, a changed access code, the announcement, and the
  certificate before and after each.
- **The first draft of this design** had cases this one does not: a printer that "never
  answered" (a paired printer always answered at setup), and a sentence for an announcement
  that failed the check (no user can act on it). It had one case for a device at the address
  whatever it was; this one separates another device from the printer not accepting
  connections. It dropped a new access code after 10 minutes without the printer; this one
  keeps it in the connector until the printer is back.

## Adversarial review (folded in)

Two reviews and the owner's reading are folded in. The cases are now derived from what the
connector can observe, so none claims a cause it cannot know, and the incident's order is the
log's: rejected, then no response. Every sentence was tested against appendix A, which removed
each use of a name or a time that did not exist in its case, and against the rules of
[How the messages are written](#how-the-messages-are-written). The search answers the finding
that following rested on an announcement never heard. The serial check is tied to every
connection that carries the access code, and its strength is the owner's to choose. A
connection change survives a deploy through the page's tab and survives a long outage in the
connector.

## Appendix A: which values exist, and from when

A sentence may use a value only in a case where this table shows it exists, and uses the
stand-in otherwise.

| Value | Where it comes from in the code | Exists from | Stand-in before then |
|---|---|---|---|
| The printer's name | The announcement heard by `pair` (`discover`, header `DevName.bambu.com`), saved as `printer_name` and sent with the pairing code; kept in the paired-printer record. Empty for a typed address (`found_by` `typed`, as in the incident) | Setup, only when the printer was chosen from the list of printers heard. In this design also from any announcement heard later | "Bambu Lab" and the model; else "Bambu Lab printer" (the relay's `UNNAMED_PRINTER`). Never used inside a sentence |
| The model | The announcement; else the relay's table from the serial number's first 3 characters, at a sync (`_shown_name`), in memory only | The connector's first sync after each start of the front server. In this design: asked of the printer and kept in the record | "Bambu Lab printer" |
| The serial number | Typed at `pair`, or taken from the announcement chosen; saved as `printer_serial`; in every snapshot (`printer.serial`). `pair` finishes only when a message arrives under it, so it is the printer's own | Setup, on the connector. On the relay from the first sync; in this design kept in the record | The heading's second line is left out |
| The address | Typed at `pair` or taken from the announcement; saved as `printer_ip` | Setup, on the connector. In this design sent in `outage` and changed by following or a connection change | None needed: it exists in every case observed by the connector. `connector_offline` does not use it |
| The printer's hardware address | Not read today. In this design: the system's neighbour table at each working connection | The first working connection of a connector of this version, and only when the printer is on the computer's own network and the system's tool answers | "not known": `other_device` by hardware address does not hold, and `printer_not_accepting` uses its second first sentence |
| The time of setup | Not kept today (`pair` writes no time). In this design `pair` writes the time the printer answered it | Setup with a connector of this version | The third second sentence ("since at least") |
| The time of the last connection | In memory (`PrinterLink._document_at`); sent as `report_age_s` and, at a loss, `last_document_age_s`. Lost when the connector restarts. In this design also written to the file of the last connection | The first message of the printer in the running connector; with this design, setup | The third second sentence |
| The time the access code was first rejected | The try's reason `access_code` (`printer_connect_failed`), in memory | The first rejected try of the outage | The line is left out |
| The computer's IP address and network, now and at the last connection | Not read today. In this design: appendix B | The first working connection of a connector of this version | `computer_network_changed` does not hold |
| Another serial number at the address | Not read today. In this design: the certificate at the serial check | A try or a search in which a device completed the secure connection | The second form of `other_device` |
| The time the connector was last heard | The relay's memory; `silent_since` in the record once offline | The connector's first sync | "for at least" and the time since the front server started (built: `silent_at_least`) |
| Who paired, and when | The record's `paired_by` and `paired_at` | The moment the pairing code was typed on the page | Not used in any sentence |
| The access code | Typed at `pair`; saved in the settings file; never leaves the connector | Setup | Never shown |
| The reader's time zone | The browser | Always | |

**What a user typed or saw at setup.** At the computer, `pair` either listed the printers it
heard (model, name, serial number, IP address) to choose from, or asked for "printer IP
address" and "printer serial". Then it asked for "printer LAN access code", connected, and
showed a pairing code, which the user typed into the printer details. The values came from two
pages of the H2S's screen: LAN Only (IP address, access code, LAN Only Mode, Developer Mode)
and Device and Serial Number (serial number, name). So "serial number", "IP address" and
"access code" are words every person who set up a printer has read and typed; a name is not.

## Appendix B: what can be observed

Observations, not conclusions. "Unprivileged" means a program started by an ordinary user, with
no administrator's rights.

| Observation | How | Cost | Windows, macOS, Linux, unprivileged | Mark |
|---|---|---|---|---|
| The result of each try: connected; login rejected with "not authorized"; timed out; refused; no route; secure connection failed; name not found; other | The printer library's callbacks (`printer_connect_failed`, `reason`) | None: built | All | seen: `access_code` and `timeout` in the incident (Windows); `no_route` at the first setup (macOS) |
| A connection that closed, and the age of the last message | `printer_connection_lost`, `last_document_age_s` | None: built | All | seen |
| Each of the two ports: opens, refuses, silent, no route | A TCP connection to 8883 and to 990, 5 seconds | Up to 10 s | All | seen (the connection check) |
| The serial number in the device's certificate | The secure connection on 8883, reading the certificate without verifying it | Under 1 s; a reader for the certificate | All | seen once (the first setup); the common name as serial number believed ([a published library](https://docs.rs/crate/bambu-rs/0.1.0/source/src/tls.rs)) |
| The login: accepted, rejected with which code, no answer | MQTT's answer; codes 4, 5, 134, 135 are a rejection (`ACCESS_REFUSED`) | 0.1 to 0.3 s in the incident | All | seen |
| A status message under the serial number after the login | Subscribing and asking for a whole report, 10 seconds | Up to 10 s | All | seen (the connection check) |
| A ping answered | The system's `ping`, one echo, 2 seconds. On Windows only a line with `TTL=` counts, since its `ping` also exits 0 for "destination host unreachable" | 2 s, one process | All: the system's `ping` needs no rights | believed |
| Which hardware address answers at the address | After the ping, the neighbour table: `arp -a` on Windows, `arp -n` on macOS, `ip neigh` on Linux. Only an entry the system marks as confirmed since the ping counts; a stale entry outlives a printer that was turned off. Means something only when the address is on the computer's own network | One process | All; the output's form differs by system and language | believed |
| The computer's own IP address toward the printer | A UDP socket connected to the address, then its own name; nothing is sent | None | All | believed |
| The size of the computer's network | `ipconfig` on Windows, `ifconfig` on macOS, `ip -o addr` on Linux | One process | All | believed |
| The router and its hardware address | `route print` on Windows, `netstat -rn` on macOS, `ip route` on Linux; then the neighbour table | Two processes | All | believed |
| The same four at the last working connection | The file of the last connection | None | All | to be built |
| The printer's announcement: serial number, model, name, the sender's address | Listening on UDP 2021 (the printers also use 1990, by [Bambu Lab's list of ports](https://wiki.bambulab.com/en/general/printer-network-ports)) | None while listening | All, with limits: Windows' firewall may ask or block; macOS needs the Local Network permission; a slicer on the same computer listens on the same port; the announcement does not cross a router | not yet heard from the H2S |
| The search's result: at which address of the computer's network a device passes the serial check | [The search](#the-search) | 6 s for 254 addresses | All | believed |
| macOS blocking the connector | "No route" at once while `/usr/bin/nc` opens the same port (`system_check.py`) | Up to 5 s | macOS only; nothing like it is known for Windows or Linux | seen |
| The computer slept | Two clocks compared around a wait (`computer_slept`) | None: built | All | seen in the code |
| The connector's silence | The relay: no sync for 2 minutes | None: built | | seen |

**What cannot be observed.** Whether the printer has power. Which Wi-Fi network the printer is
on. Why an access code changed. Anything at all about the printer while the connector is
offline. Whether a network with the same address range and the same router is the same
network.

## Appendix C: what can have happened

Each situation, what it gives, and its case. "Silent" means every try times out or finds no
route, no ping is answered and no hardware address answers.

| Situation | Observations | Case | Mark |
|---|---|---|---|
| The printer is turned off | Silent | `no_answer` | believed |
| The printer's screen sleeps | None: the network stays up | No outage | believed |
| The printer lost its Wi-Fi | Silent | `no_answer` | believed |
| The printer restarted, same address | A closed connection, tries that fail for a minute or two, then connected | No outage worth a text; `no_answer` or `printer_not_accepting` if shown at all | believed |
| The printer restarted and got a new address on the computer's network | Silent, or another device, at the old address; the search finds the serial number elsewhere | Followed | believed |
| The printer joined a guest network or another isolated network, same address | Silent. If the network passes pings: a ping answered, ports silent | `no_answer`; else `printer_not_accepting` | timeouts seen (the incident); the rest believed |
| The same, at another address | Silent at the old address; the search finds nothing | `no_answer` | believed |
| The printer has a new address on a network the computer can connect to but is not on | Silent at the old address; the search does not look there | `no_answer`; item 3 of its list cures it | believed |
| LAN Only Mode was turned off | Ports closed while the printer answers pings (Bambu Lab lists 8883 and 990 as ports of LAN mode); or a login accepted and no status | `printer_not_accepting` or `connected_no_status` | believed |
| Developer Mode was turned off | A login accepted and no status, or status with every command refused | `connected_no_status`; a refused command is the send's own failure | believed |
| The access code was changed on the printer's screen | Login rejected | `access_code_rejected` | seen |
| The access code changed by itself after a restart or a firmware update | Login rejected. Users report it; Bambu Lab documents no rule ([a host's guide](https://help.simplyprint.io/en/article/how-to-update-bambu-lab-firmware-in-lan-only-mode-jsw77c/), [a forum thread](https://forum.bambulab.com/t/make-accesscode-static/92637)) | `access_code_rejected` | seen (the incident), cause not known |
| The printer is updating its firmware or still starting | Ping answered, ports closed; or logins rejected for a short time | `printer_not_accepting`; `access_code_rejected` cannot rule it out | believed |
| Another printer now has the address | Its certificate holds another serial number | `other_device` | believed |
| Another device that is not a printer now has the address | Another hardware address; ports refused or silent | `other_device`; without the printer's hardware address, `printer_not_accepting` in its second form | believed |
| Two printers of the same model | Nothing: every comparison is by serial number | None; the heading's serial number tells them apart | |
| The computer moved to another network that has internet | Silent, and its own IP address is in another network or its router differs | `computer_network_changed` | believed |
| The same, where both networks use one address range and the router cannot be read | Silent | `no_answer`; item 4 of its list | believed |
| The computer turned on a VPN | Its own IP address toward the printer changes; if not, silent | `computer_network_changed`; else `no_answer`, item 4 | believed |
| The computer is asleep, off, without internet, or the connector is not running | The relay hears nothing | `connector_offline` | seen |
| macOS's Local Network permission blocks the connector | "No route" at once; the system's tool connects | `blocked_on_computer` | seen |
| A firewall on the computer, or between it and the printer, drops the connections | Silent, or a ping answered and ports silent | `no_answer` or `printer_not_accepting` | believed |
| The router restarted | The connector offline for a minute; then connected, or the printer followed | `connector_offline`, then none | believed |
| The address, serial number or access code was typed wrong at setup | `pair` does not finish: its own screen says which step failed | None on the page | seen in the code |
| A wrong value entered in a connection change | The connector keeps the value it had; the line under the field says so | The case that held before | to be built |
| The printer's main board was replaced | Its certificate holds another serial number | `other_device`, first form, item 3 | believed |

### The incident of Sun 2026-12-06, through the cases

From the connector's lines of that day (Windows, the address typed at setup). Times are Pacific.

| Time | What the connector logged | Case under this design | What the page would have said |
|---|---|---|---|
| Until 14:15:22 | Status messages from the printer | Connected | Free |
| 14:15:38 | The connection closed; the last message was under a second old | The outage begins; the last connection is 2:15 pm | |
| 14:15:39 to 14:16:42 | Six tries, each rejected with "Not authorized" in 0.1 to 0.3 seconds | `access_code_rejected` | "The printer rejected the access code. The printer was last connected at 2:15 pm." |
| 14:17:51 | The first try that timed out, after 5 seconds | The probe runs. With no ping answered and nothing found by the search: `no_answer` | Worked example 1 |
| 14:19 to 21:54 | 219 more tries, every 2 minutes, each timed out | `no_answer`; a probe every 10 minutes, a search every 30 | The same |
| Later (the owner's account; not in the file) | The printer was moved back to its network and rejected the access code | `access_code_rejected` | Worked example 2 |

The printer answered the first rejected login within a second of the connection closing, so at
that moment it was running and on the network. Whether it had already changed its access code,
or rejects logins while it restarts, is not known. No line of that day holds a ping, a hardware
address or the computer's network, so the `no_answer` of this table is what the design would
conclude if those were silent, as a guest network makes them. Had a user entered the new access
code on the page at any time that afternoon, the connector would have kept it and used it when
the printer came back.
