# The printer connector as one executable: draft design

A draft for the owner, Tue 2026-12-22. Nothing here is built. It takes up the entry "Moving the
connector to Rust or Go" under
[Known future work](../plans/penguin-slicer-plan.md#known-future-work).

**Terms.** The **Python connector** is the printer connector of today: the file `connector.py`,
run with `uv`. The **Rust connector** is the same program written in Rust. The **executable** is
the one file a user downloads that holds the Rust connector. The **settings folder** is
`printer-connector`, the folder either connector keeps next to its own file.
**Trial users** are the few people who use the executable before it is signed.

**Marks.** *Seen* means observed, with the evidence named. *Believed* means taken from
documentation or general knowledge and not tried.

**Decided by the owner on Tue 2026-12-22:** a straight port with the same interface to the relay;
either connector works during the transition; the first executables are unsigned, for the trial
users; signing comes before wider release, at a modest cost.

**Three choices wait for the owner:**
[how a new version reaches a user](#choice-1-how-a-new-version-reaches-a-user),
[where the built files are kept](#choice-2-where-the-built-files-are-kept) and
[how users of the Python connector move](#choice-3-how-users-of-the-python-connector-move).

## What a user does

1. In PenguinSlicer, open **Add a printer connector**. The screen shows one line to copy, for Mac
   or for Windows. It shows the line for the computer the page is open on first, and the other
   under it.
2. On the computer that will run the printer connector, paste the line into Terminal (Mac) or
   PowerShell (Windows) and press Enter. The line makes a folder, downloads the executable into it
   and starts it.
3. The window shows a pairing code. Type it into the page.

There is no `uv`, no Python and no command to learn. Later starts are a double-click on the file,
or its name typed in the window. Closing the window still stops it.

The lines, for the hosted PenguinSlicer:

```
mkdir -p ~/penguinslicer && cd ~/penguinslicer && curl -fLo penguinslicer-connector https://penguinslicer.popcornpenguins.com/connector/mac && chmod +x penguinslicer-connector && ./penguinslicer-connector
```

```
mkdir -Force ~\penguinslicer; cd ~\penguinslicer; Invoke-WebRequest https://penguinslicer.popcornpenguins.com/connector/windows -OutFile penguinslicer-connector.exe; .\penguinslicer-connector.exe
```

A smaller link, "Download the file instead", gives the same executable through the browser.

**Pairing already works this way.** *Seen in the code:* `run` with no settings makes its own, shows
a code, offers it every six seconds and makes a new one after fifteen minutes. Only two things
change: starting with no command means `run` (today it prints the help and stops), and a
window opened by a double-click stays open when the program ends with an error, so that the message
can be read.

**One file for each system.** The Mac file holds both kinds of Mac program, Apple silicon and
Intel, so nobody has to know which Mac they have. The Windows file is for 64-bit Intel and AMD
computers; Windows on Arm runs it by translation (*believed*). A Linux file is built too: the
contained tests need it, and today's documentation offers Linux.

## The hard parts, riskiest first

### 1. The rules of starting a print, carried over exactly

This is the largest risk, and no library helps with it. The Python connector is about 12,700 lines,
of which the run loop is 3,000. Its rules prevent a print from being started twice, a wrong
print from being stopped and a printer just removed from coming back, across restarts of either
half. A port can pass a quick trial and still get one of these wrong.

The answer is the tests: see [How the tests prove the port](#how-the-tests-prove-the-port). The
Rust connector is written module by module from the Python one, with the same names, so that the
two can be read together.

### 2. The secure connections to a real printer

*Seen, by a probe in Rust against the simulated printer, Tue 2026-12-22:*

| What | Result |
|---|---|
| Upload of 8 MB, listing and removal on the file port, TLS 1.2 and TLS 1.3 | Worked |
| The data connection resuming the control connection's TLS session | Worked on both versions, confirmed by the server's side. With resuming turned off, a server that insists on it refused the upload |
| Login on the status port, and the printer's report received, TLS 1.2 and 1.3 | Worked |
| A certificate that names another serial number | Refused inside the handshake, before the login, on both ports |
| A certificate of the old form (version 1) | Refused by the library's own reader, accepted when the probe read the certificate itself |
| A request to the hosted PenguinSlicer over HTTPS | Answered 200 |

The probe used `rustls` 0.23 for TLS, `rumqttc` 0.25 for MQTT, `ureq` 3.6 for HTTPS and
`x509-parser` 0.18. The file port needs no library beyond TLS: the FTP part was about 40 lines.
The probe's file was 2.9 MB.

*Seen, from the production log, Tue 2026-12-22:* a real printer's status port used TLS 1.3, with a
certificate issued by "BBL CA". *Seen Thu 2026-12-03:* the H2S's file port used TLS 1.2
([the record](../orchestration/printer/first-setup-at-the-h2s.md)).

**What is not known** is which cipher a real printer's file port picks. Under TLS 1.2, `rustls`
offers only the modern ones, while Python also offers older ones. If the H2S accepts only an older
one, uploads would fail. The certificate's form is not known either.

**So the first step of the build is one more line in the Python connector's log**, naming the
cipher of each connection and the form of the certificate. It travels as an existing kind of report
and arrives at the next restart of a connector that has a real printer and the next upload.
Nobody has to visit a printer. If it shows an older cipher, the printer's connections use OpenSSL,
the library Python uses today, built into the executable. That makes the build slower and the file
larger, and changes nothing else.

### 3. Mac and Windows, where no contained test can run

The container is Linux. The rest is checked where the files are built, on GitHub's Mac and Windows
machines: the Rust tests and one print against the simulated printer, before anything is published.

What that cannot show is a real home or school network. The connector reads the system's own
`ping`, `arp`, `netsh` and `route` to explain why a printer does not answer, and every one of those
readings is still *believed* today. The port copies them as they are.

No Mac or Windows file has been built yet. One attempt at a Linux file that needs nothing from the
system it runs on failed to compile, and was not followed up; the build has to solve it or make the
Linux file for named systems.

### 4. The parts with little risk

- **Finding a printer.** Listening for the printers' announcements (UDP port 2021) and the search of
  the network need only ordinary sockets. The form of the announcement stays *believed*, as today.
- **The relay.** The same requests, bodies, waits and abilities, as
  [the contract](../../contracts/connector-relay.md) says. One improvement: the Rust connector
  trusts the certificates the computer trusts, where the Python one uses its own list, so it should
  also work on a network that inspects traffic (*believed*).
- **Sentry.** Nothing to port. The connector sends reports to the relay, and the front server
  decides what goes to Sentry. But the front server keeps only names it finds in the Python source,
  so the Rust build also writes a list of its own names for it. Without that, Rust errors would
  arrive with no place in the code.

## What must stay the same

[The contract](../../contracts/connector-relay.md) and
[printer delivery's details](../../delivery/README-details.md) fix most of it. The settings folder
keeps its files and their forms:

| File | What it holds |
|---|---|
| `config.toml` | PenguinSlicer's address, the connector's id, its token, and each printer with its access code |
| `pairing-code.json` | The code on offer, until it is used |
| `start.json`, `start-<printer>.json` | A start command whose outcome is not yet known |
| `last-connection.json` and one for each printer | What the network looked like when the printer last answered |
| `running`, `run.lock` | Whether the last run ended on purpose; the lock that allows one run at a time |
| `downloads/`, `logs/` | A sliced file on its way to the printer; the log, at most five files of 2 MB |

The commands stay `run`, `pair` and `status`, with the hidden intervals the tests use.

Some behaviour is easy to miss because it lives mostly in the code:

- An upload is judged by the size the printer lists, not by the printer's reply. The H2S answers
  "426" after a whole file, and that counts as success.
- The data connection is closed with a TLS goodbye first. Without it the end of a file can be lost.
- A first Ctrl-C stops the connector cleanly, and later ones are ignored.
- `run` refuses settings that belong to another PenguinSlicer.
- Settings in the form of before several printers are read and rewritten.
- The connector's group and pairing are read from inside its token.
- On a Mac, when a printer has "no route", the system's own `nc` is asked, to tell a missing
  Local Network permission from a printer that is off.
- The printer library waits longer after each failed connection and asks again for a report after a
  silence. The port has no such library, so these become the connector's own rules.

## What a trial user sees

The copied line is the easier way for an unsigned program. A browser marks a downloaded file as
coming from the internet, and Mac and Windows check only marked files at their first opening.
`curl` on a Mac leaves no mark (*believed*,
[Apple's support engineers](https://developer.apple.com/forums/thread/706442) say so), and nor does
`Invoke-WebRequest` on Windows (*believed*, from users' reports). Today's instructions already use
both commands. All the steps below are *believed* until the first trial user has done them.

| | With the copied line | With the browser |
|---|---|---|
| **Mac**, both kinds | The program starts. macOS may ask whether Terminal may find devices on the local network: allow it | The browser saves a zip, since a bare program loses its permission to run. Opening the program gives "Apple could not verify…". Press Done, open System Settings, Privacy & Security, press **Open Anyway**, confirm ([Apple's steps](https://support.apple.com/en-us/102445)). It then opens in Terminal |
| **Windows** | The program starts | The browser may warn that the file is not commonly downloaded: choose Keep. "Windows protected your PC" appears: choose **More info**, then **Run anyway** ([Microsoft](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation)) |

- **Apple silicon runs no program without at least a free "ad-hoc" signature**, which needs no
  account (*believed*). The build adds it. An Intel Mac does not need one. It does not remove the
  warning in the table.
- **Windows may show its firewall question**, not at the start but the first time the
  connector listens for a lost printer's announcement. Cancel is safe: the connector only calls
  out, and it still finds the printer by its search.
- **A virus scanner may hold back an unknown program** on either system.

**A computer may refuse the program outright.** In each case the trial user goes on with the
Python connector:

- Windows 11 with **Smart App Control** on blocks unknown unsigned programs, however they were
  downloaded ([Microsoft](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/overview)).
  It offers no exception for one program (*believed*).
- A managed school computer may allow only approved programs, or run Windows in S mode. A managed Mac
  may have Open Anyway turned off. Terminal or PowerShell may be blocked as well. Only whoever
  manages the computer can change that, and some would refuse a signed program too (*believed*).

So the trial should start on computers their users control.

## Building and publishing

1. A change to the Rust connector reaches `main`. GitHub Actions builds the three files, runs their
   tests on each system and adds Apple's ad-hoc signature. The repository has no such workflow
   today. GitHub's machines are
   [free for public repositories](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
2. The files are kept under their **code id**, the twelve digits that already name the connector's
   code. [Choice 2](#choice-2-where-the-built-files-are-kept) is where.
3. The deploy command fetches the files for the code id it deploys, checks them, and puts them in
   the front server's image. It refuses to deploy when a file is missing. The front server serves
   them at `/connector/mac`, `/connector/windows` and `/connector/linux`, with no sign-in, as it
   serves `connector.py`.

So the page, the relay and the connector always come from the same deploy, and a rollback takes the
connector back too.

**Room for signing.** The build has an empty step between building and publishing. Signing fills it.
The addresses, file names, code id, settings folder, pairing and upgrade stay as they are.

**One file for every PenguinSlicer.** A signed file cannot have an address written into it at
download, as `connector.py` has. The executable knows the hosted address. A PenguinSlicer on one
machine shows a line that ends with `--backend <its address>`, which the connector saves at
its first start.

**Room for the camera.** Every connection to a printer goes through one piece of code that checks the
serial number first, and new behaviour is announced as an ability, as today. The camera's design
can use both. It is not designed here.

## Choice 1: how a new version reaches a user

**Today** the Python connector fetches its code at every start, and runs the copy it has when it
cannot. The page and the documentation say "restart it" whenever a new version is needed.

| | A. It updates itself at each start | B. The page says a new one exists |
|---|---|---|
| The user sees | Nothing. Restarting is enough, as today | A message with the line to copy again. They stop the connector, paste the line and start it |
| The cost | A program that replaces its own file: more to build and test on each system | Less to build. Every user acts at every update, and the page's "restart it" messages change |
| The risk | A bad version reaches everyone at their next restart, as it can today | Old versions stay in use for months |

With A, the connector asks PenguinSlicer which version it serves. When that differs from its own, it
downloads the new file, checks its SHA-256, tries that it runs, swaps the two and starts the new one.
If any step fails, it runs the version it has and says so in one line. The old file is kept
until the new one has run. Only `run` does this. An update fetched this way carries no internet
mark, so the warnings of the first download do not return (*believed*). Smart App Control can still
block an unsigned update; the connector then stays on its old version.

**Recommendation: A.** It keeps today's promise that a restart brings the connector up to date.
As today, whoever controls PenguinSlicer's address controls the code that runs. SHA-256 catches a
damaged download, not a hostile server. Signing would later let the connector check the signer too.

**Not known:** how a school's virus scanner reacts to a program that replaces itself.

## Choice 2: where the built files are kept

The front server serves the files either way. The question is where the build puts them until a
deploy takes them. GitHub's own store for build results is not enough, because it deletes them
after 90 days (*believed*).

| | A. GitHub Releases | B. A Cloudflare R2 bucket |
|---|---|---|
| What it is | The build makes one release for each code id, with the files attached | A new bucket, `penguinslicer-connector`, which the deploy command fills from GitHub |
| The cost | Free. The workspace rules forbid agents to make tags or releases, so **you would have to allow this workflow to** | Storage of a few megabytes a version. No new credential |
| What others see | A public list of versions on the repository's page | Nothing public |
| Weak point | People may download from there and miss the page | A version not deployed within 90 days must be built again |

**Recommendation: A.** The build publishes in one step, and no Cloudflare credential goes to GitHub.
Without that permission, B works with today's limits.

## Choice 3: how users of the Python connector move

**No one has to pair again.** The Rust connector reads the same settings folder. Placed in the
folder that holds `connector.py`, it finds the pairing, the token and the printers. The lock in the
settings folder stops both from running at once. Going back is starting `connector.py` again.

| | A. By hand | B. By hand in the trial, then automatic |
|---|---|---|
| The user | Stops the Python connector, goes to its folder, and pastes the line without its first part | In the trial, the same. Later, nothing: at its next restart `connector.py` fetches the Rust connector and starts it |
| The cost | Someone must reach every user. Both connectors are kept until the last one moves | A small Python starter is kept for as long as anyone starts `connector.py`. It is one more path to test |
| When a computer refuses the executable | The user stays on the Python connector | The starter falls back to the Python connector, for as long as that is kept |

A user who pastes the whole line gets a new folder and a new pairing code. The page would then show
two printer connectors, and the old one is removed there.

**Recommendation: B.** `connector.py` already fetches its code at each start, so the switch needs no
action from anyone. When to switch, and when to stop keeping the Python connector, are yours to say
after the trial.

**What the transition costs:** a change to the connector made while both exist is made twice, or
reaches only one of them. The work on printer warnings and on the camera both touch the connector.
The port should start from the Python connector as those changes leave it, or they are written
for Rust only.

## How the tests prove the port

The relay cannot tell the two connectors apart, so most of the proof is the tests that exist.

| Tests today | For the Rust connector |
|---|---|
| The connector's own fast tests: 1,184 | Rewritten in Rust, with the same fake clock. About 50 are about Python packaging and give way to tests of the update. The recorded tool outputs and the contract's examples are read by both |
| The two halves together on a fake clock: about 200, among them the start rules, the orderings and the link faults | Kept in Python and run against either connector |
| The joined suite's six tests with a printer connector | Kept. They already start it as a separate process, so the command is all that changes. The one for `connector.py` gains a twin for the executable: download, pair, update |
| The Python connector as released, against the new relay | Kept while the Python connector is supported |

**The second row is where the risk is met, and it takes work.** Those tests run the Python run loop
inside the test and move its clock. For Rust, a test build of the connector runs as a process that
takes the time, the relay's answers and the printer's messages from the test, one step at a time.
The released file does not contain it. Tests that look inside the Python run loop must be rewritten
to look only at what goes out. How many is not known until the first group is moved, so that
group is the first thing built after the cipher line.

The transition is safe when both connectors pass the same second and third rows.

## Signing, before wider release

| | Mac | Windows |
|---|---|---|
| Route | [Apple Developer Program](https://developer.apple.com/programs/enroll/), signed and notarized | [Azure Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) |
| Price | 99 USD a year | [From 9.99 USD a month](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation), about 120 USD a year |
| An individual can have it | Yes | Yes, in the United States and Canada |
| Checks | Legal name, phone and address | Government ID with a face check, and an address that matches |
| Signs from the build with no manual step | Yes (*believed*) | Yes, it supports GitHub Actions |
| First opening | One ordinary question, "are you sure you want to open it" | **SmartScreen may still warn**, now naming the publisher, until enough people have downloaded it. No certificate avoids this |

Two cheaper routes for Windows do not suit an automatic build.
[Certum's open source certificate](https://shop.certum.eu/open-source-code-signing-on-simplysign.html)
costs 49 euros but asks for a code from a phone, and
[SignPath](https://signpath.org/terms.html) is free but needs a person's approval for every release.

**Only the owner can do these:**

1. Apple: turn on two-factor sign-in, enrol under the legal name, pay.
2. Microsoft: open a paid Azure subscription with an individual billing account whose name and
   address match the ID, then do the ID and face check with a phone.
3. Allow the build to use both.

An individual's legal name is shown to users as the publisher, with the city and state in the
Windows certificate.

## What must change elsewhere

- **The contract with the connector:** the three download addresses, the question "which version do
  you serve", the code id taken from the Rust source, `runtime` reading `Rust …`, and the form of an
  error's place in the code.
- **The front server:** serves the files, reads the list of Rust names for Sentry, and its deploy
  check asks for each file.
- **The deploy command:** fetches the files for the code id.
- **The page:** the lines on **Add a printer connector**.
- **The documentation:** [Set up a printer](../user/pages/set-up-a-printer.md),
  [Keep the printer connector running](../user/pages/run-the-printer-connector.md) and
  [The printer connector](../user/pages/printer-connector.md) all name `connector.py` and `uv`.
- **The connector's own sentences** that name a command give the executable's name instead.

Starting by itself when the computer starts stays outside this design.
