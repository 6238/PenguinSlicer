# Printers, printer connectors and nozzles in the configuration area

The Printers section of the [configuration area](glossary.md#configuration-area) lists your
[Onshape group](glossary.md#onshape-group)'s printers, each under the
[printer connector](glossary.md#printer-connector) that reaches it, and below them the
[printer types](glossary.md#printer-type) it slices for without sending. This is where printers are added, renamed, given their nozzles and
removed. For the first setup from start to finish, read [Set up a printer](set-up-a-printer.md).

Two screens are easy to mix up. The printer's touchscreen is the screen on the printer itself,
where you read its [serial number](glossary.md#serial-number), IP address and
[access code](glossary.md#access-code). The printer's screen in the configuration area is
PenguinSlicer's page for that printer, described below. Where one of PenguinSlicer's messages says
the printer's screen, it means the touchscreen.

<!-- covers: screens config:printers/list config:printers/printer config:printers/connector config:printers/pair config:printers/add config:printers/add_download -->

## The rows

![The Printers section with the printer connector Shop and two printers under it](picture:printers-rows)

The section lists the Onshape group's printer connectors by name, with each one's printers under
it and a button to add a printer to it. **Add a printer connector** and the list **For download**
come last.

A printer connector's row gives its name and its status:

- **Online**: PenguinSlicer heard from it within the last 2 minutes.
- Offline since and a time, such as Offline since 11:12 am: PenguinSlicer has not heard from it for 2
  minutes or more. When PenguinSlicer knows only the earliest time it could have stopped, the row
  says Offline since at least and that time. When it knows no time at all, the row says Offline.
- "Not heard from since it was paired": it was paired, and has not run since.
- **Pairing**: someone typed its pairing code and the pairing is not finished yet.

A printer's row gives its name, then its model, its state and how many nozzles it has listed, such
as Bambu Lab H2S · Free · 2 nozzles. The state uses the words of the
[printer-status icon](glossary.md#printer-status-icon) at the top of the panel, with who sent the
print when one is going, such as Printing 61%, Sam Rivera. A printer whose fitted nozzle
PenguinSlicer does not know yet shows Nozzle not known in place of the count. See
[The printer-status icon and the printer details](printer-status.md#every-state) for every state.

A printer's row can carry a line in amber:

- For a model PenguinSlicer cannot send to, the reason, in place of the model, state and count. For
  example: "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S
  under For download." [Printer models on these screens](printers-section.md#printer-models-on-these-screens)
  lists the other reasons.
- For a model nobody has printed on yet through PenguinSlicer: "PenguinSlicer has not printed on a
  Bambu Lab X1 Carbon yet. Watch the printer's own screen during its first prints." Here the
  printer's own screen means its touchscreen. See
  [First prints on a new model](printer-models.md#first-prints-on-a-new-model).
- Two printers of the same model on two printer connectors, whose serial numbers end the same way:
  "Shop H2S and Lab H2S are both Bambu Lab H2S printers with serial numbers ending 4F2A. If they
  are one printer, remove one of them." One printer added on two printer connectors would be
  reached two ways at once, so PenguinSlicer points it out.

With nothing paired, the section says "No printer connector is paired yet." and "A printer
connector is the program that links PenguinSlicer to the printers on its network. Pair one, then
add its printers."

While the list is first read it says "Reading the printers…". If PenguinSlicer is being updated at
that moment, it says "PenguinSlicer is being updated. Open this screen again in a minute."

## A printer's screen

![The printer's screen in the configuration area, with its values and its nozzles](picture:printer-screen)

Choose a printer in the list to open the printer's screen in the configuration area. Its title is
the printer's name. The line under it names the printer connector, such as Printer on Shop, with
that printer connector's status when it is not online, then the model and, until the values below
are shown, the last 4 characters of the serial number.

The screen holds the printer's name, its three values and its list of nozzles, with one **Save** for
all of them.

### The name

**Name** is the name everyone in the Onshape group sees in menus, on the Send step and on the
printer-status icon. It has 1 to 40 characters and may not be another printer's name in the Onshape
group. Under the field, a name that breaks a rule is refused with one of:

- "Another printer of this Onshape group is named Shop H2S." with "Choose another name."
- "A name has 1 to 40 characters."
- "A name cannot be empty."
- "A name cannot hold that character."

### The serial number, IP address and access code

PenguinSlicer's server does not keep a printer's access code. Only the printer connector does, in its
files on its computer, so anyone who could read PenguinSlicer's server still could not send a command
to your printer. That is why these three values are shown only on this screen, and only by asking the
printer connector each time the screen opens:

- While it asks, the screen shows Asking Shop… where the values go.
- Then it shows the **Serial number**, **IP address** and **Access code**.
- When the printer connector is offline: "These cannot be shown while Shop is not connected."
- When it does not answer within 15 seconds: "Shop did not answer." with **Try again**.
- When the printer connector needs a restart to take an update of PenguinSlicer: "Shop needs a
  restart to take PenguinSlicer's update. Restart it on its computer, then try again."

PenguinSlicer holds the values only while the screen is open and never saves them in your browser.
Under the access code, a note says "Only Shop keeps it."

### Changing the access code or the IP address

This is the one place to change a printer's access code or IP address. You need it when someone
asked the printer for a new access code on its touchscreen, or when the printer moved to an IP
address the printer connector did not find by itself. The printer's touchscreen shows both under
Settings, then LAN Only on an H2S; [Turning the two modes on](printer-models.md#turning-the-two-modes-on)
gives the place for each model.

1. Press **Change** beside the access code or the IP address.
2. Type the value from the printer's touchscreen into **New access code** or **New IP address**.
3. Press **Save**.

While the field is open the note says "PenguinSlicer passes it to Shop and does not keep it."
**Do not change** closes the field again. After Save, a line under the field follows the change:

- "Sending the new access code to Shop." while the printer connector takes it.
- "Shop H2S accepted the new access code." or "Shop H2S is connected at 192.0.2.41." once it is done.
- "Shop H2S rejected that access code. Read the access code on the printer's screen again and enter
  it." The printer's screen here is its touchscreen.
- "PenguinSlicer cannot connect to Shop H2S right now. It will try the new access code as soon as the
  printer responds."
- "Shop is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start
  Shop on its computer to send it sooner." If it stays offline: "Shop stayed offline, and the new
  access code was not sent. Start Shop on its computer. Then enter the access code again."
- "Shop restarted before it could try the new access code. Enter the access code again."
- For an IP address with no printer at it: "PenguinSlicer could not find a printer at 192.0.2.99."
  with "It is still using 192.0.2.41." and "Read the IP address on the printer's screen again and
  enter it."
- For an IP address where another printer answers: "The printer at 192.0.2.99 has a different serial
  number, ending in 7C1D." The printer connector checks a printer's serial number before it sends
  the access code, so it never hands your access code to the wrong printer.
- "This printer connector is too old to take changes from this page. Restart it on its computer,
  then enter the change again." A restart brings the printer connector up to date.
- When two people change the same value, the later one wins, and the screen says who entered what,
  such as "Alex Chen entered a new access code at 4:32 pm, after yours. Yours was not sent."

### The nozzles

**Nozzles for this printer** lists the nozzles you have for this printer, each a **Size** and a
**Flow**. List every nozzle you might fit, not only the one fitted now: the Settings step offers a
printer's listed nozzles, and PenguinSlicer slices for the one you choose there.

- **Add a nozzle** adds a row. A printer lists at most 8 nozzles.
- The sizes are 0.2, 0.4, 0.6 and 0.8 mm, each standard or [High Flow](glossary.md#high-flow),
  except 0.2 mm, which is standard only.
- **Remove** takes a row away. It is off on the last row: "A printer has at least one nozzle."
- PenguinSlicer refuses the same size and flow twice, as in "Shop H2S already has a 0.4 mm standard
  nozzle."

A Bambu Lab H2S reports which nozzle is fitted. PenguinSlicer marks that row On Shop H2S now, or Last
reported by Shop H2S while the printer is not connected, and adds that it does not report the flow
when the printer gives only the size. A line above the list says when the report and the list
disagree:

- "Shop H2S has not reported the nozzle fitted now. PenguinSlicer reads it when Shop reaches the
  printer."
- "Shop H2S reports a 0.8 mm standard nozzle fitted now. It is not in this list." (in amber). Add
  that nozzle; otherwise the Send step holds any send sliced for another one.
- "Shop H2S last reported a 0.8 mm standard nozzle. It is not in this list."

Before every send, PenguinSlicer checks that the printer has the nozzle the parts were sliced for;
see [The Send step](send-step.md#the-nozzle).

A fitted nozzle that PenguinSlicer has no profile for on that model shows, for example,
"PenguinSlicer does not slice for a Bambu Lab A1 mini with a 0.2 mm High Flow nozzle yet." The H2S's
0.8 mm nozzle is offered, but every profile of the
[built-in default](glossary.md#built-in-default) fails at the Preview step on it until you set the
**Supports** menu on the Settings step to Off: see
[Printer models and nozzles](printer-models.md#the-h2ss-08-mm-nozzle).

### Saving and removing a printer

One **Save** writes the name and the nozzles, and passes a new access code or IP address on to the
printer connector. A green line then says what changed, such as "Added a 0.4 mm standard nozzle to
Shop H2S." or "Renamed the printer Shop H2S to Garage H2S."

**Remove this printer** asks first, where the buttons were: "Remove Shop H2S? Nobody in Quillmont
Makers can send to it until it is added again." When a print is going on it, the question adds, for
example, "Sam Rivera's print on it keeps printing, but PenguinSlicer stops following it." Removing a
printer never stops a print. After the removal the list says "Removed the printer Shop H2S." and the
printer connector forgets the printer's access code.

If another user removes the printer while you have its screen open, the screen says "This printer
is no longer in this Onshape group."

## A printer connector's screen

![The printer connector's screen in the configuration area](picture:connector-screen)

Choose a printer connector in the list to open its screen in the configuration area. This is not
the printer connector's own window on its computer. Its title is the printer connector's name, and
the line under it names the Onshape group and the status, such as Printer connector of Quillmont
Makers · Online. Below that:

- Which kind of computer it runs on, when PenguinSlicer knows: Runs on a Windows computer, Runs on a
  Mac or Runs on a Linux computer.
- Who paired it and when, such as Paired by Sam Rivera on Dec 5.
- **Its printers**, by name, or "None yet. Add them in Printers."
- **Name**, its one field, to rename it, with the same rules as a printer's name. A name another
  printer connector has is refused with "Another printer connector of this Onshape group is named
  Shop."
- **Moving this printer connector to another computer**, which links to the steps in
  [Keep the printer connector running](run-the-printer-connector.md#moving-the-printer-connector-to-another-computer).

**Remove this printer connector** asks first, naming its printers: "Remove the printer connector
Shop and its 2 printers? If it will not run again, delete it from that computer. Its files hold
their access codes." With no printers the question is "Remove the printer connector Shop? If it will
not run again, delete it from that computer." A print going on one of its printers keeps printing,
and the question says so, as in "Sam Rivera's print on Shop H2S keeps printing, but PenguinSlicer
stops following it."

Removing a printer connector removes its printers from the Onshape group. The program stays on its
computer until someone deletes it there, and PenguinSlicer no longer accepts it. Delete it if it
will not run again, because its files still hold the printers' access codes.

## Add a printer connector

**Add a printer connector** pairs a new printer connector with the Onshape group. Its line says, for
example, "A new printer connector for Quillmont Makers", then two steps:

1. "On a computer on the same network as the printer, run the printer connector." The link
   **How to run it** opens the steps in
   [Set up a printer](set-up-a-printer.md#run-the-printer-connector-the-first-time).
2. "Type the code the printer connector shows." The printer connector shows its
   [pairing code](glossary.md#pairing-code) in its window when it starts and is not yet paired.

Type the pairing code into **Code**, a name into **Name for this printer connector** (such as Shop,
or the room it serves), and press **Pair**.

The printer connector offers its pairing code to PenguinSlicer when it starts and every 6 seconds
after, so the pairing can take a few seconds after you press **Pair**. A pairing code is good for
15 minutes, and the printer connector shows a new one when it runs out. The screen then says "The
printer connector Shop is paired. Add its printers next."

What can go wrong:

- "No printer connector is showing that code right now." with "Check the code and try again in a
  moment." The pairing code was mistyped or has run out, or the printer connector has stopped. Look
  at its window for the pairing code it shows now.
- "Another printer connector of this Onshape group is named Shop." with "Choose another name."
- "This Onshape group already has 20 printer connectors." with "Remove one before pairing another."

## Add a printer

**Add a printer** adds a printer to one printer connector. Each printer connector's row in the list
has its own button for it, naming the printer connector, and the screen's line says, for example,
"A new printer on Shop".

Before the fields, the screen says "PenguinSlicer reaches a printer only when LAN Only Mode and
Developer Mode are both on." These are two switches on the printer's touchscreen:
[LAN Only Mode](glossary.md#lan-only-mode) keeps the printer on its own network, and
[Developer Mode](glossary.md#developer-mode) lets it take commands from PenguinSlicer. Two links
help: **What this changes on the printer** and **Where to find these on the printer's screen**,
which open [Printer models and nozzles](printer-models.md).

The fields, each read from the printer's touchscreen but the name:

- **Name**: the printer's name in the Onshape group, 1 to 40 characters.
- **Serial number**: "A serial number has 8 to 32 letters and digits."
- **IP address**: the printer's address on its network.
- **Access code**.

Press **Add printer**. What you typed goes to the printer connector, which connects to the printer
to check it; PenguinSlicer keeps none of it. That can take a while: the screen says, for example,
"Shop is connecting to the printer." and keeps following the addition for up to 10 minutes, sending
it again if it went missing. You can go to another section or close the configuration area
meanwhile. If the printer could not be added, PenguinSlicer tells you there, and the screen comes
back with what you typed.

You then see "Bench H2S is added. Everyone in Quillmont Makers can now send to it." A printer that
reports its nozzle adds, for example, "It reports a 0.6 mm High Flow nozzle, now in its list of
nozzles. Add its other nozzles on its screen." Its screen there is the printer's screen in the
configuration area. A printer of a model PenguinSlicer cannot send to, or has not printed on, is
still added, and the message gives that model's line after the name (see
[Printer models on these screens](printers-section.md#printer-models-on-these-screens)).

If the printer could not be added, the screen says what the printer connector found and what to do.
In these messages, the printer's screen is its touchscreen:

- "The printer rejected the access code." with "Check the access code on the printer's screen, then
  press Add printer again."
- "Nothing answered at that IP address within 15 seconds." with "Check the IP address on the
  printer's screen, and that the printer is on." On a Mac, this can also mean macOS is keeping the
  printer connector off the local network; see
  [Errors and warnings](errors.md#not-connected).
- "The printer at that IP address has another serial number." with "Check the serial number and the
  IP address on the printer's screen." The printer connector reads the serial number from the
  printer before it sends the access code, so a mistyped address never gives your access code to
  another printer.
- "The printer answered, but the printer connector could not connect to it." with "Check that LAN
  Only Mode and Developer Mode are on."
- "The printer connector Shop already has this printer, as Shop H2S."
- "The printer connector Shop did not finish adding Bench H2S within 10 minutes." with "Press Add
  printer again."
- "Alex Chen removed Bench H2S before it was added." with "Add it again to send to it."
- "The printer connector Shop is offline." with "Start it, then press Add printer again."
- "The printer connector Shop already serves 10 printers." with "Remove one before adding another."
- "That is not an access code." or "That is not an IP address." for a value of the wrong form, each
  with a step that says where the printer's touchscreen shows it.
- A name or a serial number that breaks its rule, with the rule's sentence.

## For download

![For download with one printer type](picture:for-download)

**For download** lists the printer types your Onshape group slices for
without PenguinSlicer sending to them, each with one nozzle, such as Bambu Lab X1 Carbon, 0.4 mm
standard nozzle. Use it for a printer PenguinSlicer cannot send to yet, such as a Bambu Lab P2S, or
for a printer on another network that you print to some other way. On the Settings step these
printer types appear in the printer menu under For download; when you choose one, the Send step
offers only Download.

With none listed: "None. Add a printer type to slice for a printer PenguinSlicer does not send to."

An entry can carry a line from PenguinSlicer's catalog:

- "No longer offered. It still slices." The catalog no longer offers this printer type to add, but
  the entry keeps working.
- "PenguinSlicer can no longer slice for this printer type. Remove it and add another." (in amber)

**Remove** on an entry asks in its row: "Remove Bambu Lab X1 Carbon from For download?"

**Add a printer type for download** opens a screen whose line says, for example, "A printer type to
slice for and download, for Quillmont Makers".

1. Choose a **Model**.
2. Choose a **Nozzle** size and, where that size comes in both, a **Flow**.
3. Press **Add**.

The screen starts on the first model not yet listed, with its 0.4 mm nozzle where it has one,
standard before High Flow. Each model can be listed once: "Bambu Lab X1 Carbon is already under For
download." Once every printer type PenguinSlicer offers is listed, the screen says "For download
already holds every printer type PenguinSlicer offers." and its button is off. After **Add**, a
green line says, for example, "Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under For
download."

## Removing

Every removal asks first, where the buttons were or in the row, and names what goes:

| What | The question | What else happens |
|---|---|---|
| A printer | "Remove Shop H2S? Nobody in Quillmont Makers can send to it until it is added again." | A print going on it keeps printing; PenguinSlicer stops following it. The printer connector forgets its access code. |
| A printer connector | "Remove the printer connector Shop and its 2 printers? If it will not run again, delete it from that computer. Its files hold their access codes." | Its printers go with it. Prints on them keep printing. |
| A printer type for download | "Remove Bambu Lab X1 Carbon from For download?" | The Settings step no longer offers it. |
| A nozzle | No question: the row goes, and Save writes it. | Off on the last nozzle. |

Each removal is a saved change, so the History records it with who made it. To undo a removal of a
printer or a printer connector, add it again the way it was added first.

## Printer models on these screens

PenguinSlicer reads each printer's model from the printer itself when it is added. A printer of a
model it does not simply send to shows one of these lines:

| The line | What it means |
|---|---|
| "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." | The printer has not said which model it is yet. Sending to it is off until it does. |
| "PenguinSlicer cannot slice for a Bambu Lab H2C." | PenguinSlicer has no profile for this model at all, such as the H2C or the A2L. |
| "PenguinSlicer does not slice for a Bambu Lab X1 Carbon yet." | PenguinSlicer slices for the model, but has no profile for any nozzle listed for this printer. |
| "PenguinSlicer cannot slice for or send to a printer with two nozzles yet." | A Bambu Lab H2D, H2D Pro or X2D. |
| "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." | PenguinSlicer slices for the model but does not send to it yet. |
| "PenguinSlicer has not printed on a Bambu Lab X1 Carbon yet. Watch the printer's own screen during its first prints." | PenguinSlicer sends to the model, but nobody has printed on one through PenguinSlicer yet, so what it shows about a print may be wrong. |

[Which models PenguinSlicer sends to](printer-models.md#which-models-penguinslicer-sends-to) lists
every model and what has been tried on it.

## Limits

- A printer connector serves at most 10 printers.
- An Onshape group pairs at most 20 printer connectors.
- A printer lists at least 1 and at most 8 nozzles.
- A name of a printer or a printer connector has 1 to 40 characters.
- A serial number has 8 to 32 letters and digits.
- A pairing code is good for 15 minutes.

Every figure PenguinSlicer holds to is on [Limits and figures](limits.md).
