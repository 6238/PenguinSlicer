# A printer that PenguinSlicer cannot connect to: design

When PenguinSlicer cannot connect to the paired printer, the printer details say what was
observed, when the printer was last connected and what to do, in that order. The printer
connector finds a printer whose IP address changed and reconnects by itself. A user changes
the access code or the IP address from the page, without going to the computer running the
printer connector.

This file holds what the owner decides and every word a user reads.
[The reference](2026-12-07-printer-unreachable-reference.md) holds what a builder needs: the
mechanisms, what travels, the tests, and the three tables the cases rest on (which values
exist when, what can be observed, what can have happened in the world).

This design owns what the page shows in the states `offline` and `unreachable` of
[the printer object](../../contracts/wizard-front-server.md#the-printer-object). The states
`not_understood` and `not_heard_from` keep the words they have today.
[The design of the last print and the printer's state](2026-12-07-last-print-and-printer-state-design.md)
owns the forms of a time ("2:15 pm", "Sat 2:15 pm", "Nov 28, 2:15 pm"), the badge and how the
last print ended.

Words used here: the **connector** is the printer connector. An **outage** is a stretch in
which a running, paired connector has no connection to the printer. A **case** is a set of
situations that give the connector the same observations, so that it cannot tell them apart;
one case has one text. The **serial check** compares the serial number in a device's
certificate with the paired printer's. Marks: **seen** in the code or in real use;
**believed** from a source or by reasoning, not yet seen at the H2S. Values are examples: the
IP addresses 192.168.1.40 and 192.168.1.57, serial numbers ending in 4F2A and 9C31, the user
Alex Chen.

## How a printer is named

Every message calls the paired printer "the printer". Each message stands under that printer's
heading, so no sentence needs a value that might not exist. The heading carries what tells
this printer from another:

```
Bambu Lab H2S
Serial number ending in 4F2A · IP address 192.168.1.40
```

- **The name** is, in order: the name the printer announced on the network ("Shop H2S"); else
  "Bambu Lab" and the model; else "Bambu Lab printer". It is never empty. A printer paired by
  a typed IP address has announced nothing, so it is "Bambu Lab H2S".
- **The serial number** is the one a user typed, or chose from a list, when the printer was
  paired. Its last 4 characters are shown.
- **The IP address** is the one the connector uses now.

The model and the name are kept in the paired-printer record, so the name does not fall back
to "Bambu Lab printer" after a restart of the front server
([owner's choice 5](#owners-choice-5-how-a-printer-is-named)). A line of the heading is left
out when its value does not exist.

**Where things are on the printer's screen.** Every step that sends a user to the screen says
where. The places and their sources:

| What | Where on the H2S's screen | Source |
|---|---|---|
| IP address, access code, LAN Only Mode, Developer Mode | Settings, then LAN Only | seen at [the first setup](../orchestration/printer/first-setup-at-the-h2s.md) |
| Serial number, the printer's own name | Settings, then Device and Serial Number | seen at the first setup |
| The Wi-Fi network the printer is on | Settings, then WLAN | believed, from [Bambu Lab's guide to the H2 screen](https://wiki.bambulab.com/en/h2/manual/screen-operation); to be read at the H2S |
| A firmware update in progress | A progress screen during the update | believed; no source read. One update watched at the H2S settles it |

## The cases

There are nine. The relay observes the first; the connector observes the others, from its
last try and its last look at the network. They are tried in this order and the first that
holds decides.

| Case | What was observed | What may have happened | Cannot rule out | Mark |
|---|---|---|---|---|
| `connector_offline` | The relay has heard nothing from the connector for 2 minutes | The computer is off, asleep or without internet. The connector is not running | Anything about the printer | seen |
| `access_code_rejected` | The paired printer answered the login with "not authorized" | The access code changed, on the screen or by itself after a restart or an update. A wrong one was entered | A printer that rejects logins briefly while it starts | seen (the incident) |
| `connected_no_status` | The printer accepted the login and sent no status in 10 seconds | LAN Only Mode or Developer Mode is off. The printer is still starting | Which of the two | believed |
| `connector_computer_moved` | No login with the paired printer, and the computer's own IP address is in another network than at the last connection, or its router is another | The computer was taken elsewhere or changed Wi-Fi. A VPN is on. The router was replaced | Whether the printer is also off | believed |
| `other_device` | The computer's network is unchanged, and a device at the IP address has another serial number in its certificate, or another hardware address than the printer's | Another printer or device was given the IP address | Where the paired printer is, unless the search finds it | believed |
| `blocked_on_computer` | macOS only: the try fails at once with "no route", while the system's own tool opens the same port | macOS's Local Network permission is off for the terminal app | Nothing known | seen (the first setup) |
| `printer_not_accepting` | The IP address answers a ping, or the printer's own hardware address answers, or a port refuses; and the printer's status port does not open, or opens and the login gets no answer | The printer is starting or updating. LAN Only Mode is off. A guest network or a firewall passes pings and blocks the ports | Without the printer's hardware address: that the device is another | believed |
| `no_answer` | Every try times out or finds no route; no ping is answered; nothing answers at the IP address; the computer's network is unchanged; the search found nothing | The printer is off. It lost its Wi-Fi. It joined a guest network, at the same IP address or another. It has a new IP address on a network the search does not cover | Which of these | timeouts seen (the incident); the rest believed |
| `not_known` | Anything else, or a connector of an earlier version | | Everything | |

A printer that restarted and got a new IP address on the computer's network is not a case for
long: the search finds it by its serial number and the connector reconnects
([owner's choice 3](#owners-choice-3-whether-the-connector-searches-its-network)).

A case exists only where it sends the user somewhere different:

| Case | Where the user goes |
|---|---|
| `connector_offline` | To the computer running the connector |
| `access_code_rejected` | To the printer's screen for the access code, then the field on the page |
| `connected_no_status` | To two switches on the printer's screen |
| `connector_computer_moved` | To the computer running the connector, for its own Wi-Fi or VPN. This case is about that computer only, never about the printer |
| `other_device` | To the printer with the right serial number, for its IP address |
| `blocked_on_computer` | To macOS's settings on that computer |
| `printer_not_accepting` | To wait, then to the printer's Wi-Fi and switches |
| `no_answer` | To the printer's power, then its Wi-Fi, then its IP address |
| `not_known` | The same as `no_answer` |

**The printer changing networks is `no_answer`, not `connector_computer_moved`.** In the
incident of Sun 2026-12-06 the printer restarted and joined the router's guest network. Its IP
address stayed the same, but that router passes nothing between its main network and its guest
network, so nothing answered. (A guest network is not always a barrier: a printer and a
computer on the same guest network can talk when the router lets devices on it reach each
other. What matters is whether the router passes traffic between the two, which the connector
cannot read. It can only try.) The computer running the connector had not moved, and the
connector cannot see which network the printer is on: it sees only that nothing answers. That
is `no_answer` (or `printer_not_accepting`, where a guest network lets pings through), and its
steps send the user to the printer, to check its power and then to change its Wi-Fi network on
its screen, which is what fixed the incident. `connector_computer_moved` holds only when the
connector reads that its own computer's IP address or router is different from the last time
the printer was connected, for example a laptop taken to another building.

"The printer was turned off" and "the printer joined a guest network" give the same
observations. They are one case, whose steps start with the more likely. "The printer never
worked" is no case: pairing finishes only after the printer answered, so every paired printer
was connected once.

## What a user reads

The printer details show, in order: the heading; the case's first sentence and the
last-connected sentence; "What to do" with numbered steps; one line that says how the user
knows it worked; the two fields for a change; then "Troubleshooting details" in grey.

### The last-connected sentence

| What is known | The sentence |
|---|---|
| A message from the printer reached the running connector | "The printer was last connected at 2:15 pm." |
| The printer answered when it was paired and has not been connected since | "The printer has not been connected since it was paired at 2:15 pm." |
| No time of a last connection | "The printer has been disconnected since at least 2:15 pm." |

A time on another day takes "on": "on Sat 2:15 pm". The third row is for a connector that
restarted during the outage with nothing kept, and its time is when the relay first learned of
the outage.

### The line about the computer

Three cases send the user to the computer running the printer connector. A user who did not
set it up does not know which computer that is. So those cases show:

> The printer connector runs on a Windows computer. Alex Chen paired the printer on Dec 5.

The first sentence is left out when the computer's system is not known
([owner's choice 6](#owners-choice-6-what-every-user-of-the-group-sees-of-the-computer-and-the-network)).
Where a step starts or restarts the printer connector, it does not say how. How the printer
connector is started differs from one computer to the next (a terminal window on one, a script
that runs at logon on another) and is due to change. The step says what to do and links to a
guide page, "The printer connector: starting it, restarting it and checking that it is
running", served like the other guide pages at
`https://penguinslicer.popcornpenguins.com/guides/`. The guide page is written with the build,
from `docs/guides/`, and is brought up to date whenever the way the printer connector is
started changes; the messages then need no change. The same holds for any other step whose
details depend on how a computer was set up: the message names the action, and a guide page
holds the details.

### The text of each case

**`connector_offline`**

> The printer connector is offline. PenguinSlicer last heard from it at 2:15 pm.
>
> The printer connector is the program that links PenguinSlicer to the printer. PenguinSlicer
> cannot tell whether the printer is on until the printer connector is online again.
>
> The printer connector runs on a Windows computer. Alex Chen paired the printer on Dec 5.
>
> What to do
> 1. Check that this computer is on, awake and connected to the internet.
> 2. Check that the printer connector is running on this computer. If it is not, start it.
>    [How to check and start the printer connector]
>
> When it works, the printer's status appears here within 1 minute.

With no time of the last sync, the second sentence is "PenguinSlicer has not heard from it for
at least 12 minutes."

**`access_code_rejected`**

> The printer rejected the access code. The printer was last connected at 2:15 pm.
>
> What to do
> 1. On the printer's screen, open Settings, then LAN Only. Read the access code.
> 2. Type it under "Change the access code" below and press Save.
>
> When it works, a line under the field says "The printer accepted the new access code."

The field for the access code is open.

**`connected_no_status`**

> PenguinSlicer connected to the printer, but the printer is not reporting what it is doing.
> The printer was last connected at 2:15 pm.
>
> What to do
> 1. On the printer's screen, open Settings, then LAN Only. Turn on LAN Only Mode and
>    Developer Mode if either is off.
> 2. If both were already on, look at the printer's screen. If it shows a print or a firmware
>    update, wait until that finishes.
> 3. If the printer is not printing and not updating, turn it off, wait 10 seconds and turn
>    it on again.
>
> When it works, the printer's status appears here within 2 minutes.

**`connector_computer_moved`**

> The computer running the printer connector changed networks. Its IP address was
> 192.168.1.23 when the printer was last connected at 2:15 pm. Its IP address is now
> 10.0.0.57.
>
> The printer connector runs on a Windows computer. Alex Chen paired the printer on Dec 5.
>
> What to do
> 1. Connect this computer to the network the printer is on.
> 2. If this computer uses a VPN, turn the VPN off.
> 3. If the printer was moved to the new network too, open Settings, then LAN Only, on the
>    printer's screen. Read the IP address. Type it under "Change the IP address" below and
>    press Save.
>
> When it works, the printer's status appears here within 2 minutes.

When the two IP addresses are in the same range and only the router differs, the first lines
are: "The computer running the printer connector looks to be on a different network than at
2:15 pm, when the printer was last connected."

**`other_device`**, when the certificate holds another serial number:

> A different printer is at IP address 192.168.1.40. Its serial number ends in 9C31.
> PenguinSlicer is paired with the printer whose serial number ends in 4F2A. That printer was
> last connected at 2:15 pm.
>
> What to do
> 1. Find the printer whose serial number ends in 4F2A. A printer shows its serial number on
>    its screen under Settings, then Device and Serial Number.
> 2. On that printer's screen, open Settings, then LAN Only. Read the IP address.
> 3. Type that IP address under "Change the IP address" below and press Save.
> 4. If no printer here has a serial number ending in 4F2A, the paired printer is gone or its
>    main board was replaced. Only then, press "Unpair this printer" below and pair the
>    printer you have.
>
> When it works, a line under the field says "The printer is connected at" and the new IP
> address.

**`other_device`**, when only the hardware address differs:

> A different device is now at IP address 192.168.1.40. The printer was last connected there
> at 2:15 pm.
>
> What to do
> 1. On the printer's screen, open Settings, then LAN Only. Read the IP address.
> 2. If it is not 192.168.1.40, type it under "Change the IP address" below and press Save.
> 3. If it is 192.168.1.40, two devices are using the same IP address. That is fixed on the
>    network's router, by reserving an IP address for the printer.
>
> When it works, the printer's status appears here within 2 minutes.

**`blocked_on_computer`**

> macOS is blocking the printer connector from the local network. The printer was last
> connected at 2:15 pm.
>
> The printer connector runs on a Mac. Alex Chen paired the printer on Dec 5.
>
> What to do
> 1. On this Mac, open System Settings, then Privacy & Security, then Local Network. Turn on
>    the switch for the app that runs the printer connector. This is usually the terminal app.
> 2. Restart the printer connector. [How to restart the printer connector]
>
> When it works, the printer's status appears here within 1 minute.

**`printer_not_accepting`**, when the printer's own hardware address answers:

> The printer is on the network at IP address 192.168.1.40, but PenguinSlicer cannot connect
> to it. The printer was last connected at 2:15 pm.
>
> What to do
> 1. Look at the printer's screen. If it shows a firmware update or is still starting, wait
>    until it finishes. Do not turn the printer off during an update.
> 2. On the printer's screen, open Settings, then WLAN. Read the name of the Wi-Fi network.
>    It must be the network the computer running the printer connector uses. If the printer
>    is on a guest network, the router may be keeping it apart from devices on the main
>    network, or from other devices on the guest network.
> 3. Open Settings, then LAN Only. Turn on LAN Only Mode and Developer Mode if either is off.
> 4. On the same page, read the IP address. If it is not 192.168.1.40, type it under "Change
>    the IP address" below and press Save.
> 5. If the printer is not printing and not updating, turn it off, wait 10 seconds and turn
>    it on again.
>
> When it works, the printer's status appears here within 2 minutes.

When the hardware address is not known, the first sentence is: "A device responds at IP
address 192.168.1.40, but PenguinSlicer cannot connect to it. It may be the printer or another
device."

**`no_answer`**

> PenguinSlicer cannot connect to the printer. Nothing responds at its IP address,
> 192.168.1.40. The printer was last connected at 2:15 pm.
>
> What to do
> 1. Check that the printer is turned on. Its screen lights up when touched.
> 2. On the printer's screen, open Settings, then WLAN. Read the name of the Wi-Fi network.
>    It must be the network the computer running the printer connector uses. If the printer
>    is on a guest network, the router may be keeping it apart from devices on the main
>    network, or from other devices on the guest network.
> 3. Open Settings, then LAN Only. Read the IP address. If it is not 192.168.1.40, type it
>    under "Change the IP address" below and press Save.
> 4. Check that the computer running the printer connector is on its usual network and is
>    not using a VPN.
>
> When it works, the printer's status appears here within 2 minutes.

When the printer rejected the access code earlier in the same outage, this follows the
last-connected sentence: "Just before it stopped responding, at 2:16 pm, the printer rejected
the access code. The access code may have changed. You can read it on the printer's screen
(Settings, then LAN Only) and enter it under "Change the access code" below now."

**`not_known`**

> PenguinSlicer cannot connect to the printer. The printer was last connected at 2:15 pm.

The steps are those of `no_answer`.

### The printer-status icon

The icon reads "Not connected" with the grey dot in all nine cases
([owner's choice 4](#owners-choice-4-the-icons-word)). A screen reader hears "PenguinSlicer is
not connected to Bambu Lab H2S." and the case's first sentence. When an ending is news, the
sister design's badge and sentence follow.

### The Send step

Send is off in all nine cases. The step shows:

1. The case's first sentence.
2. "Send is off until the printer is connected." For `connector_offline`: "Send is off until
   the printer connector is online again."
3. "Open the printer details to see what to do.", which opens them.
4. "Your sliced plate is kept until 4:15 pm. You can download the file now."

### Troubleshooting details

In grey, for whoever is fixing the problem. A line is shown only when its value exists.

| Line | Example |
|---|---|
| The tries | "Tries since 2:15 pm: 8. Last try at 2:20 pm: no response after 5 seconds." |
| The ports | "Port 8883: no response. Port 990: no response." (or "open", "refused") |
| The ping | "Ping: no response." (or "Ping: response in 3 ms.") |
| The device at the IP address | "Device at 192.168.1.40: the printer." (or "another device", "none") |
| The computer | "Computer running the printer connector: 192.168.1.23, the same network as at 2:15 pm." |
| The search | "Searched 254 addresses at 2:18 pm. The printer was not found." |
| How the IP address is known | "IP address typed when the printer was paired." (or "found on the network", "entered here by Alex Chen at 2:30 pm", "found by the search at 2:16 pm") |

The last try's reason is one of: "no response after 5 seconds", "connection refused", "no
route to that address", "the printer rejected the access code", "the secure connection
failed", "the name was not found on the network", "the connection failed".

### A printer whose IP address changed

Not an outage. For 24 hours after the connector reconnected at a new IP address:

> The printer's IP address changed from 192.168.1.40 to 192.168.1.57 at 2:16 pm. PenguinSlicer
> found the printer by its serial number and reconnected.

### Worked examples

**1. The incident, at 2:20 pm.** The printer rejected six logins in the first minute, then
stopped responding.

```
Bambu Lab H2S                                        Not connected
Serial number ending in 4F2A · IP address 192.168.1.40

PenguinSlicer cannot connect to the printer. Nothing responds at its
IP address, 192.168.1.40. The printer was last connected at 2:15 pm.

Just before it stopped responding, at 2:16 pm, the printer rejected
the access code. The access code may have changed. You can read it on
the printer's screen (Settings, then LAN Only) and enter it under
"Change the access code" below now.

What to do
1. Check that the printer is turned on. Its screen lights up when
   touched.
2. On the printer's screen, open Settings, then WLAN. Read the name of
   the Wi-Fi network. It must be the network the computer running the
   printer connector uses. If the printer is on a guest network, the
   router may be keeping it apart from devices on the main network, or
   from other devices on the guest network.
3. Open Settings, then LAN Only. Read the IP address. If it is not
   192.168.1.40, type it under "Change the IP address" below and
   press Save.
4. Check that the computer running the printer connector is on its
   usual network and is not using a VPN.

When it works, the printer's status appears here within 2 minutes.

Change the IP address        Change the access code

Troubleshooting details
Tries since 2:15 pm: 8. Last try at 2:20 pm: no response after 5 seconds.
Port 8883: no response. Port 990: no response.
Ping: no response.
Device at 192.168.1.40: none.
Computer running the printer connector: 192.168.1.23, the same network
as at 2:15 pm.
Searched 254 addresses at 2:18 pm. The printer was not found.
IP address typed when the printer was paired.

Last print finished 10:18 am (Alex Chen)
```

Step 2 is what was wrong.

**2. The incident, after the printer was moved back to its network.**

```
Bambu Lab H2S                                        Not connected
Serial number ending in 4F2A · IP address 192.168.1.40

The printer rejected the access code. The printer was last connected
at 2:15 pm.

What to do
1. On the printer's screen, open Settings, then LAN Only. Read the
   access code.
2. Type it under "Change the access code" below and press Save.

When it works, a line under the field says "The printer accepted the
new access code."

Change the access code
New access code  [________]   Save

Change the IP address

Troubleshooting details
Tries since 2:15 pm: 229. Last try at 10:02 pm: the printer rejected
the access code.
Port 8883: open. Port 990: open.
IP address typed when the printer was paired.
```

**3. A printer that was paired and has not been connected since.**

```
Bambu Lab H2S                                        Not connected
Serial number ending in 4F2A · IP address 192.168.1.40

PenguinSlicer cannot connect to the printer. Nothing responds at its
IP address, 192.168.1.40. The printer has not been connected since it
was paired on Sat 2:15 pm.

What to do
(the four steps of example 1)
```

## Changing the access code or the IP address from the page

The printer details offer "Change the access code" and "Change the IP address" for every paired
printer. Each opens one field and a Save button.

| Field | Label | Under the field |
|---|---|---|
| Access code | "New access code" | "The access code is on the printer's screen under Settings, then LAN Only." |
| IP address | "New IP address" | "The IP address is on the printer's screen under Settings, then LAN Only." |

A new access code is tried at once when the printer responds, whether or not the printer is
connected. A new IP address is kept only when the paired printer is found there. A wrong value
never replaces one that works. One line under the field says what happened.

**After a new access code:**

| What happened | The line |
|---|---|
| On its way to the connector | "Sending the new access code to the printer connector." |
| The connector is offline | "The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start the printer connector on its computer to send it sooner." |
| Still offline after 10 minutes | "The printer connector stayed offline, and the new access code was not sent. Start the printer connector on its computer. Then enter the access code again." |
| The printer accepted it | "The printer accepted the new access code." |
| The printer rejected it | "The printer rejected that access code. Read the access code on the printer's screen again and enter it." |
| The printer does not respond | "PenguinSlicer cannot connect to the printer right now. It will try the new access code as soon as the printer responds." |
| The connector restarted first | "The printer connector restarted before it could try the new access code. Enter the access code again." |
| This user had 5 rejected within the hour | "The printer rejected 5 access codes from you in the last hour. PenguinSlicer will take another at 3:40 pm." |

**After a new IP address:**

| What happened | The line |
|---|---|
| On its way to the connector | "Sending the new IP address to the printer connector." |
| The connector is offline | "The printer connector is offline. PenguinSlicer will keep trying to send the new IP address for 10 minutes. Start the printer connector on its computer to send it sooner." |
| Still offline after 10 minutes | "The printer connector stayed offline, and the new IP address was not sent. Start the printer connector on its computer. Then enter the IP address again." |
| The paired printer was found there | "The printer is connected at 192.168.1.57." |
| Nothing was found there | "PenguinSlicer could not find a printer at 192.168.1.57. It is still using 192.168.1.40. Read the IP address on the printer's screen again and enter it." |
| Another printer was found there | "The printer at 192.168.1.57 has a different serial number, ending in 9C31. PenguinSlicer is still using 192.168.1.40. Read the IP address on the screen of the printer whose serial number ends in 4F2A and enter it." |

**For either:**

| What happened | The line |
|---|---|
| The connector is of an earlier version | "This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again." with the link "How to restart the printer connector" |
| Another user's change | "Alex Chen entered a new access code at 2:20 pm. The printer rejected it." (each outcome alike) |
| Another user's change replaced this user's before it was sent | "Alex Chen entered a new access code at 2:20 pm, after yours. Yours was not sent." |

**Security, in brief** ([the reference](2026-12-07-printer-unreachable-reference.md#security)
has the whole):

- Every user of the group may make a change, as every user may pair and unpair.
- The access code is never stored on the server, never logged and never sent back to a
  browser. It exists outside the connector only on its way there, for at most 10 minutes.
- The serial check keeps the access code from a device that is not the paired printer
  ([owner's choice 1](#owners-choice-1-what-the-serial-check-demands)).
- What is new: the page now says whether an access code is right. A limit of 5 rejected
  access codes an hour for each user answers that
  ([owner's choice 7](#owners-choice-7-the-limit-on-rejected-access-codes)).

## How the messages are written

These rules hold for every sentence and step above and for every one added later, beside the
rules of [the error report](../../contracts/error-report.md).

1. **Write what a support engineer would say aloud to a person standing at the printer.**
2. **The subject is the thing that acted, and it does a plain thing.** The printer rejected
   the access code. PenguinSlicer cannot connect.
3. **Say what was observed, not a guess at its cause.** The causes are the steps.
4. **Use the words people use,** and one word for one thing: the printer is *connected* or
   not; the printer connector is *online* or *offline*; a device *responds* at an IP address;
   a printer is *paired*. Also: rejected, turned off, restart, Wi-Fi, network, IP address,
   access code, serial number.
5. **Two short sentences, not one joined by a colon, a semicolon or "so".**
6. **Never describe the mechanism.** If a wait matters, say what PenguinSlicer will do and for
   how long.
7. **Numbers are digits.** Times are in the reader's time zone.
8. **A sentence uses only values that exist in its case.** The printer is "the printer".
9. **A step is one action that a person who has never seen this printer or this program can
   do exactly.** It says where: the computer, the screen's page, the switch's name. Where
   the details depend on how a computer was set up, as starting the printer connector does,
   the step names the action and links to a guide page that holds them.
10. **Each list ends with what the user sees when it worked.**
11. **No step risks a print or a firmware update.** A step that turns the printer off first
    says what to look for on its screen.

Examples of the rules:

| Not this | This |
|---|---|
| "The printer connector is not heard from now: the code waits up to ten minutes for it." | "The printer connector is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes." |
| "The device at Shop H2S's address, 192.168.1.40, did not prove it is Shop H2S, so the printer connector sent it nothing." | "A different printer is at IP address 192.168.1.40. Its serial number ends in 9C31." |
| "No news from the printer connector since 2:15 pm." | "The printer connector is offline. PenguinSlicer last heard from it at 2:15 pm." |
| "Shop H2S has not answered the printer connector since it was paired at 2:15 pm." | "The printer has not been connected since it was paired at 2:15 pm." |
| "The computer running the printer connector moved to another network after 2:15 pm." | "The computer running the printer connector changed networks. Its IP address was 192.168.1.23 when the printer was last connected at 2:15 pm. Its IP address is now 10.0.0.57." |
| "If its window was closed, start it again." | "Check that the printer connector is running on this computer. If it is not, start it." with the link "How to check and start the printer connector" |
| "Turn the printer off and on." | "If the printer is not printing and not updating, turn it off, wait 10 seconds and turn it on again." |

## Owner's choice 1: what the serial check demands

**What it is.** How the connector decides that a device is the paired printer before it sends
the access code or moves to a new IP address.

**What the code does today.** Nothing is checked. The connector accepts any certificate and
sends the access code to whatever answers at the IP address.

| Option | What a user sees | Security and cost |
|---|---|---|
| A. The serial number in the certificate | `other_device` only when another printer or device is at the IP address | Stops every accident. Does not stop a person on the same network who forges a certificate with the right serial number; that person can already take over the IP address today |
| B. A, and the certificate must come from one of Bambu Lab's issuers shipped with the connector | The same, and a real printer is refused when its issuer is not in the shipped list | Stops a forger. The issuers differ by model or firmware. The H2S's is not known, and no public copy of the newer one was found |
| C. A, and the public key must be the one recorded at the first connection | The same, and the real printer is refused if its key ever changes, cured only by pairing again at the computer | Stops a forger after the first connection |

**Recommendation: A now,** with the issuer and the key logged at every connection. It removes
the accidents users meet and can never lock a real printer out. B or C follows once the log
shows the H2S's issuer and whether its key is stable.

**Not known:** the H2S's issuer; whether the key survives a restart, a firmware update and a
change of the access code.

## Owner's choice 2: where a change waits

**What it is.** Where an entered access code waits until the connector collects it.

**What the code does today.** Both values change only by pairing again at the computer running
the connector.

| Option | What a user sees | What it costs |
|---|---|---|
| The relay's memory for 10 minutes, sent again by the page's tab after a deploy | A deploy is not noticed while the tab is open. A connector offline for longer never gets it, and the user enters it again | Nothing stored |
| The relay's memory alone | A deploy during the wait drops it; the user enters it again | Nothing stored |
| The paired-printer record, for up to a day | A connector offline for hours still collects it | The access code rests in the state bucket, protected by a key kept in the same service |

**Recommendation: the first.** Once the connector has the change, the connector keeps it until
the printer responds, so the incident's eight hours are covered with nothing stored on the
server.

**Not known:** how often a connector is offline at the moment an access code changes.

## Owner's choice 3: whether the connector searches its network

**What it is.** How the connector finds a printer whose IP address changed.

**What the code does today.** Pairing listens 5 seconds for the printer's announcement. After
that the connector tries the IP address it was given, for ever.

| Option | What a user sees | What it costs |
|---|---|---|
| Listen for the announcement only | A changed IP address is followed only on networks that pass the announcement. The incident's network did not when the printer was paired | Nothing sent |
| Listen, and search the computer's own network | A printer with a new IP address on that network is reconnected with no one acting, at the first search after the printer has finished starting: 1, 2, 5 and 10 minutes into the outage, then every 30 minutes | Up to 1,022 connection attempts in a burst at each search. A school's or a company's network monitoring may flag the computer |
| Neither | The user reads the new IP address on the printer's screen and enters it on the page | Nothing |

"Found" means that the printer's status port opened and its certificate holds the paired
serial number. A printer that is still starting is not found until then, which is why the
early searches repeat.

**Recommendation: listen and search.** Only the search meets the requirement on the one network
known. It runs only during an outage, on the computer's own network, and sends no access code.

**Not known:** whether the H2S's announcement reaches the connector on any network; how long
the H2S takes to start; how a managed network reacts to the burst.

## Owner's choice 4: the icon's word

**What it is.** The word on the printer-status icon while PenguinSlicer cannot connect to the
printer.

**What the code does today.** "Offline" with a grey dot, both when the connector is silent and
when the connector cannot connect to the printer.

| Option | What a user sees | What it costs |
|---|---|---|
| "Offline" in every case | The word of today | The word is false in three cases: a printer that rejected the access code, accepted a login or answers pings is not offline. A screen reader would hear "…is offline. The printer rejected the access code." |
| "Not connected" in every case | A word that is true in all nine | A longer word to fit the header at 320 px; a departure from the mockup's word |
| "Offline" for `connector_offline` and `no_answer`, "Not connected" for the rest | The word matches the case | Two words for a difference the details already explain; the same fit to check |
| A word of its own for `access_code_rejected` | The one case fixed from the page stands out | One more icon state |

**Recommendation: "Not connected" in every case,** with the grey dot.

**Not known:** whether "Not connected" fits the header at 320 px beside the badge; whether users
open the printer details from the icon.

## Owner's choice 5: how a printer is named

**What it is.** The name in the heading of the printer details and on the Send button.

**What the code does today.** The name the printer announced when it was paired. A printer
paired by a typed IP address has none: it is "Bambu Lab printer" until the connector's first
sync names a model the relay knows from the serial number, and again after every restart of
the front server. The H2S of the first setup has a name of its own on its screen, which
PenguinSlicer has never shown.

| Option | What a user sees | What it costs |
|---|---|---|
| As today | "Bambu Lab printer" at times, for the printer that is "Bambu Lab H2S" at others | Nothing |
| Learn from the printer, and keep it | "Bambu Lab H2S" always; the printer's own name once an announcement is heard | One question to the printer at each connection; two fields in the record |
| The same, and a user may name the printer on the page | A name the group chose | A field and a route; needed in any case once a group has several printers |

**Recommendation: learn and keep.** A name a user gives belongs to
[Several printers for a group](../plans/penguin-slicer-plan.md#known-future-work).

**Not known:** whether the H2S tells its model when asked; whether its own name can be read
without the announcement.

## Owner's choice 6: what every user of the group sees of the computer and the network

**What it is.** Which facts about the computer running the connector and its network the
printer details show to every user of the group.

**What the code does today.** None. The log holds the computer's system and the printer's IP
address; the page shows neither.

| Option | What a user sees | What it costs |
|---|---|---|
| Nothing | "the computer running the printer connector", with no hint of which one. The cases about the computer and the IP address lose their figures | Nothing shown |
| The printer's IP address, the computer's IP address, the computer's system and who paired | "The printer connector runs on a Windows computer. Alex Chen paired the printer on Dec 5.", and the IP addresses in the texts above | Private IP addresses and one person's name are shown to the group. Each user of the group can already pair and unpair the printer |
| The same, and the computer's name | "…runs on SHOP-LAPTOP" | A computer's name often holds a person's name. The connector does not send it today |

**Recommendation: the second.** A public IP address is shown as "a public IP address". The
computer's name, its Wi-Fi network's name and every hardware address stay on the computer.

**Not known:** whether a group wants the person who paired named to everyone.

## Owner's choice 7: the limit on rejected access codes

**What it is.** How many wrong access codes the page accepts before it makes a user wait.

**What the code does today.** No access code is entered on the page.

| Option | What a user sees | What it costs |
|---|---|---|
| 5 an hour for each printer | After 5 wrong entries by anyone, nobody can enter the right one until the hour passes | The tightest against guessing; one user locks out the group |
| 5 an hour for each user | A user who mistypes 5 times waits; another user can still enter the right one | A group of many users has more guesses, still far too few to find an 8-character code |
| No limit | No waiting | The page becomes a way to try access codes without end |

**Recommendation: 5 an hour for each user.** Only a rejection counts.

**Not known:** whether the printer itself slows or blocks repeated wrong logins.

## Differences from the code as built

In brief; [the reference](2026-12-07-printer-unreachable-reference.md#differences-from-the-code-as-built)
lists each document and contract.

- **The connector** gains: the look at the network when a try fails, a small file of the last
  connection, the search, moving to a new IP address, the serial check on both ports, taking a
  change from the page, asking the printer its model.
- **The relay** keeps the outage's facts and the printer's serial number, model and name in the
  paired-printer record, and carries a change to the connector.
- **The page** replaces two sentences ("…does not answer the computer the printer connector
  runs on…", "Not heard from for 12 minutes.") with the texts above, and gains the heading's
  second line, the two fields and the troubleshooting details.
- **The icon's word** changes from "Offline" if choice 4 is taken as recommended.
- **Three contracts** gain shapes under "To be built".
- **The session at the H2S** gains what is marked believed here: the WLAN page, a firmware
  update's screen, LAN Only Mode and Developer Mode switched off, a guest network, a restart,
  a changed access code, the announcement, the certificate.

## Adversarial review (folded in)

Three reviews and the owner's reading are folded in. The cases follow from what the connector
can observe, and the incident's order is the log's. Every sentence was tested against the
table of which values exist. The third review found the numbered steps wanting: each now says
where, never risks a print or an update, and ends with what the user sees
when it worked. It also moved the computer changing networks ahead of a different printer,
made the search repeat while a printer starts, gave a new access code a result when the
printer is connected, and stopped two users' tabs from resending over each other. One finding
was not taken: the examples of the rules and this note stay, because they were asked for.
