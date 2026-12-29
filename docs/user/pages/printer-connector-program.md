# Try the printer connector as a program of its own

The [printer connector](glossary.md#printer-connector) also comes as one program, called
`penguinslicer-connector`, for macOS, Windows and Linux. It does the same work as `connector.py`: it
fetches each print from PenguinSlicer, passes it to the printer, and reports back what the printer
is doing. The difference is that it needs nothing else on the computer. You do not install uv or
Python.

The program is new, and few people have used it. This page is for someone who has agreed to try
it. If you want the printer connector most people use, follow
[Set up a printer](set-up-a-printer.md) instead. The Linux program is for computers with a 64-bit
Intel or AMD processor. On a Raspberry Pi, or another computer with an Arm processor that runs
Linux, stay with `connector.py`.

The program carries no publisher's name yet, so macOS and Windows may warn you about it, or refuse
to start it. [What your computer may say](printer-connector-program.md#what-your-computer-may-say)
describes the warnings to expect. They have not been tried on every kind of computer, so yours
may use other words.

## If you have never set up a printer

First get the printer ready, as [Set up a printer](set-up-a-printer.md#get-the-printer-ready)
says. Then, on a computer on the same network as the printer:

1. Open a terminal window: Terminal on macOS (in Applications, then Utilities), or PowerShell on
   Windows (from the Start menu), or a terminal on Linux.
2. Copy the line for your computer, paste it into that window and press Enter. On macOS:

   ```
   mkdir -p ~/penguinslicer && cd ~/penguinslicer && curl -fLo download https://penguinslicer.popcornpenguins.com/connector/mac && chmod +x download && mv -f download penguinslicer-connector && ./penguinslicer-connector
   ```

   On Windows:

   ```
   & { $ErrorActionPreference='Stop'; mkdir -Force ~\penguinslicer | Out-Null; cd ~\penguinslicer; Invoke-WebRequest -UseBasicParsing -Uri https://penguinslicer.popcornpenguins.com/connector/windows -OutFile download.exe; Move-Item -Force download.exe penguinslicer-connector.exe; .\penguinslicer-connector.exe }
   ```

   On Linux:

   ```
   mkdir -p ~/penguinslicer && cd ~/penguinslicer && curl -fLo download https://penguinslicer.popcornpenguins.com/connector/linux && chmod +x download && mv -f download penguinslicer-connector && ./penguinslicer-connector
   ```

   The line makes a folder named `penguinslicer` in your home folder, downloads the program into
   it and starts it.
3. Wait for the window to show a pairing code of eight letters and digits. Leave the window open:
   closing it stops the printer connector.
4. In PenguinSlicer, [add the printer connector](set-up-a-printer.md#add-the-printer-connector)
   with that pairing code, and then
   [add the printer](set-up-a-printer.md#add-the-printer).

PenguinSlicer then lists the printer with the word Free, and you can print on it.

## If you use connector.py now

You keep the pairing and the printers. The program reads the same settings, in the folder named
`printer-connector` beside `connector.py`, so it must be in the same folder as `connector.py`.
A print that is already going on the printer goes on.

1. In the window where the printer connector runs, press Ctrl-C. It says that the printer
   connector is stopping. If you have no such window, open a terminal window and go to the folder
   that holds `connector.py`, as
   [Check that it is running](run-the-printer-connector.md#check-that-it-is-running) says.
2. In that window, paste the line for your computer and press Enter. On macOS:

   ```
   curl -fLo download https://penguinslicer.popcornpenguins.com/connector/mac && chmod +x download && mv -f download penguinslicer-connector && ./penguinslicer-connector
   ```

   On Windows:

   ```
   & { $ErrorActionPreference='Stop'; Invoke-WebRequest -UseBasicParsing -Uri https://penguinslicer.popcornpenguins.com/connector/windows -OutFile download.exe; Move-Item -Force download.exe penguinslicer-connector.exe; .\penguinslicer-connector.exe }
   ```

   On Linux:

   ```
   curl -fLo download https://penguinslicer.popcornpenguins.com/connector/linux && chmod +x download && mv -f download penguinslicer-connector && ./penguinslicer-connector
   ```

3. Read the window. It says that the printer connector is running, and names your printer or says
   how many it serves. If it shows a pairing code instead, the window is in another folder: press
   Ctrl-C, go to the folder that holds `connector.py`, and paste the line again.
4. If the computer starts the printer connector by itself, change that task or login item so that
   it starts `penguinslicer-connector`. Otherwise `connector.py` starts again the next time.

Within a minute, PenguinSlicer shows the printer's state again.

Only one of the two runs at a time from one folder. If you start the second while the first runs,
it says that the printer connector is already running, and ends.

## Go back to connector.py

You can go back at any time, with the same pairing and printers. So leave `connector.py` and uv
where they are.

1. In the window where the program runs, press Ctrl-C.
2. Type `./connector.py run` on macOS or Linux, or `uv run connector.py run` on Windows, and press Enter.
3. If you changed a task or a login item, change it back.

The window says that the printer connector is running and names your printer, as it did before.

## Use it from day to day

Type these in the program's folder:

| What you want | macOS or Linux | Windows |
|---|---|---|
| Start it | `./penguinslicer-connector` | `.\penguinslicer-connector.exe` |
| Check that it is running | `./penguinslicer-connector status` | `.\penguinslicer-connector.exe status` |
| Pair it again | `./penguinslicer-connector pair` | `.\penguinslicer-connector.exe pair` |

What [Keep the printer connector running](run-the-printer-connector.md) says about these commands
is true of the program too.

Each time it starts, the program asks PenguinSlicer whether there is a newer one. If there is, it
downloads it, puts it in its own place and carries on. If that does not work, it says why in one
line and runs as it is.

You can also start it with a double-click. On Windows, if it then stops because of a fault, the
window stays open until you press Enter, so that you can read why.

## What your computer may say

On macOS:

- When you paste the line, macOS normally starts the program without a warning.
- macOS may ask whether Terminal may find devices on your local network. Allow it. Without that,
  the printer connector cannot connect to the printer.
- If you download the program with a browser instead, from
  `https://penguinslicer.popcornpenguins.com/connector/mac.zip`, macOS refuses to open it the first
  time, because it does not know who made it. Close that message. Open System Settings, then
  Privacy & Security, and press Open Anyway beside the program's name.

On Windows:

- Windows may say that it protected your PC. Press More info, then Run anyway.
- A browser may say that the file is not commonly downloaded. Choose to keep it.
- Windows may ask whether the program may be reached from the network. You can press **Cancel**:
  the printer connector works without it.
- Smart App Control, on some computers with Windows 11, blocks the program and offers no way round.
- A virus scanner may remove the program or stop it.

On a computer that a school or a company manages, the settings may forbid programs like this one.
If your computer refuses it, stay with `connector.py`. Nothing in PenguinSlicer needs the program.
