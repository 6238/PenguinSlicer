# Print with Claude

[Claude](https://claude.ai) is Anthropic's AI assistant. Once you connect it to PenguinSlicer, you can
ask it in a chat to design a part and print it, or to see how a print is going. Claude works with the
printers, filaments and profiles you have in PenguinSlicer, and changes none of them.

Claude can be connected only by the people PenguinSlicer has let in to try it. If the
[configuration area](glossary.md#configuration-area) has an item named **Claude**, you are one of them.
If it has none, this page is not for you yet.

Printing with Claude is new and has hardly been tried, so watch its first prints. Claude's own screens belong
to Anthropic and can change, and their words may differ from the ones on this page.

<!-- covers: screens config:claude/connections -->

## Connect Claude

You do this once for each Claude account. The connection then holds in every chat of that account, on
your phone too. Claude Code has a connection of its own, described
[below](claude.md#connect-claude-code).

1. In PenguinSlicer, press the gear at the top of the panel and choose **Claude**, the last item in the
   list.
2. Press **Add to Claude**. Claude opens in a new tab, with the name and the address of PenguinSlicer filled
   in. To fill them in yourself, copy the address under **Address for Claude** and add it in Claude's
   settings, under Connectors, as a custom connector.
3. In Claude, press Add, then Connect.
4. Back in PenguinSlicer, press **Show a connection code**. A code of eight letters and figures appears,
   with the time it is good until.
5. Press **Copy** beside the code, and paste what it copied into any chat with Claude:
   `connect to PenguinSlicer, code K7QM-2XRD`, with your code in it.

Claude then says whose PenguinSlicer it is connected to and which printers it can use. In PenguinSlicer,
the code goes, a green line says "Claude is connected." and the connection is in the list.

A [connection code](glossary.md#connection-code) is good for 15 minutes and for one connection, and a new
one ends the one before. Give it to nobody else: whoever uses it can print on your printers. And use only
a code from your own screen, since with someone else's code your Claude would work on their printers.

### Let Claude send its designs

Claude makes your part in a workspace of its own, which can reach only the websites you allow. Until you
allow PenguinSlicer's, a design cannot leave Claude. In Claude on the web, on a computer and on the phone:

1. Open Claude's settings, then Capabilities.
2. Add `penguinslicer.popcornpenguins.com` to the websites Claude may reach.

If your Claude account belongs to an organization, an owner of the organization does this for everyone. Ask for the design
again in the same chat and Claude goes on.

### Connect Claude Code

1. Copy the address under **Address for Claude** in PenguinSlicer.
2. In a terminal, run `claude mcp add --transport http penguinslicer`, a space, and the address.
3. In Claude Code, type `/mcp`, choose penguinslicer and sign in.
4. Press **Show a connection code** in PenguinSlicer and give Claude Code the code.

The list in PenguinSlicer then has a connection named Claude Code. When Claude Code sends a design it may
ask you to allow the command. In a session that runs in the cloud, allow
`penguinslicer.popcornpenguins.com` in that session's network settings as well.

## Decide what Claude asks you first

PenguinSlicer does not ask you again when Claude starts a print: whether you are asked is settled in
Claude. In its mode Auto, Claude can start a print without a question, and a printer that starts with
something on its build plate can be damaged.

To be asked each time:

1. In Claude, open Settings, then Connectors, and choose PenguinSlicer.
2. Find `start_print` in its list of tools and set it to Always ask.

The same setting is there for the other tools that act on a printer, such as `stop_print`. Not every Claude
account offers Always ask. Without it, tell Claude in the chat to ask you before it prints, and remember
that this is a request and not a lock.

Before you say yes, look at the printer: its build plate is clear, and it is the build plate Claude names.

## Print a design

Ask in your own words, for example for a hook for the workshop wall, to print in PETG on Shop H2S. Name the
printer and the material if you care which; Claude asks PenguinSlicer what the printer can take before it
designs.

Then ask Claude to print it. What happens is what you would do in the five steps, without the panel:

1. Claude sends the design. PenguinSlicer tells it the size of each part and which way it lies, and what
   the design asks for, such as its walls and infill.
2. It lays out the parts and chooses the printer, filament and profile. It sees a drawing of the
   layout.
3. It slices, and tells you the time and the grams.
4. It starts the print, on your word or by itself, as you set it above.

Claude cannot open its work in PenguinSlicer's panel, so tell it in the chat what you want to know or
change: to turn the hook on its side, say, or to use 60% infill for the gear alone.

### Another nozzle or filament than the one on the printer

Claude may suggest another nozzle or another filament than the printer has now, and say why. It knows the
nozzles listed for the printer and the filaments you have set up, not what lies on your shelf, so tell it
what you have. If you agree, change it at the printer and tell Claude, which then sees what the printer
reports. Claude can slice before you have changed the nozzle, but the print cannot start until the
printer reports the nozzle it was sliced for.

### One print, one filament

Parts printed together use one filament. A design in two materials becomes two prints. The colours in a
design choose no filament.

### Settings of its own for one part

Claude can give one part its own infill, walls, supports, layer height and most other print settings, and
leave the rest as they are. This is the one thing Claude can do that the panel cannot. The time and the
grams are always for everything printed together, never for one part.

A design can carry such settings. Claude sees them and decides with you whether to use them: by
themselves they change nothing.

## Follow the print

A print Claude started is a print of yours. The [printer-status icon](glossary.md#printer-status-icon) and
the [printer details](glossary.md#printer-details) show it, and it goes on whatever happens to the chat. Other users see your name
with the words with Claude after it, as the sender, and wherever Claude stopped a print for you.

Ask Claude how it is going whenever you like. In many chats on a paid plan Claude can also wait for the
print by itself and write when it ends or when the printer needs someone. On a printer whose camera
PenguinSlicer can read, it can take a picture. Finished means that the printer said so. Look at the part
yourself before you use it.

### When the printer stops with a warning

Claude tells you what the printer says and asks you to go and look. It can have the printer check again,
and it can stop the print. It cannot choose **Ignore and continue**: you do that, in PenguinSlicer or on the
printer's screen, because going on can damage the printer and a camera picture does not show all of the
build plate. See [Watch a print and stop it](watch-a-print.md).

## See and end the connections

The **Claude** screen lists each [Claude connection](glossary.md#claude-connection): whether it is of
Claude or of Claude Code, when it was made, and about when it was last used.

To end one, press **End** on its row, then **End** again. It leaves the list, and Claude can do nothing more in PenguinSlicer
from its next try. A print that is going goes on. To use Claude again, show a new connection code and give
it to Claude.

Pressing Disconnect in Claude does not take the connection off this list, and signing out of PenguinSlicer
does not end it. End it here.

A connection can also stop by itself:

| What you see | Why, and what to do |
|---|---|
| The row says that PenguinSlicer ended it, and when | Claude's sign-in was used a second time, so somebody else may have a copy of it. Connect Claude again. The row goes after seven days. |
| Claude asks you to open PenguinSlicer | PenguinSlicer last asked Onshape 30 days ago which [Onshape groups](glossary.md#onshape-group) you belong to. Open PenguinSlicer once; the connection works again as soon as you have. |
| Claude asks you to connect PenguinSlicer again, and you never gave it a code | Its sign-in ends when a week passes without a code and without use. Press Connect in Claude again, then give it a code. |
| Claude says it is not connected | Nobody has given it a code yet, or you pressed End. Show a connection code and give it to Claude. |
| Claude says the code is not good | It was mistyped, used already, older than 15 minutes, or replaced by a newer one. Press **Show a connection code** again. |
| Claude says it is connected to somebody else | That person has to press End on their Claude screen first. Then give Claude your code. |

Other messages are under [When Claude prints for you](errors.md#when-claude-prints-for-you).

## What Claude can and cannot do

Claude can:

- see your printers, what is loaded in them, and your filaments and profiles
- lay out, set up and slice what it designs or what you give it as a 3MF or STL file
- start, follow and stop a print, and take a camera picture
- look up the filaments you could add, and who changed a [configuration](glossary.md#configuration) and when

It reaches the configurations you can open yourself and no others. It changes no filament, profile, printer
or [printer connector](glossary.md#printer-connector). The settings it chooses are for the parts it is
printing, and your profiles stay as they are.

It leaves these to you:

| What | Where you do it |
|---|---|
| Adding and changing filaments and profiles, and importing them from Bambu Studio or Orca Slicer | The [configuration area](configuration-area.md), behind the gear |
| Pairing a printer connector, and renaming or removing printers and setting their nozzles | The Printers section of the configuration area |
| Adding a printer, and typing its [access code](glossary.md#access-code) or login | The Printers section. What you type in a chat stays in the chat, at Anthropic, so never give Claude an access code. |
| Picking a part in Onshape | Onshape's right panel, as in [Print parts from Onshape](print-parts.md) |
| Going on in spite of a printer's warning | PenguinSlicer, or the printer's screen |
| Putting back an earlier save, and downloading the History to a file | [The History](configuration-area.md#the-history) |

A slice that has begun runs to its end, for Claude as for you.

## Limits

| What | Figure |
|---|---|
| A design file | 7.5 MB |
| Different parts printed together | 25 |
| [Instances](glossary.md#instance) printed together | 150 |
| Filaments in one print | 1 |
| Claude's work on a print, kept after it was last used | 7 days |
| Such works kept for one person | 20, the most recently used |
| A [sliced file](glossary.md#sliced-file) | 2 hours, as every sliced file |

Work Claude no longer finds is gone. Ask it to start again from the design, which is still in your chat.

What PenguinSlicer keeps about a connection is in
[What PenguinSlicer keeps about you](privacy.md#when-you-connect-claude).
