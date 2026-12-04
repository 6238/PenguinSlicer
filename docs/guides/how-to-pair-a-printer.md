# How to pair a printer

Pairing joins your group to its printer, once. After that, everyone in your group can send
a sliced plate to that printer from PenguinSlicer. A group has one printer.

If you came here from PenguinSlicer's **Send** step, where it says "Sliced file cannot be
sent directly to printer.", your group has no printer paired yet. You can still press
**Download the sliced file** there and print the file another way; this page is how to pair
the printer so that the next plate can be sent straight to it. The pairing itself is done in
two places: first at the computer the printer connector runs on, then in PenguinSlicer, in
the **printer details**, which open from the printer's status at the top right of the panel
on every step.

This page has not yet been tried at a real printer. A few of its steps are therefore
unconfirmed; they are marked, and listed at the end under
[What has not been tried at a real printer](#what-has-not-been-tried-at-a-real-printer).

## What you need

- **A computer for the printer connector**, on the same network as the printer, that can
  be left switched on whenever you want to print. It runs the printer connector, which
  passes your plates to the printer. The printer connector runs
  only while its window is open and the computer is on.
- **Someone at that computer, and someone signed in to PenguinSlicer.** They can be the
  same person, or two people on the telephone. Anyone in the group can do either part.
- **About a quarter of an hour.** The pairing code the printer connector shows is good for
  fifteen minutes.

## At the printer

1. On the printer's own screen, put the printer in its **LAN-only mode** and switch on its
   **Developer Mode**. (Unconfirmed: which menus these are in on the H2S is not yet written
   down here.)
2. Note the printer's **access code**: the password the printer shows on its screen for
   programs on its network. You will type it into the printer connector in a moment. If the
   printer connector cannot find the printer by itself, you will also need the printer's
   network address and its serial number.

## At the computer the printer connector runs on

1. **Install Python**, version 3.11 or newer, from python.org. On Windows, tick "Add
   python.exe to PATH" while installing.
2. **Install the printer connector.** Open a terminal window (on Windows, the Command
   Prompt) and type this one line, which fetches the printer connector and installs it:

   ```
   python -m pip install "https://github.com/6238/PenguinSlicer/archive/refs/heads/main.zip#subdirectory=delivery/connector"
   ```

   It takes a minute or so and ends with a line beginning "Successfully installed".
3. **Start the pairing.** In the terminal window, type the command below, with
   PenguinSlicer's address in place of `ADDRESS`: the address you open PenguinSlicer at in
   your browser, such as `https://` followed by its name:

   ```
   python -m penguin_delivery_connector pair --backend ADDRESS
   ```

   The address is required the first time: without it the printer connector says so and
   pairs nothing. A later pairing on the same computer reuses the address given before. An
   address that starts with `http://` rather than `https://` is refused unless `--dev` is
   added at the end of the command: such an address is for trying PenguinSlicer out, not
   for everyday use.

   The printer connector listens on the network for five seconds for printers announcing
   themselves, and lists those it hears, each with a number: type the number of yours. If
   it hears none, which is usual on a network that keeps its computers apart, it asks you
   to type the printer's address and serial number. It then asks for the access code,
   connects to the printer and waits up to twenty seconds for the printer to answer.

   - If the printer does not answer, the printer connector says so, advises you to check
     the printer's mode and the access code, and saves nothing. Check both and start the
     pairing again.
   - If the printer answers, the printer connector shows a **pairing code**: eight letters
     and digits in two groups of four, such as `B6MQ-DN77`.

4. **Start the printer connector and leave it running.** In the terminal window, type:

   ```
   python -m penguin_delivery_connector run
   ```

   Leave that window open. Until the pairing is finished the printer connector shows the
   pairing code too, says once a minute that it is waiting for it to be typed into
   PenguinSlicer, and shows a new code when the old one has run out. Nothing starts the
   printer connector again after the computer restarts: whoever uses that computer starts
   it again the same way.

If you had to type the printer's address, the printer has not told the printer connector
its name, and PenguinSlicer calls it "Bambu Lab printer". If the printer connector found the
printer by itself, PenguinSlicer uses the name the printer reports, the one its owner gave
it at the printer.

The printer connector keeps the address of PenguinSlicer given when it was first paired, and
uses it from then on.

## In PenguinSlicer

1. Open PenguinSlicer and sign in. At the top right of the panel, the printer's status
   reads **No printer**. It is there on every step, so you can pair from whichever step
   you are on, before or after slicing a plate.
2. Rest the pointer on it, or click it, to open the **printer details**. They say
   "PenguinSlicer needs to be paired with a printer." and hold a field, **Pairing code**,
   with a **Pair** button.
3. Type the code the printer connector shows, in capitals or small letters, with or
   without its hyphen, and press **Pair**.

What you see next:

| What happened | What you see |
|---|---|
| The code is right | The form goes, and a message says, for example, "Paired with Shop H2S. Everyone in Maker Club can now send to it.", with your printer's name as the printer itself reports it and your group's name. For up to about half a minute the printer's status shows a grey dot and "…", while it waits to hear from the printer connector; then it shows the printer's state, such as **Free** |
| No printer connector is showing that code | "No printer connector is showing that code right now. Check the code and try again in a moment." This is the one answer to every wrong code: mistyped, run out after its fifteen minutes, or already used. Now and then, for up to half a minute, it is also the answer to a right code; so if you are sure of the code, wait half a minute and type it again |
| Too many wrong codes | The field and the button are switched off, with a sentence saying how long to wait, such as "Too many wrong codes. Wait a minute, then try again." |
| Your group already has a printer paired | "This group already has a printer paired, Shop H2S. Unpair Shop H2S in the printer details first, then type the new code." |

The printer connector says on its own screen that it is paired. From then on it keeps the
pairing: switching that computer off and on again, or leaving it off for a long time, needs
no pairing again, only starting the printer connector again.

If fifteen minutes pass before anyone types the code, the printer connector makes a new code
and shows it. Type the new one.

## Unpairing, and pairing again

At the bottom of the printer details is a link, **Unpair this printer**. It asks first;
once you unpair, nobody in the group can send to that printer until it is paired again.
While a print sent from PenguinSlicer is going on, the link is switched off and says why:
unpair the printer once the print has ended. After an unpairing, the printer connector says
on its screen that it has been unpaired and how to pair it again.

To pair again after an unpairing, start again from **Start the pairing** at the computer the
printer connector runs on, and type the new code in PenguinSlicer.

Starting the pairing on a printer connector that is already paired changes nothing: it says
that it is already paired and names the printer. To pair it afresh on purpose, first unpair
the printer in PenguinSlicer, then type at the computer the printer connector runs on:

```
python -m penguin_delivery_connector pair --fresh
```

It shows a new code; type it in PenguinSlicer.

If the printer connector says that it must be paired again and shows a new code by itself
(this can happen when it was switched off for more than a week), unpair the printer in
PenguinSlicer and type the new code.

## When the printer connector is out of date

When the printer connector is older than the current one, the printer details say "The
printer connector for Shop H2S is out of date." To bring it up to date, stop the
printer connector (close its window), type the install command of
**Install the printer connector** again with `--force-reinstall` added after `install`,
then start the printer connector again. It keeps its pairing on that computer, so no pairing again should be needed; this
too is unconfirmed.

## When something is wrong

- **The printer's status reads Offline.** Nothing has been heard from the printer connector
  for two minutes. Check that the computer is on, that the printer connector's window is
  still open, and that the computer is on the network. The printer connector has a third
  command, which says what it sees (whether the printer answers, whether PenguinSlicer
  answers) without disturbing it:

  ```
  python -m penguin_delivery_connector status
  ```

- **The printer's status reads Offline and the details say the printer does not answer the
  computer the printer connector runs on.** The printer connector is running but cannot
  reach the printer. Check that the printer is switched on and on its network.
- **The printer connector stops with a line beginning "error".** That line says what went
  wrong. What to do for each such line is not yet written down here.

## What has not been tried at a real printer

The whole chain (PenguinSlicer in a browser, PenguinSlicer itself and the printer connector)
has been tried together on one computer, against a simulated printer, as PenguinSlicer
stands on Wed 2026-12-02. It has never been tried at a real printer, nor with the
printer connector on a computer of its own. These steps can be confirmed only at a real Bambu Lab
H2S, in a session planned for that purpose ([the walk for that session](session-at-the-h2s.md)
says how each will be confirmed):

- **The printer's mode.** PenguinSlicer expects the printer to be in its LAN-only mode
  with Developer Mode switched on. When the printer does not answer, the printer connector
  states as a fact that Developer Mode is required, because the printer refuses a print
  started by other programs in any other mode; that is what PenguinSlicer expects, and it
  is not yet known whether the H2S really does refuse. It is also not yet known what the
  printer stops doing in that mode; Bambu's own online services are the likely loss.
- **Finding the printer on the network.** Whether the printer connector can find the
  printer by itself, or whether you will have to type its address and serial number.
- **Where the printer shows its access code, address and serial number** on its own
  screen.
- **Windows.** The printer connector has never been run on Windows, the likely system of the
  computer it runs on. Installing it, pairing, running it and getting past the computer's
  firewall are all untried there. The install command has been tried on Linux.
- **How long the printer takes to answer** the printer connector the first time.
- **Updating the printer connector** while keeping its pairing.
