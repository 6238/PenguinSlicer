---
screens: config:printers/add
---
# Add a printer

Here you add a printer, so that everyone in your Onshape group can send to it.

- Under **Kind of printer**, choose Bambu Lab or your Prusa's model, then type a **Name**.
- Bambu Lab: turn on LAN Only Mode and Developer Mode on the printer's touchscreen, then type the **Serial number**, **IP address** and **Access code** it shows.
- Prusa: type the **IP address** its screen shows, and the **Username** and **Password** of its PrusaLink. All but the MK3S+ show them under Settings, Network, PrusaLink.
- Press **Add printer**.

The printer connector then connects to the printer, which can take a while. A line says when the printer is added, or what went wrong and what to check. An older printer connector may need a restart before it can add a Prusa. PenguinSlicer cannot send to a P2S yet.

[Read more: Set up a printer](set-up-a-printer.md#add-the-printer)
