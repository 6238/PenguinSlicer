# Printers, printer connectors and nozzles in the configuration area

The Printers section of the [configuration area](glossary.md#configuration-area) lists the printers
of the [configuration](glossary.md#configuration) shown, below them the
[printer connectors](glossary.md#printer-connector) that reach them, and last the
[printer types](glossary.md#printer-type) you slice for without sending. This is where printers are added, renamed, given their nozzles and
removed. The bar at the top names the configuration shown, and its menu shows another
([The configuration shown](configuration-area.md#the-configuration-shown)). For the first setup from start to finish, read [Set up a printer](set-up-a-printer.md).

Two screens are easy to mix up. The printer's touchscreen is the screen on the printer itself,
where you read its [serial number](glossary.md#serial-number), IP address and
[access code](glossary.md#access-code). The printer's screen in the configuration area is
PenguinSlicer's page for that printer, described below. Where one of PenguinSlicer's messages says
the printer's screen, it means the touchscreen. A Prusa has a screen of its own too: on an
MK3S+ you read only its IP address there, and on the other models the username and password as well.

<!-- covers: screens config:printers/list config:printers/printer config:printers/connector config:printers/pair config:printers/add config:printers/add_download -->

## The rows

![The Printers section with two printers and the printer connector Shop](picture:printers-rows)

The section has three lists, one below the other:

- **Printers**: every printer of the configuration, then a line to add a printer to each printer
  connector, such as Add a printer to Shop.
- **Printer connectors**: every printer connector of the configuration, then
  **Add a printer connector**.
- **For download**: the printer types you slice for without sending, then
  **Add a printer type for download**.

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
When the configuration has more than one printer connector, the row also names the printer's own, such
as Printer connector: Shop.

A printer's row can carry a line in amber:

- For a model PenguinSlicer cannot send to, the reason, in place of the model, state and count. For
  example: "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S
  under For download." [Printer models on these screens](printers-section.md#printer-models-on-these-screens)
  lists the other reasons.
- For the X1, P1 and A1 families and every Prusa: "Watch the printer's own screen during the first
  prints." Here the printer's own screen is the one on the printer itself. See
  [First prints on a new model](printer-models.md#first-prints-on-a-new-model).
- Two printers of the same model on two printer connectors, whose serial numbers end the same way:
  "Shop H2S and Lab H2S are both Bambu Lab H2S printers with serial numbers ending 4F2A. If they
  are one printer, remove one of them." One printer added on two printer connectors would be
  reached two ways at once, so PenguinSlicer points it out.

With nothing paired, **Printers** says "No printer connector is paired yet." and **Printer connectors** says "A printer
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

The screen holds the printer's name, the values PenguinSlicer connects to it with, and its list of
nozzles, with one **Save** for all of them.

### The name

**Name** is the name everyone who can use the printer sees in menus, on the Send step and in the
[printer details](glossary.md#printer-details). It has 1 to 40 characters and may not be another printer's name in the same
configuration. Under the field, a name that breaks a rule is refused with one of:

- "The configuration already has a printer named Shop H2S." with "Choose another name."
- "A name has 1 to 40 characters."
- "A name cannot be empty."
- "A name cannot hold that character."

### The serial number, IP address and access code

A Bambu Lab printer has these three values. A Prusa has its **IP address** and the **Username** and
**Password** of its [PrusaLink](glossary.md#prusalink) instead, and everything here holds for them too.

PenguinSlicer's server does not keep a printer's access code or password. Only the printer connector
does, in its files on its computer, so nothing the server stores opens your printer. That is why the
values are shown only on this screen, and only by asking the printer connector each time the screen
opens:

- While it asks, the screen shows Asking Shop… where the values go.
- Then it shows the values.
- When the printer connector is offline: "These cannot be shown while Shop is not connected."
- When it does not answer within 15 seconds: "Shop did not answer." with **Try again**.
- When the printer connector needs a restart to take an update of PenguinSlicer: "Shop needs a
  restart to take PenguinSlicer's update. Restart it on its computer, then try again."

PenguinSlicer holds the values only while the screen is open and never saves them in your browser.
Under the access code or the password, a note says "Only Shop keeps it."

### Changing a Prusa's IP address, username or password

Change them here when the printer has a new IP address, or when someone set a new password in
PrusaLink. PenguinSlicer does not look for a Prusa whose IP address changed, so this is the way to
bring it back.

1. Read the new IP address on the printer's own screen. An MK3S+ shows it when it has been idle for
   half a minute, the other models under Settings, Network.
2. Press **Change** beside the value that is no longer right, and type the new one. The username and
   the password are the ones that open the PrusaLink page of the printer in a browser. Every model but the MK3S+
   shows them under Settings, Network, PrusaLink.
3. Press **Save**.

A line under the field then says how it went, as in the list below for a Bambu Lab printer.

### Changing the access code or the IP address

These steps are for a Bambu Lab printer. This is the one place to change a printer's access code or IP address. You need it when someone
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
- The menus offer the sizes PenguinSlicer slices for on that model, each standard, or
  [High Flow](glossary.md#high-flow) where the model has it. A Bambu Lab printer has 0.2,
  0.4, 0.6 and 0.8 mm, and a Prusa has others too
  ([Nozzle sizes and flows](printer-models.md#nozzle-sizes-and-flows)).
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
Makers can send to it until it is added again." In Only me it asks "Remove Shop H2S? You cannot send
to it until it is added again." When a print is going on it, the question adds, for
example, "Sam Rivera's print on it keeps printing, but PenguinSlicer stops following it." Removing a
printer never stops a print. After the removal the list says "Removed the printer Shop H2S." and the
printer connector forgets the printer's access code, or its username and password.

If another user removes the printer while you have its screen open, the screen says "This printer
is no longer in the configuration."

## A printer connector's screen

![The printer connector's screen in the configuration area](picture:connector-screen)

Choose a printer connector in the list to open its screen in the configuration area. This is not
the printer connector's own window on its computer. Its title is the printer connector's name, and
the line under it gives its status, such as Printer connector · Online. Below that:

- Which kind of computer it runs on, when PenguinSlicer knows: Runs on a Windows computer, Runs on a
  Mac or Runs on a Linux computer.
- Who paired it and when, such as Paired by Sam Rivera on Dec 5.
- **Its printers**, by name, or "None yet. Add them in Printers."
- **Configuration**, a menu to
  [move it to another configuration](printers-section.md#moving-a-printer-connector-to-another-configuration).
  It is there when you have more than one configuration.
- **Name**, to rename it, with the same rules as a printer's name. A name another
  printer connector has is refused with "The configuration already has a printer connector
  named Shop."
- **Moving this printer connector to another computer**, which links to the steps in
  [Keep the printer connector running](run-the-printer-connector.md#moving-the-printer-connector-to-another-computer).

**Remove this printer connector** asks first, naming its printers: "Remove the printer connector
Shop and its 2 printers? If it will not run again, delete it from that computer. Its files hold
their access codes." It says passwords for a Prusa. With no printers the question is "Remove the printer connector Shop? If it will
not run again, delete it from that computer." A print going on one of its printers keeps printing,
and the question says so, as in "Sam Rivera's print on Shop H2S keeps printing, but PenguinSlicer
stops following it."

Removing a printer connector removes its printers from the configuration. The program stays on its
computer until someone deletes it there, and PenguinSlicer no longer accepts it. Delete it if it
will not run again, because its files still hold the printers' access codes and passwords.

### Moving a printer connector to another configuration

Move a printer connector when other people are to use its printers, for example from
[Only me](glossary.md#only-me) to an [Onshape group](glossary.md#onshape-group). Anyone who can use the printers can move them.

1. On the printer connector's screen, choose the other configuration under **Configuration**. A line
   under the menu says who will be able to send to the printers, such as "Everyone in Quillmont Makers
   can send to Shop H2S and Lab P1S. They use the filaments and profiles of Quillmont Makers." or "Only
   you can send to Shop H2S."
2. Press **Save**.

The printer connector and all its printers are then in the other configuration, and the History of
each of the two configurations records the move. Nobody has to do anything at the printer connector's
computer. Move it while its printers are free: a print going on one of them keeps printing, but
PenguinSlicer stops following it.

## Add a printer connector

**Add a printer connector** pairs a new printer connector, which goes into the configuration named in
the bar at the top, and so does every printer you add to it. To add a printer for yourself alone,
choose Only me there first. The screen's line names the configuration, for
example "A new printer connector for Quillmont Makers". Then come two steps:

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
- "The configuration already has a printer connector named Shop." with "Choose another name."
- "The configuration already has 20 printer connectors." with "Remove one before pairing another."

## Add a printer

**Add a printer** adds a printer to one printer connector. Each printer connector's row in the list
has its own button for it, naming the printer connector, and the screen's line says, for example,
"A new printer on Shop".

The first field, **Kind of printer**, is Bambu Lab or Prusa. Bambu Lab is chosen when the screen
opens. The other fields follow from it. What you typed, and the model you chose for a Prusa, stay
when you change it and change it back.

### A Bambu Lab printer's fields

Before the fields, the screen says "PenguinSlicer reaches a printer only when LAN Only Mode and
Developer Mode are both on." These are two switches on the printer's touchscreen:
[LAN Only Mode](glossary.md#lan-only-mode) keeps the printer on its own network, and
[Developer Mode](glossary.md#developer-mode) lets it take commands from PenguinSlicer. Two links
help: **What this changes on the printer** and **Where to find these on the printer's screen**,
which open [Printer models and nozzles](printer-models.md).

The fields, each read from the printer's touchscreen but the name:

- **Name**: what people will know the printer by, 1 to 40 characters.
- **Serial number**: "A serial number has 8 to 32 letters and digits."
- **IP address**: the printer's address on its network.
- **Access code**.

### A Prusa's fields

- **Model**: MK3S+, MK3.5, MK4, MK4S, MINI+, XL, CORE One or CORE One L. PenguinSlicer chooses none for
  you, and **Add printer** stays off until you choose one, since files for another model are wrong for
  your printer.
- **Name**: what people will know the printer by, 1 to 40 characters.
- **IP address**: the one the printer's own screen shows. If you reach PrusaLink by a name, such as
  `prusalink.local`, you can type that name instead.
- **Username** and **Password**: the ones that open the PrusaLink page of the printer in a browser.
  On every model but the MK3S+ the printer's own screen shows them.
  Get the printer ready says where to find them, for [an MK3S+](set-up-a-printer.md#a-prusa-mk3s) and for
  [the other models](set-up-a-printer.md#a-prusa-with-its-own-prusalink).

There is no serial number to type: the printer connector reads it from PrusaLink.

### When the printer connector cannot add a Prusa

If the printer connector was started before PenguinSlicer could send to a Prusa, choosing a Prusa
shows a message in place of the fields under **Model**. When the printer connector can add an MK3S+ and is
too old for the other models, the message comes once you choose one of those, with the model's name, as in
"Shop cannot add a Prusa MK4S yet." It says whether a restart helps:

- "Shop cannot add a Prusa printer yet. Restart it on its computer: it then brings itself up to
  date." See [Restart it](run-the-printer-connector.md#restart-it).
- "Shop cannot add a Prusa printer yet. The printer connector for a Mac that can add one is not out
  yet, so a restart does not help. Look here again later." The same can be said of a Windows computer
  or a Linux computer. There is nothing to do but wait.
- "Shop cannot add a Prusa printer. Download the printer connector again and run it in place of this
  one." See
  [Run the printer connector the first time](set-up-a-printer.md#run-the-printer-connector-the-first-time).
  Stop the old one first with Ctrl-C in its window, and download the new one into the same folder. It
  then keeps the pairing and the printers.
- "Shop cannot add a Prusa printer yet. Restart it on its computer. If this line is still here after
  that, the printer connector that can add one is not out yet for that computer."

When another printer connector of the same configuration can add a Prusa, a line names it, such as
`"Workshop can add it."`, with a button that takes you there. Use it only if that printer connector is
on the same network as the Prusa. The fields appear by themselves once the printer connector can add
one. Its Bambu Lab printers go on working all the while.

### Adding it

Press **Add printer**. What you typed goes to the printer connector, which connects to the printer
to check it; PenguinSlicer keeps none of it. That can take a while: the screen says, for example,
"Shop is connecting to the printer." and keeps following the addition for up to 10 minutes, sending
it again if it went missing. You can go to another section or close the configuration area
meanwhile. If the printer could not be added, PenguinSlicer tells you there, and the screen comes
back with what you typed.

You then see "Bench H2S is added. Everyone in Quillmont Makers can now send to it.", or in Only
me "Bench H2S is added. Only you can send to it." A printer that
reports its nozzle adds, for example, "It reports a 0.6 mm High Flow nozzle, now in its list of
nozzles. Add its other nozzles on its screen." Its screen there is the printer's screen in the
configuration area. A Bambu Lab printer of a model PenguinSlicer cannot send to, and a
printer of the X1, P1 or A1 family or a Prusa, is added too, and the message gives that model's line after the name (see
[Printer models on these screens](printers-section.md#printer-models-on-these-screens)).

A Prusa can add two lines of its own. "PrusaLink does not say whether its nozzle is High Flow. If it is,
choose Shop MK4S here and add that nozzle." comes for a model that can have such a nozzle. "The printer
says that it is a Prusa MK4." comes when that is not the model you chose, and stays on the printer's
screen in the configuration area. PenguinSlicer goes on with the model you chose. If the printer is right, remove it
and add it again under that model.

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

For a Prusa, some of the answers are its own:

- "PrusaLink rejected the username or the password." with "Type the ones that open the PrusaLink page
  of the printer, then press Add printer again." On every model but the MK3S+ the second sentence is
  "Type the ones the printer's screen shows under Settings, Network, PrusaLink, then press Add printer
  again."
- "Nothing answered at that IP address within 15 seconds." with "Check the IP address on the printer's
  screen, and that the printer and its Raspberry Pi are on." On the other models it says "Check the IP
  address on the printer's screen, that the printer is on, and that PrusaLink is enabled there under
  Settings, Network, PrusaLink."
- "What answered at that IP address is not PrusaLink." with "Check the IP address on the printer's
  screen." Another device has that IP address.
- "The printer at that IP address is not a Prusa MK3S+." with "Choose the right one under
  Model." The printer is not added.
- "PrusaLink answered, but it has not reached its printer." with "Check that the printer is on and that
  its cable to the Raspberry Pi is in place, then press Add printer again." On every model but the MK3S+
  it says "PrusaLink answered, but it did not say which printer it is." with "Check that the printer has
  finished starting, then press Add printer again."
- "This PrusaLink is too old for PenguinSlicer." with "Update PrusaLink to version 0.7 or later, then
  press Add printer again."
- "That is not a username PrusaLink can have." or "That is not a password PrusaLink can have." for a
  value PrusaLink itself would refuse. Look for a character too many or too few.

## For download

![For download with one printer type](picture:for-download)

**For download** lists the configuration's printer types, which you slice for
without PenguinSlicer sending to them, each with one nozzle, such as Bambu Lab X1 Carbon, 0.4 mm
standard nozzle. Use it for a printer PenguinSlicer cannot send to yet, such as a Bambu Lab P2S, or
for a printer on another network that you print to some other way. On the Settings step these
printer types appear in the Printer menu after the configuration's printers, marked For download;
when you choose one, the Send step offers only Download.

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
| A printer | "Remove Shop H2S? Nobody in Quillmont Makers can send to it until it is added again.", or in Only me "Remove Shop H2S? You cannot send to it until it is added again." | A print going on it keeps printing; PenguinSlicer stops following it. The printer connector forgets its access code, or its username and password. |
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
| "Watch the printer's own screen during the first prints." | PenguinSlicer sends to the model. Watch the screen on the printer itself during the first prints. |

[Which models PenguinSlicer sends to](printer-models.md#which-models-penguinslicer-sends-to) lists
every model.

## Limits

- A printer connector serves at most 10 printers.
- A configuration holds at most 20 printer connectors.
- A printer lists at least 1 and at most 8 nozzles.
- A name of a printer or a printer connector has 1 to 40 characters.
- A serial number has 8 to 32 letters and digits.
- A pairing code is good for 15 minutes.

Every figure PenguinSlicer holds to is on [Limits and figures](limits.md).
